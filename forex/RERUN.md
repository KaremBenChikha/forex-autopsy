# Rerun under our live configuration: go / no-go

Claude's clock strategy from the AI trading contest (audit: `REPORT.md`), rerun on the same HistData 1-minute data
with the configuration we intend to trade at OANDA Canada (Standard account). Done, 2026-12-18. Research
only: no broker account, no keys, no orders. Rules were fixed before the run and applied as written.

## Verdict: NO-GO on both legs and on the portfolio

- **Base case fails all 12 rules.** With fills one minute late and retail costs, each leg nets about **+0.5 pip a
  trade** out of sample 2021 to Nov 2026 (needed: 0.8), with a 90% confidence interval that includes zero, and the
  edge is **negative excluding 2022 and from 2023 onward** for both legs. At 0.3 lot per leg the portfolio makes
  **+3.3% a year with a 31.9% drawdown** (of $10,000), and a bootstrap year loses money **about 35% of the time** (35% weekly blocks, 37% monthly).
- **2022 carries everything.** Portfolio by year at 0.1 lot: 2021 +2.1%, 2022 +9.8%, 2023 -2.0%, 2024 -2.7%,
  2025 0.0%, 2026 -0.8%. The euro leg has lost money since 2023 even before the one-minute delay matters.
- **The yen leg is a timing question, not a cost question.** Filled at the exact clock minute (delay 0) the yen short
  would pass all four leg rules (+2.50 pips, CI [+1.28, +3.71], positive in every sub-period, break-even 3.9 pips).
  One minute late it nets +0.50 and fails. Tick data (19 fix days) shows a short gives up about 0.4 pip by entering 5 s late, 1 pip at 15 s and 2 pips at
  30 s, so
  whether a retail bot at OANDA gets a fill at 9:55:00 Tokyo, and at what spread, decides this leg. Only a demo
  account with logged fills can answer that; the backtest cannot.
- **The euro leg is NO-GO on any fill assumption.** Even at delay 0 it is +1.03 pips overall but +0.22 excluding 2022
  and -0.30 from 2023 onward, and its break-even cost (1.6 to 1.7 pips) is barely above OANDA's typical 1.0 pip spread
  plus slippage.

## Baseline check: PASS

```
BASELINE CHECK (author settings, unseen 2021-01-01 to 2026-11-13)
trades: engine 2011  judge 2011  matched 2011  engine-only 0  judge-only 0
fill prices: max abs difference on matched trades 2.84217e-14  (0 = identical)
stops: engine 1  judge 1
per leg count engine / judge: yen_buy 138/138, yen_short 395/395, euro_short 1478/1478
end value: engine $63,577  judge $63,577
CAGR: engine +37.1%  judge +37.1%   (equity is marked at trade close, the judge daily; same trades)
max DD (closed trades): engine 22.1%  judge 21.5% (daily, intraday open P&L)
net USD per leg engine / judge: yen_buy -5,571/-5,571, yen_short 24,868/24,867, euro_short 34,281/34,281
```

Same trades, same fill prices, same net result per leg as the unmodified judge, so every difference below comes from our settings only. (The drawdown differs because the engine marks equity at trade close and the judge daily.)

## Configuration ("ours", base case)

| Item | Setting |
|---|---|
| Legs | euro_short (EURUSD short 9:00 to 13:00 London, every weekday) and yen_short (USDJPY short 9:55 to 10:30 Tokyo, settlement days). yen_buy off. |
| Stops | author's: 0.5% (yen), 1.0% (euro) from the last closed 5-minute bar |
| Safety switch | author's rule (trade only while the sum of the last 140 / 500 paper results is above zero), paper results charged at OUR all-in cost; also reported with the switch off |
| Account | $10,000 USD, fixed lots, no compounding: 0.1, 0.2, 0.3 standard lot per leg (about 1x, 2x, 3x notional; the legs never overlap in time) |
| Costs, all-in round trip | EURUSD 1.0 pip + 0.2 slippage = 1.2; USDJPY 1.5 + 0.2 = 1.7; stop exits +0.5 pip |
| Fills | 1-minute bars, entry and exit at the open of the bar one minute after the clock time (also 0 and 5 minutes) |
| Periods | out of sample 2021-01-01 to 2026-11-13 (end of data), same excluding 2022, 2023 onward, each calendar year |
| Reference sizing | author's `SIZE_TIMES = 1.0`, compounding, with our costs and delay |

