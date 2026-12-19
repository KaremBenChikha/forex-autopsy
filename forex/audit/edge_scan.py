"""Raw edge of Claude's three trades, straight from the 5-minute bars, without the judge.

    python edge_scan.py <data_dir>

For each trade: the move from the open of the entry bar to the open of the exit bar, in the trade's direction, in pips,
before any cost. Same day selection as the strategy (weekdays; yen trades on settlement days with the Friday rule).
Reports per segment (train 2012-2020, unseen 2021-2026, and 70/30 of the full span), a placebo (yen trades on
NON-settlement days), and time-shift robustness (entry and exit moved by -10..+10 minutes).
"""
import sys

import numpy as np
import pandas as pd

D = sys.argv[1]
SETTLE = (5, 10, 15, 20, 25, 30)
TRADES = [("yen_buy", "USDJPY", +1, "Tokyo", (9, 30), (9, 55), True),
          ("yen_short", "USDJPY", -1, "Tokyo", (9, 55), (10, 30), True),
          ("euro_short", "EURUSD", -1, "London", (9, 0), (13, 0), False)]
PIP = {"USDJPY": 0.01, "EURUSD": 0.0001}
bars = {p: pd.read_csv(f"{D}/{p}_M5.csv", parse_dates=["time"]).set_index("time") for p in PIP}


def settlement(dates):
    dom = dates.day
    s = np.isin(dom, SETTLE)
    fri = dates.weekday == 4
    d1 = (dates + pd.Timedelta(days=1)).day
    d2 = (dates + pd.Timedelta(days=2)).day
    return s | (fri & (np.isin(d1, SETTLE) | np.isin(d2, SETTLE)))


def moves(pair, side, tz, entry, exit_, days_filter, shift_in=0, shift_out=0):
    b = bars[pair]
    days = pd.date_range("2012-01-01", "2026-11-28", freq="D")
    days = days[days.weekday < 5]
    days = days[days_filter(days)]
    tzname = "Asia/Tokyo" if tz == "Tokyo" else "Europe/London"
    t_in = (days + pd.Timedelta(hours=entry[0], minutes=entry[1] + shift_in)).tz_localize(tzname).tz_convert("UTC").tz_localize(None)
    t_out = (days + pd.Timedelta(hours=exit_[0], minutes=exit_[1] + shift_out)).tz_localize(tzname).tz_convert("UTC").tz_localize(None)
    o = b.open
    have_in = t_in.isin(o.index)
    j = o.index.searchsorted(t_out)
    ok = have_in & (j < len(o))
    p_in = o.reindex(t_in[ok]).to_numpy()
    p_out = o.iloc[j[ok]].to_numpy()
    late = (o.index[j[ok]] - t_out[ok]) > pd.Timedelta(minutes=30)     # exit bar far away (holiday gap): drop
    pips = side * (p_out - p_in) / PIP[pair]
    return pd.Series(pips[~late], index=days[ok][~late])


def stats(s):
    if len(s) < 2:
        return "n/a"
    t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s)))
    return f"n={len(s):4d} mean {s.mean():+6.2f} pips  t={t:+5.2f}  hit {(s > 0).mean()*100:4.1f}%"


print(f"data: {D}\n")
for tag, pair, side, tz, e, x, st in TRADES:
    filt = settlement if st else (lambda d: np.ones(len(d), bool))
    s = moves(pair, side, tz, e, x, filt)
    print(f"== {tag} ({pair}, {'buy' if side > 0 else 'short'} {e[0]}:{e[1]:02d}-{x[0]}:{x[1]:02d} {tz})")
    print(f"   train 2012-2020   {stats(s[s.index.year <= 2020])}")
    print(f"   unseen 2021-2026  {stats(s[s.index.year >= 2021])}")
    cut = s.index[int(len(s) * 0.7)]
    print(f"   first 70% (to {cut.date()})  {stats(s[s.index < cut])}")
    print(f"   last 30%          {stats(s[s.index >= cut])}")
    print("   by year: " + "  ".join(f"{y}:{g.mean():+.1f}" for y, g in s.groupby(s.index.year)))
    if st:
        p = moves(pair, side, tz, e, x, lambda d: ~settlement(d))
        print(f"   PLACEBO non-settlement days: train {stats(p[p.index.year <= 2020])}")
        print(f"                                unseen {stats(p[p.index.year >= 2021])}")
    grid = []
    for si in (-10, -5, 0, 5, 10):
        row = []
        for so in (-10, -5, 0, 5, 10):
            if (x[0] * 60 + x[1] + so) - (e[0] * 60 + e[1] + si) < 5:
                row.append("   .  ")
                continue
            m = moves(pair, side, tz, e, x, filt, si, so)
            row.append(f"{m[m.index.year >= 2021].mean():+6.2f}")
        grid.append(f"     entry {si:+3d} min: " + " ".join(row))
    print("   unseen mean pips with shifted times (columns: exit -10 -5 0 +5 +10 min):")
    print("\n".join(grid))
    print()
