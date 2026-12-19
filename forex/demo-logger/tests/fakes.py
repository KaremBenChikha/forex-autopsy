"""Fake clock and fake OANDA client for the timing and safety tests (no network)."""
import datetime as dt

from fixbot import config as C


def rfc(ns):
    s = dt.datetime.fromtimestamp(ns // 10**9, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    return f"{s}.{ns % 10**9:09d}Z"


class FakeClock:
    def __init__(self, start_ns, tick_ns=200_000):
        self.t, self.tick, self.sleeps = start_ns, tick_ns, []

    def now_ns(self):
        self.t += self.tick  # every read costs a little time, so a spin loop terminates
        return self.t

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += int(s * 1e9)


class FakeClient:
    """Implements the OandaClient interface the bot uses."""

    def __init__(self, clock, account="101-000-0000000-001", currency="CAD", server_offset_ns=0, rtt_ns=50_000_000,
                 bid=150.000, ask=150.017, fill_lag_ns=80_000_000):
        self.clock, self.account, self.currency = clock, account, currency
        self.off, self.rtt, self.bid, self.ask, self.fill_lag = server_offset_ns, rtt_ns, bid, ask, fill_lag_ns
        self.trades = {}        # id -> trade dict (open or closed)
        self.calls = []         # (kind, send_ns)
        self.fail_close = 0     # number of close_trade calls to fail
        self.stop_hit = False   # get_trade reports the stop closed the trade
        self.last_send_ns = self.last_recv_ns = 0
        self.next_id = 100

    def _io(self, kind):
        self.last_send_ns = self.clock.now_ns()
        self.calls.append((kind, self.last_send_ns))
        self.clock.t += self.rtt
        self.last_recv_ns = self.clock.now_ns()
        return self.last_send_ns + self.rtt // 2 + self.off  # server time at the middle of the call

    def kinds(self):
        return [k for k, _ in self.calls]

    def summary(self):
        self._io("summary")
        return {"id": self.account, "currency": self.currency}

    def pricing(self):
        srv = self._io("pricing")
        return {"bid": self.bid, "ask": self.ask, "price_time_ns": srv - 300_000_000, "server_time_ns": srv,
                "send_ns": self.last_send_ns, "recv_ns": self.last_recv_ns, "tradeable": True}

    def open_trades(self):
        self._io("openTrades")
        return [t for t in self.trades.values() if t["state"] == "OPEN"]

    def bot_trades(self):
        return [t for t in self.open_trades()
                if t["instrument"] == C.INSTRUMENT and t.get("clientExtensions", {}).get("tag") == C.TAG]

    def get_trade(self, tid):
        self._io("getTrade")
        t = self.trades[str(tid)]
        if self.stop_hit and t["state"] == "OPEN":
            t.update(state="CLOSED", averageClosePrice=f"{float(t['price']) + 0.2:.3f}",
                     closeTime=rfc(self.clock.t), realizedPL="-13.00")
        return dict(t)

    def add_trade(self, instrument="USD_JPY", tag=C.TAG, units=-10000):
        tid = str(self.next_id); self.next_id += 1
        self.trades[tid] = {"id": tid, "instrument": instrument, "state": "OPEN", "currentUnits": str(units),
                            "price": "150.000", "clientExtensions": {"tag": tag} if tag else {},
                            "stopLossOrder": {"price": "150.200"}}
        return tid

    def market_sell(self, units, comment=""):
        assert 0 < units <= C.MAX_UNITS
        srv = self._io("market_sell")
        tid = self.add_trade(units=-units)
        self.trades[tid]["price"] = f"{self.bid - 0.003:.3f}"
        return {"orderFillTransaction": {"price": f"{self.bid - 0.003:.3f}", "time": rfc(srv + self.fill_lag),
                                         "fullPrice": {"bids": [{"price": f"{self.bid:.3f}"}], "asks": [{"price": f"{self.ask:.3f}"}]},
                                         "tradeOpened": {"tradeID": tid}}}

    def close_trade(self, trade):
        srv = self._io("close_trade")
        if self.fail_close:
            self.fail_close -= 1
            raise RuntimeError("HTTP 503")
        t = self.trades[str(trade["id"])]
        t["state"] = "CLOSED"
        price = f"{self.ask + 0.002:.3f}"
        return {"orderFillTransaction": {"price": price, "time": rfc(srv + self.fill_lag), "pl": "-1.50",
                                         "fullPrice": {"bids": [{"price": f"{self.bid:.3f}"}], "asks": [{"price": f"{self.ask:.3f}"}]}}}
