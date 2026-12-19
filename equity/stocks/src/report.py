"""Recompute metrics for every evaluated (variant, period) pair in trials.csv (no new trials are logged),
plus benchmarks, deflated Sharpe, per-trade stats. Writes results/report_rows.csv and results/stats.json."""
import json, os
import numpy as np, pandas as pd
from scipy.stats import norm
from lab import *
from ideas import variants, mr_signal, ac
from run import bench

T = pd.read_csv(TRIALS)
ran = T.groupby('id')['period'].apply(set).to_dict()
V = {v[0]: v for v in variants()}
rows = []; dailies = {'design': {}, 'valid': {}, 'holdout': {}}
for vid, (_, fam, desc, builder) in V.items():
    if vid not in ran: continue
    w = builder()
    for per in ['design', 'valid', 'holdout']:
        if per not in ran[vid]: continue
        a, b = PERIODS[per]
        R = {reg: simulate(w, a, b, reg) for reg in ['ibkr', 'gross', 'ws_usd', 'ws_cad']}
        M = {reg: metrics(r) for reg, r in R.items()}
        s0, s1 = M['ibkr']['start'], M['ibkr']['end']
        spy = bench('SPY', s0, s1); bs = metrics(spy)
        r = R['ibkr']['eq'].pct_change().dropna()
        dailies[per][vid] = (r, spy['eq'].pct_change().dropna())
        mi = M['ibkr']
        rows.append(dict(id=vid, family=fam, desc=desc, period=per, start=s0, end=s1,
                         cagr=mi['cagr'], vol=mi['vol'], sharpe=mi['sharpe'], mdd=mi['mdd'], inmkt=mi['inmkt'],
                         orders_yr=mi['orders_yr'], gross_cagr=M['gross']['cagr'],
                         drag_ibkr=M['gross']['cagr'] - mi['cagr'], drag_wsusd=M['gross']['cagr'] - M['ws_usd']['cagr'],
                         drag_wscad=M['gross']['cagr'] - M['ws_cad']['cagr'],
                         spy_cagr=bs['cagr'], spy_sharpe=bs['sharpe'], spy_mdd=bs['mdd'],
                         pass_ibkr=rule_pass(mi, bs), pass_gross=rule_pass(M['gross'], bs), pass_wsusd=rule_pass(M['ws_usd'], bs)))
        print(vid, per, round(mi['sharpe'], 2), flush=True)
df = pd.DataFrame(rows); df.to_csv(os.path.join(ROOT, 'results', 'report_rows.csv'), index=False)

# benchmarks per period
B = []
for per, (a, b) in PERIODS.items():
    for k in ['SPY', '6040', 'TBILL']:
        for reg in ['ibkr', 'ws_usd', 'ws_cad']:
            m = metrics(bench(k, a, b, reg)); B.append(dict(bench=k, period=per, regime=reg, **m))
    m = metrics(simulate({'QQQ': buy_hold('QQQ')}, a, b, 'ibkr')); B.append(dict(bench='QQQ', period=per, regime='ibkr', **m))
pd.DataFrame(B).to_csv(os.path.join(ROOT, 'results', 'benchmarks.csv'), index=False)

# deflated Sharpe on daily active returns (strategy minus SPY over the same days)
def dsr(active_by_id, pick):
    srs = {k: (a.mean() / a.std()) for k, a in active_by_id.items() if a.std() > 0}
    N = len(srs); v = np.var(list(srs.values()), ddof=1); g = 0.5772156649
    sr0 = np.sqrt(v) * ((1 - g) * norm.ppf(1 - 1 / N) + g * norm.ppf(1 - 1 / (N * np.e)))
    a = active_by_id[pick]; sr = a.mean() / a.std(); n = len(a)
    sk = ((a - a.mean()) ** 3).mean() / a.std() ** 3; ku = ((a - a.mean()) ** 4).mean() / a.std() ** 4
    z = (sr - sr0) * np.sqrt(n - 1) / np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2)
    return dict(N=N, pick=pick, ir_ann=sr * np.sqrt(252), sr0_ann=sr0 * np.sqrt(252), dsr=float(norm.cdf(z)),
                t_raw=float(sr * np.sqrt(n)))
