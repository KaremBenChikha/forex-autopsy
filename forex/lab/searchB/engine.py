"""searchB backtest engine: low-turnover FX on daily signals, executed at 09:00 New York from OANDA bid/ask H4 candles.

Conventions (fixed before any strategy was run):
- Signal: computed from OANDA daily mid closes (17:00 New York). Executed at the open of the 09:00 NY H4 bar of the
  next trading day (16 h later), buys at ask, sells at bid, plus 0.1 pip slippage per side (0.2 per round trip).
- Mark to market: execution-time mid to execution-time mid (09:00 to 09:00).
- Financing: every window crosses one 17:00 NY rollover; days charged = OANDA's table (Wed x3, USD_CAD Thu x3,
  Fri x1, weekend 0). Rate = 3-month interbank differential (FRED IR3TIB01, the month's own value) minus a markup per
  pair calibrated from OANDA's current long/short financing rates: markup = -(long + short) / 2.
- Stops: per position hard stop at entry -/+ stop_k daily sigmas (optionally trailing on window closes), checked on each
  H4 bar in order: a bar that opens beyond the stop fills at its open, otherwise at the stop; plus 0.5 pip extra slip.
  After a stop the pair is locked until the signal changes sign or lock_days pass.
- Positions are notionals in account currency (USD proxy for the CAD account; P&L conversion effect ignored).
  They drift with price; trades happen only when the target differs from the position by more than `band` (relative).
- Gross notional capped at 3x equity.
"""
import os, json, csv, datetime
import numpy as np, pandas as pd
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
NY = "America/New_York"
CCY = ["EUR", "GBP", "AUD", "NZD", "USD", "CAD", "CHF", "JPY"]
ORDER = {c: i for i, c in enumerate(CCY)}
PAIRS = [f"{a}_{b}" for a in CCY for b in CCY if ORDER[a] < ORDER[b]] + ["USD_NOK", "USD_SEK", "EUR_NOK", "EUR_SEK"]
USD_PAIR = {"EUR": ("EUR_USD", 1), "GBP": ("GBP_USD", 1), "AUD": ("AUD_USD", 1), "NZD": ("NZD_USD", 1),
            "CAD": ("USD_CAD", -1), "CHF": ("USD_CHF", -1), "JPY": ("USD_JPY", -1), "NOK": ("USD_NOK", -1),
            "SEK": ("USD_SEK", -1)}
FRED = {"USD": "US", "EUR": "EZ", "JPY": "JP", "GBP": "GB", "CHF": "CH", "AUD": "AU", "CAD": "CA", "NZD": "NZ",
        "NOK": "NO", "SEK": "SE"}
PERIODS = {"DESIGN": ("2005-01-01", "2020-12-31"), "VALIDATION": ("2021-01-01", "2023-12-31"),
           "HOLDOUT": ("2024-01-01", "2026-12-17")}
SLIP_PIP_SIDE = 0.1
STOP_EXTRA_PIP = 0.5


def pip(p):
    return 0.01 if p.endswith("JPY") else 0.0001


# ---------------------------------------------------------------- data
_CACHE = {}


