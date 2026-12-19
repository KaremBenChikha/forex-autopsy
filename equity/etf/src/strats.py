"""Strategy signal functions. Each returns a DataFrame of target weights on signal dates (rows), using only data up to
the signal date's close. Weights may sum to less than 1 (rest is cash) or more than 1 (margin, labelled)."""
import numpy as np, pandas as pd
from bt import rebal_dates

TD = 21  # trading days per month

def _ok(d, tks, t, need):
    """asset t has at least `need` days of history at date t"""
    return all(d.A[k].loc[:t].notna().sum() > need for k in tks)

def _sigdates(d, p):
    return rebal_dates(d.idx, p.get('freq', 'M'), p.get('offset', 0))

def _mom(d, t, k, n):
    s = d.A[k].loc[:t].dropna()
    return s.iloc[-1] / s.iloc[-1 - n] - 1 if len(s) > n else np.nan

def _bill_ret(d, t, n):
    r = d.r_bill.loc[:t].iloc[-n:]
    return float(np.prod(1 + r) - 1)

def _vol(d, t, k, n):
    s = d.A[k].loc[:t].dropna().pct_change().iloc[-n:]
    return s.std() * np.sqrt(252)

def _sma_sig(d, dates, t, k, n_months, daily=None):
    """price above SMA. Monthly SMA over the last n signal points (shifts with rebalance offset);
    daily: n-day SMA of daily closes."""
    s = d.A[k].loc[:t].dropna()
    if daily:
        return s.iloc[-1] > s.iloc[-daily:].mean() if len(s) >= daily else None
    pts = s.reindex(dates[dates <= t]).dropna()
    if len(pts) < n_months: return None
    return pts.iloc[-1] > pts.iloc[-n_months:].mean()

# ---------- Family 1: time-series trend ----------
def trend(d, p):
    """Equal weight over universe; each sleeve held if trend positive else risk-off (cash or p['off'])."""
    U = p['univ']; dates = _sigdates(d, p); rows = {}
    look = p.get('sma', 10); kind = p.get('kind', 'sma')
    need = max(look * TD, 260) + 5
    for t in dates:
        if not _ok(d, U + ([p['off']] if p.get('off') else []), t, need): continue
        w = dict.fromkeys(d.tk, 0.0)
        for k in U:
            if kind == 'sma':
                on = _sma_sig(d, dates, t, k, look)
            elif kind == 'dsma':
                on = _sma_sig(d, dates, t, k, None, daily=p['days'])
            elif kind == 'tsmom':
                on = _mom(d, t, k, look * TD) > _bill_ret(d, t, look * TD)
            elif kind == 'blend':   # fraction of (3,6,12m) momentum lookbacks that are positive vs bills
                sc = np.mean([_mom(d, t, k, m * TD) > _bill_ret(d, t, m * TD) for m in (3, 6, 12)])
                w[k] += sc / len(U)
                if p.get('off'): w[p['off']] += (1 - sc) / len(U)
                continue
            if on is None: break
            if on: w[k] += 1 / len(U)
            elif p.get('off'): w[p['off']] += 1 / len(U)
        else:
            rows[t] = w
    return pd.DataFrame.from_dict(rows, orient='index')

# ---------- Family 2: momentum ----------
def gem(d, p):
    """Antonacci dual momentum: best of equity pair by L-month return; if it beats bills hold it, else bond."""
    eq = p.get('eq', ['SPY', 'EFA']); bond = p.get('bond', 'AGG'); L = p.get('look', 12)
    dates = _sigdates(d, p); rows = {}
    for t in dates:
        if not _ok(d, eq + [bond], t, L * TD + 5): continue
        w = dict.fromkeys(d.tk, 0.0)
        if p.get('accel'):   # accelerating: average of 1,3,6 month returns, absolute test > 0
            sc = {k: np.mean([_mom(d, t, k, m * TD) for m in (1, 3, 6)]) for k in eq}
            best = max(sc, key=sc.get); ok = sc[best] > 0
        else:
            sc = {k: _mom(d, t, k, L * TD) for k in eq}
            best = max(sc, key=sc.get)
            ok = _mom(d, t, 'SPY', L * TD) > _bill_ret(d, t, L * TD) if p.get('abs_spy', True) else sc[best] > _bill_ret(d, t, L * TD)
        w[best if ok else bond] = 1.0
        rows[t] = w
    return pd.DataFrame.from_dict(rows, orient='index')

def relmom(d, p):
    """Top-N of a universe by momentum score; optional absolute filter (score>0 else cash/off); equal weight."""
    U = p['univ']; N = p.get('top', 3); dates = _sigdates(d, p); rows = {}
    sc_kind = p.get('score', 'm6')
    for t in dates:
        if not _ok(d, U, t, 260): continue
        w = dict.fromkeys(d.tk, 0.0)
        if sc_kind == '13612':
            sc = {k: np.mean([_mom(d, t, k, m * TD) for m in (1, 3, 6, 12)]) for k in U}
        elif sc_kind == '12-1':
            sc = {k: (1 + _mom(d, t, k, 12 * TD)) / (1 + _mom(d, t, k, TD)) - 1 for k in U}
        else:
            sc = {k: _mom(d, t, k, int(sc_kind[1:]) * TD) for k in U}
        top = sorted(sc, key=sc.get, reverse=True)[:N]
        gate = True
        if p.get('spy_trend'):
            gate = bool(_sma_sig(d, dates, t, 'SPY', 10))
        for k in top:
            if gate and (not p.get('abs') or sc[k] > 0):
                w[k] += 1 / N
            elif p.get('off'):
                w[p['off']] += 1 / N
        rows[t] = w
    return pd.DataFrame.from_dict(rows, orient='index')

