"""Trade-level engine for the rerun. The strategy's rules come from the author's own module (repo/strategies/claude.py):
TRADES, settlement_day, utc_of, minute_of, length_of, paper_result (signal test and the safety switch's paper record),
cost_bp, the stop rule and the switch windows. Nothing of the strategy is re-implemented here; this file only decides
WHERE fills happen (5-minute bars like the judge, or 1-minute bars with a delay) and HOW costs are charged.

Two modes:
  signals(leg, fill="M5", delay=0)  -> one row per signal day: entry/exit time and bid prices, stop hit, gross pips,
                                       raw paper move (bp, no cost), price at entry. Costs and the switch come later.
  switch_on(sig, cost_pips)         -> the author's safety switch with the paper record charged at cost_pips.
"""
import math
import os
import sys

import numpy as np
import pandas as pd

FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
ROOT = FOREX
HERE = os.path.join(ROOT, "rerun")
sys.path.insert(0, os.path.join(ROOT, "repo", "strategies"))
import claude  # noqa: E402  the author's strategy, unmodified

PIP = {"USDJPY": 0.01, "EURUSD": 0.0001}
LEGS = {row[0]: row for row in claude.TRADES}
AUTHOR_SPREAD = dict(claude.SPREAD)
AUTHOR_COMMISSION = claude.COMMISSION
OOS_START = pd.Timestamp("2021-01-01")


class Bars:
    """What claude.paper_result reads: .time (datetime64[ns]), .open, .close as numpy arrays."""
    def __init__(self, df):
        self.time = df.index.values.astype("datetime64[ns]")
        self.open = df.open.to_numpy(float)
        self.close = df.close.to_numpy(float)
        self.high = df.high.to_numpy(float)
        self.low = df.low.to_numpy(float)
        self.ns = self.time.astype("int64")


_cache = {}


def bars(pair, tf):
    key = (pair, tf)
    if key not in _cache:
        if tf == "M5":
            df = pd.read_csv(f"{ROOT}/data_histdata/{pair}_M5.csv", parse_dates=["time"]).set_index("time")
        else:
            df = pd.read_pickle(f"{HERE}/cache/{pair}_M1.pkl")
        _cache[key] = Bars(df)
    return _cache[key]


def set_costs(spread_pips=None, commission=None):
    """Point the author's cost constants at a cost (spread_pips in pips, commission in USD per unit), or back to the
    author's own values when both are None. claude.cost_bp and claude.paper_result read these globals."""
    if spread_pips is None and commission is None:
        claude.SPREAD.update(AUTHOR_SPREAD)
        claude.COMMISSION = AUTHOR_COMMISSION
        return
    for p in claude.SPREAD:
        claude.SPREAD[p] = (spread_pips[p] if isinstance(spread_pips, dict) else spread_pips) * PIP[p]
    claude.COMMISSION = commission or 0.0