Interpretations made before the run (stated so they can be challenged): "base cost" in rule 4 is the all-in cost
including slippage (1.2 / 1.7 pips, so the bar is 1.8 / 2.55); "max drawdown under 15% of $10,000" is $1,500 measured on
the closed-trade equity curve; the bootstrap rule uses weekly blocks (monthly also shown); the 90% interval is a
bootstrap of the mean (the t-statistic is shown next to it).

## Base case, out of sample 2021-01-01 to 2026-11-13 (safety switch ON)

| Leg / lot | Trades | Net pips/trade [90% CI] | Win | USD/yr | %/yr | Max DD USD (%) | Worst month | Loss streak | Best / worst year USD | Top 5% share |
|---|---|---|---|---|---|---|---|---|---|---|
| euro_short 0.1 | 1025 | +0.49 [-0.63, +1.62] (t=0.7) | 51.3% | +86 | +0.9% | 997 (8.8%) | -170 | 8 | 2022 +775 / 2024 -296 | 521% |
| yen_short 0.1 | 395 | +0.50 [-0.62, +1.59] (t=0.7) | 50.1% | +24 | +0.2% | 224 (2.2%) | -56 | 7 | 2022 +207 / 2026 -91 | 326% |
| portfolio 0.1 | 1420 | +0.50 [-0.34, +1.33] (t=1.0) | 51.0% | +110 | +1.1% | 1,063 (9.2%) | -205 | 9 | 2022 +982 / 2024 -267 | 504% |
| euro_short 0.2 | 1025 | +0.49 [-0.63, +1.63] (t=0.7) | 51.3% | +172 | +1.7% | 1,993 (15.8%) | -340 | 8 | 2022 +1,550 / 2024 -592 | 521% |
| yen_short 0.2 | 395 | +0.50 [-0.62, +1.64] (t=0.7) | 50.1% | +49 | +0.5% | 447 (4.2%) | -112 | 7 | 2022 +413 / 2026 -183 | 326% |
| portfolio 0.2 | 1420 | +0.50 [-0.35, +1.33] (t=1.0) | 51.0% | +221 | +2.2% | 2,126 (16.3%) | -410 | 9 | 2022 +1,964 / 2024 -533 | 504% |
| euro_short 0.3 | 1025 | +0.49 [-0.57, +1.60] (t=0.7) | 51.3% | +258 | +2.6% | 2,990 (21.4%) | -510 | 8 | 2022 +2,325 / 2024 -888 | 521% |
| yen_short 0.3 | 395 | +0.50 [-0.63, +1.59] (t=0.7) | 50.1% | +73 | +0.7% | 671 (6.1%) | -168 | 7 | 2022 +620 / 2026 -274 | 326% |
| portfolio 0.3 | 1420 | +0.50 [-0.37, +1.34] (t=1.0) | 51.0% | +331 | +3.3% | 3,189 (21.9%) | -615 | 9 | 2022 +2,946 / 2024 -800 | 504% |

## Base case, safety switch OFF

