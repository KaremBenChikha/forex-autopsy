"""searchC common code: cache reader, fills, trade simulator, metrics. No API calls here (reads the parquet cache).

Fill rules (RESEARCH PROTOCOL):
- market orders: signal at clock time T (decided on bars that closed by T), fill at the OPEN of the first bar starting
  at or after T + delay (delay = 1 min base, 5 min stress). Buys at ask, sells at bid.
- limit orders: a buy limit at L fills only if ask_low <= L - 0.1 pip (sell limit: bid_high >= L + 0.1 pip); fill at L.
  Unfilled orders are recorded with filled=False and count in the reports.
- every round trip pays 0.2 pip slippage; a stop exit pays an extra 0.5 pip (conservative, as in RERUN.md).
- stops are checked on every bar from the entry bar on (the entry bar's own range counts: conservative). Gap through a
  stop fills at the bar open. Stop and target in the same bar: stop wins.
- all exits happen before 17:00 New York, so no financing is charged (asserted in sim()).
"""
import glob, os
import numpy as np, pandas as pd

FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
ROOT = FOREX
CACHE = f"{ROOT}/lab/data/oanda"
SLIP_RT, STOP_EXTRA, THROUGH = 0.2, 0.5, 0.1
RISK, MAXLEV = 0.005, 3.0
DESIGN = ("2010-01-01", "2021-01-01")
VALID = ("2021-01-01", "2024-01-01")
HOLD = ("2024-01-01", "2027-01-01")


def pip(ins):
    return 0.01 if ins.endswith("JPY") else 0.0001


def load(ins, gran, start, end):
    s, e = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC")
    files = sorted(glob.glob(f"{CACHE}/{ins}/{gran}/*.parquet"))
    files = [f for f in files if s.strftime("%Y-%m") <= os.path.basename(f)[:7] < e.strftime("%Y-%m") or
             os.path.basename(f)[:7] == (e - pd.Timedelta(seconds=1)).strftime("%Y-%m")]
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df[(df.time >= s) & (df.time < e)].drop_duplicates("time").sort_values("time").reset_index(drop=True)
    return df


def add_local(df):
    t = df.time
    df["ny"] = t.dt.tz_convert("America/New_York")
    df["ldn"] = t.dt.tz_convert("Europe/London")
    df["tky"] = t.dt.tz_convert("Asia/Tokyo")
    # FX trading day: rolls at 17:00 New York
    df["fxday"] = (df.ny + pd.Timedelta(hours=7)).dt.date
    return df


class Book:
    """Holds one pair's M1 arrays for fast slicing."""

    def __init__(self, ins, df):
        self.ins, self.p = ins, pip(ins)
        self.t = df.time.values.astype("datetime64[ns]")
        for c in ("bid_o", "bid_h", "bid_l", "bid_c", "ask_o", "ask_h", "ask_l", "ask_c"):
            setattr(self, c, df[c].values)
        self.ny = df.time.dt.tz_convert("America/New_York")
        self.fxd = ((self.ny + pd.Timedelta(hours=7)).dt.tz_localize(None).values.astype("datetime64[D]")).astype(np.int64)

    def idx(self, ts):
        """first bar starting at or after ts (UTC Timestamp)"""
        return int(np.searchsorted(self.t, np.datetime64(ts.tz_convert("UTC").tz_localize(None), "ns")))


