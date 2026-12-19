"""Benchmarks per period: cash at the Canadian 3-month rate (FRED IR3TIB01CAM156N, close to the BoC policy rate), and
S&P 500 from OANDA SPX500_USD daily mid closes (price only, dividends NOT included: add roughly 1.3 to 2% a year),
also scaled to 10% annualized volatility (constant 0.55x-style weight set from DESIGN-period vol)."""
import numpy as np, pandas as pd
from engine import PERIODS, HERE
r = pd.read_csv(f"{HERE}/data/rates/IR3TIB01CAM156N.csv"); r.columns = ["d", "v"]; r["v"] = pd.to_numeric(r.v, errors="coerce")
r = pd.Series(r.v.values / 100, index=pd.to_datetime(r.d))
s = pd.read_parquet(f"{HERE}/data/D/SPX500_USD.parquet")
t = s.time.dt.tz_convert("America/New_York"); s = s[t.dt.dayofweek.isin([6, 0, 1, 2, 3]).values]
px = pd.Series(((s.bid_c + s.ask_c) / 2).values, index=pd.DatetimeIndex((s.time.dt.tz_convert("America/New_York") + pd.Timedelta(days=1)).dt.date))
px = px[~px.index.duplicated(keep="last")]
ret = px.pct_change().dropna()
w10 = 0.10 / (ret.loc["2005":"2020"].std() * np.sqrt(252))
print(f"S&P weight for 10% vol (from DESIGN): {w10:.2f}")
for per, (a, b) in PERIODS.items():
    cash = r.loc[a:b]; yrs = (pd.Timestamp(min(pd.Timestamp(b), px.index[-1])) - pd.Timestamp(a)).days / 365.25
    cash_cagr = np.prod(1 + cash.values / 12) ** (12 / len(cash)) - 1
    x = ret.loc[a:b]
    for lab, rr in (("SPX price", x), ("SPX at 10% vol", x * w10)):
        eq = (1 + rr).cumprod(); cagr = eq.iloc[-1] ** (1 / yrs) - 1
        dd = (eq / eq.cummax() - 1).min(); vol = rr.std() * np.sqrt(252); sr = rr.mean() / rr.std() * np.sqrt(252)
        print(f"{per:10s} {lab:15s} CAGR {cagr*100:6.2f}%  vol {vol*100:5.1f}%  SR {sr:4.2f}  maxDD {dd*100:6.1f}%")
    print(f"{per:10s} cash CA 3m     CAGR {cash_cagr*100:6.2f}%")
