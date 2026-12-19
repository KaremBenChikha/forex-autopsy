# forex-autopsy

**An AI wrote a forex strategy that won a YouTube trading contest at +35% a year. We checked it with real retail
costs: about +1% a year. Then we pre-registered and tested 536 more trading ideas out of sample. None passed.
Holding the S&P 500 beat all of them.**

This repo is the full audit: code, rules written before the tests, every trial logged, and the numbers, good and bad.
It is a research record, not a trading system and not advice.

## The question

In December 2026 the YouTube channel Revelio Trading ran a contest: ChatGPT, Claude, Gemini and Grok each wrote a
trading strategy on 2012 to 2020 prices and were ranked on the unseen years 2021 to November 2026
([video](https://www.youtube.com/watch?v=uJOXkz3qgw8),
[code](https://github.com/Revelio-Trading/ai-trading-contest)). Claude's entry won: three clock-based forex trades on
USD/JPY and EUR/USD, reported at **+34.7% a year, 22.7% max drawdown, Calmar 1.53** out of sample.

We asked one plain question: **would a retail trader with a normal broker account actually make money with this?**
And if not this one, is there any simple, documented edge a retail account can trade?

## The answer

| Test | Result |
| --- | --- |
| Reproduce the contest result with the author's own judge and costs | **Yes.** +37.1%/yr, DD 21.5%, Calmar 1.72 (claimed +34.7%, 22.7%, 1.53). No look-ahead found. |
| Same trades, real retail costs (OANDA Standard spreads + 0.2 pip slippage), fill one minute after the signal, no extra leverage | **About +1%/yr** (+1.1%/yr at 0.1 lot per leg; +3.3%/yr with a 32% drawdown at 0.3 lot). Negative excluding 2022, negative from 2023 on. Fails all 12 pre-set go/no-go rules. |
| 384 forex trials: clock and fix flows, intraday patterns, carry, trend, at OANDA's own bid/ask | **0 passed.** |
| 152 equity and ETF variants: tactical allocation, trend, volatility, mean reversion, calendar effects | **0 passed.** Every holdout candidate lost to SPY. |
| Total | **0 of 536.** Benchmark: SPY buy and hold, +9.8%/yr over the 2022-2026 holdout. |

The contest result is real, not fabricated. It is also built on 6.5x to 17x leverage, a cost of about 0.45 pip per
round trip that no retail account gets, fills at the exact second of the Tokyo fix, and one exceptional year (2022:
+144%). Take those away and the edge is about the size of the spread.

## Summary table

Claude's contest strategy, out of sample 2021-01-01 to 2026-11-13, $10,000 start.

| Setting | Return a year | Max drawdown | Source |
| --- | --- | --- | --- |
| Claimed in the video (author's costs, 2.26x size, compounding) | +34.7% | 22.7% | video |
| Reproduced, same settings | +37.1% | 21.5% | `forex/REPORT.md` |
| Author's settings, but Claude's own size choice (1.0x) | +15.6% | 10.0% | `forex/REPORT.md` |
| Retail 1.5 pip spread, filled on the bar like the backtest | +13.4% | 33.0% | `forex/REPORT.md` |
| Retail costs, fill 1 minute late, 2 legs, 0.1 lot per leg | +1.1% | 9.2% | `forex/RERUN.md` |
| Same, 0.3 lot per leg (about 3x notional) | +3.3% | 31.9% | `forex/RERUN.md` |
| Same, years 2023 onward only, 0.3 lot | -4.2% | 29.1% | `forex/RERUN.md` |
| Fill 5 minutes late | loses money | | `forex/RERUN.md` |

Nearest misses in the wider search (all failed the rules):

| Family | Nearest miss | Why it failed |
| --- | --- | --- |
| Forex clock and fix flows (`forex/lab/searchA`) | Tokyo gotobi fix short, signal 10 s before 09:55 | +1.47 pip a trade net, about +1.3%/yr at 3x; t 1.4 to 1.8; loses if filled 60 s late |
| Forex low turnover: carry and trend (`forex/lab/searchB`) | 50/50 carry + breakout trend | +0.2%/yr in holdout, lost to Canadian cash; broker financing markup eats about 70% of textbook carry |
| Forex intraday patterns (`forex/lab/searchC`) | Fade the London breakout of the Asian range, GBP/USD | about +1%/yr, t -0.1 in validation; gross moves 0.2 to 2 pips vs 1.4 to 2.7 pips cost |
| Tactical ETFs (`equity/etf`) | Inverse-volatility SPY/TLT/GLD | passed validation by 0.008 Sharpe, failed holdout (Sharpe 0.22 vs SPY 0.40) |
| Stock-market effects (`equity/stocks`) | Mean reversion on QQQ (IBS) | holdout 6.5%/yr vs SPY 9.8%/yr |

## How we tested

- **Reproduce first.** The author's judge and strategy ran unmodified (fetched at a pinned commit, never edited).
  Our own engine was checked trade by trade against it: 2,011 of 2,011 trades matched, fill prices identical to
  1e-14 (`forex/RERUN.md`, baseline check).
- **Independent data.** HistData 1-minute bars, verified bar-identical to the author's Dukascopy feed for 2019 and
  2021. We found and fixed a documented-clock error in HistData (its "no daylight saving" clock does move with DST);
  with that error the same strategy shows -4.0% a year instead of +37%. The edge lives in 5 to 25 minute windows.
- **Out-of-sample splits.** Every search used a design period, a validation period, and a holdout period that was
  run once per candidate, and only for candidates that survived design and validation (forex: design to 2020,
  validation 2021-2023, holdout 2024-2026; equity: design to 2015, validation 2016-2021, holdout 2022-2026).
- **Pre-registration.** Pass rules were written before the runs and applied as written: minimum net edge per trade,
  positive in validation and holdout, positive in most years, t-statistic, break-even cost at least 1.5x the real
  cost, still positive without the best 5% of trades, an economic reason. See `forex/RERUN.md` (12 rules),
  `equity/stocks/PREREGISTRATION.md`, `equity/etf/holdout_declaration.txt`.
- **Bid/ask fills.** Forex searches use OANDA's own bid/ask candles: buys at the ask, sells at the bid, plus 0.2 pip
  slippage per round trip and 0.5 pip extra on stop exits. Broker financing (swap markup) is charged on positions held
  overnight. Equity uses real commission schedules (IBKR, Wealthsimple), half spread and 2 bp slippage.
- **Fill delay.** Market orders fill at the first bar at least one minute after the signal (stress tests at 0 s,
  5 s, 15 s, 30 s, 60 s, 5 min). For the Tokyo fix we measured from tick data how much of the move is gone after
  a few seconds.
- **Multiple-testing haircut.** Every evaluation is a row in a `trials.csv`. t-statistics are haircut for the number
  of trials in the family (Bonferroni), so a lucky cell among hundreds does not count as a discovery.
- **Measured costs.** `forex/lab/atlas` measures what OANDA really charges by hour, at the fix and at the rollover,
  and shows where its historical candle spreads stop being trustworthy.
- **Forward test, practice money only.** `forex/demo-logger` places the nearest-miss trade on an OANDA practice
  account to log real fill delay, slippage and spread. It refuses any live account by construction.

## Risks, and what this is not

- **Not financial advice.** This is a research record about one contest and a set of backtests. Nothing here
  recommends buying, selling or holding anything.
- **Practice account only.** No real money was traded. The demo logger is locked to OANDA's practice host and refuses
  live account ids. If you adapt any of this to real money, that is your decision and your risk.
- **Past results are not future results.** Every number here is a backtest or a short forward sample. Markets
  change; one of the contest's three edges died during the test period.
- **Most retail CFD and forex accounts lose money.** Regulators require brokers to publish this: typically around
  70% of retail accounts lose money trading CFDs and leveraged forex (the exact figure varies by broker and quarter).
- **Leverage cuts both ways.** The contest result used 6.5x to 17x notional. A full stop on the largest trade costs
  about 8.6% of the account.
- **Our tests can be wrong too.** Data gaps (HistData is missing hours in February to July 2023), bid-only history,
  spreads that are modelled rather than observed at every second, and a small tick sample are listed as caveats in
  each report. Read the "not verified" sections before trusting a number.
- **This is not a verdict on the original author.** His code is honest, his numbers reproduce, and his video says
  himself that costs matter and the edge could vanish.

## What we learned

1. **Reproducing is not the same as being tradeable.** The backtest was correct; the assumptions around it (cost,
   fill time, size) were where the return came from.
2. **Small intraday edges are spread-sized.** Clock and session effects in forex are worth 1.5 to 3.5 pips a trade
   before costs. Retail round-trip cost is 1.5 to 2.7 pips. That is the whole story for most of the 384 forex trials.
3. **Low turnover swaps one cost for another.** Holding for days fixes the spread problem, then the broker's
   financing markup (about 1% a year on every position) eats the carry and trend premia.
4. **Seconds matter at a fix.** The Tokyo fix trade earns +2.5 pips filled at the exact minute, +0.5 one minute later,
   and loses at five minutes. Only a live log of real fills can settle that, which is why the demo logger exists.
5. **One great year can carry a backtest.** 2022 made the contest strategy; without it, it is flat to negative.
6. **Pre-registration and a trials log keep you honest.** Several design-period "discoveries" (t above 3) were
   multiple-testing artefacts and fell apart in validation.
7. **The boring benchmark is hard to beat.** No tactical equity rule beat buying SPY and holding it over the holdout.

## We also checked stocks and ETFs

If forex is too expensive for retail, maybe a $10,000 stock or ETF account does better? We ran the same protocol
(design, validation, one holdout run per candidate, rules fixed in advance, real IBKR and Wealthsimple costs)
against SPY buy and hold. Details in `equity/`.

| Search | Variants | Passed | Nearest miss |
| --- | --- | --- | --- |
| Tactical ETF allocation: trend, dual momentum, volatility targeting, risk parity, defensive overlays, leveraged ETFs (`equity/etf`) | 61 | 0 | Inverse-volatility SPY/TLT/GLD: holdout Sharpe 0.22 vs SPY 0.40 |
| Documented stock-market effects: mean reversion, calendar, overnight, factor ETFs, VIX term structure (`equity/stocks`) | 91 | 0 | Mean reversion on QQQ: holdout 6.5%/yr vs SPY 9.8%/yr |

The pattern: these rules cut drawdowns but give up more return than they save, and since 2009 most equity
drawdowns have been short and V-shaped, so trend and volatility filters sell after the fall and buy back after the
rebound. In 2022 the usual hedge (long Treasuries) fell with stocks. Costs were not what killed them: they fail on
gross return.

## Other contestants (ChatGPT, Gemini, Grok)

The other three entries are not forex strategies at all. ChatGPT trades S&P 500 and DAX index CFDs intraday, Gemini
buys daily dips in S&P 500 and Nikkei CFDs plus strength in gold, and Grok holds the Nasdaq 100 (QQQ) when it is above
its 50, 150 and 200-day averages. We audited them the same way: reproduce with the author's unmodified judge, check for
look-ahead (none found), then rerun at 1x notional with fills one minute late, OANDA's measured spreads for those
instruments, and OANDA's overnight financing. Out of sample 2021 to November 2026, $10,000 account
(full write-up: `forex/OTHERS.md`).

| Strategy | Claimed %/yr | Reproduced %/yr | Realistic %/yr (1x) | Max DD (realistic, % of $10,000) | Verdict |
| --- | --- | --- | --- | --- | --- |
| Claude: EUR/USD + USD/JPY by the clock | +34.7% | +37.1% | +1.1% | 10.6% | Costs eat the edge; negative outside 2022 |
| ChatGPT: S&P 500 + DAX opening-range breakout | +13.0% | +14.7% | +2.6% | 5.7% | Survives the spread, but the edge (+2.5 bp a trade) is too small to tell from zero; the claim needs 8x to 20x leverage |
| Gemini: buy the dip on S&P 500 + Nikkei, buy strength on gold | +43.9% | +32.6% | +12.8% | 55.3% | Survives costs, fails on risk: 2021-2022 lose money, 2025 is 74% of the profit, a quarter of the return goes on another data feed |
| Grok: QQQ above its 50/150/200-day averages | +13.2% | +13.2% (exact) | +9.0% | 18.1% | Survives costs, but it is not a trading edge: it is holding the Nasdaq with a trend filter (index return, less than half the drawdown); CFD financing takes about 5%/yr |

None of the three is killed by spreads: index and gold spreads are small next to their moves. Each fails on edge or
risk instead. ChatGPT's edge is statistically indistinguishable from zero, Gemini's return rests on two volatile years
with a 55% drawdown at 1x, and Grok's result is the Nasdaq's own return with less drawdown, which is a reasonable
way to hold an index but not something a trading bot adds. All three are NO-GO under the same rules as Claude's.
These are audits of the contest entries, not new ideas, so they are not counted in the 536.

## Repo layout

| Path | What it is |
| --- | --- |
| `forex/REPORT.md` | Audit of Claude's contest strategy: reproduction, look-ahead check, cost and timing sensitivity |
| `forex/RERUN.md` | Rerun under a real retail configuration, with the 12 go/no-go rules |
| `forex/OTHERS.md`, `forex/others/` | Audit and realistic rerun of the ChatGPT, Gemini and Grok entries |
| `forex/fetch_original.sh` | Fetches the original contest repo at the audited commit into `forex/repo/` (not vendored) |
| `forex/audit/` | Data pipeline (HistData, clock fix), judge runner, cost sweep, edge scan, risk bootstrap |
| `forex/rerun/` | Trade-level engine checked against the judge, fill delay, cost grid, tick spreads, report builder |
| `forex/results/` | Small result summaries from the audit (no trade lists, no prices) |
| `forex/lab/common/` | OANDA bid/ask candle loader with a per-month cache |
| `forex/lab/atlas/` | Measured OANDA spreads by hour and event; the two contest legs rescored on them |
| `forex/lab/searchA/`, `searchB/`, `searchC/` | The three forex searches, each with FINDINGS.md and trials.csv |
| `forex/demo-logger/` | Practice-account-only bot that logs real fills for the nearest-miss trade |
| `forex/docs/` | Broker and API research, and our summary of the video's claims |
| `equity/etf/`, `equity/stocks/` | The two equity searches, each with FINDINGS.md and trials.csv |
| `DATA.md` | Where the market data comes from and how to download it |

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

```bash
bash forex/fetch_original.sh
```

```bash
PATH=.venv/bin:$PATH bash run_tests.sh
```

Tests are offline and use synthetic data. Re-running the studies needs the market data: see `DATA.md`. Each folder's
README says which script produces which table.

## Credit

The contest, the strategies and the judge are by **Revelio Trading**:
[github.com/Revelio-Trading/ai-trading-contest](https://github.com/Revelio-Trading/ai-trading-contest) (MIT licence),
audited at commit `bdf40d952466ffe3e8c5e3dfae5415b045bd054f`, and the video
[I put ChatGPT, Claude, Gemini and Grok in a Trading Tournament](https://www.youtube.com/watch?v=uJOXkz3qgw8).
Their code is not copied into this repo; `forex/fetch_original.sh` downloads it. Thanks to the author for publishing
code that could be checked: that is rarer than it should be.

Data: HistData.com, Dukascopy, OANDA (practice API), Yahoo Finance, FRED. None of it is redistributed here.

The research and code in this repo were produced with AI coding agents (Claude) under human direction.

## Corrections

- 2026-12-18: the shared OANDA candle loader (`forex/lab/common/oanda_data.py`) wrote one duplicate candle per
  5,000-candle page (about 400 identical rows per instrument in 2.2M one-minute candles). Fixed, with regression tests.
  Checked against the published numbers: the searchA, searchB and searchC loaders already dropped duplicates, and
  the atlas rescore fills and markup are identical with or without them, so no verdict and no number in ATLAS.md
  changes. The detailed tables in `forex/lab/atlas/out/` were regenerated without duplicates: 160 of 13,800 cells
  moved by at most 0.1 pip, and the candle counts drop by about 400 per pair.

## Licence

Our code and text: MIT, see `LICENSE`. The original contest code keeps its own MIT licence and copyright.
