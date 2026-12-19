"""Minimal OANDA v20 client, practice only, with an allowlist of the few calls the bot needs.

The token is read from the secrets file into the HTTP session header and nowhere else: it is never logged, printed,
put in an exception message or returned. The host is a constant (config.PRACTICE_HOST), not a setting.
"""
import datetime as dt
import re
from urllib.parse import urlparse

import requests

from . import config as C


class SafetyError(RuntimeError):
    """Raised when a safety rule would be broken. The bot stops instead of trading."""


def load_env(path=C.SECRETS):
    env = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def parse_time_ns(s: str) -> int:
    """OANDA RFC3339 with nanoseconds ('2026-12-18T14:04:06.775054872Z') -> int ns since epoch (UTC)."""
    s = s.rstrip("Z")
    whole, _, frac = s.partition(".")
    sec = dt.datetime.strptime(whole, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()
    return int(sec) * 1_000_000_000 + int((frac + "000000000")[:9])


class OandaClient:
    def __init__(self, env, clock, session=None):
        if env.get("OANDA_ENV") != "practice":
            raise SafetyError("OANDA_ENV is not 'practice': refusing to start")
        if urlparse(C.BASE_URL).hostname != C.PRACTICE_HOST or C.PRACTICE_HOST != "api-fxpractice.oanda.com":
            raise SafetyError("API host is not the practice host: refusing to start")
        self.account = env.get("OANDA_ACCOUNT_ID", "")
        if not self.account.startswith(C.PRACTICE_ID_PREFIX):
            raise SafetyError("account id does not look like a practice account: refusing to start")
        token = env.get("OANDA_API_TOKEN")
        if not token:
            raise SafetyError("no API token in the secrets file")
        self.clock = clock
        self._s = session or requests.Session()
        self._s.headers.update({"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                                "Accept-Datetime-Format": "RFC3339"})
        a = re.escape(self.account)
        self._allow = [
            ("GET", re.compile(rf"^/v3/accounts/{a}/(summary|pricing|openTrades|trades/\d+)$")),
            ("POST", re.compile(rf"^/v3/accounts/{a}/orders$")),
            ("PUT", re.compile(rf"^/v3/accounts/{a}/trades/\d+/close$")),
        ]
        self.last_send_ns = self.last_recv_ns = 0

    def __repr__(self):  # never show the session headers
        return "OandaClient(practice)"

    def _call(self, method, path, params=None, body=None):
        if not any(m == method and rx.match(path) for m, rx in self._allow):
            raise SafetyError(f"call not allowed: {method} {path}")
        url = C.BASE_URL + path
        if urlparse(url).hostname != C.PRACTICE_HOST:
            raise SafetyError("refusing a non-practice host")
        self.last_send_ns = self.clock.now_ns()
        r = self._s.request(method, url, params=params, json=body, timeout=10)
        self.last_recv_ns = self.clock.now_ns()
        if r.status_code >= 400:
            # body only: OANDA error bodies hold errorCode/errorMessage, never the request headers
            raise RuntimeError(f"OANDA {method} {path.split('/')[-1]} -> HTTP {r.status_code}: {r.text[:300]}")
        return r.json()

    # ---- read-only ----
    def summary(self):
        return self._call("GET", f"/v3/accounts/{self.account}/summary")["account"]

    def pricing(self):
        """Returns dict(bid, ask, price_time_ns, server_time_ns, send_ns, recv_ns, tradeable)."""
        j = self._call("GET", f"/v3/accounts/{self.account}/pricing", params={"instruments": C.INSTRUMENT})
        p = j["prices"][0]
        return {"bid": float(p["bids"][0]["price"]), "ask": float(p["asks"][0]["price"]),
                "price_time_ns": parse_time_ns(p["time"]), "server_time_ns": parse_time_ns(j["time"]),
                "send_ns": self.last_send_ns, "recv_ns": self.last_recv_ns, "tradeable": p.get("tradeable", True)}

    def open_trades(self):
        return self._call("GET", f"/v3/accounts/{self.account}/openTrades")["trades"]

    def bot_trades(self):
        """Open USD_JPY trades this bot opened (tag in tradeClientExtensions). Nothing else is ever touched."""
        return [t for t in self.open_trades()
                if t["instrument"] == C.INSTRUMENT and t.get("clientExtensions", {}).get("tag") == C.TAG]

    def get_trade(self, trade_id):
        return self._call("GET", f"/v3/accounts/{self.account}/trades/{int(trade_id)}")["trade"]

    # ---- the only two writes ----
    def market_sell(self, units, comment=""):
        units = int(units)
        if not 0 < units <= C.MAX_UNITS:
            raise SafetyError(f"units {units} outside 1..{C.MAX_UNITS}")
        body = {"order": {
            "type": "MARKET", "instrument": C.INSTRUMENT, "units": str(-units), "timeInForce": "FOK",
            "positionFill": "DEFAULT",
            "stopLossOnFill": {"distance": f"{C.STOP_PIPS * C.PIP:.3f}", "timeInForce": "GTC"},
            "tradeClientExtensions": {"tag": C.TAG, "comment": comment[:100]},
        }}
        return self._call("POST", f"/v3/accounts/{self.account}/orders", body=body)

    def close_trade(self, trade):
        """Close one open trade, which must be a USD_JPY trade opened by this bot."""
        if trade.get("instrument") != C.INSTRUMENT or trade.get("clientExtensions", {}).get("tag") != C.TAG:
            raise SafetyError("refusing to close a trade the bot did not open")
        if abs(int(float(trade.get("currentUnits", trade.get("initialUnits", 0))))) > C.MAX_UNITS:
            raise SafetyError("trade larger than the unit cap: not the bot's")
        return self._call("PUT", f"/v3/accounts/{self.account}/trades/{int(trade['id'])}/close", body={"units": "ALL"})


def verify_practice_account(client, env=None):
    """Refuse to run unless the account summary looks like the configured practice account."""
    a = client.summary()
    if a.get("id") != client.account or not a.get("id", "").startswith(C.PRACTICE_ID_PREFIX):
        raise SafetyError("account summary id does not match the practice account")
    if a.get("currency") != C.ACCOUNT_CCY:
        raise SafetyError("account currency is not CAD: not the expected practice account")
    return a
