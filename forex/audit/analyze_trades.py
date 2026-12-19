"""Audit numbers from one judge run folder (trades.csv, equity_daily.csv, summary.json).

    python analyze_trades.py <results/label>

Prints: per-trade-type stats (count, win rate, gross pips, cost, net), per-year results, leverage at entry,
stop hits, streaks, dependence on the best trades, Sharpe-like numbers. Writes analysis.json next to the inputs.
"""
import json, os, sys

import numpy as np
import pandas as pd

d = sys.argv[1]
tr = pd.read_csv(os.path.join(d, "trades.csv"), parse_dates=["entry_time_utc", "exit_time_utc"])
eq = pd.read_csv(os.path.join(d, "equity_daily.csv"), parse_dates=["time_utc"]).set_index("time_utc")["account_value"]
summ = json.load(open(os.path.join(d, "summary.json")))
tr["kind"] = tr.tag.str.split(" ").str[0]
pip = np.where(tr.market == "USDJPY", 0.01, 0.0001)
tr["gross_pips"] = np.where(tr.side == "long", tr.exit_price - tr.entry_price, tr.entry_price - tr.exit_price) / pip
# the entry/exit prices include the spread: add it back to get the pure price move, in pips
spread_pips = np.where(tr.market == "USDJPY", 0.1, 0.1)
notional = np.where(tr.market == "USDJPY", tr.units, tr.units * tr.entry_price)
eq_before = eq.reindex(tr.entry_time_utc, method="ffill").to_numpy()
tr["leverage"] = notional / eq_before
tr["cost_usd"] = tr.commission_usd + tr.financing_usd
tr["year"] = tr.entry_time_utc.dt.year

out = {"summary": summ["overall"]}
print(f"== {d}")
o = summ["overall"]
print(f"end ${o['end_value']:,.0f}  CAGR {o['cagr']*100:+.1f}%  maxDD {o['max_drawdown']*100:.1f}%  "
      f"Calmar {o['calmar']:.2f}  trades {o['trades']}  dead={summ['account_dead']}  cut={summ['orders_cut_by_leverage_cap']}")

print("\nper trade type:")
rows = []
for k, g in tr.groupby("kind"):
    r = dict(kind=k, n=len(g), win=(g.net_result_usd > 0).mean(), pips_avg=g.gross_pips.mean(),
             pips_med=g.gross_pips.median(), stops=(g.reason == "stop").sum(),
             lev_avg=g.leverage.mean(), lev_max=g.leverage.max(), net_usd=g.net_result_usd.sum(),
             comm_usd=g.commission_usd.sum())
    rows.append(r)
    print(f"  {k:10s} n={r['n']:5d} win={r['win']*100:5.1f}%  avg move after spread {r['pips_avg']:+6.2f} pips "
          f"(median {r['pips_med']:+.1f})  stops={r['stops']:3d}  leverage avg {r['lev_avg']:.1f}x max {r['lev_max']:.1f}x  "
          f"net ${r['net_usd']:,.0f}  commission ${r['comm_usd']:,.0f}")
out["by_kind"] = rows

print("\nper year, net USD by trade type (and trade counts):")
py = tr.pivot_table(index="year", columns="kind", values="net_result_usd", aggfunc="sum").fillna(0).round(0)
pc = tr.pivot_table(index="year", columns="kind", values="net_result_usd", aggfunc="count").fillna(0).astype(int)
pp = tr.pivot_table(index="year", columns="kind", values="gross_pips", aggfunc="mean").round(2)
print(py.join(pc, rsuffix="_n").to_string())
print("\nmean pips per trade (after the 0.1 pip spread, before commission) by year:")
print(pp.to_string())
out["by_year_net"] = py.reset_index().to_dict("records")
out["by_year_pips"] = pp.reset_index().to_dict("records")

# yearly account returns from the equity curve
ye = eq.groupby(eq.index.year).last()
start = pd.Series([10000.0], index=[ye.index[0] - 1])
yr = pd.concat([start, ye]).pct_change().dropna()
print("\naccount return by calendar year:", ", ".join(f"{y}: {v*100:+.1f}%" for y, v in yr.items()))
out["year_returns"] = {int(k): float(v) for k, v in yr.items()}

# streaks (by close order) and outlier dependence
w = (tr.sort_values("exit_time_utc").net_result_usd > 0).to_numpy()
def longest(x, val):
    best = cur = 0
    for v in x:
        cur = cur + 1 if v == val else 0
        best = max(best, cur)
    return best
print(f"\nwin rate {w.mean()*100:.1f}%  longest win streak {longest(w, True)}  longest losing streak {longest(w, False)}")
# dependence on the best trades, in log-return terms (each trade's net result / account before it)
tr["ret"] = tr.net_result_usd / eq_before
lr = np.log1p(tr.ret.clip(lower=-0.99))
tot = lr.sum()
srt = np.sort(lr.to_numpy())[::-1]
for pct in (1, 5, 10):
    k = max(1, int(len(srt) * pct / 100))
    rest = srt[k:].sum()
    print(f"  without the best {pct:2d}% of trades ({k}): growth factor x{np.exp(rest):.2f} instead of x{np.exp(tot):.2f}")
out["growth_without_top"] = {p: float(np.exp(srt[max(1, int(len(srt)*p/100)):].sum())) for p in (1, 5, 10)}

# daily return stats
dr = eq.pct_change().dropna()
dr = dr[dr != 0]
print(f"\ndaily: worst {dr.min()*100:.1f}%  best {dr.max()*100:.1f}%  "
      f"days < -5%: {(dr < -0.05).sum()}  trade worst {tr.ret.min()*100:.1f}%  trade best {tr.ret.max()*100:.1f}%")
out["worst_trade_pct"] = float(tr.ret.min())
out["best_trade_pct"] = float(tr.ret.max())
json.dump(out, open(os.path.join(d, "analysis.json"), "w"), indent=1, default=float)
tr.to_csv(os.path.join(d, "trades_annotated.csv"), index=False)