def sim(book, trades, delay=1):
    """trades: list of dict(side=+1/-1, t_sig=UTC Timestamp (signal time), t_exit=UTC Timestamp (clock exit),
    stop=price distance (>0), kind='mkt'|'lmt', limit=price (for lmt), t_expire=UTC ts (for lmt),
    target=price distance or None, tag=any). Returns DataFrame of results (one row per order)."""
    B, p, out = book, book.p, []
    d = pd.Timedelta(minutes=delay)
    for tr in trades:
        side, kind = tr["side"], tr.get("kind", "mkt")
        i_exit = B.idx(tr["t_exit"] + d)
        row = dict(tag=tr.get("tag"), side=side, t_sig=tr["t_sig"], filled=False, pips=np.nan, gross=np.nan,
                   ret=np.nan, exit_kind=None, lev=np.nan)
        if kind == "mkt":
            i0 = B.idx(tr["t_sig"] + d)
            if i0 >= len(B.t) or i0 >= i_exit:
                out.append(row); continue
            entry = B.ask_o[i0] if side > 0 else B.bid_o[i0]
        else:
            L = tr["limit"]
            i_s, i_e = B.idx(tr["t_sig"] + pd.Timedelta(minutes=1)), min(B.idx(tr["t_expire"]), i_exit)
            if side > 0:
                hit = np.nonzero(B.ask_l[i_s:i_e] <= L - THROUGH * p)[0]
            else:
                hit = np.nonzero(B.bid_h[i_s:i_e] >= L + THROUGH * p)[0]
            if len(hit) == 0:
                out.append(row); continue
            i0, entry = i_s + hit[0], L
        stop_px = entry - side * tr["stop"]
        tgt = tr.get("target")
        tgt_px = None if tgt is None else entry + side * tgt
        if i_exit >= len(B.t):
            out.append(row); continue
        early_close = False
        if B.fxd[i_exit] != B.fxd[i0]:  # clock exit falls after the 17:00 NY roll (holiday / thin data): exit at
            i_exit = int(np.searchsorted(B.fxd, B.fxd[i0], side="right")) - 1  # the close of the day's last bar
            early_close = True
        # path from entry bar to bar before exit bar
        sl = slice(i0, i_exit + 1 if early_close else i_exit)
        if side > 0:
            st_hit = np.nonzero(B.bid_l[sl] <= stop_px)[0]
            tp_hit = np.nonzero(B.bid_h[sl] >= tgt_px + THROUGH * p)[0] if tgt_px is not None else []
        else:
            st_hit = np.nonzero(B.ask_h[sl] >= stop_px)[0]
            tp_hit = np.nonzero(B.ask_l[sl] <= tgt_px - THROUGH * p)[0] if tgt_px is not None else []
        js = st_hit[0] if len(st_hit) else 10**9
        jt = tp_hit[0] if len(tp_hit) else 10**9
        extra = 0.0
        if js <= jt and js < 10**9:
            j = i0 + js
            o = B.bid_o[j] if side > 0 else B.ask_o[j]
            gap = (o <= stop_px) if side > 0 else (o >= stop_px)
            exitpx = o if (gap and j > i0) else stop_px
            ek, extra = "stop", STOP_EXTRA
        elif jt < 10**9:
            j = i0 + jt
            exitpx, ek = tgt_px, "target"
        elif early_close:
            j = i_exit
            exitpx = B.bid_c[j] if side > 0 else B.ask_c[j]
            ek = "dayend"
        else:
            j = i_exit
            exitpx = B.bid_o[j] if side > 0 else B.ask_o[j]
            ek = "time"
        # no financing: the position must open and close inside one FX day (17:00 NY roll)
        assert B.fxd[i0] == B.fxd[j], "crosses 17:00 NY"
        net = side * (exitpx - entry) / p - SLIP_RT - extra
        # gross = the same trade at MID prices (limit fills and targets count at their limit price, i.e. no spread);
        # cost = gross - net (spread actually paid + slippage + stop extra). Break-even cost multiple = gross / cost.
        h0 = 0.0 if kind == "lmt" else (B.ask_o[i0] - B.bid_o[i0]) / 2
        h1 = 0.0 if ek == "target" else (B.ask_o[j] - B.bid_o[j]) / 2
        if ek == "dayend" or (ek == "stop" and exitpx == stop_px):
            h1 = (B.ask_c[j] - B.bid_c[j]) / 2
        gross = side * ((exitpx + side * h1) - (entry - side * h0)) / p
        lev = min(RISK * entry / tr["stop"], MAXLEV)
        row.update(filled=True, fill_i=i0, pips=net, gross=gross, ret=lev * net * p / entry, exit_kind=ek, lev=lev,
                   cost=gross - net)
        out.append(row)
    return pd.DataFrame(out)


def metrics(res, start, end):
    """res from sim(); returns dict of protocol metrics."""
    f = res[res.filled].copy()
    n_orders, n = len(res), len(f)
    yrs = (pd.Timestamp(end) - pd.Timestamp(start)).days / 365.25
    if n < 5:
        return dict(n=n, orders=n_orders)
    r = f.ret.values
    eq = np.cumprod(1 + r)
    dd = (1 - eq / np.maximum.accumulate(np.maximum(eq, 1))).max()
    cagr = eq[-1] ** (1 / yrs) - 1
    t = r.mean() / r.std(ddof=1) * np.sqrt(n)
    f["year"] = pd.to_datetime(f.t_sig).dt.year
    yr = f.groupby("year").ret.sum()
    srt = np.sort(r)
    k = max(1, int(round(0.05 * n)))
    wo_best = srt[:-k].sum()
    # break-even cost multiple: gross edge per trade / measured all-in cost per trade (spread at fill + slippage)
    be = f.gross.mean() / f.cost.mean()
    return dict(n=n, orders=n_orders, fill=n / n_orders, per_yr=n / yrs, pips=f.pips.mean(), gross=f.gross.mean(),
                cost=f.cost.mean(), cagr=cagr, maxdd=dd, t=t, pos_years=(yr > 0).mean(), years=len(yr),
                wo_best5=wo_best, be_mult=be, avg_lev=f.lev.mean())


def fmt(m):
    if "pips" not in m:
        return f"n={m.get('n')}"
    return (f"n={m['n']:5d} ({m['per_yr']:.0f}/y fill {m['fill']:.0%}) net {m['pips']:+.2f}p gross {m['gross']:+.2f} "
            f"cost {m['cost']:.2f} | {m['cagr']:+.1%}/y DD {m['maxdd']:.1%} t={m['t']:+.2f} yrs+ {m['pos_years']:.0%} "
            f"BE x{m['be_mult']:.2f} woBest5 {m['wo_best5']:+.3f} lev {m['avg_lev']:.2f}")


TRIALS = f"{ROOT}/lab/searchC/trials.csv"


def log_trial(idea, params, period, m, note=""):
    import csv, datetime
    new = not os.path.exists(TRIALS)
    with open(TRIALS, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["date", "idea", "params", "period", "n", "net_pips", "pct_yr", "maxdd", "t", "pos_years", "be_mult", "note"])
        w.writerow([datetime.date.today().isoformat(), idea, params, period, m.get("n"),
                    round(m.get("pips", np.nan), 3), round(m.get("cagr", np.nan), 4), round(m.get("maxdd", np.nan), 4),
                    round(m.get("t", np.nan), 2), round(m.get("pos_years", np.nan), 2), round(m.get("be_mult", np.nan), 2), note])
