# searchB findings: low-turnover FX (daily signals, days to weeks) at OANDA retail conditions

**NOTHING PASSES. Nearest miss: a 50/50 combo of net-of-markup pair carry (top 5 crosses) and 9-major breakout
trend (100/50 days) at 10% volatility: +2.6%/yr DESIGN, +2.5%/yr VALIDATION, +0.2%/yr HOLDOUT (run once), max
drawdown 31.6%, t = 1.3. It fails 8%/yr, 15% drawdown, the t-statistic and robustness rules, and it lost to holding
Canadian cash (3.2%/yr) in the holdout.**

Session searchB, 2026-12-18. 59 logged evaluations in `trials.csv` (54 DESIGN, 4 VALIDATION, 1 HOLDOUT;
24 of the DESIGN rows are cost-decomposition diagnostics, one is a re-run). Read-only OANDA API use only (candles,
instruments); no orders, no account changes.

## Why nothing works: the retail financing markup is as big as the whole edge

OANDA's current financing table (`instruments.json`, pulled today) has long and short rates whose average is about
**-1.0% to -1.1% a year on every pair** (EUR_NOK 1.4%). That is OANDA's markup, charged on the full notional of
every position held past 17:00 New York, long or short, whatever the interest differential. At a 10% volatility
target these books carry 1x to 2.5x gross notional, so the markup alone costs 1.2% to 3% of equity a year. The
textbook (interbank, mid-price, no stops) edges in this family were only about 2% a year at 10% volatility over
2005-2020:

| Idea (DESIGN 2005-2020, %/yr) | Textbook | + spread and slippage | + OANDA markup | + stops (protocol net) | Interest differential earned/yr | Markup paid/yr |
|---|---|---|---|---|---|---|
| Trend MA 50/200, 9 majors | +1.61 | +1.47 | -0.58 | -1.21 | +0.13% | 1.17% |
| Trend breakout 100/50, 9 majors | +2.12 | +1.88 | -0.03 | -0.18 | +0.17% | 1.37% |
| Carry XS 3/3 vs USD | +1.89 | +1.71 | -0.84 | -0.98 | +3.61% | 2.51% |
| Carry XS 3/3 + AUDJPY risk-off filter | +2.01 | +1.51 | +0.11 | -0.14 | +1.92% | 1.38% |
| XS momentum 12-1m | -0.65 | -0.83 | -3.40 | -4.73 | +0.20% | 1.73% |
| XS value (5y reversal) | -0.74 | -0.95 | -3.37 | -1.75 | -0.15% | 2.01% |

(The "differential earned" and "markup" columns are from the net run, which has smaller positions after stops.)

**How much textbook carry survives OANDA financing:** implemented the textbook way (long 3 high-yield currencies,
short 3 low-yield, each leg through its USD pair) the book earned a 3.6%/yr interest differential and paid 2.5%/yr
markup: **about 70% of the carry income goes to OANDA**, because a cross exposure built from two USD legs pays the
markup twice. Trading the carry directly through the highest-yielding crosses (my "pair carry", which also only
holds a pair if its differential beats the markup by 0.5%) cuts that to about 30% (4.7% earned, 1.4% markup), and
is the only carry variant with a positive net result. Spot losses in carry crashes (2008, 2015, 2020) then take most
of what is left.

Spread costs are small here (0.05% to 0.9%/yr): low turnover solved the problem that killed the contest strategy,
and financing replaced it.

## Every idea tested

At 10% annualized volatility target (portfolio, ex-ante EWMA covariance), gross notional capped at 3x, hard stop on
every position. Columns are DESIGN unless the column says otherwise. "Net financing" is interest differential minus
markup (negative = paid). t is on monthly returns. Rules: R1 >= 8%/yr, R2 max DD <= 15%, R3 positive in VALIDATION
and HOLDOUT, R4 >= 70% positive calendar years, R5 t > 2.5 and > 2 after Bonferroni haircut for 59 trials, R6
break-even cost >= 1.5x (spread + slippage + markup), R7 still positive without best 5% of trades and without best 2
months. R8 (economic reason) is met by carry (risk premium for crash risk) and trend (slow-moving central bank and
hedger flows), weak for 3-day mean reversion. Ideas that failed on DESIGN were not taken to VALIDATION.

