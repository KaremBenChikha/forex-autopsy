# AI trading contest: is Claude's forex strategy real?

Audit of https://github.com/Revelio-Trading/ai-trading-contest, commit `bdf40d952466ffe3e8c5e3dfae5415b045bd054f`
(3 commits, latest "Add win rate and streaks to the results"). Done, 2026-12-17. Research only: no broker,
no keys, no orders.

## Verdict

- **Reproduces: yes.** With independently rebuilt price data, the author's unmodified judge gives +37.1% a year,
  21.5% max drawdown, Calmar 1.72 on the unseen years (claimed +34.7%, 22.7%, 1.53). Win rate, streaks, best and worst
  year match to the decimal. No look-ahead found. The result is authentic, not fabricated.
- **Realistic: partly.** The edge is real and survived 6 years out of sample on two of its three trades. But the
  headline is built on 6.5x to 17x leverage, near-zero trading costs, one exceptional year (2022: +144%), and fills
  at the exact second of the Tokyo fix. At retail costs and a sane size it is a +10% to +15% a year strategy with
  25% to 35% drawdowns, and recent years are weaker than the average.

## 1. Repo map

| File | What it is |
| --- | --- |
| `judge.py` (1,095 lines) | Bar-by-bar backtester used for all four entries. numpy and pandas only. |
| `strategies/claude.py` | Claude: 3 clock trades on USDJPY and EURUSD, 5-minute bars. **The winner.** |
| `strategies/grok.py` | QQQ above 50/150/200-day averages, daily. |
| `strategies/gemini.py` | Buy-the-dip S&P 500 and Nikkei, buy-strength gold, daily. |
| `strategies/chatgpt.py` | Opening-range breakout S&P 500 and DAX, 5-minute. |
| `data/markets.csv` | Costs per market. **No price data ships with the repo** (README says so). |
| `README.md`, `RESULTS.md` | Claims (below). |

Safety review: no network calls, no shell-outs, no credential or env access, no obfuscated or downloaded payloads, no
install hooks (no setup.py or requirements file). The only dynamic code is `importlib` loading the strategy file the
user names (`judge.py:758`), and writes go to `results/` and `judge_log.csv` in the working directory. Safe to run.

## 2. The strategy in plain words

Three intraday trades, no indicators, nothing held overnight (`strategies/claude.py:76-80`):

| Trade | Pair | When (local clock) | Days | Stop | Size at SIZE_TIMES 2.26 |
| --- | --- | --- | --- | --- | --- |
| yen_buy | buy USDJPY | 9:30 to 9:55 Tokyo | "gotobi" days: 5th, 10th, 15th, 20th, 25th, 30th (Friday before if weekend) | 0.5% | 17.2x the account |
| yen_short | short USDJPY | 9:55 to 10:30 Tokyo | same gotobi days | 0.5% | 7.2x |
| euro_short | short EURUSD | 9:00 to 13:00 London | every weekday | 1.0% | 6.5x |

- Idea: Japanese importers buy dollars before the 9:55 Tokyo fix on settlement days (dollar up, then back down after);
  the euro tends to soften during European office hours. Both are effects described in published research before
  2020, not a pattern invented from nothing.
- Entry and exit are market orders at the open of the 5-minute bar at the clock time. Stop measured from the last close.
- Safety switch: each trade is skipped while the sum of its last 140 (yen) or 500 (euro) paper results is not
  positive (`claude.py:300-303`).
- Size: `size weight x 629 x SIZE_TIMES x 10 / daily-move-bp` percent of equity (`claude.py:84-89`, `:306`).
  `SIZE_TIMES = 2.26` was chosen by the author so the training drawdown equals the S&P 500's (34%). Claude's own
  choice was 1.0.

## 3. How I reproduced it

- The price data is not in the repo. The author used Dukascopy 1-minute bid bars. Dukascopy's public feed throttled me
  to about 15 s a file (9,000 files, about 40 h), so I used HistData.com's free 1-minute bid bars (60 yearly/monthly
  zips): `audit/download_histdata.py`, built into the judge's format by `audit/build_data.py` (5-minute bars,
  weekend bars removed, `fx_daily.csv` at 17:00 New York). Folder: `data_histdata/`.
