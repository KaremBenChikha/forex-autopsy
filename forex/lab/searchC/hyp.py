"""Hypothesis generators for searchC (intraday, same-day exit). Each gen(book, days, **params) returns a list of trade
dicts for lib.sim. Times are local market times converted per day (DST-aware via zoneinfo).
Usage: python hyp.py HNAME PAIR PERIOD key=val ...   (PERIOD: design|valid|hold)"""
import sys, json
import numpy as np, pandas as pd
import lib

Z = {"L": "Europe/London", "N": "America/New_York", "T": "Asia/Tokyo", "S": "Australia/Sydney"}


def T(day, hhmm, z="L"):
    """UTC Timestamp of local clock hhmm on calendar date `day` in zone z. Prefix 'p' = previous weekday
    (e.g. 'p17:00' = 17:00 on the prior business day, Friday for a Monday)."""
    if hhmm.startswith("p"):
        day = (pd.Timestamp(day) - pd.offsets.BDay(1)).date()
        hhmm = hhmm[1:]
    return pd.Timestamp(f"{day} {hhmm}", tz=Z[z]).tz_convert("UTC")


def mid_slice(B, a, b):
    i, j = B.idx(a), B.idx(b)
    if j - i < 5:
        return None
    hi = ((B.bid_h[i:j] + B.ask_h[i:j]) / 2).max()
    lo = ((B.bid_l[i:j] + B.ask_l[i:j]) / 2).min()
    return hi, lo, (B.bid_o[i] + B.ask_o[i]) / 2, (B.bid_c[j - 1] + B.ask_c[j - 1]) / 2, i, j


def adr_table(B, days):
    """mid range 00:00-21:00 London per day; rolling mean of the PREVIOUS 20 days (no look-ahead)."""
    r = {}
    for d in days:
        s = mid_slice(B, T(d, "00:00"), T(d, "21:00"))
        r[d] = (s[0] - s[1]) if s else np.nan
    sr = pd.Series(r)
    return sr.rolling(20, min_periods=15).mean().shift(1)


def mid_at(B, ts):
    i = B.idx(ts)
    if i >= len(B.t):
        return np.nan
    return (B.bid_o[i] + B.ask_o[i]) / 2


# ---------- H1: Asian range mean reversion with limit entries ----------
def h1_asian_mr(B, days, k=0.0, rs="00:00", re="02:00", te="06:00", ex="06:30", minw=4.0, stopmult=1.0, tgt=1, **_):
    out = []
    for d in days:
        s = mid_slice(B, T(d, rs), T(d, re))
        if not s:
            continue
        hi, lo = s[0], s[1]
        W = hi - lo
        if W < minw * B.p:
            continue
        mid = (hi + lo) / 2
        for side, L in ((-1, hi + k * W), (+1, lo - k * W)):
            out.append(dict(side=side, kind="lmt", limit=L, t_sig=T(d, re), t_expire=T(d, te), t_exit=T(d, ex),
                            stop=stopmult * W, target=abs(L - mid) if tgt else None, tag=str(d)))
    return out


# ---------- H2: London breakout of the Asian range, and its fade ----------
def h2_breakout(B, days, fade=0, rs="00:00", re="07:00", we="10:00", ex="15:30", stopfrac=1.0, minw=10.0, **_):
    out = []
    for d in days:
        s = mid_slice(B, T(d, rs), T(d, re))
        if not s:
            continue
        hi, lo = s[0], s[1]
        W = hi - lo
        if W < minw * B.p:
            continue
        i, j = B.idx(T(d, re)), B.idx(T(d, we))
        midc = (B.bid_c[i:j] + B.ask_c[i:j]) / 2
        up = np.nonzero(midc > hi)[0]
        dn = np.nonzero(midc < lo)[0]
        fu = up[0] if len(up) else 10**9
        fd = dn[0] if len(dn) else 10**9
        if fu == fd:
            continue
        k = min(fu, fd)
        side = +1 if fu < fd else -1
        if fade:
            side = -side
        tsig = pd.Timestamp(B.t[i + k]).tz_localize("UTC") + pd.Timedelta(minutes=1)  # bar close
        # t_sig = close of the breakout bar; sim fills at the first bar starting >= t_sig + delay (1 min late)
        out.append(dict(side=side, t_sig=tsig, t_exit=T(d, ex), stop=stopfrac * W, tag=str(d)))
    return out


