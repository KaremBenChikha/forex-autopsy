"""Infer HistData's clock: the FX week opens at Sunday 17:00 New York (local, with DST). Look at the raw time stamp of
the first bar of each week, and of the daily 17:00 NY rollover gap, by season."""
import glob, io, os, zipfile
import pandas as pd
FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
ROOT = FOREX
for pair in ("EURUSD", "USDJPY"):
    rows = []
    for z in sorted(glob.glob(f"{ROOT}/raw/histdata/{pair}_*.zip")):
        zf = zipfile.ZipFile(z); n = [x for x in zf.namelist() if x.endswith(".csv")][0]
        t = pd.to_datetime(pd.read_csv(io.BytesIO(zf.read(n)), sep=";", header=None, usecols=[0])[0], format="%Y%m%d %H%M%S")
        t = pd.Series(t.drop_duplicates().sort_values().values)
        gap = t.diff() > pd.Timedelta(hours=24)            # weekend gaps: the bar after is the week's first bar
        rows.append(t[gap])
    first = pd.concat(rows)
    ny_dst = first.dt.tz_localize("Etc/GMT+5").dt.tz_convert("America/New_York").apply(lambda x: x.dst() != pd.Timedelta(0))
    eu_dst = first.dt.tz_localize("Etc/GMT+5").dt.tz_convert("Europe/London").apply(lambda x: x.dst() != pd.Timedelta(0))
    df = pd.DataFrame({"t": first.values, "hm": first.dt.strftime("%H:%M").values, "us": ny_dst.values, "eu": eu_dst.values})
    df["year"] = df.t.dt.year
    print(pair, "first bar of week (raw HistData time), by summer-time state (US, EU):")
    print(df.groupby(["us", "eu"]).hm.agg(lambda s: s.value_counts().head(3).to_dict()).to_string())
    print(df.groupby(["year", "us", "eu"]).hm.agg(lambda s: s.mode().iloc[0]).unstack([1, 2]).to_string(), "\n")