- Cross-check against Dukascopy on the days I could fetch (`audit/compare_sources.py`): **2019 and 2021 bars are
  identical to Dukascopy** (0.00 pip difference on every bar, correlation 1.000), so the unseen years use the author's
  feed. 2012 to 2018 differ by 0.1 to 0.4 pip (a different underlying feed). My first fx rate (2012-01-02, 1.29338)
  matches the author's README sample (1.29335).
- **Trap found and fixed:** HistData documents its clock as "EST without daylight saving", but it moves with summer
  time (US rule to 2018, EU rule from 2019; `audit/histdata_clock.py`). Taking the docs at face value shifts every
  summer bar by one hour. Each week is now anchored to the feed's Sunday 17:00 New York open, verified bar-identical to
  Dukascopy on the spot days. (With the wrong clock the unseen result was -4.0% a year: see finding 6.)
- Environment: Python 3.12.3, numpy 2.3.5, pandas 2.2.3 (README: tested with 3.13, numpy 2.3, pandas 2.2).
  The judge and strategy ran unmodified from `repo/`; every variant uses a wrapper file in `audit/scenarios/` that
  imports the original and changes constants, so the clone stays untouched.
- Data ends 2026-11-13 (HistData has not published later November yet); the author's run ends 2026-11-27.

## 4. Claimed vs reproduced

Unseen years, 2021-01-01 onward, $10,000 start, author's costs, `SIZE_TIMES = 2.26` (`results/unseen/`):

| Metric | Claimed | Reproduced | Note |
| --- | --- | --- | --- |
| Ending value | $57,981 (to Nov 27) | $63,577 (to Nov 13) | |
| Return a year | +34.7% | +37.1% | |
| Max drawdown | 22.7% | 21.5% | |
| Calmar | 1.53 | 1.72 | |
| Trades | 2,039 | 2,011 | 2 weeks shorter, 2023 data gaps |
| Win rate | 55.1% | 55.3% | |
| Longest win / loss streak | 10 / 8 | 10 / 8 | exact |
| Best year | +143.3% (2022) | +144.2% (2022) | |
| Worst year | +10.9% (2026) | +10.9% (2026) | exact |
| Sharpe (monthly) | 1.43 | 1.50 | |
| Volatility a year | 22.8% | 22.7% | |
| Months with a gain | 69% | 68% | |
| Best / worst month | +22.2% / -9.1% | +22.2% / -9.6% | |
| Max drawdown dates | May 2023 to Aug 2024 | Mar 2023 to Jul 2023 | 2023 is where my data has gaps |
| Longest below a high | 586 days | 640 days | |
| `SIZE_TIMES = 1.0` | +14.7%, DD 10.3%, Calmar 1.43 | +15.6%, DD 10.0%, Calmar 1.57 | `results/variants/` |
| 2x commission ($7/lot) | +24.0%, DD 29.7%, Calmar 0.81 | +23.8%, DD 24.8%, Calmar 0.96 | `results/costs_unseen/` |

Training years 2012 to 2020 (`results/train/`): claimed $633,789, +58.8%, DD 34.0%, Calmar 1.73, 3,493 trades;
reproduced $828,089, +63.4%, DD 34.1%, Calmar 1.86, 3,559 trades. Same shape; the gap fits the different pre-2019 feed.

Author's look-ahead test, `judge.py check` (`results/check/check.txt`): **PASS** (data cut at 3 dates, 7,110 orders
identical; late-start check identical).

## 5. Audit findings

**1. No look-ahead bias.** Decisions use closed bars only; orders fill at the next bar's open (`judge.py:183-188`);
the strategy's arrays hold only revealed bars (`judge.py:166-172`); paper results for the switch only use days whose
exit bar exists (`claude.py:236-242`); the stop is measured from the last closed price (`claude.py:316`). The judge's
own cut-data check passes. The daily-move numbers used for sizing (8.28, 9.89, 21.98 bp) come from 2012 to 2020,
i.e. from the training years only: fine.

**2. The edge is real out of sample, for two of three trades** (`audit/edge_scan.py`, `results/edge_scan.txt`; raw
pips before any cost):

| Trade | Train 2012-2020 | Unseen 2021-2026 | Placebo: same trade on non-gotobi days (unseen) |
| --- | --- | --- | --- |
| euro_short | +2.86 pips, t=+5.3 | **+2.21 pips, t=+4.0** | n/a (every day) |
| yen_short | +2.10, t=+5.0 | **+3.83, t=+5.3** | +0.86, t=+2.0 |
| yen_buy | +1.59, t=+4.6 | **+0.01, t=0.0 (dead)** | +1.49 |

