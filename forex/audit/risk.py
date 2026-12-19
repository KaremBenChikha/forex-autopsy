"""Risk numbers for one run folder: leverage, loss at a stop, block-bootstrap of daily returns (risk of ruin).

    python risk.py <results/label/claude-or-strategy> [n_sims]

Block bootstrap: the unseen-years daily account returns are resampled in blocks of 20 trading days, 10,000 paths of the
same length. Reports the spread of CAGR and max drawdown, and P(max drawdown > 30 / 50 / 75 %), P(losing money).
"""
import os, sys

import numpy as np
import pandas as pd

d = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 10000
eq = pd.read_csv(os.path.join(d, "equity_daily.csv"), parse_dates=["time_utc"]).set_index("time_utc")["account_value"]
r = eq.pct_change().dropna()
r = r[r.index.weekday < 5].to_numpy()
years = (eq.index[-1] - eq.index[0]).days / 365.25
rng = np.random.default_rng(7)
B = 20
k = int(np.ceil(len(r) / B))
starts = rng.integers(0, len(r) - B, size=(n, k))
paths = np.stack([np.concatenate([r[s:s + B] for s in row])[:len(r)] for row in starts])
curve = np.cumprod(1 + paths, axis=1)
peak = np.maximum.accumulate(np.concatenate([np.ones((n, 1)), curve], axis=1), axis=1)[:, 1:]
mdd = ((peak - curve) / peak).max(axis=1)
cagr = curve[:, -1] ** (1 / years) - 1
q = lambda a, p: np.percentile(a, p) * 100
print(f"== {d}   ({n} paths, blocks of {B} days, {years:.1f} years)")
print(f"CAGR    5% {q(cagr, 5):+.1f}%   median {q(cagr, 50):+.1f}%   95% {q(cagr, 95):+.1f}%")
print(f"max DD  median {q(mdd, 50):.1f}%   95% {q(mdd, 95):.1f}%   99% {q(mdd, 99):.1f}%")
print(f"P(max DD > 30%) {np.mean(mdd > 0.30)*100:.1f}%   P(> 50%) {np.mean(mdd > 0.50)*100:.1f}%   "
      f"P(> 75%) {np.mean(mdd > 0.75)*100:.2f}%   P(end below start) {np.mean(curve[:, -1] < 1)*100:.1f}%")
