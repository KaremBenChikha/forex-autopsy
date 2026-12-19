# searchA findings: calendar, fix and clock-driven flow effects

**NOTHING PASSES.** No idea in this family meets the protocol at OANDA's own quoted bid/ask. The nearest miss is
the Tokyo gotobi fix short on USD/JPY with the signal 10 seconds before 09:55 (C2 below). It is positive in
validation and in holdout (+1.47 pip a trade net in each) but makes about +1.3% a year at 3x leverage (needed: 8%).
Its out-of-sample t-statistics are 1.4 to 1.8 (needed: 2.5), its multiple-testing haircut t is 0, it loses money
without its best 5% of trades, and it turns negative when the fill comes 60 s late.

Session: searchA, 2026-12-18. Read-only API use only (candles, instruments list). No order was placed or
changed, and no account setting was touched.

## 1. Why the family fails: the arithmetic

- **OANDA's measured round-trip cost**: half the quoted spread at entry, plus half at exit, plus 0.2 pip slippage,
  all read from OANDA bid/ask candles at the exact bar.
  - USD/JPY at the Tokyo fix: 1.85 to 1.9 pips. The median quoted spread at 09:55:05 Tokyo in 2021-2023 is 1.7 pips;
    Dukascopy's ECN feed shows 0.6.
  - EUR/USD in European hours: 1.5 to 1.7 pips.
  - GBP/USD: 2.2 to 3.2 pips.
  - EUR/JPY at the Tokyo fix: 2.7 to 3.3 pips.
- **What the clock effects are worth before costs**: 1.5 to 3.5 pips a trade (mid to mid). Month-end cells are bigger
  but rarer. Most ideas fail the break-even rule (1.5x cost) before any statistics are run.
- **What the return rule needs**: 8% a year at 3x notional means 2.7% of the price a year in net edge. That is about
  5.6 net pips a trade on 71 gotobi trades a year at USD/JPY 150, about 1.2 net pips a trade on 250 EUR/USD trades a
  year, or about 25 net pips a trade on 12 month-end trades a year. **No idea tested comes within a factor of 3 of this.**
  The gotobi effect cannot reach 8% a year at 3x even at zero cost: its 2.7 pips gross on 71 trades is about 4% a year.
- The 0.5% risk cap also binds: a stop wider than 0.167% of the price (about 18 pips on EUR/USD, 25 on USD/JPY) forces
  leverage below 3x.

## 2. Idea table

These are the rows that matter. All variants are in `trials.csv`.

Columns:
- **Design, Valid, Holdout**: net pips a trade in each period.
- **Net/trade**: net pips a trade over the periods that were run.
- **%/yr** and **DD**: % a year and maximum drawdown, with leverage min(3x, 0.5% / stop distance) and compounding over
  the design period unless the row says otherwise.
- **Delay**: net pips at the stated fill delays.
- **Rules**: R1 at least 8% a year; R2 drawdown at most 15%; R3 positive in validation and holdout; R4 positive in at
  least 70% of years; R5 t above 2.5 and haircut t above 2; R6 break-even at least 1.5x cost; R7 positive without the
  best 5% of trades; R8 an economic reason. "-" means the period was not run, because the protocol spends validation
  and holdout only on design survivors.

