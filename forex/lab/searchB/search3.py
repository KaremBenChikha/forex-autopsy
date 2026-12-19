from engine import *
from strategies import *
import sys
d = load_all(); SIG = to_exec(ewm_vol(closes()))
def ev(name, params, Wc, period="DESIGN", **kw):
    kw.setdefault("stop_k", 10.0); kw.setdefault("trail", False)
    res, m = run(name, params | kw, to_exec(Wc), period, sigma=SIG, allow_holdout=(period == "HOLDOUT"), **kw)
    print(f"{name:34s} {period[:3]} {fmt(m)}", flush=True); return res, m
pc = pair_carry(5, 0.005); tb = trend_breakout(MAJ9, 100, 50)
combo = (0.5 * pc + 0.5 * tb)
combo = port_scale(combo, closes(), 0.10).reindex(columns=PAIRS).fillna(0)
f = riskoff_filter("audjpy100")
C = {"combo_paircarry5_breakout100": (combo, {"parts": ["pair_carry_n5", "trend_breakout100_50_maj9"]}, dict()),
     "pair_carry_n5": (pc, {"n": 5, "min_net": 0.005}, dict(stop_k=5.0)),
     "carry_xs3_audjpy100_stop10": (xs_book(carry_score(1), 3, 3).mul(f, axis=0), {"n": 3}, dict()),
     "trend_breakout100_50_maj9_stop10": (tb, {"in": 100, "out": 50}, dict(trail=True))}
for per in sys.argv[1:]:
    for name, (W, p, kw) in C.items():
        if per == "DESIGN" and name != "combo_paircarry5_breakout100":
            continue
        if per == "HOLDOUT" and name != "combo_paircarry5_breakout100":
            continue
        ev(name, p, W, per, **kw)
