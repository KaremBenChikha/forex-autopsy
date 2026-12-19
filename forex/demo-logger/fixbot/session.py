"""One run of the bot: a timeline of quote polls, the entry, the exit and the final flat check."""
import datetime as dt
import logging
import os
from dataclasses import dataclass

from . import config as C
from .clock import check_clock, ntp_offset_ms, wait_until
from .logbook import OrderBudget, iso
from .oanda import parse_time_ns, verify_practice_account

log = logging.getLogger("fixbot")
S = 1_000_000_000
MS = 1_000_000


@dataclass
class Schedule:
    entry_ns: int
    exit_ns: int
    flat_ns: int
    windows: list  # (start_ns, end_ns, phase): one quote poll a second


def utc_ns(day, h, m, s=0):
    return int(dt.datetime(day.year, day.month, day.day, h, m, s, tzinfo=dt.timezone.utc).timestamp()) * S


def gotobi_schedule(day):
    """09:54:50 / 10:30:00 / 10:31:00 Tokyo = 00:54:50 / 01:30:00 / 01:31:00 UTC (Japan has no DST)."""
    return Schedule(utc_ns(day, 0, 54, 50), utc_ns(day, 1, 30), utc_ns(day, 1, 31),
                    [(utc_ns(day, 0, 50), utc_ns(day, 0, 56), "entry"), (utc_ns(day, 1, 29), utc_ns(day, 1, 31), "exit")])


