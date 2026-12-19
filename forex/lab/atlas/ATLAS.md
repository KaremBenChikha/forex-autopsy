# ATLAS: what OANDA really charges, and the two original legs rescored

Lab session `atlas`, 2026-12-18. Read-only OANDA v20 practice account (CAD, Standard pricing): candles, pricing, nothing else.
Everything here is reproducible from `lab/atlas/*.py` and the parquet cache in `lab/data/oanda/`. Spreads in pips (JPY pairs 0.01, others 0.0001).

## 1. Data coverage

- Loader: `lab/common/oanda_data.py` (README next to it). Candles with `price=BA`, paged by 5000, one parquet per month under `lab/data/oanda/<INSTRUMENT>/<GRAN>/`, atomic writes.
- **How far back OANDA serves bid/ask candles:** M1 and S5 for EUR_USD and USD_JPY both start in **May 2002** (first candle 2002-05-06). Probed with `from=2000-01-01, count=1`.
- **What I downloaded:** M1 BA for the 10 majors, **2021-01-03 to 2026-12-18**, 2.12M to 2.21M candles each (minutes with no quote are absent, not filled). Siblings' fetchers have added older months in the same folder.
- **S5:** only windows, not full history. USD_JPY 00:50 to 01:40 UTC on all 395 yen signal days (2021 to Nov 2026). EUR_USD 16 candles (80 s) at the entry and at the exit of all 1,514 euro signal days. Cached in `lab/atlas/cache/`.
- Candle spread here = close ask minus close bid of the candle.

## 2. Is the history trustworthy? Verdict: usable for cost up to 2026-12-04, then broken, and smooth

1. **Up to 2026-12-04 it looks like OANDA's retail (Standard) spread.** EUR_USD median 1.5, USD_JPY 1.6, GBP_USD 1.9. It matches the live quotes taken today within about 0.2 to 0.3 pip on 8 of 10 pairs (table below), and it responds to events: 8.8 pips at the 17:00 ET rollover, up to 5 pips in the 15 minutes after the 2022-09-13 US CPI print, 3.6 pips around the 2026-11-06 jobs report.
2. **It is smooth.** Median is 1.5 (EUR_USD) in every hour from 01:00 to 20:00 UTC and the 90th percentile is only 0.2 above the median; 0.23% of minutes outside the rollover hours exceed 2.5 pips. So it is a typical-spread series. It understates short spikes (seconds around news), and only the rollover and news minutes show widening.
3. **It breaks on 2026-12-07.** From that Monday the candle spread falls to 0.0 to 0.4 pip on every pair (EUR_USD median 0.0, EUR_GBP 1.4 to 0.3), while the live pricing endpoint still quotes 1.0 to 3.4. Candles after 2026-12-04 are not retail quotes (probably a raw-liquidity feed). Mid prices stay fine. All trades in the rescore end 2026-11-13, so they are unaffected, but the atlas tables below include these 10 trading days, which lowers the 2026 columns slightly.
4. **Live sample is thin:** 83 polls per pair between 11:47 and 12:23 UTC on 2026-12-18 only (a Friday London morning). I started a 15-minute sampler for later hours and stopped it before it reached Asia or the rollover, because the Tokyo fix is not before Monday. So the live-vs-candle check covers one 36-minute slice.

| pair    |   live_median |   live_p90 |   candle_Nov2026_same_hours |   candle_since_Dec7_same_hours |
|:--------|--------------:|-----------:|----------------------------:|-------------------------------:|
| AUD_USD |           1   |        1.1 |                         1.3 |                            0   |
| EUR_GBP |           1.1 |        1.2 |                         1.3 |                            0.3 |
| EUR_JPY |           2.2 |        2.4 |                         2.7 |                            0.4 |
| EUR_USD |           1.4 |        1.4 |                         1.6 |                            0   |
| GBP_JPY |           3.4 |        3.6 |                         3.4 |                            1.5 |
| GBP_USD |           1.5 |        1.7 |                         1.8 |                            0.2 |
| NZD_USD |           2.1 |        2.3 |                         1.4 |                            0.4 |
| USD_CAD |           1.6 |        1.7 |                         1.8 |                            0.2 |
| USD_CHF |           1.5 |        1.6 |                         1.5 |                            0.1 |
| USD_JPY |           1.4 |        1.5 |                         1.5 |                            0.1 |

(All in pips, same UTC hours, weekdays. NZD_USD is the one pair where live is clearly wider than history, 2.1 vs 1.4.)

## 3. Spread atlas (M1 candle spread, 2021-01 to 2026-12-18)

