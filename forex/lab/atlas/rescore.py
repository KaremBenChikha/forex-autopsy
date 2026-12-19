"""Rescore euro_short and yen_short with OANDA's own bid/ask (candles). Shorts sell at the bid, buy back at the ask.
Trades = the rerun's signal days (author's signal test, 2021-01-01 to 2026-11-13); fills at clock time + delay on S5
(open of the first candle at or after the target; 1min = M1 candle), no stops modelled (1 stop in the whole sample).
Families: Q = candle quotes + slippage; R = Q plus the retail markup seen in live pricing (live spread minus candle spread).
Writes out/rescore.md and out/rescore.json."""
import sys, os, json
FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
ROOT = FOREX
sys.path.insert(0, f"{ROOT}/rerun"); sys.path.insert(0, f"{ROOT}/lab/common")
import numpy as np, pandas as pd
import engine as E, run_config as R, oanda_data as o

SLIP = 0.2
DELAYS = [0, 5, 15, 30, 60]          # seconds, S5
LEGS = {"yen_short": "USD_JPY", "euro_short": "EUR_USD"}
PIP = {"USD_JPY": 0.01, "EUR_USD": 0.0001}
sig = pd.read_pickle(f"{R.E.HERE}/cache/signals_M1_d0_EURUSD1.0_USDJPY1.5.pkl")
s5 = {leg: pd.read_parquet(f"cache/s5_{leg}.parquet") for leg in LEGS}
s5 = {leg: {k: g.set_index("time").sort_index() for k, g in d.groupby("key")} for leg, d in s5.items()}
m1 = {ins: o.load(ins, "M1", "2021-01-01", verbose=False).set_index("time") for ins in LEGS.values()}

def first_at(df, t, tol=90):
    t = pd.Timestamp(t).tz_localize("UTC") if pd.Timestamp(t).tzinfo is None else pd.Timestamp(t)
    i = df.index.searchsorted(t)
    if i >= len(df) or (df.index[i] - t).total_seconds() > tol: return None
    return df.iloc[i]

def quote(leg, r, which, secs):     # which: 'i' entry or 'o' exit
    t = (r.entry_time if which == "i" else r.exit_time) + pd.Timedelta(seconds=secs)
    if secs == "m1": pass
    if leg == "yen_short": df = s5[leg].get(r.day.strftime("%Y%m%d") + "w")
    else: df = s5[leg].get(r.day.strftime("%Y%m%d") + which)
    return None if df is None else first_at(df, t)

def build(leg, secs):
    """One row per trade: mid gross, entry/exit spreads, bid in, ask out."""
    ins, rows = LEGS[leg], []
    g = sig[(sig.tag == leg)].reset_index(drop=True)
    for k, r in g.iterrows():
        if r.day < pd.Timestamp("2021-01-01") or r.day >= R.END:
            rows.append(None); continue
        if secs == "m1":
            a = first_at(m1[ins], r.entry_time + pd.Timedelta(minutes=1), 300); b = first_at(m1[ins], r.exit_time + pd.Timedelta(minutes=1), 300)
        else:
            a, b = quote(leg, r, "i", secs), quote(leg, r, "o", secs)
        if a is None or b is None or b.name <= a.name: rows.append(None); continue
        rows.append(dict(bid_in=a.bid_o, ask_in=a.ask_o, bid_out=b.bid_o, ask_out=b.ask_o, t_in=a.name, t_out=b.name))
    ok = [i for i, x in enumerate(rows) if x]
    d = pd.DataFrame([rows[i] for i in ok], index=g.index[ok])
    g = g.loc[ok].join(d)
    p = PIP[ins]
    g["mid_pips"] = -((g.bid_out + g.ask_out) / 2 - (g.bid_in + g.ask_in) / 2) / p
    g["quote_pips"] = (g.bid_in - g.ask_out) / p            # sell at bid, buy back at ask
    g["spr_cost"] = g.mid_pips - g.quote_pips               # (entry spread + exit spread) / 2
    return g

