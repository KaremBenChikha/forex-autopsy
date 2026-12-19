"""Signal builders. Each returns a close-date indexed DataFrame of target weights (signed notional / equity) on PAIRS."""
import numpy as np, pandas as pd
from engine import load_all, PAIRS, USD_PAIR, ewm_vol, port_scale

MAJ9 = ["EUR_USD", "GBP_USD", "AUD_USD", "NZD_USD", "USD_CAD", "USD_CHF", "USD_JPY", "USD_NOK", "USD_SEK"]
G8_ALL = [p for p in PAIRS if "NOK" not in p and "SEK" not in p]  # 28 pairs of the 8 majors
CUR9 = ["EUR", "GBP", "AUD", "NZD", "CAD", "CHF", "JPY", "NOK", "SEK"]


def closes():
    return load_all()["C"]


def vol_scaled(sig, C, univ, target=0.10):
    """Per-pair inverse vol weights, then portfolio scaled to target vol."""
    v = ewm_vol(C[univ]) * np.sqrt(252)
    raw = sig[univ] / v
    raw = raw.replace([np.inf, -np.inf], 0).fillna(0)
    W = port_scale(raw, C[univ], target=target)
    return W.reindex(columns=PAIRS).fillna(0)


def trend_ma(univ, fast=50, slow=200, target=0.10):
    C = closes()[univ]
    sig = np.sign(C.rolling(fast).mean() - C.rolling(slow).mean())
    return vol_scaled(sig, closes(), univ, target)


def trend_tsmom(univ, lookbacks=(63, 126, 252), target=0.10):
    C = closes()[univ]
    sig = sum(np.sign(np.log(C).diff(L)) for L in lookbacks) / len(lookbacks)
    return vol_scaled(sig, closes(), univ, target)


def trend_breakout(univ, n_in=100, n_out=50, target=0.10):
    C = closes()[univ]
    hi_in, lo_in = C.rolling(n_in).max().shift(1), C.rolling(n_in).min().shift(1)
    hi_out, lo_out = C.rolling(n_out).max().shift(1), C.rolling(n_out).min().shift(1)
    pos = pd.DataFrame(0.0, index=C.index, columns=univ)
    cur = np.zeros(len(univ))
    Cv, a, b, c, d = C.values, hi_in.values, lo_in.values, hi_out.values, lo_out.values
    out = np.zeros_like(Cv)
    for t in range(len(Cv)):
        for k in range(len(univ)):
            x = Cv[t, k]
            if np.isnan(x) or np.isnan(a[t, k]):
                continue
            if cur[k] == 0:
                cur[k] = 1 if x > a[t, k] else (-1 if x < b[t, k] else 0)
            elif cur[k] > 0 and x < d[t, k]:
                cur[k] = -1 if x < b[t, k] else 0
            elif cur[k] < 0 and x > c[t, k]:
                cur[k] = 1 if x > a[t, k] else 0
        out[t] = cur
    pos = pd.DataFrame(out, index=C.index, columns=univ)
    return vol_scaled(pos, closes(), univ, target)


# ------------------------------------------------------------ currency-level (vs USD) cross-sectional books
def ccy_returns():
    C = closes()
    out = {}
    for c in CUR9:
        p, s = USD_PAIR[c]
        out[c] = np.log(C[p]) * s  # log price of currency c in USD
    return pd.DataFrame(out)


def ccy_to_pairs(Wc):
    W = pd.DataFrame(0.0, index=Wc.index, columns=PAIRS)
    for c in CUR9:
        p, s = USD_PAIR[c]
        W[p] = Wc[c].fillna(0) * s
    return W


def monthly_hold(score_fn_rows, idx):
    """Rebalance on the last close of each month, hold the month."""
    me = pd.Series(idx, index=idx).groupby(idx.to_period("M")).transform("max")
    return me


def xs_book(score, n_long=3, n_short=3, target=0.10, rebalance="M"):
    """Rank currencies by score; long top n, short bottom n, inverse-vol, then portfolio vol target. Monthly rebalance."""
    C = closes()
    L = ccy_returns()
    vol = L.diff().ewm(halflife=40, min_periods=60).std() * np.sqrt(252)
    rk = score.rank(axis=1, ascending=False)
    n = score.notna().sum(axis=1)
    sig = pd.DataFrame(0.0, index=score.index, columns=CUR9)
    sig[rk.le(n_long)] = 1.0
    sig[rk.gt(n - n_short, axis=0) & score.notna()] = -1.0
    sig[n < n_long + n_short] = 0.0
    raw = (sig / vol).replace([np.inf, -np.inf], 0).fillna(0)
    if rebalance == "M":
        key = raw.index.to_period("M")
        last = raw.groupby(key).tail(1)
        raw = last.reindex(raw.index).ffill().fillna(0)
    Wp = ccy_to_pairs(raw)
    univ = [USD_PAIR[c][0] for c in CUR9]
    W = port_scale(Wp[univ], C[univ], target=target)
    if rebalance == "M":
        key = W.index.to_period("M")
        W = W.groupby(key).tail(1).reindex(W.index).ffill().fillna(0)
    return W.reindex(columns=PAIRS).fillna(0)