| Pair | Typical (median, all hours) | p90 | Tokyo fix 00:55 UTC | 21:00-21:59 UTC hour (median) | 17:00 ET rollover minute | 17:30 ET |
|---|---|---|---|---|---|---|
| EUR_USD | 1.5 | 1.7 | 1.6 | 2.5 | 8.8 | 3.6 |
| USD_JPY | 1.6 | 2.0 | 1.6 | 3.5 | 10.0 | 5.1 |
| GBP_USD | 1.9 | 2.3 | 1.9 | 5.0 | 15.0 | 7.0 |
| AUD_USD | 1.3 | 1.5 | 1.4 | 2.5 | 8.4 | 3.5 |
| USD_CAD | 1.9 | 2.2 | 1.9 | 4.0 | 10.0 | 5.1 |
| USD_CHF | 1.6 | 1.9 | 1.6 | 4.8 | 15.0 | 10.0 |
| NZD_USD | 1.5 | 1.9 | 1.6 | 2.9 | 14.0 | 4.7 |
| EUR_JPY | 2.1 | 3.0 | 2.2 | 6.8 | 15.0 | 10.0 |
| GBP_JPY | 3.1 | 4.0 | 3.2 | 11.2 | 15.0 | 15.0 |
| EUR_GBP | 1.4 | 1.8 | 1.5 | 4.2 | 15.0 | 6.1 |

Typical = median over all minutes. Rollover: the broker rollover is 17:00 New York, which is 21:00 UTC in summer and 22:00 UTC in winter, so fixed UTC hours blur it; the ET columns are exact. The 15.0 values are a ceiling in the data (spread is capped near 15 pips there). Tokyo fix: the minute 00:55 UTC (Tokyo 09:55), all days. On gotobi days with S5 (section 5) USD_JPY is 1.7 at 00:55:00, the same as any other minute: **no spread widening at the Tokyo fix**.

#### Median spread by UTC hour (pips)

|         |   0 |   1 |   2 |   3 |   4 |   5 |   6 |   7 |   8 |   9 |   10 |   11 |   12 |   13 |   14 |   15 |   16 |   17 |   18 |   19 |   20 |   21 |   22 |   23 |
|:--------|----:|----:|----:|----:|----:|----:|----:|----:|----:|----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| EUR_USD | 1.6 | 1.6 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  2.5 |  1.8 |  1.6 |
| USD_JPY | 1.7 | 1.7 | 1.7 | 1.7 | 1.6 | 1.6 | 1.6 | 1.6 | 1.6 | 1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.7 |  3.5 |  2.2 |  1.8 |
| GBP_USD | 1.9 | 1.9 | 1.9 | 1.9 | 1.9 | 1.9 | 1.9 | 1.8 | 1.8 | 1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.9 |  5   |  2.6 |  2.1 |
| AUD_USD | 1.3 | 1.3 | 1.3 | 1.3 | 1.3 | 1.3 | 1.3 | 1.3 | 1.3 | 1.3 |  1.3 |  1.3 |  1.3 |  1.3 |  1.3 |  1.3 |  1.3 |  1.3 |  1.3 |  1.3 |  1.4 |  2.5 |  1.6 |  1.4 |
| USD_CAD | 1.9 | 1.9 | 1.9 | 1.9 | 1.9 | 1.9 | 1.9 | 1.8 | 1.8 | 1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.9 |  4   |  2.4 |  2   |
| USD_CHF | 1.6 | 1.6 | 1.6 | 1.6 | 1.6 | 1.6 | 1.6 | 1.5 | 1.5 | 1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.6 |  4.8 |  2.2 |  1.7 |
| NZD_USD | 1.6 | 1.6 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.5 |  1.6 |  2.9 |  2   |  1.6 |
| EUR_JPY | 2.2 | 2.1 | 2.1 | 2.1 | 2.1 | 2.1 | 2.1 | 2.1 | 2   | 2   |  2   |  2   |  2   |  2   |  2   |  1.9 |  1.9 |  2   |  2   |  2   |  2.2 |  6.8 |  3.1 |  2.3 |
| GBP_JPY | 3.3 | 3.3 | 3.2 | 3.2 | 3.2 | 3.2 | 3   | 3   | 3   | 3   |  2.9 |  2.9 |  3   |  3   |  2.9 |  2.9 |  2.9 |  2.9 |  2.9 |  2.9 |  3.2 | 11.2 |  4.6 |  3.5 |
| EUR_GBP | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.4 | 1.4 | 1.4 | 1.4 |  1.4 |  1.4 |  1.4 |  1.4 |  1.4 |  1.4 |  1.4 |  1.4 |  1.4 |  1.4 |  1.5 |  4.2 |  2.1 |  1.6 |

#### 90th percentile spread by UTC hour (pips)

