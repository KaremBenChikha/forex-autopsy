"""CLI.  python -m fixbot {run,rehearse,plumbing,summary,next}  (see README.md)."""
import argparse
import datetime as dt
import logging
import os
import sys
import zoneinfo

from . import config as C
from .clock import SystemClock
from .gotobi import is_gotobi, next_gotobi
from .logbook import Logbook
from .oanda import OandaClient, SafetyError, load_env
from .session import Bot, gotobi_schedule, rehearsal_schedule


def setup_logging():
    os.makedirs(C.LOG_DIR, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for h in (logging.FileHandler(os.path.join(C.LOG_DIR, "bot.log")), logging.StreamHandler()):
        h.setFormatter(fmt)
        root.addHandler(h)
    logging.getLogger("urllib3").setLevel(logging.WARNING)  # never debug-log HTTP (headers carry the token)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="fixbot")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="scheduled run for today (UTC): gotobi -> trade, other weekday -> shadow")
    r.add_argument("--dry-run", action="store_true", help="do everything except send orders")
    sub.add_parser("rehearse", help="compressed timeline starting now, never sends orders")
    p = sub.add_parser("plumbing", help="ONE practice order of 1,000 units on a compressed timeline")
    p.add_argument("--yes", action="store_true", help="required: confirms you mean to send a practice order")
    sub.add_parser("summary", help="regenerate log/summary.md")
    sub.add_parser("next", help="print the next gotobi day")
    a = ap.parse_args(argv)

    clock = SystemClock()
    today = dt.datetime.now(dt.timezone.utc).date()
    if a.cmd == "next":
        passed = dt.datetime.now(dt.timezone.utc) > dt.datetime.combine(today, dt.time(0, 54, 50), dt.timezone.utc)
        d = next_gotobi(today + dt.timedelta(days=1) if passed else today)
        t = dt.datetime(d.year, d.month, d.day, 0, 54, 50, tzinfo=dt.timezone.utc)
        mtl = t.astimezone(zoneinfo.ZoneInfo("America/New_York"))
        print(f"next gotobi {d} (Tokyo date): entry {t:%H:%M:%S} UTC = {mtl:%Y-%m-%d %H:%M:%S %Z} Eastern")
        return 0
    if a.cmd == "summary":
        print(Logbook().write_summary())
        return 0

    setup_logging()
    log = logging.getLogger("fixbot")
    if os.path.exists(C.STOP_FILE):
        log.warning("STOP file present (%s): doing nothing", C.STOP_FILE)
        return 0
    try:
        client = OandaClient(load_env(), clock)
    except SafetyError as e:
        log.error("refused: %s", e)
        return 2
    book = Logbook()
    if a.cmd == "run":
        if today.weekday() >= 5:
            log.info("weekend: nothing to do")
            return 0
        mode = ("dry" if a.dry_run else "live") if is_gotobi(today) else "shadow"
        bot = Bot(client, clock, book, today, mode, gotobi_schedule(today))
    elif a.cmd == "rehearse":
        bot = Bot(client, clock, book, today, "dry", rehearsal_schedule(clock.now_ns()))
    else:
        if not a.yes:
            log.error("plumbing sends a real practice order: add --yes")
            return 2
        bot = Bot(client, clock, book, today, "plumbing", rehearsal_schedule(clock.now_ns()), units=1_000)
    log.info("start: %s mode on %s", bot.mode, today)
    try:
        row = bot.run()
    except SafetyError as e:
        log.error("refused: %s", e)
        return 2
    log.info("done: status=%s net_pips=%s flat=%s reason=%s", row.get("status"), row.get("net_pips"),
             row.get("flat_after"), row.get("reason"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
