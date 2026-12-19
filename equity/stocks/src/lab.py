"""Equity-lab/stocks backtest engine.

Model: each trading day t has two segments, overnight (close t-1 -> open t, dividends land here) and
intraday (open t -> close t). A strategy gives, per ticker, target weights for each segment:
  w_id[t]  exposure held from the open of t to the close of t   (orders at the OPEN of t)
  w_on[t]  exposure held from the close of t to the open of t+1 (orders at the CLOSE of t)
Signals must only use data known before the order time; helpers below shift signals for you.

Account simulation is share-based: USD start equity, whole shares, per-order commission, half spread,
slippage, cash interest at T-bill minus 0.5 % (margin pays T-bill plus spread), Wealthsimple USD-account fee.
"""
import os, json, csv, time
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, '..', 'data')
START_USD = 6900.0          # CAD 10,000 at USD/CAD 1.448 (2026-12-17)
PERIODS = {'design': ('1900-01-01', '2015-12-31'),
           'valid': ('2016-01-01', '2021-12-31'),
           'holdout': ('2022-01-01', '2099-12-31')}
SLIP_BPS = {'SPY': 2, 'QQQ': 2, 'SPYM': 2, 'QQQM': 2, 'IWM': 3, 'AGG': 3, 'VBMFX': 0,
            'USMV': 3, 'SPLV': 3, 'QUAL': 3, 'MTUM': 3}
HALF_SPREAD_POST = {'SPY': .005, 'QQQ': .005, 'IWM': .005, 'AGG': .005, 'SPYM': .005, 'QQQM': .01,
                    'USMV': .01, 'SPLV': .01, 'QUAL': .015, 'MTUM': .03, 'VBMFX': 0}

_cache = {}
def px(t):
    if t not in _cache:
        d = pd.read_csv(os.path.join(DATA, 'yf_%s.csv' % t.replace('^', '')), index_col=0, parse_dates=True)
        d = d[['Open', 'High', 'Low', 'Close', 'Adj Close', 'Dividends']].dropna(subset=['Open', 'Close'])
        d = d[d.index >= '1993-01-29'] if t not in ('VIX', '^VIX', 'GSPC') else d
        _cache[t] = d
    return _cache[t]

def rf_daily(index):
    """T-bill annual rate (decimal) aligned to index, forward filled."""
    if 'rf' not in _cache:
        r = pd.read_csv(os.path.join(DATA, 'fred_DTB3.csv'), index_col=0, parse_dates=True).iloc[:, 0]
        _cache['rf'] = pd.to_numeric(r, errors='coerce').ffill() / 100
    return _cache['rf'].reindex(index, method='ffill')

def half_spread(t, date):
    if t == 'VBMFX': return 0.0
    if date < pd.Timestamp('1997-06-24'): return 0.0625
    if date < pd.Timestamp('2001-04-09'): return 0.03125
    if date < pd.Timestamp('2007-01-01'): return max(0.01, HALF_SPREAD_POST.get(t, .01))
    return HALF_SPREAD_POST.get(t, .01)

REGIMES = {
    # commission(shares, value), extra % per order, monthly fee USD, margin spread over T-bill
    'ibkr':   dict(comm=lambda sh, v: min(max(1.0, 0.005 * sh), 0.01 * v), pct=0.0, fee_m=0.0, mspread=0.015),
    'ws_usd': dict(comm=lambda sh, v: 0.0, pct=0.0, fee_m=10.0 / 1.448, mspread=0.03),
    'ws_cad': dict(comm=lambda sh, v: 0.0, pct=0.015, fee_m=0.0, mspread=0.03),
    'gross':  dict(comm=lambda sh, v: 0.0, pct=0.0, fee_m=0.0, mspread=0.0),
}

