"""Post-hoc analysis (no new variants): calendar-year returns of the holdout set, multiple-testing haircut,
leveraged index-proxy check, dollar ranges. Re-runs logged runs deterministically for their NAV paths only."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from exp import *
from scipy.stats import norm
d = data(); OUT = {}
SET = ['R3_rp_spy_tlt_gld', 'C3_6040_trend', 'O1_spy_sma10', 'M2_adm_spy_scz_tlt', 'L1_hfea_55_45_Q', 'L2_hfea_sma10_M']
# 1) calendar years 2016..2026 (IBKR), validation + holdout runs stitched by return
def path(vid):
    fam, fn, p = V[vid]; W = weights(vid, fn, p).dropna(how='all').reindex(columns=d.tk).fillna(0)
    W = W.loc[:, (W != 0).any()]
    r1 = run(d, W, '2016-01-04', '2021-12-31')['nav'].pct_change().dropna()
    r2 = run(d, W, '2022-01-03', '2026-12-17')['nav'].pct_change().dropna()
    return pd.concat([r1, r2])
t0 = d.idx[d.idx < pd.Timestamp('2016-01-04')][-1]
spy = pd.concat([run(d, pd.DataFrame({'SPY': [1.0]}, index=[t0]), '2016-01-04', '2021-12-31')['nav'].pct_change().dropna(),
                 run(d, pd.DataFrame({'SPY': [1.0]}, index=[d.idx[d.idx < pd.Timestamp('2022-01-03')][-1]]), '2022-01-03', '2026-12-17')['nav'].pct_change().dropna()])
R = {'SPY': spy}; R.update({v: path(v) for v in SET})
yr = pd.DataFrame({k: (1 + r).groupby(r.index.year).prod() - 1 for k, r in R.items()})
print((yr * 100).round(1).to_string())
# 2020 crash and recovery windows
for a, b in [('2020-02-19', '2020-03-23'), ('2020-03-23', '2020-08-31'), ('2022-01-03', '2022-10-12'), ('2022-10-12', '2023-12-29'), ('2025-02-19', '2025-04-08'), ('2025-04-08', '2025-12-31')]:
    print(a, b, {k: round(float((1 + r[(r.index > a) & (r.index <= b)]).prod() - 1) * 100, 1) for k, r in R.items()})
# 2) multiple testing
t = pd.read_csv(TRIALS); N = t.vid.nunique(); print('unique variants', N, 'rows', len(t))
des = t[(t.period == 'design') & (t.regime == 'IBKR')].drop_duplicates('vid', keep='last')
sr_var = des.sharpe.var()
def dsr(r, N, var_sr):
    # Bailey & Lopez de Prado deflated Sharpe, per-period SR, var of annual SR across trials converted to daily
    sr = r.mean() / r.std(); T = len(r); g3 = r.skew(); g4 = r.kurt() + 3
    v = var_sr / 252; e = 0.5772156649
    sr0 = np.sqrt(v) * ((1 - e) * norm.ppf(1 - 1 / N) + e * norm.ppf(1 - 1 / (N * np.e)))
    return norm.cdf((sr - sr0) * np.sqrt(T - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2))
def boot_diff(a, b, n=4000, blk=20, seed=1):
    rng = np.random.default_rng(seed); x = np.c_[a.values, b.values]; T = len(x); out = []
    srd = lambda y: (y[:, 0].mean() / y[:, 0].std() - y[:, 1].mean() / y[:, 1].std()) * np.sqrt(252)
    obs = srd(x)
    for _ in range(n):
        idx = (rng.integers(0, T, T // blk + 1)[:, None] + np.arange(blk)).ravel()[:T] % T
        out.append(srd(x[idx]))
    out = np.array(out); return obs, np.mean(out - obs >= obs)   # centred bootstrap p for H0: diff<=0
rb = d.r_bill
for v in SET:
    r = R[v]; ex = r - rb.reindex(r.index).values; sx = R['SPY'] - rb.reindex(r.index).values
    obs, p = boot_diff(ex, sx)
    print(f'{v:22s} OOS 2016-2026 SR diff vs SPY {obs:+.2f}  boot p {p:.3f}  Bonferroni p {min(1, p * N):.2f}  DSR {dsr(ex, N, sr_var):.3f}')
ex = R['R3_rp_spy_tlt_gld']['2016':'2021'] - rb.reindex(R['R3_rp_spy_tlt_gld']['2016':'2021'].index).values
sx = R['SPY']['2016':'2021'] - rb.reindex(ex.index).values
print('R3 validation only: SR diff, p', boot_diff(ex, sx), 'DSR', round(dsr(ex, N, sr_var), 3))
# 3) leveraged index-proxy check (LABELLED, not headline): 3x daily S&P 500 total return (VFINX) and 3x long Treasury (VUSTX)
f = lambda k: d.A[k] if k in d.A else Data([k]).A[k]
sp = Data(['VFINX', 'VUSTX']).A
dr = sp.pct_change(); ff = (fred('DFF').reindex(sp.index).ffill() / 100 / 252)
lev3 = 3 * dr.sub(ff, axis=0) + ff.values[:, None] - 0.0095 / 252      # 3x with financing at fed funds, 0.95% fee
lev3 = lev3['1990-02':'2009-06']
def hfea(r, w=(0.55, 0.45)):
    nav = 1.0; out = []; ws = np.array(w); h = ws.copy()
    for dt, row in r.iterrows():
        h = h * (1 + row.values); out.append(h.sum())
        if dt.is_quarter_end or (dt + pd.offsets.BDay(1)).quarter != dt.quarter: h = h.sum() * ws
    return pd.Series(out, r.index)
nv = hfea(lev3.fillna(0)); upro_p = (1 + lev3['VFINX'].fillna(0)).cumprod()
for nm, s in [('HFEA proxy', nv), ('3x S&P proxy', upro_p)]:
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    print(nm, '1990-02..2009-06 CAGR %.1f%% maxDD %.1f%%' % (100 * (s.iloc[-1] ** (1 / yrs) - 1), 100 * (s / s.cummax() - 1).min()),
          'worst: 2000-2002 %.0f%%, 2008 %.0f%%' % (100 * (s['2002-12-31':].iloc[0] / s[:'2000-03-24'].iloc[-1] - 1), 100 * (s['2008-12-31':].iloc[0] / s[:'2007-12-31'].iloc[-1] - 1)))
# 4) dollar ranges: SPY total-return rolling windows 1993-2026 (monthly start points), $10,000
s = d.A['SPY'].dropna(); m = s.resample('ME').last()
for yrs in (1, 3, 5):
    g = (m.shift(-12 * yrs) / m - 1).dropna() * 10000 + 10000
    print('SPY %dy: p10 %.0f p50 %.0f p90 %.0f worst %.0f' % (yrs, *np.percentile(g, [10, 50, 90]), g.min()))
for v in ['R3_rp_spy_tlt_gld']:
    fam, fn, p = V[v]; W = weights(v, fn, p).dropna(how='all').reindex(columns=d.tk).fillna(0); W = W.loc[:, (W != 0).any()]
    nav = run(d, W, '2005-11-01', '2026-12-17')['nav']; mm = nav.resample('ME').last()
    for yrs in (1, 3, 5):
        g = (mm.shift(-12 * yrs) / mm - 1).dropna() * 10000 + 10000
        print('R3 %dy: p10 %.0f p50 %.0f p90 %.0f worst %.0f' % (yrs, *np.percentile(g, [10, 50, 90]), g.min()))
