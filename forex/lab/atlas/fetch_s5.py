"""S5 BA windows for the two original legs (read-only). yen: 00:50-01:40 UTC on every signal day 2021+ (one request/day).
euro: 16 candles from entry and from exit on every signal day 2021+. Checkpoints to cache/s5_<leg>.parquet (resumable)."""
import sys, os
FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
sys.path.insert(0, (FOREX + "/lab/common"))
import oanda_data as o, pandas as pd
leg = sys.argv[1]
s = pd.read_pickle((FOREX + "/rerun/cache/signals_M1_d0_EURUSD1.0_USDJPY1.5.pkl"))
s = s[(s.tag == leg) & (s.day >= "2021-01-01")]
ins = "USD_JPY" if leg == "yen_short" else "EUR_USD"
reqs = []   # (key, from_time, count)
for _, r in s.iterrows():
    if leg == "yen_short":
        reqs.append((r.day.strftime("%Y%m%d") + "w", r.day + pd.Timedelta(minutes=50), 600))
    else:
        reqs.append((r.day.strftime("%Y%m%d") + "i", r.entry_time, 16))
        reqs.append((r.day.strftime("%Y%m%d") + "o", r.exit_time, 16))
path = f"cache/s5_{leg}.parquet"
have = pd.read_parquet(path) if os.path.exists(path) else pd.DataFrame(columns=["key"] + o.COLS)
done = set(have.key)
parts = [have]
for n, (key, t, cnt) in enumerate(reqs):
    if key in done: continue
    js = o.get(f"/v3/instruments/{ins}/candles", price="BA", granularity="S5", count=cnt, **{"from": t.strftime("%Y-%m-%dT%H:%M:%S.000000000Z")})
    rows = [(pd.Timestamp(c["time"]), c["volume"], *(float(c[a][k]) for a in ("bid", "ask") for k in "ohlc")) for c in js["candles"] if c["complete"]]
    d = pd.DataFrame(rows, columns=o.COLS); d.insert(0, "key", key); parts.append(d)
    if n % 100 == 99:
        pd.concat(parts, ignore_index=True).to_parquet(path + ".tmp"); os.replace(path + ".tmp", path); print(n, len(reqs), flush=True)
pd.concat(parts, ignore_index=True).to_parquet(path + ".tmp"); os.replace(path + ".tmp", path); print("done", leg, len(reqs))
