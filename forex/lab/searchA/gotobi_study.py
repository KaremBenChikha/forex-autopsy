"""Idea 1 DESIGN scan on S5 (gotobi days 2005-2020). Every variant is logged to trials.csv."""
import sys
from gotobi import *
y0, y1 = 2005, 2020
days = days_s5(y0, y1)
G = sorted(d for d in gotobi_days(y0, y1) if str(d) in days)
print("gotobi days with S5 data:", len(G), "years", sorted({d.year for d in G}))
res = []
def go(name, fn, **kw):
    tr = run(fn, days, G, **kw)
    m = summarize(tr)
    log_trial("1-gotobi", f"{name} {kw}", "design", m)
    res.append((name, kw, m))
    print(f"{name:12s} {str(kw):60s} {fmt(m)}", flush=True)
    return tr

for off in [-60, -30, -10, 0, 10, 30, 60, 120]:
    go("short_off", short_fix, delay_s=5, off_s=off)
for dl in [15, 60]:
    go("short_off", short_fix, delay_s=dl, off_s=0)
for ex in [(10, 0), (10, 10), (10, 40)]:
    go("short_exit", short_fix, delay_s=5, exit_hm=ex)
for st in [10, 40]:
    go("short_stop", short_fix, delay_s=5, stop=st)
for place in [(9, 50), (9, 54)]:
    for k in [0.5, 1, 2, 3]:
        go("short_limit", short_limit, place_hm=place, k=k, expire_hm=(9, 57))
go("short_limit", short_limit, place_hm=(9, 54), k=1, expire_hm=(10, 5))
for st in [(9, 0), (9, 20), (9, 40)]:
    go("long_pre", long_pre, start_hm=st, exit_hm=(9, 54))
go("long_pre", long_pre, start_hm=(9, 0), exit_hm=(9, 50))
