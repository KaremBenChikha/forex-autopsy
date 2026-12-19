"""Idea 3b DESIGN: 'local currency depreciates during local trading hours' (Breedon & Ranaldo 2013, JMCB), applied to
the whole European session instead of the contest's 09-13 slice. Windows fixed by the paper's European-hours definition
(07/08/09 London to before the 16:00 fix), not by the hour scan; each logged."""
from clock import *
WD = weekdays(2005, 2020)
for ins in ["EUR_USD", "GBP_USD"]:
    S = Series(ins, 2005, 2020)
    for A, B in [((7, 0), (15, 55)), ((8, 0), (15, 55)), ((9, 0), (15, 55))]:
        for dl in [0, 1]:
            tr = clock_trades(S, WD, A, B, -1, "Europe/London", delay_min=dl, stop_pips=30)
            m = summarize(tr); log_trial("3b-europe-hours", f"{ins} short {A}-{B} London delay {dl}m stop30", "design", m)
            print(f"{ins} short {A}-{B} d{dl} {fmt(m)}", flush=True)
        f = tr[tr.filled]; print("   by year net:", f.groupby(pd.to_datetime(f.date).dt.year).net_pips.mean().round(1).to_dict())
