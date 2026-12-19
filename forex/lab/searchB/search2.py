from engine import *
from strategies import *
d = load_all(); SIG = to_exec(ewm_vol(closes()))
def ev(name, params, Wc, period="DESIGN", **kw):
    kw.setdefault("stop_k", 5.0); kw.setdefault("trail", False)
    res, m = run(name, params | kw, to_exec(Wc), period, sigma=SIG, **kw)
    print(f"{name:34s} {period[:3]} {fmt(m)}", flush=True); return res, m
f = riskoff_filter("audjpy100")
ev("pair_carry_n3", {"n": 3, "min_net": 0.005}, pair_carry(3, 0.005))
ev("pair_carry_n5", {"n": 5, "min_net": 0.005}, pair_carry(5, 0.005))
ev("pair_carry_n3_audjpy100", {"n": 3, "min_net": 0.005, "filter": "audjpy100"}, pair_carry(3, 0.005).mul(f, axis=0))
ev("pair_carry_n5_audjpy100", {"n": 5, "min_net": 0.005, "filter": "audjpy100"}, pair_carry(5, 0.005).mul(f, axis=0))
ev("trend_breakout100_50_maj9_stop10", {"in": 100, "out": 50}, trend_breakout(MAJ9, 100, 50), stop_k=10.0, trail=True)
ev("carry_xs3_audjpy100_stop10", {"n": 3}, xs_book(carry_score(1), 3, 3).mul(f, axis=0), stop_k=10.0)