|         |   0 |   1 |   2 |   3 |   4 |   5 |   6 |   7 |   8 |   9 |   10 |   11 |   12 |   13 |   14 |   15 |   16 |   17 |   18 |   19 |   20 |   21 |   22 |   23 |
|:--------|----:|----:|----:|----:|----:|----:|----:|----:|----:|----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| EUR_USD | 1.7 | 1.7 | 1.7 | 1.7 | 1.7 | 1.7 | 1.7 | 1.7 | 1.7 | 1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  1.8 |  6.2 |  4.4 |  1.8 |
| USD_JPY | 2   | 2   | 2   | 2   | 1.9 | 1.9 | 1.9 | 1.9 | 1.9 | 1.9 |  1.9 |  1.9 |  1.9 |  1.9 |  1.9 |  1.9 |  1.8 |  1.9 |  1.9 |  1.9 |  2.2 |  9.6 |  6.2 |  2.2 |
| GBP_USD | 2.3 | 2.3 | 2.2 | 2.2 | 2.2 | 2.2 | 2.2 | 2.1 | 2.1 | 2.1 |  2.1 |  2   |  2.1 |  2.1 |  2   |  2   |  2   |  2   |  2.1 |  2.1 |  2.3 | 12.9 |  8.9 |  2.7 |
| AUD_USD | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 |  1.5 |  1.4 |  1.5 |  1.5 |  1.5 |  1.4 |  1.5 |  1.5 |  1.5 |  1.5 |  1.6 |  7   |  4.1 |  1.6 |
| USD_CAD | 2.2 | 2.2 | 2.2 | 2.2 | 2.2 | 2.2 | 2.1 | 2.1 | 2.1 | 2   |  2   |  2   |  2   |  2   |  2   |  2   |  2   |  2   |  2   |  2   |  2.3 |  9.6 |  6.7 |  2.5 |
| USD_CHF | 1.9 | 1.9 | 1.9 | 1.9 | 1.9 | 1.9 | 1.8 | 1.8 | 1.8 | 1.8 |  1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  1.7 |  2   | 15   | 11.1 |  2.3 |
| NZD_USD | 1.9 | 1.9 | 1.9 | 1.9 | 1.9 | 1.9 | 1.8 | 1.8 | 1.8 | 1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.8 |  1.7 |  1.8 |  1.8 |  1.8 |  1.9 |  2   |  9.8 |  5.6 |  2.1 |
| EUR_JPY | 2.9 | 2.9 | 2.9 | 2.8 | 2.8 | 2.8 | 2.8 | 2.8 | 2.8 | 2.8 |  2.8 |  2.8 |  2.8 |  2.8 |  2.8 |  2.8 |  2.8 |  2.8 |  2.8 |  2.8 |  3.2 | 15   | 12   |  3.2 |
| GBP_JPY | 4   | 4   | 3.9 | 3.9 | 3.9 | 3.9 | 3.8 | 3.7 | 3.7 | 3.6 |  3.6 |  3.6 |  3.7 |  3.7 |  3.6 |  3.6 |  3.6 |  3.6 |  3.6 |  3.6 |  4.2 | 24.6 | 15.3 |  4.6 |
| EUR_GBP | 1.8 | 1.8 | 1.8 | 1.7 | 1.7 | 1.7 | 1.7 | 1.6 | 1.6 | 1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.6 |  1.9 | 10.6 |  7.8 |  2.2 |

#### median spread by year (pips)

|         |   2021 |   2022 |   2023 |   2024 |   2025 |   2026 |
|:--------|-------:|-------:|-------:|-------:|-------:|-------:|
| EUR_USD |    1.3 |    1.5 |    1.5 |    1.5 |    1.6 |    1.6 |
| USD_JPY |    1.3 |    1.7 |    1.7 |    1.7 |    1.7 |    1.6 |
| GBP_USD |    1.7 |    2   |    1.8 |    1.8 |    1.9 |    1.9 |
| AUD_USD |    1.4 |    1.4 |    1.3 |    1.3 |    1.3 |    1.3 |
| USD_CAD |    1.9 |    2   |    1.9 |    1.8 |    1.9 |    1.8 |
| USD_CHF |    1.5 |    1.7 |    1.6 |    1.5 |    1.5 |    1.5 |
| NZD_USD |    1.6 |    1.8 |    1.5 |    1.4 |    1.5 |    1.5 |
| EUR_JPY |    1.7 |    1.9 |    1.9 |    2.1 |    2.6 |    2.8 |
| GBP_JPY |    2.4 |    3.1 |    3   |    3.1 |    3.4 |    3.5 |
| EUR_GBP |    1.5 |    1.6 |    1.4 |    1.3 |    1.4 |    1.4 |

#### p90 spread by year (pips)

|         |   2021 |   2022 |   2023 |   2024 |   2025 |   2026 |
|:--------|-------:|-------:|-------:|-------:|-------:|-------:|
| EUR_USD |    1.6 |    1.8 |    1.7 |    1.7 |    1.8 |    1.7 |
| USD_JPY |    1.5 |    2.2 |    2.1 |    2.1 |    2   |    1.9 |
| GBP_USD |    2.1 |    2.6 |    2.3 |    2.1 |    2.2 |    2.2 |
| AUD_USD |    1.5 |    1.7 |    1.5 |    1.4 |    1.5 |    1.5 |
| USD_CAD |    2.3 |    2.4 |    2.2 |    2   |    2.2 |    2.1 |
| USD_CHF |    1.8 |    2.2 |    2   |    1.7 |    1.8 |    1.7 |
| NZD_USD |    1.9 |    2.1 |    1.9 |    1.7 |    1.7 |    1.7 |
| EUR_JPY |    2   |    2.5 |    2.5 |    2.7 |    3.1 |    3.2 |
| GBP_JPY |    2.9 |    4.4 |    3.9 |    3.9 |    4.1 |    4.1 |
| EUR_GBP |    1.8 |    2.1 |    1.9 |    1.5 |    1.6 |    1.6 |

