"""Idea 4 DESIGN: other clock effects with a stated cause. Each logged as a trial."""
import sys
from clock import *
from lib import gotobi_days
def run(ins, name, A, B, side, tz, ds, stop=30, dls=(0, 1), y=(2005, 2020)):
    S = SER.setdefault(ins, Series(ins, *y))
    for dl in dls:
        tr = clock_trades(S, ds, A, B, side, tz, delay_min=dl, stop_pips=stop)
        m = summarize(tr); log_trial("4-clock", f"{ins} {name} delay {dl}m stop{stop}", "design", m)
        print(f"{ins} {name:44s} d{dl} {fmt(m)}", flush=True)
    return tr
SER = {}
WD = weekdays(2005, 2020)
G = gotobi_days(2005, 2020)
NG = [d for d in WD if d not in G and tokyo_business(d)]
which = sys.argv[1] if len(sys.argv) > 1 else "all"
if which in ("all", "tokyo"):
    # Tokyo morning dollar demand from importers exists every business day, strongest on gotobi (control for idea 1)
    run("USD_JPY", "long 08:00-09:54 Tokyo, non-gotobi", (8, 0), (9, 54), +1, "Asia/Tokyo", NG)
    run("USD_JPY", "long 08:00-09:54 Tokyo, gotobi", (8, 0), (9, 54), +1, "Asia/Tokyo", sorted(G))
    run("USD_JPY", "short 09:56-10:30 Tokyo, non-gotobi", (9, 56), (10, 30), -1, "Asia/Tokyo", NG)
    for ins in ["EUR_JPY", "AUD_JPY"]:   # crosses: the fix is USD/JPY, crosses move through the yen leg
        run(ins, "long 08:00-09:54 Tokyo, gotobi", (8, 0), (9, 54), +1, "Asia/Tokyo", sorted(G))
        run(ins, "short 09:56-10:30 Tokyo, gotobi", (9, 56), (10, 30), -1, "Asia/Tokyo", sorted(G))
if which in ("all", "other"):
    # NY 10:00 option expiry: pinning into the cut, release after; trade a fade of 09:00-09:58 move after the cut
    for ins in ["EUR_USD", "USD_JPY"]:
        S = SER.setdefault(ins, Series(ins, 2005, 2020))
        pre = clock_trades(S, WD, (9, 0), (9, 58), +1, "America/New_York", delay_min=0, stop_pips=10**6)
        side = -np.sign(np.nan_to_num(pre.mid_move.values)).astype(int)
        run(ins, "fade 09:00-09:58 NY move, 10:00-11:00 NY", (10, 0), (11, 0), side, "America/New_York", WD)
    # London open: European participants trade against the Asian-session move (Ranaldo 2009 intraday reversal)
    S = SER.setdefault("EUR_USD", Series("EUR_USD", 2005, 2020))
    asia = clock_trades(S, WD, (0, 0), (7, 0), +1, "Europe/London", delay_min=0, stop_pips=10**6)
    side = -np.sign(np.nan_to_num(asia.mid_move.values)).astype(int)
    run("EUR_USD", "fade 00:00-07:00 London move, 07:00-10:00", (7, 0), (10, 0), side, "Europe/London", WD)
    # Day of week: Friday afternoon USD buying for weekend hedges? (weak prior) EUR/USD Friday 12:00-16:00 London short
    fr = [d for d in WD if d.weekday() == 4]
    run("EUR_USD", "short Friday 12:00-16:00 London", (12, 0), (16, 0), -1, "Europe/London", fr)
