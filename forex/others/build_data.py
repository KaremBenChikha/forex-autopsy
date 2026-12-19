"""Build the judge's price files for Grok, Gemini and ChatGPT from OANDA bid candles (and QQQ from Yahoo).

Output: others/data/ with the author's markets.csv (copied unchanged) and
  QQQ_D1.csv, US500_D1.csv, JP225_D1.csv, XAUUSD_D1.csv, US500_M5.csv, DE40_M5.csv, fx_daily.csv
in the format the README asks for (usage: build_data.py [m5]; daily files first, 5-minute files once downloaded): time = bar open in UTC, bid prices, daily bars 17:00 to 17:00 New York.

Mapping (the author used Dukascopy bid bars; we use OANDA's, the broker we would trade at):
  US500 <- SPX500_USD, DE40 <- DE30_EUR, JP225 <- JP225Y_JPY (Nikkei in yen, like the author's), XAUUSD <- XAU_USD,
  QQQ <- Yahoo Finance daily (split adjusted, no dividends), fx_daily <- OANDA EUR_USD and USD_JPY daily closes.
"""
import json
import os
import shutil
import sys

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
sys.path.insert(0, f"{ROOT}/lab/common")
import oanda_data as o  # noqa: E402

OUT = f"{ROOT}/others/data"
END = "2026-12-01"


CACHE = f"{ROOT}/others/cache"


def daily(ins):
    return pd.read_parquet(f"{CACHE}/{ins}_D.parquet")


def m5(ins, start):
    """OANDA M5 candles before 2020-12, then M5 built from the M1 candles (same thing, fewer downloads)."""
    a = o.load(ins, "M5", start, "2020-12-01", verbose=False)
    b = o.load(ins, "M1", "2020-12-01", END, verbose=False)
    b5 = m1_to_m5(b)
    return pd.concat([a[a.time < pd.Timestamp("2020-12-01", tz="UTC")], b5], ignore_index=True)


def m1_to_m5(b):
    g = b.set_index("time").resample("5min", label="left", closed="left")
    return pd.DataFrame({"volume": g.volume.sum(), "bid_o": g.bid_o.first(), "bid_h": g.bid_h.max(),
                         "bid_l": g.bid_l.min(), "bid_c": g.bid_c.last()}).dropna().reset_index()


def bars_frame(d, gran):
    d = d[d.volume > 0].drop_duplicates("time").sort_values("time")  # the loader repeats a candle at some page edges
    t = d.time.dt.tz_convert("UTC").dt.tz_localize(None)
    df = pd.DataFrame({"time": t.dt.strftime("%Y-%m-%d %H:%M:%S"), "open": d.bid_o, "high": d.bid_h,
                       "low": d.bid_l, "close": d.bid_c, "volume": d.volume})
    # drop weekend bars (New York clock), as the author did; Sunday evening opens belong to Monday's session
    ny = d.time.dt.tz_convert("America/New_York")
    keep = ~((ny.dt.weekday == 5) | ((ny.dt.weekday == 4) & (ny.dt.hour >= 17) & (gran != "D")))
    return df[keep.values]


def bid_file(ins, gran, name, start):
    d = daily(ins) if gran == "D" else m5(ins, start)
    df = bars_frame(d, gran)
    df.to_csv(f"{OUT}/{name}.csv", index=False)
    print(name, len(df), df.time.iloc[0], df.time.iloc[-1])


def close_date(d):
    return (d.time.dt.tz_convert("America/New_York") + pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d")


def qqq_stamp(timestamps):
    day = pd.to_datetime(timestamps, unit="s", utc=True).tz_convert("America/New_York").normalize()
    return (day.tz_localize(None) - pd.Timedelta(hours=7)).tz_localize("America/New_York").tz_convert("UTC")


def main():
    os.makedirs(OUT, exist_ok=True)
    shutil.copy(f"{ROOT}/repo/data/markets.csv", f"{OUT}/markets.csv")
    if "m5" in sys.argv[1:]:
        bid_file("SPX500_USD", "M5", "US500_M5", "2011-11-01")
        bid_file("DE30_EUR", "M5", "DE40_M5", "2011-11-01")
        return
    bid_file("SPX500_USD", "D", "US500_D1", "2011-06-01")
    bid_file("JP225Y_JPY", "D", "JP225_D1", "2011-06-01")
    bid_file("XAU_USD", "D", "XAUUSD_D1", "2011-06-01")

    # fx_daily: value of one EUR and one JPY in USD at 17:00 New York (close of the OANDA daily candle), dated by that day
    eu = daily("EUR_USD")
    uj = daily("USD_JPY")


    fx = pd.merge(pd.DataFrame({"date": close_date(eu), "EUR": eu.bid_c}),
                  pd.DataFrame({"date": close_date(uj), "JPY": 1.0 / uj.bid_c}), on="date")
    fx.to_csv(f"{OUT}/fx_daily.csv", index=False)
    print("fx_daily", len(fx), fx.date.iloc[0], fx.date.iloc[-1])

    # QQQ from Yahoo's chart JSON: the bar of a trading day is stamped 17:00 New York of the calendar day before
    js = json.load(open(f"{ROOT}/raw/qqq/qqq_yahoo.json"))["chart"]["result"][0]
    q = js["indicators"]["quote"][0]
    stamp = qqq_stamp(js["timestamp"])
    qq = pd.DataFrame({"time": stamp.tz_localize(None).strftime("%Y-%m-%d %H:%M:%S"), "open": q["open"],
                       "high": q["high"], "low": q["low"], "close": q["close"], "volume": q["volume"]}).dropna()
    qq = qq[(qq.time >= "2011-06-01") & (qq.time < "2026-11-28")]
    qq.to_csv(f"{OUT}/QQQ_D1.csv", index=False)
    print("QQQ_D1", len(qq), qq.time.iloc[0], qq.time.iloc[-1])


if __name__ == "__main__":
    main()
