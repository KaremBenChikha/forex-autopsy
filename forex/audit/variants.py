"""A few more runs of the unmodified judge, through wrapper strategies (the repo is never edited):

  size1_author     SIZE_TIMES = 1.0 (the size Claude chose itself), author costs. README claims +14.7%, DD 10.3%.
  size1_ecn        SIZE_TIMES = 1.0, 0.5 pip spread+slippage, $7 per lot.
  size1_retail     SIZE_TIMES = 1.0, 1.0 pip spread+slippage, no commission.
  no_yen_buy       author size and costs, the yen buy removed (it is flat out of sample).

All on the unseen years, data_histdata.
"""
import json, os, subprocess, sys

FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
B = FOREX
ORIG = f"{B}/repo/strategies/claude.py"
HEAD = f'''import importlib.util as _u
_s = _u.spec_from_file_location("claude_orig", {ORIG!r})
_m = _u.module_from_spec(_s); _s.loader.exec_module(_m)
'''
TAIL = "NAME, TF, DATA, on_bar = _m.NAME, _m.TF, _m.DATA, _m.on_bar\n"


def size(times):
    return f"_m.SIZE = 629.0 * {times}\n_m.LIMIT_PCT = 1000.0 * {times}\n"


def costs(pips, comm):
    return (f'_m.SPREAD = {{"USDJPY": {pips * 0.01!r}, "EURUSD": {pips * 0.0001!r}}}\n'
            f"_m.COMMISSION = {comm} / 100000.0\n")


V = {
    "size1_author": (size(1.0), "author_0.1pip_3.5usd"),
    "size1_ecn": (size(1.0) + costs(0.5, 7.0), "ecn_0.5pip_7usd"),
    "size1_retail": (size(1.0) + costs(1.0, 0.0), "retail_1.0pip_0usd"),
    "no_yen_buy": ("_m.TRADES = [t for t in _m.TRADES if t[0] != 'yen_buy']\n", "author_0.1pip_3.5usd"),
}
for name, (patch, data) in V.items():
    d = f"{B}/audit/scenarios/{data}"
    sp = f"{B}/audit/scenarios/variant_{name}.py"
    with open(sp, "w") as fh:
        fh.write(HEAD + patch + TAIL)
    out = f"{B}/results/variants/{name}"
    os.makedirs(out, exist_ok=True)
    subprocess.run([sys.executable, "-I", f"{B}/repo/judge.py", "run", sp, "--data", d, "--out", out, "--no-log",
                    "--from", "2021-01-01", "--to", "2026-11-28"], capture_output=True, text=True, cwd=out, check=True)
    s = json.load(open(f"{out}/variant_{name}/summary.json"))["overall"]
    print(f"{name:14s} end ${s['end_value']:>9,.0f}  CAGR {s['cagr']*100:+6.1f}%  maxDD {s['max_drawdown']*100:5.1f}%  "
          f"Calmar {s['calmar']:5.2f}  trades {s['trades']}", flush=True)
