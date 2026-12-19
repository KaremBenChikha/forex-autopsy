"""Idea 1: Tokyo 09:55 fix on USD/JPY, S5 bid/ask bars 09:00-10:45 Tokyo (no DST in Japan: 00:00-01:45 UTC).
Variants are functions of one day's bars returning a trade dict or an unfilled record."""
import sys, numpy as np, pandas as pd
from lib import *

INS = "USD_JPY"; P = 0.01
def T(day, hh, mm, ss=0):  # Tokyo local clock -> ns
    return ns(pd.Timestamp(f"{day} {hh:02d}:{mm:02d}:{ss:02d}", tz="Asia/Tokyo"))

def days_s5(y0, y1):
    s = load_s5win(INS, "tokyo0900", y0, y1)
    return {d: Day(g, 5) for d, g in s.groupby("day")}

def rec(date, side, i, px, xp, d, stop_pips, reason="time", ins_p=P):
    if px is None or xp is None: return {"date": date, "filled": False}
    mid_in = (d.bid_o[i] + d.ask_o[i]) / 2
    gross_exec = side * (xp - px) / ins_p
    net = gross_exec - SLIP
    # mid-to-mid gross: replace exec prices by mids at the same bars (approx: add back half spreads)
    cost = -gross_exec + side * (xp - px) / ins_p  # zero placeholder
    return {"date": date, "filled": True, "px": px, "xp": xp, "net_pips": net, "reason": reason,
            "ret": net * ins_p / px, "stop_frac": stop_pips * ins_p / px}

def trade_market(d, date, side, t_in, t_out, delay, stop_pips, tp_pips=None):
    i, px = market(d, t_in + delay, side)
    if i is None: return {"date": date, "filled": False}
    stop = px - side * stop_pips * P
    tp = None if tp_pips is None else px + side * tp_pips * P
    xp, why = hold(d, i, px, side, stop, t_out, delay, tp, P)
    if xp is None: return {"date": date, "filled": False}
    return finish(d, date, side, i, px, xp, why, stop_pips, t_out + delay)

def finish(d, date, side, i, px, xp, why, stop_pips, t_exit_ns):
    j = min(d.idx(t_exit_ns), len(d.t) - 1)
    spr_in = d.ask_o[i] - d.bid_o[i]; spr_out = d.ask_o[j] - d.bid_o[j]
    net = side * (xp - px) / P - SLIP
    cost = (spr_in + spr_out) / 2 / P + SLIP
    return {"date": date, "filled": True, "net_pips": net, "gross_pips": net + cost, "cost_pips": cost,
            "ret": net * P / px, "stop_frac": stop_pips * P / px, "reason": why}

def run(variant, days, dates, **kw):
    rows = []
    for date in dates:
        d = days.get(str(date))
        if d is None or len(d.t) < 100:
            continue
        rows.append(variant(d, str(date), **kw))
    tr = pd.DataFrame(rows)
    if "filled" not in tr: tr["filled"] = False
    tr["date"] = pd.to_datetime(tr.date).dt.date
    for c in ["net_pips", "gross_pips", "cost_pips", "ret", "stop_frac"]:
        if c not in tr: tr[c] = np.nan
    return tr

# ---- variants ----
def short_fix(d, date, delay_s=5, off_s=0, exit_hm=(10, 30), stop=20, tp=None):
    return trade_market(d, date, -1, T(date, 9, 55) + off_s * 10**9, T(date, *exit_hm), delay_s * 10**9, stop, tp)

def long_pre(d, date, delay_s=5, start_hm=(9, 0), exit_hm=(9, 54), stop=20):
    return trade_market(d, date, +1, T(date, *start_hm), T(date, *exit_hm), delay_s * 10**9, stop)

def short_limit(d, date, place_hm=(9, 50), k=1.0, ref="bid", expire_hm=(9, 57), exit_hm=(10, 30), stop=20, delay_s=5):
    """At place time (+delay), rest a sell limit at bid + k pips. Expires at expire time. Exit at market."""
    t0 = T(date, *place_hm) + delay_s * 10**9
    i0 = d.idx(t0)
    if i0 >= len(d.t): return {"date": date, "filled": False}
    lim = d.bid_o[i0] + k * P
    i, px = limit_fill(d, t0, T(date, *expire_hm), -1, lim, P)
    if i is None: return {"date": date, "filled": False}
    xp, why = hold(d, i, px, -1, px + stop * P, T(date, *exit_hm), delay_s * 10**9, None, P)
    if xp is None: return {"date": date, "filled": False}
    r = finish(d, date, -1, i, px, xp, why, stop, T(date, *exit_hm) + delay_s * 10**9)
    # entry was passive: no spread paid on entry vs mid; recompute cost as exit half-spread + slip, gross = net + cost
    j = min(d.idx(T(date, *exit_hm) + delay_s * 10**9), len(d.t) - 1)
    r["cost_pips"] = (d.ask_o[j] - d.bid_o[j]) / 2 / P + SLIP
    r["gross_pips"] = r["net_pips"] + r["cost_pips"]
    return r

def periods(tr):
    out = {}
    for name, (a, b) in {"design": DESIGN, "valid": VALID, "hold": HOLD}.items():
        out[name] = tr[(tr.date >= pd.Timestamp(a).date()) & (tr.date < pd.Timestamp(b).date())]
    return out
