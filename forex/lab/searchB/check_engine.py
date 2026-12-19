"""Engine sanity check: with no stops, band 0, zero spread, compare against a vectorized mid-to-mid calculation."""
from engine import *
import engine
from strategies import *
d = load_all()
Wc = trend_ma(MAJ9); W = to_exec(Wc)
# zero costs
exa, exb = d['exa'].copy(), d['exb'].copy()
mid = (exa+exb)/2; d['exa'] = np.where(np.isnan(exa), np.nan, mid); d['exb'] = d['exa'].copy()
engine.SLIP_PIP_SIDE = 0
mk, df = d['markup'].copy(), d['diff'].copy(); d['markup'][:] = 0; d['diff'][:] = 0
res = simulate(W, '2005-01-01', '2020-12-31', stop_k=0, band=0.0, sigma=None)
a = res['equity'].pct_change().dropna()
i0 = d['dates'].searchsorted(pd.Timestamp('2005-01-01'))
r = d['mid'][1:]/d['mid'][:-1]-1
v = (np.nan_to_num(W[:-1]) * np.nan_to_num(r)).sum(1)
vs = pd.Series(v, index=d['dates'][1:]).loc[a.index]
print('corr', np.corrcoef(a, vs)[0,1], 'mean ann engine', a.mean()*252, 'vector', vs.mean()*252)
d['exa'], d['exb'], d['markup'][:], d['diff'][:] = exa, exb, mk, df
