"""Fetch daily (17:00 New York aligned, OANDA default) and H4 bid/ask candles, cache per instrument. READ-ONLY."""
import sys, os
FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
sys.path.insert(0, (FOREX + "/lab/common"))
import oanda_data as od
CCY = ["EUR", "GBP", "AUD", "NZD", "USD", "CAD", "CHF", "JPY"]
ORDER = {c: i for i, c in enumerate(CCY)}
PAIRS = [f"{a}_{b}" for a in CCY for b in CCY if ORDER[a] < ORDER[b]]
PAIRS += ["USD_NOK", "USD_SEK", "EUR_NOK", "EUR_SEK"]
EXTRA = ["XAU_USD", "SPX500_USD"]
if __name__ == "__main__":
    gran = sys.argv[1] if len(sys.argv) > 1 else "D"
    names = PAIRS + EXTRA if gran == "D" else PAIRS
    os.makedirs(f"data/{gran}", exist_ok=True)
    for p in names:
        f = f"data/{gran}/{p}.parquet"
        if os.path.exists(f):
            continue
        df = od.fetch_range(p, gran, "2002-01-01", "2026-12-18")
        df.to_parquet(f, index=False)
        print(p, len(df), df.time.min(), df.time.max(), flush=True)