Spreads did not fall over time. EUR_JPY and GBP_JPY got wider (EUR_JPY 1.7 in 2021 to 2.8 in 2026, GBP_JPY 2.4 to 3.5). Full tables (mean too) are in `lab/atlas/out/by_year.csv` and `by_hour_utc.csv`.

### Minute profiles around the trade windows

Every minute is in `lab/atlas/out/profile_*.csv` (median, mean, p90 per pair). Compact versions (every 5th minute, median):

#### Minute profile tokyo_0030_0135_utc, median (every 5th minute; all minutes in out/profile_tokyo_0030_0135_utc.csv)

|         |   00:30 |   00:35 |   00:40 |   00:45 |   00:50 |   00:55 |   01:00 |   01:05 |   01:10 |   01:15 |   01:20 |   01:25 |   01:30 |   01:35 |
|:--------|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|
| EUR_USD |     1.6 |     1.6 |     1.6 |     1.5 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.5 |     1.5 |     1.6 |     1.5 |
| USD_JPY |     1.7 |     1.7 |     1.7 |     1.7 |     1.7 |     1.6 |     1.7 |     1.7 |     1.7 |     1.7 |     1.7 |     1.7 |     1.7 |     1.7 |
| GBP_USD |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |
| AUD_USD |     1.4 |     1.3 |     1.3 |     1.3 |     1.3 |     1.4 |     1.4 |     1.4 |     1.3 |     1.4 |     1.4 |     1.3 |     1.4 |     1.3 |
| USD_CAD |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |
| USD_CHF |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |
| NZD_USD |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |
| EUR_JPY |     2.2 |     2.1 |     2.1 |     2.1 |     2.2 |     2.2 |     2.1 |     2.1 |     2.2 |     2.2 |     2.1 |     2.1 |     2.2 |     2.1 |
| GBP_JPY |     3.3 |     3.3 |     3.3 |     3.3 |     3.3 |     3.2 |     3.3 |     3.3 |     3.3 |     3.3 |     3.3 |     3.3 |     3.3 |     3.3 |
| EUR_GBP |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |

#### Minute profile london_0700_0800, median (every 5th minute; all minutes in out/profile_london_0700_0800.csv)

|         |   07:00 |   07:05 |   07:10 |   07:15 |   07:20 |   07:25 |   07:30 |   07:35 |   07:40 |   07:45 |   07:50 |   07:55 |   08:00 |
|:--------|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|
| EUR_USD |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |    1.5  |     1.5 |    1.5  |     1.5 |     1.5 |     1.5 |
| USD_JPY |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |    1.6  |     1.6 |    1.6  |     1.6 |     1.6 |     1.6 |
| GBP_USD |     1.9 |     1.9 |     1.9 |     1.9 |     1.8 |     1.8 |     1.8 |    1.8  |     1.8 |    1.8  |     1.8 |     1.8 |     1.8 |
| AUD_USD |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |    1.3  |     1.3 |    1.3  |     1.3 |     1.3 |     1.3 |
| USD_CAD |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |    1.85 |     1.9 |    1.8  |     1.8 |     1.9 |     1.8 |
| USD_CHF |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |    1.6  |     1.6 |    1.55 |     1.5 |     1.5 |     1.5 |
| NZD_USD |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |    1.5  |     1.5 |    1.5  |     1.5 |     1.5 |     1.5 |
| EUR_JPY |     2.2 |     2.1 |     2.1 |     2.1 |     2.1 |     2.1 |     2.1 |    2    |     2   |    2    |     2   |     2   |     2.1 |
| GBP_JPY |     3.1 |     3   |     3   |     3   |     3   |     3   |     3   |    3    |     3   |    3    |     3   |     3   |     3   |
| EUR_GBP |     1.5 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |    1.4  |     1.4 |    1.4  |     1.4 |     1.4 |     1.4 |

#### Minute profile london_1200_1300, median (every 5th minute; all minutes in out/profile_london_1200_1300.csv)

|         |   12:00 |   12:05 |   12:10 |   12:15 |   12:20 |   12:25 |   12:30 |   12:35 |   12:40 |   12:45 |   12:50 |   12:55 |   13:00 |
|:--------|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|
| EUR_USD |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |
| USD_JPY |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |
| GBP_USD |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |
| AUD_USD |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.2 |
| USD_CAD |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |
| USD_CHF |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |
| NZD_USD |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |
| EUR_JPY |     2   |     2   |     2   |     2   |     2   |     2   |     2   |     2   |     2   |     2   |     2   |     2   |     2   |
| GBP_JPY |     2.9 |     2.9 |     2.9 |     2.9 |     2.9 |     2.9 |     3   |     2.9 |     2.9 |     2.9 |     2.9 |     2.9 |     2.9 |
| EUR_GBP |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |

#### Minute profile london_1530_1630_fix, median (every 5th minute; all minutes in out/profile_london_1530_1630_fix.csv)

|         |   15:30 |   15:35 |   15:40 |   15:45 |   15:50 |   15:55 |   16:00 |   16:05 |   16:10 |   16:15 |   16:20 |   16:25 |   16:30 |
|:--------|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|
| EUR_USD |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.4 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |
| USD_JPY |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.5 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |
| GBP_USD |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.7 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |
| AUD_USD |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.2 |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |     1.3 |
| USD_CAD |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.7 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |     1.8 |
| USD_CHF |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.4 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |
| NZD_USD |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.4 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |     1.5 |
| EUR_JPY |     2   |     2   |     1.9 |     2   |     2   |     2   |     1.9 |     2   |     1.9 |     1.9 |     1.9 |     1.9 |     1.9 |
| GBP_JPY |     2.9 |     2.9 |     2.9 |     2.9 |     2.9 |     2.9 |     2.7 |     2.9 |     2.9 |     2.9 |     2.9 |     2.9 |     2.9 |
| EUR_GBP |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |     1.3 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |

At the 16:00 London fix the median spread is about 0.1 pip **tighter** than the surrounding minutes, not wider. London windows are in London local time (DST handled).

#### Minute profile rollover_ny_1630_1730, median (every 5th minute; all minutes in out/profile_rollover_ny_1630_1730.csv)

|         |   16:30 |   16:35 |   16:40 |   16:45 |   16:50 |   16:55 |   17:00 |   17:05 |   17:10 |   17:15 |   17:20 |   17:25 |   17:30 |
|:--------|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|
| EUR_USD |     1.6 |     1.6 |     1.6 |     1.6 |     1.6 |    1.7  |     8.8 |     4.9 |     4.4 |    4.2  |     4   |     3.8 |     3.6 |
| USD_JPY |     1.7 |     1.8 |     1.8 |     1.8 |     1.8 |    2.15 |    10   |     8   |     7.1 |    6.4  |     6.1 |     5.6 |     5.1 |
| GBP_USD |     1.9 |     1.9 |     1.9 |     1.9 |     2   |    2.3  |    15   |    10.5 |     9.1 |    8.6  |     8.2 |     7.9 |     7   |
| AUD_USD |     1.4 |     1.4 |     1.4 |     1.4 |     1.4 |    1.6  |     8.4 |     5.6 |     4.7 |    4.5  |     4.1 |     3.8 |     3.5 |
| USD_CAD |     1.9 |     1.9 |     1.9 |     2   |     2   |    2.3  |    10   |     7.6 |     7.1 |    6.5  |     6   |     5.7 |     5.1 |
| USD_CHF |     1.6 |     1.6 |     1.6 |     1.6 |     1.7 |    1.9  |    15   |    13.4 |    11.3 |   10.9  |     9.8 |     9.5 |    10   |
| NZD_USD |     1.6 |     1.6 |     1.6 |     1.6 |     1.7 |    1.9  |    14   |     7.8 |     6.5 |    5.9  |     5.2 |     5.1 |     4.7 |
| EUR_JPY |     2.2 |     2.3 |     2.3 |     2.3 |     2.6 |    3.3  |    15   |    15   |    13.8 |   12.15 |    11.4 |    10.8 |    10   |
| GBP_JPY |     3.3 |     3.3 |     3.4 |     3.5 |     3.7 |    4.5  |    15   |    16.3 |    16.1 |   15    |    15   |    15   |    15   |
| EUR_GBP |     1.5 |     1.5 |     1.5 |     1.6 |     1.7 |    2.2  |    15   |    10.5 |     8.3 |    7.7  |     7.1 |     6.8 |     6.1 |

The rollover window is a no-trade zone: the median spread goes from 1.7 to 8.8 pips (EUR_USD) at 17:00 ET and is still 3.6 at 17:30. The 21:00 to 23:00 UTC version (`profile_rollover_2100_2300_utc.csv`) shows the same thing blurred by DST.

## 4. S5 spread at the Tokyo fix, USD_JPY, gotobi (signal) days 2021 to Nov 2026

USD_JPY S5 open spread (pips) on signal days 2021-2026

|                   |   median |   mean |   p90 |      n |
|:------------------|---------:|-------:|------:|-------:|
| 00:50-00:54       |      1.7 |   1.69 |   2   |  22889 |
| 00:55:00-00:55:04 |      1.7 |   1.74 |   2.1 |    393 |
| 00:55:05-00:55:14 |      1.7 |   1.74 |   2.1 |    778 |
| 00:55:15-00:55:29 |      1.7 |   1.67 |   2   |   1162 |
| 00:55:30-00:55:59 |      1.6 |   1.67 |   2   |   2295 |
| 00:56             |      1.6 |   1.65 |   2   |   4543 |
| 00:57-00:59       |      1.7 |   1.66 |   2   |  13372 |
| 01:00-01:29       |      1.7 |   1.69 |   2   | 131178 |
| 01:30:00-01:30:04 |      1.7 |   1.67 |   2   |    383 |
| 01:30:05-01:30:59 |      1.7 |   1.68 |   2   |   4054 |
| 01:31-01:39       |      1.7 |   1.67 |   2   |  46887 |

