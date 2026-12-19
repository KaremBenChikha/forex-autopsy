"""Render the numbers of the audit as markdown tables: others/out/tables.md (pasted into OTHERS.md).
Reads results/others_* (judge runs), others/out/realistic.json, others/out/judge_oanda_costs.json."""
import json
import os

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
R = json.load(open(f"{ROOT}/others/out/realistic.json"))
J = json.load(open(f"{ROOT}/others/out/judge_oanda_costs.json"))
CLAIM = {"chatgpt": {"train": (34170, 14.7, 34.0, 747), "oos": (20619, 13.0, 38.8, 619)},
         "gemini": {"train": (229104, 41.8, 34.0, 921), "oos": (85956, 43.9, 55.9, 713)},
         "grok": {"train": (26220, 11.4, 18.6, 187), "oos": (20811, 13.2, 14.3, 130)}}
UNIT = {"SPX500_USD": "pt", "DE30_EUR": "pt", "JP225_USD": "pt", "NAS100_USD": "pt", "XAU_USD": "USD/oz"}
L = []


def judge(label, s):
    js = json.load(open(f"{ROOT}/results/{label}/{s}/summary.json"))
    return js["overall"]


def yearly(label, s):
    eq = pd.read_csv(f"{ROOT}/results/{label}/{s}/equity_daily.csv")
    ye = eq.groupby(eq.time_utc.str[:4]).account_value.last()
    prev = ye.shift(1)
    prev.iloc[0] = 10_000.0
    return (ye / prev - 1) * 100


for s in ("chatgpt", "gemini", "grok"):
    L.append(f"\n## {s}\n\n### Judge, unmodified strategy and judge, OANDA bid data\n")
    L.append("| Run | End value | %/yr | Max DD | Calmar | Trades |\n|---|---|---|---|---|---|")
    for per, label in (("train", f"others_train_{s}"), ("oos", f"others_oos_{s}")):
        c = CLAIM[s][per]
        o = judge(label, s)
        L.append(f"| {per} claimed | ${c[0]:,} | {c[1]:+.1f}% | {c[2]:.1f}% | {c[1] / c[2]:.2f} | {c[3]} |")
        L.append(f"| {per} reproduced | ${o['end_value']:,.0f} | {o['cagr'] * 100:+.1f}% | {o['max_drawdown'] * 100:.1f}% | "
                 f"{o['calmar']:.2f} | {o['trades']} |")
    o = J[s]["judge_oanda_costs"]
    L.append(f"| oos, author sizing, OANDA costs + financing | ${o['end_value']:,.0f} | {o['cagr'] * 100:+.1f}% | "
             f"{o['max_drawdown'] * 100:.1f}% | {o['calmar']:.2f} | {o['trades']} |")
    y = yearly(f"others_oos_{s}", s)
    L.append("\nJudge OOS by calendar year (author sizing, compounding): " +
             ", ".join(f"{k} {v:+.1f}%" for k, v in y.items()))
    L.append(f"\nAuthor's trade size in the OOS run: median {J[s]['author_size_x_median']:.1f}x the account, max "
             f"{J[s]['author_size_x_max']:.1f}x; {J[s]['trades_over_oanda_margin']} of {J[s]['trades']} trades exceed "
             "OANDA Canada's margin limit for the instrument.")

    L.append("\n### Measured OANDA spread (ask open minus bid open), 2021-01 to 2026-11\n")
    L.append("| Instrument | Unit | At this strategy's fill minutes (median) | p90 | n | All hours median | All hours p90 |")
    L.append("|---|---|---|---|---|---|---|")
    for ins, v in R[s]["spreads"].items():
        L.append(f"| {ins} | {UNIT[ins]} | {v['fill_median']:.2f} | {v['fill_p90']:.2f} | {v['n']} | "
                 f"{v['all_hours_median']:.2f} | {v['all_hours_p90']:.2f} |")

    L.append("\n### Realistic rerun, OOS 2021-01-01 to 2026-11-27, $10,000, fixed $10,000 notional a trade (1x)\n")
    L.append("| Fill | Cost | Financing | Trades | Net bp/trade [90% CI] | Net pts/trade | Win | Stops | USD/yr | %/yr | "
             "Max DD USD (% of $10k) | Financing USD total |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for key, st in R[s]["runs"].items():
        d, mode, fin = key.split("_")
        lo, hi = st["bp_ci90"]
        L.append(f"| {d[1:]} min late | {'measured flat spread' if mode == 'flat' else 'candle bid/ask'} | "
                 f"{'on' if fin == 'fin' else 'off'} | {st['trades']} | {st['net_bp']:+.1f} [{lo:+.1f}, {hi:+.1f}] | "
                 f"{st['net_pts']:+.2f} | {st['win'] * 100:.0f}% | {st['stops']} | {st['usd_yr']:+,.0f} | "
                 f"{st['pct_yr']:+.1f}% | {st['max_dd_usd']:,.0f} ({st['max_dd_pct_start']:.1f}%) | "
                 f"{st['financing_total']:,.0f} |")
    base = R[s]["runs"]["d1_flat_fin"]
    L.append("\nBase case (1 minute late, measured flat spread, financing on) by market:\n")
    L.append("| Instrument | Trades | Net bp/trade | Net pts/trade | USD total |\n|---|---|---|---|---|")
    for ins, v in base["by_market"].items():
        L.append(f"| {ins} | {v['trades']} | {v['net_bp']:+.1f} | {v['net_pts']:+.2f} | {v['usd']:+,.0f} |")
    L.append("\nBase case by calendar year (of exit):\n")
    L.append("| Year | Trades | Net bp/trade | USD | % of $10k | of which financing USD |\n|---|---|---|---|---|---|")
    for r in base["by_year"]:
        L.append(f"| {r['year']} | {r['trades']} | {r['net_bp']:+.1f} | {r['usd']:+,.0f} | {r['pct']:+.1f}% | "
                 f"{-r['financing']:,.0f} |")
    g = R[s]["cost_grid"]
    L.append("\nCost grid (1 min late, financing on): flat spread as a multiple of the measured one -> USD total "
             "over the period: " + ", ".join(f"{k}x {v['usd']:+,.0f}" for k, v in g.items()))
    L.append(f"\nBreak-even: {R[s]['break_even_mult']} x the measured spread (all instruments scaled together).")
    for ins in R[s]["spreads"]:
        ks = sorted(g, key=float)
        be = None
        for a, b in zip(ks, ks[1:]):
            ua, ub = g[a]["by_ins"].get(ins, 0), g[b]["by_ins"].get(ins, 0)
            if ua > 0 >= ub:
                be = float(a) + (float(b) - float(a)) * ua / (ua - ub)
                break
        if be is None:
            be = 0.0 if g[ks[0]]["by_ins"].get(ins, 0) <= 0 else f">{ks[-1]}"
        sp = R[s]["spreads"][ins]["fill_median"]
        txt = f"{be:.2f}x = {be * sp:.2f} {UNIT[ins]}" if isinstance(be, float) else f"{be}x"
        L.append(f"- {ins}: break-even {txt} (measured {sp:.2f})")

open(f"{ROOT}/others/out/tables.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