| # | Idea (DESIGN unless noted) | DESIGN %/yr | VALID %/yr | HOLDOUT %/yr | Vol | Sharpe | Max DD | Trades/yr | Net financing/yr (of which markup) | t monthly | BE cost | Verdict (failed rules) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Trend MA 50/200, 9 majors | -1.2 | not run | not run | 7.4% | -0.12 | -37.1% | 51 | -1.04% (1.17%) | -0.56 | 0.18x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend MA 20/100, 9 majors | -2.3 | not run | not run | 8.1% | -0.24 | -43.4% | 58 | -1.10% (1.26%) | -0.96 | -0.29x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend TSMOM 3/6/12m, 9 majors | -3.2 | not run | not run | 8.4% | -0.33 | -50.1% | 131 | -0.98% (1.17%) | -1.38 | -0.27x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend TSMOM 12m, 9 majors | -4.2 | not run | not run | 7.9% | -0.49 | -52.3% | 105 | -0.91% (1.06%) | -1.89 | -1.02x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend breakout 100/50, 9 majors | -0.2 | not run | not run | 8.4% | 0.02 | -35.8% | 42 | -1.20% (1.37%) | 0.07 | 0.89x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend breakout 100/50, 9 majors, 10-sigma stop | +0.2 | +0.0 | not run | 10.3% | 0.07 | -36.5% | 22 | -1.70% (1.93%) | 0.27 | 1.08x | FAIL (R1, R2, R4, R5, R6, R7) |
| 1 | Trend breakout 55/20, 9 majors | -6.1 | not run | not run | 9.5% | -0.59 | -66.3% | 50 | -0.69% (0.85%) | -2.25 | -2.43x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend MA 50/200, 28 pairs | -3.3 | not run | not run | 7.0% | -0.43 | -55.3% | 164 | -1.17% (1.51%) | -1.83 | -0.45x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend MA 20/100, 28 pairs | -4.0 | not run | not run | 7.6% | -0.48 | -50.8% | 186 | -1.15% (1.48%) | -2.37 | -0.71x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend TSMOM 3/6/12m, 28 pairs | -3.9 | not run | not run | 8.2% | -0.43 | -49.8% | 421 | -1.09% (1.52%) | -1.95 | -0.20x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend TSMOM 12m, 28 pairs | -3.6 | not run | not run | 7.2% | -0.47 | -46.4% | 322 | -1.16% (1.46%) | -2.04 | -0.37x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend breakout 100/50, 28 pairs | -3.6 | not run | not run | 8.2% | -0.40 | -53.0% | 131 | -1.07% (1.39%) | -1.97 | -0.69x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend breakout 55/20, 28 pairs | -4.5 | not run | not run | 10.1% | -0.39 | -53.4% | 157 | -0.98% (1.36%) | -1.70 | -0.86x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 2 | Carry XS top3/bottom3 vs USD | -1.0 | not run | not run | 9.4% | -0.06 | -35.0% | 6 | +1.10% (2.51%) | -0.31 | 0.64x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 2 | Carry XS top2/bottom2 vs USD | -2.5 | not run | not run | 9.7% | -0.21 | -49.2% | 7 | +1.48% (1.83%) | -0.99 | -0.09x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 2 | Carry XS 3/3 + SPX<200d off | -1.5 | not run | not run | 7.7% | -0.15 | -42.4% | 30 | +0.79% (1.99%) | -0.73 | 0.43x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 2 | Carry XS 3/3 + AUDJPY<100d off | -0.1 | not run | not run | 6.2% | 0.01 | -24.6% | 44 | +0.55% (1.38%) | 0.03 | 0.93x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 2 | Carry XS 3/3 + AUDJPY off, 10-sigma stop | +1.1 | -3.9 | not run | 5.9% | 0.21 | -18.2% | 41 | +0.63% (1.70%) | 0.88 | 1.52x | FAIL (R1, R2, R3, R4, R5, R7) |
| 2 | Pair carry net of markup, top 3 crosses | +0.6 | not run | not run | 9.0% | 0.11 | -32.8% | 4 | +3.11% (1.17%) | 0.45 | 1.53x | FAIL (R1, R2, R4, R5, R7) |
| 2 | Pair carry net of markup, top 5 crosses | +1.1 | +1.9 | not run | 8.9% | 0.17 | -26.0% | 7 | +3.34% (1.40%) | 0.68 | 1.83x | FAIL (R1, R2, R4, R5, R7) |
| 2 | Pair carry top 3 + AUDJPY off | -0.3 | not run | not run | 5.9% | -0.02 | -31.2% | 21 | +1.69% (0.58%) | -0.08 | 0.66x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 2 | Pair carry top 5 + AUDJPY off | +0.4 | not run | not run | 5.9% | 0.10 | -22.7% | 34 | +1.80% (0.69%) | 0.40 | 1.43x | FAIL (R1, R2, R4, R5, R6, R7) |
| 3 | XS momentum 12-1m | -4.7 | not run | not run | 9.3% | -0.46 | -58.7% | 25 | -1.54% (1.74%) | -1.99 | -0.76x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 3 | XS momentum 3m | -6.1 | not run | not run | 9.6% | -0.58 | -64.3% | 36 | -1.30% (1.66%) | -2.52 | -1.08x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 3 | XS value (5y reversal) | -1.8 | not run | not run | 8.4% | -0.16 | -42.8% | 15 | -2.16% (2.01%) | -0.67 | 0.27x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 4 | Combo pair carry 5 + breakout 100/50 | +2.6 | +2.5 | +0.2 | 10.0% | 0.30 | -31.6% | 26 | +1.08% (3.06%) | 1.27 | 1.93x | FAIL (R1, R2, R4 over all 22 yrs, R5, R7) |
| 5 | Mean rev 3d z>2 hold 5, 9 majors | -2.1 | not run | not run | 5.1% | -0.39 | -39.5% | 80 | -0.22% (0.34%) | -1.70 | -1.15x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 5 | Mean rev 3d z>2 hold 5, 28 pairs | -5.8 | not run | not run | 11.5% | -0.45 | -66.0% | 249 | -0.50% (0.75%) | -2.38 | -0.92x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 5 | Mean rev 1d z>2.5 hold 3, 28 pairs | -3.5 | not run | not run | 8.6% | -0.36 | -49.2% | 134 | -0.13% (0.31%) | -1.91 | -1.21x | FAIL (R1, R2, R3, R4, R5, R6, R7) |

