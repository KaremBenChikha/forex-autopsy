"""Daily mid candles (17:00 New York alignment, OANDA default) for equity-index CFDs and FX, one-off, READ-ONLY."""
import sys, os, pandas as pd
FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
sys.path.insert(0, (FOREX + "/lab/common"))
import oanda_data as o
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_daily"); os.makedirs(out, exist_ok=True)
for ins in ["SPX500_USD", "DE30_EUR", "EU50_EUR", "UK100_GBP", "JP225_USD", "EUR_USD", "GBP_USD", "USD_JPY", "EUR_JPY", "AUD_JPY", "AUD_USD"]:
    rows, cur = [], "2005-01-01T00:00:00Z"
    while True:
        js = o.get(f"/v3/instruments/{ins}/candles", price="M", granularity="D", count=5000, **{"from": cur})
        cs = [c for c in js.get("candles", []) if c["complete"]]
        rows += [(c["time"], *(float(c["mid"][k]) for k in "ohlc")) for c in cs]
        if len(js.get("candles", [])) < 5000: break
        cur = js["candles"][-1]["time"]
    df = pd.DataFrame(rows, columns=["time", "o", "h", "l", "c"]).drop_duplicates("time")
    df.to_parquet(f"{out}/{ins}.parquet", index=False)
    print(ins, len(df), df.time.iloc[0][:10], df.time.iloc[-1][:10], flush=True)