| Leg / lot | Trades | Net pips/trade [90% CI] | Win | USD/yr | %/yr | Max DD USD (%) | Worst month | Loss streak | Best / worst year USD | Top 5% share |
|---|---|---|---|---|---|---|---|---|---|---|
| euro_short 0.1 | 1514 | +0.38 [-0.49, +1.28] (t=0.7) | 51.8% | +98 | +1.0% | 1,146 (10.1%) | -170 | 8 | 2022 +850 / 2024 -343 | 652% |
| yen_short 0.1 | 395 | +0.50 [-0.61, +1.58] (t=0.7) | 50.1% | +24 | +0.2% | 224 (2.2%) | -56 | 7 | 2022 +207 / 2026 -91 | 326% |
| portfolio 0.1 | 1909 | +0.40 [-0.34, +1.16] (t=0.9) | 51.4% | +122 | +1.2% | 1,213 (10.5%) | -205 | 9 | 2022 +1,057 / 2024 -314 | 607% |
| euro_short 0.2 | 1514 | +0.38 [-0.54, +1.27] (t=0.7) | 51.8% | +195 | +2.0% | 2,292 (17.9%) | -340 | 8 | 2022 +1,701 / 2024 -686 | 652% |
| yen_short 0.2 | 395 | +0.50 [-0.58, +1.60] (t=0.7) | 50.1% | +49 | +0.5% | 447 (4.2%) | -112 | 7 | 2022 +413 / 2026 -183 | 326% |
| portfolio 0.2 | 1909 | +0.40 [-0.34, +1.16] (t=0.9) | 51.4% | +244 | +2.4% | 2,426 (18.4%) | -410 | 9 | 2022 +2,114 / 2024 -627 | 607% |
| euro_short 0.3 | 1514 | +0.38 [-0.51, +1.28] (t=0.7) | 51.8% | +293 | +2.9% | 3,438 (24.2%) | -510 | 8 | 2022 +2,551 / 2024 -1,030 | 652% |
| yen_short 0.3 | 395 | +0.50 [-0.59, +1.62] (t=0.7) | 50.1% | +73 | +0.7% | 671 (6.1%) | -168 | 7 | 2022 +620 / 2026 -274 | 326% |
| portfolio 0.3 | 1909 | +0.40 [-0.34, +1.17] (t=0.9) | 51.4% | +366 | +3.7% | 3,640 (24.7%) | -615 | 9 | 2022 +3,171 / 2024 -941 | 607% |

## Base case, OOS excl. 2022 (switch ON)

| Leg / lot | Trades | Net pips/trade [90% CI] | Win | USD/yr | %/yr | Max DD USD (%) | Worst month | Loss streak | Best / worst year USD | Top 5% share |
|---|---|---|---|---|---|---|---|---|---|---|
| euro_short 0.1 | 812 | -0.33 [-1.42, +0.79] (t=-0.5) | 50.6% | -56 | -0.6% | 997 (9.5%) | -170 | 8 | 2021 +256 / 2024 -296 | nan% |
| yen_short 0.1 | 324 | -0.27 [-1.45, +0.96] (t=-0.4) | 46.9% | -13 | -0.1% | 224 (2.2%) | -56 | 7 | 2025 +39 / 2026 -91 | nan% |
| portfolio 0.1 | 1136 | -0.31 [-1.18, +0.55] (t=-0.6) | 49.6% | -69 | -0.7% | 1,063 (10.1%) | -205 | 9 | 2021 +212 / 2024 -267 | nan% |
| euro_short 0.2 | 812 | -0.33 [-1.43, +0.82] (t=-0.5) | 50.6% | -111 | -1.1% | 1,993 (18.0%) | -340 | 8 | 2021 +511 / 2024 -592 | nan% |
| yen_short 0.2 | 324 | -0.27 [-1.45, +0.95] (t=-0.4) | 46.9% | -26 | -0.3% | 447 (4.4%) | -112 | 7 | 2025 +77 / 2026 -183 | nan% |
| portfolio 0.2 | 1136 | -0.31 [-1.19, +0.56] (t=-0.6) | 49.6% | -137 | -1.4% | 2,126 (19.2%) | -410 | 9 | 2021 +424 / 2024 -533 | nan% |
| euro_short 0.3 | 812 | -0.33 [-1.43, +0.77] (t=-0.5) | 50.6% | -167 | -1.7% | 2,990 (25.7%) | -510 | 8 | 2021 +767 / 2024 -888 | nan% |
| yen_short 0.3 | 324 | -0.27 [-1.44, +0.94] (t=-0.4) | 46.9% | -39 | -0.4% | 671 (6.5%) | -168 | 7 | 2025 +116 / 2026 -274 | nan% |
| portfolio 0.3 | 1136 | -0.31 [-1.15, +0.54] (t=-0.6) | 49.6% | -206 | -2.1% | 3,189 (27.5%) | -615 | 9 | 2021 +637 / 2024 -800 | nan% |

## Base case, 2023 onward (switch ON)

