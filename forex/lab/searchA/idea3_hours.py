"""Idea 3 exploration (DESIGN only): EUR/USD mid change by London hour, weekdays, with the quoted spread at each hour."""
import sys
from clock import *
y1 = int(sys.argv[1]) if len(sys.argv) > 1 else 2020
S = Series("EUR_USD", 2005, y1)
ds = [d for d in weekdays(2005, y1) if d < pd.Timestamp(DESIGN[1]).date()]
rows = []
for h in range(0, 23):
    tr = clock_trades(S, ds, (h, 0), (h + 1, 0), -1, "Europe/London", delay_min=0, stop_pips=10**6)
    f = tr[tr.filled]
    yrs = pd.to_datetime(f.date).dt.year
    rows.append({"hour_london": f"{h:02d}-{h+1:02d}", "n": len(f), "short_mid_pips": -f.mid_move.mean(),
                 "t": tstat(-f.mid_move), "cost_pips": f.cost_pips.mean(),
                 "post2010_short_mid": -f[yrs >= 2010].mid_move.mean(), "post2015_short_mid": -f[yrs >= 2015].mid_move.mean()})
print(pd.DataFrame(rows).round(2).to_string(index=False))