Plain 70/30 split of the full span gives the same picture (euro +2.83 then +2.11; yen_short +2.17 then +4.20;
yen_buy +1.45 then -0.15). The yen_buy (the trade with the biggest leverage, 17x) earns nothing out of sample; the
safety switch kept it mostly off after 2022 and it still lost $5,571 net. Removing it raises the unseen result to
+40.1% a year, DD 20.7%.

**3. Costs are the knife edge** (`audit/cost_sweep.py`, `results/costs_unseen/sweep.csv`). The author's cost is
0.1 pip spread + $3.50 per lot round trip (about 0.45 pip in total), with no slippage. The judge charges the spread
once per round trip, so the "pips" below are spread plus slippage on both legs:

| Costs (round trip) | Return a year | Max DD | Calmar | Trades |
| --- | --- | --- | --- | --- |
| Author: 0.1 pip + $3.50 | +37.1% | 21.5% | 1.72 | 2,011 |
| ECN 0.1 pip + $7 | +23.8% | 24.8% | 0.96 | 1,767 |
| ECN 0.3 pip + $7 | +23.0% | 26.3% | 0.88 | 1,605 |
| ECN 0.5 pip + $7 | +19.5% | 30.0% | 0.65 | 1,424 |
| ECN 0.8 pip + $7 | +12.3% | 33.9% | 0.36 | 1,232 |
| Retail 1.0 pip, no commission | +24.2% | 25.2% | 0.96 | 1,615 |
| Retail 1.2 pip | +20.5% | 29.0% | 0.71 | 1,432 |
| Retail 1.5 pip | +13.4% | 33.0% | 0.41 | 1,232 |
| Retail 2.0 pip | +7.1% | 37.3% | 0.19 | 905 |

Average raw edge is 2 to 4 pips a trade; a retail 1.5 pip spread plus slippage eats most of it. At Claude's own size
(1.0) the numbers are: author costs +15.6% / DD 10.0%; ECN 0.5 pip + $7: +8.7% / 14.0%; retail 1.0 pip: +10.5% / 11.5%.

**4. Fill timing at the Tokyo fix matters more than the backtest shows.** The yen_short enters at the open of the
9:55 bar, the exact moment of the fix, at a quoted bid with no latency. Moving that entry 5 minutes later cuts its
unseen edge from +3.83 to +1.19 pips; 10 minutes later, +0.42 (`results/edge_scan.txt`, time-shift grid). The
euro_short is robust (+1.0 to +2.2 pips for any shift of plus or minus 10 minutes). Spreads around the fix and real
fill latency are not modelled. Stops are rare (1 stop in 2,011 unseen trades), so stop-fill optimism does not drive
the result.

**5. Leverage, concentration and one big year.**
- Leverage at entry, measured from the trade list: yen_buy 17.2x, yen_short 7.2x, euro_short 6.5x (max 7.7x).
  A full stop on the yen_buy costs about 8.6% of the account; the worst single trade was -6.5%.
- 2022 alone made +144% (euro fell, the yen fix effect was strong). Return a year excluding 2022: +21.7%;
  2023 to Nov 2026 only: **+16.6%**, with yearly results of +6.6%, +25.3%, +22.3%, +10.9%.
- Without the best 5% of trades (100 of 2,011) the account would end at 0.37x instead of 6.36x; without the best 1%,
  2.60x. Typical for a small-edge, high-turnover strategy, but it means a few missed or badly filled trades matter.
- Block bootstrap of the unseen daily returns (`audit/risk.py`, `results/risk_unseen.txt`), which assumes the edge
  stays as it was: author costs, P(max DD > 30%) 10.5%, P(> 50%) 0.1%, 95th percentile DD 33.7%. Retail 1.0 pip:
  P(> 30%) 15.6%, P(> 50%) 0.3%, P(ending below start) 0.5%. Real risk is higher: one of the three edges already
  died during the test.

**6. Extremely sensitive to the clock.** With summer bars shifted by one hour (my first run, from the HistData
documentation error) the same code on the same prices gave **-4.0% a year, 45.8% drawdown** on the unseen years.
The profit lives in specific 5-to-25-minute windows. Any timezone or DST mistake in a live setup turns it into a
loser.