| Leg / lot | Trades | Net pips/trade [90% CI] | Win | USD/yr | %/yr | Max DD USD (%) | Worst month | Loss streak | Best / worst year USD | Top 5% share |
|---|---|---|---|---|---|---|---|---|---|---|
| euro_short 0.1 | 553 | -0.95 [-2.32, +0.48] (t=-1.1) | 50.5% | -136 | -1.4% | 997 (9.7%) | -170 | 8 | 2026 +8 / 2024 -296 | nan% |
| yen_short 0.1 | 253 | -0.16 [-1.72, +1.34] (t=-0.2) | 46.6% | -5 | -0.1% | 224 (2.2%) | -56 | 7 | 2025 +39 / 2026 -91 | nan% |
| portfolio 0.1 | 806 | -0.70 [-1.79, +0.40] (t=-1.1) | 49.3% | -141 | -1.4% | 1,063 (10.3%) | -205 | 9 | 2025 +4 / 2024 -267 | nan% |
| euro_short 0.2 | 553 | -0.95 [-2.36, +0.51] (t=-1.1) | 50.5% | -272 | -2.7% | 1,993 (18.9%) | -340 | 8 | 2026 +17 / 2024 -592 | nan% |
| yen_short 0.2 | 253 | -0.16 [-1.66, +1.35] (t=-0.2) | 46.6% | -10 | -0.1% | 447 (4.3%) | -112 | 7 | 2025 +77 / 2026 -183 | nan% |
| portfolio 0.2 | 806 | -0.70 [-1.77, +0.38] (t=-1.1) | 49.3% | -282 | -2.8% | 2,126 (20.0%) | -410 | 9 | 2025 +7 / 2024 -533 | nan% |
| euro_short 0.3 | 553 | -0.95 [-2.43, +0.47] (t=-1.1) | 50.5% | -408 | -4.1% | 2,990 (27.5%) | -510 | 8 | 2026 +25 / 2024 -888 | nan% |
| yen_short 0.3 | 253 | -0.16 [-1.67, +1.39] (t=-0.2) | 46.6% | -16 | -0.2% | 671 (6.4%) | -168 | 7 | 2025 +116 / 2026 -274 | nan% |
| portfolio 0.3 | 806 | -0.70 [-1.76, +0.32] (t=-1.1) | 49.3% | -424 | -4.2% | 3,189 (29.1%) | -615 | 9 | 2025 +11 / 2024 -800 | nan% |

## Base case by calendar year, 0.1 lot per leg (switch ON)

| Year | euro_short trades | euro net pips | euro USD | yen_short trades | yen net pips | yen USD | portfolio USD | portfolio % |
|---|---|---|---|---|---|---|---|---|
| 2021 | 259 | +0.99 | +256 | 71 | -0.64 | -44 | +212 | +2.1% |
| 2022 | 213 | +3.64 | +775 | 71 | +4.00 | +207 | +982 | +9.8% |
| 2023 | 251 | -0.81 | -204 | 51 | -0.01 | +3 | -200 | -2.0% |
| 2024 | 175 | -1.69 | -296 | 71 | +0.61 | +29 | -267 | -2.7% |
| 2025 | 34 | -1.03 | -35 | 70 | +0.83 | +39 | +4 | +0.0% |
| 2026 (to Nov 13) | 93 | +0.09 | +8 | 61 | -2.32 | -91 | -83 | -0.8% |

## Fill delay (base costs, OOS), net pips per trade [90% CI] and USD/yr at 0.1 lot

| Delay | Switch | euro_short | yen_short | portfolio USD/yr (0.1 lot) | portfolio max DD (0.3 lot) |
|---|---|---|---|---|---|
| 0 min | on | +1.03 [-0.06, +2.13] n=1025 | +2.50 [+1.33, +3.65] n=395 | +298 | 1,705 (10.9%) |
| 0 min | off | +0.89 [-0.02, +1.78] n=1514 | +2.50 [+1.34, +3.69] n=395 | +347 | 1,705 (10.7%) |
| 1 min | on | +0.49 [-0.62, +1.58] n=1025 | +0.50 [-0.61, +1.58] n=395 | +110 | 3,189 (21.9%) |
| 1 min | off | +0.38 [-0.51, +1.27] n=1514 | +0.50 [-0.60, +1.65] n=395 | +122 | 3,640 (24.7%) |
| 5 min | on | -0.13 [-1.19, +0.95] n=1025 | -0.49 [-1.62, +0.64] n=395 | -48 | 3,941 (31.3%) |
| 5 min | off | -0.16 [-1.07, +0.73] n=1514 | -0.49 [-1.63, +0.64] n=395 | -66 | 4,613 (36.7%) |

