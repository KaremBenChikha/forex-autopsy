"""Rerun Claude's strategy, judge unmodified, under other trading costs.

For each scenario: a data folder whose price files are symlinks to data_histdata and whose markets.csv has the new
spread and commission for EURUSD and USDJPY, plus a small wrapper strategy that loads the repo's claude.py and
sets its SPREAD / COMMISSION constants to the same costs (its safety switch counts paper results after costs, so a
real trader would feed it his real costs). Slippage is modelled as extra spread: the judge charges the spread once per
round trip, so "spread" here = quoted spread + slippage on both legs.

    python cost_sweep.py [--period unseen|train]
"""
import os, subprocess, sys

import pandas as pd

FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
B = FOREX
SRC = f"{B}/data_histdata"
period = sys.argv[sys.argv.index("--period") + 1] if "--period" in sys.argv else "unseen"
ARGS = ["--from", "2021-01-01", "--to", "2026-11-28"] if period == "unseen" else ["--to", "2021-01-01"]

# name: (round-trip spread+slippage in pips, commission USD per lot round trip, size multiplier or None)
SCEN = {
    "author_0.1pip_3.5usd": (0.1, 3.5),
    "ecn_0.1pip_7usd": (0.1, 7.0),
    "ecn_0.3pip_7usd": (0.3, 7.0),
    "ecn_0.5pip_7usd": (0.5, 7.0),
    "ecn_0.8pip_7usd": (0.8, 7.0),
    "retail_1.0pip_0usd": (1.0, 0.0),
    "retail_1.2pip_0usd": (1.2, 0.0),
    "retail_1.5pip_0usd": (1.5, 0.0),
    "retail_2.0pip_0usd": (2.0, 0.0),
}

WRAP = '''import importlib.util as _u
_s = _u.spec_from_file_location("claude_orig", {orig!r})
_m = _u.module_from_spec(_s); _s.loader.exec_module(_m)
_m.SPREAD = {{"USDJPY": {jpy!r}, "EURUSD": {eur!r}}}
_m.COMMISSION = {comm!r} / 100000.0
NAME, TF, DATA, on_bar = _m.NAME + " [costs {name}]", _m.TF, _m.DATA, _m.on_bar
'''

rows = []
mk = pd.read_csv(f"{SRC}/markets.csv")
for name, (pips, comm) in SCEN.items():
    d = f"{B}/audit/scenarios/{name}"
    os.makedirs(d, exist_ok=True)
    for f in ("EURUSD_M5.csv", "USDJPY_M5.csv", "fx_daily.csv"):
        if not os.path.lexists(f"{d}/{f}"):
            os.symlink(f"{SRC}/{f}", f"{d}/{f}")
    m = mk.copy()
    m.loc[m.market == "EURUSD", "spread_fixed"] = pips * 0.0001
    m.loc[m.market == "USDJPY", "spread_fixed"] = pips * 0.01
    m.loc[m.market.isin(["EURUSD", "USDJPY"]), "commission_usd_per_lot"] = comm
    m.to_csv(f"{d}/markets.csv", index=False)
    with open(f"{d}/strategy.py", "w") as fh:
        fh.write(WRAP.format(orig=f"{B}/repo/strategies/claude.py", jpy=pips * 0.01, eur=pips * 0.0001, comm=comm, name=name))
    out = f"{B}/results/costs_{period}/{name}"
    os.makedirs(out, exist_ok=True)
    r = subprocess.run([sys.executable, "-I", f"{B}/repo/judge.py", "run", f"{d}/strategy.py", "--data", d,
                        "--out", out, "--no-log"] + ARGS, capture_output=True, text=True, cwd=out)
    import json
    s = json.load(open(f"{out}/strategy/summary.json"))["overall"]
    rows.append(dict(scenario=name, pips=pips, comm=comm, end=round(s["end_value"]), cagr=round(s["cagr"] * 100, 1),
                     maxdd=round(s["max_drawdown"] * 100, 1), calmar=round(s["calmar"], 2), trades=s["trades"]))
    print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(f"{B}/results/costs_{period}/sweep.csv", index=False)
print(pd.DataFrame(rows).to_string(index=False))