def rate_diff_monthly(lag_months=1):
    """3m interbank rate of each currency minus USD, known with a lag (FRED monthly averages)."""
    R = load_all()["R"]
    Rl = R.shift(lag_months)  # value of month m usable from month m+lag
    idx = closes().index
    Rd = Rl.reindex(pd.DatetimeIndex(idx.to_period("M").to_timestamp()), method="ffill")
    Rd.index = idx
    return Rd


def carry_score(lag_months=1):
    Rd = rate_diff_monthly(lag_months)
    return pd.DataFrame({c: Rd[c] - Rd["USD"] for c in CUR9})


def mom_score(L=252, skip=21):
    Lc = ccy_returns()
    return Lc.shift(skip) - Lc.shift(L)


def value_score(L=1260):
    """Long-term reversal proxy for value: minus deviation of log price from its 5-year average."""
    Lc = ccy_returns()
    return -(Lc - Lc.rolling(L, min_periods=int(L * 0.8)).mean())


def riskoff_filter(kind="spx200"):
    """1 = risk on, 0 = risk off, on close dates."""
    C = closes()
    if kind == "spx200":
        s = pd.read_parquet(__import__("engine").HERE + "/data/D/SPX500_USD.parquet")
        t = s.time.dt.tz_convert("America/New_York")
        s = s[t.dt.dayofweek.isin([6, 0, 1, 2, 3]).values]
        end = pd.DatetimeIndex((s.time.dt.tz_convert("America/New_York") + pd.Timedelta(days=1)).dt.date)
        px = pd.Series(((s.bid_c + s.ask_c) / 2).values, index=end)
        px = px[~px.index.duplicated(keep="last")]
        f = (px > px.rolling(200).mean()).astype(float)
        return f.reindex(C.index, method="ffill").fillna(0)
    if kind == "audjpy100":
        a = C["AUD_JPY"]
        return (a > a.rolling(100).mean()).astype(float)
    raise ValueError(kind)


def mean_reversion(univ, n=3, z=2.0, hold=5):
    """Fade an n-day move larger than z sigmas; hold `hold` days. Returns sign signals (sizing is by risk per trade)."""
    C = closes()[univ]
    r = np.log(C).diff()
    sd = r.ewm(halflife=40, min_periods=60).std()
    mv = np.log(C).diff(n) / (sd * np.sqrt(n))
    trig = -np.sign(mv).where(mv.abs() > z, 0)
    out = np.zeros(trig.shape)
    tv = trig.fillna(0).values
    cnt = np.zeros(len(univ)); cur = np.zeros(len(univ))
    for t in range(len(tv)):
        for k in range(len(univ)):
            if tv[t, k] != 0:
                cur[k] = tv[t, k]; cnt[k] = hold
            elif cnt[k] > 0:
                cnt[k] -= 1
                if cnt[k] == 0:
                    cur[k] = 0
        out[t] = cur
    return pd.DataFrame(out, index=C.index, columns=univ).reindex(columns=PAIRS).fillna(0)


def sigma_exec():
    """Daily return sigma per pair, exec-aligned (for stops)."""
    from engine import to_exec
    return to_exec(ewm_vol(closes()))


def pair_carry(n=3, min_net=0.005, target=0.10, univ=None):
    """Net-of-markup pair carry: for each pair, net carry = |rate diff (lagged 1 month)| - OANDA markup; hold the n pairs
    with the highest net carry (if above min_net) in the carry direction, inverse-vol, portfolio vol target, monthly."""
    d = load_all()
    univ = univ or PAIRS
    Rd = rate_diff_monthly(1)
    mk = dict(zip(PAIRS, d["markup"]))
    diff = pd.DataFrame({p: Rd[p.split("_")[0]] - Rd[p.split("_")[1]] for p in univ})
    net = diff.abs() - pd.Series({p: mk[p] for p in univ})
    rk = net.rank(axis=1, ascending=False)
    sel = rk.le(n) & net.gt(min_net)
    sig = np.sign(diff).where(sel, 0.0)
    C = closes()
    vol = ewm_vol(C[univ]) * np.sqrt(252)
    raw = (sig / vol).replace([np.inf, -np.inf], 0).fillna(0)
    key = raw.index.to_period("M")
    raw = raw.groupby(key).tail(1).reindex(raw.index).ffill().fillna(0)
    W = port_scale(raw, C[univ], target=target)
    W = W.groupby(W.index.to_period("M")).tail(1).reindex(W.index).ffill().fillna(0)
    return W.reindex(columns=PAIRS).fillna(0)
