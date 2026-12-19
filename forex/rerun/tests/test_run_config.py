"""Offline tests of run_config.py metric helpers (drawdown, bootstrap, break-even, CI, cost arithmetic)."""
import numpy as np
import pandas as pd
import pytest

import run_config as R


def tr(usd, net=None, times=None, tag="euro_short"):
    n = len(usd)
    times = times if times is not None else pd.date_range("2021-01-05", periods=n, freq="31D")
    return pd.DataFrame({"tag": tag, "usd_lot": usd, "net_pips": net if net is not None else usd,
                         "entry_time": times, "exit_time": times})


def test_longest_loss_counts_zero_as_loss():
    assert R.longest_loss([1, -1, 0, -2, 3, -1]) == 3
    assert R.longest_loss([1, 2, 3]) == 0
    assert R.longest_loss([]) == 0


def test_ci_mean_t_stat_and_interval_and_small_sample():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    t, lo, hi = R.ci_mean(x, n=2000)
    assert t == pytest.approx(3.0 / (np.std(x, ddof=1) / np.sqrt(5)))
    assert lo < 3.0 < hi and 1.0 <= lo and hi <= 5.0
    assert all(np.isnan(v) for v in R.ci_mean([1.0, 2.0]))


def test_period_filters_by_entry_time_and_excludes_year():
    t = tr([1, 2, 3, 4], times=pd.to_datetime(["2020-12-31", "2021-06-01", "2022-06-01", "2023-06-01"]))
    p, years = R.period(t, "OOS 2021-2026")
    assert list(p.usd_lot) == [2, 3, 4]
    assert years == pytest.approx((R.END - pd.Timestamp("2021-01-01")).days / 365.25)
    p, years2 = R.period(t, "OOS excl. 2022")
    assert list(p.usd_lot) == [2, 4]
    assert years2 == pytest.approx(years - 1.0)
    p, _ = R.period(t, (pd.Timestamp("2022-01-01"), pd.Timestamp("2023-01-01"), None))   # explicit window
    assert list(p.usd_lot) == [3]


def test_metrics_drawdown_streaks_and_yearly_figures():
    t = tr([100.0, -30.0, 50.0, -20.0], net=[5.0, -1.0, 3.0, -2.0])
    m = R.metrics(t, years=2.0, lots=1.0)
    # equity 10000, 10100, 10070, 10120, 10100: biggest peak-to-trough = 30
    assert m["dd_usd"] == pytest.approx(30.0)
    assert m["dd_pct"] == pytest.approx(30.0 / 10100.0 * 100)
    assert m["trades"] == 4 and m["win"] == 50.0
    assert m["net_pips"] == pytest.approx(1.25)
    assert m["usd_yr"] == pytest.approx(50.0) and m["pct_yr"] == pytest.approx(0.5)
    assert m["loss_streak"] == 1
    assert m["worst_month"] == pytest.approx(-30.0)
    assert m["best_year"] == "2021 +100"
    assert m["top5_share"] == pytest.approx(100.0)       # k=1: best trade 100 of total 100
    # lots scale the dollars, not the pips
    m3 = R.metrics(t, years=2.0, lots=0.3)
    assert m3["dd_usd"] == pytest.approx(9.0) and m3["net_pips"] == pytest.approx(1.25)
    assert R.metrics(t.iloc[0:0], 1.0, 1.0) == {}


