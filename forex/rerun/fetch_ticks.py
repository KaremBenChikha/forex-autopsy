"""Polite, sequential fetch of Dukascopy tick hours (real bid/ask) for the strategy's windows only.

    python fetch_ticks.py [minutes_budget]

Order: a random sample (seed 1) of trading days from 2021, round-robin by window:
  yen_fix   USDJPY hour 00 UTC on settlement days (entry 00:55 UTC, the Tokyo fix)
  euro_in   EURUSD hour of 9:00 London (08 UTC summer, 09 UTC winter) on weekdays
  yen_out   USDJPY hour 01 UTC on settlement days (exit 01:30 UTC)
  euro_out  EURUSD hour of 13:00 London on weekdays
One request at a time, 5 s pause, long backoff on 503/429. Stops at the time budget. Cached in raw/dukascopy_ticks/.
"""
import datetime as dt
import os
import random
import sys
import time
import urllib.error
import urllib.request

import pandas as pd

FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
sys.path.insert(0, (FOREX + "/repo/strategies"))
import claude  # noqa: E402  (the author's settlement-day rule)

OUT = (FOREX + "/raw/dukascopy_ticks")
URL = "https://datafeed.dukascopy.com/datafeed/{p}/{y}/{m:02d}/{d:02d}/{h:02d}h_ticks.bi5"
budget = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
t_end = time.time() + budget * 60

days = pd.bdate_range("2021-01-01", "2026-11-13")
epoch = pd.Timestamp("1970-01-01")
settle = [d for d in days if claude.settlement_day((d - epoch).days)]


def london_hour(d, h):
    return int(pd.Timestamp(d.date()).replace(hour=h).tz_localize("Europe/London").tz_convert("UTC").hour)


rng = random.Random(1)
queues = {
    "yen_fix": [("USDJPY", d, 0) for d in rng.sample(settle, len(settle))],
    "euro_in": [("EURUSD", d, london_hour(d, 9)) for d in rng.sample(list(days), len(days))],
    "yen_out": [("USDJPY", d, 1) for d in rng.sample(settle, len(settle))],
    "euro_out": [("EURUSD", d, london_hour(d, 13)) for d in rng.sample(list(days), len(days))],
}
order = []
for k in range(max(len(q) for q in queues.values())):
    for name in ("yen_fix", "euro_in", "yen_fix", "yen_out", "euro_out"):   # the fix gets twice the share
        q = queues[name]
        if q:
            order.append(q.pop(0))
seen = set()
ok = fail = 0
for p, d, h in order:
    if time.time() > t_end:
        break
    path = os.path.join(OUT, f"{p}_{d.date()}_{h:02d}.bi5")
    if path in seen or os.path.exists(path):
        continue
    seen.add(path)
    url = URL.format(p=p, y=d.year, m=d.month - 1, d=d.day, h=h)
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "research-client"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            open(path + ".part", "wb").write(data)
            os.replace(path + ".part", path)
            ok += 1
            break
        except urllib.error.HTTPError as e:
            wait = 60 * (attempt + 1) if e.code in (429, 503) else 10
        except Exception:
            wait = 20
        if time.time() + wait > t_end:
            break
        time.sleep(wait)
    else:
        fail += 1
    print(f"{dt.datetime.now():%H:%M:%S} ok={ok} fail={fail} last={os.path.basename(path)}", flush=True)
    time.sleep(5)
print("done", ok, "files,", fail, "failed", flush=True)
