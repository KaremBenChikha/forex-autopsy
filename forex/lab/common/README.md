# lab/common: OANDA bid/ask candle loader

`oanda_data.py` downloads OANDA v20 candles with `price=BA` (separate bid and ask OHLC), pages through the 5000-candle
limit, caches one parquet file per month under `lab/data/oanda/<INSTRUMENT>/<GRAN>/YYYY-MM.parquet` (written to a temp
file then `os.replace`, so concurrent readers are safe), and returns a UTC DataFrame. Read-only: it only calls GET
candles and pricing. The token is read from `secrets/oanda-practice.env` inside the module, never printed.

```python
import sys; sys.path.insert(0, "forex/lab/common")   # from the repo root
import oanda_data as o
df = o.load("EUR_USD", "M1", "2021-01-01", "2026-12-01")     # cached per month; first call downloads
w  = o.load_window("USD_JPY", "S5", "2026-12-15 00:54", "2026-12-15 00:58")   # short uncached window
```

Run with `python` (needs pandas, pyarrow).

Columns: `time` (UTC, candle open), `volume`, `bid_o/h/l/c`, `ask_o/h/l/c`, `spread_pips` (close ask minus close bid, in
pips; JPY pairs 0.01, others 0.0001). Only complete candles; minutes with no quotes are absent (not filled).
`load` re-fetches the current month each call (and any month ending less than a day ago); `refresh=True` forces all.
Rate: one connection, ~3 requests/s (0.35 s pause), retries 429/5xx with backoff. Instruments use OANDA names (`EUR_USD`).
Granularities: any v20 one (`S5`, `M1`, `M5`, ...); history reaches 2002 for M1 and S5 on EUR_USD and USD_JPY.
Shorts sell at `bid`, buy back at `ask`; longs buy at `ask`, sell at `bid`.

Status when the study ran: M1 BA 2021-01 to 2026-12-18 was cached for the 10 majors (EUR_USD USD_JPY GBP_USD AUD_USD USD_CAD USD_CHF NZD_USD EUR_JPY GBP_JPY EUR_GBP); S5 only in windows. Verdict on how far the spreads can be trusted: see `lab/atlas/ATLAS.md`.

## Spread caveat (found 2026-12-18, details in lab/atlas/ATLAS.md)

The `bid_*`/`ask_*` candles are NOT a clean quote history. Up to 2026-12-04 the candle spread looks like OANDA's retail
spread (EUR_GBP about 1.4 pips, EUR_USD about 1.5, nearly flat across the day, wide at the 17:00 New York rollover). From
2026-12-07 the candle spread drops to about 0.2 to 0.3 pip on every pair, while live `/pricing` still quotes 1.1 to 3.3
pips. Do not use candles after 2026-12-04 for cost estimates. Price moves (mid) are fine throughout.
