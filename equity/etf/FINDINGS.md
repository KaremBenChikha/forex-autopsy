**NOTHING PASSES: buy the index.** No tactical ETF allocation in this family beats SPY buy and hold under the protocol: 61 variants were tested, 1 passed validation (by 0.008 Sharpe, at IBKR only), and it failed the holdout (Sharpe 0.22 vs SPY 0.40). Put the $10,000 in the index plan.

Session: equity-lab/etf, 2026-12-18. Research only: no broker account, no order, no key was touched. Code in `src/`, every evaluated variant in `trials.csv` (265 rows incl. 9 reruns after a bug fix, 61 unique variants), holdout runs in `holdout_log.csv` (each variant once), the holdout set was declared in `holdout_declaration.txt` before any holdout run. Full idea table in section 5 (also `table.md`).

## 1. Short answer

- **The verdict.** All 54 pre-planned variants (plus 7 robustness variants of the one validation pass) were run on DESIGN (start of data to 2015). 26 passed there at IBKR costs (5 in all three cost regimes), mostly because 2008 sits inside the design period and every defensive rule looks brilliant through a 55% SPY drawdown. On VALIDATION (2016-2021) 15 of the 16 design survivors failed, and the one that passed (R3, inverse-volatility SPY/TLT/GLD) passed by a hair. On HOLDOUT (2022-2026-12-17) all six of the declared set failed, R3 included.
- **Why the family fails now.** Since 2009 US equity drawdowns have been short and V-shaped (2011, 2018, 2020, 2022 partly, 2025). Trend and volatility filters exit after the fall and re-enter after the rebound, so they pay the drawdown and miss the recovery. In 2022 the usual hedge failed too: long Treasuries fell 31% with stocks, so risk parity and dual momentum (which hide in TLT or AGG) gave no protection.
- **Significance.** The best out-of-sample Sharpe improvement over SPY across 2016-2026 is R3 at -0.04 (bootstrap p 0.52 for "better than SPY"). After a Bonferroni haircut for 61 trials every p is 1.00. Nothing is close to significant.
- **What $10,000 in SPY looked like historically** (rolling windows 1993-2026, total return, before tax): 1 year p10/p50/p90 = $8,900 / $11,400 / $13,000 (worst $5,700); 5 years $9,500 / $17,200 / $24,100 (worst $7,100). Future returns can be lower than this sample, which includes one of the best decades in US equity history.
- **Costs are not what kills it.** At IBKR the cost drag of every unlevered idea is 0.02-0.5% a year. At Wealthsimple without a USD account (1.5% FX on every buy and every sell) the drag is 0.7-14% a year (median 2.8%) and almost every tactical idea fails by that alone. These ideas fail on the gross return, before costs.

## 2. Method (how to break it)

- **Data.** Yahoo daily OHLC with Adj Close (yfinance 1.9.0, pulled 2026-12-18) for 44 tickers, FRED DTB3, DFF, BAA10Y, T10Y3M, T10Y2Y. Cached in `../data/` (`yf_*.csv`, `fred_*.csv`, written by `src/fetch.py`). Only ETFs that existed at each date: a variant starts when all its ETFs have enough history for its lookback, and benchmarks are run over the identical dates. No backfilled proxies in any headline row; the only proxy run is the labelled leveraged check in section 8.
- **Timing.** Signals use adjusted closes up to the signal day t. Trades execute at the CLOSE of the next session t+1 (market-on-close). Never the same close.
- **Account.** $10,000 start in every period (each period is a fresh run), whole shares sized from the real (unadjusted) close, orders smaller than 2% of NAV skipped except full exits, sells before buys. Not liquidated at the end (same for benchmarks).
- **Costs, verified on the brokers' own pages 2026-12-18:**
  - IBKR Pro Fixed, US stocks/ETFs: USD 0.005 a share, minimum USD 1.00, maximum 1% of trade value (interactivebrokers.ca/en/pricing/commissions-stocks.php). CAD to USD conversion 0.20 bp, minimum USD 2.00, charged once (interactivebrokers.com/en/pricing/commissions-spot-currencies.php). Margin USD up to 100k: benchmark + 1.5% (5.64% on the page); idle cash pays benchmark - 0.5% (interactivebrokers.com/en/trading/margin-rates.php).
  - Wealthsimple (wealthsimple.com/en-ca/pricing, "as of December 10, 2026"): $0 commission; 1.5% FX on each US-listed trade in a CAD account (regime WS_CAD: 1.5% on every buy and every sell); USD account USD 10/month on Core (free on Premium from $100k), conversion 1.5% under $10,000 and 1.0% from $10,000 (regime WS_USD: 1.0% once on the $10,000 plus $10 a month).
  - Plus on every order: half a typical bid-ask spread (1 bp for the most liquid ETFs, 2 bp others, 3 bp leveraged, doubled before 2010, floored at half a penny) and 2 bp slippage.
- **Cash** earns 3-month T-bill - 0.5% (floored at 0). Caveat for the live account: IBKR pays no interest on the first USD 10,000 and pro-rates below USD 100k NAV, so at $10,000 idle cash earns about nothing; a live version would have to park cash in BIL or SGOV. This favours the tactical strategies (they sit in cash, SPY does not), so the headline is generous to them.
- **Borrowing** (O8, V2, R2, R4 leveraged rows) pays Fed funds + 1.5%. Not allowed in a TFSA.
- **Metrics.** Sharpe = mean daily excess return over the T-bill / std x sqrt(252). Turnover = one-way traded value / mean NAV / year. Cost drag = all costs paid / mean NAV / year.
- **Pass rule per period** (vs SPY in the same regime, same dates): A = Sharpe >= SPY + 0.2 AND |MaxDD| <= 2/3 |SPY MaxDD|; B = CAGR >= SPY AND |MaxDD| <= |SPY MaxDD|; F = neither.
- **Bias that remains, in the strategies' favour:** the ETF menu (TLT, GLD, sectors, SCZ) was picked in 2026 knowing they survived and became liquid; the famous rules (10-month SMA, GEM, HFEA) were published after seeing data that overlaps my design period. Neither helped them out of sample.

## 3. The ideas and their economic story (stated before testing)