## Cost sensitivity (1-minute delay, switch ON, OOS): net pips per trade / USD per year at 0.1 lot

Spread = all-in round trip before slippage; columns = slippage per round trip.


**euro_short**

| Spread | slip 0 | slip 0.2 | slip 0.5 |
|---|---|---|---|
| 0.6 | +0.85 / +205 (n=1420) | +0.47 / +105 (n=1307) | +0.46 / +86 (n=1095) |
| 0.8 | +0.47 / +105 (n=1307) | +0.64 / +126 (n=1166) | +0.30 / +50 (n=979) |
| 1.0 | +0.64 / +126 (n=1166) | +0.49 / +86 (n=1025) | +0.03 / +4 (n=837) |
| 1.2 | +0.49 / +86 (n=1025) | +0.08 / +12 (n=912) | -0.70 / -78 (n=656) |
| 1.5 | +0.03 / +4 (n=837) | -0.70 / -78 (n=656) | -0.42 / -37 (n=511) |

**yen_short**

| Spread | slip 0 | slip 0.2 | slip 0.5 |
|---|---|---|---|
| 1.0 | +1.20 / +59 (n=395) | +1.00 / +49 (n=395) | +0.70 / +34 (n=395) |
| 1.5 | +0.70 / +34 (n=395) | +0.50 / +24 (n=395) | +0.16 / +7 (n=394) |
| 2.0 | +0.16 / +7 (n=394) | -0.05 / -3 (n=365) | -0.39 / -13 (n=303) |
| 3.0 | -0.98 / -27 (n=265) | -1.27 / -35 (n=261) | -1.73 / -49 (n=258) |

**Portfolio, slippage 0.2: % per year at 0.3 lot (max DD % in brackets)**

| EURUSD spread \ USDJPY spread | 1.0 | 1.5 | 2.0 | 3.0 |
|---|---|---|---|---|
| 0.6 | +4.6% (23.6%) | +3.9% (25.3%) | +3.1% (27.1%) | +2.1% (30.1%) |
| 0.8 | +5.3% (19.1%) | +4.5% (20.8%) | +3.7% (22.6%) | +2.7% (25.6%) |
| 1.0 | +4.0% (20.1%) | +3.3% (21.9%) | +2.5% (23.9%) | +1.5% (27.2%) |
| 1.2 | +1.8% (23.6%) | +1.1% (25.6%) | +0.3% (27.7%) | -0.7% (31.3%) |
| 1.5 | -0.9% (24.6%) | -1.6% (25.6%) | -2.4% (27.4%) | -3.4% (31.7%) |

## Author's sizing for reference (SIZE_TIMES 1.0, compounding, two legs, our base costs and delay, OOS)

End $11,714, CAGR +2.7%, max DD (closed trades) 25.5%, trades 1420. Average notional per trade: euro_short $34,363, yen_short $37,626 (about 0.34 and 0.38 lots on average as the account grows).

## Measured-spread scenario (Dukascopy ticks, see Stretch section)

| Leg | Cost used (pips, spread at exit + 0.2 slip) | Trades | Net pips [90% CI] | USD/yr 0.1 lot |
|---|---|---|---|---|
| euro_short | 0.40 | 1493 | +1.15 [+0.24, +2.04] | +291 |
| yen_short | 0.75 | 395 | +1.45 [+0.31, +2.50] | +71 |

## Break-even cost (all-in round trip incl. slippage, pips; stop exits keep +0.5)

| Leg | Base all-in cost | Break-even, switch ON | Break-even, switch OFF | Ratio (ON) |
|---|---|---|---|---|
| euro_short | 1.2 | 1.58 | 1.58 | 1.31x |
| yen_short | 1.7 | 2.11 | 2.20 | 1.24x |

## Block bootstrap of the base case (one year, 20,000 draws, OOS trades, switch ON)