def load_all():
    if "data" in _CACHE:
        return _CACHE["data"]
    # calendar: Mon-Fri NY dates with a 09:00 EUR_USD H4 bar
    eu = pd.read_parquet(f"{HERE}/data/H4/EUR_USD.parquet")
    t = eu.time.dt.tz_convert(NY)
    m = (t.dt.hour == 9) & (t.dt.dayofweek < 5)
    exec_ts = pd.DatetimeIndex(eu.time[m].values).tz_localize("UTC") if eu.time.dt.tz is None else pd.DatetimeIndex(eu.time[m])
    keep = ~pd.Index(exec_ts.tz_convert(NY).date).duplicated(keep="first")
    exec_ts = exec_ts[keep]
    dates = pd.DatetimeIndex(exec_ts.tz_convert(NY).date)
    T, K = len(dates), len(PAIRS)
    nb = 8
    exb = np.full((T, K), np.nan); exa = np.full((T, K), np.nan)
    bo = {k: np.full((T, K, nb), np.nan) for k in ("bid_o", "ask_o", "bid_h", "bid_l", "ask_h", "ask_l")}
    close = pd.DataFrame(index=None)
    closes = {}
    for k, p in enumerate(PAIRS):
        h = pd.read_parquet(f"{HERE}/data/H4/{p}.parquet")
        ht = h.time.dt.tz_convert(NY)
        is_exec = (ht.dt.hour == 9) & (ht.dt.dayofweek < 5)
        hd = pd.DatetimeIndex(ht.dt.date)
        pos = dates.get_indexer(hd)
        sel = is_exec.values & (pos >= 0)
        exb[pos[sel], k] = h.bid_o.values[sel]; exa[pos[sel], k] = h.ask_o.values[sel]
        # window assignment: bar belongs to the last exec time <= bar time
        w = np.searchsorted(exec_ts.as_unit("ns").asi8, h.time.values.astype("datetime64[ns]").astype(np.int64), side="right") - 1
        ok = w >= 0
        hh = h[ok].copy(); hh["w"] = w[ok]
        hh["j"] = hh.groupby("w").cumcount()
        hh = hh[hh.j < nb]
        for c in bo:
            bo[c][hh.w.values, k, hh.j.values] = hh[c].values
        d = pd.read_parquet(f"{HERE}/data/D/{p}.parquet")
        dt = d.time.dt.tz_convert(NY)
        d = d[dt.dt.dayofweek.isin([6, 0, 1, 2, 3]).values]
        end = pd.DatetimeIndex((d.time.dt.tz_convert(NY) + pd.Timedelta(days=1)).dt.date)
        cs = pd.Series(((d.bid_c + d.ask_c) / 2).values, index=end)
        closes[p] = cs[~cs.index.duplicated(keep="last")]
    C = pd.DataFrame(closes).sort_index()
    mid = (exb + exa) / 2
    midf = pd.DataFrame(mid, index=dates).ffill().values
    # rates
    rates = {}
    for c, f in FRED.items():
        r = pd.read_csv(f"{HERE}/data/rates/IR3TIB01{f}M156N.csv")
        r.columns = ["date", "v"]
        r["v"] = pd.to_numeric(r.v, errors="coerce")
        rates[c] = pd.Series(r.v.values / 100, index=pd.to_datetime(r.date))
    R = pd.DataFrame(rates).sort_index().ffill()
    inst = {o["name"]: o for o in json.load(open(f"{HERE}/instruments.json"))}
    markup = np.array([-(float(inst[p]["financing"]["longRate"]) + float(inst[p]["financing"]["shortRate"])) / 2 for p in PAIRS])
    # financing days charged for the rollover at 17:00 of exec date
    dow = dates.dayofweek.values
    days = np.ones((T, K))
    for k, p in enumerate(PAIRS):
        triple = 3 if p in ("USD_CAD",) else 2  # Thursday for USD_CAD, Wednesday otherwise
        days[dow == triple, k] = 3
    # rate differential base - quote, actual month value (accounting, not signal)
    Rm = R.reindex(pd.DatetimeIndex(dates.to_period("M").to_timestamp()), method="ffill")
    diff = np.zeros((T, K))
    for k, p in enumerate(PAIRS):
        b, q = p.split("_")
        diff[:, k] = Rm[b].values - Rm[q].values
    data = dict(dates=dates, exec_ts=exec_ts, exb=exb, exa=exa, mid=midf, bo=bo, C=C, R=R, markup=markup, days=days,
                diff=diff, T=T, K=K)
    _CACHE["data"] = data
    return data


def to_exec(S, data=None):
    """Map a signal frame indexed by close date to exec dates: exec date e uses the last close with date < e."""
    data = data or load_all()
    S = S.reindex(columns=PAIRS)
    idx = data["dates"]
    pos = S.index.searchsorted(idx, side="left") - 1
    out = np.full((len(idx), len(PAIRS)), np.nan)
    ok = pos >= 0
    out[ok] = S.values[pos[ok]]
    return out


def ewm_vol(C, hl=40):
    r = np.log(C).diff()
    return r.ewm(halflife=hl, min_periods=60).std()


