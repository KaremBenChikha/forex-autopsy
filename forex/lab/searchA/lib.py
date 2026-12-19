"""searchA common code: data access, calendars, fill engine, statistics, trial log.
Fill rules (research protocol): buys at ask, sells at bid, +0.2 pip slippage per round trip, market orders fill at the
open of the first bar starting at or after signal+delay, limits fill only if the opposite quote trades through by
>= 0.1 pip, every position carries a hard stop."""
import os, sys, glob, math, csv, datetime as dt
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "_vendor"))
import holidays

FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
CACHE = (FOREX + "/lab/data/oanda")
SLIP = 0.2
THRU = 0.1
DESIGN = ("2005-01-01", "2021-01-01"); VALID = ("2021-01-01", "2024-01-01"); HOLD = ("2024-01-01", "2027-01-01")

def pip(ins): return 0.01 if ins.endswith("JPY") else 0.0001

def load_m1(ins, y0=2005, y1=2026):
    fs = sorted(f for f in glob.glob(f"{CACHE}/{ins}/M1/*.parquet") if y0 <= int(os.path.basename(f)[:4]) <= y1)
    df = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True).drop_duplicates("time").sort_values("time")
    return df.set_index("time")

def load_s5win(ins, tag, y0=2005, y1=2026):
    fs = sorted(f for f in glob.glob(f"{CACHE}/{ins}/S5win_{tag}/*.parquet") if y0 <= int(os.path.basename(f)[:4]) <= y1)
    return pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)

# ---------- calendars ----------
_JP = holidays.Japan(years=range(2004, 2028))
def tokyo_business(d):
    d = pd.Timestamp(d).date()
    if d.weekday() >= 5 or d in _JP: return False
    if (d.month == 12 and d.day == 31) or (d.month == 1 and d.day <= 3): return False
    return True

def gotobi_days(y0=2005, y1=2026, include_month_end=True):
    """Tokyo settlement days: 5,10,15,20,25,30 (and the last day of months shorter than 30 days), moved to the
    previous Tokyo business day when they fall on a weekend or holiday."""
    out = set()
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            last = (pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0)).day
            ds = [5, 10, 15, 20, 25, 30] if last >= 30 else [5, 10, 15, 20, 25, last]
            for dd in ds:
                d = dt.date(y, m, dd)
                while not tokyo_business(d): d -= dt.timedelta(days=1)
                out.add(d)
    return out

# ---------- fill engine on one day's bars ----------
class Day:
    """Bars of one session: arrays of start times (int64 ns UTC) and bid/ask OHLC; bar length in seconds."""
    def __init__(self, df, barsec):
        self.t = df["time"].values.astype("datetime64[ns]").astype(np.int64) if "time" in df else df.index.values.astype("datetime64[ns]").astype(np.int64)
        for c in ["bid_o","bid_h","bid_l","bid_c","ask_o","ask_h","ask_l","ask_c"]:
            setattr(self, c, df[c].values.astype(float))
        self.barsec = barsec
    def idx(self, ts_ns):
        """first bar starting at or after ts"""
        return int(np.searchsorted(self.t, ts_ns, side="left"))

def ns(ts): return pd.Timestamp(ts).value

def market(day, ts_ns, side):
    i = day.idx(ts_ns)
    if i >= len(day.t): return None, None
    return i, (day.ask_o[i] if side > 0 else day.bid_o[i])

def limit_fill(day, ts_from, ts_to, side, px, p):
    """Resting limit from ts_from to ts_to. Sell limit fills when bid_h >= px + THRU pips; buy limit when ask_l <= px - THRU.
    Returns (bar index of fill, fill price=px) or (None, None)."""
    i0, i1 = day.idx(ts_from), day.idx(ts_to)
    if side < 0:
        hit = np.nonzero(day.bid_h[i0:i1] >= px + THRU * p - 1e-12)[0]
    else:
        hit = np.nonzero(day.ask_l[i0:i1] <= px - THRU * p + 1e-12)[0]
    if len(hit) == 0: return None, None
    return i0 + hit[0], px

def hold(day, i_entry, entry_px, side, stop_px, exit_ns, delay_ns, tp_px=None, p=0.01):
    """Hold from bar i_entry (stop checked from the entry bar's end, conservatively from the next bar) to market exit at
    exit_ns+delay. Returns (exit price, reason). Stop on a long triggers when bid_l <= stop (fill at min(bid_o, stop));
    short when ask_h >= stop (fill max(ask_o, stop)). Optional take-profit limit (through by THRU)."""
    j_exit = day.idx(exit_ns + delay_ns)
    for j in range(i_entry + 1, min(j_exit, len(day.t))):
        if side > 0:
            if day.bid_l[j] <= stop_px: return min(day.bid_o[j], stop_px), "stop"
            if tp_px is not None and day.bid_h[j] >= tp_px + THRU * p: return max(day.bid_o[j], tp_px), "tp"
        else:
            if day.ask_h[j] >= stop_px: return max(day.ask_o[j], stop_px), "stop"
            if tp_px is not None and day.ask_l[j] <= tp_px - THRU * p: return min(day.ask_o[j], tp_px), "tp"
    if j_exit >= len(day.t): return None, "nodata"
    return (day.bid_o[j_exit] if side > 0 else day.ask_o[j_exit]), "time"

