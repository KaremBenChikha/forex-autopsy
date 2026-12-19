"""All strategy variants, by family. Each variant: (id, family, desc, builder) where builder() -> weights dict."""
import numpy as np, pandas as pd
from lab import px, hold_close_to_close, signal_next_open, signal_next_close, signal_same_close, buy_hold

def ac(t): return px(t)['Adj Close']

def rsi(s, n):
    d = s.diff(); up = d.clip(lower=0); dn = -d.clip(upper=0)
    au = up.ewm(alpha=1 / n, adjust=False).mean(); ad = dn.ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + au / ad)

# ---------- calendar ----------
def cal(t='SPY'):
    idx = px(t).index
    s = pd.Series(idx, idx)
    ym = idx.year * 12 + idx.month
    g = pd.Series(1, idx).groupby(ym)
    fwd = g.cumsum()                                    # 1 = first trading day of month
    back = g.cumsum() - g.transform('sum') - 1          # -1 = last trading day
    nxt = s.shift(-1)
    bdays_between = pd.Series([np.busday_count(a.date(), b.date()) if pd.notna(b) else 1
                               for a, b in zip(idx, nxt)], idx)
    pre_hol = bdays_between > 1                         # a weekday holiday follows
    # options expiry: third Friday (or prior trading day if holiday)
    opex = pd.Series(False, idx)
    for y, m in sorted(set(zip(idx.year, idx.month))):
        d = pd.Timestamp(y, m, 1); f = d + pd.Timedelta(days=(4 - d.weekday()) % 7 + 14)
        c = idx[(idx <= f) & (idx >= f - pd.Timedelta(days=3))]
        if len(c): opex[c[-1]] = True
    fomc = pd.Series(False, idx)
    fd = pd.read_csv(__import__('os').path.join(__import__('lab').ROOT, 'ref', 'fomc_dates.csv'), parse_dates=[0]).iloc[:, 0]
    fomc[idx.intersection(pd.DatetimeIndex(fd))] = True
    return pd.DataFrame(dict(fwd=fwd, back=back, pre_hol=pre_hol, opex=opex, fomc=fomc))

def tom(m, n, t='SPY'):
    c = cal(t); held = (c.back >= -m) | (c.fwd <= n)
    return {t: hold_close_to_close(t, held)}

def held_days(mask, t='SPY'):
    return {t: hold_close_to_close(t, mask)}

def opex_week(t='SPY', after=False):
    c = cal(t); idx = c.index; held = pd.Series(False, idx)
    for d in idx[c.opex]:
        if after:
            w = idx[(idx > d) & (idx <= d + pd.Timedelta(days=7))]
        else:
            w = idx[(idx <= d) & (idx > d - pd.Timedelta(days=d.weekday() + 1))]
        held[w] = True
    return {t: hold_close_to_close(t, held)}

def sell_in_may(t='SPY'):
    idx = px(t).index; held = pd.Series(~idx.month.isin([5, 6, 7, 8, 9, 10]), idx)
    return {t: hold_close_to_close(t, held)}

# ---------- overnight ----------
def overnight(t, trend=False, intraday=False):
    idx = px(t).index
    if intraday:
        return {t: pd.DataFrame({'w_id': 1.0, 'w_on': 0.0}, index=idx)}
    w_on = pd.Series(1.0, idx)
    if trend:
        f = (ac(t) > ac(t).rolling(200).mean()).astype(float)   # known at close t, order at close t: MOC
        w_on = f                                                # flagged: approximated MOC
    return {t: pd.DataFrame({'w_id': 0.0, 'w_on': w_on}, index=idx)}

