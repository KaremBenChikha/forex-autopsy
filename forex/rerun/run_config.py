"""Rerun under our intended live configuration (OANDA Canada Standard, $10,000 USD, fixed lots, no compounding).

    python run_config.py [measured_spreads.json]

Writes rerun/out/*.csv and rerun/out/tables.md. Base case: euro_short + yen_short, author's stops and safety switch,
1-minute fills one minute late, EURUSD 1.0 pip + 0.2 slippage, USDJPY 1.5 pip + 0.2 slippage per round trip, +0.5 pip
on stop exits, 0.1 / 0.2 / 0.3 lot per leg, out of sample 2021-01-01 to the end of data (2026-11-13).
Rules for GO / NO-GO are fixed in RULES below and applied as written.
"""
import json
import sys

import numpy as np
import pandas as pd

import engine as E
from baseline_check import author_portfolio

END = pd.Timestamp("2026-11-14")
LEGS2 = ("euro_short", "yen_short")
BASE = dict(delay=1, spread={"EURUSD": 1.0, "USDJPY": 1.5}, slip=0.2, stop_slip=0.5, safety=True)
LOTS = (0.1, 0.2, 0.3)
PERIODS = {"OOS 2021-2026": (pd.Timestamp("2021-01-01"), END, None),
           "OOS excl. 2022": (pd.Timestamp("2021-01-01"), END, 2022),
           "2023 onward": (pd.Timestamp("2023-01-01"), END, None)}
RULES = dict(min_edge=0.8, ci=0.90, be_mult=1.5, dd_cap_usd=1500.0, p_loss_year=0.30, lot_for_dd=0.3)
rng = np.random.default_rng(20261218)
OUT = f"{E.HERE}/out"


def sig_for(delay):
    return E.all_signals("M1", delay, BASE["spread"])


def trades(delay=1, spread=None, slip=0.2, stop_slip=0.5, safety=True, legs=LEGS2, cost_override=None):
    """Signals -> trades with net pips and USD per 1.0 lot, for the whole history (period filter later).
    cost_override: {tag: array of per-trade cost in pips} replaces spread+slip (measured spreads)."""
    spread = spread or BASE["spread"]
    s = sig_for(delay)
    out = []
    for tag in legs:
        g = s[s.tag == tag].reset_index(drop=True).copy()
        pair = g.pair.iloc[0]
        cost = spread[pair] + slip
        g["on"] = E.switch_on(g, cost) if safety else True
        g["cost"] = cost
        if cost_override is not None and tag in cost_override:
            g["cost"] = cost_override[tag](g) + slip
        g["net_pips"] = g.gross_pips - g.cost - stop_slip * g.stopped
        units = 100000.0
        usd_per_pip = units * E.PIP[pair] / (g.p_out if pair == "USDJPY" else 1.0)
        g["usd_lot"] = g.net_pips * usd_per_pip
        out.append(g[g.on])
    return pd.concat(out, ignore_index=True).sort_values("entry_time").reset_index(drop=True)


def period(t, name):
    a, b, excl = PERIODS[name] if name in PERIODS else name
    m = (t.entry_time >= a) & (t.entry_time < b)
    if excl:
        m &= t.entry_time.dt.year != excl
    years = (b - a).days / 365.25 - (1.0 if excl else 0.0)
    return t[m], years


def longest_loss(x):
    best = cur = 0
    for v in x:
        cur = cur + 1 if v <= 0 else 0
        best = max(best, cur)
    return best


def ci_mean(x, level=0.90, n=4000):
    x = np.asarray(x)
    if len(x) < 3:
        return np.nan, np.nan, np.nan
    from math import sqrt
    se = x.std(ddof=1) / sqrt(len(x))
    z = {0.90: 1.6449, 0.95: 1.96}[level]
    boot = rng.choice(x, size=(n, len(x)), replace=True).mean(axis=1)
    lo, hi = np.percentile(boot, [(1 - level) / 2 * 100, (1 + level) / 2 * 100])
    return x.mean() / se, lo, hi


