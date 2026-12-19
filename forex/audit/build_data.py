"""Build the judge's price files from raw 1-minute bid bars, in the format the README asks for.

    python build_data.py histdata     -> ../data_histdata/
    python build_data.py dukascopy    -> ../data_dukascopy/  (only the days that were downloaded)

Output: EURUSD_M5.csv, USDJPY_M5.csv (time = bar OPEN in UTC), fx_daily.csv (EUR, JPY in USD at 17:00 New York),
and a copy of the repo's markets.csv. Weekend bars (Fri 17:00 NY to Sun 17:00 NY) are removed, as the author did.
"""
import glob, io, lzma, os, struct, sys, zipfile

import numpy as np
import pandas as pd

FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
ROOT = FOREX
PAIRS = {"EURUSD": 1e5, "USDJPY": 1e3}          # Dukascopy point size


def m1_histdata(pair):
    frames = []
    for z in sorted(glob.glob(f"{ROOT}/raw/histdata/{pair}_*.zip")):
        zf = zipfile.ZipFile(z)
        name = [n for n in zf.namelist() if n.endswith(".csv")][0]
        df = pd.read_csv(io.BytesIO(zf.read(name)), sep=";", header=None,
                         names=["t", "open", "high", "low", "close", "volume"])
        df["raw"] = pd.to_datetime(df["t"], format="%Y%m%d %H%M%S")
        frames.append(df.drop(columns="t"))
    df = pd.concat(frames).drop_duplicates("raw").sort_values("raw").reset_index(drop=True)
    # HistData says "EST without daylight saving", but its clock moves with summer time (US rule to 2018, EU rule
    # after: see audit/histdata_clock.py and compare_sources.py). The feed (same prices as Dukascopy) opens each week
    # at Sunday 17:00 New York. So each week gets the offset that puts its first bar at Sunday 17:00 New York.
    week = (df.raw.diff() > pd.Timedelta(hours=24)).cumsum()
    first = df.groupby(week).raw.transform("first").dt.floor("h")
    ny_open = (first.dt.normalize() + pd.Timedelta(hours=17)).dt.tz_localize("America/New_York") \
        .dt.tz_convert("UTC").dt.tz_localize(None)                     # Sunday 17:00 New York of that date, in UTC
    off = (ny_open - first)
    bad = ~off.isin([pd.Timedelta(hours=4), pd.Timedelta(hours=5)]) | (first.dt.weekday != 6)
    if bad.any():   # a week that does not open on a Sunday (holidays, file start): take a neighbour week's offset
        print(pair, "weeks without a clean Sunday open:", len(set(first[bad])), sorted(set(first[bad].dt.date))[:8])
        off = off.mask(bad).ffill().bfill()
    print(pair, "offset hours used:", (off.dt.total_seconds() / 3600).value_counts().to_dict())
    df["time"] = df.raw + off
    return df.drop(columns="raw").set_index("time")


def m1_dukascopy(pair):
    rows = []
    for f in sorted(glob.glob(f"{ROOT}/raw/{pair}/*.bi5")):
        raw = open(f, "rb").read()
        if not raw:
            continue
        d = lzma.decompress(raw)
        a = np.frombuffer(d, dtype=">i4").reshape(-1, 6).astype(np.int64)   # native byte order (pandas 3 refuses big-endian)
        day = pd.Timestamp(os.path.basename(f)[:10])
        vol = np.frombuffer(d, dtype=">f4").reshape(-1, 6)[:, 5].astype(np.float64)
        df = pd.DataFrame({"time": day + pd.to_timedelta(a[:, 0], unit="s"),
                           "open": a[:, 1] / PAIRS[pair], "close": a[:, 2] / PAIRS[pair],
                           "low": a[:, 3] / PAIRS[pair], "high": a[:, 4] / PAIRS[pair], "volume": vol})
        rows.append(df[df.volume > 0])           # Dukascopy fills tick-less minutes with flat, zero-volume candles
    df = pd.concat(rows).sort_values("time").set_index("time")
    return df[["open", "high", "low", "close", "volume"]]


def drop_weekend(df):
    ny = df.index.tz_localize("UTC").tz_convert("America/New_York")
    wd, hr = ny.weekday, ny.hour
    weekend = ((wd == 4) & (hr >= 17)) | (wd == 5) | ((wd == 6) & (hr < 17))
    return df[~weekend]


def to_m5(m1):
    g = m1.resample("5min", label="left", closed="left")
    m5 = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(),
                       "close": g.close.last(), "volume": g.volume.sum()}).dropna(subset=["open"])
    return m5


def fx_daily(m5_eur, m5_jpy):
    """Value of 1 EUR and 1 JPY in USD at 17:00 New York each day: the close of the last bar before 17:00 NY."""
    out = {}
    for col, m5, inv in (("EUR", m5_eur, False), ("JPY", m5_jpy, True)):
        ny = m5.index.tz_localize("UTC").tz_convert("America/New_York")
        close_ny = ny + pd.Timedelta(minutes=5)
        # the NY trading date whose 17:00 this bar is before (bars closing at or before 17:00 belong to that date)
        date = (close_ny - pd.Timedelta(hours=17) - pd.Timedelta(seconds=1)).normalize() + pd.Timedelta(days=1)
        s = pd.Series(m5.close.values, index=date.tz_localize(None).date).groupby(level=0).last()
        out[col] = 1.0 / s if inv else s
    fx = pd.DataFrame(out).dropna()
    fx.index.name = "date"
    return fx


def main(src):
    out = f"{ROOT}/data_{src}"
    os.makedirs(out, exist_ok=True)
    m5 = {}
    for pair in PAIRS:
        m1 = m1_histdata(pair) if src == "histdata" else m1_dukascopy(pair)
        m5[pair] = drop_weekend(to_m5(m1))
        df = m5[pair].reset_index()
        df["time"] = df["time"].dt.strftime("%Y-%m-%d %H:%M:%S")
        df.to_csv(f"{out}/{pair}_M5.csv", index=False, float_format="%.6g")
        print(pair, len(df), df.time.iloc[0], "->", df.time.iloc[-1])
    fx = fx_daily(m5["EURUSD"], m5["USDJPY"])
    fx.to_csv(f"{out}/fx_daily.csv", float_format="%.8g")
    print("fx_daily", len(fx), fx.index[0], "->", fx.index[-1])
    import shutil
    shutil.copy(f"{ROOT}/repo/data/markets.csv", out)


if __name__ == "__main__":
    main(sys.argv[1])
