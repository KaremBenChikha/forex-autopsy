"""Fetch daily prices into the shared cache ../../data (atomic writes, skip existing files)."""
import os, sys, yfinance as yf
D = os.path.join(os.path.dirname(__file__), '..', '..', 'data')
def atomic(df, path):
    tmp = path + '.tmp%d' % os.getpid(); df.to_csv(tmp); os.replace(tmp, path)
for t in sys.argv[1:]:
    p = os.path.join(D, 'yf_%s.csv' % t.replace('^', ''))
    if os.path.exists(p): print('have', t); continue
    df = yf.download(t, start='1990-01-01', end='2026-12-18', auto_adjust=False, actions=True, progress=False, threads=False)
    if df.columns.nlevels > 1: df.columns = df.columns.get_level_values(0)
    if len(df) == 0: print('EMPTY', t); continue
    atomic(df, p); print(t, len(df), df.index[0].date(), df.index[-1].date())
