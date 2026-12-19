"""Experiment runner: logs every evaluated variant to trials.csv. Holdout runs are recorded in holdout_log.csv and
refused a second time for the same variant id."""
import sys, os, csv, json, datetime, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from bt import *
import strats as S

HERE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
TRIALS = os.path.join(HERE, 'trials.csv'); HOLD = os.path.join(HERE, 'holdout_log.csv')
ALL = ("SPY QQQ IWM EFA EEM VTI SCZ IEF TLT SHY AGG TIP LQD BIL GLD DBC VNQ XLB XLE XLF XLI XLK XLP XLU XLV XLY "
       "SSO UPRO TMF TQQQ UBT VBMFX").split()
REG = ('IBKR', 'WS_CAD', 'WS_USD')
_D = None
def data():
    global _D
    if _D is None:
        _D = Data(ALL); _D.baa = fred('BAA10Y').reindex(_D.idx).ffill(); _D.curve = fred('T10Y3M').reindex(_D.idx).ffill()
    return _D

_bm = {}
def bench(start, end, reg):
    key = (start, end, reg)
    if key in _bm: return _bm[key]
    d = data(); t0 = d.idx[d.idx < pd.Timestamp(start)][-1]
    out = {}
    out['SPY'] = metrics(run(d, pd.DataFrame({'SPY': [1.0]}, index=[t0]), start, end, reg), d)
    bond = 'AGG' if pd.Timestamp(start) >= pd.Timestamp('2003-11-01') else 'VBMFX'
    yd = rebal_dates(d.idx, 'Y'); yd = yd[(yd >= t0) & (yd <= pd.Timestamp(end))].union([t0])
    out['6040'] = metrics(run(d, pd.DataFrame({'SPY': 0.6, bond: 0.4}, index=yd), start, end, reg), d)
    out['6040']['bond'] = bond
    out['TBILL'] = metrics(run(d, pd.DataFrame({'SPY': [0.0]}, index=[t0]), start, end, reg), d)
    _bm[key] = out; return out

def passes(m, b):
    a = (m['sharpe'] >= b['sharpe'] + 0.2) and (abs(m['maxdd']) <= 2 / 3 * abs(b['maxdd']))
    c = (m['cagr'] >= b['cagr']) and (abs(m['maxdd']) <= abs(b['maxdd']))
    return 'A' if a else ('B' if c else 'F')

_W = {}
def weights(vid, fn, p):
    if vid not in _W: _W[vid] = fn(data(), p)
    return _W[vid]

def evaluate(vid, fam, fn, p, periods=('design',), regimes=REG, note='', quiet=False):
    d = data(); W = weights(vid, fn, p).dropna(how='all')
    rows = []
    for per in periods:
        if per == 'holdout':
            done = set(pd.read_csv(HOLD)['vid']) if os.path.exists(HOLD) else set()
            if vid in done: print('REFUSED: holdout already run for', vid); continue
        ps, pe = PERIODS[per]
        first = W.index[0]
        start = max(pd.Timestamp(ps), d.idx[d.idx > first][0]); end = pd.Timestamp(pe)
        start = d.idx[d.idx >= start][0]; s, e = str(start.date()), str(min(end, d.idx[-1]).date())
        Wp = W.reindex(columns=d.tk).fillna(0.0)
        Wp = Wp.loc[:, (Wp != 0).any()]
        for reg in regimes:
            r = run(d, Wp, s, e, reg); m = metrics(r, d); b = bench(s, e, reg)
            row = dict(ts=datetime.datetime.now().isoformat(timespec='seconds'), vid=vid, family=fam, period=per,
                       regime=reg, params=json.dumps({k: v for k, v in p.items() if k != 'parts'}, default=str), note=note)
            row.update({k: (round(v, 5) if isinstance(v, (float, np.floating)) else v) for k, v in m.items()})
            for bn in ('SPY', '6040', 'TBILL'):
                row[bn + '_cagr'] = round(b[bn]['cagr'], 5); row[bn + '_sharpe'] = round(b[bn]['sharpe'], 5)
                row[bn + '_maxdd'] = round(b[bn]['maxdd'], 5)
            row['bond60'] = b['6040']['bond']
            row['pass'] = passes(m, b['SPY'])
            rows.append(row)
            if not quiet and reg == 'IBKR':
                print(f"{vid:28s} {per:7s} {s}..{e} CAGR {m['cagr']:6.1%} vol {m['vol']:5.1%} SR {m['sharpe']:5.2f} "
                      f"DD {m['maxdd']:6.1%} TO {m['turnover']:4.2f} tr/y {m['trades_yr']:5.1f} | SPY {b['SPY']['cagr']:6.1%} "
                      f"SR {b['SPY']['sharpe']:5.2f} DD {b['SPY']['maxdd']:6.1%} | {row['pass']}")
        if per == 'holdout':
            new = not os.path.exists(HOLD)
            with open(HOLD, 'a', newline='') as f:
                w = csv.writer(f); new and w.writerow(['vid', 'ts']); w.writerow([vid, datetime.datetime.now().isoformat()])
    new = not os.path.exists(TRIALS)
    with open(TRIALS, 'a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); new and w.writeheader(); w.writerows(rows)
    return rows