| Lot | Block | P(losing year) | 5th pct annual USD | Median annual USD | 95th pct max DD USD | Median max DD USD |
|---|---|---|---|---|---|---|
| 0.3 | week | 34.8% | -1,059 | +326 | 1,611 | 787 |
| 0.3 | month | 36.8% | -1,162 | +302 | 1,685 | 810 |
| 0.1 | week | 35.5% | -364 | +107 | 540 | 263 |

## GO / NO-GO (rules fixed before the run; base case)

| Rule | Result | Value |
|---|---|---|
| euro_short: (1) net edge >= 0.8 pip OOS | FAIL | +0.49 pips |
| euro_short: (2a) net edge > 0 excl. 2022 | FAIL | -0.33 pips |
| euro_short: (2b) net edge > 0 for 2023 onward | FAIL | -0.95 pips |
| euro_short: (3) 90% CI lower bound > 0 | FAIL | -0.62 pips (bootstrap) |
| euro_short: (4) break-even >= 1.5x base cost (1.80) | FAIL | 1.58 pips (1.31x) |
| yen_short: (1) net edge >= 0.8 pip OOS | FAIL | +0.50 pips |
| yen_short: (2a) net edge > 0 excl. 2022 | FAIL | -0.27 pips |
| yen_short: (2b) net edge > 0 for 2023 onward | FAIL | -0.16 pips |
| yen_short: (3) 90% CI lower bound > 0 | FAIL | -0.63 pips (bootstrap) |
| yen_short: (4) break-even >= 1.5x base cost (2.55) | FAIL | 2.11 pips (1.24x) |
| portfolio: max DD at 0.3 lot < $1,500 (15%) | FAIL | $3,189 (31.9% of $10,000) |
| portfolio: bootstrap P(losing year) < 30% (weekly blocks) | FAIL | 34.8% (monthly blocks 36.8%) |

Leg verdicts: euro_short NO-GO, yen_short NO-GO. Portfolio: NO-GO (needs both legs GO plus the two portfolio rules).

## Information only: fills at the exact clock minute (delay 0), base costs

Not used for the verdict (the base case is fixed at one minute late), shown because it decides the yen leg.

```
euro_short delay 0: OOS 2021-2026: +1.03 [-0.10, +2.17] n=1025; OOS excl. 2022: +0.22 [-0.85, +1.31] n=812; 2023 onward: -0.30 [-1.75, +1.08] n=553; break-even 1.68 pips
yen_short delay 0: OOS 2021-2026: +2.50 [+1.28, +3.71] n=395; OOS excl. 2022: +1.82 [+0.51, +3.11] n=324; 2023 onward: +2.37 [+0.72, +3.97] n=253; break-even 3.89 pips
portfolio delay 0, 0.3 lot: +8.9%/yr, max DD $1,705, P(losing year) 15.1%
portfolio delay 1, 0.3 lot: +3.3%/yr, max DD $3,189, P(losing year) 35.6%
```

## Stretch: measured spreads (Dukascopy ticks)

Dukascopy tick hours used: 47 files, 47 distinct days (random sample of 2021-01 to 2026-11)

Quoted spread in pips at the exact moment (last tick at or before it), and 1 minute later:
| Moment | n | median | mean | 90th pct | max | median 1 min late |
|---|---|---|---|---|---|---|
| euro_short entry (09:00 London) | 9 | 0.30 | 0.36 | 0.50 | 0.50 | 0.30 |
| euro_short exit (13:00 London) | 9 | 0.20 | 0.21 | 0.32 | 0.40 | 0.20 |
| yen_short entry (00:55 UTC, Tokyo fix) | 19 | 0.60 | 0.64 | 1.00 | 1.80 | 0.50 |
| yen_short exit (01:30 UTC) | 10 | 0.55 | 0.92 | 1.17 | 4.50 | 0.60 |

Tokyo fix, settlement days (n=19): mid-price drop after 00:55:00 UTC, in pips (what a short gives up by entering late; + = price already fell):
| Seconds late | 1 | 5 | 15 | 30 | 60 |
|---|---|---|---|---|---|
| mean | -0.18 | +0.39 | +1.03 | +1.94 | +2.92 |
| median | +0.05 | +0.40 | +0.75 | +2.05 | +1.50 |
Max quoted spread within 00:54:00-00:56:00: median 0.90, 90th pct 1.50 pips