# live retail markup per pair: live median spread minus candle median at the same minutes
live = pd.read_csv("live_samples.csv"); live["t"] = pd.to_datetime(live.utc)
live["sp"] = [(a - b) / o.pip_size(i) for a, b, i in zip(live.ask, live.bid, live.instrument)]
markup, live_med, live_by_hour = {}, {}, {}
for ins in LEGS.values():
    L = live[live.instrument == ins]
    ref = m1[ins].loc["2026-11-02":"2026-12-04"].spread_pips   # last month before the candle spread regime change (2026-12-07)
    hrs = sorted(set(L.t.dt.hour))
    cm = float(ref[ref.index.hour.isin(hrs) & (ref.index.dayofweek < 5)].median())
    markup[ins] = float(L.sp.median() - cm); live_med[ins] = float(L.sp.median())
    live_by_hour[ins] = L.groupby(L.t.dt.hour).sp.median().round(2).to_dict()
print("markup", markup, flush=True)

def scenario(leg, secs, fam):
    g = build(leg, secs).copy()
    cost0 = g.spr_cost[g.day >= "2021-01-01"].mean()
    extra = SLIP + (markup[LEGS[leg]] if fam == "R" else 0.0)
    g["cost"] = g.spr_cost + extra
    g["net_pips"] = g.mid_pips - g.cost
    g["on"] = E.switch_on(g.assign(pair=g.pair), cost0 + extra)
    ins = LEGS[leg]
    g["usd_lot"] = g.net_pips * 100000 * PIP[ins] / (g.bid_out if leg == "yen_short" else 1.0)
    g["exit_time"] = g.t_out.dt.tz_localize(None); g["entry_time"] = g.t_in.dt.tz_localize(None)
    return g[g.on].reset_index(drop=True)

def per(t, name):
    return R.period(t, name)[0]

def summ(x):
    if len(x) < 3: return "n/a"
    _, lo, hi = R.ci_mean(x.net_pips)
    return f"{x.net_pips.mean():+.2f} [{lo:+.2f}, {hi:+.2f}] n={len(x)}"

res, rules_out = {}, {}
cols = DELAYS + ["m1"]
for fam in ("Q", "R"):
    for leg in LEGS:
        for d in cols: res[(fam, leg, d)] = scenario(leg, d, fam)
md = []
lab = lambda d: "1 min (M1)" if d == "m1" else f"{d} s"
for leg in LEGS:
    md.append(f"\n### {leg}: net pips per trade [90% CI], OOS 2021-01 to 2026-11-13, safety switch ON\n")
    md.append("| Fill delay | trades | spread cost (pips, half-spreads in+out) | Q: quotes, no slippage | Q + 0.2 slip | R: + live-vs-Nov-candle gap + 0.2 slip |\n|---|---|---|---|---|---|")
    for d in cols:
        q, r_ = res[("Q", leg, d)], res[("R", leg, d)]
        p, pr = per(q, "OOS 2021-2026"), per(r_, "OOS 2021-2026")
        q0 = p.assign(net_pips=p.net_pips + SLIP)
        md.append(f"| {lab(d)} | {len(p)} | {p.spr_cost.mean():.2f} | {summ(q0)} | {summ(p)} | {summ(pr)} |")
for fam, nm in (("Q", "Q + 0.2 slip (OANDA candle quotes)"), ("R", "R: candle spread + (live now minus Nov-2026 candle) + 0.2 slip")):
    for leg in LEGS:
        md.append(f"\n### {leg} by period, {nm}: net pips per trade (n)\n")
        md.append("| Period | " + " | ".join(lab(d) for d in cols) + " |\n|---|" + "---|" * len(cols))
        for y in [2021, 2022, 2023, 2024, 2025, 2026]:
            md.append(f"| {y} | " + " | ".join((lambda t: f"{t.net_pips.mean():+.2f} ({len(t)})" if len(t) else "n/a")(res[(fam, leg, d)][res[(fam, leg, d)].entry_time.dt.year == y]) for d in cols) + " |")
        for pn in ("OOS 2021-2026", "OOS excl. 2022", "2023 onward"):
            md.append(f"| {pn} | " + " | ".join((lambda t: f"{t.net_pips.mean():+.2f} ({len(t)})")(per(res[(fam, leg, d)], pn)) for d in cols) + " |")

