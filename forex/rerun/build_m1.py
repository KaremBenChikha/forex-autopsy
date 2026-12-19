"""Cache the clock-fixed 1-minute bid bars (same pipeline as audit/build_data.py) for the rerun.

    python build_m1.py   -> rerun/cache/{EURUSD,USDJPY}_M1.pkl
"""
import os, sys
FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
sys.path.insert(0, (FOREX + "/audit"))
import build_data  # noqa: E402

os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache"), exist_ok=True)
for pair in build_data.PAIRS:
    m1 = build_data.drop_weekend(build_data.m1_histdata(pair))
    m1.to_pickle(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache", f"{pair}_M1.pkl"))
    print(pair, len(m1), m1.index[0], m1.index[-1])
