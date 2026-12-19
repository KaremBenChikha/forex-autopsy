"""Offline tests for searchB/engine.py on a tiny synthetic dataset written to tmp_path (engine.HERE is monkeypatched).
All 32 pairs sit at a constant price 1.0 with zero spread and all rates equal, so every number can be derived by hand:
the only P&L is slippage on entry, the OANDA financing markup, and a stop."""
import json
import os

import numpy as np
import pandas as pd
import pytest

import engine

NY = "America/New_York"
LONG, SHORT = -0.012, -0.008          # EUR_USD financing rates -> markup 0.010
OTHER = -0.010                         # every other pair -> markup 0.010
NDAYS = 40
E0 = 10000.0


def build_data(root, over=None):
    """H4 bars at NY 01,05,09,13,17,21 on weekdays from Tue 2024-01-02; D bars (start 17:00 NY, Sun-Thu); flat rates."""
    over = over or {}
    days = pd.bdate_range("2024-01-02", periods=NDAYS)
    for sub in ("H4", "D", "rates"):
        os.makedirs(f"{root}/data/{sub}", exist_ok=True)
    for p in engine.PAIRS:
        rows = []
        for d in days:
            for h in (1, 5, 9, 13, 17, 21):
                t = pd.Timestamp(f"{d.date()} {h:02d}:00", tz=NY)
                r = dict(time=t.tz_convert("UTC"), volume=1)
                for k in "ohlc":
                    r[f"bid_{k}"] = r[f"ask_{k}"] = 1.0
                r.update(over.get((p, str(d.date()), h), {}))
                rows.append(r)
        # like the real cache (oanda_data.fetch_range): time is datetime64[ns, UTC]
        pd.DataFrame(rows).astype({"time": "datetime64[ns, UTC]"}).to_parquet(f"{root}/data/H4/{p}.parquet")
        dd = pd.date_range("2024-01-01", periods=NDAYS + 7, freq="D")
        dd = [x for x in dd if x.dayofweek in (6, 0, 1, 2, 3)]       # daily candles start Sun-Thu 17:00 NY
        drows = [dict(time=pd.Timestamp(f"{x.date()} 17:00", tz=NY).tz_convert("UTC"), bid_c=1.0, ask_c=1.0) for x in dd]
        pd.DataFrame(drows).astype({"time": "datetime64[ns, UTC]"}).to_parquet(f"{root}/data/D/{p}.parquet")
    for code in engine.FRED.values():
        pd.DataFrame({"date": ["2023-12-01", "2024-01-01", "2024-02-01", "2024-03-01"], "v": [0.0] * 4}
                     ).to_csv(f"{root}/data/rates/IR3TIB01{code}M156N.csv", index=False)
    inst = [{"name": p, "financing": {"longRate": str(LONG if p == "EUR_USD" else OTHER),
                                      "shortRate": str(SHORT if p == "EUR_USD" else OTHER)}} for p in engine.PAIRS]
    json.dump(inst, open(f"{root}/instruments.json", "w"))
    return days


@pytest.fixture
def data(monkeypatch, tmp_path):
    monkeypatch.setattr(engine, "HERE", str(tmp_path))
    monkeypatch.setattr(engine, "_CACHE", {})
    return build_data(tmp_path)


def weights(k="EUR_USD", w=1.0, T=NDAYS):
    W = np.zeros((T, len(engine.PAIRS)))
    W[:, engine.PAIRS.index(k)] = w
    return W


def test_pip_and_pair_universe():
    assert engine.pip("USD_JPY") == 0.01 and engine.pip("EUR_USD") == 0.0001
    assert len(engine.PAIRS) == 28 + 4                    # 8 majors, all crosses, plus NOK/SEK
    assert "EUR_USD" in engine.PAIRS and "USD_EUR" not in engine.PAIRS


def test_load_all_markup_is_minus_mean_of_long_and_short_rate(data):
    d = engine.load_all()
    assert d["T"] == NDAYS and d["K"] == 32
    assert d["markup"][engine.PAIRS.index("EUR_USD")] == pytest.approx(0.010)    # -(-0.012 + -0.008)/2
    assert d["markup"][engine.PAIRS.index("GBP_USD")] == pytest.approx(0.010)
    assert d["dates"][0] == pd.Timestamp("2024-01-02")