Not tested, and why: signals on 4-hour bars (4-hour data is used only for execution and stops; a shorter holding
period raises spread cost while the markup is charged per day held, so it cannot help this family); gold, silver and
index CFDs (the practice account lists 21 metal and 28 CFD instruments including XAU_USD, XAG_USD, SPX500_USD,
NAS100_USD, but Canadian availability for live accounts is uncertain, so per the brief they are left out); emerging
market carry (TRY, ZAR, MXN pairs have 27% to 28% margin, 5% for USD_MXN, and huge spreads; outside G10).

## Nearest miss, specified (do not trade it)

Same data, same costs as above; code in `strategies.py` (`pair_carry`, `trend_breakout`, `port_scale`) and
`final.py`.

- **Universe.** Carry sleeve: the 32 pairs of EUR, GBP, AUD, NZD, USD, CAD, CHF, JPY (28) plus USD_NOK, USD_SEK,
  EUR_NOK, EUR_SEK. Trend sleeve: EUR_USD, GBP_USD, AUD_USD, NZD_USD, USD_CAD, USD_CHF, USD_JPY, USD_NOK, USD_SEK.
- **Carry signal (monthly).** On the last daily close of each month: for every pair, differential = 3-month interbank
  rate of base minus quote, using last month's published value; net carry = |differential| - OANDA markup for that
  pair (markup = -(longRate + shortRate) / 2 from `/v3/accounts/{id}/instruments`). Hold the 5 pairs with the highest
  net carry if it is above 0.5%, in the direction that earns the differential, weight proportional to 1 / (EWMA
  daily-return vol, half-life 40 days).
