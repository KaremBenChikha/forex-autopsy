"""Download BA candles month by month into the shared cache (same layout as lab/common/oanda_data.py).
READ-ONLY API use via oanda_data.fetch_range. Usage: fetch.py GRAN START END PAIR [PAIR...]"""
import sys, os
FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
sys.path.insert(0, (FOREX + "/lab/common"))
import pandas as pd, oanda_data as o
gran, start, end, pairs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
now = pd.Timestamp.now(tz="UTC")
for ins in pairs:
    os.makedirs(f"{o.CACHE}/{ins}/{gran}", exist_ok=True)
    for m in pd.period_range(start, end, freq="M"):
        path = f"{o.CACHE}/{ins}/{gran}/{m.strftime('%Y-%m')}.parquet"
        m0 = m.to_timestamp().tz_localize("UTC"); m1 = (m + 1).to_timestamp().tz_localize("UTC")
        if m1 > now - pd.Timedelta(days=1) or os.path.exists(path):
            continue
        df = o.fetch_range(ins, gran, m0, m1)
        tmp = f"{path}.tmp{os.getpid()}"; df.to_parquet(tmp, index=False); os.replace(tmp, path)
        print(ins, gran, m, len(df), flush=True)
print("DONE", flush=True)