def rehearsal_schedule(now_ns, lead_s=30, hold_s=40):
    """Same timeline compressed to start now: used by the dry run and the plumbing test."""
    e = (now_ns // S + lead_s) * S
    x = e + hold_s * S
    return Schedule(e, x, x + 20 * S, [(e - 10 * S, e + 10 * S, "entry"), (x - 5 * S, x + 5 * S, "exit")])


def pips(x):
    return round(x / C.PIP, 2) + 0.0  # no "-0.0"


class Bot:
    """mode: 'live' (scheduled gotobi trade), 'plumbing' (one-off test order), 'dry' (no orders), 'shadow' (no orders,
    non-gotobi control day)."""

    def __init__(self, client, clock, book, day, mode, sched, units=C.UNITS, stop_file=C.STOP_FILE, ntp=ntp_offset_ms):
        assert mode in ("live", "plumbing", "dry", "shadow")
        if not 0 < units <= C.MAX_UNITS:
            raise ValueError(f"units must be 1..{C.MAX_UNITS}")
        self.client, self.clock, self.book, self.day, self.mode = client, clock, book, day, mode
        self.sched, self.units, self.stop_file, self.ntp = sched, units, stop_file, ntp
        self.sends = mode in ("live", "plumbing")
        self.budget = OrderBudget(book.root, day)
        self.row = {"date": str(day), "mode": mode, "status": "", "reason": "", "units": units if self.sends else 0}
        self.pre = {}
        self.trade = None        # trade dict once filled and still open
        self.trade_closed = None  # trade dict from OANDA if the stop closed it

    def stopped(self):
        return os.path.exists(self.stop_file)

    def note(self, msg):
        log.info(msg)
        self.row["reason"] = (self.row["reason"] + "; " if self.row["reason"] else "") + msg

    # ------------------------------------------------------------------
    def run(self):
        if self.stopped():
            log.warning("STOP file present: doing nothing")
            self.row.update(status="skipped", reason="STOP file present")
            return self._finish()
        try:
            verify_practice_account(self.client, None)
            try:
                self.flatten("start")
            except Exception as e:
                log.exception("start flatten failed")
                self.abort(f"start flatten failed: {str(e)[:120]}")
            ok, info, why = check_clock(self.client, self.ntp)
            self.row.update(info)
            log.info("clock check: %s", info)
            if self.sends and not ok:
                self.abort(f"clock check failed: {why}")
            if self.sends and self.clock.now_ns() > self.sched.entry_ns - 2 * S:
                self.abort("started too late for the entry")
            if self.sends and not self.budget.can_enter():
                self.abort("daily order cap reached")
            for t, kind, phase in self.events():
                try:
                    self.step(t, kind, phase)
                except Exception as e:  # keep the timeline going: the stop is on the trade, flat check comes last
                    log.exception("%s failed", kind)
                    self.note(f"{kind} error: {str(e)[:120]}")
        finally:
            if self.trade is not None:   # the timeline broke before its end: close now
                self.flatten("emergency")
        return self._finish()

    def abort(self, why):
        log.warning("no trade: %s", why)
        self.row["status"] = "aborted"
        self.note(why)
        self.sends = False

    def events(self):
        s = self.sched
        ev = [(s.entry_ns - 1500 * MS, "precheck", "entry"), (s.entry_ns - 300 * MS, "pre", "entry"),
              (s.entry_ns, "entry", "entry"), (s.exit_ns - 1500 * MS, "precheck", "exit"),
              (s.exit_ns - 300 * MS, "pre", "exit"), (s.exit_ns, "exit", "exit"), (s.flat_ns, "flat", "end")]
        for a, b, phase in s.windows:
            ev += [(t, "poll", phase) for t in range(a, b + 1, S) if t not in (s.entry_ns, s.exit_ns)]
        return sorted(ev)

    def step(self, t, kind, phase):
        late = self.clock.now_ns() - t
        if kind == "poll":
            if late > 500 * MS:
                return
            wait_until(self.clock, t)
            self.book.quote(self.day, self.client.pricing(), phase, self.mode)
        elif kind == "precheck":
            wait_until(self.clock, t)
            if phase == "entry" and self.sends and self.client.bot_trades():
                self.abort("a bot trade is already open (one position at a time)")
            if phase == "exit" and self.trade is not None:
                tr = self.client.get_trade(self.trade["id"])
                if tr["state"] != "OPEN":
                    self.trade_closed, self.trade = tr, None
                else:
                    self.trade = tr
        elif kind == "pre":
            wait_until(self.clock, t)
            q = self.client.pricing()
            self.pre[phase] = q
            self.book.quote(self.day, q, phase + "-pre", self.mode)
        elif kind == "entry":
            self.do_entry()
        elif kind == "exit":
            self.do_exit()
        elif kind == "flat":
            wait_until(self.clock, t)
            self.row["flat_after"] = self.flatten("end")

    def _pre_fields(self, side):
        q = self.pre.get(side)
        if not q:
            return
        self.row.update({f"{side}_pre_bid": q["bid"], f"{side}_pre_ask": q["ask"],
                         f"{side}_pre_quote_time": iso(q["price_time_ns"]),
                         f"{side}_spread_pre_pips": pips(q["ask"] - q["bid"])})

    def _fill_fields(self, side, sched_ns, resp, ref_price, sign):
        """Measurements common to entry and exit. sign=+1 for a sell (worse = below bid), -1 for a buy."""
        r = self.row
        r[f"{side}_send_utc"] = iso(self.client.last_send_ns)
        r[f"{side}_resp_utc"] = iso(self.client.last_recv_ns)
        r[f"{side}_rtt_ms"] = round((self.client.last_recv_ns - self.client.last_send_ns) / MS, 1)
        fill = resp.get("orderFillTransaction")
        if not fill:
            cancel = resp.get("orderCancelTransaction", {})
            raise RuntimeError(f"{side} not filled: {cancel.get('reason', 'no fill in response')}")
        price, ftime = float(fill["price"]), parse_time_ns(fill["time"])
        r[f"{side}_fill_time"] = iso(ftime)
        r[f"{side}_fill_delay_ms"] = round((ftime - sched_ns) / MS, 1)
        r[f"{side}_price"] = price
        if ref_price is not None:
            r[f"{side}_slip_pips"] = pips(sign * (ref_price - price))
        fp = fill.get("fullPrice") or {}
        if fp.get("bids") and fp.get("asks"):
            r[f"{side}_spread_fill_pips"] = pips(float(fp["asks"][0]["price"]) - float(fp["bids"][0]["price"]))
        return fill, price

    def do_entry(self):
        s = self.sched
        self.row["entry_sched_utc"] = iso(s.entry_ns)
        self._pre_fields("entry")
        if not self.sends:
            if not self.row["status"]:
                self.row["status"] = self.mode
            return
        if self.stopped():
            return self.abort("STOP file appeared before the entry")
        if not self.budget.can_enter():
            return self.abort("daily order cap reached")
        if self.clock.now_ns() > s.entry_ns + 2 * S:
            return self.abort("entry more than 2 s late")
        self.budget.record("entry")
        wait_until(self.clock, s.entry_ns)
        resp = self.client.market_sell(self.units, comment=f"{self.mode} {self.day}")
        pre = self.pre.get("entry")
        fill, price = self._fill_fields("entry", s.entry_ns, resp, pre and pre["bid"], +1)
        self.row.update(status="filled", trade_id=fill["tradeOpened"]["tradeID"])
        log.info("entry filled at %s, %s ms after schedule", price, self.row["entry_fill_delay_ms"])
        self.trade = self.client.get_trade(self.row["trade_id"])
        self.row["stop_price"] = (self.trade.get("stopLossOrder") or {}).get("price", "")

    def do_exit(self):
        s = self.sched
        self.row["exit_sched_utc"] = iso(s.exit_ns)
        self._pre_fields("exit")
        if self.trade_closed is not None:  # stopped out before 10:30
            tr = self.trade_closed
            self.row.update(exit_kind="stop", exit_price=float(tr.get("averageClosePrice", "nan")),
                            exit_fill_time=tr.get("closeTime", ""), pl_ccy=tr.get("realizedPL", ""))
        elif self.trade is not None:
            if self.stopped():
                return self.note("STOP file present at exit: position left with its stop, close it by hand")
            if not self.budget.can_exit():
                return self.note("order cap reached at exit: the flat check will close it")
            self.budget.record("exit")
            wait_until(self.clock, s.exit_ns)
            resp = self.client.close_trade(self.trade)
            pre = self.pre.get("exit")
            fill, _ = self._fill_fields("exit", s.exit_ns, resp, pre and pre["ask"], -1)
            self.row.update(exit_kind="time", pl_ccy=fill.get("pl", ""))
            self.trade = None
        if self.row.get("entry_price") and self.row.get("exit_price"):
            self.row["net_pips"] = pips(float(self.row["entry_price"]) - float(self.row["exit_price"]))
        elif not self.sends and self.row.get("entry_pre_bid") and self.row.get("exit_pre_ask"):
            # dry / shadow: hypothetical short at the pre-send bid, covered at the pre-send ask
            self.row["net_pips"] = pips(self.row["entry_pre_bid"] - self.row["exit_pre_ask"])

    def flatten(self, when):
        """Close every open USD_JPY trade the bot opened. Returns True when none remains."""
        trades = self.client.bot_trades()
        for t in trades:
            if self.mode == "dry" or self.stopped():
                self.note(f"{when}: bot trade {t['id']} open, not closed ({'dry run' if self.mode == 'dry' else 'STOP'})")
                continue
            if not self.budget.can_safety_close():
                self.note(f"{when}: safety-close cap reached, trade {t['id']} left open with its stop")
                continue
            self.budget.record("safety_close")
            resp = self.client.close_trade(t)
            fill = resp.get("orderFillTransaction", {})
            self.note(f"{when}: closed bot trade {t['id']} at {fill.get('price')}")
            if self.trade is not None and str(t["id"]) == str(self.trade["id"]):
                self.row.update(exit_kind=f"flatten-{when}", exit_price=fill.get("price", ""),
                                exit_fill_time=fill.get("time", ""), pl_ccy=fill.get("pl", ""))
                if fill.get("price") and self.row.get("entry_price"):
                    self.row["net_pips"] = pips(float(self.row["entry_price"]) - float(fill["price"]))
                self.trade = None
        flat = not self.client.bot_trades()
        log.info("%s: flat=%s", when, flat)
        return flat

    def _finish(self):
        self.book.trade(self.row)
        self.book.write_summary()
        return self.row
