import datetime as dt
import logging

import pytest

from fixbot import config as C
from fixbot import oanda
from fixbot.logbook import Logbook, OrderBudget
from fixbot.oanda import OandaClient, SafetyError, verify_practice_account
from fixbot.session import Bot, gotobi_schedule
from fakes import FakeClient, FakeClock

TOKEN = "fake-test-token"  # not a real credential  gitleaks:allow
ENV = {"OANDA_ENV": "practice", "OANDA_API_TOKEN": TOKEN, "OANDA_ACCOUNT_ID": "101-000-0000000-001"}


class Resp:
    def __init__(self, status=200, body='{"account": {"id": "101-000-0000000-001", "currency": "CAD"}}'):
        self.status_code, self.text = status, body

    def json(self):
        import json
        return json.loads(self.text)


class RecSession:
    def __init__(self, resp=None):
        self.headers, self.reqs, self.resp = {}, [], resp or Resp()

    def request(self, method, url, params=None, json=None, timeout=None):
        self.reqs.append((method, url, json))
        return self.resp


def client(env=ENV, resp=None):
    return OandaClient(dict(env), FakeClock(0), session=RecSession(resp))


@pytest.mark.parametrize("change", [{"OANDA_ENV": "live"}, {"OANDA_ENV": ""}, {"OANDA_ACCOUNT_ID": "001-002-1-001"},
                                    {"OANDA_API_TOKEN": ""}])
def test_refuses_bad_env(change):
    with pytest.raises(SafetyError):
        client({**ENV, **change})


def test_live_host_cannot_be_configured(monkeypatch):
    monkeypatch.setenv("OANDA_HOST", "api-fxtrade.oanda.com")  # environment is ignored
    c = client()
    c.summary()
    assert c._s.reqs[0][1].startswith("https://api-fxpractice.oanda.com/")
    monkeypatch.setattr(C, "BASE_URL", "https://api-fxtrade.oanda.com")
    with pytest.raises(SafetyError):
        client()
    monkeypatch.setattr(C, "BASE_URL", "https://api-fxpractice.oanda.com")
    monkeypatch.setattr(C, "PRACTICE_HOST", "api-fxtrade.oanda.com")
    with pytest.raises(SafetyError):
        client()


@pytest.mark.parametrize("method,path", [
    ("PATCH", "/v3/accounts/101-000-0000000-001/configuration"),
    ("GET", "/v3/accounts/101-000-0000000-002/summary"),        # another account
    ("POST", "/v3/accounts/101-000-0000000-001/transfers"),
    ("PUT", "/v3/accounts/101-000-0000000-001/positions/EUR_USD/close"),
    ("DELETE", "/v3/accounts/101-000-0000000-001/orders/5"),
    ("GET", "/v3/accounts"),
])
def test_allowlist(method, path):
    c = client()
    with pytest.raises(SafetyError):
        c._call(method, path)
    assert c._s.reqs == []


@pytest.mark.parametrize("units", [0, -5, C.MAX_UNITS + 1, 1_000_000])
def test_unit_cap(units):
    c = client()
    with pytest.raises(SafetyError):
        c.market_sell(units)
    assert c._s.reqs == []


def test_order_body():
    c = client(resp=Resp(body="{}"))
    c.market_sell(10_000)
    method, url, body = c._s.reqs[0]
    o = body["order"]
    assert method == "POST" and url.endswith("/orders")
    assert o["instrument"] == "USD_JPY" and o["units"] == "-10000" and o["type"] == "MARKET"
    assert o["stopLossOnFill"]["distance"] == "0.200" and o["tradeClientExtensions"]["tag"] == C.TAG


@pytest.mark.parametrize("trade", [
    {"id": "1", "instrument": "EUR_USD", "currentUnits": "-1000", "clientExtensions": {"tag": C.TAG}},
    {"id": "1", "instrument": "USD_JPY", "currentUnits": "-1000", "clientExtensions": {}},
    {"id": "1", "instrument": "USD_JPY", "currentUnits": "-50000", "clientExtensions": {"tag": C.TAG}},
])
def test_close_only_bot_trades(trade):
    c = client()
    with pytest.raises(SafetyError):
        c.close_trade(trade)
    assert c._s.reqs == []


@pytest.mark.parametrize("body", ['{"account": {"id": "101-000-0000000-001", "currency": "USD"}}',
                                  '{"account": {"id": "101-000-0000000-003", "currency": "CAD"}}'])
def test_account_summary_check(body):
    with pytest.raises(SafetyError):
        verify_practice_account(client(resp=Resp(body=body)))
    verify_practice_account(client())  # the good one passes


def test_token_never_leaks(caplog):
    c = client(resp=Resp(status=401, body='{"errorMessage": "Insufficient authorization"}'))
    assert TOKEN not in repr(c)
    with caplog.at_level(logging.DEBUG):
        with pytest.raises(RuntimeError) as e:
            c.summary()
        logging.getLogger("fixbot").exception("x")
    assert TOKEN not in str(e.value) and TOKEN not in caplog.text


def test_stop_file_does_nothing(tmp_path):
    stop = tmp_path / "STOP"
    stop.write_text("")
    day = dt.date(2026, 12, 18)
    clock = FakeClock(gotobi_schedule(day).entry_ns - 300 * 10**9)
    fc = FakeClient(clock)
    fc.add_trade()
    row = Bot(fc, clock, Logbook(str(tmp_path / "log")), day, "live", gotobi_schedule(day), stop_file=str(stop)).run()
    assert fc.calls == [] and row["status"] == "skipped"


def test_budget(tmp_path):
    b = OrderBudget(str(tmp_path), "2026-12-18")
    assert b.can_enter()
    b.record("entry")
    assert not b.can_enter() and b.can_exit()
    b.record("exit")
    assert not b.can_exit()
    b2 = OrderBudget(str(tmp_path), "2026-12-18")  # persisted: a restart does not reset it
    assert not b2.can_enter() and not b2.can_exit()
    for _ in range(C.MAX_SAFETY_CLOSES_PER_DAY):
        b2.record("safety_close")
    assert not b2.can_safety_close()


def test_size_cap_in_bot(tmp_path):
    clock = FakeClock(0)
    with pytest.raises(ValueError):
        Bot(FakeClient(clock), clock, Logbook(str(tmp_path)), dt.date(2026, 12, 18), "live",
            gotobi_schedule(dt.date(2026, 12, 18)), units=20_000)
