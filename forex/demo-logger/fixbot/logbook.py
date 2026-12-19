"""Files under bot/log/: trades.csv, quotes/<date>.csv, state/<date>.json (order budget), summary.md."""
import csv
import datetime as dt
import json
import os
import statistics as st

from . import config as C

TRADE_COLS = [
    "date", "mode", "status", "reason", "units", "trade_id",
    "ntp_offset_ms", "oanda_offset_ms", "oanda_rtt_ms",
    "entry_sched_utc", "entry_pre_bid", "entry_pre_ask", "entry_pre_quote_time", "entry_send_utc", "entry_resp_utc",
    "entry_rtt_ms", "entry_fill_time", "entry_fill_delay_ms", "entry_price", "entry_slip_pips",
    "entry_spread_pre_pips", "entry_spread_fill_pips", "stop_price",
    "exit_kind", "exit_sched_utc", "exit_pre_bid", "exit_pre_ask", "exit_pre_quote_time", "exit_send_utc",
    "exit_resp_utc", "exit_rtt_ms", "exit_fill_time", "exit_fill_delay_ms", "exit_price", "exit_slip_pips",
    "exit_spread_pre_pips", "exit_spread_fill_pips",
    "net_pips", "pl_ccy", "flat_after",
]
QUOTE_COLS = ["local_utc", "oanda_price_time", "bid", "ask", "spread_pips", "rtt_ms", "phase", "mode"]


def iso(ns):
    if ns is None or ns == "":
        return ""
    return dt.datetime.fromtimestamp(ns / 1e9, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


class Logbook:
    def __init__(self, root=C.LOG_DIR):
        self.root = root
        for sub in ("", "quotes", "state"):
            os.makedirs(os.path.join(root, sub), exist_ok=True)
        self.trades_path = os.path.join(root, "trades.csv")

    def quote(self, day, q, phase, mode):
        path = os.path.join(self.root, "quotes", f"{day}.csv")
        new = not os.path.exists(path)
        with open(path, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(QUOTE_COLS)
            w.writerow([iso(q["recv_ns"]), iso(q["price_time_ns"]), q["bid"], q["ask"],
                        round((q["ask"] - q["bid"]) / C.PIP, 2), round((q["recv_ns"] - q["send_ns"]) / 1e6, 1),
                        phase, mode])

    def trade(self, row):
        new = not os.path.exists(self.trades_path)
        with open(self.trades_path, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=TRADE_COLS, extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerow(row)

    def rows(self):
        if not os.path.exists(self.trades_path):
            return []
        with open(self.trades_path, newline="") as f:
            return list(csv.DictReader(f))

    def write_summary(self):
        path = os.path.join(self.root, "summary.md")
        with open(path, "w") as f:
            f.write(summarize(self.rows()))
        return path


class OrderBudget:
    """Per-UTC-day counter, persisted so a restart cannot reset it."""

    def __init__(self, root, day):
        os.makedirs(os.path.join(root, "state"), exist_ok=True)
        self.path = os.path.join(root, "state", f"{day}.json")
        self.c = {"entries": 0, "orders": 0, "safety_closes": 0}
        if os.path.exists(self.path):
            with open(self.path) as f:
                self.c.update(json.load(f))

    def _save(self):
        with open(self.path, "w") as f:
            json.dump(self.c, f)

    def can_enter(self):
        return self.c["entries"] < C.MAX_ENTRIES_PER_DAY and self.c["orders"] < C.MAX_ORDERS_PER_DAY

    def can_exit(self):
        return self.c["orders"] < C.MAX_ORDERS_PER_DAY

    def can_safety_close(self):
        return self.c["safety_closes"] < C.MAX_SAFETY_CLOSES_PER_DAY

    def record(self, kind):
        """kind: 'entry', 'exit' or 'safety_close'. Recorded BEFORE the order is sent."""
        if kind == "entry":
            self.c["entries"] += 1
            self.c["orders"] += 1
        elif kind == "exit":
            self.c["orders"] += 1
        elif kind == "safety_close":
            self.c["safety_closes"] += 1
        self._save()


# ---------------- summary ----------------
def _f(rows, col):
    out = []
    for r in rows:
        try:
            out.append(float(r[col]))
        except (KeyError, TypeError, ValueError):
            pass
    return out


def _stats(xs, unit=""):
    if not xs:
        return "n/a"
    xs = sorted(xs)
    q = lambda p: xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))]
    return (f"n={len(xs)}, mean {st.mean(xs):.2f}{unit}, median {q(.5):.2f}, p10 {q(.1):.2f}, p90 {q(.9):.2f}, "
            f"min {xs[0]:.2f}, max {xs[-1]:.2f}")