def metrics(t, years, lots, start_year=None):
    """t: trades of one leg or both. lots: lots per leg. USD figures on a $10,000 account, no compounding."""
    if len(t) == 0:
        return {}
    usd = t.usd_lot.to_numpy() * lots
    eq = 10000.0 + np.concatenate([[0.0], np.cumsum(usd)])
    peak = np.maximum.accumulate(eq)
    dd_usd = (peak - eq).max()
    dd_pct = ((peak - eq) / peak).max() * 100
    tstat, lo, hi = ci_mean(t.net_pips)
    month = pd.Series(usd, index=t.exit_time).groupby(t.exit_time.dt.to_period("M").values).sum()
    year = pd.Series(usd, index=t.exit_time).groupby(t.exit_time.dt.year.values).sum()
    srt = np.sort(usd)[::-1]
    k = max(1, int(round(len(srt) * 0.05)))
    return dict(trades=len(t), net_pips=t.net_pips.mean(), t=tstat, ci90_lo=lo, ci90_hi=hi,
                win=(t.net_pips > 0).mean() * 100, usd_yr=usd.sum() / years, pct_yr=usd.sum() / years / 100.0,
                dd_usd=dd_usd, dd_pct=dd_pct, worst_month=month.min(), loss_streak=longest_loss(t.net_pips),
                best_year=f"{year.idxmax()} {year.max():+,.0f}", worst_year=f"{year.idxmin()} {year.min():+,.0f}",
                top5_share=srt[:k].sum() / usd.sum() * 100 if usd.sum() > 0 else np.nan)


def breakeven(tag, delay=1, safety=True, slip_in_cost=True, per="OOS 2021-2026"):
    """All-in round-trip cost (spread + slippage, pips) at which mean net pips per trade is zero, the switch charged
    at that same cost. Stop exits keep their extra 0.5 pip. Bisection; the switch makes it not strictly monotonic,
    so the scan also checks a grid and reports the lowest cost where the edge turns negative."""
    pair = E.LEGS[tag][1]

    def edge(c):
        t = trades(delay, {pair: c, ("USDJPY" if pair == "EURUSD" else "EURUSD"): 1.0}, 0.0, BASE["stop_slip"],
                   safety, legs=(tag,))
        p, _ = period(t, per)
        return p.net_pips.mean() if len(p) else -1.0
    grid = np.arange(0.0, 8.01, 0.1)
    vals = [edge(c) for c in grid]
    neg = [c for c, v in zip(grid, vals) if v <= 0]
    if not neg:
        return 8.0
    c_hi = neg[0]
    c_lo = max(c_hi - 0.1, 0.0)
    for _ in range(12):
        mid = (c_lo + c_hi) / 2
        if edge(mid) > 0:
            c_lo = mid
        else:
            c_hi = mid
    return (c_lo + c_hi) / 2


def bootstrap(t, lots, block="W", n=20000):
    """Block bootstrap of one year: draw whole calendar weeks (or months) of the base-case P&L, with replacement,
    including weeks with no trade, until a year is filled. -> P(losing year), 5th pct annual USD, 95th pct max DD."""
    usd = pd.Series(t.usd_lot.to_numpy() * lots, index=t.exit_time)
    per = usd.index.to_period(block)
    full = pd.period_range(per.min(), per.max(), freq=block)
    blocks = []
    for p in full:
        blocks.append(usd[per == p].to_numpy())
    nb = 52 if block == "W" else 12
    pick = rng.integers(0, len(blocks), size=(n, nb))
    ann = np.empty(n)
    mdd = np.empty(n)
    for i in range(n):
        path = np.concatenate([blocks[j] for j in pick[i]])
        eq = 10000.0 + np.concatenate([[0.0], np.cumsum(path)])
        ann[i] = eq[-1] - 10000.0
        mdd[i] = (np.maximum.accumulate(eq) - eq).max()
    return dict(block=block, n=n, p_loss=(ann < 0).mean(), ann_p5=np.percentile(ann, 5),
                ann_median=np.median(ann), dd_p95=np.percentile(mdd, 95), dd_median=np.median(mdd))


def fmt_row(name, m):
    return (f"| {name} | {m['trades']} | {m['net_pips']:+.2f} [{m['ci90_lo']:+.2f}, {m['ci90_hi']:+.2f}] "
            f"(t={m['t']:.1f}) | {m['win']:.1f}% | {m['usd_yr']:+,.0f} | {m['pct_yr']:+.1f}% | "
            f"{m['dd_usd']:,.0f} ({m['dd_pct']:.1f}%) | {m['worst_month']:+,.0f} | {m['loss_streak']} | "
            f"{m['best_year']} / {m['worst_year']} | {m['top5_share']:.0f}% |")


HDR = ("| Leg / lot | Trades | Net pips/trade [90% CI] | Win | USD/yr | %/yr | Max DD USD (%) | Worst month | "
       "Loss streak | Best / worst year USD | Top 5% share |\n|---|---|---|---|---|---|---|---|---|---|---|")


