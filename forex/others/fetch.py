"""Download (read-only) OANDA bid/ask candles for the ChatGPT, Gemini and Grok audit.
usage: fetch.py daily            -> others/cache/<INS>_D.parquet (one paged request per instrument, 17:00 NY days)
       fetch.py <INS> <GRAN> <start> [end]-> monthly parquet cache of lab/common/oanda_data.py
The token is read inside oanda_data.py and never printed. A few of these run in parallel (about 1 request/s total)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lab", "common"))
import oanda_data as o  # noqa: E402

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
os.makedirs(CACHE, exist_ok=True)
if sys.argv[1] == "daily":
    for ins in ["SPX500_USD", "JP225Y_JPY", "JP225_USD", "XAU_USD", "NAS100_USD", "DE30_EUR", "EUR_USD", "USD_JPY"]:
        d = o.fetch_range(ins, "D", "2011-06-01", "2026-12-01")
        d.to_parquet(f"{CACHE}/{ins}_D.parquet", index=False)
        print(ins, "D", len(d), d.time.min(), d.time.max(), flush=True)
else:
    ins, gran, start = sys.argv[1:4]
    end = sys.argv[4] if len(sys.argv) > 4 else "2026-12-01"
    d = o.load(ins, gran, start, end, verbose=False)
    print(ins, gran, len(d), d.time.min(), d.time.max(), flush=True)
