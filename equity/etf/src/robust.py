"""Robustness grid for a variant on design + validation (holdout untouched). Logged to trials.csv as <vid>__rb_*."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from exp import *
def grid(base):
    fam, fn, p = V[base]; out = {}
    for off in (3, 5, 10, 15): out['off%d' % off] = dict(p, offset=off)
    out['offm3'] = dict(p, offset=-3)
    for k, v in p.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool) and k not in ('offset',):
            out['%s_lo' % k] = dict(p, **{k: type(v)(round(v * 0.7, 4)) if isinstance(v, float) else max(1, round(v * 0.7))})
            out['%s_hi' % k] = dict(p, **{k: type(v)(round(v * 1.3, 4)) if isinstance(v, float) else round(v * 1.3)})
    return fam, fn, out
if __name__ == '__main__':
    base = sys.argv[1]; extra = sys.argv[2:]
    fam, fn, g = grid(base)
    if 'n' not in V[base][2] and fn in (S.riskparity, S.voltarget):
        g['n_lo'] = dict(V[base][2], n=42); g['n_hi'] = dict(V[base][2], n=78)
    for name, p in g.items():
        evaluate(base + '__rb_' + name, fam, fn, p, periods=('design', 'valid'), regimes=('IBKR', 'WS_USD'))