def port_scale(W, C, target=0.10, hl=60, max_gross=3.0):
    """Scale weight rows (close-date indexed) so ex-ante portfolio vol = target, using EWMA covariance of daily returns."""
    r = np.log(C).diff().reindex(columns=W.columns).fillna(0.0).values
    Wv = W.fillna(0.0).values
    lam = 0.5 ** (1 / hl)
    S = np.zeros((r.shape[1], r.shape[1]))
    out = np.zeros_like(Wv)
    for t in range(len(Wv)):
        S = lam * S + (1 - lam) * np.outer(r[t], r[t])
        if t < 120:
            continue
        w = Wv[t]
        v = float(np.sqrt(max(w @ S @ w, 0.0)) * np.sqrt(252))
        if v > 0:
            s = target / v
            g = np.abs(w).sum() * s
            if g > max_gross:
                s *= max_gross / g
            out[t] = w * s
    return pd.DataFrame(out, index=W.index, columns=W.columns)


# ---------------------------------------------------------------- simulation
def simulate(W, start, end, stop_k=5.0, trail=False, band=0.25, lock_days=20, sigma=None, risk_per_trade=None,
             max_gross=3.0, equity0=10000.0, data=None, cost_mult=1.0, markup_mult=1.0):
    """W: exec-date aligned target weights (T x K numpy, signed notional / equity). NaN = 0.
    sigma: exec-aligned daily return sigma (T x K) used for stops (and for risk sizing when risk_per_trade is set:
    then |W| is ignored except its sign, and notional = risk * E / (stop_k * sigma))."""
    data = data or load_all()
    dates = data["dates"]
    i0, i1 = dates.searchsorted(pd.Timestamp(start)), dates.searchsorted(pd.Timestamp(end), side="right")
    K = data["K"]
    exb, exa, mid, bo = data["exb"], data["exa"], data["mid"], data["bo"]
    pipv = np.array([pip(p) for p in PAIRS])
    W = np.nan_to_num(W)
    E = equity0
    N = np.zeros(K); stop = np.full(K, np.nan); best = np.full(K, np.nan)
    lock_until = np.full(K, -1); lock_sign = np.zeros(K)
    ep_id = np.full(K, -1); eps = []  # per episode pnl
    ep_pair = []
    eq, cost_tot, fin_tot, markup_tot, gross_tot, turn = [], 0.0, 0.0, 0.0, [], 0.0
    stops_hit = 0
    for t in range(i0, i1 - 1):
        if t + 1 >= len(dates):
            break
        m0 = mid[t]
        tradable = ~np.isnan(exb[t])
        tgt_w = W[t].copy()
        sig = sigma[t] if sigma is not None else None
        if risk_per_trade is not None:
            with np.errstate(divide="ignore", invalid="ignore"):
                tgt_w = np.sign(tgt_w) * np.where(sig > 0, risk_per_trade / (stop_k * sig), 0.0)
            tgt_w = np.nan_to_num(tgt_w)
        # locks after stops
        for k in range(K):
            if lock_until[k] >= t:
                if np.sign(tgt_w[k]) == lock_sign[k] and tgt_w[k] != 0:
                    tgt_w[k] = 0.0
                else:
                    lock_until[k] = -1
        g = np.abs(tgt_w).sum()
        if g > max_gross:
            tgt_w *= max_gross / g
        T_ = tgt_w * E
        # trades
        for k in range(K):
            if not tradable[k]:
                continue
            n, tg = N[k], T_[k]
            flip = np.sign(tg) != np.sign(n)
            if not flip and (tg == 0 or abs(tg - n) <= band * max(abs(tg), abs(n))):
                continue
            dq = tg - n
            half = (exa[t, k] - exb[t, k]) / 2 / m0[k]
            c = cost_mult * abs(dq) * (half + SLIP_PIP_SIDE * pipv[k] / m0[k])
            E -= c; cost_tot += c; turn += abs(dq)
            if flip and n != 0:
                eps[ep_id[k]] -= abs(n) / abs(dq) * c
                c = c * abs(tg) / abs(dq)
                ep_id[k] = -1
            elif n != 0:
                eps[ep_id[k]] -= c; c = 0.0
            if tg != 0 and (flip or n == 0):
                eps.append(-c); ep_pair.append(k); ep_id[k] = len(eps) - 1
                if sig is not None and stop_k:
                    s = sig[k] if np.isfinite(sig[k]) else 0.01
                    px = exa[t, k] if tg > 0 else exb[t, k]
                    stop[k] = px * (1 - np.sign(tg) * stop_k * s)
                    best[k] = px
            elif tg == 0:
                ep_id[k] = -1; stop[k] = np.nan
            N[k] = tg
        gross_tot.append(np.abs(N).sum() / E)
        # window: price move, stops
        m1 = mid[t + 1]
        pnl = np.zeros(K)
        for k in range(K):
            if N[k] == 0:
                continue
            hit = False
            if np.isfinite(stop[k]):
                s = np.sign(N[k])
                for j in range(bo["bid_o"].shape[2]):
                    if s > 0:
                        o, l = bo["bid_o"][t, k, j], bo["bid_l"][t, k, j]
                        if np.isnan(o):
                            break
                        if j > 0 and o <= stop[k]:
                            px = o; hit = True
                        elif l <= stop[k]:
                            px = stop[k]; hit = True
                    else:
                        o, h = bo["ask_o"][t, k, j], bo["ask_h"][t, k, j]
                        if np.isnan(o):
                            break
                        if j > 0 and o >= stop[k]:
                            px = o; hit = True
                        elif h >= stop[k]:
                            px = stop[k]; hit = True
                    if hit:
                        break
            if hit:
                px = px - s * (STOP_EXTRA_PIP + SLIP_PIP_SIDE) * pipv[k]
                # pnl vs mid at start: position marked at m0
                p = N[k] * (px / m0[k] - 1)
                stops_hit += 1
                pnl[k] = p
                eps[ep_id[k]] += p
                lock_until[k] = t + lock_days; lock_sign[k] = s
                N[k] = 0.0; stop[k] = np.nan; ep_id[k] = -1
                continue
            r = m1[k] / m0[k] - 1
            p = N[k] * r
            pnl[k] = p
            eps[ep_id[k]] += p
            N[k] *= (1 + r)
            if trail and np.isfinite(stop[k]) and sig is not None:
                s = np.sign(N[k]); sk = sig[k] if np.isfinite(sig[k]) else 0.01
                if s > 0:
                    best[k] = max(best[k], m1[k]); stop[k] = max(stop[k], best[k] * (1 - stop_k * sk))
                else:
                    best[k] = min(best[k], m1[k]); stop[k] = min(stop[k], best[k] * (1 + stop_k * sk))
        # financing on positions held through the 17:00 rollover (positions closed by a stop pay nothing; small bias)
        held = N != 0
        mkp = data["markup"] * markup_mult
        rate = np.where(N > 0, data["diff"][t] - mkp, -data["diff"][t] - mkp)
        f = np.abs(N) * rate * data["days"][t] / 365 * held
        mk = np.abs(N) * mkp * data["days"][t] / 365 * held
        for k in np.nonzero(held)[0]:
            eps[ep_id[k]] += f[k]
        E += pnl.sum() + f.sum()
        fin_tot += f.sum(); markup_tot += mk.sum()
        eq.append((dates[t + 1], E))
        if E <= 0:
            break
    s = pd.Series([e for _, e in eq], index=pd.DatetimeIndex([d for d, _ in eq]))
    return dict(equity=s, cost=cost_tot, fin=fin_tot, markup=markup_tot, episodes=np.array(eps), ep_pair=np.array(ep_pair),
                gross=np.mean(gross_tot) if gross_tot else 0, turnover=turn, stops=stops_hit, equity0=equity0)


