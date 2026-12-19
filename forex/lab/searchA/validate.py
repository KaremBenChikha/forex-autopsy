"""VALIDATION (2021-2023) for the three nearest misses from DESIGN. Run once; every row logged."""
import sys
from gotobi import *
import clock, monthend
which = sys.argv[1]
if which == "gotobi":
    days = days_s5(2021, 2023)
    G = sorted(d for d in gotobi_days(2021, 2023) if str(d) in days)
    for kw in [dict(delay_s=5), dict(delay_s=15), dict(delay_s=60), dict(delay_s=5, off_s=-10)]:
        tr = run(short_fix, days, G, **kw); m = summarize(tr)
        log_trial("1-gotobi", f"short_off {kw}", "valid", m); print("gotobi short", kw, fmt(m), flush=True)
    # control: same trade on non-gotobi Tokyo business days (M1, delay 0 and 1 min)
    S = clock.Series("USD_JPY", 2021, 2023)
    NG = [d for d in clock.weekdays(2021, 2023) if d not in gotobi_days(2021, 2023) and tokyo_business(d)]
    for dl in [0, 1]:
        m = summarize(clock.clock_trades(S, NG, (9, 55), (10, 30), -1, "Asia/Tokyo", delay_min=dl, stop_pips=20))
        log_trial("1-gotobi", f"control non-gotobi short 09:55-10:30 M1 delay {dl}m", "valid", m); print("control", dl, fmt(m))
elif which == "monthend":
    S = clock.Series("USD_JPY", 2021, 2023); sig = monthend.signal_table("USD_JPY", 2021, 2023)
    for dl in [0, 1]:
        m = summarize(clock.clock_trades(S, list(sig.lbd), (10, 0), (15, 58), sig.side.values, "Europe/London", delay_min=dl, stop_pips=40))
        log_trial("2b-monthend-equity", f"USD_JPY LBD 10:00-15:58 delay {dl}m stop40", "valid", m); print("monthend", dl, fmt(m))
elif which == "euro":
    S = clock.Series("EUR_USD", 2021, 2023); WD = clock.weekdays(2021, 2023)
    for dl in [0, 1]:
        m = summarize(clock.clock_trades(S, WD, (9, 0), (13, 0), -1, "Europe/London", delay_min=dl, stop_pips=30))
        log_trial("3-eurusd-weekday", f"short 09-13 delay {dl}m stop30", "valid", m); print("euro 09-13", dl, fmt(m))
