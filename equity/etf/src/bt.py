"""Daily ETF backtester for a $10,000 retail account.

Conventions (see FINDINGS.md section 2):
- Signals use adjusted closes up to and including day t. Target weights dated t are executed at the CLOSE of the
  next session t+1 (market-on-close order). Never the same close.
- Total return through Yahoo adjusted closes; whole-share sizing uses the real (unadjusted) close.
- Costs per order: broker commission + half spread + 2 bps slippage.
    IBKR  : USD 0.005/share, min USD 1, max 1% of trade value (IBKR Pro Fixed, verified 2026-12-18);
            CAD->USD once at start: 0.2 bp, min USD 2.
    WS_CAD: Wealthsimple, no commission, 1.5% FX on every buy and every sell (CAD account).
    WS_USD: Wealthsimple USD account, no commission, USD 10/month, 1.0% one-time conversion of the $10,000.
- Cash earns 3M T-bill - 0.5% (floored at 0); negative cash (leverage) pays Fed funds + 1.5% (IBKR Pro <100k).
- Orders smaller than BAND of NAV are skipped, except full exits.
"""
import os, numpy as np, pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'data'))
CAP0 = 10_000.0
BAND = 0.02
SLIP = 2e-4
PERIODS = {'design': ('1900-01-01', '2015-12-31'), 'valid': ('2016-01-01', '2021-12-31'),
           'holdout': ('2022-01-01', '2026-12-31')}
LIQ1 = set('SPY QQQ IWM EFA EEM VTI TLT IEF SHY AGG GLD BIL LQD HYG XLB XLE XLF XLI XLK XLP XLU XLV XLY'.split())
LEV = set('SSO UPRO TMF TQQQ UBT TYD UGL'.split())

_cache = {}
def _yf(t):
    if t not in _cache:
        df = pd.read_csv(os.path.join(D, 'yf_%s.csv' % t.replace('^', 'IDX_')), index_col=0, parse_dates=True)
        _cache[t] = df
    return _cache[t]

def fred(s):
    df = pd.read_csv(os.path.join(D, 'fred_%s.csv' % s), index_col=0, parse_dates=True)
    return df.iloc[:, 0]

class Data:
    def __init__(self, tickers):
        cal = _yf('SPY').index
        self.tk = list(tickers)
        A, C = {}, {}
        for t in self.tk:
            df = _yf(t)
            A[t] = df['Adj Close'].reindex(cal).ffill(limit=3)
            C[t] = df['Close'].reindex(cal).ffill(limit=3)
        self.A = pd.DataFrame(A); self.C = pd.DataFrame(C)
        self.idx = cal
        tb = fred('DTB3').reindex(cal).ffill() / 100
        ff = fred('DFF').reindex(cal).ffill() / 100
        self.tbill = tb
        self.r_cash = (tb - 0.005).clip(lower=0) / 252
        self.r_borrow = (ff + 0.015) / 252
        self.r_bill = tb / 252                      # for Sharpe excess
        self.first = {t: self.A[t].first_valid_index() for t in self.tk}

def half_spread(t, price, date):
    base = 1e-4 if t in LIQ1 else (3e-4 if t in LEV else 2e-4)
    if date.year < 2010: base *= 2
    return max(base, 0.005 / price)

