# Data

No market data is stored in this repo: the providers' terms do not allow redistribution, and the files are large.
Every dataset can be downloaded again with the scripts below. All target folders are git-ignored.

| Data | Used by | Download | Lands in |
| --- | --- | --- | --- |
| Original contest code (MIT) | `forex/audit`, `forex/rerun` | `bash forex/fetch_original.sh` | `forex/repo/` |
| HistData.com 1-minute bid bars, EURUSD and USDJPY, 2012 to 2026 (free, one zip a year or month) | `forex/audit`, `forex/rerun` | `python forex/audit/download_histdata.py`, then `python forex/audit/build_data.py histdata` (5-minute bars in the judge's format, with the DST clock fix) | `forex/raw/histdata/`, `forex/data_histdata/` |
| 1-minute bars for the rerun | `forex/rerun` | `python forex/rerun/build_m1.py` (from the HistData zips) | `forex/rerun/cache/` |
| Dukascopy 1-minute bars (cross-check days) and tick hours | `forex/audit/compare_sources.py`, `forex/rerun/tick_spreads.py` | `python forex/audit/download_dukascopy.py`, `python forex/rerun/fetch_ticks.py 70` (public feed, heavily throttled: be patient and polite) | `forex/raw/` |
| OANDA v20 bid/ask candles (M1, S5, H1, D) | `forex/lab/*` | `forex/lab/common/oanda_data.py` (cached per month), called by `forex/lab/atlas/download_m1.py`, `fetch_s5.py`, `forex/lab/searchA/fetch.py`, `fetch_daily.py`, `forex/lab/searchB/fetch_daily.py`, `forex/lab/searchC/fetch.py` | `forex/lab/data/oanda/` |
| OANDA instrument list with financing rates | `forex/lab/searchB` | `cd forex/lab/searchB && python instruments.py` | `forex/lab/searchB/instruments.json` |
| FRED 3-month interbank rates | `forex/lab/searchB` | `python forex/lab/searchB/fetch_rates.py` | `forex/lab/searchB/data/rates/` |
| Index CFD, gold and FX candles for the other three entries (OANDA), QQQ daily (Yahoo chart endpoint) | `forex/others` | `python forex/others/fetch.py daily`, `python forex/others/fetch.py <INSTRUMENT> M1 2020-12-01`; QQQ: save `https://query1.finance.yahoo.com/v8/finance/chart/QQQ?period1=946684800&period2=1798761600&interval=1d` as `forex/raw/qqq/qqq_yahoo.json`; then `python forex/others/build_data.py` and `python forex/others/build_data.py m5` | `forex/others/cache/`, `forex/lab/data/oanda/`, `forex/others/data*/` |
| Yahoo Finance daily prices and FRED series | `equity/etf`, `equity/stocks` | `python equity/etf/src/fetch.py`, `python equity/stocks/src/fetch.py` | `equity/data/` |

## OANDA access

The OANDA scripts need a free **practice** (demo) account token. Put it in `forex/secrets/oanda-practice.env`
(git-ignored), never in code or in a commit:

```
OANDA_ENV=practice
OANDA_API_TOKEN=<your practice token>
OANDA_ACCOUNT_ID=<your practice account id, starts with 101->
```

The research scripts only read candles, pricing and the instrument list. The demo logger is the only code that
places orders, and only on the practice host.

## Caveats found in the data

- HistData documents its clock as "EST without daylight saving", but it moves with summer time (US rule to 2018, EU
  rule from 2019). `forex/audit/build_data.py` anchors each week to the feed's Sunday 17:00 New York open. Skipping this
  shifts summer bars by an hour and flips the contest strategy from +37% to -4% a year.
- HistData is missing whole hours from February to July 2023.
- OANDA's bid/ask candle spreads look like the retail spread up to 2026-12-04, then drop to about 0.2 pip from
  2026-12-07 while live quotes stay at 1 to 3 pips. Do not use later candles for costs (`forex/lab/atlas/ATLAS.md`).
- OANDA quotes before 2010 are much wider than later years; `searchC` starts its design period in 2010 for that reason.
