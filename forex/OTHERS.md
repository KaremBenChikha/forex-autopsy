# The other three contest strategies (ChatGPT, Gemini, Grok): audit and realistic rerun

Same video and repo as `REPORT.md` (Revelio Trading, repo commit bdf40d9, never edited). Done 2026-12-18.
Research only: no orders, no live account; OANDA practice API read-only (candles, pricing, instrument specs), token
read in code and never printed. Scripts in `others/`, judge runs in `results/others_*/`, numbers in `others/out/`.

**None of the three is a forex strategy.** ChatGPT trades the S&P 500 and DAX index CFDs intraday, Gemini the S&P 500,
Nikkei and gold CFDs on daily bars, Grok the QQQ ETF on daily bars. So the forex spreads of `lab/atlas/ATLAS.md` do not
apply; I measured OANDA's spreads for the instruments they need with the same method (section "Method").

## Summary

Out of sample 2021-01-01 to 2026-11-27 (Claude: to 2026-11-13). "Realistic" = $10,000 account, fixed $10,000 notional a
trade (about 1x, the same scale as Claude's 0.1 lot), no compounding, fills 1 minute late on OANDA 1-minute candles,
measured OANDA spread as the round-trip cost, OANDA overnight financing. Net per trade is after all costs.

| Strategy | Claimed %/yr | Reproduced %/yr (author's judge, unmodified) | Realistic %/yr (1x) | Max DD (realistic, of $10,000) | Net per trade | Break-even cost | Verdict |
|---|---|---|---|---|---|---|---|
| Claude (EURUSD + USDJPY by the clock) | +34.7% | +37.1% (HistData) | +1.1% | $1,063 (10.6%) | +0.50 pip (about +0.5 bp) | 1.58 pip euro, 2.11 pip yen (1.3x and 1.2x the 1.2 / 1.7 cost) | **Does not survive.** Costs eat the edge; negative outside 2022 (`RERUN.md`). |
| ChatGPT (S&P 500 + DAX opening range breakout, 5 min) | +13.0% | +14.7% | +2.6% | $565 (5.7%) | +2.5 bp (S&P +1.7 pt, DAX +2.0 pt) | 4.1x the measured spread (S&P 2.4 pt vs 0.4, DAX 3.2 pt vs 1.5) | **Survives the spread, not the statistics.** Edge too small to tell from zero (90% CI -0.3 to +5.3 bp); the claimed return needs 8x to 20x leverage that OANDA Canada does not allow. |
| Gemini (buy the daily dip on S&P 500 + Nikkei, buy strength on gold) | +43.9% | +32.6% | +12.8% | $5,527 (55.3%) | +14.1 bp | 4.4x the measured spread | **Survives costs, fails on risk.** 2021-2022 lost money, 2025 alone is 74% of the profit, 55% drawdown at 1x a market, and it loses a quarter of its return on another data feed. |
| Grok (QQQ above 50/150/200-day averages, a third each) | +13.2% | +13.2% (exact) | +9.0% (+14.0% without financing) | $1,806 (18.1%) | +73.6 bp | above 20x the spread: financing is the cost that matters | **Survives costs, but it is not a trading edge.** It is a trend-filtered Nasdaq holding. It makes the Nasdaq's return with less than half the drawdown. On an OANDA CFD the financing takes about 5% a year. |

Notes on the table:
- "Reproduced" is the author's `judge.py` and strategy file, unmodified, with the author's costs and sizing (compounding,
  `SIZE_TIMES` as shipped), on OANDA bid candles (QQQ from Yahoo, like the author). The author's own Dukascopy files are
  not public. Claude's +37.1% is the audit's rerun on HistData (`RERUN.md`, baseline check).
- Realistic %/yr scales with size: at 2x notional, double both the return and the drawdown. Gemini can hold all three
  markets at once (up to 3x gross). Grok holds 1/3, 2/3 or 3/3 of $10,000.
- Break-even is the flat spread at which the strategy's total net result over the period is zero (1 minute late,
  financing on), as a multiple of the measured spread. All instruments are scaled together, and per instrument in brackets.
- Claude's realistic numbers are RERUN.md's base case (0.1 lot a leg, all-in cost 1.2 / 1.7 pips including 0.2 slippage).
  ATLAS's rescore on OANDA's own quotes gives the same picture (+0.24 / +0.31 pip a trade one minute late).

## Go rules applied (same spirit as RERUN.md, in bp instead of pips)

Base case: 1 minute late, measured flat spread, financing on, 1x notional. RERUN's rule 1 (a minimum pip edge) is
forex-specific and is replaced here by the confidence interval rule.

| Rule | ChatGPT | Gemini | Grok |
|---|---|---|---|
| 90% CI of net bp/trade above zero (trade bootstrap) | FAIL [-0.3, +5.3] | PASS [+4.7, +23.5] | PASS [+14.9, +135.7] (n=130) |
| Net edge > 0 excluding the best year | PASS +2.1 (excl. 2023) | PASS +6.8 (excl. 2025), CI [-2.8, +16.7] | PASS +62.0 (excl. 2023), CI [-1.8, +125.5] |
| Net edge > 0 from 2023 onward | PASS +2.6 | PASS +24.7 | PASS +92.9 |
| Break-even >= 1.5x measured cost | PASS 4.1x | PASS 4.4x | PASS >20x |
| Max drawdown < 15% of $10,000 at 1x | PASS 5.7% | FAIL 55.3% | FAIL 18.1% |
| Bootstrap P(losing year) < 30% (52 weekly blocks) | PASS 29.2% (borderline) | PASS 28.9% (borderline) | FAIL 33.5% |
| **Result** | **NO-GO** | **NO-GO** | **NO-GO** (as an OANDA bot) |

## ChatGPT: opening range breakout on the S&P 500 and the DAX

**What it does.** Trades US500 (S&P 500) and DE40 (DAX) on 5-minute bars, long or short, at most one trade at a time.
After the first 30 minutes (9:30 New York, 9:00 Frankfurt) it enters at the next open after the first 5-minute close
outside that range (up to 90 minutes after the open), only in the direction of the first 30 minutes and only on wide,
strong-range days. Stop on the other side of the range, exit 150 minutes after the open. Size: risk 5.1% of the account to
the stop (2.5% x `SIZE_TIMES` 2.03), up to 20x the account in notional.

**Reproduction (unmodified judge, OANDA bid data).**

| Run | End value | %/yr | Max DD | Calmar | Trades |
|---|---|---|---|---|---|
| training 2012-2020, claimed | $34,170 | +14.7% | 34.0% | 0.43 | 747 |
| training 2012-2020, reproduced | $26,541 | +11.5% | 43.7% | 0.26 | 827 |
| OOS 2021-Nov 2026, claimed | $20,619 | +13.0% | 38.8% | 0.34 | 619 |
| OOS 2021-Nov 2026, reproduced | $22,516 | +14.7% | 41.7% | 0.35 | 621 |
| OOS, author's sizing, OANDA spreads and financing | $16,864 | +9.3% | 43.5% | 0.21 | 621 |

Out of sample is close to the claim (2 trades more). Judge OOS by year (author sizing, compounding): 2021 +31.8%, 2022
+4.0%, 2023 +24.7%, 2024 +20.3%, 2025 +5.6%, 2026 +3.7%. The drawdown runs from May 2025, as in the author's RESULTS.md.

**Look-ahead.** The judge's own `check` passes (data cut at 2018-05-24, 2021-09-16 and 2025-01-10: same 2,782 orders; late
start OK). Reading the code: the opening range uses only closed bars, the entry is the next bar's open, and `start()` only
reads bars before the start day. No look-ahead found. One thing to know: the "range at least 20 spreads" filter and the
expected entry price use the author's hard-coded tiny spread (0.006% / 0.003%), not a real one. It is left as written.

