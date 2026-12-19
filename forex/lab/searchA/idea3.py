"""Idea 3 DESIGN: the contest's EUR/USD weekday short (09:00-13:00 London).
Economic reason offered: euro-area corporates and real-money accounts sell EUR during European hours to fund USD needs,
with Asian/US sessions absorbing it (Breedon & Ranaldo 2013 'Intraday patterns in FX returns': local currency
depreciates during local trading hours). Checked hour by hour, cheaper sub-windows, and against dollar-trend conditioning."""
import sys
from clock import *
S = Series("EUR_USD", 2005, 2020)
ds = [d for d in weekdays(2005, 2020)]
dly = pd.read_parquet(os.path.join(HERE, "data_daily", "EUR_USD.parquet"))
dly["date"] = (pd.to_datetime(dly.time) + pd.Timedelta(hours=6)).dt.date
c = dly.set_index("date").c
sma = c.rolling(50).mean()
trend = (c < sma).astype(int) * 2 - 1        # -1 = euro below 50d average (dollar uptrend) ... sign of the trend: +1 euro up
trend = -trend  # now -1 means downtrend (short-friendly)
trend_prev = trend.shift(1)                   # known before the trading day starts
def tr_side(dates, only_short=True):
    s = np.array([trend_prev.get(d, np.nan) for d in dates])
    if only_short: return np.where(s == -1, -1, 0)
    return np.nan_to_num(s).astype(int)

# hour-by-hour scan, logged (23 trials)
for h in range(0, 23):
    tr = clock_trades(S, ds, (h, 0), (h + 1, 0), -1, "Europe/London", delay_min=0, stop_pips=30)
    log_trial("3-eurusd-hour", f"short {h:02d}-{h+1:02d} London d0 stop30", "design", summarize(tr))
for name, A, B, side in [("short 09-13", (9, 0), (13, 0), -1), ("short 10-12", (10, 0), (12, 0), -1),
                         ("short 11-12", (11, 0), (12, 0), -1), ("short 11-13", (11, 0), (13, 0), -1),
                         ("short 09-13 if downtrend", (9, 0), (13, 0), "trendshort"),
                         ("trend-follow 09-13", (9, 0), (13, 0), "trendboth"),
                         ("short 11-12 if downtrend", (11, 0), (12, 0), "trendshort")]:
    sd = tr_side(ds, True) if side == "trendshort" else tr_side(ds, False) if side == "trendboth" else side
    for dl in [0, 1]:
        tr = clock_trades(S, ds, A, B, sd, "Europe/London", delay_min=dl, stop_pips=30)
        m = summarize(tr); log_trial("3-eurusd-weekday", f"{name} delay {dl}m stop30", "design", m)
        print(f"{name:26s} d{dl} {fmt(m)}", flush=True)
        if dl == 1:
            f = tr[tr.filled]; print("   by year net pips:", f.groupby(pd.to_datetime(f.date).dt.year).net_pips.mean().round(1).to_dict())
