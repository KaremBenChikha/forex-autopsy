"""OANDA v20 bid/ask candle loader (READ-ONLY: only GET /instruments/.../candles and /pricing, /accounts summary).
Token is read from secrets/oanda-practice.env inside this module and never printed or logged."""
import json, os, time, urllib.request, urllib.parse, urllib.error
from datetime import datetime, timezone
import pandas as pd

FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
ROOT = FOREX
ENV_FILE = f"{ROOT}/secrets/oanda-practice.env"
CACHE = f"{ROOT}/lab/data/oanda"
HOST = "https://api-fxpractice.oanda.com"
PAUSE = 0.35  # seconds between requests: ~3 req/s, one connection at a time
COLS = ["time", "volume", "bid_o", "bid_h", "bid_l", "bid_c", "ask_o", "ask_h", "ask_l", "ask_c"]


def pip_size(instrument):
    return 0.01 if instrument.endswith("JPY") else 0.0001


def _env():
    d = {}
    for line in open(ENV_FILE):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            d[k.strip()] = v.strip().strip('"').strip("'")
    return d


def get(path, **params):
    """One GET against the practice host; returns parsed JSON. Retries on 429/5xx with backoff."""
    env = _env()
    url = f"{env.get('OANDA_HOST', HOST)}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + env["OANDA_API_TOKEN"],
                                               "Accept-Datetime-Format": "RFC3339"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                time.sleep(PAUSE)
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 5:
                time.sleep(2 ** attempt * 2)
                continue
            raise RuntimeError(f"OANDA HTTP {e.code} on {path}: {e.read()[:200]!r}") from None
        except (urllib.error.URLError, TimeoutError):
            if attempt == 5:
                raise
            time.sleep(2 ** attempt * 2)


def _iso(ts):
    # keep the microseconds: fetch_range resumes at last candle + 1 us, and dropping them re-requested that candle,
    # which wrote one duplicate row per 5000-candle page (fixed 2026-12-18, see the README's Corrections)
    return pd.Timestamp(ts).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%S.%f000Z")


def fetch_range(instrument, gran, start, end):
    """Download complete BA candles in [start, end) UTC, paging by 5000. Returns DataFrame (UTC, tz-aware)."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    start = start.tz_localize("UTC") if start.tzinfo is None else start.tz_convert("UTC")
    end = end.tz_localize("UTC") if end.tzinfo is None else end.tz_convert("UTC")
    rows, cur = [], start
    while cur < end:
        js = get(f"/v3/instruments/{instrument}/candles", **{"price": "BA", "granularity": gran, "count": 5000, "from": _iso(cur)})
        cs = js.get("candles", [])
        if not cs:
            break
        for c in cs:
            t = pd.Timestamp(c["time"])
            if t >= end:
                cur = end
                break
            if c["complete"]:
                rows.append((t, c["volume"], *(float(c[s][k]) for s in ("bid", "ask") for k in "ohlc")))
        else:
            nxt = pd.Timestamp(cs[-1]["time"]) + pd.Timedelta(microseconds=1)
            if nxt <= cur:
                break
            cur = nxt
            continue
        break
    df = pd.DataFrame(rows, columns=COLS)
    df["time"] = pd.to_datetime(df["time"], utc=True).astype("datetime64[ns, UTC]")
    return df.drop_duplicates("time").reset_index(drop=True)


def _month_file(instrument, gran, m):
    return f"{CACHE}/{instrument}/{gran}/{m.strftime("%Y-%m")}.parquet"


def load(instrument, gran="M1", start="2021-01-01", end=None, refresh=False, verbose=True):
    """BA candles as a DataFrame in UTC: time, volume, bid_o/h/l/c, ask_o/h/l/c, plus spread_pips (close ask-bid, in
    pips) . Months are cached as parquet (atomic write); the current (incomplete) month is re-fetched each call."""
    now = pd.Timestamp.now(tz="UTC")
    start = pd.Timestamp(start).tz_localize("UTC") if pd.Timestamp(start).tzinfo is None else pd.Timestamp(start)
    end = now if end is None else (pd.Timestamp(end).tz_localize("UTC") if pd.Timestamp(end).tzinfo is None else pd.Timestamp(end))
    os.makedirs(f"{CACHE}/{instrument}/{gran}", exist_ok=True)
    parts = []
    for m in pd.period_range(start.tz_localize(None).to_period("M"), end.tz_localize(None).to_period("M"), freq="M"):
        m0 = m.to_timestamp().tz_localize("UTC")
        m1 = (m + 1).to_timestamp().tz_localize("UTC")
        path = _month_file(instrument, gran, m)
        if os.path.exists(path) and not refresh and m1 <= now - pd.Timedelta(days=1):
            df = pd.read_parquet(path)
        else:
            if verbose:
                print(f"fetch {instrument} {gran} {m}", flush=True)
            df = fetch_range(instrument, gran, m0, min(m1, now))
            tmp = f"{path}.tmp{os.getpid()}"
            df.to_parquet(tmp, index=False)
            os.replace(tmp, path)  # atomic: readers see the old or the new file, never a partial one
        parts.append(df)
    out = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=COLS)
    out = out[(out.time >= start) & (out.time < end)].drop_duplicates("time").reset_index(drop=True)  # older caches
    out["spread_pips"] = (out.ask_c - out.bid_c) / pip_size(instrument)
    return out


def load_window(instrument, gran, start, end):
    """Small uncached fetch for a short window (e.g. an S5 window on one day). Returns same columns plus spread_pips."""
    df = fetch_range(instrument, gran, start, end)
    df["spread_pips"] = (df.ask_c - df.bid_c) / pip_size(instrument)
    return df


if __name__ == "__main__":
    import sys
    d = load(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    print(len(d), d.time.min(), d.time.max())