def test_trades_net_pips_and_usd_per_lot(monkeypatch):
    sig = pd.DataFrame([
        dict(tag="euro_short", pair="EURUSD", gross_pips=10.0, stopped=False, p_out=1.1, p5_in=1.1, raw_bp=9.0,
             entry_time=pd.Timestamp("2021-02-01 09:00"), exit_time=pd.Timestamp("2021-02-01 13:00")),
        dict(tag="euro_short", pair="EURUSD", gross_pips=-100.0, stopped=True, p_out=1.1, p5_in=1.1, raw_bp=-90.0,
             entry_time=pd.Timestamp("2021-02-02 09:00"), exit_time=pd.Timestamp("2021-02-02 11:00")),
        dict(tag="yen_short", pair="USDJPY", gross_pips=5.0, stopped=False, p_out=150.0, p5_in=150.0, raw_bp=3.0,
             entry_time=pd.Timestamp("2021-02-03 00:55"), exit_time=pd.Timestamp("2021-02-03 01:30"))])
    monkeypatch.setattr(R, "sig_for", lambda delay: sig)
    t = R.trades(safety=False)
    assert list(t.tag) == ["euro_short", "euro_short", "yen_short"]
    # cost = spread 1.0 + slip 0.2; stop exits add 0.5. EURUSD: 1 pip per lot = 10 USD.
    assert list(t.net_pips.round(6)) == [8.8, -101.7, pytest.approx(5.0 - 1.7)]
    assert t.usd_lot.iloc[0] == pytest.approx(88.0)
    assert t.usd_lot.iloc[1] == pytest.approx(-1017.0)
    assert t.usd_lot.iloc[2] == pytest.approx(3.3 * 1e5 * 0.01 / 150.0)   # USDJPY pip = 1000 JPY -> USD at 150
    co = R.trades(safety=False, cost_override={"euro_short": lambda g: g.gross_pips * 0 + 2.0})
    assert co.net_pips.iloc[0] == pytest.approx(10.0 - 2.2)


def test_breakeven_finds_cost_where_edge_hits_zero(monkeypatch):
    times = pd.date_range("2021-03-01", periods=5, freq="30D")

    def fake_trades(delay, spread, slip, stop_slip, safety, legs):
        c = spread["EURUSD"] + slip
        return tr([0.0] * 5, net=[2.0 - c] * 5, times=times)
    monkeypatch.setattr(R, "trades", fake_trades)
    assert R.breakeven("euro_short") == pytest.approx(2.0, abs=0.01)
    monkeypatch.setattr(R, "trades", lambda *a, **k: tr([0.0] * 5, net=[1.0] * 5, times=times))
    assert R.breakeven("euro_short") == 8.0                # never turns negative on the grid


def test_bootstrap_deterministic_cases():
    times = pd.date_range("2021-01-04", periods=10, freq="7D")        # one trade in each of 10 consecutive weeks
    win = R.bootstrap(tr([10.0] * 10, times=times), lots=1.0, block="W", n=200)
    assert win["p_loss"] == 0.0
    assert win["ann_median"] == pytest.approx(520.0) and win["ann_p5"] == pytest.approx(520.0)
    assert win["dd_p95"] == 0.0
    lose = R.bootstrap(tr([-5.0] * 10, times=times), lots=1.0, block="W", n=200)
    assert lose["p_loss"] == 1.0
    assert lose["ann_p5"] == pytest.approx(-260.0) and lose["dd_p95"] == pytest.approx(260.0)
    half = R.bootstrap(tr([10.0] * 10, times=times), lots=0.5, block="W", n=100)
    assert half["ann_median"] == pytest.approx(260.0)


def test_author_portfolio_sizing_spread_and_commission(tmp_path, monkeypatch):
    import baseline_check as B
    import engine as E
    (tmp_path / "data_histdata").mkdir()
    pd.DataFrame({"date": ["2021-01-01"], "EUR": [1.2], "JPY": [0.0095]}).to_csv(
        tmp_path / "data_histdata" / "fx_daily.csv", index=False)
    monkeypatch.setattr(E, "ROOT", str(tmp_path))
    sig = pd.DataFrame([dict(tag="euro_short", pair="EURUSD", side=-1, p_in=1.1, p_out=1.09, stopped=False, on=True,
                             entry_time=pd.Timestamp("2021-02-01 09:00"))])
    res = B.author_portfolio(sig, 1.0, {"EURUSD": 1.0, "USDJPY": 1.5}, 3e-5, legs=("euro_short",))
    size_pct = 1.0 * 629.0 * 1.0 * 10.0 / 21.98            # weight x 629 x size_times x 10 / daily move
    units = 10000.0 * size_pct / 100.0 / 1.1
    # short: sells at the bid 1.1, buys back at the ask 1.09 + 1 pip
    expected = units * (1.1 - (1.09 + 0.0001)) - units * 3e-5
    assert res.net_usd.iloc[0] == pytest.approx(expected)
    assert res.equity.iloc[0] == pytest.approx(10000.0 + expected)
    assert res.units.iloc[0] == pytest.approx(units)