**Leverage.** The author's sizing puts a median of 8.3x the account (max 20.3x) into each trade. 413 of the 621 trades
are above OANDA Canada's limit for the instrument (margin 12% on SPX500_USD = 8.3x, 18% on DE30_EUR = 5.6x).
So the claimed +13%/yr cannot be traded at OANDA as sized.

**Realistic rerun** (fills on SPX500_USD and DE30_EUR 1-minute candles):

| Fill | Cost model | Trades | Net bp/trade [90% CI] | Net pts/trade | Win | Stops | %/yr | Max DD USD (% of $10k) |
|---|---|---|---|---|---|---|---|---|
| exact minute | measured flat spread | 621 | +2.0 [-0.8, +4.8] | +1.17 | 52% | 55 | +2.1% | 651 (6.5%) |
| exact minute | candle bid/ask | 621 | +1.9 [-0.9, +4.8] | +1.04 | 52% | 55 | +2.0% | 670 (6.7%) |
| **1 min late (base)** | measured flat spread | 621 | **+2.5 [-0.3, +5.3]** | +1.85 | 52% | 55 | **+2.6%** | **565 (5.7%)** |
| 1 min late | candle bid/ask | 621 | +2.4 [-0.3, +5.2] | +1.69 | 53% | 55 | +2.6% | 585 (5.9%) |
| 5 min late | measured flat spread | 621 | +1.5 [-1.2, +4.3] | +0.66 | 52% | 56 | +1.6% | 659 (6.6%) |
| 5 min late | candle bid/ask | 621 | +1.4 [-1.3, +4.3] | +0.49 | 52% | 56 | +1.5% | 683 (6.8%) |

