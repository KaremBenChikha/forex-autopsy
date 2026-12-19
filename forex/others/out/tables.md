
## chatgpt

### Judge, unmodified strategy and judge, OANDA bid data

| Run | End value | %/yr | Max DD | Calmar | Trades |
|---|---|---|---|---|---|
| train claimed | $34,170 | +14.7% | 34.0% | 0.43 | 747 |
| train reproduced | $26,541 | +11.5% | 43.7% | 0.26 | 827 |
| oos claimed | $20,619 | +13.0% | 38.8% | 0.34 | 619 |
| oos reproduced | $22,516 | +14.7% | 41.7% | 0.35 | 621 |
| oos, author sizing, OANDA costs + financing | $16,864 | +9.3% | 43.5% | 0.21 | 621 |

Judge OOS by calendar year (author sizing, compounding): 2021 +31.8%, 2022 +4.0%, 2023 +24.7%, 2024 +20.3%, 2025 +5.6%, 2026 +3.7%

Author's trade size in the OOS run: median 8.3x the account, max 20.3x; 413 of 621 trades exceed OANDA Canada's margin limit for the instrument.

### Measured OANDA spread (ask open minus bid open), 2021-01 to 2026-11

| Instrument | Unit | At this strategy's fill minutes (median) | p90 | n | All hours median | All hours p90 |
|---|---|---|---|---|---|---|
| SPX500_USD | pt | 0.40 | 0.60 | 664 | 0.40 | 0.50 |
| DE30_EUR | pt | 1.50 | 3.00 | 578 | 2.00 | 4.70 |

### Realistic rerun, OOS 2021-01-01 to 2026-11-27, $10,000, fixed $10,000 notional a trade (1x)

| Fill | Cost | Financing | Trades | Net bp/trade [90% CI] | Net pts/trade | Win | Stops | USD/yr | %/yr | Max DD USD (% of $10k) | Financing USD total |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 min late | measured flat spread | on | 621 | +2.0 [-0.8, +4.8] | +1.17 | 52% | 55 | +205 | +2.1% | 651 (6.5%) | 0 |
| 0 min late | candle bid/ask | on | 621 | +1.9 [-0.9, +4.8] | +1.04 | 52% | 55 | +201 | +2.0% | 670 (6.7%) | 0 |
| 0 min late | measured flat spread | off | 621 | +2.0 [-0.8, +4.8] | +1.17 | 52% | 55 | +205 | +2.1% | 651 (6.5%) | 0 |
| 1 min late | measured flat spread | on | 621 | +2.5 [-0.3, +5.3] | +1.85 | 52% | 55 | +264 | +2.6% | 565 (5.7%) | 0 |
| 1 min late | candle bid/ask | on | 621 | +2.4 [-0.3, +5.2] | +1.69 | 53% | 55 | +257 | +2.6% | 585 (5.9%) | 0 |
| 1 min late | measured flat spread | off | 621 | +2.5 [-0.3, +5.3] | +1.85 | 52% | 55 | +264 | +2.6% | 565 (5.7%) | 0 |
| 5 min late | measured flat spread | on | 621 | +1.5 [-1.2, +4.3] | +0.66 | 52% | 56 | +156 | +1.6% | 659 (6.6%) | 0 |
| 5 min late | candle bid/ask | on | 621 | +1.4 [-1.3, +4.3] | +0.49 | 52% | 56 | +149 | +1.5% | 683 (6.8%) | 0 |
| 5 min late | measured flat spread | off | 621 | +1.5 [-1.2, +4.3] | +0.66 | 52% | 56 | +156 | +1.6% | 659 (6.6%) | 0 |

Base case (1 minute late, measured flat spread, financing on) by market:

| Instrument | Trades | Net bp/trade | Net pts/trade | USD total |
|---|---|---|---|---|
| DE30_EUR | 289 | +0.9 | +2.03 | +271 |
| SPX500_USD | 332 | +3.9 | +1.69 | +1,289 |

Base case by calendar year (of exit):

| Year | Trades | Net bp/trade | USD | % of $10k | of which financing USD |
|---|---|---|---|---|---|
| 2021 | 101 | +3.5 | +349 | +3.5% | -0 |
| 2022 | 107 | +1.3 | +138 | +1.4% | -0 |
| 2023 | 93 | +4.9 | +456 | +4.6% | -0 |
| 2024 | 98 | +0.0 | +4 | +0.0% | -0 |
| 2025 | 124 | +2.5 | +316 | +3.2% | -0 |
| 2026 | 98 | +3.0 | +297 | +3.0% | -0 |

Cost grid (1 min late, financing on): flat spread as a multiple of the measured one -> USD total over the period: 0x +2,052, 0.5x +1,807, 1x +1,560, 2x +1,072, 3x +538, 5x -454, 8x -1,932, 12x -4,251, 20x -8,430

Break-even: 4.084892256841935 x the measured spread (all instruments scaled together).
- SPX500_USD: break-even 5.98x = 2.39 pt (measured 0.40)
- DE30_EUR: break-even 2.13x = 3.19 pt (measured 1.50)

