# Claims check list: "I put ChatGPT, Claude, Gemini and Grok in a Trading Tournament"

Channel Revelio Trading, uploaded 2026-12-04, 19:26. Source: auto captions, so numbers may be mis-heard; verify against the audio where a number matters. Timestamps are the start of the ~45 s block in transcript.md.

## Contest rules

| Time | Claim |
|---|---|
| 00:00 | Four AIs: ChatGPT, Claude, Gemini, Grok. Each on its most advanced model available in November 2026, highest effort. Each ran as an agent writing code and running its own backtests (06:07). |
| 00:45 | Training data 2012 to 2020 (nine years). Final ranking uses only 2021 to November 2026 (unseen years, out-of-sample). |
| 01:32 | Ranking metric: Calmar ratio (return divided by max drawdown). |
| 01:32 | Price data from 2021 onwards deleted from the presenter's machine; AIs had no internet access. |
| 02:17 | Start capital $10,000, "realistic trading costs on every trade", 42 markets to choose from, any style allowed. Benchmark: S&P 500 buy and hold. |
| 05:20 | Position size of each strategy set so that its worst training drawdown matches the S&P 500 (34%). Grok exempt (no leverage, max 100% of account). |
| all | Backtest only, no live trading. The Python backtest code is said to be in the repo (18:16). |

## Claude strategy

| Item | Claim | Time |
|---|---|---|
| Pairs | USD/JPY (long then short) and EUR/USD (short). Only forex entrant, no indicators or chart patterns | 09:09, 15:11 |
| Timeframe | None, clock based (time of day and calendar) | 10:38 |
| Trade 1 | On the 5th, 10th, 15th, 20th, 25th, 30th (weekend date moves to prior Friday; 30th skipped in Feb): buy USD/JPY at 09:30 Tokyo, close at 09:55 (Tokyo fixing) | 09:53, 15:11 |
| Trade 2 | Same days: short USD/JPY at 09:55, close at 10:30 Tokyo | 15:57 |
| Trade 3 | Every weekday: short EUR/USD, close at 13:00 London. **Entry time conflict**: 01:00 London at 09:53, 09:00 London at 15:57 | 09:53, 15:57 |
| Stops | 0.5% from entry on both yen trades, 1% on the euro trade. No take profit mentioned | 15:57 |
| Sizing | Per $10,000: 1.7 lots yen long, 0.7 lots yen short, about 0.6 lots EUR. Leverage not stated as a ratio; position is "quite big" | 15:57, 17:31 |
| Safety rule | Per trade, tracks paper P&L on skipped days; stops taking the trade if last 2 years sum to a loss, resumes when positive (alpha decay guard) | 16:44 |
| Training result (2012-2020) | $10,000 to $633,789, 58.8%/yr, Calmar 1.73, positive in 9 of 9 years | 10:38 |
| Out-of-sample (2021-Nov 2026) | $10,000 to $57,981, 34.7%/yr, max drawdown 22.7%, Calmar 1.53, profitable in 6 of 6 years | 15:11 |
| Trades per year | About 390 at 09:53, about 350 at 16:44 (inconsistent) | |
| Costs | Spread 0.1 pip, commission $3.50 per lot (his broker). No slippage modelled. Over unseen years more than $16,000 in commissions paid | 17:31 |
| Cost stress test | Commission $7/lot: 24%/yr, drawdown 30%, Calmar 0.81 | 17:31 |
| Not stated | Sharpe ratio, win rate, exact trade count, leverage multiple, swap/financing, broker data source | n/a |

## Other models

| Model | Strategy | Training | Out-of-sample |
|---|---|---|---|
| Grok | Nasdaq daily, three tranches long above 50/150/200-day averages, no stop, no shorts, no leverage, about 20 trades/yr (02:17) | $26,220, 11.4%/yr, Calmar 0.61 (S&P 12.6%/yr, 0.37; Nasdaq 0.71) | 2nd: $20,811, 13.2%/yr, DD 14.3%, Calmar 0.92 (Nasdaq buy and hold: same 13.2%, DD about 36%) |
| Gemini | Buy daily dip on S&P (close in bottom fifth of range), exit next day on close in upper half or one day later; also Nikkei; gold with inverted (momentum) rule; emergency stop (04:35) | 41.8%/yr, DD 34%, Calmar 1.23, one losing year (2017) | 3rd: $85,956, 44%/yr, DD 56%, Calmar 0.79 (half size: about 22%/yr, DD 31%) |
| ChatGPT | 30 min opening range breakout, S&P 500 and DAX, 5 min candle close entry, stop opposite side, no TP, exit 2.5 h after open, extra filters (07:37) | $34,170, 14.7%/yr, Calmar 0.43 | 5th: $20,619, 13%/yr, DD about 39%, Calmar 0.34; fell apart from mid 2025 |
| S&P 500 | Buy and hold | 12.6%/yr, Calmar 0.37 | 4th: 11.9%/yr, DD 25%, Calmar 0.47 |
| Claude | see above | 58.8%/yr, Calmar 1.73 | 1st, Calmar 1.53 |

Ranking: 1 Claude, 2 Grok, 3 Gemini, 4 S&P 500, 5 ChatGPT.

## Caveats and disclaimers

- Presenter: costs matter (350+ trades/yr, big size); edge depends on bank and corporate habits (Gotobi/fixing flows) and could vanish (18:16).
- Description: not financial advice; a backtest shows the past; trading is risky.
- Presenter says suspicious-looking training returns (e.g. Gemini) need an out-of-sample test (06:07).
- Presenter notes he chose the sizing rule himself, and that the "unseen" data is only unseen to the AIs' tooling: models were trained on knowledge of those years (02:17).
- Claude's out-of-sample result (1.53) is close to its training Calmar, but the return fell from 58.8% to 34.7%/yr.

## Links and monetization (description)

- Sponsor: Hostinger Managed Hermes, affiliate link, coupon code REVELIO for an extra 10% off (video mentions Black Friday sale up to 85% off, $4.99/month on 24 months). Sponsored video.
- Free code of the four strategies: https://github.com/Revelio-Trading/ai-trading-contest
- Free Hermes prompt: https://github.com/Revelio-Trading/hermes-vibecoding/blob/main/prompt-n1.txt
- No broker affiliate, paid course or signals service in the description or audio.