Financing is zero (always flat by the close). By market (base): S&P 500 332 trades, +3.9 bp (+1.69 pt), +$1,289;
DAX 289 trades, +0.9 bp (+2.03 pt), +$271. The DAX leg is close to nothing.

| Year | Trades | Net bp/trade | USD (1x) | % of $10k |
|---|---|---|---|---|
| 2021 | 101 | +3.5 | +349 | +3.5% |
| 2022 | 107 | +1.3 | +138 | +1.4% |
| 2023 | 93 | +4.9 | +456 | +4.6% |
| 2024 | 98 | +0.0 | +4 | +0.0% |
| 2025 | 124 | +2.5 | +316 | +3.2% |
| 2026 (to Nov 27) | 98 | +3.0 | +297 | +3.0% |

Break-even: 4.1x the measured spreads together; per market S&P 500 2.39 pt (6.0x the 0.40 measured) and DAX 3.19 pt
(2.1x the 1.50 measured). Cost grid (USD over the period at 1x): 0x +2,052, 1x +1,560, 2x +1,072, 3x +538, 5x -454.

**Verdict: survives the spread, but there is too little edge to trade.** OANDA's S&P 500 spread (0.4 pt, about 0.8 bp)
is small next to the edge, so cost is not the problem, and the 1-minute delay does not hurt. The edge itself is
+2.5 bp a trade, positive in 5 of 6 years but never far from zero: the 90% interval includes zero (t about 1.5). At
1x that is +2.6% a year. The video's +13% comes from 8x to 20x leverage that OANDA Canada does not offer for these
instruments, with a 40% drawdown. NO-GO.

## Gemini: buy the daily dip on the S&P 500 and the Nikkei, buy strength on gold

**What it does.** Daily bars (17:00 to 17:00 New York) on US500, JP225 and XAUUSD, long only, one trade a market. Buys
at the next daily open when the day closes in the bottom 20% of its range (gold: top 20%). Exits at the next open after a
close in the upper half (gold: lower half) or after two bars, with a stop 2.5 x the 20-day ATR below the signal close.
Size: risk 8.0% of the account to the stop (3.5% x `SIZE_TIMES` 2.29), up to 6.9x the account a trade.

**Reproduction (unmodified judge, OANDA bid data).**

| Run | End value | %/yr | Max DD | Calmar | Trades |
|---|---|---|---|---|---|
| training 2012-2020, claimed | $229,104 | +41.8% | 34.0% | 1.23 | 921 |
| training 2012-2020, reproduced | $88,845 | +27.5% | 55.4% | 0.50 | 973 |
| OOS 2021-Nov 2026, claimed | $85,956 | +43.9% | 55.9% | 0.79 | 713 |
| OOS 2021-Nov 2026, reproduced | $52,941 | +32.6% | 61.3% | 0.53 | 725 |
| OOS, author's sizing, OANDA spreads and financing | $28,161 | +19.2% | 68.4% | 0.28 | 725 |