# ---------- statistics ----------
def ncdf(x): return 0.5 * math.erfc(-x / math.sqrt(2))
def ninv(p):
    lo, hi = -40.0, 40.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if ncdf(mid) < p: lo = mid
        else: hi = mid
    return (lo + hi) / 2

def tstat(x):
    x = np.asarray(x, float); n = len(x)
    if n < 3 or x.std(ddof=1) == 0: return float("nan")
    return x.mean() / (x.std(ddof=1) / math.sqrt(n))

def haircut_t(t, ntrials):
    """Bonferroni: two-sided p times number of trials, mapped back to a z score."""
    if not np.isfinite(t): return float("nan")
    p = 2 * (1 - ncdf(abs(t)))
    padj = min(1.0, p * max(1, ntrials))
    return math.copysign(ninv(1 - padj / 2), t) if padj < 1 else 0.0

def summarize(tr, lev_cap=3.0, risk=0.005):
    """tr: DataFrame with columns date (datetime.date), net_pips, gross_pips (mid to mid), cost_pips, ret (net return as
    fraction of entry price), stop_frac (stop distance as fraction of price; nan = no trade/unfilled), filled (bool).
    Leverage per trade = min(lev_cap, risk/stop_frac). Returns dict of metrics."""
    f = tr[tr.filled].copy()
    out = {"signals": len(tr), "trades": len(f)}
    if len(f) < 3:
        return out
    f["lev"] = np.minimum(lev_cap, risk / f.stop_frac)
    f["r"] = f.lev * f.ret
    yrs = pd.to_datetime(f.date).dt.year
    span = (pd.Timestamp(tr.date.max()) - pd.Timestamp(tr.date.min())).days / 365.25
    span = max(span, 0.25)
    eq = np.cumprod(1 + f.r.values); peak = np.maximum.accumulate(np.r_[1.0, eq])[1:]
    by_year = f.groupby(yrs).r.sum()
    srt = np.sort(f.net_pips.values)
    k = int(math.ceil(0.05 * len(srt)))
    out.update(
        net_pips=f.net_pips.mean(), gross_pips=f.gross_pips.mean(), cost_pips=f.cost_pips.mean(),
        t=tstat(f.net_pips), win=(f.net_pips > 0).mean(), per_year=len(f) / span,
        pct_year=(eq[-1] ** (1 / span) - 1) * 100, maxdd=((1 - eq / peak).max()) * 100,
        years_pos=(by_year > 0).mean(), n_years=len(by_year),
        breakeven_ratio=(f.gross_pips.mean() / f.cost_pips.mean()) if f.cost_pips.mean() > 0 else float("nan"),
        ex_top5=srt[:-k].mean() if k < len(srt) else float("nan"), lev=f.lev.mean())
    return out

def fmt(m):
    if m.get("trades", 0) < 3: return f"n={m.get('trades',0)}/{m.get('signals',0)}"
    return (f"n={m['trades']}/{m['signals']} net {m['net_pips']:+.2f}p (gross {m['gross_pips']:+.2f}, cost {m['cost_pips']:.2f}) "
            f"t={m['t']:+.2f} win {m['win']:.0%} {m['per_year']:.0f}/yr {m['pct_year']:+.1f}%/yr DD {m['maxdd']:.1f}% "
            f"yrs+ {m['years_pos']:.0%} BE {m['breakeven_ratio']:.2f}x ex5% {m['ex_top5']:+.2f}")

TRIALS = os.path.join(HERE, "trials.csv")
def log_trial(idea, params, period, m):
    new = not os.path.exists(TRIALS)
    with open(TRIALS, "a", newline="") as fh:
        w = csv.writer(fh)
        if new: w.writerow(["date", "idea", "params", "period", "trades", "net_pips", "t", "pct_year", "maxdd", "result"])
        w.writerow([dt.date.today().isoformat(), idea, params, period, m.get("trades", 0),
                    f"{m.get('net_pips', float('nan')):.3f}", f"{m.get('t', float('nan')):.2f}",
                    f"{m.get('pct_year', float('nan')):.2f}", f"{m.get('maxdd', float('nan')):.1f}", fmt(m)])

def ntrials():
    if not os.path.exists(TRIALS): return 0
    return max(0, sum(1 for _ in open(TRIALS)) - 1)
