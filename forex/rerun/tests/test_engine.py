"""Offline tests of engine.py (fill, delay, stop and cost logic) on synthetic bars."""
import math

import numpy as np
import pandas as pd
import pytest

import engine as E
import claude


@pytest.fixture(autouse=True)
def _clean_engine_state():
    saved = dict(E._cache)
    E._cache.clear()
    yield
    E._cache.clear()
    E._cache.update(saved)
    E.set_costs()


def make_df(index, open_=1.1, overrides=None, high_overrides=None):
    df = pd.DataFrame({"open": open_, "high": open_, "low": open_, "close": open_}, index=index)
    for t, v in (overrides or {}).items():
        df.loc[pd.Timestamp(t), ["open", "high", "low", "close"]] = v
    for t, v in (high_overrides or {}).items():
        df.loc[pd.Timestamp(t), "high"] = v
    return df


def install(index5, **kw):
    """Same synthetic bars for both pairs (the engine unions their bar closes)."""
    df = make_df(index5, **kw)
    E._cache[("EURUSD", "M5")] = E.Bars(df)
    E._cache[("USDJPY", "M5")] = E.Bars(make_df(index5, open_=150.0))
    return df


# Winter, London = UTC. Wed 2024-01-10 and Thu 2024-01-11 have >= 600 prior bars at the 09:00 entry.
IDX5 = pd.date_range("2024-01-08 00:00", "2024-01-11 18:00", freq="5min")


def test_set_costs_scalar_dict_and_restore():
    E.set_costs(1.0, 7.0 / 1e5)
    assert claude.SPREAD["EURUSD"] == pytest.approx(1e-4)
    assert claude.SPREAD["USDJPY"] == pytest.approx(0.01)
    assert claude.COMMISSION == pytest.approx(7e-5)
    E.set_costs({"EURUSD": 2.0, "USDJPY": 3.0})
    assert claude.SPREAD["EURUSD"] == pytest.approx(2e-4)
    assert claude.SPREAD["USDJPY"] == pytest.approx(0.03)
    assert claude.COMMISSION == 0.0                    # commission None with a spread -> zero
    E.set_costs()
    assert claude.SPREAD == E.AUTHOR_SPREAD
    assert claude.COMMISSION == E.AUTHOR_COMMISSION


def test_pip_sizes_and_cost_bp_arithmetic():
    assert E.PIP == {"USDJPY": 0.01, "EURUSD": 0.0001}
    E.set_costs(1.0, 0.0)
    # EURUSD at 1.25: one pip = 1e-4 / 1.25 = 0.8 bp. USDJPY at 100: 0.01 / 100 = 1 bp.
    assert claude.cost_bp("EURUSD", 1.25) == pytest.approx(0.8)
    assert claude.cost_bp("USDJPY", 100.0) == pytest.approx(1.0)


def test_bars_reads_csv_from_data_histdata(tmp_path, monkeypatch):
    (tmp_path / "data_histdata").mkdir()
    pd.DataFrame({"time": ["2024-01-02 00:00:00", "2024-01-02 00:05:00"], "open": [1.0, 1.1], "high": [1.2, 1.2],
                  "low": [0.9, 1.0], "close": [1.1, 1.15], "volume": [1, 1]}).to_csv(
        tmp_path / "data_histdata" / "EURUSD_M5.csv", index=False)
    monkeypatch.setattr(E, "ROOT", str(tmp_path))
    b = E.bars("EURUSD", "M5")
    assert b.time.dtype == np.dtype("datetime64[ns]")
    assert list(b.open) == [1.0, 1.1]
    assert b.ns[1] - b.ns[0] == 5 * 60 * 10**9
    assert E.bars("EURUSD", "M5") is b                 # cached


