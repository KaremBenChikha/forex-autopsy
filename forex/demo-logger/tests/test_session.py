import csv
import datetime as dt

import pytest

from fixbot.clock import check_clock, parse_chrony_offset, parse_timesyncd_offset, wait_until
from fixbot.logbook import Logbook, OrderBudget, summarize
from fixbot.session import Bot, gotobi_schedule, rehearsal_schedule, utc_ns
from fakes import FakeClient, FakeClock

DAY = dt.date(2026, 12, 18)
MS = 10**6
S = 10**9


def setup(tmp_path, start_offset_s=-600, ntp=lambda: 3.0, **kw):
    sched = gotobi_schedule(DAY)
    clock = FakeClock(sched.entry_ns + start_offset_s * S)
    fc = FakeClient(clock, **kw)
    book = Logbook(str(tmp_path / "log"))
    return sched, clock, fc, book, (lambda mode="live", **bk: Bot(fc, clock, book, DAY, mode, sched,
                                                                   stop_file=str(tmp_path / "STOP"), ntp=ntp, **bk))


def send_time(fc, kind):
    return [t for k, t in fc.calls if k == kind]


def test_schedule_times():
    s = gotobi_schedule(DAY)
    assert s.entry_ns == utc_ns(DAY, 0, 54, 50) and s.exit_ns == utc_ns(DAY, 1, 30) and s.flat_ns == utc_ns(DAY, 1, 31)
    tokyo = dt.timezone(dt.timedelta(hours=9))
    assert dt.datetime.fromtimestamp(s.entry_ns / S, tokyo).strftime("%H:%M:%S") == "09:54:50"
    assert dt.datetime.fromtimestamp(s.exit_ns / S, tokyo).strftime("%H:%M:%S") == "10:30:00"


def test_wait_until_sleeps_then_spins():
    c = FakeClock(0, tick_ns=1000)
    wait_until(c, 5 * S)
    assert 5 * S <= c.t < 5 * S + 2_000_000       # lands within a few microseconds of the target
    assert c.sleeps and sum(c.sleeps) < 5          # slept, but stopped sleeping before the target


def test_live_trade_full_timeline(tmp_path):
    sched, clock, fc, book, mk = setup(tmp_path)
    row = mk().run()
    sell, close = send_time(fc, "market_sell"), send_time(fc, "close_trade")
    assert len(sell) == 1 and len(close) == 1
    assert sched.entry_ns <= sell[0] < sched.entry_ns + 2 * MS    # leaves at 00:54:50.000
    assert sched.exit_ns <= close[0] < sched.exit_ns + 2 * MS     # and 01:30:00.000
    assert row["status"] == "filled" and row["exit_kind"] == "time" and row["flat_after"] is True
    assert row["entry_price"] == 149.997 and row["entry_slip_pips"] == 0.3    # 0.3 pip below the pre-send bid
    assert row["exit_price"] == 150.019 and row["exit_slip_pips"] == 0.2
    assert row["net_pips"] == -2.2 and row["entry_spread_fill_pips"] == 1.7
    assert 100 <= row["entry_fill_delay_ms"] <= 120  # half rtt + 80 ms fill lag
    assert row["stop_price"] == "150.200"
    b = OrderBudget(book.root, DAY)
    assert b.c["entries"] == 1 and b.c["orders"] == 2
    quotes = list(csv.DictReader(open(tmp_path / "log" / "quotes" / f"{DAY}.csv")))
    entry_secs = {q["local_utc"][11:19] for q in quotes if q["phase"] == "entry"}
    assert {f"00:54:{s:02d}" for s in range(0, 60) if s != 50} <= entry_secs and "00:55:59" in entry_secs
    assert any(q["phase"] == "exit" and q["local_utc"][11:19] == "01:30:30" for q in quotes)
    assert any(q["phase"] == "entry-pre" for q in quotes)
    assert "Trades: 1" in open(tmp_path / "log" / "summary.md").read()


def test_second_run_same_day_is_capped(tmp_path):
    sched, clock, fc, book, mk = setup(tmp_path)
    mk().run()
    clock.t = sched.entry_ns - 600 * S
    row = mk().run()
    assert len(send_time(fc, "market_sell")) == 1 and row["status"] == "aborted" and "cap" in row["reason"]


@pytest.mark.parametrize("kw,ntp", [({"server_offset_ns": 400 * MS}, lambda: 1.0), ({}, lambda: 300.0),
                                    ({"server_offset_ns": -400 * MS}, lambda: None)])