def test_load_all_financing_days_triple_on_wednesday_and_thursday_for_usdcad(data):
    d = engine.load_all()
    dow = d["dates"].dayofweek.values
    eu, cad = engine.PAIRS.index("EUR_USD"), engine.PAIRS.index("USD_CAD")
    assert (d["days"][dow == 2, eu] == 3).all() and (d["days"][dow != 2, eu] == 1).all()
    assert (d["days"][dow == 3, cad] == 3).all() and (d["days"][dow == 2, cad] == 1).all()


def test_to_exec_uses_last_close_strictly_before_exec_date():
    data = {"dates": pd.DatetimeIndex(["2024-01-02", "2024-01-03", "2024-01-05"])}
    S = pd.DataFrame({"EUR_USD": [1.0, 2.0, 3.0]}, index=pd.DatetimeIndex(["2024-01-02", "2024-01-03", "2024-01-04"]))
    out = engine.to_exec(S, data)
    col = engine.PAIRS.index("EUR_USD")
    assert np.isnan(out[0, col])                      # no close before 2 Jan
    assert out[1, col] == 1.0                         # exec 3 Jan uses close of 2 Jan
    assert out[2, col] == 3.0                         # exec 5 Jan uses close of 4 Jan
    assert np.isnan(out[:, engine.PAIRS.index("GBP_USD")]).all()


def test_t_haircut_bonferroni():
    assert engine.t_haircut(2.0, 1) == pytest.approx(2.0, abs=1e-6)
    assert engine.t_haircut(-2.0, 1) == pytest.approx(-2.0, abs=1e-6)
    assert 1.5 < engine.t_haircut(2.5, 3) < 2.5
    assert engine.t_haircut(2.0, 100) == 0.0


def test_ewm_vol_needs_60_observations():
    rng = np.random.default_rng(0)
    C = pd.DataFrame({"X": 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 200)))})
    v = engine.ewm_vol(C)
    assert v["X"].iloc[:60].isna().all() and v["X"].iloc[60:].notna().all()
    assert 0.007 < v["X"].iloc[-1] < 0.014


def test_port_scale_hits_target_vol_and_respects_gross_cap():
    rng = np.random.default_rng(1)
    r = rng.normal(0, 0.01, (300, 2))
    C = pd.DataFrame(100 * np.exp(np.cumsum(r, axis=0)), columns=["A", "B"])
    W = pd.DataFrame(1.0, index=C.index, columns=["A", "B"])
    out = engine.port_scale(W, C, target=0.10, hl=60, max_gross=100.0)
    assert (out.iloc[:120] == 0).all().all()              # warm-up
    # independent EWMA covariance recursion
    lr = np.log(C).diff().fillna(0.0).values
    lam = 0.5 ** (1 / 60)
    S = np.zeros((2, 2))
    for t in range(200):
        S = lam * S + (1 - lam) * np.outer(lr[t], lr[t])
    w = out.iloc[199].values
    assert np.sqrt(w @ S @ w) * np.sqrt(252) == pytest.approx(0.10, rel=1e-9)
    capped = engine.port_scale(W, C, target=0.10, hl=60, max_gross=0.5)
    assert np.abs(capped.iloc[199].values).sum() == pytest.approx(0.5)


def test_simulate_flat_market_pays_only_slippage_and_markup(data):
    res = engine.simulate(weights(), "2024-01-02", "2024-02-09")
    dates = engine.load_all()["dates"]
    steps = range(0, dates.searchsorted(pd.Timestamp("2024-02-09"), side="right") - 1)
    n_days = sum(3 if dates[t].dayofweek == 2 else 1 for t in steps)
    # entry: 10000 notional, zero spread, 0.1 pip slippage at price 1.0 = 1e-5 per unit -> 0.1
    assert res["cost"] == pytest.approx(0.1)
    assert res["turnover"] == pytest.approx(E0)
    # markup 1%/yr on 10000 per charged day; rate differential is zero, so financing = -markup
    assert res["markup"] == pytest.approx(E0 * 0.010 / 365 * n_days)
    assert res["fin"] == pytest.approx(-res["markup"])
    assert res["equity"].iloc[-1] == pytest.approx(E0 - 0.1 - res["markup"])
    assert res["stops"] == 0 and len(res["episodes"]) == 1
    assert res["episodes"][0] == pytest.approx(-0.1 - res["markup"])