# ---------- Family 3: vol targeting, risk parity ----------
def voltarget(d, p):
    k = p.get('asset', 'SPY'); tv = p['tv']; n = p.get('n', 60); cap = p.get('cap', 1.0)
    dates = _sigdates(d, p); rows = {}
    for t in dates:
        if not _ok(d, [k], t, n + 5): continue
        w = dict.fromkeys(d.tk, 0.0)
        x = min(cap, tv / _vol(d, t, k, n))
        if p.get('trend') and not _sma_sig(d, dates, t, k, 10): x = 0.0
        w[k] = x
        rows[t] = w
    return pd.DataFrame.from_dict(rows, orient='index')

def riskparity(d, p):
    """Inverse-vol weights; optional portfolio vol target with cap (leverage); optional per-asset trend filter."""
    U = p['univ']; n = p.get('n', 60); dates = _sigdates(d, p); rows = {}
    for t in dates:
        if not _ok(d, U, t, max(n, 220) + 5): continue
        iv = pd.Series({k: 1 / _vol(d, t, k, n) for k in U}); wt = iv / iv.sum()
        if p.get('tv'):
            R = d.A[U].loc[:t].pct_change().iloc[-n:]
            pv = np.sqrt(wt.values @ R.cov().values @ wt.values * 252)
            wt = wt * min(p.get('cap', 1.0), p['tv'] / pv)
        if p.get('trend'):
            for k in U:
                if not _sma_sig(d, dates, t, k, 10): wt[k] = 0.0
        w = dict.fromkeys(d.tk, 0.0); w.update(wt.to_dict()); rows[t] = w
    return pd.DataFrame.from_dict(rows, orient='index')

# ---------- Family 4: overlays on a core SPY holding ----------
def overlay(d, p):
    """Hold SPY (x lev) when the filter is on, else risk-off (cash or p['off'])."""
    core = p.get('core', 'SPY'); dates = _sigdates(d, p); rows = {}
    f = p['filt']; lev = p.get('lev', 1.0)
    baa = d.baa if hasattr(d, 'baa') else None
    for t in dates:
        if not _ok(d, [core] + ([p['off']] if p.get('off') else []), t, 260): continue
        if f == 'sma':
            on = _sma_sig(d, dates, t, core, p.get('sma', 10))
        elif f == 'dsma':
            on = _sma_sig(d, dates, t, core, None, daily=p.get('days', 200))
        elif f == 'tsmom':
            on = _mom(d, t, core, p.get('look', 12) * TD) > _bill_ret(d, t, p.get('look', 12) * TD)
        elif f == 'vol':
            on = _vol(d, t, core, p.get('n', 21)) < p.get('vmax', 0.20)
        elif f in ('credit', 'credit+sma'):
            s = d.baa.loc[:t].iloc[:-1].dropna()   # one-day publication lag
            on = s.iloc[-1] <= s.iloc[-p.get('cn', 126):].mean()
            if f == 'credit+sma':
                on = on or _sma_sig(d, dates, t, core, 10)
        elif f == 'curve':
            s = d.curve.loc[:t].iloc[:-1].dropna(); on = s.iloc[-1] > 0
        if on is None: continue
        w = dict.fromkeys(d.tk, 0.0)
        if on: w[core] = lev
        elif p.get('off'): w[p['off']] = 1.0
        rows[t] = w
    return pd.DataFrame.from_dict(rows, orient='index')

# ---------- Family 5: combination ----------
def combo(d, p):
    """Average of sub-strategies' weights (each sub on the same signal dates)."""
    Ws = [fn(d, sp) for fn, sp in p['parts']]
    common = Ws[0].index
    for W in Ws[1:]: common = common.intersection(W.index)
    out = sum(W.reindex(common).reindex(columns=d.tk).fillna(0) for W in Ws) / len(Ws)
    return out

# ---------- Family 6: leveraged ETFs (labelled) ----------
def fixedmix(d, p):
    """Fixed weights rebalanced at freq; optional SPY trend filter replacing the equity sleeve."""
    mix = p['mix']; dates = _sigdates(d, p); rows = {}
    qe = set(rebal_dates(d.idx, 'Q')) if p.get('freq') == 'D' else None
    last = None
    for t in dates:
        if not _ok(d, list(mix) + ['SPY'], t, 215): continue
        w = dict.fromkeys(d.tk, 0.0); w.update(mix)
        if p.get('filt'):
            on = _sma_sig(d, dates, t, 'SPY', None, daily=p.get('days', 200)) if p['filt'] == 'dsma' \
                else _sma_sig(d, dates, t, 'SPY', 10)
            if not on:
                for k in p.get('eq', []):
                    off = p.get('off')
                    if off: w[off] = w.get(off, 0) + w[k]
                    w[k] = 0.0
        # daily-checked filters: trade only when the filter flips, plus a quarterly rebalance
        if qe is not None:
            state = tuple(round(v, 6) for v in w.values())
            if state == last and t not in qe: continue
            last = state
        rows[t] = w
    return pd.DataFrame.from_dict(rows, orient='index')