| Fam | Idea | Economic story | Variants |
|---|---|---|---|
| 1 | Time-series trend, 1/N over a multi-asset set (G5 = SPY EFA IEF VNQ DBC; G9 = SPY IWM EFA EEM IEF TLT GLD DBC VNQ), each sleeve in when above its 10-month SMA (or 200-day SMA, 12-month return above bills, 3/6/12-month blend), else cash or IEF | Investors under-react to news and then herd; risk premia vary slowly, so a falling market keeps falling for months (Moskowitz, Ooi, Pedersen 2012; Faber 2007). | T1-T6, 10 |
| 2 | Dual momentum GEM (SPY vs EFA 12-month, absolute test vs bills, else AGG); accelerating dual momentum (avg 1/3/6-month, SPY vs SCZ or EFA, else TLT); sector rotation top 3 of 9 SPDRs; multi-asset top 3 of G9 | Cross-sectional momentum: winners keep winning for 3-12 months (Jegadeesh-Titman; Antonacci 2014), plus the trend story for the absolute leg. | M1-M4, 10 |
| 3 | Volatility targeting SPY (60-day vol, 12% or 15% target, cap 1.0 or 1.5x); inverse-volatility risk parity (RP7 = SPY EFA IEF TLT GLD DBC VNQ; SPY/TLT/GLD), with vol target, leverage up to 1.5x, trend filter | Volatility clusters and high-volatility periods have poor risk-adjusted returns (Moreira-Muir 2017); leverage-constrained investors overpay for high-beta assets, so a levered low-risk mix earns more per unit of risk (Asness-Frazzini-Pedersen 2012). | V1-V3, R1-R4, 9 |
| 4 | Defensive overlays on SPY: 10-month SMA (7, 13), 200-day SMA checked daily or weekly, 12-month absolute momentum, realised-vol cap, BAA-10y credit spread above its 6-month mean, 10y-3m curve inversion, risk-off to cash or IEF, one 1.5x margin version | Recessions and credit stress announce themselves in prices and spreads before the worst of a bear market; a filter that sidesteps the left tail raises Sharpe even if it lowers CAGR. | O1-O8, 14 |
| 5 | Combinations: 1/3 trend + 1/3 GEM + 1/3 trend-filtered risk parity; SPY trend + vol target; trend-filtered 60/40 (SPY/IEF); SPY trend (off to IEF) + GEM | Imperfectly correlated rules diversify each other's whipsaws; fewer parameters per unit of diversification. | C1-C4, 4 |
| 6 LEV | Leveraged ETFs (separate, labelled): HFEA 55/45 UPRO/TMF quarterly; HFEA with SPY 200-day or 10-month filter on the UPRO sleeve; SSO or UPRO with SPY trend filter, else cash; UPRO buy and hold | Leverage on a positive-Sharpe asset raises CAGR when volatility is low; the trend filter avoids the volatility decay of high-volatility bear markets; long Treasuries hedge equity crashes (true 1982-2021). | L1-L5, 7 |

Total: 54 planned variants, plus 7 robustness variants of R3 (rebalance day shifted 3, 5, 10, 15 trading days before month end and 3 days after; vol lookback 42 and 78 days). Trial count for the haircut: **61**.

## 4. Summary: the declared holdout set (IBKR costs)

CAGR / Sharpe / MaxDD. Validation 2016-01-04 to 2021-12-31; holdout 2022-01-03 to 2026-12-17. Pass: A or B per section 2 rules, F = fail; shown IBKR / WS-CAD / WS-USD.

| Variant | Design | Validation | Holdout | Pass V | Pass H | Trades/yr | Cost drag IBKR / WS-CAD / WS-USD (holdout) |
|---|---|---|---|---|---|---|---|
| **SPY buy and hold** | per row's dates | 17.4% / 0.94 / -33.4% | 9.7% / 0.40 / -23.4% | | | 0.2 | 0.0 / 0.25 / 1.2 |
| 60/40 SPY/AGG yearly | | 12.0% / 1.05 / -20.5% | 6.0% / 0.23 / -19.9% | | | 2 | small |
| T-bills - 0.5% | | 0.6% | 3.5% | | | 0 | 0 |
| R3 inverse-vol SPY/TLT/GLD (nearest miss) | 9.2% / 0.93 / -13.4% (SPY 7.5 / 0.40 / -54.7) | 10.4% / **1.15** / -13.6% | 5.8% / 0.22 / -21.4% | A / F / F | F / F / F | 17 | 0.2 / 1.6 / 1.4 |
| C3 trend-filtered 60/40 | 6.3% / 0.71 / -9.5% | 8.6% / 1.03 / -11.8% | 1.7% / -0.27 / -17.4% | F / F / F | F / F / F | 6.7 | 0.1 / 3.9 / 1.6 |
| O1 SPY 10-month SMA, else cash | 10.2% / 0.61 / -20.9% (from 1994) | 12.2% / 0.89 / -20.7% | 3.1% / -0.01 / -25.5% | F / F / F | F / F / F | 2.6 | 0.1 / 3.8 / 1.5 |
| M2 accelerating dual momentum SPY/SCZ/TLT | 15.1% / 0.89 / -19.4% (from 2008-07) | 15.0% / 0.93 / -15.7% | 6.3% / 0.22 / -31.5% | F / F / F | F / F / F | 7.1 | 0.3 / 11.2 / 1.6 |
| L1 HFEA 55/45 UPRO/TMF (LEVERAGED) | 39.2% / 1.55 / -21.0% (2010-2015 only) | (not run: failed design) | -9.9% / -0.22 / **-69.2%** | - | F / F / F | 7.1 | 0.2 / 1.2 / 2.7 |
| L2 HFEA + SPY 10-month filter (LEVERAGED) | 20.6% / 0.95 / -28.6% | (not run) | -17.5% / -0.65 / **-71.0%** | - | F / F / F | 14.3 | 0.4 / 3.6 / 3.3 |

Other validation results of design survivors (all F): GEM 12m 11.0% / 0.65 / -33.5%; sector top-3 with trend 10.3% / 0.70; G9 top-3 13612 11.2% / 0.85 / -17.8%; RP7 7.2% / 0.98 / -14.8%; RP7 with trend 5.2% / 0.88 / -4.8%; SPY SMA off to IEF 13.3% / 0.95; SPY 12-month abs. momentum 11.3% / 0.67; vol target 1.5x 13.6% / 0.75; SPY trend + vol target 10.4% / 0.83; SPY trend + GEM 12.3% / 0.87; SPY trend at 1.5x margin 16.9% / 0.86 / -30.6%; SSO with trend 21.2% / 0.84 / -39.2%.

### Calendar-year returns, % (IBKR costs; 2026 to Dec 17)