Median spread 00:55:00-00:55:04 by year: {2021: 1.5, 2022: 2.0, 2023: 1.7, 2024: 1.7, 2025: 1.7, 2026: 1.7}


Flat at 1.7 pips from 00:50 to 01:40 UTC (p90 2.0). By year at 00:55: 2021 1.5, 2022 2.0, 2023 to 2026 1.7.

## 5. Rescore of the two original legs with OANDA's own bid and ask

Method (`lab/atlas/rescore.py`): trade days are the rerun's signal days (the author's own signal test, 2021-01-01 to 2026-11-13, `rerun/` untouched, `repo/` untouched). A short sells at the **bid** and buys back at the **ask** of OANDA's S5 candle opened at clock time plus the delay (first candle at or after the target, within 90 s). Entry and exit are both delayed by the same amount, as in `RERUN.md`. Spread cost is whatever the candle spread was at those two moments (about 1.7 pips yen, 1.45 euro round trip), no flat assumption. "Q + 0.2" adds 0.2 pip slippage per round trip. The author's safety switch is applied with its paper record charged at the realised cost. 90% interval is a bootstrap of the mean. The 1 min row uses M1 candles. The go rules are the 12 rules of `RERUN.md`, unchanged (break-even is the cost at which the mean net edge hits zero with the switch states held; base cost is the mean realised cost incl. 0.2 slip; portfolio rules use both legs at the same delay, 0.3 lot, 5,000-draw weekly block bootstrap).

#### yen_short: net pips per trade [90% CI], OOS 2021-01 to 2026-11-13, safety switch ON

| Fill delay | trades | spread cost (pips, half-spreads in+out) | Q: quotes, no slippage | Q + 0.2 slip | R: + live-vs-Nov-candle gap + 0.2 slip |
|---|---|---|---|---|---|
| 0 s | 393 | 1.70 | +2.41 [+1.21, +3.60] n=393 | +2.21 [+1.02, +3.38] n=393 | +2.31 [+1.08, +3.49] n=393 |
| 5 s | 392 | 1.71 | +1.70 [+0.52, +2.87] n=392 | +1.50 [+0.34, +2.70] n=392 | +1.60 [+0.44, +2.77] n=392 |
| 15 s | 392 | 1.67 | +1.40 [+0.21, +2.57] n=392 | +1.20 [+0.08, +2.37] n=392 | +1.30 [+0.18, +2.49] n=392 |
| 30 s | 392 | 1.67 | +0.86 [-0.27, +2.01] n=392 | +0.66 [-0.53, +1.83] n=392 | +0.76 [-0.39, +1.89] n=392 |
| 60 s | 392 | 1.66 | +0.52 [-0.58, +1.63] n=392 | +0.32 [-0.81, +1.45] n=392 | +0.42 [-0.65, +1.58] n=392 |
| 1 min (M1) | 393 | 1.66 | +0.51 [-0.63, +1.63] n=393 | +0.31 [-0.81, +1.43] n=393 | +0.41 [-0.67, +1.55] n=393 |

#### euro_short: net pips per trade [90% CI], OOS 2021-01 to 2026-11-13, safety switch ON

| Fill delay | trades | spread cost (pips, half-spreads in+out) | Q: quotes, no slippage | Q + 0.2 slip | R: + live-vs-Nov-candle gap + 0.2 slip |
|---|---|---|---|---|---|
| 0 s | 907 | 1.46 | +0.96 [-0.27, +2.20] n=907 | +0.76 [-0.50, +1.98] n=907 | +0.89 [-0.30, +2.14] n=926 |
| 5 s | 907 | 1.47 | +0.62 [-0.63, +1.82] n=907 | +0.42 [-0.83, +1.62] n=907 | +0.55 [-0.68, +1.79] n=926 |
| 15 s | 907 | 1.45 | +0.65 [-0.59, +1.89] n=907 | +0.45 [-0.80, +1.71] n=907 | +0.52 [-0.68, +1.71] n=928 |
| 30 s | 907 | 1.44 | +0.62 [-0.63, +1.84] n=907 | +0.42 [-0.82, +1.66] n=907 | +0.45 [-0.76, +1.65] n=931 |
| 60 s | 907 | 1.45 | +0.44 [-0.80, +1.69] n=907 | +0.24 [-1.02, +1.48] n=907 | +0.27 [-0.95, +1.48] n=930 |
| 1 min (M1) | 907 | 1.45 | +0.44 [-0.76, +1.69] n=907 | +0.24 [-0.99, +1.48] n=907 | +0.27 [-0.98, +1.48] n=930 |

