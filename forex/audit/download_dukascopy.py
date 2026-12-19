"""Download Dukascopy 1-minute BID candles (public datafeed, no account) for EURUSD and USDJPY.
One .bi5 file per UTC day, cached in raw/<PAIR>/YYYY-MM-DD.bi5. Safe to rerun (skips cached days)."""
import os, sys, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor

FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
RAW = (FOREX + "/raw")
PAIRS = ["EURUSD", "USDJPY"]
START, END = dt.date(2011, 12, 20), dt.date(2026, 11, 28)
URL = "https://datafeed.dukascopy.com/datafeed/{p}/{y}/{m:02d}/{d:02d}/BID_candles_min_1.bi5"

def job(p, day):
    out = os.path.join(RAW, p, day.isoformat() + ".bi5")
    if os.path.exists(out):
        return "cached"
    url = URL.format(p=p, y=day.year, m=day.month - 1, d=day.day)   # month is 0-based
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "research-client"})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            tmp = out + ".part"
            open(tmp, "wb").write(data)
            os.replace(tmp, out)
            return "ok"
        except Exception as e:
            err = e
            time.sleep(2 * (attempt + 1))
    return f"FAIL {p} {day} {err}"

tasks = []
for p in PAIRS:
    os.makedirs(os.path.join(RAW, p), exist_ok=True)
    d = START
    while d <= END:
        if d.weekday() != 5:          # Saturday never has prices
            tasks.append((p, d))
        d += dt.timedelta(days=1)
print(len(tasks), "files", flush=True)
fails = 0
with ThreadPoolExecutor(6) as ex:
    for k, res in enumerate(ex.map(lambda a: job(*a), tasks)):
        if res.startswith("FAIL"):
            fails += 1
            print(res, flush=True)
        if k % 500 == 0:
            print(k, res, flush=True)
print("done, fails:", fails, flush=True)