def test_markup_mult_zero_removes_financing(data):
    res = engine.simulate(weights(), "2024-01-02", "2024-02-09", markup_mult=0.0)
    assert res["markup"] == 0.0 and res["fin"] == 0.0


def test_short_position_also_pays_markup(data):
    res = engine.simulate(weights(w=-1.0), "2024-01-02", "2024-02-09")
    assert res["fin"] == pytest.approx(-res["markup"]) and res["markup"] > 0


def test_stop_fills_at_stop_price_with_extra_slip_and_locks_pair(monkeypatch, tmp_path):
    monkeypatch.setattr(engine, "HERE", str(tmp_path))
    monkeypatch.setattr(engine, "_CACHE", {})
    days = pd.bdate_range("2024-01-02", periods=NDAYS)
    day5 = str(days[5].date())
    # in window 5, the 13:00 NY bar trades down to 0.97 (bid_l); the stop sits 2 sigma = 2% below the entry
    build_data(tmp_path, over={("EUR_USD", day5, 13): {"bid_l": 0.97}})
    sigma = np.full((NDAYS, len(engine.PAIRS)), 0.01)
    res = engine.simulate(weights(), "2024-01-02", "2024-02-09", stop_k=2.0, sigma=sigma, band=0.25, lock_days=100)
    assert res["stops"] == 1
    # exit px = 0.98 - (0.5 + 0.1) pip = 0.97994 on 10000 notional
    eq = res["equity"]
    drop = eq.iloc[5] - eq.iloc[4]                  # equity at close of window 5 vs window 4
    assert drop == pytest.approx(E0 * (0.97994 - 1.0), rel=1e-9)
    assert res["turnover"] == pytest.approx(E0)     # never re-enters: locked while the signal keeps the same sign
    assert len(res["episodes"]) == 1 and res["episodes"][0] < -200


def test_metrics_hand_checked_fields():
    idx = pd.date_range("2022-01-31", periods=24, freq="ME")
    growth = np.tile([1.03, 0.99], 12)                      # +3%, -1%, +3%, ...: worst drawdown is exactly -1%
    eq = pd.Series(E0 * np.cumprod(growth), index=idx)
    res = dict(equity=eq, equity0=E0, episodes=np.array([5.0, -1.0, 2.0, 3.0]), cost=100.0, markup=50.0,
               fin=-50.0, gross=1.0, stops=0)
    m = engine.metrics(res)
    assert m["maxdd"] == pytest.approx(-0.01)
    assert m["pos_years"] == 1.0 and m["years"] == pytest.approx((idx[-1] - (idx[0] - pd.Timedelta(days=1))).days / 365.25)
    net = eq.iloc[-1] - E0
    assert m["be_mult"] == pytest.approx(1 + net / 150.0)
    assert m["cagr"] == pytest.approx((eq.iloc[-1] / E0) ** (1 / m["years"]) - 1)
    assert m["fin_py"] == pytest.approx(-50.0 / E0 / m["years"])
    assert m["markup_py"] == pytest.approx(50.0 / E0 / m["years"])
    assert m["no_top5"] == pytest.approx((9.0 - 5.0) / E0)       # ceil(5% of 4 episodes) = 1: drop the best one
    mret = growth - 1                                         # monthly returns, first one measured against equity0
    assert m["t_month"] == pytest.approx(mret.mean() / mret.std(ddof=1) * np.sqrt(24))


def test_holdout_is_locked():
    with pytest.raises(RuntimeError, match="HOLDOUT is locked"):
        engine.run("x", {}, np.zeros((1, 1)), "HOLDOUT")