- **Trend signal (daily).** Per pair on daily closes (17:00 New York): go long when the close is above the prior
  100-day high close, short below the prior 100-day low; exit a long below the prior 50-day low (short above the 50-day
  high). Weight +/-1 / vol, same vol estimate.
- **Combination and sizing.** Each sleeve scaled to 10% ex-ante annual vol, 50/50 sum, rescaled to 10% using a 60-day
  half-life EWMA covariance; gross notional cap 3x equity. Target notional = weight x equity.
- **Execution.** Signals from the 17:00 New York close; orders at the next 09:00 New York (market order, bid/ask).
  Rebalance a pair only if its target differs from the position by more than 25%, or the sign changes.
- **Stops.** Hard stop at entry -/+ 10 daily sigmas (about 5% on a major); after a stop the pair is locked for 20
  trading days or until the signal flips. Loss per position if its stop is hit (measured over DESIGN): median 1.1% of
  equity, 99th percentile 2.7%, worst 7.0% (one pair at 1.8x notional). This is within the protocol's
  volatility-targeting alternative but far above the 0.5%-per-trade rule; a bot would need a per-position cap.
- **Results.** DESIGN 2005-2020: +2.6%/yr, vol 10.0%, Sharpe 0.30, max DD -31.6%, 26 trades/yr, markup paid
  3.1%/yr. VALIDATION 2021-2023: +2.5%/yr, DD -11.6% (years -4.0, +12.4, -0.3). HOLDOUT 2024-2026-12-17 (run once,
  `holdout_log.csv`): +0.2%/yr, vol 9.2%, Sharpe 0.07, max DD -19.5%, break-even 1.08x (years -4.2, -8.5, +14.8).
  Positive in 14 of 22 calendar years (64%). DESIGN years: 2005 +5.4, 2006 +8.8, 2007 +9.0, 2008 +8.4, 2009 +2.3,
  2010 +11.7, 2011 +1.9, 2012 +0.2, 2013 -10.6, 2014 +25.8, 2015 -10.7, 2016 +1.9, 2017 -9.7, 2018 +0.8, 2019 -2.0,
  2020 +4.1. Without its best 5% of trades it loses 68% of starting equity over DESIGN: the result is a handful of
  big trend trades (2008, 2014).
- **To hit 8%/yr** at its DESIGN Sharpe of 0.30 it would need about 27% volatility, far over the 10% cap, with an
  expected drawdown above 60%.

## Benchmarks (same periods)

| Period | This nearest miss (10% vol) | S&P 500 price only (no dividends) | S&P 500 scaled to 10% vol | Cash, Canada 3-month rate |
|---|---|---|---|---|
| DESIGN 2005-2020 | +2.6%/yr, DD -31.6%, SR 0.30 | +7.4%/yr, DD -56.9%, SR 0.45 | +4.2%/yr, DD -33.3% | +1.5%/yr |
| VALIDATION 2021-2023 | +2.5%/yr, DD -11.6% | +8.3%/yr, DD -25.4% | +4.6%/yr, DD -13.4% | +2.4%/yr |
| HOLDOUT 2024-2026 | +0.2%/yr, DD -19.5% | +14.8%/yr, DD -18.9% | +7.7%/yr, DD -10.1% | +3.2%/yr |