| # | Idea (economic reason) | Design 2005-20 | Valid 21-23 | Holdout 24-26 | Net/trade | Trades/yr | %/yr | DD | Delay | Rules |
|---|---|---|---|---|---|---|---|---|---|---|
| C2 | **Gotobi short USD/JPY, signal 09:54:50 Tokyo, exit 10:30, stop 20** (importers buy USD into the 09:55 fix on settlement days, the price reverts after) | +0.57 (t 1.9) | +1.47 (t 1.8) | +1.47 (t 1.4) | +0.81 full (t 2.86 in-sample) | 71 | +1.3 (full) | 8.5% | holdout: 5 s +1.47, 15 s +1.15, 60 s -0.52 | R1 F, R2 P, R3 P, R4 F (64%), R5 F (haircut 0), R6 F (1.43x full, 1.78x holdout), R7 F (-0.65), R8 P |
| C1 | Gotobi short, signal 09:55:00 (the contest timing) | +0.21 (t 0.7) | +0.66 (t 0.8) | +1.18 (t 1.2) | +0.40 full (t 1.43) | 71 | +0.6 | 10.4% | holdout: 5 s +1.18, 15 s +0.66, 60 s -0.80; design 5/15/60 s: +0.21/+0.18/+0.23 | fails R1, R4, R5, R6 (1.21x), R7 |
| 1b | Gotobi resting sell limit at bid +0.5 to 3 pips, placed 09:50 or 09:54, expires 09:57 or 10:05 (aim: earn the spread) | -0.39 to -1.13; 22-62% of signals unfilled | - | - | negative | 22-62 | <0 | 10-22% | n/a | fails: adverse selection, fills come on days the fix does not lift USD/JPY |
| 1c | Mirror long into the fix: 09:00, 09:20 or 09:40 to 09:54 (S5); 08:00 to 09:54 (M1) | -0.39 to -1.04; M1 08:00: -0.21 / +0.04 | - | - | ~0 | 71 | <0 | 17-28% | M1 0 / 1 min: -0.21 / +0.04 | fails: gross 0.9 to 2.3 pips vs cost 1.9 to 2.2 |
| 1d | Control: same 09:55-10:30 short on non-gotobi days | -1.02 (M1, d0) | -0.44 (d0), -0.94 (1 min) | - | negative | 173 | <0 | 39% | | confirms the gotobi effect is day-specific (gross +0.8 vs +2.1 to 2.7 on gotobi days) |
| 1e | Gotobi on JPY crosses: long 08:00-09:54 and short 09:55-10:30 Tokyo (the fix is a USD/JPY flow; crosses move through the yen leg) | EUR/JPY 2005-20: short -0.14 / -0.62 (gross +2.0 to 2.6, cost 2.6 to 2.7), long -2.02 / -1.73; AUD/JPY 2016-20: short -0.83 / -1.48, long -1.79 / -1.86 | - | - | negative | 69-71 | <0 | 7-36% | 0 / 1 min shown | fails R6: cross spreads 2.2 to 3.1 pips eat the move |
| 2a | London 16:00 WM/R fix, all days (pre-fix 15:00 or 15:30 to 15:57; fix 15:57-16:03; post-fix 16:03 or 16:05 to 16:30 or 17:00), EUR/USD, GBP/USD, USD/JPY (dealers pre-hedge fix orders, then the price reverts) | best all-day cell: EUR/USD post-fix +0.45 pip gross (t 2.4) vs 1.4 cost | - | - | negative | 250 | <0 | | | fails R6 everywhere: all-day gross moves 0.0 to 0.7 pip |
| 2b | Month-end fix (last business day), direction from US minus foreign month-to-date equity return (Melvin & Prins 2015: rebalancing and hedge adjustments at the fix) | USD/JPY 10:00-15:58: +5.9 (t 2.4); EUR/USD wrong sign (-4.5 to -6.2); GBP/USD +5 to +6 (t 1.2 to 1.6) | USD/JPY: -1.17 (d0), +1.62 (1 min), t -0.2 to +0.2 | - | | 12 | +0.9 | 3.0% | | fails R1 (12 trades a year), R3, R5 |
| 2c | Month-end GBP/USD long, last business day 15:00-15:57 London (cell picked from 105 scan cells; reason given after the fact) | +8.4 (t 3.4); 1 min late +9.7 (t 3.95), 81% of years positive | -2.39 (t -0.5) / -0.82 | - | | 12 | +1.7 | 4.6% | | fails R3 and R1; the design t was a multiple-testing artefact |
| 3a | Contest EUR/USD short 09:00-13:00 London (Breedon & Ranaldo 2013: a currency weakens in its own trading hours) | +0.58 / +0.60 (t 1.3) | +0.73 / +0.23 | - | | 259 | +2.3 | 18-24% | 0 / 1 min: +0.58 / +0.60 | fails R1, R2, R5, R6 (1.35-1.40x), R7 |
| 3b | Hour-by-hour EUR/USD (23 one-hour shorts); best hour 11-12 London | 11-12: +0.08 / -0.06 | - | - | ~0 | 259 | ~0 | 24% | | the 2 pips gross per hour is below the 1.5 pip cost; recent years negative |
| 3c | EUR/USD sell limit at 09:00 (bid + 0 to 2 pips), exit 13:00 | +0.18 to -0.37 | - | - | | 221-253 | <1 | 28-38% | | fails: the missed days are the big down days (missed mid move +19.5 to 22 pips) |
| 3d | Dollar-trend conditioning (short only below the 50-day average; or trade with the trend) | -0.08; trend-follow -1.58 (t -3.5) | - | - | | 125-259 | <0 | 18-68% | | the drift was not a dollar-trend artefact in design, but it is too small anyway |
| 3e | Whole European session short 07, 08 or 09 to 15:55 London, EUR/USD and GBP/USD | EUR/USD +0.07 to +0.74; GBP/USD -0.06 to -1.55 | - | - | | 259 | <3 | 25-73% | | fails R2, R5, R6 |
| 4a | NY 10:00 option cut: fade the 09:00-09:58 NY move from 10:00 to 11:00 (pinning, then release) | EUR/USD -2.66 / -1.87; USD/JPY -2.90 / -2.04 | - | - | | 258 | -8 to -12 | 74-87% | | fails: moves continue, they do not revert |
| 4b | London open: fade the Asian-session EUR/USD move, 07:00-10:00 (Ranaldo 2009 intraday reversal) | -2.43 / -1.95 | - | - | | 258 | -8 to -10 | 75-82% | | fails |
| 4c | Tokyo morning dollar demand on every business day: long USD/JPY 08:00-09:54 on non-gotobi days | -2.57 / -2.65 | - | - | | 173 | -7 | 70% | | fails: no drift outside gotobi days |
| 4d | Friday afternoon EUR/USD short 12:00-16:00 (weekend hedging, weak prior) | -2.09 / -2.11 | - | - | | 52 | -2 | 29% | | fails |