def _hist_ms(xs):
    bins = [(0, 250), (250, 500), (500, 1000), (1000, 5000), (5000, 15000), (15000, 60000), (60000, 1e12)]
    names = ["<0.25 s", "0.25-0.5 s", "0.5-1 s", "1-5 s", "5-15 s", "15-60 s", ">60 s"]
    return ", ".join(f"{n}: {sum(a <= x < b for x in xs)}" for n, (a, b) in zip(names, bins))


def summarize(rows):
    live = [r for r in rows if r["mode"] == "live" and r["status"] == "filled"]
    other = [r for r in rows if r not in live]
    shadow = [r for r in rows if r["mode"] == "shadow"]
    delay = _f(live, "entry_fill_delay_ms")
    net = _f(live, "net_pips")
    L = ["# Gotobi demo logger: summary", "",
         f"Regenerated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC from `trades.csv`. "
         "Practice account, short USD/JPY 09:54:50 to 10:30 Tokyo on gotobi days.", "",
         "## Scheduled gotobi trades (mode live, filled)", "",
         f"- Trades: {len(live)}",
         f"- Fill delay (OANDA fill time minus 00:54:50.000 UTC, ms): {_stats(delay)}",
         f"- Fill delay distribution: {_hist_ms(delay) if delay else 'n/a'}",
         f"- Entry round trip, send to HTTP response (ms): {_stats(_f(live, 'entry_rtt_ms'))}",
         f"- Entry slippage vs pre-send bid (pips, + = worse): {_stats(_f(live, 'entry_slip_pips'))}",
         f"- Exit slippage vs pre-send ask (pips, + = worse): {_stats(_f(live, 'exit_slip_pips'))}",
         f"- Spread at entry fill (pips): {_stats(_f(live, 'entry_spread_fill_pips'))}",
         f"- Spread at exit fill (pips): {_stats(_f(live, 'exit_spread_fill_pips'))}",
         f"- Net pips a trade: {_stats(net)}",
         f"- Total net pips: {sum(net):.1f}; total P/L {sum(_f(live, 'pl_ccy')):.2f} {C.ACCOUNT_CCY}",
         f"- Exits by stop: {sum(r['exit_kind'] == 'stop' for r in live)}", "",
         "## Against the backtest (C2 holdout, net pips a trade)", "",
         "| fill delay | backtest | this log |", "|---|---|---|"]
    for s, bt in C.BACKTEST.items():
        mine = [n for n, d in zip(_f(live, "net_pips"), _f(live, "entry_fill_delay_ms")) if d <= s * 1000]
        L.append(f"| <= {s} s | {bt:+.2f} | {st.mean(mine):+.2f} (n={len(mine)})" if mine else
                 f"| <= {s} s | {bt:+.2f} | n/a |")
    L += ["", "With fewer than about 18 trades the mean is noise (the backtest's per-trade sd is about 9 pips).", "",
          "## Shadow days (no order, quotes only: bid at 00:54:50 minus ask at 01:30:00)", "",
          f"- Days: {len(shadow)}; hypothetical net pips: {_stats(_f(shadow, 'net_pips'))}",
          f"- Spread at 00:54:50 (pips): {_stats(_f(shadow, 'entry_spread_pre_pips'))}", "",
          "## Other rows (dry runs, plumbing tests, aborted or skipped days)", "",
          "| date | mode | status | reason | rtt ms | slip pips | spread pips | net pips |", "|---|---|---|---|---|---|---|---|"]
    for r in other:
        if r["mode"] == "shadow":
            continue
        L.append(f"| {r['date']} | {r['mode']} | {r['status']} | {r['reason']} | {r['entry_rtt_ms']} | "
                 f"{r['entry_slip_pips']} | {r['entry_spread_fill_pips'] or r['entry_spread_pre_pips']} | {r['net_pips']} |")
    return "\n".join(L) + "\n"
