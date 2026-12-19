# atlas: what OANDA really charges

Measures OANDA's retail spread by hour, at the Tokyo fix, the London fix and the New York rollover, checks the
history against live quotes, finds where the candle history stops being trustworthy, and rescores the two contest legs
on these measured costs at fill delays from 0 s to 1 minute. Write-up: `ATLAS.md`; tables in `out/`.

Scripts: `download_m1.py`, `fetch_s5.py` (data), `atlas.py`, `atlas_s5.py` (spread tables), `live_sample.py` (live
quotes; the samples themselves are not published), `rescore.py` (the rescore). Tests: `python -m pytest -q tests`.
