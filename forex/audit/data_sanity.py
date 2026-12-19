"""Data sanity of the built 5-minute files: weekend bars, gaps, missing bars in the strategy's trading windows,
flat/odd bars, and how many signal days the strategy had to skip because a bar was missing."""
import sys
import numpy as np, pandas as pd
D = sys.argv[1]
for pair, tz, hh in (("USDJPY", "Asia/Tokyo", (8, 30, 10, 35)), ("EURUSD", "Europe/London", (8, 0, 13, 5))):
    b = pd.read_csv(f"{D}/{pair}_M5.csv", parse_dates=["time"]).set_index("time")
    ny = b.index.tz_localize("UTC").tz_convert("America/New_York")
    wk = ((ny.weekday == 4) & (ny.hour >= 17)) | (ny.weekday == 5) | ((ny.weekday == 6) & (ny.hour < 17))
    gaps = b.index.to_series().diff()
    bad = ((b.high < b[["open", "close"]].max(axis=1)) | (b.low > b[["open", "close"]].min(axis=1))).sum()
    loc = b.index.tz_localize("UTC").tz_convert(tz)
    mins = loc.hour * 60 + loc.minute
    win = (mins >= hh[0] * 60 + hh[1]) & (mins < hh[2] * 60 + hh[3]) & (loc.weekday < 5)
    days = pd.Series(loc[win].date).value_counts()
    full = (hh[2] * 60 + hh[3] - hh[0] * 60 - hh[1]) // 5
    wd = pd.bdate_range(b.index[0].date(), b.index[-1].date())
    print(f"{pair}: {len(b):,} bars {b.index[0]} -> {b.index[-1]}")
    print(f"   weekend bars left: {wk.sum()}   bars with high/low inconsistent: {bad}")
    print(f"   gaps > 5 min on weekdays (excl. weekend): {(gaps[~wk] > pd.Timedelta(minutes=5)).sum():,}, "
          f"> 1 hour: {(gaps[~wk] > pd.Timedelta(hours=1)).sum()} (incl. the weekly close)")
    print(f"   trading window {hh[0]}:{hh[1]:02d}-{hh[2]}:{hh[3]:02d} {tz}: weekdays {len(wd)}, with all {full} bars: "
          f"{(days == full).sum()}, with some missing: {((days < full) & (days > 0)).sum()}, with none: {len(wd) - len(days)}")
    by = (days[days < full]).groupby(pd.to_datetime(days[days < full].index).year).size()
    print("   incomplete window days by year:", by.to_dict())