Holdout was run once, at the end, for C1 and C2 only (two rows in `trials.csv`). The 15 s and 60 s holdout figures for
the same two candidates are delay-sensitivity readings, not extra variants.

## 3. Trial count

**268 logged trials** in `trials.csv`: 254 design, 12 validation, 2 holdout (8 of the design rows are the JPY-cross rerun on complete data).

By idea:
- 1-gotobi: 28 design, 6 validation, 2 holdout.
- 2-londonfix: 105 design scan cells.
- 2b-monthend-equity: 40 design. 20 of these are a rerun of the GBP/USD and USD/JPY rows after their data completed;
  both runs are kept, which makes the haircut harsher.
- 2-monthend-gbp: 2 design, 2 validation.
- 2b validation: 2.
- 3-eurusd: 23 hour cells, 18 weekday variants, 2 validation.
- 3b: 12.
- 4-clock: 18 (4 EUR/JPY rows on incomplete data, superseded by 1e-gotobi-cross: 8).

Not logged:
- About 30 diagnostic looks: per-year breakdowns, a 2005-only engine debug run, and a first EUR/USD hour and month-end
  look on incomplete data. All repeat logged variants.
- 105 exact duplicate rows, written when an import re-ran the fix scan, were removed from the log. A backup is in
  `~/.Trash/2026-12-18-searchA/`.

The haircut is Bonferroni on the two-sided p-value times 268. A haircut t above 2 needs a raw |t| of about 3.75. No
out-of-sample result reached 2.

## 4. Nearest miss, specified precisely enough to code (C2). Not recommended for live money.

- **Instrument**: USD_JPY (OANDA v20).
- **Days**: Tokyo "gotobi" settlement days are the 5th, 10th, 15th, 20th, 25th and 30th of each month, plus the last day
  of any month shorter than 30 days (February). If that date is a Saturday, Sunday, Japanese public holiday (the
  `holidays.Japan` calendar) or 31 Dec to 3 Jan, use the previous Tokyo business day. About 71 days a year. Code:
  `lib.gotobi_days`.
- **Clock**: Japan has no DST, so all times are fixed in UTC. 09:54:50 Tokyo is 00:54:50 UTC, and 10:30:00 Tokyo is
  01:30:00 UTC.
- **Entry**: market SELL sent at 09:54:50 Tokyo. The backtest fills at the bid of the first 5-second bar starting at
  least 5 s later (09:54:55). Attach `stopLossOnFill` at fill + 20.0 pips (0.200 JPY).
- **Exit**: market close at 10:30:00 Tokyo, filled at the ask at 10:30:05 or later in the test, or earlier at the stop.
  The stop was hit on 127 of 1,565 days.
- **Size**: units = min(0.5% of equity / (20 pips in account currency per unit), 3x equity notional). At USD/JPY 150
  the 3x notional cap binds: $30,000 of USD/JPY on $10,000, which risks about 0.4% at the stop.
- **Result** at OANDA's quoted bid/ask plus 0.2 pip:

