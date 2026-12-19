"""Idea 1e: gotobi on JPY crosses (DESIGN). The fix is a USD/JPY flow; crosses move with it through the yen leg."""
import sys
from clock import *
ins, y0 = sys.argv[1], int(sys.argv[2])
S = Series(ins, y0, 2020)
G = sorted(d for d in gotobi_days(y0, 2020))
for name, A, B, side in [("long 08:00-09:54 Tokyo, gotobi", (8, 0), (9, 54), +1), ("short 09:55-10:30 Tokyo, gotobi", (9, 55), (10, 30), -1)]:
    for dl in [0, 1]:
        m = summarize(clock_trades(S, G, A, B, side, "Asia/Tokyo", delay_min=dl, stop_pips=30))
        log_trial("1e-gotobi-cross", f"{ins} {name} {y0}-2020 delay {dl}m stop30", "design", m)
        print(f"{ins} {name} d{dl} {fmt(m)}", flush=True)