Judge OOS by year: 2021 -3.9%, 2022 -34.1%, 2023 +14.9%, 2024 +13.3%, 2025 +257.5%, 2026 +79.7% (claimed: worst 2022
-30.0%, best 2025 +198.0%). The shape reproduces, the level does not: on OANDA's daily bars the same code makes about a
quarter less in both periods, and the drawdown in training is 55% instead of the 34% `SIZE_TIMES` was tuned for. A daily
close-in-range rule depends on exactly where the day's high, low and close fall, and the two feeds differ there. A
result this sensitive to the data vendor is a warning sign of a fit to the training data.

**Look-ahead.** The judge's `check` passes (cuts at 2017-10-22, 2021-03-19, 2024-08-15: same 3,515 orders; late start
OK). In the code, the signal, ATR and stop come from the closed bar, and the fill is at the next open. No look-ahead. Known
quirk (the author's note in the file): the size cap is checked with the close, so a gap down makes the trade bigger than
the cap. Size in the OOS run: median 2.2x the account, max 5.2x; each trade is within OANDA's per-instrument margin (the combined margin of three open trades was not checked).

**Realistic rerun** (fills on SPX500_USD, JP225_USD and XAU_USD 1-minute candles). The daily "open" at OANDA is the
reopen after the daily break (18:00 New York), when spreads are at their widest: Nikkei 18 pt at the fill minutes
against 8 pt all-hours, gold 0.64 against 0.36, S&P 500 0.6 against 0.4.

| Fill | Cost model | Financing | Trades | Net bp/trade [90% CI] | Net pts/trade | Win | Stops | %/yr | Max DD USD (% of $10k) |
|---|---|---|---|---|---|---|---|---|---|
| exact minute | measured flat spread | on | 725 | +15.0 [+5.6, +24.3] | +30.8 | 56% | 20 | +13.9% | 4,825 (48.2%) |
| exact minute | candle bid/ask | on | 725 | +13.6 [+4.2, +22.8] | +26.9 | 56% | 20 | +12.2% | 5,198 (52.0%) |
| **1 min late (base)** | measured flat spread | on | 725 | **+14.1 [+4.7, +23.5]** | +29.7 | 55% | 21 | **+12.8%** | **5,527 (55.3%)** |
| 1 min late | candle bid/ask | on | 725 | +13.8 [+4.4, +23.2] | +28.8 | 56% | 21 | +12.5% | 5,434 (54.3%) |
| 1 min late | measured flat spread | off | 725 | +14.1 | +29.7 | 58% | 21 | +17.3% | 4,823 (48.2%) |
| 5 min late | measured flat spread | on | 725 | +14.4 [+5.1, +24.0] | +29.2 | 56% | 21 | +13.3% | 5,393 (53.9%) |
| 5 min late | candle bid/ask | on | 725 | +14.6 [+5.3, +24.2] | +29.3 | 56% | 21 | +13.5% | 5,178 (51.8%) |

Financing totals $2,623 over the period (about 4.4% a year of $10,000). By market (base): S&P 500 222 trades, +19.1 bp,
+$3,420; Nikkei 234 trades, +12.7 bp (+78 pt), +$2,150; gold 269 trades, +11.1 bp (+$3.77/oz), +$1,995.

| Year | Trades | Net bp/trade | USD (1x a market) | % of $10k | Financing in it |
|---|---|---|---|---|---|
| 2021 | 119 | -1.5 | -553 | -5.5% | -380 |
| 2022 | 133 | -10.1 | -1,829 | -18.3% | -487 |
| 2023 | 123 | +6.9 | +396 | +4.0% | -447 |
| 2024 | 123 | +5.6 | +216 | +2.2% | -477 |
| 2025 | 115 | +52.6 | +5,612 | +56.1% | -434 |
| 2026 (to Nov 27) | 112 | +36.8 | +3,723 | +37.2% | -398 |

Break-even: 4.4x the measured spreads together; per market S&P 500 8.15 pt (13.6x), Nikkei 49 pt (2.7x), gold $2.39/oz
(3.7x). Drawdown: peak March 2021, trough September 2022 ($5,527 below the peak, open trades marked daily). The best 5% of
trades make 178% of the net profit; three of the four biggest winners are the April 2025 tariff crash rebound (6 to 9 April).

**Verdict: survives costs, fails on risk and robustness.** The spread at the 18:00 reopen is wide but the edge per trade
(+14 bp) is about 4 times the cost, and the delay does not matter on daily bars. But the money is made in 2025-2026
(2025 is 74% of the total, 2021-2022 lose 24% of $10,000 at only 1x a market), the drawdown at 1x is 55%, and the same code
on another price feed loses a quarter of its return in both periods. It is a bet that sharp sell-offs rebound quickly,
which paid in the high-volatility years and cost money in the 2022 bear market. NO-GO.

## Grok: the Nasdaq 100 above three moving averages

**What it does.** QQQ on daily bars, long only, no leverage, no stop. One third of the account for each of the 50, 150 and
200-day averages the close is above, so 0%, 33%, 67% or 100% invested. Checked at the close and traded at the next open.
Each change closes the whole position and reopens the new size (counted as one trade each, 130 out of sample).

**Reproduction (unmodified judge; QQQ daily from Yahoo, price only, as the author used).**

| Run | End value | %/yr | Max DD | Calmar | Trades |
|---|---|---|---|---|---|
| training 2012-2020, claimed | $26,220 | +11.4% | 18.6% | 0.61 | 187 |
| training 2012-2020, reproduced | $25,414 | +10.9% | 18.6% | 0.59 | 192 |
| OOS 2021-Nov 2026, claimed | $20,811 | +13.2% | 14.3% | 0.92 | 130 |
| OOS 2021-Nov 2026, reproduced | $20,811 | +13.2% | 14.3% | 0.92 | 130 |
| OOS, author's sizing, OANDA NAS100 spread and financing | $15,558 | +7.8% | 16.6% | 0.47 | 130 |

Out of sample reproduces to the dollar, and by year too (2021 +21.4%, 2022 -11.8%, 2023 +35.6%, 2024 +20.4%, 2025
+14.6%, 2026 +3.9%). The small training difference probably comes from where the history starts (my file begins 2012-01-03).

**Look-ahead.** The judge's `check` passes (cuts at 2018-02-21, 2021-07-19, 2024-12-15: same 676 orders; late start OK).
The averages use closed bars only and the trade is at the next day's open. No look-ahead.

**Realistic rerun.** QQQ is not at OANDA, so the same signals are executed on NAS100_USD (Nasdaq 100 CFD) at the QQQ open
(9:30 New York) plus the delay, with OANDA's long financing (6.68% a year of the position, 2026-12-18 rate).

| Fill | Cost model | Financing | Trades | Net bp/trade [90% CI] | Net pts/trade | %/yr | Max DD USD (% of $10k) |
|---|---|---|---|---|---|---|---|
| exact minute | measured flat spread | on | 130 | +74.4 [+15.9, +136.1] | +116.4 | +9.0% | 1,822 (18.2%) |
| **1 min late (base)** | measured flat spread | on | 130 | **+73.6 [+14.9, +135.7]** | +114.9 | **+9.0%** | **1,806 (18.1%)** |
| 1 min late | candle bid/ask | on | 130 | +73.6 [+14.9, +135.6] | +114.9 | +9.0% | 1,804 (18.0%) |
| 1 min late | measured flat spread | off | 130 | +73.6 | +114.9 | +14.0% | 1,546 (15.5%) |
| 5 min late | measured flat spread | on | 130 | +72.9 [+14.4, +136.2] | +113.2 | +9.0% | 1,858 (18.6%) |

| Year | Trades | Net bp/trade | USD (1x) | % of $10k | Financing in it |
|---|---|---|---|---|---|
| 2021 | 18 | +131.9 | +1,175 | +11.8% | -596 |
| 2022 | 17 | -95.6 | -1,123 | -11.2% | -113 |
| 2023 | 22 | +130.7 | +1,806 | +18.1% | -481 |
| 2024 | 14 | +190.9 | +1,780 | +17.8% | -532 |
| 2025 | 19 | +158.1 | +1,797 | +18.0% | -712 |
| 2026 (to Nov 27) | 40 | +6.8 | -96 | -1.0% | -476 |

The NAS100 spread at 9:31 New York is 0.8 pt (about 0.4 bp); break-even is above 20x it. The cost that matters is
financing: $2,911 over the period, about 4.9% a year, which takes the return from +14.0% to +9.0%. For context, QQQ
bought and held over the same period: +13.5%/yr (price only) with a 35.6% drawdown; NAS100 held as an OANDA CFD at 1x:
about +12.1%/yr after financing, with a $5,366 drawdown.

**Verdict: survives costs, but there is no edge to harvest.** It is a trend filter on the Nasdaq. It earns the index's
return (+13.2% vs +13.5% for buy and hold) with less than half the drawdown (14% vs 36%), and it loses money when the
index whipsaws (2022, 2026: 40 trades this year). That is a risk overlay for a long-term holding, not a trading strategy:
the win rate is 48% and the result rests on a few long holds. As an OANDA CFD the 6.7% financing costs about 5% a year;
held as QQQ shares in a stock account it would keep about +14%/yr. At 1x it fails our drawdown rule (18.1% > 15%) and
the losing-year rule (33.5%). NO-GO for an OANDA bot. As a way to hold the Nasdaq in a registered account, it is a
separate question, outside this audit.

## Method

- **Data (`others/build_data.py`, `others/fetch.py`).** OANDA bid candles in the author's file format (bar open time in
  UTC, daily bars 17:00 to 17:00 New York, weekend bars dropped): US500 <- SPX500_USD, DE40 <- DE30_EUR, JP225 <-
  JP225Y_JPY (yen, like the author's), XAUUSD <- XAU_USD, 5-minute bars from OANDA M5 before 2020-12 and resampled from
  M1 after (checked identical on December 2020: 5,933 bars, zero difference). `fx_daily.csv` from OANDA EUR_USD and
  USD_JPY daily closes. QQQ from Yahoo Finance's public chart endpoint (`raw/qqq/`). The author's `markets.csv` is copied
  unchanged. Training runs use files starting 2012-01-01 (`others/data_train/`), as the author's did.
- **Judge runs** (`audit/run_judge.sh`, unmodified judge): `results/others_oos_*` (2021-01-01 to 2026-11-28),
  `results/others_train_*` (first bar to 2021-01-01), `results/others_check/` (look-ahead check),
  `results/others_oanda_costs_*` (reference: author's sizing with OANDA costs, `others/judge_oanda_costs.py`, which only
  edits a copy of `markets.csv` in `others/data_oanda_costs/`).
- **Realistic engine (`others/realistic.py`).** Takes every trade of the unmodified OOS judge run (signals, sides, stops,
  Grok's size tag) and refills it on OANDA 1-minute candles: entry and strategy exits at the open of the minute 0, 1 or 5
  minutes after the first quote at or after the judge's fill moment; stop losses are resting orders, checked minute by
  minute, filled at the stop or at the open if the price gaps past it. Long pays the spread at entry, short at exit, as in
  the judge. Fixed $10,000 notional a trade (Grok: tag/3 of it), no compounding. Daily mark-to-market equity at 17:00 New
  York for the drawdown. **Validation:** with exact-minute fills and the author's own spreads, it gives the judge's
  result trade for trade (same stops; per-trade difference 0.06 to 0.10 bp on S&P 500, DAX and gold; 1.9 bp on the
  Nikkei, because the realistic run uses OANDA's USD-quoted JP225_USD instead of the yen JP225Y_JPY in the judge).
- **Spreads.** Median of (ask open minus bid open) of OANDA M1 candles at each strategy's own fill minutes (entry and
  exit, 1 minute late), 2021-01 to 2026-11, before the 2026-12-07 break in OANDA's candle spreads that ATLAS found.
  Measured: SPX500_USD 0.40 pt at the US open (ChatGPT) and 0.60 at the 18:00 reopen (Gemini), DE30_EUR 1.50 pt at the
  Frankfurt open (2.00 all hours), JP225_USD 18 pt at the reopen (8 all hours), XAU_USD $0.64 at the reopen ($0.36 all
  hours), NAS100_USD 0.80 pt at 9:31 New York (1.70 all hours). Full table with p90 in `others/out/tables.md`. The
  "candle bid/ask" rows fill at each candle's own ask or bid instead of the flat median.
- **Financing.** OANDA's current rates from the account instruments endpoint (2026-12-18): long 6.68% a year on
  SPX500_USD, JP225_USD and NAS100_USD, 4.94% on DE30_EUR, 6.09% on XAU_USD. They are charged per 17:00 New York crossed,
  x3 on Fridays (Wednesdays for gold), and applied flat to all years (rates were lower in 2021-2022, so financing there is
  overstated by a few hundred dollars).
- **Statistics.** 90% interval: bootstrap of the mean net bp per trade (2,000 draws). P(losing year): 5,000 one-year
  paths of 52 weekly P&L blocks drawn with replacement. Break-even: the flat spread multiple at which total net USD is zero,
  interpolated on a grid of 0 to 20x the measured spread.

## Deviations from the instructions, and caveats

1. **ATLAS spreads could not be used as is.** ATLAS covers 10 forex pairs; these strategies trade index CFDs, gold and
   QQQ. I measured OANDA's spreads for SPX500_USD, DE30_EUR, JP225_USD, XAU_USD and NAS100_USD with the same candle
   method and the same cut-off date. They are typical spreads at the fill minute, not tick-level spikes.
2. **Price data is OANDA's, not the author's.** The author's Dukascopy files are not public, so "reproduced" uses OANDA bid
   candles (QQQ from Yahoo). Grok and ChatGPT match closely; Gemini's gap is attributed to the data source, which I
   could not test directly.
3. **Grok is executed on NAS100_USD, not QQQ.** QQQ is not available at OANDA. The financing-off row approximates holding
   QQQ shares in a stock account (it ignores the stock broker's commission and QQQ's dividends, about 0.6% a year).
4. **Overnight financing added** (RERUN had none, because Claude is flat overnight). Current rates, flat over all years.
5. **No separate slippage term** (RERUN added 0.2 pip to Claude's cost). The break-even multiples (4x and more) cover it.
6. **"Small fixed lots" = fixed $10,000 notional a trade.** Index and gold lots have different sizes, so notional is the
   common unit (Claude's 0.1 lot is about $11,000). Gemini can have three trades open at once.
7. **The Claude row is copied from RERUN.md**, not rerun: HistData, out of sample to 2026-11-13, 1-minute delay, all-in
   cost 1.2 / 1.7 pips.
8. **External request:** QQQ daily prices from Yahoo Finance's public chart endpoint (no account, no personal data).
9. **Shared loader bug found (since fixed):** `lab/common/oanda_data.py` repeated one candle at each page boundary
   (about 400 duplicate times in each instrument's 2.2M one-minute candles, identical rows). These scripts drop
   duplicates. The loader is fixed and its effect on the published forex numbers was checked: see the Corrections line
   in the top-level README.
10. Files outside `others/` and this report: `results/others_*` (judge runs), `raw/qqq/` (Yahoo download), and new
    instrument folders in the shared cache `lab/data/oanda/` (SPX500_USD, DE30_EUR, JP225_USD, XAU_USD, NAS100_USD).

## Reproduce

```bash
cd forex && python others/fetch.py daily && python -I others/build_data.py && python -I others/build_data.py m5
```

```bash
cd forex && for s in chatgpt gemini grok; do bash audit/run_judge.sh others_oos_$s repo/strategies/$s.py others/data --from 2021-01-01 --to 2026-11-28; bash audit/run_judge.sh others_train_$s repo/strategies/$s.py others/data_train --to 2021-01-01; done
```

```bash
cd forex && python -I others/realistic.py && python -I others/judge_oanda_costs.py && python -I others/build_report.py
```

One-minute candles are fetched with `others/fetch.py <INSTRUMENT> M1 2020-12-01` (five instruments, split in two halves
to run in parallel; about 25 minutes in total). Outputs in `others/out/`: `tables.md`, `realistic.json` and
`judge_oanda_costs.json` are published; `realistic_<strategy>_trades.csv` and `_equity.csv` are regenerated only.
`others/oanda_instruments.txt` (OANDA specs and financing rates used) is regenerated only.