def table(t_all, per, lots=LOTS, legs=LEGS2):
    t, yrs = period(t_all, per)
    rows = [HDR]
    rec = []
    for lot in lots:
        for name, sub in [(L, t[t.tag == L]) for L in legs] + [("portfolio", t)]:
            m = metrics(sub, yrs, lot)
            if m:
                rows.append(fmt_row(f"{name} {lot}", m))
                rec.append(dict(period=per if isinstance(per, str) else str(per), leg=name, lot=lot, **m))
    return "\n".join(rows), rec


def main():
    measured = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else None
    md, recs = [], []
    base = trades()
    base_off = trades(safety=False)

    md.append("## Base case, out of sample 2021-01-01 to 2026-11-13 (safety switch ON)\n")
    tx, r = table(base, "OOS 2021-2026")
    md.append(tx)
    recs += r
    md.append("\n## Base case, safety switch OFF\n")
    tx, r = table(base_off, "OOS 2021-2026")
    md.append(tx)
    recs += [dict(x, safety="off") for x in r]
    for per in ("OOS excl. 2022", "2023 onward"):
        md.append(f"\n## Base case, {per} (switch ON)\n")
        tx, r = table(base, per)
        md.append(tx)
        recs += r

    md.append("\n## Base case by calendar year, 0.1 lot per leg (switch ON)\n")
    md.append("| Year | euro_short trades | euro net pips | euro USD | yen_short trades | yen net pips | yen USD | "
              "portfolio USD | portfolio % |\n|---|---|---|---|---|---|---|---|---|")
    for y in range(2021, 2027):
        a, b = pd.Timestamp(f"{y}-01-01"), min(pd.Timestamp(f"{y + 1}-01-01"), END)
        p, _ = period(base, (a, b, None))
        e, j = p[p.tag == "euro_short"], p[p.tag == "yen_short"]
        md.append(f"| {y}{' (to Nov 13)' if y == 2026 else ''} | {len(e)} | {e.net_pips.mean():+.2f} | "
                  f"{e.usd_lot.sum() * 0.1:+,.0f} | {len(j)} | {j.net_pips.mean():+.2f} | {j.usd_lot.sum() * 0.1:+,.0f} | "
                  f"{p.usd_lot.sum() * 0.1:+,.0f} | {p.usd_lot.sum() * 0.1 / 100:+.1f}% |")

    # fill timing
    md.append("\n## Fill delay (base costs, OOS), net pips per trade [90% CI] and USD/yr at 0.1 lot\n")
    md.append("| Delay | Switch | euro_short | yen_short | portfolio USD/yr (0.1 lot) | portfolio max DD (0.3 lot) |\n|---|---|---|---|---|---|")
    for d in (0, 1, 5):
        for sw in (True, False):
            t, yrs = period(trades(delay=d, safety=sw), "OOS 2021-2026")
            cells = []
            for L in LEGS2:
                m = metrics(t[t.tag == L], yrs, 0.1)
                cells.append(f"{m['net_pips']:+.2f} [{m['ci90_lo']:+.2f}, {m['ci90_hi']:+.2f}] n={m['trades']}")
            mp = metrics(t, yrs, 0.1)
            m3 = metrics(t, yrs, 0.3)
            md.append(f"| {d} min | {'on' if sw else 'off'} | {cells[0]} | {cells[1]} | {mp['usd_yr']:+,.0f} | "
                      f"{m3['dd_usd']:,.0f} ({m3['dd_pct']:.1f}%) |")

    # cost grids
    md.append("\n## Cost sensitivity (1-minute delay, switch ON, OOS): net pips per trade / USD per year at 0.1 lot\n")
    md.append("Spread = all-in round trip before slippage; columns = slippage per round trip.\n")
    grid_rec = []
    for tag, pair, spreads in (("euro_short", "EURUSD", (0.6, 0.8, 1.0, 1.2, 1.5)),
                               ("yen_short", "USDJPY", (1.0, 1.5, 2.0, 3.0))):
        md.append(f"\n**{tag}**\n\n| Spread | slip 0 | slip 0.2 | slip 0.5 |\n|---|---|---|---|")
        for sp in spreads:
            cells = []
            for sl in (0.0, 0.2, 0.5):
                spr = dict(BASE["spread"], **{pair: sp})
                t, yrs = period(trades(spread=spr, slip=sl, legs=(tag,)), "OOS 2021-2026")
                m = metrics(t, yrs, 0.1)
                cells.append(f"{m['net_pips']:+.2f} / {m['usd_yr']:+,.0f} (n={m['trades']})")
                grid_rec.append(dict(leg=tag, spread=sp, slip=sl, **m))
            md.append(f"| {sp} | " + " | ".join(cells) + " |")
    md.append("\n**Portfolio, slippage 0.2: % per year at 0.3 lot (max DD % in brackets)**\n")
    md.append("| EURUSD spread \\ USDJPY spread | 1.0 | 1.5 | 2.0 | 3.0 |\n|---|---|---|---|---|")
    for se in (0.6, 0.8, 1.0, 1.2, 1.5):
        cells = []
        for sj in (1.0, 1.5, 2.0, 3.0):
            t, yrs = period(trades(spread={"EURUSD": se, "USDJPY": sj}), "OOS 2021-2026")
            m = metrics(t, yrs, 0.3)
            cells.append(f"{m['pct_yr']:+.1f}% ({m['dd_pct']:.1f}%)")
        md.append(f"| {se} | " + " | ".join(cells) + " |")
    pd.DataFrame(grid_rec).to_csv(f"{OUT}/cost_grid.csv", index=False)

    # author's sizing, our costs, two legs, compounding (the author's own rule)
    md.append("\n## Author's sizing for reference (SIZE_TIMES 1.0, compounding, two legs, our base costs and delay, OOS)\n")
    s1 = sig_for(1)
    parts = []
    for L in LEGS2:
        g = s1[s1.tag == L].reset_index(drop=True).copy()
        pair = g.pair.iloc[0]
        g["on"] = E.switch_on(g, BASE["spread"][pair] + BASE["slip"])
        g["stop_extra"] = BASE["stop_slip"] * g.stopped
        parts.append(g)
    sa = pd.concat(parts)
    ap = author_portfolio(sa, 1.0, BASE["spread"], 0.0, legs=LEGS2,
                          extra_pips={"EURUSD": BASE["slip"], "USDJPY": BASE["slip"]})
    yrs = (END - pd.Timestamp("2021-01-01")).days / 365.25
    eqc = np.concatenate([[1e4], ap.equity.to_numpy()])
    lev = {L: (ap[ap.tag == L].units * (ap[ap.tag == L].entry_price if L == "euro_short" else 1.0)).mean()
           for L in LEGS2}
    md.append(f"End ${ap.equity.iloc[-1]:,.0f}, CAGR {((ap.equity.iloc[-1] / 1e4) ** (1 / yrs) - 1) * 100:+.1f}%, "
              f"max DD (closed trades) {(1 - eqc / np.maximum.accumulate(eqc)).max() * 100:.1f}%, trades {len(ap)}. "
              f"Average notional per trade: euro_short ${lev['euro_short']:,.0f}, yen_short ${lev['yen_short']:,.0f} "
              f"(about {lev['euro_short'] / 1e5:.2f} and {lev['yen_short'] / 1e5:.2f} lots on average as the account grows).")

    # measured spreads scenario
    if measured:
        md.append("\n## Measured-spread scenario (Dukascopy ticks, see Stretch section)\n")
        md.append("| Leg | Cost used (pips, spread at exit + 0.2 slip) | Trades | Net pips [90% CI] | USD/yr 0.1 lot |\n|---|---|---|---|---|")
        for L in LEGS2:
            c = measured[L]["exit_spread_median"]
            pair = E.LEGS[L][1]
            t, yrs = period(trades(spread=dict(BASE["spread"], **{pair: c}), legs=(L,)), "OOS 2021-2026")
            m = metrics(t, yrs, 0.1)
            md.append(f"| {L} | {c + 0.2:.2f} | {m['trades']} | {m['net_pips']:+.2f} [{m['ci90_lo']:+.2f}, "
                      f"{m['ci90_hi']:+.2f}] | {m['usd_yr']:+,.0f} |")

    # break-even and bootstrap
    be = {L: breakeven(L) for L in LEGS2}
    be_off = {L: breakeven(L, safety=False) for L in LEGS2}
    oos, yrs = period(base, "OOS 2021-2026")
    boots = [bootstrap(oos, RULES["lot_for_dd"], "W"), bootstrap(oos, RULES["lot_for_dd"], "M")]
    boot01 = [bootstrap(oos, 0.1, "W")]
    md.append("\n## Break-even cost (all-in round trip incl. slippage, pips; stop exits keep +0.5)\n")
    md.append("| Leg | Base all-in cost | Break-even, switch ON | Break-even, switch OFF | Ratio (ON) |\n|---|---|---|---|---|")
    for L in LEGS2:
        bc = BASE["spread"][E.LEGS[L][1]] + BASE["slip"]
        md.append(f"| {L} | {bc:.1f} | {be[L]:.2f} | {be_off[L]:.2f} | {be[L] / bc:.2f}x |")
    md.append("\n## Block bootstrap of the base case (one year, 20,000 draws, OOS trades, switch ON)\n")
    md.append("| Lot | Block | P(losing year) | 5th pct annual USD | Median annual USD | 95th pct max DD USD | Median max DD USD |\n|---|---|---|---|---|---|---|")
    for lot, b in [(0.3, boots[0]), (0.3, boots[1]), (0.1, boot01[0])]:
        md.append(f"| {lot} | {'week' if b['block'] == 'W' else 'month'} | {b['p_loss'] * 100:.1f}% | {b['ann_p5']:+,.0f} | "
                  f"{b['ann_median']:+,.0f} | {b['dd_p95']:,.0f} | {b['dd_median']:,.0f} |")

    # rule check
    rules = []
    for L in LEGS2:
        pair = E.LEGS[L][1]
        bc = BASE["spread"][pair] + BASE["slip"]
        t0, y0 = period(base[base.tag == L], "OOS 2021-2026")
        t1, _ = period(base[base.tag == L], "OOS excl. 2022")
        t2, _ = period(base[base.tag == L], "2023 onward")
        _, lo, _ = ci_mean(t0.net_pips)
        r = [(f"{L}: (1) net edge >= {RULES['min_edge']} pip OOS", t0.net_pips.mean() >= RULES["min_edge"],
              f"{t0.net_pips.mean():+.2f} pips"),
             (f"{L}: (2a) net edge > 0 excl. 2022", t1.net_pips.mean() > 0, f"{t1.net_pips.mean():+.2f} pips"),
             (f"{L}: (2b) net edge > 0 for 2023 onward", t2.net_pips.mean() > 0, f"{t2.net_pips.mean():+.2f} pips"),
             (f"{L}: (3) 90% CI lower bound > 0", lo > 0, f"{lo:+.2f} pips (bootstrap)"),
             (f"{L}: (4) break-even >= 1.5x base cost ({1.5 * bc:.2f})", be[L] >= 1.5 * bc,
              f"{be[L]:.2f} pips ({be[L] / bc:.2f}x)")]
        rules += r
    leg_go = {L: all(ok for name, ok, _ in rules if name.startswith(L)) for L in LEGS2}
    m03 = metrics(oos, yrs, 0.3)
    rules.append(("portfolio: max DD at 0.3 lot < $1,500 (15%)", m03["dd_usd"] < RULES["dd_cap_usd"],
                  f"${m03['dd_usd']:,.0f} ({m03['dd_usd'] / 100:.1f}% of $10,000)"))
    rules.append(("portfolio: bootstrap P(losing year) < 30% (weekly blocks)", boots[0]["p_loss"] < RULES["p_loss_year"],
                  f"{boots[0]['p_loss'] * 100:.1f}% (monthly blocks {boots[1]['p_loss'] * 100:.1f}%)"))
    port_go = all(leg_go.values()) and all(ok for name, ok, _ in rules if name.startswith("portfolio"))
    md.append("\n## GO / NO-GO (rules fixed before the run; base case)\n")
    md.append("| Rule | Result | Value |\n|---|---|---|")
    for name, ok, val in rules:
        md.append(f"| {name} | {'PASS' if ok else 'FAIL'} | {val} |")
    md.append(f"\nLeg verdicts: " + ", ".join(f"{L} {'GO' if v else 'NO-GO'}" for L, v in leg_go.items())
              + f". Portfolio: {'GO' if port_go else 'NO-GO'} (needs both legs GO plus the two portfolio rules).")
    open(f"{OUT}/tables.md", "w").write("\n".join(md) + "\n")
    pd.DataFrame(recs).to_csv(f"{OUT}/metrics.csv", index=False)
    json.dump(dict(breakeven_on=be, breakeven_off=be_off, bootstrap=boots + boot01,
                   rules=[dict(rule=n, ok=bool(o), value=v) for n, o, v in rules],
                   leg_go=leg_go, portfolio_go=port_go), open(f"{OUT}/verdict.json", "w"), indent=1, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
