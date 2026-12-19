"""Offline tests for the atlas scripts. atlas.py and rescore.py do all their work at import time, so atlas.py is run
as a script (runpy) in a tmp working directory with oanda_data.load replaced by a synthetic loader, and rescore's
small pure helper `first_at` is extracted from the file with ast (the rest of rescore needs market data and
`rerun/` modules that are not in this repo)."""
import ast
import os
import runpy

import numpy as np
import pandas as pd
import pytest

import oanda_data

HERE = os.path.dirname(os.path.abspath(__file__))
ATLAS_DIR = os.path.abspath(os.path.join(HERE, ".."))


def fake_m1(pair, **_):
    """Two January days of M1 bars (UTC). Spread 1.0 pip before 12:00 UTC, 3.0 pips from 12:00; one bad (negative) row."""
    t = pd.date_range("2024-01-09 00:00", periods=2 * 1440, freq="1min", tz="UTC")
    sp = np.where(t.hour < 12, 1.0, 3.0)
    sp[10] = -5.0                                           # crossed quote at 00:10 on day 1 must be dropped
    return pd.DataFrame({"time": t, "spread_pips": sp})


@pytest.fixture
def atlas_out(monkeypatch, tmp_path):
    monkeypatch.setattr(oanda_data, "load", lambda p, g, s, verbose=False: fake_m1(p))
    monkeypatch.chdir(tmp_path)                            # atlas.py writes to ./out relative to the cwd
    runpy.run_path(os.path.join(ATLAS_DIR, "atlas.py"), run_name="atlas_under_test")
    return tmp_path / "out"


def test_atlas_writes_all_outputs(atlas_out):
    names = sorted(p.name for p in atlas_out.iterdir())
    for n in ("overall.csv", "by_hour_utc.csv", "by_year.csv", "atlas_tables.md",
              "profile_london_0700_0800.csv", "profile_tokyo_0030_0135_utc.csv", "profile_rollover_ny_1630_1730.csv"):
        assert n in names
    assert len([n for n in names if n.startswith("profile_")]) == 6


def test_atlas_overall_stats_drop_negative_spreads(atlas_out):
    ov = pd.read_csv(atlas_out / "overall.csv", index_col=0)
    assert len(ov) == 10 and "EUR_USD" in ov.index
    row = ov.loc["EUR_USD"]
    assert row["count"] == 2 * 1440 - 1                    # the single negative row was removed
    assert row["median"] == pytest.approx(3.0)             # 1439 minutes at 1.0 and 1440 at 3.0: the middle one is 3.0
    # mean: day 1 has 719 half-day minutes at 1.0 (one dropped) + 720 at 3.0; day 2 720 + 720
    expected = ((719 + 720) * 1.0 + 1440 * 3.0) / (2 * 1440 - 1)
    assert row["mean"] == pytest.approx(expected)


def test_atlas_by_hour_and_by_year(atlas_out):
    H = pd.read_csv(atlas_out / "by_hour_utc.csv", header=[0, 1], index_col=0)
    assert H[("EUR_USD", "median")].loc[3] == pytest.approx(1.0)
    assert H[("EUR_USD", "median")].loc[15] == pytest.approx(3.0)
    assert H[("USD_JPY", "p90")].loc[0] == pytest.approx(1.0)
    Y = pd.read_csv(atlas_out / "by_year.csv", header=[0, 1], index_col=0)
    assert list(Y.index) == [2024]


def test_atlas_minute_profile_uses_local_clock_and_is_inclusive(atlas_out):
    prof = pd.read_csv(atlas_out / "profile_london_0700_0800.csv", header=[0, 1], index_col=0)
    assert prof.index[0] == "07:00" and prof.index[-1] == "08:00" and len(prof) == 61
    assert (prof[("EUR_USD", "median")] == 1.0).all()        # London winter time = UTC, 07:00-08:00 is in the cheap half
    roll = pd.read_csv(atlas_out / "profile_rollover_ny_1630_1730.csv", header=[0, 1], index_col=0)
    assert roll.index[0] == "16:30" and roll.index[-1] == "17:30"
    assert (roll[("EUR_USD", "median")] == 3.0).all()        # 16:30-17:30 NY = 21:30-22:30 UTC, expensive half


def _first_at():
    tree = ast.parse(open(os.path.join(ATLAS_DIR, "rescore.py")).read())
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "first_at")
    ns = {"pd": pd}
    exec(compile(ast.Module([fn], []), "rescore.first_at", "exec"), ns)
    return ns["first_at"]


def test_rescore_first_at_picks_first_candle_at_or_after_target_within_tolerance():
    first_at = _first_at()
    idx = pd.to_datetime(["2024-01-10 00:55:00", "2024-01-10 00:55:05", "2024-01-10 00:57:00"], utc=True)
    df = pd.DataFrame({"bid_o": [1.0, 2.0, 3.0]}, index=idx)
    assert first_at(df, "2024-01-10 00:55:05").bid_o == 2.0                    # naive timestamps are read as UTC
    assert first_at(df, pd.Timestamp("2024-01-10 00:55:01", tz="UTC")).bid_o == 2.0   # next candle after the target
    assert first_at(df, "2024-01-10 00:56:00", tol=90).bid_o == 3.0            # 60 s away, inside the 90 s tolerance
    assert first_at(df, "2024-01-10 00:56:00", tol=30) is None                 # nearest candle too far away
    assert first_at(df, "2024-01-10 01:30:00") is None                         # past the end of the data
