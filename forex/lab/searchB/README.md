# searchB: low-turnover FX (carry, trend, momentum, value)

Daily signals held for days to weeks, with OANDA's financing markup charged on every position. Verdict: `FINDINGS.md`;
every evaluation: `trials.csv`; holdout runs: `holdout_log.csv`; tables: `table_rows.md`, `table.json`.

Core code: `engine.py` (portfolio engine, vol targeting, financing), `strategies.py`. Data: `fetch_daily.py`,
`fetch_rates.py` (FRED), `instruments.py` (OANDA financing table, needs a practice token).
Tests: `python -m pytest -q tests`.