# ---------- mean reversion ----------
def mr_signal(t, kind, p, trend=True, exit='sma5', smalen=200, xth=70):
    c = ac(t); idx = c.index
    sma200 = c.rolling(smalen).mean(); up = c > sma200 if trend else pd.Series(True, idx)
    if kind == 'rsi2':
        r = rsi(c, 2); entry = (r < p) & up
    elif kind == 'down':
        dn = c < c.shift(1); run = dn.groupby((~dn).cumsum()).cumsum(); entry = (run >= p) & up
    elif kind == 'ibs':
        h, l, cl = px(t)['High'], px(t)['Low'], px(t)['Close']
        entry = ((cl - l) / (h - l) < p) & up
    if exit == 'sma5':
        ex = c > c.rolling(5).mean()
    elif exit == 'rsi70':
        ex = rsi(c, 2) > xth
    elif exit.startswith('sma') and exit != 'sma5':
        ex = c > c.rolling(int(exit[3:])).mean()
    elif exit == 'upclose':
        ex = c > c.shift(1)
    pos = np.zeros(len(idx)); inpos = False
    E = entry.values; X = ex.values
    for i in range(len(idx)):
        if not inpos and E[i]: inpos = True
        elif inpos and X[i]: inpos = False
        pos[i] = inpos
    return pd.Series(pos, idx)

def mr(t, kind, p, trend=True, exit='sma5', exe='open', smalen=200, xth=70, lev=1.0):
    s = mr_signal(t, kind, p, trend, exit, smalen, xth)
    f = {'open': signal_next_open, 'close': signal_next_close, 'moc': signal_same_close}[exe]
    return {t: f(t, s, lev)}

def wmax(*ws):
    out = {}
    for w in ws:
        for t, df in w.items():
            out[t] = df if t not in out else np.maximum(out[t], df.reindex(out[t].index).fillna(0))
    return out

# ---------- VIX ----------
def vix_level(x, t='SPY', exe='open'):
    v = px('VIX')['Close'].reindex(px(t).index).ffill()
    s = v < x
    f = {'open': signal_next_open, 'close': signal_next_close}[exe]
    return {t: f(t, s)}

def vix_ts(th, t='SPY'):
    idx = px(t).index
    v = px('VIX')['Close'].reindex(idx).ffill(); v3 = px('VIX3M')['Close'].reindex(idx).ffill()
    s = (v / v3 < th).astype(float)
    w = signal_next_open(t, s)
    w[v3.shift(1).isna().values] = np.nan     # undefined before VIX3M exists
    return {t: w}

# ---------- factor ETFs ----------
def rotation(univ, lb_months, abs_filter=False):
    idx = None
    for u in univ:
        idx = px(u).index if idx is None else idx.intersection(px(u).index)
    P = pd.DataFrame({u: ac(u).reindex(idx) for u in univ})
    me = pd.Series(idx, idx).groupby(idx.year * 12 + idx.month).transform('max') == pd.Series(idx, idx)
    lb = lb_months * 21
    mom = P / P.shift(lb) - 1
    pick = pd.DataFrame(0.0, idx, univ)
    cur = None
    for d in idx[me.values]:
        if mom.loc[d].isna().any(): continue
        cur = mom.loc[d].idxmax()
        if abs_filter and mom.loc[d, cur] < 0: cur = None
        pick.loc[d] = 0.0
        if cur: pick.loc[d, cur] = 1.0
        pick.loc[d, '_set'] = 1
    pick = pick.where(pick.get('_set', pd.Series(np.nan, idx)).notna()).ffill().drop(columns='_set', errors='ignore')
    first = pick.dropna().index[0]
    out = {}
    for u in univ:
        s = pick[u]
        w = signal_next_open(u, s.fillna(0))
        w[w.index <= first] = np.nan
        out[u] = w
    return out

def lowvol_regime(t_risk='SPY', t_def='USMV'):
    idx = px(t_risk).index.intersection(px(t_def).index)
    up = (ac(t_risk) > ac(t_risk).rolling(200).mean()).reindex(idx)
    a = signal_next_open(t_risk, up.astype(float)); b = signal_next_open(t_def, (~up).astype(float))
    return {t_risk: a, t_def: b}