#### yen_short by period, Q + 0.2 slip (OANDA candle quotes): net pips per trade (n)

| Period | 0 s | 5 s | 15 s | 30 s | 60 s | 1 min (M1) |
|---|---|---|---|---|---|---|
| 2021 | -0.14 (71) | -0.66 (70) | -0.45 (70) | -0.58 (70) | -0.47 (70) | -0.53 (71) |
| 2022 | +5.01 (71) | +4.21 (71) | +4.21 (71) | +3.73 (71) | +3.62 (71) | +3.62 (71) |
| 2023 | +2.79 (50) | +1.65 (50) | +1.27 (50) | +0.33 (50) | -0.34 (50) | -0.34 (50) |
| 2024 | +3.36 (70) | +2.31 (70) | +1.55 (70) | +0.91 (70) | +0.34 (70) | +0.34 (70) |
| 2025 | +2.71 (70) | +2.21 (70) | +1.74 (70) | +1.07 (70) | +0.60 (70) | +0.60 (70) |
| 2026 | -0.71 (61) | -1.02 (61) | -1.49 (61) | -1.96 (61) | -2.43 (61) | -2.43 (61) |
| OOS 2021-2026 | +2.21 (393) | +1.50 (392) | +1.20 (392) | +0.66 (392) | +0.32 (392) | +0.31 (393) |
| OOS excl. 2022 | +1.59 (322) | +0.90 (321) | +0.53 (321) | -0.02 (321) | -0.41 (321) | -0.42 (322) |
| 2023 onward | +2.08 (251) | +1.34 (251) | +0.81 (251) | +0.14 (251) | -0.39 (251) | -0.39 (251) |

#### euro_short by period, Q + 0.2 slip (OANDA candle quotes): net pips per trade (n)

| Period | 0 s | 5 s | 15 s | 30 s | 60 s | 1 min (M1) |
|---|---|---|---|---|---|---|
| 2021 | +1.01 (259) | +0.75 (259) | +0.79 (259) | +0.76 (259) | +0.65 (259) | +0.65 (259) |
| 2022 | +3.10 (258) | +2.64 (258) | +2.69 (258) | +2.81 (258) | +2.61 (258) | +2.61 (258) |
| 2023 | -0.77 (251) | -1.14 (251) | -1.11 (251) | -1.22 (251) | -1.43 (251) | -1.43 (251) |
| 2024 | -1.31 (139) | -1.51 (139) | -1.53 (139) | -1.65 (139) | -1.89 (139) | -1.89 (139) |
| 2025 | n/a | n/a | n/a | n/a | n/a | n/a |
| 2026 | n/a | n/a | n/a | n/a | n/a | n/a |
| OOS 2021-2026 | +0.76 (907) | +0.42 (907) | +0.45 (907) | +0.42 (907) | +0.24 (907) | +0.24 (907) |
| OOS excl. 2022 | -0.17 (649) | -0.46 (649) | -0.44 (649) | -0.52 (649) | -0.70 (649) | -0.70 (649) |
| 2023 onward | -0.96 (390) | -1.27 (390) | -1.26 (390) | -1.37 (390) | -1.60 (390) | -1.60 (390) |

Euro 2025 and 2026 are empty because the safety switch, charged at the real 1.65 pip cost, turns the leg off for all of those two years (the RERUN assumed 1.2 and kept it on for 127 trades). n=907 euro trades instead of 1,025 for the same reason.

### Go rules (PASS / FAIL, value in brackets)

#### Go rules, yen_short, Q + 0.2 slip (OANDA candle quotes) (value; PASS/FAIL)

| Rule | 0 s | 5 s | 15 s | 30 s | 60 s |
|---|---|---|---|---|---|
| (1) edge >= 0.8 pip | PASS (+2.21) | PASS (+1.50) | PASS (+1.20) | FAIL (+0.66) | FAIL (+0.32) |
| (2a) > 0 excl. 2022 | PASS (+1.59) | PASS (+0.90) | PASS (+0.53) | FAIL (-0.02) | FAIL (-0.41) |
| (2b) > 0 from 2023 | PASS (+2.08) | PASS (+1.34) | PASS (+0.81) | PASS (+0.14) | FAIL (-0.39) |
| (3) CI90 lower > 0 | PASS (+0.99) | PASS (+0.33) | PASS (+0.04) | FAIL (-0.45) | FAIL (-0.77) |
| (4) break-even >= 1.5x cost | PASS (4.11 vs 1.90 (2.2x)) | PASS (3.42 vs 1.91 (1.8x)) | PASS (3.08 vs 1.87 (1.6x)) | FAIL (2.53 vs 1.87 (1.4x)) | FAIL (2.18 vs 1.86 (1.2x)) |
| portfolio max DD < $1,500 @0.3 lot | FAIL ($2,135) | FAIL ($2,607) | FAIL ($2,712) | FAIL ($2,860) | FAIL ($3,156) |
| portfolio P(losing year) < 30% | PASS (22%) | FAIL (32%) | FAIL (33%) | FAIL (37%) | FAIL (42%) |
| **leg verdict (rules 1-4)** | **GO** | **GO** | **GO** | **NO-GO** | **NO-GO** |