## gemini

### Judge, unmodified strategy and judge, OANDA bid data

| Run | End value | %/yr | Max DD | Calmar | Trades |
|---|---|---|---|---|---|
| train claimed | $229,104 | +41.8% | 34.0% | 1.23 | 921 |
| train reproduced | $88,845 | +27.5% | 55.4% | 0.50 | 973 |
| oos claimed | $85,956 | +43.9% | 55.9% | 0.79 | 713 |
| oos reproduced | $52,941 | +32.6% | 61.3% | 0.53 | 725 |
| oos, author sizing, OANDA costs + financing | $28,161 | +19.2% | 68.4% | 0.28 | 725 |

Judge OOS by calendar year (author sizing, compounding): 2021 -3.9%, 2022 -34.1%, 2023 +14.9%, 2024 +13.3%, 2025 +257.5%, 2026 +79.7%

Author's trade size in the OOS run: median 2.2x the account, max 5.2x; 0 of 725 trades exceed OANDA Canada's margin limit for the instrument.

### Measured OANDA spread (ask open minus bid open), 2021-01 to 2026-11

| Instrument | Unit | At this strategy's fill minutes (median) | p90 | n | All hours median | All hours p90 |
|---|---|---|---|---|---|---|
| SPX500_USD | pt | 0.60 | 0.70 | 444 | 0.40 | 0.50 |
| JP225_USD | pt | 18.00 | 42.00 | 468 | 8.00 | 17.00 |
| XAU_USD | USD/oz | 0.64 | 1.65 | 538 | 0.36 | 0.74 |

### Realistic rerun, OOS 2021-01-01 to 2026-11-27, $10,000, fixed $10,000 notional a trade (1x)

| Fill | Cost | Financing | Trades | Net bp/trade [90% CI] | Net pts/trade | Win | Stops | USD/yr | %/yr | Max DD USD (% of $10k) | Financing USD total |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 min late | measured flat spread | on | 725 | +15.0 [+5.6, +24.3] | +30.80 | 56% | 20 | +1,394 | +13.9% | 4,825 (48.2%) | 2,623 |
| 0 min late | candle bid/ask | on | 725 | +13.6 [+4.2, +22.8] | +26.92 | 56% | 20 | +1,220 | +12.2% | 5,198 (52.0%) | 2,623 |
| 0 min late | measured flat spread | off | 725 | +15.0 [+5.6, +24.3] | +30.80 | 58% | 20 | +1,838 | +18.4% | 4,122 (41.2%) | 0 |
| 1 min late | measured flat spread | on | 725 | +14.1 [+4.7, +23.5] | +29.69 | 55% | 21 | +1,281 | +12.8% | 5,527 (55.3%) | 2,623 |
| 1 min late | candle bid/ask | on | 725 | +13.8 [+4.4, +23.2] | +28.80 | 56% | 21 | +1,248 | +12.5% | 5,434 (54.3%) | 2,623 |
| 1 min late | measured flat spread | off | 725 | +14.1 [+4.7, +23.5] | +29.69 | 58% | 21 | +1,725 | +17.3% | 4,823 (48.2%) | 0 |
| 5 min late | measured flat spread | on | 725 | +14.4 [+5.1, +24.0] | +29.24 | 56% | 21 | +1,326 | +13.3% | 5,393 (53.9%) | 2,623 |
| 5 min late | candle bid/ask | on | 725 | +14.6 [+5.3, +24.2] | +29.31 | 56% | 21 | +1,351 | +13.5% | 5,178 (51.8%) | 2,623 |
| 5 min late | measured flat spread | off | 725 | +14.4 [+5.1, +24.0] | +29.24 | 57% | 21 | +1,770 | +17.7% | 4,690 (46.9%) | 0 |

Base case (1 minute late, measured flat spread, financing on) by market:

| Instrument | Trades | Net bp/trade | Net pts/trade | USD total |
|---|---|---|---|---|
| JP225_USD | 234 | +12.7 | +78.03 | +2,150 |
| SPX500_USD | 222 | +19.1 | +10.15 | +3,420 |
| XAU_USD | 269 | +11.1 | +3.77 | +1,995 |

Base case by calendar year (of exit):

| Year | Trades | Net bp/trade | USD | % of $10k | of which financing USD |
|---|---|---|---|---|---|
| 2021 | 119 | -1.5 | -553 | -5.5% | -380 |
| 2022 | 133 | -10.1 | -1,829 | -18.3% | -487 |
| 2023 | 123 | +6.9 | +396 | +4.0% | -447 |
| 2024 | 123 | +5.6 | +216 | +2.2% | -477 |
| 2025 | 115 | +52.6 | +5,612 | +56.1% | -434 |
| 2026 | 112 | +36.8 | +3,723 | +37.2% | -398 |

Cost grid (1 min late, financing on): flat spread as a multiple of the measured one -> USD total over the period: 0x +9,810, 0.5x +8,687, 1x +7,565, 2x +5,322, 3x +3,080, 5x -1,397, 8x -8,098, 12x -17,007, 20x -34,736