def variants():
    V = []
    add = lambda i, f, d, b: V.append((i, f, d, b))
    # 1 overnight
    for t in ['SPY', 'QQQ']:
        add(f'ON-{t}', 'overnight', f'{t} long close->open every day (buy MOC, sell MOO)', lambda t=t: overnight(t))
        add(f'ON-{t}-T', 'overnight', f'{t} overnight only when above 200d SMA (MOC approx)', lambda t=t: overnight(t, True))
        add(f'ID-{t}', 'overnight', f'{t} intraday only open->close (control)', lambda t=t: overnight(t, intraday=True))
    # 2 calendar
    for m in [1, 2, 3]:
        for n in [2, 3, 4]:
            add(f'TOM-{m}-{n}', 'calendar', f'SPY held last {m} and first {n} trading days of month (MOC, dates known)', lambda m=m, n=n: tom(m, n))
    c = cal()
    add('PREHOL-1', 'calendar', 'SPY held the trading day before a market holiday', lambda: held_days(c.pre_hol))
    add('PREHOL-2', 'calendar', 'SPY held 2 trading days before a market holiday', lambda: held_days(c.pre_hol | c.pre_hol.shift(-1, fill_value=False)))
    add('FOMC-0', 'calendar', 'SPY held FOMC announcement day only', lambda: held_days(c.fomc))
    add('FOMC-1', 'calendar', 'SPY held day before FOMC announcement only', lambda: held_days(c.fomc.shift(-1, fill_value=False)))
    add('FOMC-10', 'calendar', 'SPY held day before and day of FOMC announcement', lambda: held_days(c.fomc | c.fomc.shift(-1, fill_value=False)))
    add('OPEX-W', 'calendar', 'SPY held options-expiry week (Mon to expiry Fri)', lambda: opex_week())
    add('OPEX-A', 'calendar', 'SPY held the week after expiry', lambda: opex_week(after=True))
    add('MAY', 'calendar', 'SPY held Nov-Apr, cash May-Oct (sell in May)', lambda: sell_in_may())
    add('CAL-U', 'calendar', 'SPY held TOM(1,3) or pre-holiday or FOMC day-before/day-of', lambda: held_days(((c.back >= -1) | (c.fwd <= 3)) | c.pre_hol | c.fomc | c.fomc.shift(-1, fill_value=False)))
    # 3 mean reversion
    for t in ['SPY', 'QQQ']:
        for p in [5, 10, 20]:
            for ex in ['sma5', 'rsi70']:
                add(f'MR-RSI{p}-{ex}-{t}', 'meanrev', f'{t} RSI2<{p} above SMA200, exit {ex}, next open', lambda t=t, p=p, ex=ex: mr(t, 'rsi2', p, True, ex))
        for p in [3, 4]:
            add(f'MR-DN{p}-{t}', 'meanrev', f'{t} {p} down closes above SMA200, exit first up close, next open', lambda t=t, p=p: mr(t, 'down', p, True, 'upclose'))
        add(f'MR-IBS-{t}', 'meanrev', f'{t} IBS<0.2 above SMA200, exit close>SMA5, next open', lambda t=t: mr(t, 'ibs', 0.2, True, 'sma5'))
        add(f'MR-RSI10-NT-{t}', 'meanrev', f'{t} RSI2<10 no trend filter, exit sma5, next open', lambda t=t: mr(t, 'rsi2', 10, False, 'sma5'))
        add(f'MR-RSI10-MOC-{t}', 'meanrev', f'{t} RSI2<10 above SMA200, exit sma5, SAME close (MOC approx)', lambda t=t: mr(t, 'rsi2', 10, True, 'sma5', 'moc'))
        add(f'MR-RSI10-NC-{t}', 'meanrev', f'{t} RSI2<10 above SMA200, exit sma5, NEXT close', lambda t=t: mr(t, 'rsi2', 10, True, 'sma5', 'close'))
    # robustness of the RSI2 rule (+-30 %)
    for t in ['SPY', 'QQQ']:
        for p in [7, 13]:
            add(f'MR-R-p{p}-{t}', 'meanrev-robust', f'{t} RSI2<{p}, exit RSI2>70, SMA200', lambda t=t, p=p: mr(t, 'rsi2', p, True, 'rsi70'))
        for x in [49, 91]:
            add(f'MR-R-x{x}-{t}', 'meanrev-robust', f'{t} RSI2<10, exit RSI2>{x}, SMA200', lambda t=t, x=x: mr(t, 'rsi2', 10, True, 'rsi70', xth=x))
        for L in [140, 260]:
            add(f'MR-R-s{L}-{t}', 'meanrev-robust', f'{t} RSI2<10, exit RSI2>70, SMA{L}', lambda t=t, L=L: mr(t, 'rsi2', 10, True, 'rsi70', smalen=L))
    # robustness of the IBS rule (+-30 %), added after validation, see PREREGISTRATION addendum
    for t in ['QQQ', 'SPY']:
        for p in [0.14, 0.26]:
            add(f'IBS-R-p{p}-{t}', 'ibs-robust', f'{t} IBS<{p}, SMA200, exit close>SMA5', lambda t=t, p=p: mr(t, 'ibs', p, True, 'sma5'))
        for L in [140, 260]:
            add(f'IBS-R-s{L}-{t}', 'ibs-robust', f'{t} IBS<0.2, SMA{L}, exit close>SMA5', lambda t=t, L=L: mr(t, 'ibs', 0.2, True, 'sma5', smalen=L))
        for e in [4, 6]:
            add(f'IBS-R-e{e}-{t}', 'ibs-robust', f'{t} IBS<0.2, SMA200, exit close>SMA{e}', lambda t=t, e=e: mr(t, 'ibs', 0.2, True, f'sma{e}'))
        add(f'IBS-R-NT-{t}', 'ibs-robust', f'{t} IBS<0.2, no trend filter, exit close>SMA5', lambda t=t: mr(t, 'ibs', 0.2, False, 'sma5'))
    # 7 combinations (defined on design only)
    add('CMB-MR-L15', 'combo', 'SPY RSI2<10 above SMA200, exit RSI2>70, next open, 1.5x margin', lambda: mr('SPY', 'rsi2', 10, True, 'rsi70', lev=1.5))
    def sleeves():
        a = mr('SPY', 'rsi2', 10, True, 'rsi70', lev=0.5); b = mr('QQQ', 'rsi2', 10, True, 'rsi70', lev=0.5); return {**a, **b}
    add('CMB-MR-SQ', 'combo', '50 % sleeve SPY RSI2 rule + 50 % sleeve QQQ RSI2 rule', sleeves)
    add('CMB-MR-CAL', 'combo', 'SPY held if RSI2 rule is long OR TOM(1,3) OR FOMC day-before/day-of', lambda: wmax(mr('SPY', 'rsi2', 10, True, 'rsi70'), held_days(((c.back >= -1) | (c.fwd <= 3)) | c.fomc | c.fomc.shift(-1, fill_value=False))))
    # 4 VIX
    for x in [20, 25, 30]:
        add(f'VIX<{x}', 'vix', f'SPY when VIX close < {x}, else cash, next open', lambda x=x: vix_level(x))
    for th in [0.95, 1.0, 1.05]:
        add(f'VTS<{th}', 'vix', f'SPY when VIX/VIX3M < {th}, else cash, next open', lambda th=th: vix_ts(th))
    # 5 factor ETFs
    for t in ['USMV', 'SPLV', 'QUAL', 'MTUM']:
        add(f'BH-{t}', 'factor', f'{t} buy and hold', lambda t=t: {t: buy_hold(t)})
    for lb in [3, 6, 12]:
        add(f'ROT-{lb}', 'factor', f'monthly rotation to best {lb}m return of SPY/USMV/QUAL/MTUM', lambda lb=lb: rotation(['SPY', 'USMV', 'QUAL', 'MTUM'], lb))
    add('LV-REG', 'factor', 'SPY above SMA200 else USMV, next open', lambda: lowvol_regime())
    return V