#### Go rules, euro_short, Q + 0.2 slip (OANDA candle quotes) (value; PASS/FAIL)

| Rule | 0 s | 5 s | 15 s | 30 s | 60 s |
|---|---|---|---|---|---|
| (1) edge >= 0.8 pip | FAIL (+0.76) | FAIL (+0.42) | FAIL (+0.45) | FAIL (+0.42) | FAIL (+0.24) |
| (2a) > 0 excl. 2022 | FAIL (-0.17) | FAIL (-0.46) | FAIL (-0.44) | FAIL (-0.52) | FAIL (-0.70) |
| (2b) > 0 from 2023 | FAIL (-0.96) | FAIL (-1.27) | FAIL (-1.26) | FAIL (-1.37) | FAIL (-1.60) |
| (3) CI90 lower > 0 | FAIL (-0.48) | FAIL (-0.82) | FAIL (-0.74) | FAIL (-0.77) | FAIL (-1.01) |
| (4) break-even >= 1.5x cost | FAIL (2.42 vs 1.66 (1.5x)) | FAIL (2.09 vs 1.67 (1.3x)) | FAIL (2.10 vs 1.65 (1.3x)) | FAIL (2.06 vs 1.64 (1.3x)) | FAIL (1.89 vs 1.65 (1.1x)) |
| portfolio max DD < $1,500 @0.3 lot | FAIL ($2,135) | FAIL ($2,607) | FAIL ($2,712) | FAIL ($2,860) | FAIL ($3,156) |
| portfolio P(losing year) < 30% | PASS (22%) | FAIL (32%) | FAIL (33%) | FAIL (37%) | FAIL (42%) |
| **leg verdict (rules 1-4)** | **NO-GO** | **NO-GO** | **NO-GO** | **NO-GO** | **NO-GO** |

The family "R" in `out/rescore.md` adds (live now minus Nov-2026 candle spread) to the cost; that gap is -0.1 (USD_JPY) and -0.2 (EUR_USD), so R is Q slightly better and changes no verdict except that euro passes rules 1 and 4 (not 2a, 2b, 3) at 0 s.

Portfolio rules at 0.3 lot (both legs): max drawdown fails at every delay ($2,135 at 0 s up to $3,156 at 60 s against the $1,500 limit). Losing-year probability passes only at 0 s (22%).

## 6. Answer

**What does it really cost to trade at OANDA at these times, and does the original strategy survive?** On the candle history that matches OANDA's retail quotes (to 2026-12-04), a EUR_USD round trip costs about **1.5 pips** of spread at 09:00 and 13:00 London and USD_JPY about **1.7 pips** at the Tokyo fix, flat all day with no extra widening at the fix or the 16:00 London fix, and **8 to 15 pips** in the 17:00 ET rollover (never trade through it). That is more than the 1.0 and 1.5 pips the RERUN assumed for the base case, and far more than the author's 0.45. With those real quotes: the **euro short fails** every leg rule at every fill speed, from exact-clock fills (+0.76 pip, negative after 2022) to a minute late (+0.24), and its only profitable year range is 2021 to 2022. The **yen short passes all four leg rules only if you are filled within about 15 seconds of 00:55:00 Tokyo** (+2.21 pips at 0 s, +1.50 at 5 s, +1.20 at 15 s, CI above zero at all three, break-even above 1.5x cost); at 30 s it fails (+0.66), at one minute it is +0.31 with an interval spanning zero, and 2026 was negative at every speed (about -0.7 at 0 s). Both candidate edges are also concentrated in 2022 (yen +5.0, euro +3.1 at 0 s) and the portfolio fails the drawdown rule ($2,135 at 0.3 lot against $1,500) at every speed, so the strategy as a whole is NO-GO. Whether a bot can get a fill within 15 s of the fix, and at what price, is not something these candles show: S5 candle opens are the first quote of each 5-second bucket, so the 0 s row is optimistic by up to 5 s, and OANDA's own execution latency and slippage on market orders were not measured (no orders may be placed from here).

## 7. What I could not do

- No live spread sample outside 11:47 to 12:23 UTC (Friday London morning): none for the Tokyo fix, the London close, or the rollover. A Monday-night sample at 00:55 UTC would test the 1.7 pip Tokyo figure against live quotes.
- Candle spread after 2026-12-04 is not usable, so no recent-weeks check of "what it costs now" except the live midday sample.
- Stops are not modelled (1 stop in the whole sample); the safety switch is held at the realised cost, not re-optimised, and not shown with it off.
- No test of real execution (latency, slippage, requotes, order rejection); that needs demo orders, which were off limits.
- Pre-2021 history exists at OANDA (to 2002) but I did not analyse it.
