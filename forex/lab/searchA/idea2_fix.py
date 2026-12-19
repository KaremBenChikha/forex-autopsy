"""Idea 2 DESIGN scan on M1: London 16:00 WM/R fix, all days vs month-end, pre-fix drift and post-fix reversal.
Prints the mid move (pips, as a LONG of the pair) per window and day set, with t and quoted cost."""
import sys
from clock import *
PAIRS = sys.argv[1].split(",") if len(sys.argv) > 1 else ["EUR_USD", "GBP_USD", "USD_JPY"]
y0, y1 = 2005, 2020
def daysets(y0, y1):
    bd = pd.bdate_range(f"{y0}-01-01", f"{y1}-12-31")
    s = pd.Series(bd, index=bd); g = s.groupby([bd.year, bd.month])
    lbd = set(g.last().dt.date); l2 = set(g.nth(-2).dt.date); l3 = set(g.nth(-3).dt.date)
    fbd = set(g.first().dt.date)
    qe = {d for d in lbd if d.month in (3, 6, 9, 12)}
    alld = [d.date() for d in bd]
    return {"all": alld, "not_me": [d for d in alld if d not in lbd | l2 | l3 | fbd], "LBD": sorted(lbd),
            "LBD-1": sorted(l2), "LBD-2": sorted(l3), "FBD": sorted(fbd), "QE": sorted(qe)}
WIN = {"pre 15:00-15:57": ((15, 0), (15, 57)), "pre 15:30-15:57": ((15, 30), (15, 57)),
       "fix 15:57-16:03": ((15, 57), (16, 3)), "post 16:03-17:00": ((16, 3), (17, 0)), "post 16:05-16:30": ((16, 5), (16, 30))}
if __name__ == "__main__":
  DS = daysets(y0, y1)
  for ins in PAIRS:
      S = Series(ins, y0, y1)
      print(f"\n== {ins} DESIGN {y0}-{y1} (long-the-pair mid move, pips; cost = round-trip quoted half-spreads + 0.2) ==")
      for wn, (a, b) in WIN.items():
          line = []
          for dn, ds in DS.items():
              tr = clock_trades(S, ds, a, b, +1, "Europe/London", delay_min=0, stop_pips=10**6)
              f = tr[tr.filled]
              log_trial("2-londonfix", f"{ins} {wn} {dn} long-the-pair d0 (direction chosen after)", "design", summarize(tr))
              line.append(f"{dn} {f.mid_move.mean():+.2f} (t {tstat(f.mid_move):+.1f}, c {f.cost_pips.mean():.1f}, n {len(f)})")
          print(f"{wn:18s} | " + " | ".join(line), flush=True)