def run(data, W, start, end, regime='IBKR', cap=CAP0, band=BAND):
    """W: DataFrame of target weights (columns subset of data.tk), rows on signal dates only.
    Returns dict with nav Series, costs, orders, traded value."""
    idx = data.idx[(data.idx >= pd.Timestamp(start)) & (data.idx <= pd.Timestamp(end))]
    cols = list(W.columns)
    A = data.A[cols].reindex(idx).values; C = data.C[cols].reindex(idx).values
    # execution schedule: weights from signal day t executed at next session close
    Wd = W.reindex(data.idx)
    Wexec = Wd.shift(1).reindex(idx)
    # the first day: if the last signal before start exists, execute it at the first close
    prev = W[W.index < idx[0]]
    pend0 = prev.iloc[-1].values if len(prev) else None
    Wv = Wexec.values
    rc = data.r_cash.reindex(idx).values; rb = data.r_borrow.reindex(idx).values
    units = np.zeros(len(cols)); cash = cap
    costs = 0.0; orders = 0; traded = 0.0
    if regime == 'IBKR': c0 = max(2.0, cap * 0.2e-4); cash -= c0; costs += c0
    if regime == 'WS_USD': c0 = cap * 0.01; cash -= c0; costs += c0
    nav = np.empty(len(idx)); last_month = idx[0].month
    for i, d in enumerate(idx):
        # accrue cash interest for the day
        if i > 0:
            cash += cash * (rc[i] if cash > 0 else rb[i])
        if regime == 'WS_USD' and d.month != last_month:
            cash -= 10.0; costs += 10.0
        last_month = d.month
        a = A[i]; px = C[i]
        val = np.where(np.isnan(a), 0.0, units * np.nan_to_num(a))
        V = val.sum() + cash
        w = Wv[i] if i > 0 else (pend0 if pend0 is not None else Wv[i])
        if w is not None and not np.all(np.isnan(w)):
            w = np.nan_to_num(np.asarray(w, float))
            cur_sh = np.where(units != 0, units * np.nan_to_num(a) / np.where(np.isnan(px), 1, px), 0.0)
            # sells first then buys (cash may go slightly negative only if leverage intended)
            order = np.argsort(w * V - val)
            for j in order:
                if np.isnan(px[j]) or np.isnan(a[j]):
                    continue
                tgt_sh = np.floor(max(w[j], 0) * V / px[j])
                dsh = tgt_sh - cur_sh[j]
                if tgt_sh == 0 and cur_sh[j] != 0:
                    dsh = -cur_sh[j]
                tv = abs(dsh) * px[j]
                if tv < 1e-9 or (tgt_sh != 0 and tv < band * V):
                    continue
                if regime == 'IBKR':
                    com = min(max(1.0, 0.005 * abs(dsh)), 0.01 * tv)
                elif regime == 'WS_CAD':
                    com = 0.015 * tv
                else:
                    com = 0.0
                c = com + tv * (half_spread(cols[j], px[j], d) + SLIP)
                cash -= dsh * px[j] + c
                units[j] += dsh * px[j] / a[j]
                costs += c; orders += 1; traded += tv
            val = units * np.nan_to_num(a)
            V = val.sum() + cash
        nav[i] = V
    nav = pd.Series(nav, idx)
    return dict(nav=nav, costs=costs, orders=orders, traded=traded)

def metrics(r, data):
    nav = r['nav']; ret = nav.pct_change().dropna()
    yrs = (nav.index[-1] - nav.index[0]).days / 365.25
    cagr = (nav.iloc[-1] / CAP0) ** (1 / yrs) - 1
    ex = ret - data.r_bill.reindex(ret.index).values
    sharpe = ex.mean() / ex.std() * np.sqrt(252) if ex.std() > 0 else np.nan
    dd = (nav / nav.cummax() - 1).min()
    return dict(start=str(nav.index[0].date()), end=str(nav.index[-1].date()), years=round(yrs, 2),
                cagr=cagr, vol=ret.std() * np.sqrt(252), sharpe=sharpe, maxdd=dd,
                turnover=r['traded'] / nav.mean() / yrs / 2, trades_yr=r['orders'] / yrs,
                cost_drag=r['costs'] / nav.mean() / yrs, final=nav.iloc[-1])

# ---------------- signal helpers ----------------
def rebal_dates(idx, freq='M', offset=0):
    """Signal dates: last trading day of each month (offset k: k-th trading day before month end, negative = after).
    freq 'W': last trading day of each week; 'Q': quarter end."""
    s = pd.Series(idx, idx)
    if freq == 'D':
        return idx
    if freq == 'W':
        g = s.groupby([idx.isocalendar().year.values, idx.isocalendar().week.values])
    elif freq == 'Q':
        g = s.groupby([idx.year, idx.quarter])
    elif freq == 'Y':
        g = s.groupby(idx.year)
    else:
        g = s.groupby([idx.year, idx.month])
    if offset >= 0:
        out = g.apply(lambda x: x.iloc[max(len(x) - 1 - offset, 0)])
    else:
        out = g.apply(lambda x: x.iloc[min(-offset - 1, len(x) - 1)])
    return pd.DatetimeIndex(out.values)
