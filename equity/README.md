# equity: can a $10,000 retail account beat the index?

Two searches, same protocol (design, validation, one holdout run per candidate, rules fixed in advance), real broker
costs (IBKR, Wealthsimple), benchmark SPY buy and hold.

- `etf/`: tactical ETF allocation (trend, dual momentum, volatility targeting, risk parity, defensive overlays, leveraged ETFs). 61 variants, 0 passed.
- `stocks/`: documented equity-market effects (mean reversion, calendar, overnight, factor ETFs, VIX term structure).
  91 variants, 0 passed.

Data is not included: `python etf/src/fetch.py` and `python stocks/src/fetch.py` download it into `data/`.