# ---------------------------------------------------------------- metrics
def t_haircut(t, n):
    """Bonferroni: two-sided p of t times n trials, back to a t (normal approximation)."""
    nd = NormalDist()
    p = 2 * (1 - nd.cdf(abs(t)))
    p = min(1.0, p * n)
    return 0.0 if p >= 1 else nd.inv_cdf(1 - p / 2) * np.sign(t)


def metrics(res, n_trials=1):
    s = res["equity"]
    e0 = res["equity0"]
    full = pd.concat([pd.Series([e0], index=[s.index[0] - pd.Timedelta(days=1)]), s])
    yrs = (full.index[-1] - full.index[0]).days / 365.25
    r = full.pct_change().dropna()
    cagr = (full.iloc[-1] / e0) ** (1 / yrs) - 1
    vol = r.std() * np.sqrt(252)
    sharpe = r.mean() / r.std() * np.sqrt(252) if r.std() > 0 else 0
    dd = (full / full.cummax() - 1).min()
    m_all = s.resample("ME").last()
    mret = m_all.pct_change(); mret.iloc[0] = m_all.iloc[0] / e0 - 1
    tm = mret.mean() / mret.std() * np.sqrt(len(mret)) if mret.std() > 0 else 0
    y_all = s.resample("YE").last()
    yret = y_all.pct_change(); yret.iloc[0] = y_all.iloc[0] / e0 - 1
    pos_years = (yret > 0).mean()
    eps = res["episodes"]
    net = full.iloc[-1] - e0
    srt = np.sort(eps)[::-1]
    n5 = max(1, int(np.ceil(0.05 * len(eps)))) if len(eps) else 0
    no_top5 = eps.sum() - srt[:n5].sum() if len(eps) else 0
    no_best2m = np.prod(1 + np.sort(mret.values)[:-2]) - 1 if len(mret) > 2 else np.nan
    costs = res["cost"] + res["markup"]
    be = 1 + net / costs if costs > 0 else np.inf
    return dict(cagr=cagr, vol=vol, sharpe=sharpe, maxdd=dd, t_month=tm, t_hair=t_haircut(tm, n_trials),
                pos_years=pos_years, trades_py=len(eps) / yrs, fin_py=res["fin"] / e0 / yrs,
                markup_py=res["markup"] / e0 / yrs, cost_py=res["cost"] / e0 / yrs, be_mult=be,
                no_top5=no_top5 / e0, no_best2m=no_best2m, gross=res["gross"], stops=res["stops"], years=yrs,
                yret=yret, mret=mret)