stats = {}
for per in ['design', 'valid', 'holdout']:
    act = {}
    for k, (r, s) in dailies[per].items():
        j = r.index.intersection(s.index); act[k] = r[j] - s[j]
    if not act: continue
    best = max(act, key=lambda k: act[k].mean() / act[k].std() if act[k].std() > 0 else -9)
    stats[per] = {'best': dsr(act, best)}
    for k in ['MR-IBS-QQQ', 'MR-RSI10-rsi70-SPY', 'BH-MTUM', 'VTS<0.95', 'CMB-MR-CAL']:
        if k in act: stats[per][k] = dsr(act, k)

# per-trade stats for the RSI2 and IBS rules (gross, open to open)
def trades(t, kind, p, exit):
    s = mr_signal(t, kind, p, True, exit); o = px(t)['Open']; d = px(t)['Dividends'].fillna(0)
    pos = s.shift(1).fillna(0)          # held from next open
    ent = pos.index[(pos == 1) & (pos.shift(1) == 0)]; ex = pos.index[(pos == 0) & (pos.shift(1) == 1)]
    out = []
    for e in ent:
        x = ex[ex > e]
        if len(x) == 0: break
        out.append(dict(entry=e, exit=x[0], ret=o[x[0]] / o[e] - 1, days=len(o.loc[e:x[0]]) - 1))
    return pd.DataFrame(out)
pt = {}
for name, args in {'RSI2-SPY': ('SPY', 'rsi2', 10, 'rsi70'), 'IBS-QQQ': ('QQQ', 'ibs', 0.2, 'sma5'),
                   'IBS-SPY': ('SPY', 'ibs', 0.2, 'sma5')}.items():
    tr = trades(*args)
    for per, (a, b) in PERIODS.items():
        x = tr[(tr.entry >= a) & (tr.entry <= b)]
        pt[f'{name}-{per}'] = dict(n=len(x), per_yr=len(x) / ((pd.Timestamp(min(b, '2026-12-17')) - max(pd.Timestamp(a), px(args[0]).index[0])).days / 365.25),
                                   mean_bps=x.ret.mean() * 1e4, median_bps=x.ret.median() * 1e4, win=(x.ret > 0).mean(),
                                   days=x.days.mean(), t=x.ret.mean() / x.ret.std() * np.sqrt(len(x)))
stats['per_trade_gross'] = pt

# overnight vs intraday gross, bps a day
on = {}
for t in ['SPY', 'QQQ']:
    d = px(t); r_on = (d.Open + d.Dividends.fillna(0)) / d.Close.shift(1) - 1; r_id = d.Close / d.Open - 1
    for per, (a, b) in list(PERIODS.items())[:2]:
        on[f'{t}-{per}'] = dict(on_bps=r_on.loc[a:b].mean() * 1e4, id_bps=r_id.loc[a:b].mean() * 1e4,
                                on_ann=(1 + r_on.loc[a:b]).prod() ** (252 / len(r_on.loc[a:b])) - 1,
                                id_ann=(1 + r_id.loc[a:b]).prod() ** (252 / len(r_id.loc[a:b])) - 1)
stats['overnight_gross'] = on

# reference only: CBOE S&P 500 PutWrite index (not tradeable at USD 7k), design and valid
p = px('PUT')['Close']; s = ac('SPY')
for per, (a, b) in list(PERIODS.items())[:2]:
    x = p.loc[a:b].pct_change().dropna(); rf = rf_daily(x.index) / 252; y = s.loc[a:b].pct_change().dropna()
    stats.setdefault('putwrite_ref', {})[per] = dict(
        cagr=(p.loc[a:b].iloc[-1] / p.loc[a:b].iloc[0]) ** (252 / len(x)) - 1, sharpe=(x - rf).mean() / x.std() * np.sqrt(252),
        mdd=(p.loc[a:b] / p.loc[a:b].cummax() - 1).min(), spy_sharpe=(y - rf_daily(y.index) / 252).mean() / y.std() * np.sqrt(252))
stats['trials'] = dict(rows=len(T), unique_variants=T.id.nunique(), by_period=T.groupby('period').size().to_dict())
json.dump(stats, open(os.path.join(ROOT, 'results', 'stats.json'), 'w'), indent=1, default=float)
print(json.dumps(stats, indent=1, default=float))
