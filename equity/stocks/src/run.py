"""Run variants on a period. usage: run.py design|valid|holdout [id ...]"""
import sys, os, pickle
import numpy as np, pandas as pd
from lab import *
from ideas import variants

def bench(kind, start, end, regime='ibkr'):
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if kind == 'SPY':
        return simulate({'SPY': buy_hold('SPY')}, start, end, regime)
    if kind == '6040':
        i = px('SPY').index
        sw = pd.DataFrame({'w_id': 0.6, 'w_on': 0.6}, i)
        cut = pd.Timestamp('2003-10-01')
        bw = pd.DataFrame({'w_id': 0.4, 'w_on': 0.4}, i)
        vb = bw.copy(); vb[i >= cut] = 0.0
        ag = bw.copy(); ag[i < cut] = 0.0
        ag = ag.reindex(px('AGG').index.union(i)).fillna(0)
        w = {'SPY': sw, 'VBMFX': vb, 'AGG': ag} if start < cut else {'SPY': sw, 'AGG': ag}
        if start < cut:   # AGG has no prices before 2003-09-29: simulate the two legs on the SPY calendar
            r1 = simulate({'SPY': sw, 'VBMFX': vb}, start, '2003-09-30', regime)
            r2 = simulate({'SPY': sw, 'AGG': ag}, '2003-10-01', end, regime, start_usd=r1['eq'].iloc[-1])
            eq = pd.concat([r1['eq'], r2['eq']])
            return dict(eq=eq, orders=r1['orders'] + r2['orders'], costs=r1['costs'] + r2['costs'],
                        turnover=r1['turnover'] + r2['turnover'], years=(eq.index[-1] - eq.index[0]).days / 365.25,
                        inmkt=1.0, start_usd=START_USD)
        return simulate(w, start, end, regime)
    if kind == 'TBILL':
        r = simulate({'SPY': pd.DataFrame({'w_id': 0.0, 'w_on': 0.0}, px('SPY').index)}, start, end, regime, cash_haircut=0.0)
        return r

def fmt(m): return {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in m.items()}

if __name__ == '__main__':
    period = sys.argv[1]; only = set(sys.argv[2:])
    a, b = PERIODS[period]
    rows = []; rets = {}
    os.makedirs(os.path.join(ROOT, 'results'), exist_ok=True)
    bcache = {}
    for vid, fam, desc, builder in variants():
        if only and vid not in only: continue
        w = builder()
        res = {reg: simulate(w, a, b, reg) for reg in ['ibkr', 'gross', 'ws_usd', 'ws_cad']}
        m = {reg: metrics(r) for reg, r in res.items()}
        s0, s1 = m['ibkr']['start'], m['ibkr']['end']
        if (s0, s1) not in bcache:
            bcache[(s0, s1)] = {k: metrics(bench(k, s0, s1)) for k in ['SPY', '6040', 'TBILL']}
            bcache[(s0, s1)]['SPY_eq'] = bench('SPY', s0, s1)['eq']
        B = bcache[(s0, s1)]
        mi = m['ibkr']; ok = rule_pass(mi, B['SPY'])
        row = dict(id=vid, family=fam, desc=desc, period=period, **{k: mi[k] for k in mi},
                   gross_cagr=m['gross']['cagr'], wsusd_cagr=m['ws_usd']['cagr'], wscad_cagr=m['ws_cad']['cagr'],
                   drag_ibkr=m['gross']['cagr'] - mi['cagr'], drag_wsusd=m['gross']['cagr'] - m['ws_usd']['cagr'],
                   drag_wscad=m['gross']['cagr'] - m['ws_cad']['cagr'],
                   spy_cagr=B['SPY']['cagr'], spy_sharpe=B['SPY']['sharpe'], spy_mdd=B['SPY']['mdd'],
                   b6040_cagr=B['6040']['cagr'], b6040_sharpe=B['6040']['sharpe'], b6040_mdd=B['6040']['mdd'],
                   tbill_cagr=B['TBILL']['cagr'], rule_pass=ok, rule_pass_wsusd=rule_pass(m['ws_usd'], B['SPY']))
        rows.append(row)
        for reg in ['ibkr']:
            log_trial({**row, 'regime': reg})
        rets[vid] = res['ibkr']['eq'].pct_change().dropna()
        print(f"{vid:22s} cagr {mi['cagr']:.4f} sh {mi['sharpe']:.2f} mdd {mi['mdd']:.3f} in {mi['inmkt']:.2f} "
              f"ord/yr {mi['orders_yr']:.0f} drag {row['drag_ibkr']:.4f}/{row['drag_wsusd']:.4f}/{row['drag_wscad']:.4f} | "
              f"SPY {B['SPY']['cagr']:.4f} {B['SPY']['sharpe']:.2f} {B['SPY']['mdd']:.3f} {'PASS' if ok else ''}", flush=True)
    tag = period + ('-' + '-'.join(sorted(only)) if only and len(only) < 4 else ('-sel' if only else ''))
    pd.DataFrame(rows).to_csv(os.path.join(ROOT, 'results', f'{tag}.csv'), index=False)
    pickle.dump(rets, open(os.path.join(ROOT, 'results', f'{tag}_rets.pkl'), 'wb'))
    pickle.dump({k: v['SPY_eq'].pct_change().dropna() for k, v in bcache.items()}, open(os.path.join(ROOT, 'results', f'{tag}_spy.pkl'), 'wb'))