def signals(tag, fill="M5", delay=0, spread_for_stop_pips=None):
    """Every signal day of one leg, from the first day of the price file (the switch needs the history).

    fill="M5", delay=0 reproduces the judge: entry at the open of the entry bar, exit at the open of the first bar at or
    after the exit time, stop checked on every bar from the entry bar up to (not including) the exit bar, on the ask
    for shorts (bid high + spread) and the bid for longs. fill="M1" does the same on 1-minute bars, with entry and exit
    moved `delay` minutes later. The stop level is the author's: STOP_*_PCT from the last closed 5-minute bar."""
    row = LEGS[tag]
    _, pair, side, clock, entry, exit_, _, _, settle_only = row
    b5 = bars(pair, "M5")
    bf = bars(pair, fill)
    sp_price = (spread_for_stop_pips if spread_for_stop_pips is not None else AUTHOR_SPREAD[pair] / PIP[pair]) * PIP[pair]
    stop_pct = claude.STOP_QUICK_PCT if claude.length_of(row) <= claude.QUICK_MINUTES else claude.STOP_SLOW_PCT
    set_costs(0.0, 0.0)                                   # paper_result then returns the raw move in bp
    first_day = int(b5.ns[0]) // claude.DAY_NS - 1
    last_day = int(b5.ns[-1]) // claude.DAY_NS + 1
    out = []
    dmin = delay * claude.MINUTE_NS
    closes = np.union1d(bars("EURUSD", "M5").ns, bars("USDJPY", "M5").ns) + claude.BAR_NS
    for day in range(first_day, last_day):
        if (day + 3) % 7 > 4 or (settle_only and not claude.settlement_day(day)):
            continue
        e_ns = claude.utc_of(day, claude.minute_of(entry), clock)
        x_ns = claude.utc_of(day, claude.minute_of(exit_), clock)
        sig, raw_bp = claude.paper_result(b5, pair, side, e_ns, x_ns)
        if not sig or raw_bp is None:
            continue
        i5 = int(np.searchsorted(b5.ns, e_ns))
        last = b5.close[i5 - 1]                           # the last closed 5-minute bar before the entry
        stop = last * (1.0 + stop_pct / 100.0) if side < 0 else last * (1.0 - stop_pct / 100.0)
        i = int(np.searchsorted(bf.ns, e_ns + dmin))
        if fill == "M5":   # the judge asks for the exit at the first bar close of ANY traded pair at or after the
            due = closes[int(np.searchsorted(closes, x_ns))] if x_ns <= closes[-1] else x_ns   # exit time, and fills
            j = int(np.searchsorted(bf.ns, due))          # it at this pair's next open (differs only on data gaps)
        else:
            j = int(np.searchsorted(bf.ns, x_ns + dmin))
        if i >= len(bf.ns) or j >= len(bf.ns) or j <= i or bf.ns[i] - (e_ns + dmin) > 30 * claude.MINUTE_NS:
            continue
        p_in = bf.open[i]
        p_out, stopped, t_out = bf.open[j], False, int(bf.ns[j])
        for k in range(i, j):                             # stop: the open of each later bar, then the bar's range
            o, h, l = bf.open[k], bf.high[k], bf.low[k]
            if k > i and (o <= stop if side > 0 else o + sp_price >= stop):
                p_out, stopped, t_out = (o if side > 0 else o), True, int(bf.ns[k])
                break
            if (l <= stop if side > 0 else h + sp_price >= stop):
                p_out = min(stop, o) if side > 0 else max(stop, o + sp_price) - sp_price
                stopped, t_out = True, int(bf.ns[k])
                break
        out.append(dict(tag=tag, pair=pair, side=side, day=pd.Timestamp(day, unit="D"),
                        entry_time=pd.Timestamp(int(bf.ns[i])), exit_time=pd.Timestamp(t_out),
                        p_in=p_in, p_out=p_out, p5_in=b5.open[i5], stopped=stopped,
                        gross_pips=side * (p_out - p_in) / PIP[pair], raw_bp=raw_bp))
    set_costs()
    return pd.DataFrame(out)


def all_signals(fill, delay, spread_for_stop=None):
    """Cached signals of all three legs."""
    sp = spread_for_stop or {}
    key = f"{fill}_d{delay}_" + "_".join(f"{k}{v}" for k, v in sorted(sp.items()))
    path = f"{HERE}/cache/signals_{key}.pkl"
    if os.path.exists(path):
        return pd.read_pickle(path)
    frames = [signals(t, fill, delay, sp.get(LEGS[t][1])) for t in LEGS]
    df = pd.concat(frames, ignore_index=True)
    df.to_pickle(path)
    return df


def switch_on(sig, cost_pips=None, commission=None):
    """The author's safety switch for each signal of ONE leg: on while it has fewer than SWITCH[...] past paper
    results, or while the sum of the last SWITCH[...] is above zero. Paper results = raw move minus claude.cost_bp at
    the given cost (author's costs when None). The paper record uses the author's definition (5-minute opens at the
    exact clock times, stop not counted) whatever the fill model of the real trade."""
    if cost_pips is None:
        set_costs()
    else:
        set_costs(cost_pips, commission)
    settle_only = LEGS[sig.tag.iloc[0]][8]
    n = claude.SWITCH[settle_only]
    vals = np.array([r - claude.cost_bp(p, px) for r, p, px in zip(sig.raw_bp, sig.pair, sig.p5_in)])
    set_costs()
    csum = np.concatenate([[0.0], np.cumsum(vals)])
    idx = np.arange(len(vals))
    have = idx >= n
    last_n = csum[idx] - csum[np.maximum(idx - n, 0)]
    return np.where(have, last_n > 0, True)