**7. Overfitting check.** About 16 hand-set choices (6 clock times, the gotobi rule, 3 daily-move weights, the 0.5
weight, 2 stop sizes and a 65-minute threshold, 2 switch windows, SIZE and SIZE_TIMES) against 3,559 training trades:
low risk of curve fitting by count, and the time choices are robust to shifts except the yen_short entry. A real
train/test split exists: the models only received 2012 to 2020 prices. Caveat the README itself states: the models
were trained on text written after 2020, and the gotobi and intraday-seasonality effects were published before, so
the "unseen" test is honest for prices but not for ideas. SIZE_TIMES 2.26 was fitted on the training drawdown.

**8. Data sanity** (`audit/data_sanity.py`, `results/data_sanity.txt`). No weekend bars left, no high/low
inconsistencies. HistData has whole hours missing from February to July 2023 (708 gaps that year vs 1 to 26 in other
years), so about 20 yen_short signals were skipped in 2023 in my run. The author's Dukascopy data presumably has no
such hole; it pushes my 2023 slightly down, not up.

## 6. What it would take to trade it for real

- **Broker:** ECN or raw-spread account with low commission (at most about $7 per lot round trip) and tight USDJPY
  spreads at 00:55 UTC (Tokyo fix) and EURUSD at 9:00 London (08:00 UTC in summer, 09:00 UTC in winter). A standard "no commission" account with 1.5 pip
  spreads leaves +13% a year at 33% drawdown at full size. In Canada, a CIRO-regulated broker; check its margin on
  USDJPY, because the full-size yen_buy needs 17x.
- **Size:** at most `SIZE_TIMES = 1.0` (Claude's own choice: 10% to 14% drawdown in the tests above), and drop the
  yen_buy, which has no edge out of sample. Expect roughly +8% to +15% a year after real costs, not +35%.
- **Capital:** micro lots (0.01) make it possible from about $2,000 to $5,000 at size 1.0, but commissions have a
  minimum per lot at some brokers; $10,000 or more makes the sizing granular enough.
- **Data and automation:** no data feed beyond the broker's own quotes is needed. It must be fully automated
  (MetaTrader 5, cTrader, or a broker API on a VPS near the broker), with a clock in UTC and correct DST handling for
  London, order sent seconds before 9:55:00 Tokyo, and a log of real fill price vs the bar open to measure slippage.
- **Before money:** forward-test for at least 3 to 6 months (about 150 euro trades and 40 yen trades) and compare
  average real fill to the backtest; stop if the yen_short's real edge after costs is under about 1 pip.

## 7. Not verified

- Exact author data: I used HistData (bar-identical to Dukascopy in 2019 and 2021, 0.1 to 0.4 pip apart before 2019),
  not a full Dukascopy pull, which was throttled. Small differences remain (2023 gaps, last two weeks of Nov 2026).
- Real spreads and fill latency at the Tokyo fix: modelled only as flat extra cost and time shifts.
- The other three strategies (Grok, Gemini, ChatGPT) were not run; their data is not needed for this question.
- Python 3.12 instead of the author's 3.13 (pure numpy/pandas code; results match closely, so no sign it matters).

## Files

- Clone: `repo/` (fetched by `fetch_original.sh`, untouched).
- Data (not in this repo, see `../DATA.md`): `data_histdata/` (built), `raw/histdata/` (60 zips), `raw/dukascopy_spot/` and `raw/EURUSD/` (Dukascopy days
  used for cross-checks).
- Scripts: `audit/` (`download_histdata.py`, `build_data.py`, `compare_sources.py`, `histdata_clock.py`,
  `run_judge.sh`, `analyze_trades.py`, `edge_scan.py`, `cost_sweep.py`, `variants.py`, `risk.py`, `data_sanity.py`,
  `download_dukascopy.py` which was stopped after the throttle).
- Results (summaries only in this repo; trade lists and daily equity curves are regenerated by the scripts): `results/train/`, `results/unseen/` (author's code, unmodified), `results/check/`, `results/costs_unseen/`,
  `results/variants/`, `results/edge_scan.txt`, `results/risk_unseen.txt`, `results/data_sanity.txt`.
- The first, wrong-clock runs were discarded.