def simulate(weights, start, end, regime='ibkr', cash_haircut=0.005, start_usd=START_USD, tol=0.05,
             cash_rate=True, fractional=False):
    """weights: dict ticker -> DataFrame with columns w_id, w_on on a trading-day index.
    Returns dict with daily equity Series (at closes) and order log stats."""
    R = REGIMES[regime]
    if regime == 'gross': fractional = True
    tick = list(weights)
    idx = None
    for t in tick:
        i = px(t).index
        idx = i if idx is None else idx.intersection(i)
    idx = idx[(idx >= start) & (idx <= end)]
    for t in tick:
        w = weights[t].reindex(idx)
        first = w[['w_id', 'w_on']].dropna().index
        if len(first): idx = idx[idx >= first[0]]
    O = {t: px(t)['Open'].reindex(idx).values for t in tick}
    C = {t: px(t)['Close'].reindex(idx).values for t in tick}
    DV = {t: px(t)['Dividends'].reindex(idx).fillna(0).values for t in tick}
    WID = {t: weights[t]['w_id'].reindex(idx).fillna(0).values for t in tick}
    WON = {t: weights[t]['w_on'].reindex(idx).fillna(0).values for t in tick}
    rf = rf_daily(idx).fillna(0).values
    n = len(idx)
    cash = start_usd; sh = {t: 0.0 for t in tick}
    eq = np.empty(n); orders = 0; costs = 0.0; turnover = 0.0
    inmkt = np.zeros(n)
    month = None

    def trade(t, price, target_w, equity, date):
        nonlocal cash, orders, costs, turnover
        if equity <= 0: return
        tgt = target_w * equity / price
        if not fractional: tgt = np.floor(tgt) if tgt >= 0 else -np.floor(-tgt)
        d = tgt - sh[t]
        if abs(d) < 1e-9: return
        # tolerance: skip small rebalances unless entering/exiting fully
        if tgt != 0 and sh[t] != 0 and abs(d) * price < tol * equity: return
        hs = 0.0 if regime == 'gross' else half_spread(t, date)
        slip = 0.0 if regime == 'gross' else SLIP_BPS.get(t, 3) / 1e4 * price
        fill = price + np.sign(d) * (hs + slip)
        val = abs(d) * fill
        c = R['comm'](abs(d), val) + R['pct'] * val
        cash -= d * fill + c
        sh[t] = tgt
        orders += 1; costs += c + abs(d) * (hs + slip); turnover += val

    for i in range(n):
        date = idx[i]
        # overnight: dividends to holders (ex-date)
        for t in tick:
            if DV[t][i] and sh[t]: cash += sh[t] * DV[t][i]
        # monthly fee
        if R['fee_m'] and date.month != month:
            if month is not None: cash -= R['fee_m']
            month = date.month
        # open orders
        if any(abs(WID[t][i] - (WON[t][i - 1] if i else 0)) > 1e-12 or i == 0 for t in tick):
            E = cash + sum(sh[t] * O[t][i] for t in tick)
            for t in sorted(tick, key=lambda t: WID[t][i] - (sh[t] * O[t][i] / max(E, 1))):  # sells first
                trade(t, O[t][i], WID[t][i], E, date)
        inmkt[i] = 0.5 * (any(sh[t] for t in tick))
        # close orders
        E = cash + sum(sh[t] * C[t][i] for t in tick)
        for t in sorted(tick, key=lambda t: WON[t][i] - (sh[t] * C[t][i] / max(E, 1))):
            trade(t, C[t][i], WON[t][i], E, date)
        inmkt[i] += 0.5 * (any(sh[t] for t in tick))
        E = cash + sum(sh[t] * C[t][i] for t in tick)
        eq[i] = E
        # interest on overnight cash balance until next trading day
        if i + 1 < n and cash_rate:
            days = (idx[i + 1] - date).days
            r = max(rf[i] - cash_haircut, 0) if cash >= 0 else rf[i] + R['mspread']
            cash *= (1 + r * days / 365)
    years = (idx[-1] - idx[0]).days / 365.25 if n > 1 else np.nan
    return dict(eq=pd.Series(eq, idx), orders=orders, costs=costs, turnover=turnover, years=years,
                inmkt=float(inmkt.mean()), start_usd=start_usd)

def metrics(res):
    eq = res['eq']; r = eq.pct_change().dropna()
    rf = rf_daily(r.index).fillna(0)
    ex = r - rf / 252
    yrs = res['years']
    cagr = (eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1 if yrs > 0 else np.nan
    vol = r.std() * np.sqrt(252)
    sharpe = ex.mean() / ex.std() * np.sqrt(252) if ex.std() > 0 else np.nan
    mdd = (eq / eq.cummax() - 1).min()
    return dict(cagr=cagr, vol=vol, sharpe=sharpe, mdd=mdd, inmkt=res['inmkt'],
                orders_yr=res['orders'] / yrs if yrs else np.nan,
                cost_yr_pct=res['costs'] / yrs / eq.mean(),
                start=str(eq.index[0].date()), end=str(eq.index[-1].date()), final=eq.iloc[-1])

# ---------- weight helpers ----------
def hold_close_to_close(t, held_days):
    """held_days: boolean Series on trading days = hold over that whole day (overnight before + intraday).
    Orders at the close of the previous day (MOC). Signal must be known at that earlier close."""
    h = held_days.astype(float)
    return pd.DataFrame({'w_id': h, 'w_on': h.shift(-1).fillna(0)})

def signal_next_open(t, sig, lev=1.0):
    """sig: Series known at the close of day t (1 = want position). Order at the NEXT open, held until the
    open after the signal changes."""
    w = (sig.astype(float) * lev).shift(1).fillna(0)
    return pd.DataFrame({'w_id': w, 'w_on': w})

def signal_next_close(t, sig, lev=1.0):
    """Enter/exit at the NEXT close (one full day delay)."""
    s = sig.astype(float).shift(1).fillna(0) * lev   # position taken at close of t+1
    return pd.DataFrame({'w_id': s.shift(1).fillna(0), 'w_on': s})

def signal_same_close(t, sig, lev=1.0):
    """MOC approximation: signal from close t traded at close t (flag: approximated with daily data)."""
    s = sig.astype(float) * lev
    return pd.DataFrame({'w_id': s.shift(1).fillna(0), 'w_on': s})

def buy_hold(t, index=None):
    i = px(t).index if index is None else index
    return pd.DataFrame({'w_id': 1.0, 'w_on': 1.0}, index=i)

# ---------- trial log ----------
TRIALS = os.path.join(ROOT, 'trials.csv')
FIELDS = ['ts', 'id', 'family', 'desc', 'period', 'regime', 'cagr', 'vol', 'sharpe', 'mdd', 'inmkt', 'orders_yr',
          'cost_yr_pct', 'start', 'end', 'final', 'spy_cagr', 'spy_sharpe', 'spy_mdd', 'rule_pass']
def log_trial(row):
    new = not os.path.exists(TRIALS)
    with open(TRIALS, 'a', newline='') as f:
        w = csv.DictWriter(f, FIELDS, extrasaction='ignore')
        if new: w.writeheader()
        w.writerow({**row, 'ts': time.strftime('%Y-%m-%d %H:%M')})

def rule_pass(m, b):
    a = (m['sharpe'] >= b['sharpe'] + 0.2) and (m['mdd'] >= 2 / 3 * b['mdd'])
    c = (m['cagr'] >= b['cagr']) and (m['mdd'] >= b['mdd'])
    return bool(a or c)
