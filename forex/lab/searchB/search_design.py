"""DESIGN-period search. Every evaluation is logged to trials.csv."""
import sys
from engine import *
import engine
from strategies import *
d = load_all(); SIG = sigma_exec()

def ev(name, params, Wclose, period="DESIGN", **kw):
    kw.setdefault("sigma", SIG); kw.setdefault("stop_k", 5.0); kw.setdefault("trail", True)
    res, m = run(name, params | {k: v for k, v in kw.items() if k != "sigma"}, to_exec(Wclose), period, **kw)
    print(f"{name:34s} {period[:3]} {fmt(m)}", flush=True)
    return res, m

U = {"maj9": MAJ9, "g8all": G8_ALL}
which = sys.argv[1] if len(sys.argv) > 1 else "all"
if which in ("trend",):
    for un, univ in U.items():
        ev(f"trend_ma50_200_{un}", {"fast": 50, "slow": 200}, trend_ma(univ, 50, 200))
        ev(f"trend_ma20_100_{un}", {"fast": 20, "slow": 100}, trend_ma(univ, 20, 100))
        ev(f"trend_tsmom_3_6_12_{un}", {"lb": [63, 126, 252]}, trend_tsmom(univ, (63, 126, 252)))
        ev(f"trend_tsmom_12_{un}", {"lb": [252]}, trend_tsmom(univ, (252,)))
        ev(f"trend_breakout100_50_{un}", {"in": 100, "out": 50}, trend_breakout(univ, 100, 50))
        ev(f"trend_breakout55_20_{un}", {"in": 55, "out": 20}, trend_breakout(univ, 55, 20))
if which in ("carry", "all"):
    cs = carry_score(1)
    W = xs_book(cs, 3, 3)
    ev("carry_xs3", {"n": 3, "filter": None}, W, trail=False)
    ev("carry_xs3_spx200", {"n": 3, "filter": "spx200"}, W.mul(riskoff_filter("spx200"), axis=0), trail=False)
    ev("carry_xs3_audjpy100", {"n": 3, "filter": "audjpy100"}, W.mul(riskoff_filter("audjpy100"), axis=0), trail=False)
    ev("carry_xs2", {"n": 2, "filter": None}, xs_book(cs, 2, 2), trail=False)
if which in ("xs", "all"):
    ev("mom_xs_12_1", {"L": 252, "skip": 21, "n": 3}, xs_book(mom_score(252, 21), 3, 3), trail=False)
    ev("mom_xs_3", {"L": 63, "skip": 0, "n": 3}, xs_book(mom_score(63, 0), 3, 3), trail=False)
    ev("value_xs_5y", {"L": 1260, "n": 3}, xs_book(value_score(1260), 3, 3), trail=False)
if which in ("mr", "all"):
    for un, univ in U.items():
        ev(f"mr_3d_z2_h5_{un}", {"n": 3, "z": 2.0, "hold": 5, "risk": 0.005, "stop": 3}, mean_reversion(univ, 3, 2.0, 5),
           stop_k=3.0, trail=False, risk_per_trade=0.005, lock_days=0)
    ev("mr_1d_z2.5_h3_g8all", {"n": 1, "z": 2.5, "hold": 3, "risk": 0.005, "stop": 3}, mean_reversion(G8_ALL, 1, 2.5, 3),
       stop_k=3.0, trail=False, risk_per_trade=0.005, lock_days=0)
