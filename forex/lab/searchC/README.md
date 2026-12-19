# searchC: intraday patterns, same-day exit

Session drifts, range breakouts and fades, hour-of-day effects, all closed before 17:00 New York, at OANDA bid/ask.
Verdict: `FINDINGS.md`; every evaluation: `trials.csv`; movement-per-cost map: `map_hours.csv`, `map_sessions.csv`.

Core code: `lib.py` (fills, stops, sizing), `hyp.py` (hypotheses), `map.py`. Each `run_*.py` is one logged run.
Tests: `python -m pytest -q tests`.
