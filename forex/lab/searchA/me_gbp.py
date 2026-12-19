"""Month-end GBP/USD long 15:00-15:57 London on the last London business day (cell picked from the 105-cell fix scan).
Stated reason (after the fact, so weak): month-end USD selling into the 16:00 WM/R fix by foreign holders of US assets
rebalancing/hedging; GBP/USD is the most fix-concentrated USD pair. Logged per period."""
import sys
from clock import *
from idea2_fix import daysets
period = sys.argv[1]
y0, y1 = {"design": (2005, 2020), "valid": (2021, 2023), "hold": (2024, 2026)}[period]
S = Series("GBP_USD", y0, y1); LBD = [d for d in daysets(y0, y1)["LBD"] if d < pd.Timestamp.now().date()]
for dl in [0, 1]:
    tr = clock_trades(S, LBD, (15, 0), (15, 57), +1, "Europe/London", delay_min=dl, stop_pips=30)
    m = summarize(tr); log_trial("2-monthend-gbp", f"GBP_USD long LBD 15:00-15:57 London delay {dl}m stop30", period, m)
    print(period, "delay", dl, fmt(m))
    if dl == 0: tr.to_csv(f"trades_me_gbp_{period}.csv", index=False)