| Year | SPY | R3 RP SPY/TLT/GLD | C3 trend 60/40 | O1 SPY SMA10 | M2 ADM | L1 HFEA | L2 HFEA+filter |
|---|---|---|---|---|---|---|---|
| 2016 | 13.4 | 7.5 | 4.4 | 5.6 | 2.3 | 21.0 | 7.8 |
| 2017 | 21.4 | 15.0 | 12.3 | 21.5 | 27.0 | 48.1 | 48.6 |
| 2018 | -4.5 | -1.5 | -2.4 | -6.3 | 7.0 | -13.1 | -16.1 |
| 2019 | 30.9 | 18.2 | 8.5 | 8.5 | 10.7 | 76.5 | 31.0 |
| 2020 | 18.2 | 18.9 | 15.4 | 18.8 | 24.1 | 80.6 | 53.5 |
| 2021 | 28.5 | 5.8 | 14.8 | 28.7 | 21.2 | 40.1 | 37.0 |
| **2022** | **-17.8** | -14.2 | -12.8 | -20.6 | -23.0 | **-63.1** | **-60.7** |
| **2023** | **25.0** | 13.8 | 2.8 | 8.3 | 18.9 | 29.4 | 1.5 |
| 2024 | 24.0 | 14.1 | 12.9 | 24.9 | 16.9 | 12.6 | 10.8 |
| 2025 | 17.2 | 21.1 | 8.6 | 11.7 | 20.4 | 17.4 | 11.1 |
| 2026 | 6.2 | -1.7 | -1.1 | -3.1 | 5.4 | -5.2 | -21.0 |

### Crash and recovery windows, % (IBKR)

| Window | SPY | R3 | C3 | O1 | M2 | L1 | L2 |
|---|---|---|---|---|---|---|---|
| 2020-02-19 to 03-23 (COVID fall) | -33.4 | -7.7 | -2.8 | -8.7 | -1.5 | -24.7 | -1.3 |
| 2020-03-23 to 08-31 (V recovery) | +56.7 | +21.3 | +9.2 | +14.7 | +12.4 | +87.0 | +19.6 |
| 2022-01-03 to 10-12 (stocks and bonds fall) | -23.4 | -19.2 | -10.3 | -16.3 | -25.6 | -65.7 | -56.0 |
| 2022-10-12 to 2023-12-29 (recovery) | +34.2 | +20.8 | 0.0 | +2.8 | +23.1 | +39.2 | -9.6 |
| 2025-02-19 to 04-08 (tariff fall) | -18.0 | -4.6 | -4.9 | -8.2 | -16.8 | -29.4 | -13.9 |
| 2025-04-08 to 12-31 (recovery) | +36.9 | +20.6 | +11.0 | +16.3 | +38.3 | +55.0 | +20.2 |

Reading: the filters do cut the falls (O1 lost 8.7% vs 33.4% in 2020), but they then catch about a quarter of the rebound. After 2022 the trend filters were whipsawed twice (they re-entered in early 2023 after part of the rally, O1 made +2.8% while SPY made +34%). 2022 is the case the family promised to handle and did not: bonds fell with stocks, so every bond-based hedge (TLT in R3 and M2, AGG in GEM, IEF in C3) lost money while trend signals were still catching up. HFEA lost 63% in 2022 and is still 69% below its 2021 peak in the holdout.

## 5. Every idea: full table

All 54 planned variants, every period that was run (validation only for design survivors, holdout only for the declared set). Headline metrics at IBKR costs; cost drag and pass shown for all three regimes. Rule: A = Sharpe >= SPY + 0.2 and |DD| <= 2/3 SPY's; B = CAGR >= SPY and |DD| <= SPY's; F = fail. Benchmarks over identical dates (60/40 marked * uses VBMFX, the Vanguard total bond index fund, as bond leg before AGG existed). Family 6 rows are LEVERAGED ETFs. Turnover is one-way per year. Robustness rows for R3 are in `trials.csv` (`R3_rp_spy_tlt_gld__rb_*`) and in section 6.

