"""Rebuild every evaluated variant and print a clean table (re-display only: no new trials, HOLDOUT not re-run)."""
import json
from engine import *
from strategies import *
d = load_all(); SIG = to_exec(ewm_vol(closes()))
N_TRIALS = sum(1 for _ in open(TRIALS)) - 1
f = riskoff_filter("audjpy100"); fs = riskoff_filter("spx200")
pc5 = pair_carry(5, 0.005); tb = trend_breakout(MAJ9, 100, 50)
combo = port_scale(0.5 * pc5 + 0.5 * tb, closes(), 0.10).reindex(columns=PAIRS).fillna(0)
T = dict(trail=True, stop_k=5.0); F5 = dict(trail=False, stop_k=5.0); F10 = dict(trail=False, stop_k=10.0)
MR = dict(stop_k=3.0, trail=False, risk_per_trade=0.005, lock_days=0)
V = [
 ("1 Trend MA 50/200, 9 majors", trend_ma(MAJ9, 50, 200), T),
 ("1 Trend MA 20/100, 9 majors", trend_ma(MAJ9, 20, 100), T),
 ("1 Trend TSMOM 3/6/12m, 9 majors", trend_tsmom(MAJ9, (63, 126, 252)), T),
 ("1 Trend TSMOM 12m, 9 majors", trend_tsmom(MAJ9, (252,)), T),
 ("1 Trend breakout 100/50, 9 majors", tb, T),
 ("1 Trend breakout 100/50, 9 majors, 10-sigma stop", tb, dict(trail=True, stop_k=10.0)),
 ("1 Trend breakout 55/20, 9 majors", trend_breakout(MAJ9, 55, 20), T),
 ("1 Trend MA 50/200, 28 pairs", trend_ma(G8_ALL, 50, 200), T),
 ("1 Trend MA 20/100, 28 pairs", trend_ma(G8_ALL, 20, 100), T),
 ("1 Trend TSMOM 3/6/12m, 28 pairs", trend_tsmom(G8_ALL, (63, 126, 252)), T),
 ("1 Trend TSMOM 12m, 28 pairs", trend_tsmom(G8_ALL, (252,)), T),
 ("1 Trend breakout 100/50, 28 pairs", trend_breakout(G8_ALL, 100, 50), T),
 ("1 Trend breakout 55/20, 28 pairs", trend_breakout(G8_ALL, 55, 20), T),
 ("2 Carry XS top3/bottom3 vs USD", xs_book(carry_score(1), 3, 3), F5),
 ("2 Carry XS top2/bottom2 vs USD", xs_book(carry_score(1), 2, 2), F5),
 ("2 Carry XS 3/3 + SPX<200d off", xs_book(carry_score(1), 3, 3).mul(fs, axis=0), F5),
 ("2 Carry XS 3/3 + AUDJPY<100d off", xs_book(carry_score(1), 3, 3).mul(f, axis=0), F5),
 ("2 Carry XS 3/3 + AUDJPY off, 10-sigma stop", xs_book(carry_score(1), 3, 3).mul(f, axis=0), F10),
 ("2 Pair carry net of markup, top 3 crosses", pair_carry(3, 0.005), F5),
 ("2 Pair carry net of markup, top 5 crosses", pc5, F5),
 ("2 Pair carry top 3 + AUDJPY off", pair_carry(3, 0.005).mul(f, axis=0), F5),
 ("2 Pair carry top 5 + AUDJPY off", pc5.mul(f, axis=0), F5),
 ("3 XS momentum 12-1m", xs_book(mom_score(252, 21), 3, 3), F5),
 ("3 XS momentum 3m", xs_book(mom_score(63, 0), 3, 3), F5),
 ("3 XS value (5y reversal)", xs_book(value_score(1260), 3, 3), F5),
 ("4 Combo pair carry 5 + breakout 100/50", combo, F10),
 ("5 Mean rev 3d z>2 hold 5, 9 majors", mean_reversion(MAJ9, 3, 2.0, 5), MR),
 ("5 Mean rev 3d z>2 hold 5, 28 pairs", mean_reversion(G8_ALL, 3, 2.0, 5), MR),
 ("5 Mean rev 1d z>2.5 hold 3, 28 pairs", mean_reversion(G8_ALL, 1, 2.5, 3), MR),
]
VALIDATED = {"1 Trend breakout 100/50, 9 majors, 10-sigma stop", "2 Carry XS 3/3 + AUDJPY off, 10-sigma stop",
             "2 Pair carry net of markup, top 5 crosses", "4 Combo pair carry 5 + breakout 100/50"}
HOLD = {"4 Combo pair carry 5 + breakout 100/50": dict(cagr=0.0019, note="logged run")}
rows = []
for name, Wc, kw in V:
    W = to_exec(Wc)
    r = {"idea": name}
    for per in ["DESIGN", "VALIDATION"]:
        if per == "VALIDATION" and name not in VALIDATED:
            continue
        res, _ = run(name, kw, W, per, log=False, sigma=SIG, **kw)
        m = metrics(res, N_TRIALS)
        r[per] = {k: (float(v) if not isinstance(v, pd.Series) else {str(i.year if per else i): float(x) for i, x in v.items()})
                  for k, v in m.items() if k not in ("mret",)}
    rows.append(r)
    m = r["DESIGN"]
    print(f"{name:48s} {m['cagr']*100:6.2f} {m['vol']*100:5.1f} {m['sharpe']:5.2f} {m['maxdd']*100:6.1f} {m['trades_py']:6.1f} "
          f"{m['fin_py']*100:5.2f} {m['markup_py']*100:5.2f} t={m['t_month']:5.2f} yrs+={m['pos_years']*100:3.0f}% BE={m['be_mult']:5.2f}"
          + (f" | VAL {r['VALIDATION']['cagr']*100:6.2f} DD {r['VALIDATION']['maxdd']*100:6.1f}" if "VALIDATION" in r else ""), flush=True)
json.dump({"n_trials": N_TRIALS, "rows": rows}, open("table.json", "w"), indent=1)
