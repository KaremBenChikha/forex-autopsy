"""Generic clock trade on M1 bid/ask bars: enter at local time A (+delay), exit at local time B (+delay), hard stop.
delay_min 0 = fill at the open of the bar starting at the clock minute (stands in for a 5 s delay, optimistic);
delay_min 1 = one minute late (worse than the protocol's 60 s case by at most a bar)."""
import numpy as np, pandas as pd
from lib import *

class Series:
    def __init__(self, ins, y0=2005, y1=2026):
        df = load_m1(ins, y0, y1)
        self.ins, self.p = ins, pip(ins)
        self.t = df.index.values.astype("datetime64[ns]").astype(np.int64)
        for c in ["bid_o","bid_h","bid_l","bid_c","ask_o","ask_h","ask_l","ask_c"]:
            setattr(self, c, df[c].values.astype(float))

def local_ns(dates, hm, tz):
    """UTC ns for local wall time hm=(h,m) on each date (DST aware), dates: list of datetime.date"""
    s = pd.to_datetime([f"{d} {hm[0]:02d}:{hm[1]:02d}" for d in dates]).tz_localize(tz, nonexistent="shift_forward", ambiguous=False)
    return s.tz_convert("UTC").as_unit("ns").asi8   # always ns (pandas 3 may parse to us)

def clock_trades(S, dates, A, B, side, tz, delay_min=1, stop_pips=30, max_gap_min=3, b_next_day=False):
    """side: +1 long, -1 short, or array per date. Returns trade DataFrame (lib.summarize format)."""
    dates = list(dates)
    ta = local_ns(dates, A, tz) + delay_min * 60 * 10**9
    bd = [d + dt.timedelta(days=1) for d in dates] if b_next_day else dates
    tb = local_ns(bd, B, tz) + delay_min * 60 * 10**9
    ia = np.searchsorted(S.t, ta); ib = np.searchsorted(S.t, tb)
    sides = np.broadcast_to(np.asarray(side), (len(dates),))
    rows = []; P = S.p
    for k, d in enumerate(dates):
        i, j, sd = ia[k], ib[k], sides[k]
        if sd == 0 or i >= len(S.t) or j >= len(S.t) or j <= i or S.t[i] - ta[k] > max_gap_min * 6e10 or S.t[j] - tb[k] > max_gap_min * 6e10:
            rows.append({"date": d, "filled": False}); continue
        px = S.ask_o[i] if sd > 0 else S.bid_o[i]
        stop = px - sd * stop_pips * P
        xp, why, jx = None, "time", j
        if sd > 0:
            hit = np.nonzero(S.bid_l[i:j] <= stop)[0]
            if len(hit): jx = i + hit[0]; xp, why = min(S.bid_o[jx], stop), "stop"
            else: xp = S.bid_o[j]
        else:
            hit = np.nonzero(S.ask_h[i:j] >= stop)[0]
            if len(hit): jx = i + hit[0]; xp, why = max(S.ask_o[jx], stop), "stop"
            else: xp = S.ask_o[j]
        net = sd * (xp - px) / P - SLIP
        cost = ((S.ask_o[i] - S.bid_o[i]) + (S.ask_o[jx] - S.bid_o[jx])) / 2 / P + SLIP
        rows.append({"date": d, "filled": True, "net_pips": net, "gross_pips": net + cost, "cost_pips": cost,
                     "ret": net * P / px, "stop_frac": stop_pips * P / px, "reason": why,
                     "mid_move": ((S.bid_o[j] + S.ask_o[j]) - (S.bid_o[i] + S.ask_o[i])) / 2 / P})
    tr = pd.DataFrame(rows)
    for c in ["net_pips", "gross_pips", "cost_pips", "ret", "stop_frac", "mid_move"]:
        if c not in tr: tr[c] = np.nan
    return tr

def weekdays(y0, y1, tzcal=None):
    return [d.date() for d in pd.bdate_range(f"{y0}-01-01", f"{y1}-12-31")]

def split(tr, period):
    a, b = {"design": DESIGN, "valid": VALID, "hold": HOLD}[period]
    return tr[(tr.date >= pd.Timestamp(a).date()) & (tr.date < pd.Timestamp(b).date())]

def limit_trades(S, dates, A, expire, B, side, tz, offset_pips, stop_pips=30, delay_min=1):
    """At A (+delay) rest a limit at the touch +- offset (sell: bid_o + offset; buy: ask_o - offset), valid until expire.
    Fill only if the opposite quote trades through by THRU (sell: bid_h >= L + 0.1 pip). Exit at market at B (+delay).
    Unfilled signals stay in the table with filled=False (they count as zero-return days)."""
    dates = list(dates); P = S.p
    ta = local_ns(dates, A, tz) + delay_min * 6e10; te = local_ns(dates, expire, tz); tb = local_ns(dates, B, tz) + delay_min * 6e10
    ia = np.searchsorted(S.t, ta.astype(np.int64)); ie = np.searchsorted(S.t, te); ib = np.searchsorted(S.t, tb.astype(np.int64))
    sides = np.broadcast_to(np.asarray(side), (len(dates),)); rows = []
    for k, d in enumerate(dates):
        i0, i1, j, sd = ia[k], ie[k], ib[k], sides[k]
        if sd == 0 or j >= len(S.t) or i0 >= i1 or S.t[i0] - ta[k] > 3 * 6e10:
            rows.append({"date": d, "filled": False}); continue
        L = S.bid_o[i0] + offset_pips * P if sd < 0 else S.ask_o[i0] - offset_pips * P
        hit = np.nonzero(S.bid_h[i0:i1] >= L + THRU * P)[0] if sd < 0 else np.nonzero(S.ask_l[i0:i1] <= L - THRU * P)[0]
        if not len(hit):
            rows.append({"date": d, "filled": False, "missed_mid_move": ((S.bid_o[j] + S.ask_o[j]) - (S.bid_o[i0] + S.ask_o[i0])) / 2 / P * sd}); continue
        i = i0 + hit[0]
        stop = L - sd * stop_pips * P
        # stop is checked from the bar after the fill bar (the fill bar's extreme may precede the fill)
        if sd > 0: h2 = np.nonzero(S.bid_l[i + 1:j] <= stop)[0]
        else: h2 = np.nonzero(S.ask_h[i + 1:j] >= stop)[0]
        if len(h2):
            jx = i + 1 + h2[0]; xp = min(S.bid_o[jx], stop) if sd > 0 else max(S.ask_o[jx], stop); why = "stop"
        else:
            jx = j; xp = S.bid_o[j] if sd > 0 else S.ask_o[j]; why = "time"
        net = sd * (xp - L) / P - SLIP
        cost = (S.ask_o[jx] - S.bid_o[jx]) / 2 / P + SLIP
        rows.append({"date": d, "filled": True, "net_pips": net, "gross_pips": net + cost, "cost_pips": cost,
                     "ret": net * P / L, "stop_frac": stop_pips * P / L, "reason": why})
    tr = pd.DataFrame(rows)
    for c in ["net_pips", "gross_pips", "cost_pips", "ret", "stop_frac"]:
        if c not in tr: tr[c] = np.nan
    return tr