| Variant | Fam | Period (dates) | CAGR % | Vol % | Sharpe | MaxDD % | Turnover/yr | Trades/yr | Cost drag %/yr IBKR / WS-CAD / WS-USD | Pass IBKR / WS-CAD / WS-USD | SPY CAGR / Sharpe / DD | 60/40 CAGR / Sharpe / DD | T-bill CAGR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1_g5_sma10 | 1 | design (2007-03..2015-12) | 3.3 | 9.2 | 0.33 | -14.3 | 0.85 | 11.2 | 0.2 / 2.7 / 1.2 | F / F / F | 6.5 / 0.37 / -55.1 | 6.1 / 0.51 / -33.5 | 0.5 |
| T1_g5_sma13 | 1 | design (2007-04..2015-12) | 3.5 | 8.6 | 0.38 | -12.4 | 0.83 | 10.6 | 0.1 / 2.6 / 1.2 | F / F / F | 6.4 / 0.37 / -55.0 | 6.0 / 0.50 / -33.8 | 0.4 |
| T1_g5_sma7 | 1 | design (2007-03..2015-12) | 4.6 | 9.0 | 0.48 | -10.9 | 1.12 | 13.7 | 0.2 / 3.5 / 1.1 | F / F / F | 6.5 / 0.37 / -55.1 | 6.1 / 0.51 / -33.5 | 0.5 |
| T2_g5_d200 | 1 | design (2007-03..2015-12) | 3.1 | 9.2 | 0.31 | -16.9 | 0.80 | 10.8 | 0.2 / 2.5 / 1.2 | F / F / F | 6.5 / 0.37 / -55.1 | 6.1 / 0.51 / -33.5 | 0.5 |
| T2_g5_d200_W | 1 | design (2007-03..2015-12) | 3.4 | 8.5 | 0.36 | -16.3 | 1.77 | 21.3 | 0.3 / 5.5 / 1.2 | F / F / F | 6.8 / 0.38 / -54.7 | 6.2 / 0.51 / -33.9 | 0.5 |
| T3_g5_tsmom12 | 1 | design (2007-03..2015-12) | 5.2 | 9.2 | 0.53 | -14.8 | 0.54 | 8.1 | 0.1 / 1.7 / 1.1 | F / F / F | 6.5 / 0.37 / -55.1 | 6.1 / 0.51 / -33.5 | 0.5 |
| T4_g9_sma10 | 1 | design (2007-03..2015-12) | 3.4 | 8.7 | 0.36 | -11.8 | 0.90 | 19.2 | 0.2 / 2.8 / 1.2 | F / F / F | 6.5 / 0.37 / -55.1 | 6.1 / 0.51 / -33.5 | 0.5 |
| T5_g5_sma10_offIEF | 1 | design (2007-03..2015-12) | 5.3 | 9.8 | 0.51 | -13.9 | 1.24 | 13.4 | 0.2 / 3.9 / 1.1 | F / F / F | 6.5 / 0.37 / -55.1 | 6.1 / 0.51 / -33.5 | 0.5 |
| T6_g5_blend | 1 | design (2007-03..2015-12) | 4.0 | 8.1 | 0.45 | -10.6 | 0.87 | 23.8 | 0.3 / 2.7 / 1.2 | F / F / F | 6.5 / 0.37 / -55.1 | 6.1 / 0.51 / -33.5 | 0.5 |
| T6_g9_blend | 1 | design (2007-03..2015-12) | 4.5 | 7.7 | 0.54 | -7.8 | 0.90 | 43.0 | 0.4 / 2.8 / 1.1 | F / F / F | 6.5 / 0.37 / -55.1 | 6.1 / 0.51 / -33.5 | 0.5 |
| M1_gem12 | 2 | design (2004-11..2015-12) | 9.3 | 15.4 | 0.57 | -22.5 | 1.36 | 2.4 | 0.1 / 4.0 / 0.8 | B / F / B | 7.6 / 0.40 / -55.2 | 6.6 / 0.52 / -33.3 | 1.1 |
| M1_gem12 | 2 | valid (2016-01..2021-12) | 11.0 | 16.8 | 0.65 | -33.5 | 1.22 | 2.8 | 0.1 / 4.0 / 1.2 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| M1_gem6 | 2 | design (2004-05..2015-12) | 8.5 | 13.6 | 0.57 | -18.2 | 2.86 | 5.9 | 0.2 / 9.3 / 0.9 | B / F / B | 7.4 / 0.40 / -55.1 | 6.6 / 0.52 / -33.5 | 1.1 |
| M1_gem9 | 2 | design (2004-08..2015-12) | 5.9 | 14.6 | 0.38 | -26.3 | 2.01 | 4.1 | 0.2 / 6.3 / 1.0 | F / F / F | 7.7 / 0.41 / -55.2 | 6.7 / 0.53 / -33.6 | 1.1 |
| M2_adm_spy_efa_tlt | 2 | design (2003-03..2015-12) | 14.1 | 16.2 | 0.82 | -19.5 | 2.98 | 5.8 | 0.2 / 9.1 / 0.6 | A / F / A | 9.3 / 0.49 / -55.0 | 7.6 / 0.64 / -33.8* | 1.0 |
| M2_adm_spy_scz_tlt | 2 | design (2008-07..2015-12) | 15.1 | 17.4 | 0.89 | -19.4 | 2.92 | 6.3 | 0.2 / 9.6 / 0.9 | A / F / A | 8.6 / 0.48 / -46.7 | 7.3 / 0.61 / -29.1 | 0.0 |
| M2_adm_spy_scz_tlt | 2 | valid (2016-01..2021-12) | 15.0 | 15.4 | 0.93 | -15.7 | 4.18 | 8.8 | 0.3 / 13.7 / 1.3 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| M2_adm_spy_scz_tlt | 2 | holdout (2022-01..2026-12) | 6.3 | 16.1 | 0.22 | -31.5 | 3.41 | 7.1 | 0.3 / 11.2 / 1.6 | F / F / F | 9.7 / 0.40 / -23.4 | 6.0 / 0.23 / -19.9 | 3.5 |
| M3_sect_top3_121 | 2 | design (2000-02..2015-12) | 7.1 | 19.2 | 0.37 | -45.4 | 2.50 | 17.0 | 0.4 / 8.1 / 1.1 | B / F / B | 4.2 / 0.22 / -54.5 | 5.1 / 0.36 / -33.5* | 1.4 |
| M3_sect_top3_m6 | 2 | design (2000-02..2015-12) | 5.2 | 18.7 | 0.28 | -50.8 | 3.40 | 22.8 | 0.5 / 10.6 / 1.3 | B / F / B | 4.2 / 0.22 / -54.5 | 5.1 / 0.36 / -33.5* | 1.4 |
| M3_sect_top3_m6_trend | 2 | design (2000-02..2015-12) | 8.5 | 13.5 | 0.55 | -23.6 | 3.05 | 18.2 | 0.4 / 8.9 / 0.9 | A / F / A | 4.2 / 0.22 / -54.5 | 5.1 / 0.36 / -33.5* | 1.4 |
| M3_sect_top3_m6_trend | 2 | valid (2016-01..2021-12) | 10.3 | 14.2 | 0.70 | -20.9 | 3.58 | 23.2 | 0.4 / 11.1 / 1.3 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| M4_g9_top3_13612_abs | 2 | design (2007-03..2015-12) | 8.9 | 15.6 | 0.58 | -21.5 | 2.88 | 21.2 | 0.3 / 8.9 / 1.0 | A / F / A | 6.5 / 0.37 / -55.1 | 6.1 / 0.51 / -33.5 | 0.5 |
| M4_g9_top3_13612_abs | 2 | valid (2016-01..2021-12) | 11.2 | 12.2 | 0.85 | -17.8 | 2.93 | 22.2 | 0.4 / 9.2 / 1.3 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| M4_g9_top3_m6_abs | 2 | design (2007-03..2015-12) | 9.4 | 15.8 | 0.61 | -23.0 | 2.90 | 20.7 | 0.3 / 9.0 / 0.9 | A / F / A | 6.5 / 0.37 / -55.1 | 6.1 / 0.51 / -33.5 | 0.5 |
| R1_rp7 | 3 | design (2007-01..2015-12) | 5.5 | 7.7 | 0.65 | -17.3 | 0.37 | 22.7 | 0.2 / 1.1 / 1.0 | A / F / A | 6.3 / 0.36 / -54.7 | 6.0 / 0.49 / -33.6 | 0.5 |
| R1_rp7 | 3 | valid (2016-01..2021-12) | 7.2 | 6.4 | 0.98 | -14.8 | 0.41 | 23.2 | 0.2 / 1.3 / 1.2 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| R2_rp7_tv8_cap15 | 3 | design (2007-01..2015-12) | 4.7 | 8.5 | 0.51 | -21.4 | 0.75 | 33.7 | 0.3 / 2.3 / 1.1 | F / F / F | 6.3 / 0.36 / -54.7 | 6.0 / 0.49 / -33.6 | 0.5 |
| R3_rp_spy_tlt_gld | 3 | design (2005-11..2015-12) | 9.2 | 8.7 | 0.93 | -13.4 | 0.46 | 20.5 | 0.1 / 1.4 / 0.8 | A / A / A | 7.5 / 0.40 / -54.7 | 6.7 / 0.53 / -33.5 | 0.9 |
| R3_rp_spy_tlt_gld | 3 | valid (2016-01..2021-12) | 10.4 | 8.1 | 1.15 | -13.6 | 0.49 | 19.9 | 0.2 / 1.5 / 1.1 | A / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| R3_rp_spy_tlt_gld | 3 | holdout (2022-01..2026-12) | 5.8 | 10.3 | 0.22 | -21.4 | 0.49 | 17.2 | 0.2 / 1.6 / 1.4 | F / F / F | 9.7 / 0.40 / -23.4 | 6.0 / 0.23 / -19.9 | 3.5 |
| R4_rp7_trend | 3 | design (2007-01..2015-12) | 4.6 | 6.2 | 0.65 | -8.1 | 1.02 | 24.1 | 0.3 / 3.2 / 1.1 | A / F / F | 6.3 / 0.36 / -54.7 | 6.0 / 0.49 / -33.6 | 0.5 |
| R4_rp7_trend | 3 | valid (2016-01..2021-12) | 5.2 | 4.8 | 0.88 | -4.8 | 1.13 | 28.0 | 0.3 / 3.4 / 1.3 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| R4_rp7_trend_tv10_cap15 | 3 | design (2007-01..2015-12) | 5.2 | 8.0 | 0.59 | -9.9 | 1.57 | 32.5 | 0.3 / 4.9 / 1.1 | A / F / F | 6.3 / 0.36 / -54.7 | 6.0 / 0.49 / -33.6 | 0.5 |
| V1_spy_tv12 | 3 | design (1993-06..2015-12) | 8.0 | 12.1 | 0.49 | -31.6 | 0.34 | 6.5 | 0.0 / 1.1 / 0.5 | F / F / F | 8.9 / 0.41 / -55.1 | 7.8 / 0.51 / -34.5* | 2.2 |
| V1_spy_tv15 | 3 | design (1993-06..2015-12) | 8.4 | 14.0 | 0.47 | -38.8 | 0.27 | 4.6 | 0.0 / 0.9 / 0.5 | F / F / F | 8.9 / 0.41 / -55.1 | 7.8 / 0.51 / -34.5* | 2.2 |
| V2_spy_tv15_cap15 | 3 | design (1993-06..2015-12) | 9.4 | 15.9 | 0.48 | -39.0 | 0.69 | 9.7 | 0.1 / 2.1 / 0.4 | B / F / B | 8.9 / 0.41 / -55.1 | 7.8 / 0.51 / -34.5* | 2.2 |
| V2_spy_tv15_cap15 | 3 | valid (2016-01..2021-12) | 13.6 | 18.0 | 0.75 | -34.3 | 0.95 | 9.8 | 0.1 / 2.9 / 1.0 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| V3_spy_tv12_W | 3 | design (1993-05..2015-12) | 8.1 | 11.9 | 0.50 | -31.1 | 0.42 | 16.3 | 0.1 / 1.3 / 0.5 | F / F / F | 9.0 / 0.41 / -55.1 | 7.9 / 0.52 / -33.7* | 2.2 |
| O1_spy_sma10 | 4 | design (1994-03..2015-12) | 10.2 | 13.0 | 0.61 | -20.9 | 0.51 | 1.1 | 0.0 / 1.6 / 0.4 | A / F / B | 9.0 / 0.41 / -55.2 | 8.0 / 0.52 / -33.8* | 2.2 |
| O1_spy_sma10 | 4 | valid (2016-01..2021-12) | 12.2 | 12.8 | 0.89 | -20.7 | 0.81 | 2.0 | 0.1 / 2.6 / 1.1 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| O1_spy_sma10 | 4 | holdout (2022-01..2026-12) | 3.1 | 12.5 | -0.01 | -25.5 | 1.20 | 2.6 | 0.1 / 3.8 / 1.5 | F / F / F | 9.7 / 0.40 / -23.4 | 6.0 / 0.23 / -19.9 | 3.5 |
| O1_spy_sma13 | 4 | design (1994-03..2015-12) | 9.5 | 13.3 | 0.56 | -20.9 | 0.41 | 1.0 | 0.0 / 1.3 / 0.4 | B / F / B | 9.0 / 0.41 / -55.2 | 8.0 / 0.52 / -33.8* | 2.2 |
| O1_spy_sma7 | 4 | design (1994-03..2015-12) | 9.5 | 12.7 | 0.57 | -19.0 | 0.89 | 1.9 | 0.1 / 2.8 / 0.4 | B / F / B | 9.0 / 0.41 / -55.2 | 8.0 / 0.52 / -33.8* | 2.2 |
| O2_spy_d200_D | 4 | design (1994-02..2015-12) | 8.1 | 12.3 | 0.48 | -23.1 | 3.47 | 7.4 | 0.3 / 11.2 / 0.7 | F / F / F | 8.9 / 0.41 / -55.1 | 7.9 / 0.51 / -33.9* | 2.2 |
| O2_spy_d200_W | 4 | design (1994-02..2015-12) | 7.1 | 12.5 | 0.41 | -23.8 | 1.81 | 3.7 | 0.1 / 5.5 / 0.6 | F / F / F | 8.9 / 0.41 / -55.1 | 7.9 / 0.52 / -33.7* | 2.2 |
| O3_spy_sma10_offIEF | 4 | design (2003-09..2015-12) | 9.3 | 13.0 | 0.65 | -20.5 | 0.98 | 2.0 | 0.1 / 3.1 / 0.8 | A / F / A | 7.9 / 0.42 / -55.1 | 6.8 / 0.57 / -33.7* | 1.0 |
| O3_spy_sma10_offIEF | 4 | valid (2016-01..2021-12) | 13.3 | 13.1 | 0.95 | -19.9 | 1.56 | 3.5 | 0.1 / 5.0 / 1.1 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| O4_spy_vol20 | 4 | design (1994-02..2015-12) | 5.9 | 12.6 | 0.31 | -45.8 | 1.58 | 3.3 | 0.1 / 5.5 / 0.8 | F / F / F | 8.9 / 0.41 / -55.1 | 7.9 / 0.52 / -33.7* | 2.2 |
| O5_spy_credit | 4 | design (1994-03..2015-12) | 7.1 | 10.5 | 0.46 | -32.1 | 1.13 | 2.4 | 0.1 / 3.6 / 0.7 | F / F / F | 9.0 / 0.41 / -55.2 | 8.0 / 0.52 / -33.8* | 2.2 |
| O5_spy_credit_or_sma | 4 | design (1994-03..2015-12) | 9.7 | 14.0 | 0.55 | -32.1 | 0.57 | 1.1 | 0.0 / 1.8 / 0.4 | B / F / B | 9.0 / 0.41 / -55.2 | 8.0 / 0.52 / -33.8* | 2.2 |
| O6_spy_curve | 4 | design (1994-03..2015-12) | 8.3 | 18.8 | 0.38 | -55.1 | 0.22 | 0.4 | 0.0 / 0.7 / 0.5 | F / F / F | 9.0 / 0.41 / -55.2 | 8.0 / 0.52 / -33.8* | 2.2 |
| O7_spy_tsmom12 | 4 | design (1994-03..2015-12) | 11.0 | 13.9 | 0.64 | -19.0 | 0.28 | 0.7 | 0.0 / 0.9 / 0.3 | A / B / A | 9.0 / 0.41 / -55.2 | 8.0 / 0.52 / -33.8* | 2.2 |
| O7_spy_tsmom12 | 4 | valid (2016-01..2021-12) | 11.3 | 16.9 | 0.67 | -33.2 | 0.49 | 1.3 | 0.0 / 1.5 / 1.1 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| O7_spy_tsmom12_offIEF | 4 | design (2003-09..2015-12) | 9.9 | 13.8 | 0.66 | -18.6 | 0.42 | 0.7 | 0.0 / 1.3 / 0.7 | A / B / A | 7.9 / 0.42 / -55.1 | 6.8 / 0.57 / -33.7* | 1.0 |
| O8_spy_sma10_lev15 | 4 | design (1994-03..2015-12) | 13.0 | 19.7 | 0.59 | -30.3 | 0.82 | 5.1 | 0.1 / 2.6 / 0.3 | B / B / B | 9.0 / 0.41 / -55.2 | 8.0 / 0.52 / -33.8* | 2.2 |
| O8_spy_sma10_lev15 | 4 | valid (2016-01..2021-12) | 16.9 | 19.3 | 0.86 | -30.6 | 1.25 | 5.7 | 0.1 / 4.1 / 1.1 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| C1_trend_gem_rptrend | 5 | design (2007-03..2015-12) | 4.7 | 9.0 | 0.49 | -12.5 | 1.10 | 18.2 | 0.2 / 3.4 / 1.1 | F / F / F | 6.5 / 0.37 / -55.1 | 6.1 / 0.51 / -33.5 | 0.5 |
| C2_spy_sma10_tv15 | 5 | design (1993-06..2015-12) | 8.9 | 11.6 | 0.57 | -17.5 | 0.52 | 3.1 | 0.0 / 1.6 / 0.4 | B / F / F | 8.9 / 0.41 / -55.1 | 7.8 / 0.51 / -34.5* | 2.2 |
| C2_spy_sma10_tv15 | 5 | valid (2016-01..2021-12) | 10.4 | 11.6 | 0.83 | -18.9 | 0.89 | 4.8 | 0.1 / 2.8 / 1.2 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| C3_6040_trend | 5 | design (2003-09..2015-12) | 6.3 | 7.1 | 0.71 | -9.5 | 0.76 | 5.4 | 0.1 / 2.3 / 0.9 | A / F / A | 7.9 / 0.42 / -55.1 | 6.8 / 0.57 / -33.7* | 1.0 |
| C3_6040_trend | 5 | valid (2016-01..2021-12) | 8.6 | 7.4 | 1.03 | -11.8 | 0.91 | 6.5 | 0.1 / 2.8 / 1.2 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| C3_6040_trend | 5 | holdout (2022-01..2026-12) | 1.7 | 7.4 | -0.27 | -17.4 | 1.22 | 6.7 | 0.1 / 3.9 / 1.6 | F / F / F | 9.7 / 0.40 / -23.4 | 6.0 / 0.23 / -19.9 | 3.5 |
| C4_spysma_gem | 5 | design (2004-11..2015-12) | 9.4 | 13.3 | 0.65 | -18.4 | 1.16 | 5.4 | 0.1 / 3.5 / 0.8 | A / F / A | 7.6 / 0.40 / -55.2 | 6.6 / 0.52 / -33.3 | 1.1 |
| C4_spysma_gem | 5 | valid (2016-01..2021-12) | 12.3 | 13.4 | 0.87 | -19.7 | 1.39 | 5.8 | 0.1 / 4.5 / 1.2 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| L1_hfea_55_45_Q | 6 | design (2010-07..2015-12) | 39.2 | 23.0 | 1.55 | -21.0 | 0.28 | 6.9 | 0.1 / 0.9 / 0.4 | F / F / F | 15.6 / 1.02 / -18.6 | 10.7 / 1.20 / -9.5 | -0.0 |
| L1_hfea_55_45_Q | 6 | holdout (2022-01..2026-12) | -9.9 | 36.0 | -0.22 | -69.2 | 0.39 | 7.1 | 0.2 / 1.2 / 2.7 | F / F / F | 9.7 / 0.40 / -23.4 | 6.0 / 0.23 / -19.9 | 3.5 |
| L2_hfea_d200_cash | 6 | design (2010-05..2015-12) | 17.5 | 22.2 | 0.84 | -25.8 | 1.68 | 14.7 | 0.9 / 5.7 / 1.2 | F / F / F | 12.6 / 0.83 / -18.5 | 9.0 / 0.99 / -9.5 | -0.0 |
| L2_hfea_sma10_M | 6 | design (2010-06..2015-12) | 20.6 | 22.5 | 0.95 | -28.6 | 0.70 | 15.9 | 0.3 / 2.3 / 0.9 | F / F / F | 14.4 / 0.95 / -18.5 | 10.0 / 1.11 / -9.6 | -0.0 |
| L2_hfea_sma10_M | 6 | holdout (2022-01..2026-12) | -17.5 | 29.2 | -0.65 | -71.0 | 1.13 | 14.3 | 0.4 / 3.6 / 3.3 | F / F / F | 9.7 / 0.40 / -23.4 | 6.0 / 0.23 / -19.9 | 3.5 |
| L3_sso_d200_D | 6 | design (2007-05..2015-12) | 3.9 | 23.6 | 0.26 | -45.6 | 2.96 | 6.8 | 1.6 / 10.9 / 2.1 | F / F / F | 5.8 / 0.34 / -54.5 | 5.8 / 0.48 / -33.2 | 0.4 |
| L3_sso_sma10 | 6 | design (2007-06..2015-12) | 9.3 | 26.4 | 0.45 | -39.3 | 0.54 | 1.3 | 0.3 / 1.8 / 1.1 | B / B / B | 5.5 / 0.33 / -54.4 | 5.6 / 0.47 / -33.5 | 0.3 |
| L3_sso_sma10 | 6 | valid (2016-01..2021-12) | 21.2 | 25.7 | 0.84 | -39.2 | 0.74 | 1.8 | 0.2 / 2.4 / 1.0 | F / F / F | 17.4 / 0.94 / -33.4 | 12.0 / 1.05 / -20.5 | 0.6 |
| L4_upro_d200_D | 6 | design (2010-05..2015-12) | 6.8 | 35.6 | 0.37 | -50.4 | 2.47 | 6.5 | 1.5 / 8.7 / 1.9 | F / F / F | 12.6 / 0.83 / -18.5 | 9.0 / 0.99 / -9.5 | -0.0 |
| L4_upro_sma10_M | 6 | design (2010-06..2015-12) | 15.1 | 40.1 | 0.56 | -47.2 | 0.57 | 1.6 | 0.4 / 2.0 / 1.0 | F / F / F | 14.4 / 0.95 / -18.5 | 10.0 / 1.11 / -9.6 | -0.0 |
| L5_upro_bh | 6 | design (2011-01..2015-12) | 29.2 | 46.1 | 0.79 | -51.9 | 0.05 | 0.2 | 0.0 / 0.2 / 0.7 | F / F / F | 12.1 / 0.82 / -18.5 | 8.6 / 0.98 / -9.6 | -0.0 |