def test_clock_offset_aborts(tmp_path, kw, ntp):
    sched, clock, fc, book, mk = setup(tmp_path, ntp=ntp, **kw)
    row = mk().run()
    assert "market_sell" not in fc.kinds() and row["status"] == "aborted"
    assert "clock" in row["reason"] or "NTP" in row["reason"]
    assert "pricing" in fc.kinds()  # still logs the quotes


def test_small_offset_within_rtt_passes(tmp_path):
    sched, clock, fc, book, mk = setup(tmp_path, server_offset_ns=200 * MS)
    ok, info, _ = check_clock(fc, ntp=lambda: None)
    assert ok and abs(info["oanda_offset_ms"] - 200) < 1


def test_started_too_late(tmp_path):
    sched, clock, fc, book, mk = setup(tmp_path, start_offset_s=-1)
    row = mk().run()
    assert "market_sell" not in fc.kinds() and "too late" in row["reason"]


def test_stop_hit_before_exit(tmp_path):
    sched, clock, fc, book, mk = setup(tmp_path)
    fc.stop_hit = True
    row = mk().run()
    assert "close_trade" not in fc.kinds() and row["exit_kind"] == "stop" and row["net_pips"] == -20.0


def test_flatten_on_start_only_bot_trades(tmp_path):
    sched, clock, fc, book, mk = setup(tmp_path)
    old = fc.add_trade()
    other = fc.add_trade(tag=None)                    # a manual USD_JPY trade: never touched
    eur = fc.add_trade(instrument="EUR_USD")
    row = mk().run()
    assert fc.trades[old]["state"] == "CLOSED"
    assert fc.trades[other]["state"] == "OPEN" and fc.trades[eur]["state"] == "OPEN"
    assert "start: closed bot trade" in row["reason"] and row["status"] == "filled"


def test_existing_bot_trade_blocks_entry(tmp_path):
    sched, clock, fc, book, mk = setup(tmp_path)
    fc.fail_close = 1  # the start flatten fails, so the trade stays open
    tid = fc.add_trade()
    row = mk().run()
    assert "market_sell" not in fc.kinds() and row["status"] == "aborted" and "start flatten failed" in row["reason"]
    assert fc.trades[tid]["state"] == "CLOSED" and row["flat_after"] is True  # the end flat check closed it


def test_failed_exit_is_flattened(tmp_path):
    sched, clock, fc, book, mk = setup(tmp_path)
    bot = mk()
    orig = fc.close_trade
    def close(trade):
        if not fc.fail_once_done:
            fc.fail_once_done = True
            fc.calls.append(("close_trade", clock.t))
            raise RuntimeError("HTTP 503")
        return orig(trade)
    fc.fail_once_done = False
    fc.close_trade = close
    row = bot.run()
    assert row["flat_after"] is True and row["exit_kind"] == "flatten-end" and "exit error" in row["reason"]


@pytest.mark.parametrize("mode", ["dry", "shadow"])
def test_no_order_modes(tmp_path, mode):
    sched, clock, fc, book, mk = setup(tmp_path)
    row = mk(mode).run()
    assert "market_sell" not in fc.kinds() and "close_trade" not in fc.kinds()
    assert row["status"] == mode and row["net_pips"] == -1.7 and row["units"] == 0


def test_dry_does_not_close_leftovers(tmp_path):
    sched, clock, fc, book, mk = setup(tmp_path)
    tid = fc.add_trade()
    row = mk("dry").run()
    assert fc.trades[tid]["state"] == "OPEN" and "dry run" in row["reason"]


def test_rehearsal_schedule():
    s = rehearsal_schedule(1_000 * S + 123)
    assert s.entry_ns == 1_030 * S and s.exit_ns == 1_070 * S and s.flat_ns > s.exit_ns


def test_offset_parsers():
    assert parse_timesyncd_offset("       Offset: -3.143ms\n") == -3.143
    assert parse_timesyncd_offset("Offset: +250us") == 0.25
    assert parse_timesyncd_offset("nothing") is None
    assert parse_chrony_offset("System time     : 0.000120000 seconds slow of NTP time") == pytest.approx(-0.12)


def test_summary_handles_empty_and_rows(tmp_path):
    assert "Trades: 0" in summarize([])
    sched, clock, fc, book, mk = setup(tmp_path)
    mk().run()
    text = summarize(book.rows())
    assert "+1.47" in text and "Trades: 1" in text