def test_signals_m5_fill_exit_at_next_open_after_clock_time():
    install(IDX5, overrides={"2024-01-10 13:00": 1.0990})
    s = E.signals("euro_short", fill="M5", delay=0)
    assert list(s.day) == [pd.Timestamp("2024-01-10"), pd.Timestamp("2024-01-11")]   # earlier days: < 600 bars
    r = s.iloc[0]
    assert r.entry_time == pd.Timestamp("2024-01-10 09:00")
    assert r.exit_time == pd.Timestamp("2024-01-10 13:00")
    assert not r.stopped
    assert r.p_in == pytest.approx(1.1) and r.p_out == pytest.approx(1.0990)
    assert r.gross_pips == pytest.approx(10.0)         # short gains 10 pips
    assert r.raw_bp == pytest.approx(-1e4 * math.log(1.0990 / 1.1))   # paper move with zero costs
    assert claude.SPREAD == E.AUTHOR_SPREAD            # costs restored afterwards


def test_signals_short_stop_charges_spread_on_the_ask():
    # last close 1.1 -> stop 1% above = 1.111. A bar at 11:00 spikes to 1.115.
    install(IDX5, high_overrides={"2024-01-11 11:00": 1.115})
    s = E.signals("euro_short", fill="M5", delay=0)
    r = s[s.day == pd.Timestamp("2024-01-11")].iloc[0]
    assert r.stopped and r.exit_time == pd.Timestamp("2024-01-11 11:00")
    # exit = max(stop, open + spread) - spread, with the author's 0.1 pip = 0.00001 spread
    assert r.p_out == pytest.approx(1.111 - 0.00001)
    assert r.gross_pips == pytest.approx(-(1.111 - 0.00001 - 1.1) / 1e-4)
    s0 = E.signals("euro_short", fill="M5", delay=0, spread_for_stop_pips=0.0)
    r0 = s0[s0.day == pd.Timestamp("2024-01-11")].iloc[0]
    assert r0.p_out == pytest.approx(1.111)
    assert r0.gross_pips == pytest.approx(-110.0)


def test_signals_m1_delay_moves_entry_and_exit_later():
    install(IDX5)
    idx1 = pd.date_range("2024-01-08 00:00", "2024-01-11 18:00", freq="min")
    E._cache[("EURUSD", "M1")] = E.Bars(make_df(idx1, overrides={"2024-01-10 13:01": 1.098}))
    s1 = E.signals("euro_short", fill="M1", delay=1)
    r1 = s1[s1.day == pd.Timestamp("2024-01-10")].iloc[0]
    assert r1.entry_time == pd.Timestamp("2024-01-10 09:01")
    assert r1.exit_time == pd.Timestamp("2024-01-10 13:01")
    assert r1.gross_pips == pytest.approx(20.0)
    s0 = E.signals("euro_short", fill="M1", delay=0)
    r0 = s0[s0.day == pd.Timestamp("2024-01-10")].iloc[0]
    assert r0.entry_time == pd.Timestamp("2024-01-10 09:00")
    assert r0.gross_pips == pytest.approx(0.0)          # the 13:00 minute is still at 1.1


def test_switch_on_sums_last_n_paper_results_after_costs(monkeypatch):
    monkeypatch.setitem(claude.SWITCH, False, 3)
    raw = [10.0, -30.0, 5.0, 5.0, 5.0, -50.0]
    sig = pd.DataFrame({"tag": "euro_short", "pair": "EURUSD", "p5_in": 1.0, "raw_bp": raw})
    on = E.switch_on(sig, cost_pips=1.0)               # 1 pip at price 1.0 = 1 bp per trade
    # paper results 9, -31, 4, 4, 4, -51. First 3 signals always on; then the sum of the last 3 must be > 0.
    assert list(on) == [True, True, True, False, False, True]
    assert claude.SPREAD == E.AUTHOR_SPREAD            # costs restored


def test_switch_on_cost_can_flip_the_switch(monkeypatch):
    monkeypatch.setitem(claude.SWITCH, False, 2)
    sig = pd.DataFrame({"tag": "euro_short", "pair": "EURUSD", "p5_in": 1.0, "raw_bp": [2.0, 2.0, 2.0]})
    assert list(E.switch_on(sig, cost_pips=0.5)) == [True, True, True]    # 1.5 + 1.5 > 0
    assert list(E.switch_on(sig, cost_pips=3.0)) == [True, True, False]   # -1 + -1 < 0