## 6. Trial count, multiple-testing haircut, robustness

- **Trials: 61** unique variants (54 planned + 7 robustness), 265 logged rows across periods and cost regimes (9 rows are reruns of three leveraged variants after fixing a bug that rebalanced daily-filter mixes every day; the later rows count).
- **Out-of-sample test vs SPY** (validation + holdout stitched, 2016-01-04 to 2026-12-17, IBKR, daily excess returns, stationary block bootstrap, 20-day blocks, 4,000 draws, H0: Sharpe difference <= 0):

| Variant | Sharpe diff vs SPY | Bootstrap p | Bonferroni p (x61) | Deflated Sharpe (N=61) |
|---|---|---|---|---|
| R3 RP SPY/TLT/GLD | -0.04 | 0.52 | 1.00 | 0.68 |
| M2 ADM | -0.11 | 0.64 | 1.00 | 0.59 |
| L1 HFEA (LEV) | -0.20 | 0.84 | 1.00 | 0.46 |
| O1 SPY SMA10 | -0.22 | 0.82 | 1.00 | 0.45 |
| C3 trend 60/40 | -0.26 | 0.85 | 1.00 | 0.39 |
| L2 HFEA + filter (LEV) | -0.53 | 0.97 | 1.00 | 0.12 |

  R3's validation-only Sharpe advantage (+0.21) had bootstrap p 0.30 before any haircut: its validation "pass" was noise. Deflated Sharpe (Bailey and Lopez de Prado) tests Sharpe > 0 after the trial haircut; 0.95 is the usual bar; none reach it.
