"""Final candidate (nearest miss): combo of net-of-markup pair carry (n=5) and MAJ9 breakout 100/50, 10% vol target.
DESIGN and VALIDATION re-displayed (already logged); HOLDOUT run exactly once and logged."""
import sys, json
from engine import *
from strategies import *
d = load_all(); SIG = to_exec(ewm_vol(closes()))
n_trials = sum(1 for _ in open(TRIALS)) - 1 + 1  # include this holdout run
pc = pair_carry(5, 0.005); tb = trend_breakout(MAJ9, 100, 50)
combo = port_scale(0.5 * pc + 0.5 * tb, closes(), 0.10).reindex(columns=PAIRS).fillna(0)
W = to_exec(combo)
name = "combo_paircarry5_breakout100"; params = {"parts": ["pair_carry_n5", "trend_breakout100_50_maj9"], "stop_k": 10.0, "trail": False}
out = {}
for per in ["DESIGN", "VALIDATION", "HOLDOUT"]:
    res, m = run(name, params, W, per, allow_holdout=(per == "HOLDOUT"), log=(per == "HOLDOUT"), sigma=SIG, stop_k=10.0, trail=False)
    m = metrics(res, n_trials)
    out[per] = (res, m)
    print(per, fmt(m), f"t_hair {m['t_hair']:.2f}")
    print("  years:", {str(k.year): round(v * 100, 1) for k, v in m["yret"].items()})
# whole-sample stats (design+validation+holdout as one run, for 70% years and t-stat)
res, m = run(name + "|full", params, W, "DESIGN", log=False, sigma=SIG, stop_k=10.0, trail=False) if False else (None, None)
