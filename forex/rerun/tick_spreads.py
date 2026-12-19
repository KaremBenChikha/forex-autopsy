"""Measured Dukascopy bid/ask spreads at the strategy's exact entry and exit moments, from the tick hours fetched by
fetch_ticks.py, plus how fast the price moves in the first minute after the Tokyo fix.

    python tick_spreads.py   -> rerun/out/tick_spreads.txt, rerun/out/measured_spreads.json

Spread at a moment = ask - bid of the last tick at or before it (the first tick of the hour when the moment is
the top of the hour, as for 9:00 and 13:00 London), in pips. For a SHORT on bid bars the round-trip cost is
exactly the spread at the EXIT (sell at the bid, buy back at the ask), so that is the cost used in the scenario.
Note: Dukascopy is an ECN-style feed; OANDA Standard quotes are wider by design (spread is its only fee).
"""
import glob
import json
import lzma
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
TICKS = os.path.join(HERE, "..", "raw", "dukascopy_ticks")
PT = {"USDJPY": 1e3, "EURUSD": 1e5}
PIP = {"USDJPY": 0.01, "EURUSD": 0.0001}


def load(path):
    raw = open(path, "rb").read()
    if not raw:
        return None
    a = np.frombuffer(lzma.decompress(raw), dtype=">u4").reshape(-1, 5)
    base = os.path.basename(path)[:-4]
    pair, day, hour = base.split("_")
    t0 = pd.Timestamp(day) + pd.Timedelta(hours=int(hour))
    return pair, t0, pd.DataFrame({"t": t0 + pd.to_timedelta(a[:, 0].astype("int64"), unit="ms"),
                                   "ask": a[:, 1] / PT[pair], "bid": a[:, 2] / PT[pair]}).set_index("t")


def at(df, t):
    i = df.index.searchsorted(t, side="right") - 1
    return df.iloc[max(i, 0)]     # a moment at the start of the hour file: the first tick of the hour


def london(t0, h):
    return pd.Timestamp(t0.date()).replace(hour=h).tz_localize("Europe/London").tz_convert("UTC").tz_localize(None)


rows, fix_moves = [], []
for f in sorted(glob.glob(os.path.join(TICKS, "*.bi5"))):
    r = load(f)
    if r is None:
        continue
    pair, t0, df = r
    if len(df) == 0:
        continue
    if pair == "USDJPY" and t0.hour == 0:
        kind, moment = "yen_short entry (00:55 UTC, Tokyo fix)", t0.replace(minute=55)
        win = df[(df.index >= moment - pd.Timedelta(minutes=1)) & (df.index < moment + pd.Timedelta(minutes=1))]
        p0 = at(df, moment)
        if p0 is not None and len(win):
            mid0 = (p0.ask + p0.bid) / 2
            mv = {}
            for s in (1, 5, 15, 30, 60):
                q = at(df, moment + pd.Timedelta(seconds=s))
                mv[s] = (mid0 - (q.ask + q.bid) / 2) / PIP[pair]     # how much a short loses by entering s seconds late
            mv["max_spread_pm1min"] = ((win.ask - win.bid) / PIP[pair]).max()
            fix_moves.append(mv)
    elif pair == "USDJPY" and t0.hour == 1:
        kind, moment = "yen_short exit (01:30 UTC)", t0.replace(minute=30)
    elif pair == "EURUSD" and t0.hour == london(t0, 9).hour:
        kind, moment = "euro_short entry (09:00 London)", london(t0, 9)
    else:
        kind, moment = "euro_short exit (13:00 London)", london(t0, 13)
    q = at(df, moment)
    q1 = at(df, moment + pd.Timedelta(minutes=1))
    if q is None:
        continue
    rows.append(dict(kind=kind, day=t0.date(), spread=(q.ask - q.bid) / PIP[pair],
                     spread_1min_late=(q1.ask - q1.bid) / PIP[pair] if q1 is not None else np.nan))

d = pd.DataFrame(rows)
lines = [f"Dukascopy tick hours used: {len(glob.glob(os.path.join(TICKS, '*.bi5')))} files, "
         f"{d.day.nunique() if len(d) else 0} distinct days (random sample of 2021-01 to 2026-11)\n",
         "Quoted spread in pips at the exact moment (last tick at or before it), and 1 minute later:",
         "| Moment | n | median | mean | 90th pct | max | median 1 min late |", "|---|---|---|---|---|---|---|"]
out = {}
for k, g in d.groupby("kind"):
    lines.append(f"| {k} | {len(g)} | {g.spread.median():.2f} | {g.spread.mean():.2f} | {g.spread.quantile(.9):.2f} | "
                 f"{g.spread.max():.2f} | {g.spread_1min_late.median():.2f} |")
for leg, key in (("euro_short", "euro_short exit"), ("yen_short", "yen_short exit")):
    g = d[d.kind.str.startswith(key)]
    if len(g):
        out[leg] = dict(exit_spread_median=float(g.spread.median()), exit_spread_mean=float(g.spread.mean()),
                        exit_spread_p90=float(g.spread.quantile(.9)), n=int(len(g)))
if fix_moves:
    m = pd.DataFrame(fix_moves)
    lines.append(f"\nTokyo fix, settlement days (n={len(m)}): mid-price drop after 00:55:00 UTC, in pips (what a short "
                 "gives up by entering late; + = price already fell):")
    lines.append("| Seconds late | 1 | 5 | 15 | 30 | 60 |\n|---|---|---|---|---|---|")
    lines.append("| mean | " + " | ".join(f"{m[s].mean():+.2f}" for s in (1, 5, 15, 30, 60)) + " |")
    lines.append("| median | " + " | ".join(f"{m[s].median():+.2f}" for s in (1, 5, 15, 30, 60)) + " |")
    lines.append(f"Max quoted spread within 00:54:00-00:56:00: median {m.max_spread_pm1min.median():.2f}, "
                 f"90th pct {m.max_spread_pm1min.quantile(.9):.2f} pips")
txt = "\n".join(lines)
print(txt)
open(os.path.join(HERE, "out", "tick_spreads.txt"), "w").write(txt + "\n")
json.dump(out, open(os.path.join(HERE, "out", "measured_spreads.json"), "w"), indent=1)