- **R3 robustness on design + validation (IBKR)**, before the holdout: rebalance 3 days before month end A, 5 days F (Sharpe 1.10), 10 days F (1.12), 15 days A, 3 days after A; vol lookback 42 days A, 78 days F (1.13). Validation pass in 5 of 8 settings (base included): a coin flip on the 1.14 bar. It also fails validation under both Wealthsimple regimes. It would have failed the stability rule even without the holdout.
- **Single-crisis dependence.** Every design pass leans on 2008 (and the overlays from 1994 also on 2000-2002). Without a crash in the window, nothing beats SPY: in 2016-2021 and 2022-2026 each period had one crash and the rules still lost on net.

## 7. Best candidate: none. Nearest miss specified exactly (R3), for the red team

Not recommended. Specified so the red team can reproduce it:

- **ETFs:** SPY (SPDR S&P 500), TLT (iShares 20+ Year Treasury), GLD (SPDR Gold Shares).
- **Signal (last trading day of each month, after the close):** for each ETF the standard deviation of its last 60 daily total-return changes (adjusted closes), annualised; weight_i = (1/vol_i) / sum_j (1/vol_j). No leverage, no trend filter. Average weights since 2016: SPY 33%, TLT 35%, GLD 32%.
- **Execution:** next trading day, market-on-close orders, whole shares (floor of weight x NAV / price), sells before buys, skip any order under 2% of NAV. Leftover cash idle (park in BIL/SGOV live).
- **Numbers (IBKR):** design 2005-11 to 2015: 9.2% CAGR, 8.7% vol, Sharpe 0.93, MaxDD -13.4% (SPY 7.5%, 0.40, -54.7%); validation 10.4%, 1.15, -13.6% (SPY 17.4%, 0.94, -33.4%; 60/40 12.0%, 1.05, -20.5%); holdout 5.8%, 0.22, -21.4% (SPY 9.7%, 0.40, -23.4%; 60/40 6.0%, 0.23, -19.9%). About 17-20 orders a year, one-way turnover 0.5 a year, cost drag 0.2% (IBKR), 1.6% (WS CAD), 1.4% (WS USD).
- **Why it fails:** it is a bond-heavy 60/40 in disguise (TLT gets the most weight because it has the lowest volatility of the three most of the time). Its design and validation Sharpe came from a 40-year bond bull market; when rates rose TLT lost 31% in 2022 (-41% at its 2023 trough) and the "diversifier" became the loss. Gold (+64% in 2025) carried its best holdout year. Its holdout is no better than 60/40 and well below SPY. It also gives up about 7 points of CAGR a year in bull years (2019, 2021, 2023, 2024).

