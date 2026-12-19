"""Offline tests for searchB/strategies.py signal builders, with `closes()` replaced by a synthetic price frame."""
import numpy as np
import pandas as pd
import pytest

import engine
import strategies as S


def prices(n=420, seed=3, drift=0.0, pairs=("EUR_USD",), vol=0.002):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2022-01-03", periods=n)
    return pd.DataFrame({p: 1.0 * np.exp(np.cumsum(rng.normal(drift, vol, n))) for p in pairs}, index=idx)


@pytest.fixture
def patch_closes(monkeypatch):
    def apply(C):
        monkeypatch.setattr(S, "closes", lambda: C)
        return C
    return apply


def test_vol_scaled_pins_portfolio_vol_to_target(patch_closes):
    C = patch_closes(prices(pairs=("EUR_USD", "GBP_USD"), seed=5, vol=0.006))
    univ = ["EUR_USD", "GBP_USD"]
    sig = pd.DataFrame(1.0, index=C.index, columns=univ)
    W = S.vol_scaled(sig, C, univ, target=0.10)
    assert list(W.columns) == engine.PAIRS and W.shape[0] == len(C)
    assert (W.iloc[:120] == 0).all().all()
    assert (W[univ].iloc[300:] > 0).all().all()
    others = [p for p in engine.PAIRS if p not in univ]
    assert (W[others] == 0).all().all()
    # ex-ante vol from an independent EWMA covariance equals the target (gross cap not binding at 10% vol)
    lr = np.log(C).diff().fillna(0.0).values
    lam = 0.5 ** (1 / 60)
    Sg = np.zeros((2, 2))
    for t in range(300):
        Sg = lam * Sg + (1 - lam) * np.outer(lr[t], lr[t])
    w = W[univ].iloc[299].values
    assert np.sqrt(w @ Sg @ w) * np.sqrt(252) == pytest.approx(0.10, rel=1e-9)


def test_vol_scaled_weight_is_inverse_to_asset_vol(patch_closes):
    rng = np.random.default_rng(9)
    idx = pd.bdate_range("2022-01-03", periods=300)
    C = pd.DataFrame({"EUR_USD": np.exp(np.cumsum(rng.normal(0, 0.002, 300))),
                      "GBP_USD": np.exp(np.cumsum(rng.normal(0, 0.008, 300)))}, index=idx)
    patch_closes(C)
    sig = pd.DataFrame(1.0, index=idx, columns=C.columns)
    W = S.vol_scaled(sig, C, ["EUR_USD", "GBP_USD"])
    # raw weights are sig / vol, then one common scalar: the weight ratio equals the inverse ratio of the EWMA vols
    v = engine.ewm_vol(C)
    t = 250
    assert W.EUR_USD.iloc[t] / W.GBP_USD.iloc[t] == pytest.approx(v.GBP_USD.iloc[t] / v.EUR_USD.iloc[t], rel=1e-9)
    assert W.EUR_USD.iloc[t] > W.GBP_USD.iloc[t] > 0


def test_trend_ma_long_in_uptrend_short_in_downtrend(patch_closes):
    up = patch_closes(prices(drift=0.002, seed=11))
    W = S.trend_ma(["EUR_USD"])
    assert (W.EUR_USD.iloc[:199] == 0).all()                 # slow MA needs 200 closes (first valid at index 199)
    assert (W.EUR_USD.iloc[250:] > 0).all()
    patch_closes(prices(drift=-0.002, seed=11))
    Wd = S.trend_ma(["EUR_USD"])
    assert (Wd.EUR_USD.iloc[250:] < 0).all()


def test_trend_tsmom_sign_follows_lookback_votes(patch_closes):
    patch_closes(prices(drift=0.002, seed=12, n=500))
    W = S.trend_tsmom(["EUR_USD"])
    assert (W.EUR_USD.iloc[300:] > 0).all()
    patch_closes(prices(drift=-0.002, seed=12, n=500))
    assert (S.trend_tsmom(["EUR_USD"]).EUR_USD.iloc[300:] < 0).all()


def test_trend_breakout_goes_long_on_new_high_and_short_on_new_low(patch_closes):
    idx = pd.bdate_range("2022-01-03", periods=400)
    up = np.r_[np.full(150, 1.0) + np.random.default_rng(2).normal(0, 0.0005, 150), np.linspace(1.0, 1.4, 250)]
    patch_closes(pd.DataFrame({"EUR_USD": up}, index=idx))
    W = S.trend_breakout(["EUR_USD"], n_in=100, n_out=50)
    assert (W.EUR_USD.iloc[300:] > 0).all()
    patch_closes(pd.DataFrame({"EUR_USD": 2.0 - up}, index=idx))
    assert (S.trend_breakout(["EUR_USD"], n_in=100, n_out=50).EUR_USD.iloc[300:] < 0).all()


def test_mean_reversion_fades_a_big_move_and_holds_for_hold_days(patch_closes):
    n, t0 = 200, 120
    r = 0.001 * (-1.0) ** np.arange(n)                       # zig-zag noise: no 3-day move ever reaches 2 sigma
    r[t0] = 0.05                                             # a +5% (50 sigma) jump up on day t0
    idx = pd.bdate_range("2022-01-03", periods=n)
    patch_closes(pd.DataFrame({"EUR_USD": np.exp(np.cumsum(r))}, index=idx))
    sig = S.mean_reversion(["EUR_USD"], n=3, z=2.0, hold=5)["EUR_USD"].values
    assert (sig[:t0] == 0).all()
    # the 3-day move still exceeds 2 sigma on t0, t0+1, t0+2: each re-arms a 5-day hold, so short (-1) for t0 .. t0+2+4
    assert (sig[t0:t0 + 7] == -1).all()
    assert (sig[t0 + 7:] == 0).all()


def test_ccy_to_pairs_flips_sign_for_usd_base_pairs():
    idx = pd.bdate_range("2022-01-03", periods=2)
    Wc = pd.DataFrame(0.0, index=idx, columns=S.CUR9)
    Wc["EUR"], Wc["JPY"] = 1.0, 1.0                          # long EUR (EUR_USD +1), long JPY (USD_JPY -1)
    W = S.ccy_to_pairs(Wc)
    assert (W["EUR_USD"] == 1.0).all() and (W["USD_JPY"] == -1.0).all()
    assert (W["GBP_USD"] == 0.0).all()
