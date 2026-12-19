"""Cross-check HistData 1-minute bars against Dukascopy 1-minute bars on the days fetched from both.
Finds the time offset that best aligns the two (to catch a timezone error) and the price difference."""
import glob, io, lzma, os, zipfile
import numpy as np, pandas as pd

FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
ROOT = FOREX
PT = {"EURUSD": 1e5, "USDJPY": 1e3}

def duka(f, pair, day):
    d = lzma.decompress(open(f, "rb").read())
    a = np.frombuffer(d, ">i4").reshape(-1, 6); v = np.frombuffer(d, ">f4").reshape(-1, 6)[:, 5]
    s = pd.Series(a[:, 2] / PT[pair], index=pd.Timestamp(day) + pd.to_timedelta(a[:, 0], unit="s"))
    return s[v > 0]

def hist(pair, year):
    z = zipfile.ZipFile(f"{ROOT}/raw/histdata/{pair}_{year}.zip")
    n = [x for x in z.namelist() if x.endswith(".csv")][0]
    df = pd.read_csv(io.BytesIO(z.read(n)), sep=";", header=None, names=["t", "o", "h", "l", "c", "v"])
    s = pd.Series(df.c.values, index=pd.to_datetime(df.t, format="%Y%m%d %H%M%S") + pd.Timedelta(hours=5))
    return s[~s.index.duplicated()]

files = [(f, "EURUSD", os.path.basename(f)[:10]) for f in glob.glob(f"{ROOT}/raw/EURUSD/2012-01-*.bi5")]
files += [(f, os.path.basename(f)[:6], os.path.basename(f)[7:17]) for f in glob.glob(f"{ROOT}/raw/dukascopy_spot/*.bi5")]
H = {}
for pair, day in {(p, d[:4]) for _, p, d in files}:
    H[(pair, day)] = hist(pair, day)
res = []
for f, pair, day in sorted(files):
    d = duka(f, pair, day)
    if len(d) < 100:
        continue
    h = H[(pair, day[:4])]
    best = []
    for off in range(-120, 121, 60):
        hh = h.copy(); hh.index = hh.index + pd.Timedelta(minutes=off)
        j = pd.concat([d.rename("duka"), hh.rename("hist")], axis=1, join="inner")
        if len(j) < 50:
            continue
        r = np.corrcoef(np.diff(j["duka"]), np.diff(j["hist"]))[0, 1]
        diff = (j["hist"] - j["duka"]).abs().median() / (0.01 if pair == "USDJPY" else 0.0001)
        best.append((r, off, diff, len(j)))
    if not best:
        continue
    r, off, diff, n = max(best)
    res.append((pair, day, off, r, diff, n))
    print(f"{pair} {day}: best shift {off:+4d} min  corr of 1-min changes {r:.3f}  median |price diff| {diff:.2f} pips  ({n} minutes)")

# After the fix: compare the BUILT 5-minute files (data_histdata) with Dukascopy aggregated to 5 minutes.
print("\nbuilt data_histdata M5 vs Dukascopy M5 (same timestamps):")
for f, pair, day in sorted(files):
    d = duka(f, pair, day)
    if len(d) < 100:
        continue
    d5 = d.resample("5min").last().dropna()
    b = pd.read_csv(f"{ROOT}/data_histdata/{pair}_M5.csv", parse_dates=["time"]).set_index("time").close
    j = pd.concat([d5.rename("duka"), b.rename("built")], axis=1, join="inner")
    pipv = 0.01 if pair == "USDJPY" else 0.0001
    print(f"  {pair} {day}: {len(j)} bars, median |close diff| {(j['duka'] - j['built']).abs().median() / pipv:.2f} pips, "
          f"max {(j['duka'] - j['built']).abs().max() / pipv:.2f}")