## 8. Leveraged ETF variant (separate, labelled)

- **HFEA 55/45 UPRO/TMF** looked superb in 2010-2015 (39% CAGR, Sharpe 1.55) because both legs had a historic bull market and stock-bond correlation was negative. Holdout 2022-2026: -9.9% CAGR, MaxDD -69%: 2022 alone was -63% (UPRO -57% and TMF -73% in calendar 2022; TMF was -86% at its 2023 trough). A $10,000 start in January 2022 is $5,980 in December 2026, against about $15,800 for SPY. With the trend filter (L2) it is $3,870.
- **With a trend filter on the UPRO sleeve** (SPY 10-month SMA, monthly; or 200-day, checked daily) it was worse: -17.5% CAGR, MaxDD -71%, because the filter only moved UPRO to cash while TMF (the 45% "safe" leg) kept falling, and it missed the 2023 rebound.
- **UPRO or SSO with a trend filter, else cash:** failed design (UPRO with the daily 200-day filter: 6.5 whipsaw trades a year, 6.8% CAGR with -50% drawdown in 2010-2015 while SPY made 12.6%); SSO with the monthly filter passed design (B) but failed validation (Sharpe 0.84 vs 0.94, DD -39% vs -33%).
- **Labelled index-proxy check** (3x daily Vanguard 500 Index and 3x Vanguard Long-Term Treasury mutual funds, financed at Fed funds, 0.95% fee, 1990-02 to 2009-06, no costs): HFEA proxy 10.8% CAGR with -68% max drawdown (-46% in 2000-2002, -40% in 2008); 3x S&P alone -1.1% CAGR and -98% drawdown. The 2010-2021 HFEA record is a regime, not an edge.
- Decay is in the real ETF prices used (UPRO from 2009-06, TMF from 2009-04); nothing simulated in the headline rows.