The measured-spread scenario (table above, after the author's-sizing line) charges the median Dukascopy spread at the exit moment plus 0.2 slippage, which is the exact round-trip cost of a short on bid prices. It is a lower bound for OANDA Standard.

## How it was run

- **Engine** (`rerun/engine.py`) imports the author's `repo/strategies/claude.py` and uses its own functions for every
  rule: trade list and clock times (`TRADES`, `utc_of`, `minute_of`), settlement days (`settlement_day`), the signal
  test and the switch's paper record (`paper_result`, `cost_bp`, `SWITCH`), and the stop rule. Costs for the switch
  are changed by pointing the module's cost constants at our cost, as the audit's wrappers did. Nothing in `repo/` was
  edited. The engine only decides where fills happen (5-minute bars like the judge, or 1-minute bars with a delay)
  and how costs are charged.
- **Baseline check** (`rerun/baseline_check.py`): the engine set to the author's settings (5-minute fills, all three
  legs, 0.1 pip + $3.50/lot, SIZE_TIMES 2.26, compounding) against the unmodified judge rerun on the same data
  (`results/rerun_baseline/`, identical to the audit's `results/unseen/` trade file).
- **1-minute data** (`rerun/build_m1.py`): the audit's own HistData pipeline with its clock fix (`audit/build_data.py`),
  kept at 1 minute. With zero delay the 1-minute fills equal the 5-minute fills (entry prices identical on every trade;
  15 euro exits differ by one bar on the 2023 data-gap days).
- **Metrics** (`rerun/run_config.py`): pips are net of all costs; USD uses $10 a pip per lot on EURUSD and 1,000 yen a
  pip per lot converted at the exit price on USDJPY. Drawdown is on the closed-trade equity curve from $10,000 (the %
  in the tables is of the running peak). "Top 5% share" is the net profit of the best 5% of trades divided by the total
  net profit: above 100% means the other 95% of trades lose money together; blank when the total is negative.
  Break-even is the all-in cost at which mean net pips is zero, with the switch recharged at that cost. The bootstrap
  draws whole calendar weeks (or months) of base-case P&L, including empty weeks, to build 20,000 one-year paths.

## What I could not do, and caveats

- **Real OANDA spreads at these exact times are unknown.** OANDA does not publish USDJPY or time-of-day spreads; the
  base case uses the agreed assumptions. The Dukascopy measurement is an ECN-style feed and is a floor, not OANDA.
- **Fill latency is modelled in whole minutes.** HistData has no seconds. The tick sample shows how much of the fix
  move goes in the first seconds, but only a demo account can measure OANDA's real fill time and price.
- **Tick sample is small** because the public Dukascopy feed throttled to roughly one file a minute; see the stretch
  section for the count. It was fetched sequentially, one request at a time, with pauses and backoff.
- Same data limits as the audit: HistData has hour-long gaps from February to July 2023 (about 20 yen signals lost),
  data ends 2026-11-13, and the data is bid-only, so the spread is charged as a flat cost per trade.
- Intraday drawdown (open trades marked to market) is not in the fixed-lot numbers; trades last 35 minutes to 4 hours
  and stops are rare (1 stop in the period, on the euro leg), so the difference is small.
- The safety switch can make results non-monotonic in cost (a higher cost switches the euro leg off during bad
  stretches), which is why some cells of the cost grid improve with cost. The switch never rescues the verdict.

## Reproduce

```bash
cd forex && bash audit/run_judge.sh rerun_baseline repo/strategies/claude.py data_histdata --from 2021-01-01
```

```bash
cd forex/rerun && python build_m1.py && python baseline_check.py
```

```bash
cd forex/rerun && python fetch_ticks.py 70 && python -I tick_spreads.py
```

```bash
cd forex/rerun && python run_config.py out/measured_spreads.json && python delay0_info.py && python build_report.py
```

Files: `rerun/` (scripts), `rerun/out/` (`tables.md`, `metrics.csv`, `cost_grid.csv`, `verdict.json`,
`baseline_check.txt`, `tick_spreads.txt`, `measured_spreads.json`, `delay0_info.txt`), `rerun/cache/` (1-minute bars,
signal tables), `raw/dukascopy_ticks/` (tick hours), `results/rerun_baseline/` (judge rerun).