S&P from OANDA SPX500_USD daily closes (price only; dividends add roughly 1.3% to 2%/yr). Cash from FRED
IR3TIB01CAM156N (close to the Bank of Canada policy rate). At the same 10% risk the S&P 500 beat every FX idea here in
every period, and the nearest miss beat cash by about 1%/yr before 2024 and lost to it after.

## What a demo test would have to measure (if anyone pursues the nearest miss anyway)

1. Actual financing charged per day per position versus this model (differential - markup), especially the markup
   on crosses and whether it changes over time. This is the cost that decides the family.
2. Spread and fill price of market orders at 09:00 New York versus the H4 bid/ask open used here.
3. Stop fills over weekend gaps and the extra slippage beyond the 0.5 pip assumed.
4. CAD-account effects: P&L conversion from quote currency to CAD (modelled as USD here) and any conversion fee.
5. Units rounding at OANDA (1 unit minimum, fine) and margin use at 2% to 5% per pair.

## Method (fixed before results, stated so the red team can attack it)

- Data: OANDA practice v20, `price=BA`. Daily candles (default 17:00 New York alignment) for signals; 4-hour candles
  for execution at the 09:00 New York bar open and for stops. Daily-bar opens at the 17:00 rollover have spreads 3 to
  4 times normal (EUR_USD median 6.4 pips in 2026), which is why execution is moved to 09:00 (EUR_USD 1.5 pips).
- Fills: buys at ask, sells at bid, 0.1 pip slippage per side; stop exits fill at the stop, or at a bar's open if it
  gapped through, plus 0.5 pip. Positions are notionals that drift with price; no free daily rebalancing.
- Financing: each 09:00 to 09:00 window crosses one 17:00 rollover; days charged from OANDA's table (Wednesday x3,
  USD_CAD Thursday x3, weekend 0). Rate = FRED 3-month interbank differential (month's own value) minus today's
  OANDA markup per pair, held constant over 2005-2026. Signals that use rates use a one-month lag.
- Periods: DESIGN 2005-01-01 to 2020-12-31 (data starts 2002 for majors, mid-2004 for crosses; earlier data is
  warm-up), VALIDATION 2021-2023, HOLDOUT 2024-01-01 to 2026-12-17. Each period starts flat with $10,000.
- Engine check (`check_engine.py`): with costs, financing and stops off it reproduces a vectorized weight x return
  calculation (correlation 1.0000, same mean).

## Open risks and known weaknesses

- Interest proxy: monthly 3-month interbank rates, not OANDA's actual historical benchmark rates. The euro and
  sterling FRED series stop in January 2026 and are carried forward (affects 2026 financing accounting).
- Markup assumed constant at today's level for 2005-2026; OANDA's historical markup may have differed. A lower
  historical markup would help DESIGN numbers, not the HOLDOUT, which already uses today's terms.
- OANDA spreads before about 2013 look like fixed minimal values in the candle data, so DESIGN costs may be
  understated: this makes the negative verdict stronger, not weaker.
- P&L is computed as if the account were in USD; the CAD account adds a small FX effect on accumulated P&L.
- Only the nearest miss went to HOLDOUT; the other validated variants did not (by design of the protocol).
- Stops are checked on 4-hour bars; positions closed by a stop pay no financing that day (small favourable bias).
- The 28-pair trend variants trade more than needed (re-scaling of correlated crosses); fixing that would not close
  a 3 to 4%/yr gap.
- Bonferroni haircut is conservative, but no variant reached even the unadjusted t of 2.5 (best 1.27).

## Files (all in `forex/lab/searchB/`)

`engine.py` (data, simulation, metrics, trial log, HOLDOUT lock), `strategies.py` (signals), `search_design.py`,
`search2.py`, `search3.py`, `decomp.py` (DESIGN and VALIDATION runs), `final.py` (the one HOLDOUT run),
`table.py` / `table.json` / `table_rows.md` (this table), `benchmarks.py`, `check_engine.py`, `trials.csv`,
`holdout_log.csv`, `instruments.json` (financing table snapshot 2026-12-18), `data/` (cached candles, FRED rates).