Break-even: 4.376129079918263 x the measured spread (all instruments scaled together).
- SPX500_USD: break-even 13.58x = 8.15 pt (measured 0.60)
- JP225_USD: break-even 2.74x = 49.32 pt (measured 18.00)
- XAU_USD: break-even 3.72x = 2.39 USD/oz (measured 0.64)

## grok

### Judge, unmodified strategy and judge, OANDA bid data

| Run | End value | %/yr | Max DD | Calmar | Trades |
|---|---|---|---|---|---|
| train claimed | $26,220 | +11.4% | 18.6% | 0.61 | 187 |
| train reproduced | $25,414 | +10.9% | 18.6% | 0.59 | 192 |
| oos claimed | $20,811 | +13.2% | 14.3% | 0.92 | 130 |
| oos reproduced | $20,811 | +13.2% | 14.3% | 0.92 | 130 |
| oos, author sizing, OANDA costs + financing | $15,558 | +7.8% | 16.6% | 0.47 | 130 |

Judge OOS by calendar year (author sizing, compounding): 2021 +21.4%, 2022 -11.8%, 2023 +35.6%, 2024 +20.4%, 2025 +14.6%, 2026 +3.9%

Author's trade size in the OOS run: median 0.7x the account, max 1.0x; 0 of 130 trades exceed OANDA Canada's margin limit for the instrument.

### Measured OANDA spread (ask open minus bid open), 2021-01 to 2026-11

| Instrument | Unit | At this strategy's fill minutes (median) | p90 | n | All hours median | All hours p90 |
|---|---|---|---|---|---|---|
| NAS100_USD | pt | 0.80 | 1.30 | 260 | 1.70 | 2.50 |

### Realistic rerun, OOS 2021-01-01 to 2026-11-27, $10,000, fixed $10,000 notional a trade (1x)

| Fill | Cost | Financing | Trades | Net bp/trade [90% CI] | Net pts/trade | Win | Stops | USD/yr | %/yr | Max DD USD (% of $10k) | Financing USD total |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 min late | measured flat spread | on | 130 | +74.4 [+15.9, +136.1] | +116.39 | 47% | 0 | +902 | +9.0% | 1,822 (18.2%) | 2,911 |
| 0 min late | candle bid/ask | on | 130 | +73.8 [+15.2, +135.4] | +115.17 | 47% | 0 | +892 | +8.9% | 1,832 (18.3%) | 2,911 |
| 0 min late | measured flat spread | off | 130 | +74.4 [+15.9, +136.1] | +116.39 | 49% | 0 | +1,394 | +13.9% | 1,563 (15.6%) | 0 |
| 1 min late | measured flat spread | on | 130 | +73.6 [+14.9, +135.7] | +114.94 | 48% | 0 | +904 | +9.0% | 1,806 (18.1%) | 2,911 |
| 1 min late | candle bid/ask | on | 130 | +73.6 [+14.9, +135.6] | +114.87 | 48% | 0 | +904 | +9.0% | 1,804 (18.0%) | 2,911 |
| 1 min late | measured flat spread | off | 130 | +73.6 [+14.9, +135.7] | +114.94 | 49% | 0 | +1,397 | +14.0% | 1,546 (15.5%) | 0 |
| 5 min late | measured flat spread | on | 130 | +72.9 [+14.4, +136.2] | +113.23 | 48% | 0 | +895 | +9.0% | 1,858 (18.6%) | 2,911 |
| 5 min late | candle bid/ask | on | 130 | +72.9 [+14.4, +136.2] | +113.18 | 48% | 0 | +896 | +9.0% | 1,856 (18.6%) | 2,911 |
| 5 min late | measured flat spread | off | 130 | +72.9 [+14.4, +136.2] | +113.23 | 49% | 0 | +1,388 | +13.9% | 1,599 (16.0%) | 0 |

Base case (1 minute late, measured flat spread, financing on) by market:

| Instrument | Trades | Net bp/trade | Net pts/trade | USD total |
|---|---|---|---|---|
| NAS100_USD | 130 | +73.6 | +114.94 | +5,339 |

Base case by calendar year (of exit):

| Year | Trades | Net bp/trade | USD | % of $10k | of which financing USD |
|---|---|---|---|---|---|
| 2021 | 18 | +131.9 | +1,175 | +11.8% | -596 |
| 2022 | 17 | -95.6 | -1,123 | -11.2% | -113 |
| 2023 | 22 | +130.7 | +1,806 | +18.1% | -481 |
| 2024 | 14 | +190.9 | +1,780 | +17.8% | -532 |
| 2025 | 19 | +158.1 | +1,797 | +18.0% | -712 |
| 2026 | 40 | +6.8 | -96 | -1.0% | -476 |

Cost grid (1 min late, financing on): flat spread as a multiple of the measured one -> USD total over the period: 0x +5,381, 0.5x +5,360, 1x +5,339, 2x +5,298, 3x +5,257, 5x +5,174, 8x +5,051, 12x +4,886, 20x +4,556

Break-even: >20 x the measured spread (all instruments scaled together).
- NAS100_USD: break-even >20x (measured 0.80)
