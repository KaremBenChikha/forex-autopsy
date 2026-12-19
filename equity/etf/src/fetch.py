"""Fetch daily prices (yfinance, unadjusted + Adj Close) and FRED series into equity-lab/data.
Files: data/yf_<TICKER>.csv, data/fred_<ID>.csv. Atomic write (tmp + rename). Never deletes."""
import os, sys, io, time, urllib.request
import pandas as pd, yfinance as yf
D = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'data'))
TICK = ("SPY QQQ IWM EFA EEM VTI VEA VWO SCZ IEF TLT SHY IEI AGG TIP LQD HYG BIL GLD DBC GSG VNQ IYR "
        "XLB XLE XLF XLI XLK XLP XLU XLV XLY SSO UPRO TMF TQQQ UBT TYD UGL ^GSPC VFINX VUSTX VBMFX").split()
FRED = "DTB3 DFF BAA10Y T10Y3M T10Y2Y".split()
def atomic(df, path):
    tmp = path + '.tmp%d' % os.getpid(); df.to_csv(tmp); os.replace(tmp, path)
def yfget(t):
    p = os.path.join(D, 'yf_%s.csv' % t.replace('^', 'IDX_'))
    df = yf.download(t, start='1990-01-01', end='2026-12-18', auto_adjust=False, actions=True, progress=False, threads=False)
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    if df.empty: print('EMPTY', t); return
    atomic(df, p); print(t, df.index[0].date(), df.index[-1].date(), len(df))
def fredget(s):
    p = os.path.join(D, 'fred_%s.csv' % s)
    raw = urllib.request.urlopen('https://fred.stlouisfed.org/graph/fredgraph.csv?id=' + s, timeout=60).read()
    df = pd.read_csv(io.BytesIO(raw), index_col=0, parse_dates=True, na_values='.')
    atomic(df, p); print(s, df.index[0].date(), df.index[-1].date(), len(df))
if __name__ == '__main__':
    for s in FRED: fredget(s)
    for t in TICK:
        for k in range(3):
            try: yfget(t); break
            except Exception as e: print('retry', t, e); time.sleep(5)
        time.sleep(0.5)