| Period | Net pips a trade | t | Gross | Cost |
|---|---|---|---|---|
| Design | +0.57 | 1.88 | | |
| Validation | +1.47 | 1.76 | | |
| Holdout | +1.47 | 1.43 | | |
| Full 2005-2026 | +0.81 | 2.86 (in-sample, entry offset chosen on design) | 2.70 | 1.89 |

  - Full period: +1.3% a year, max drawdown 8.5%, 64% of years positive. Losing years: 2007, 2012-2016, 2018, 2021.
  - Delay sensitivity, holdout: 5 s +1.47, 15 s +1.15, 60 s -0.52.
- **Fails**: return (about 6x short), share of positive years, t and haircut, break-even (1.43x), best-5% removal
  (-0.65 pip a trade without them), and 60 s delay tolerance.
- **What would have to change** for it to matter: a cost near 1.0 pip a round trip would roughly double net, but at
  71 trades a year the strategy still tops out near 3 to 4% a year at 3x. It can only ever be a small sleeve.

## 5. Open items and risks (hide nothing)

- **AUD/JPY gotobi**: only design-period M1 (2016-2020, 343 of 358 days; late 2020 was still downloading) was requested,
  because the API was shared by four sessions. It fails on cost (row 1e), so no validation data was fetched.
- **Practice vs live**: the costs are OANDA practice historical candles. Standard-account live spreads should match
  but were not verified. A core-pricing (commission) account, if OANDA Canada offers one to a retail client, would have a
  different cost and should be measured.
- **S5 bar opens are not ticks**: a "5 s delay" fills at the first quote of the 5-second bar that starts 5 s after the
  signal. Real latency from a home connection to OANDA, plus OANDA's own dealing delay, is unknown.
- **Old years have wide spreads** (2005-2008 USD/JPY cost about 2.5 to 2.9 pips). Design results therefore understate
  what those years would give at today's spreads, but the verdict rests on validation and holdout, which use 2021-2026
  spreads.
- **Month-end and gotobi day calendars**: London business days use weekdays only (UK bank holidays are not removed).
  This affects a few month-ends a year.
- **Financing**: no position is held past 17:00 New York in any row, so none was charged.
- **Stop fills**: a stop fills at the stop price, or at the bar open if the bar gapped through it. Intra-bar ordering on
  the entry bar is not checked; the first check is on the next bar.
- **Data**: complete M1 for EUR/USD, GBP/USD and USD/JPY 2005-2026 and EUR/JPY 2005-2020. S5 for every gotobi day
  2005-2026, 09:00-10:45 Tokyo, plus all weekdays of 2005. Shared cache: `lab/data/oanda/`.

## 6. What a live demo test would have to measure

This would be a later step and needs the owner's explicit approval before any order is placed.

1. **Fill latency**: time from sending a market order at 09:54:50 Tokyo to the fill timestamp, on every gotobi day for
   at least 3 months (about 18 fills). Plot the distribution. The edge is gone by 60 s and roughly halves by 15 s.
2. **Fill price against the quote**: fill price minus the bid at the moment of sending (slippage), and the quoted
   spread at fill and at the 10:30 close. Compare both with the S5 candles for the same seconds.
3. **Spread around the fix**: stream OANDA pricing (read-only) from 09:54:00 to 09:56:00 and 10:29:30 to 10:30:30 on
   gotobi days. Get the median and 90th percentile spread, and check whether it widens at 09:55.
4. **Stop behaviour**: whether `stopLossOnFill` triggers at the stop or slips, and how far.
5. **Pricing type**: standard spread vs any commission-based pricing on a Canadian account, as all-in pips a round trip.
6. **Pass criterion for the demo**: median latency at most 5 s, and all-in cost at most 1.2 pips. Even then the
   strategy fails R1 (return), so the demo would only matter as an input to a multi-strategy portfolio.

## 7. Files

Folder: `forex/lab/searchA/`.

Code:
- `lib.py`: calendars, fill engine, statistics, trial log.
- `gotobi.py`: S5 gotobi variants. `gotobi_study.py`: design scan.
- `clock.py`: M1 clock and limit trades.
- `idea2_fix.py`, `monthend.py`, `me_gbp.py`, `idea3.py`, `idea3b.py`, `idea4.py`: the idea scripts.
- `validate.py`, `holdout.py`: validation and holdout runs.
- `fetch.py`, `fetch_daily.py`: data download.

Outputs:
- `trials.csv`: every logged trial.
- `out_*.txt`: raw printouts of the runs.
- `trades_C1.csv`, `trades_C2.csv`: every gotobi trade 2005-2026.
- `trades_me_gbp_valid.csv`.
- `data_daily/`: daily candles for equity-index CFDs and FX.