def fmt(m):
    return (f"CAGR {m['cagr']*100:6.2f}%  vol {m['vol']*100:5.1f}%  SR {m['sharpe']:5.2f}  DD {m['maxdd']*100:6.1f}%  "
            f"tM {m['t_month']:5.2f}  yrs+ {m['pos_years']*100:3.0f}%  tr/y {m['trades_py']:5.1f}  fin/y {m['fin_py']*100:5.2f}%  "
            f"mk/y {m['markup_py']*100:4.2f}%  cost/y {m['cost_py']*100:4.2f}%  BE {m['be_mult']:5.2f}x  gross {m['gross']:.2f}  "
            f"noTop5 {m['no_top5']*100:6.1f}%  noBest2m {m['no_best2m']*100:6.1f}%")


TRIALS = f"{HERE}/trials.csv"
HOLDOUT_LOG = f"{HERE}/holdout_log.csv"


def run(name, params, W, period, allow_holdout=False, log=True, **simkw):
    if period == "HOLDOUT" and not allow_holdout:
        raise RuntimeError("HOLDOUT is locked: run it once per final candidate with allow_holdout=True")
    a, b = PERIODS[period]
    res = simulate(W, a, b, **simkw)
    m = metrics(res)
    if log:
        new = not os.path.exists(TRIALS)
        with open(TRIALS, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["date", "idea", "parameters", "period", "cagr", "vol", "sharpe", "maxdd", "t_month",
                            "pos_years", "trades_py", "fin_py", "be_mult", "result"])
            w.writerow([datetime.date.today().isoformat(), name, json.dumps(params, sort_keys=True), period,
                        f"{m['cagr']:.4f}", f"{m['vol']:.4f}", f"{m['sharpe']:.3f}", f"{m['maxdd']:.4f}",
                        f"{m['t_month']:.2f}", f"{m['pos_years']:.2f}", f"{m['trades_py']:.1f}", f"{m['fin_py']:.4f}",
                        f"{m['be_mult']:.2f}", fmt(m)])
        if period == "HOLDOUT":
            with open(HOLDOUT_LOG, "a") as f:
                f.write(f"{datetime.datetime.now().isoformat()},{name},{json.dumps(params, sort_keys=True)}\n")
    return res, m
