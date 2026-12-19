"""Idea 2b: month-end rebalancing into the London 16:00 fix, direction from month-to-date equity performance.
Economic reason: foreign investors who hold US equities (and US investors abroad) hedge or rebalance to fixed weights at
month end, executing at the WM/R 16:00 London fix. If US equities outperformed foreign equities (in USD) during the
month, foreign holders are over-weight USD assets and sell USD at the fix (Melvin & Prins 2015, Evans 2018 on fix flows).
Signal is known before the trade: MTD returns use the daily close (17:00 New York) of the business day BEFORE the LBD."""
import sys
from clock import *
DD = os.path.join(HERE, "data_daily")
def daily(ins):
    d = pd.read_parquet(f"{DD}/{ins}.parquet")
    d["date"] = (pd.to_datetime(d.time) + pd.Timedelta(hours=6)).dt.date
    return d.set_index("date").c
FOREIGN = {"EUR_USD": ("DE30_EUR", "EUR_USD", +1), "GBP_USD": ("UK100_GBP", "GBP_USD", +1), "USD_JPY": ("JP225_USD", "USD_JPY", -1)}

def signal_table(ins, y0, y1, lag_days=1):
    """For each month: LBD, sign to trade the PAIR (+1 long) = sgn(US MTD - foreign MTD in USD) * pair_orientation."""
    spx = daily("SPX500_USD"); fidx, fx, orient = FOREIGN[ins]
    fi = daily(fidx); fxs = daily(fx)
    if ins == "USD_JPY": fusd = fi / 1.0  # JP225_USD tracks the Nikkei level; convert to USD with USD/JPY
    df = pd.concat({"spx": spx, "fi": fi, "fx": fxs}, axis=1).dropna()
    if ins == "USD_JPY": df["f_usd"] = df.fi / df.fx
    else: df["f_usd"] = df.fi * df.fx
    df.index = pd.to_datetime(df.index)
    bd = pd.bdate_range(f"{y0}-01-01", f"{y1}-12-31"); s = pd.Series(bd, index=bd)
    out = []
    for (y, m), g in s.groupby([bd.year, bd.month]):
        lbd = g.iloc[-1]
        ref_end = g.iloc[-1 - lag_days]               # last close known before trading on the LBD
        prev = df[df.index < g.iloc[0]]
        cur = df[df.index <= ref_end]
        if len(prev) == 0 or len(cur) == 0: continue
        a, b = prev.iloc[-1], cur.iloc[-1]
        d = (b.spx / a.spx - 1) - (b.f_usd / a.f_usd - 1)
        out.append({"lbd": lbd.date(), "lbd1": g.iloc[-2].date(), "diff": d, "side": orient * int(np.sign(d))})
    return pd.DataFrame(out)

if __name__ == "__main__":
    PAIRS = sys.argv[1].split(",") if len(sys.argv) > 1 else ["EUR_USD", "GBP_USD", "USD_JPY"]
    y0, y1 = 2005, 2020
    for ins in PAIRS:
        S = Series(ins, y0, y1); sig = signal_table(ins, y0, y1)
        print(f"\n== {ins} month-end, trade in the direction implied by US-minus-foreign MTD equity return (DESIGN) ==")
        for name, A, B, dayshift in [("LBD 10:00-15:58", (10, 0), (15, 58), 0), ("LBD 14:00-15:58", (14, 0), (15, 58), 0),
                                     ("LBD 15:00-15:58", (15, 0), (15, 58), 0), ("LBD 15:30-15:58", (15, 30), (15, 58), 0),
                                     ("LBD post 16:05-17:00 (reverse)", (16, 5), (17, 0), 0)]:
            side = sig.side.values * (-1 if "reverse" in name else 1)
            for dl in [0, 1]:
                tr = clock_trades(S, list(sig.lbd), A, B, side, "Europe/London", delay_min=dl, stop_pips=40 if ins != "USD_JPY" else 40)
                m = summarize(tr)
                log_trial("2b-monthend-equity", f"{ins} {name} delay {dl}m stop40", "design", m)
                print(f"{name:32s} d{dl} {fmt(m)}", flush=True)