# ---------- H3: intraday momentum (first part of session predicts the rest) ----------
def h3_momentum(B, days, adr=None, s0="00:00", s1="10:00", z="L", ex="15:30", stopk=0.5, rev=0, minmove=0.0, **_):
    out = []
    for d in days:
        a = adr.get(d, np.nan) if adr is not None else np.nan
        if not np.isfinite(a):
            continue
        assert T(d, s0, z) < T(d, s1, z), "signal window must precede the trade (look-ahead)"
        m0, m1 = mid_at(B, T(d, s0, z)), mid_at(B, T(d, s1, z))
        if not (np.isfinite(m0) and np.isfinite(m1)) or abs(m1 - m0) < minmove * a:
            continue
        side = 1 if m1 > m0 else -1
        if rev:
            side = -side
        out.append(dict(side=side, t_sig=T(d, s1, z), t_exit=T(d, ex, z), stop=stopk * a, tag=str(d)))
    return out


# ---------- H4: fixed-direction session window (home-hours depreciation) ----------
def h4_window(B, days, adr=None, side=1, s="08:00", e="12:00", z="L", stopk=0.5, lim=None, lexp=30, **_):
    """lim=None: market entry at s. lim=x: passive limit entry placed at s at mid + side*(-x) pips... i.e. a sell
    limit x pips ABOVE the mid (buy limit x pips below), valid lexp minutes; unfilled days are counted."""
    out = []
    for d in days:
        a = adr.get(d, np.nan) if adr is not None else np.nan
        if not np.isfinite(a):
            continue
        tr = dict(side=side, t_sig=T(d, s, z), t_exit=T(d, e, z), stop=stopk * a, tag=str(d))
        if lim is not None:
            i = B.idx(tr["t_sig"])  # quote at the open of the bar starting at s (known at s)
            if i >= len(B.t):
                continue
            midq = (B.bid_o[i] + B.ask_o[i]) / 2
            tr.update(kind="lmt", limit=midq - side * lim * B.p, t_expire=tr["t_sig"] + pd.Timedelta(minutes=lexp))
        out.append(tr)
    return out


GENS = {"h1": h1_asian_mr, "h2": h2_breakout, "h3": h3_momentum, "h4": h4_window}
PER = {"design": lib.DESIGN, "valid": lib.VALID, "hold": lib.HOLD}
_cache = {}


def book(ins, period):
    key = (ins, period)
    if key not in _cache:
        a, b = PER[period]
        df = lib.load(ins, "M1", a, b)
        B = lib.Book(ins, df)
        ld = df.time.dt.tz_convert("Europe/London")
        days = sorted(set(ld[ld.dt.dayofweek < 5].dt.date))
        _cache[key] = (B, days, None)
    return _cache[key]


def run(h, ins, period, log=True, note="", oco=None, volk=None, **params):
    B, days, adr = book(ins, period)
    if adr is None and h in ("h3", "h4") or volk:
        adr = adr_table(B, days)
        _cache[(ins, period)] = (B, days, adr)
    trades = GENS[h](B, days, adr=adr, **params)
    if volk:  # H5: trade only when expected move (20d ADR) >= volk x the current spread at signal time
        keep = []
        for tr in trades:
            i = B.idx(tr["t_sig"])
            if i < len(B.t):
                spr = B.ask_o[i] - B.bid_o[i]
                a = adr.get(pd.Timestamp(tr["tag"]).date(), np.nan)
                if np.isfinite(a) and a >= volk * (spr + lib.SLIP_RT * B.p):
                    keep.append(tr)
        trades = keep
    res = {}
    for dl in (1, 5):
        r = lib.sim(B, trades, delay=dl)
        if h == "h1":  # OCO: keep the first fill of the day; a day with no fill counts as one unfilled order
            r = r.sort_values(["tag"]).groupby("tag", group_keys=False).apply(_first_fill)
        res[dl] = r
    a, b = PER[period]
    m1, m5 = lib.metrics(res[1], a, b), lib.metrics(res[5], a, b)
    ptxt = json.dumps(dict(params, volk=volk) if volk else params, sort_keys=True)
    print(f"{h} {ins} {period} {ptxt}\n   d1: {lib.fmt(m1)}\n   d5: {lib.fmt(m5)}", flush=True)
    if log:
        lib.log_trial(f"{h} {ins}", ptxt, period, m1, note + f" | d5 net {m5.get('pips', np.nan):+.2f}p {m5.get('cagr', np.nan):+.1%}/y")
    return m1, m5, res


def _first_fill(g):
    f = g[g.filled]
    if len(f) == 0:
        return g.iloc[:1]
    return f.sort_values("fill_i").iloc[:1] if "fill_i" in f else f.iloc[:1]


if __name__ == "__main__":
    h, ins, period = sys.argv[1:4]
    kw = {}
    for a in sys.argv[4:]:
        k, v = a.split("=")
        try:
            v = float(v) if "." in v else int(v)
        except ValueError:
            pass
        kw[k] = v
    run(h, ins, period, **kw)
