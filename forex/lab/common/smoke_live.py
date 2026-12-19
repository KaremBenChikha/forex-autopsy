# Live smoke check, not a unit test: needs network and an OANDA practice token. run: python forex/lab/common/smoke_live.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oanda_data as o
d = o.load("EUR_USD", "M1", "2025-03-03", "2025-03-05", verbose=False)
assert str(d.time.dt.tz) == "UTC" and (d.ask_c >= d.bid_c).all() and d.time.is_monotonic_increasing and len(d) > 2000
w = o.load_window("USD_JPY", "S5", "2025-03-03 00:55", "2025-03-03 00:56")
assert 5 < len(w) <= 12 and (w.spread_pips > 0).all()
print("ok")