## 9. Expected dollar outcome on $10,000

Answer: SPY (or the index plan's equivalent). Historical rolling windows for SPY total return, month-end starts 1993-2026, before tax and FX:

| Horizon | p10 | Median | p90 | Worst |
|---|---|---|---|---|
| 1 year | $8,900 | $11,400 | $13,000 | $5,700 |
| 3 years | $8,400 | $14,100 | $18,800 | $5,900 |
| 5 years | $9,500 | $17,200 | $24,100 | $7,100 |

The sample (1993-2026) had about 10.5% a year; a forward-looking planning range is lower: 4-8% a year real for US large caps from today's valuations is a common estimate, so plan on a 5-year median closer to $13,000-$15,000 with a 1-in-10 chance of being below $9,500. For comparison the nearest miss R3 (2005-2026): 1 year p10/p50/p90 $9,800 / $11,000 / $12,000; 5 years $12,900 / $14,600 / $17,800: narrower, but with a lower median than SPY and with the 2022 failure mode.

## 10. Tax and account notes (Canadian resident, not tax advice)

- **US dividend withholding.** US-listed ETFs: 15% withheld on dividends with a W-8BEN. In a TFSA it is lost (not recoverable): SPY yields about 1.6%, so about 0.24% a year of return. In a taxable account it is recoverable as a foreign tax credit. In an RRSP/RRIF US-listed ETFs are exempt under the treaty. The same drag applies to SPY and the strategies (R3 about 0.23% a year), so it does not change the ranking. Not in the headline numbers (adjusted prices assume full reinvestment).
- **Currency.** All results are in USD. A Canadian investor also carries CAD/USD moves; the conversion cost is modelled (IBKR 0.2 bp once; Wealthsimple 1.5% per trade in a CAD account, 1.0% once plus $10 a month in a USD account). If the index plan uses Canadian-listed S&P 500 or global ETFs in CAD, conversion and US withholding layers change, but that is the index plan's business.
- **Trading frequency and tax status.** The tactical ideas trade 2-25 orders a year. In a taxable account, frequent short-term trading can be treated by the CRA as business income (100% taxable, not 50% capital gains). In a TFSA, the CRA can tax a "carrying on a business" TFSA at full rates; monthly rebalancing of 3-9 ETFs is far from day-trading but sector rotation and weekly variants (20-40 orders a year) start to look like it. Margin variants (O8, V2, R2, R4-lev) are not allowed in a TFSA. Leveraged ETFs are allowed in a TFSA but their 2022 behaviour (-63%) is a permanent loss of contribution room.
- **Buy and hold SPY (or the index plan):** one order, capital gains only on sale, fits a TFSA or RRSP.

## 11. What a 3-month paper run should check

Nothing here earns a paper run on its own merits. If you still want to paper-trade the nearest miss (R3) to learn the mechanics, the run should check:
1. Fill price of market-on-close orders vs the official close used here (should be within 1-2 bp for SPY/TLT/GLD).
2. Whole-share drift: actual weights vs target after rounding at $10,000 (GLD about $400 a share, so one share is 4% of NAV).
3. Real commissions on the statement: USD 1.00 a ticket at IBKR; count tickets per month (model: 1.5).
4. Idle cash: IBKR pays nothing on the first USD 10,000, so check whether parking leftover cash in BIL/SGOV is worth its ticket.
5. Dividend withholding as booked in the account type used (TFSA vs RRSP).
6. That the vol and weight calculation reproduces `src/strats.py` exactly from the broker's own data.
And the success test is not "made money in 3 months" (meaningless at this horizon) but "tracking error vs this backtest under 0.3% a month".

## 12. Open risks and limitations

- Yahoo data: adjusted closes can be revised; spot checks only (SPY 2016-2021 17.4% a year matches public total-return figures). Opens were not used.
- Spreads and slippage are assumptions (1-3 bp + 2 bp), not measured quotes; at $10,000 market impact is nil. The MOC fill is assumed at the official close.
- Cash at T-bill - 0.5% is more generous than IBKR's real treatment of a $10,000 account (no interest); this favours the strategies.
- Final liquidation and the CAD round trip at the end are not charged, for anyone.
- The holdout set was declared in advance, but I chose to include five known misses in it for reporting; their holdout numbers did not and cannot promote them. One holdout run each.
- Survivorship in the menu (TLT, GLD, SPDR sectors were picked knowing they exist today) and rules published after 2007 both bias in favour of the strategies; they still failed.
- Design starts differ by variant (1993 to 2010) because of ETF inception dates; benchmarks match each variant's dates.
- Quiet hours (22:00-07:00) did not interfere: all work ran on 2026-12-18 between 09:00 and 09:30.

## Files

- `equity/etf/FINDINGS.md` (this file), `table.md` (section 5 table alone)
- `src/fetch.py` (data to `../data/`), `src/bt.py` (engine, costs), `src/strats.py` (signals), `src/exp.py` (all variants), `src/run.py` (evaluation, trial log, holdout guard), `src/robust.py`, `src/analysis.py` (years, windows, haircut, proxy check, dollar ranges), `src/table.py`
- `trials.csv`, `holdout_log.csv`, `holdout_declaration.txt`
- Re-run: `cd equity/etf && python src/exp.py design` (holdout is refused a second time by design).