def breakeven(t): return (t.net_pips + t.cost).mean()
RJ = {}
for fam in ("Q", "R"):
    for d in DELAYS:
        both = pd.concat([res[(fam, l, d)].assign(tag=l) for l in LEGS], ignore_index=True).sort_values("entry_time")
        po = per(both, "OOS 2021-2026")
        dd = R.metrics(po, (R.END - pd.Timestamp("2021-01-01")).days / 365.25, 0.3)["dd_usd"]
        pl = R.bootstrap(po, 0.3, "W", n=5000)["p_loss"]
        for leg in LEGS:
            t = res[(fam, leg, d)]
            t0, t1, t2 = per(t, "OOS 2021-2026"), per(t, "OOS excl. 2022"), per(t, "2023 onward")
            _, lo, _ = R.ci_mean(t0.net_pips)
            be, bc = breakeven(t0), t0.cost.mean()
            RJ[f"{fam}|{leg}|{d}"] = [(f"(1) edge >= 0.8 pip", t0.net_pips.mean() >= 0.8, f"{t0.net_pips.mean():+.2f}"),
                ("(2a) > 0 excl. 2022", t1.net_pips.mean() > 0, f"{t1.net_pips.mean():+.2f}"),
                ("(2b) > 0 from 2023", t2.net_pips.mean() > 0, f"{t2.net_pips.mean():+.2f}"),
                ("(3) CI90 lower > 0", lo > 0, f"{lo:+.2f}"),
                ("(4) break-even >= 1.5x cost", be >= 1.5 * bc, f"{be:.2f} vs {bc:.2f} ({be / bc:.1f}x)"),
                ("portfolio max DD < $1,500 @0.3 lot", dd < 1500, f"${dd:,.0f}"),
                ("portfolio P(losing year) < 30%", pl < 0.30, f"{pl * 100:.0f}%")]
for fam, nm in (("Q", "Q + 0.2 slip (OANDA candle quotes)"), ("R", "R: candle spread + (live now minus Nov-2026 candle) + 0.2 slip")):
    for leg in LEGS:
        md.append(f"\n### Go rules, {leg}, {nm} (value; PASS/FAIL)\n")
        md.append("| Rule | " + " | ".join(lab(d) for d in DELAYS) + " |\n|---|" + "---|" * len(DELAYS))
        for i in range(7):
            md.append(f"| {RJ[f'{fam}|{leg}|0'][i][0]} | " + " | ".join(f"{'PASS' if RJ[f'{fam}|{leg}|{d}'][i][1] else 'FAIL'} ({RJ[f'{fam}|{leg}|{d}'][i][2]})" for d in DELAYS) + " |")
        md.append("| **leg verdict (rules 1-4)** | " + " | ".join("**GO**" if all(x[1] for x in RJ[f'{fam}|{leg}|{d}'][:5]) else "**NO-GO**" for d in DELAYS) + " |")
md.append("\nMarkup used (pips round trip, live median spread minus candle spread at same minutes): " + json.dumps({k: round(v, 2) for k, v in markup.items()}))
md.append("Live median quoted spread (pips): " + json.dumps({k: round(v, 2) for k, v in live_med.items()}))
open("out/rescore.md", "w").write("\n".join(md))
json.dump({k: [(a, bool(b), c) for a, b, c in v] for k, v in RJ.items()}, open("out/rescore.json", "w"), indent=1)
print("\n".join(md))
