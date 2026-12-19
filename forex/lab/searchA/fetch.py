"""Background downloader for searchA. READ-ONLY candle GETs via lab/common/oanda_data.get (token loaded there, never printed).
M1 months go to the shared cache layout lab/data/oanda/<ins>/M1/YYYY-MM.parquet (atomic writes, same columns as the
shared loader). S5 windows around fixes go to lab/data/oanda/<ins>/S5win_<tag>/YYYY.parquet."""
import sys, os
import pandas as pd
FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
sys.path.insert(0, (FOREX + "/lab/common"))
import oanda_data as o

CACHE = o.CACHE
ONLY = None  # optional set of dates to restrict S5 windows

def save(df, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)

def m1_months(ins, y0, y1):
    for m in pd.period_range(f"{y0}-01", f"{y1}-12", freq="M"):
        path = f"{CACHE}/{ins}/M1/{m.year:04d}-{m.month:02d}.parquet"
        if os.path.exists(path):
            continue
        m0 = m.to_timestamp().tz_localize("UTC"); m1 = (m + 1).to_timestamp().tz_localize("UTC")
        now = pd.Timestamp.now(tz="UTC")
        if m1 > now - pd.Timedelta(days=1):
            continue  # incomplete month: leave to the shared loader
        df = o.fetch_range(ins, "M1", m0, m1)
        save(df, path)
        print(ins, "M1", m, len(df), flush=True)

def s5_windows(ins, tag, y0, y1, h0, h1, tz):
    """For each weekday, fetch S5 BA candles from local time h0 to h1 (hours, float) in timezone tz."""
    for y in range(y0, y1 + 1):
        path = f"{CACHE}/{ins}/S5win_{tag}/{y}.parquet"
        if os.path.exists(path) and y < pd.Timestamp.now().year:
            continue
        parts = []
        for d in pd.bdate_range(f"{y}-01-01", f"{y}-12-31"):
            if ONLY is not None and d.date() not in ONLY:
                continue
            a = pd.Timestamp(d.date()).tz_localize(tz) + pd.Timedelta(hours=h0)
            b = pd.Timestamp(d.date()).tz_localize(tz) + pd.Timedelta(hours=h1)
            if b > pd.Timestamp.now(tz="UTC") - pd.Timedelta(minutes=10):
                break
            df = o.fetch_range(ins, "S5", a.tz_convert("UTC"), b.tz_convert("UTC"))
            if len(df):
                df["day"] = str(d.date()); parts.append(df)
        if parts:
            save(pd.concat(parts, ignore_index=True), path)
        print(ins, "S5", tag, y, sum(len(p) for p in parts), flush=True)

if __name__ == "__main__":
    job = sys.argv[1]
    if job == "m1":
        for ins in sys.argv[2].split(","):
            m1_months(ins, int(sys.argv[3]), int(sys.argv[4]))
    elif job == "tokyo":   # 09:00 to 10:45 Tokyo, gotobi days only (lib.gotobi_days)
        from lib import gotobi_days
        ONLY = gotobi_days(2005, 2026)
        for ins in sys.argv[2].split(","):
            s5_windows(ins, "tokyo0900", int(sys.argv[3]), int(sys.argv[4]), 9.0, 10.75, "Asia/Tokyo")
    elif job == "london":  # 15:30 to 16:30 London
        for ins in sys.argv[2].split(","):
            s5_windows(ins, "london1530", int(sys.argv[3]), int(sys.argv[4]), 15.5, 16.5, "Europe/London")

def s5_monthend(ins, y0, y1, h0=15.0, h1=16.5, tz="Europe/London", tag="london1500me"):
    """S5 windows on the last 3 and first 2 London business days of each month only (month-end flow study)."""
    for y in range(y0, y1 + 1):
        path = f"{CACHE}/{ins}/S5win_{tag}/{y}.parquet"
        if os.path.exists(path) and y < pd.Timestamp.now().year:
            continue
        bd = pd.bdate_range(f"{y}-01-01", f"{y}-12-31")
        s = pd.Series(bd, index=bd)
        pick = set()
        for _, g in s.groupby([bd.year, bd.month]):
            pick |= set(g.iloc[-3:]) | set(g.iloc[:2])
        parts = []
        for d in sorted(pick):
            a = pd.Timestamp(d.date()).tz_localize(tz) + pd.Timedelta(hours=h0)
            b = pd.Timestamp(d.date()).tz_localize(tz) + pd.Timedelta(hours=h1)
            if b > pd.Timestamp.now(tz="UTC") - pd.Timedelta(minutes=10):
                break
            df = o.fetch_range(ins, "S5", a.tz_convert("UTC"), b.tz_convert("UTC"))
            if len(df):
                df["day"] = str(d.date()); parts.append(df)
        if parts:
            save(pd.concat(parts, ignore_index=True), path)
        print(ins, "S5", tag, y, sum(len(p) for p in parts), flush=True)

if __name__ == "__main__" and sys.argv[1] == "monthend":
    for ins in sys.argv[2].split(","):
        s5_monthend(ins, int(sys.argv[3]), int(sys.argv[4]))
