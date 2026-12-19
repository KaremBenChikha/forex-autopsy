# fixbot: gotobi demo logger (OANDA practice only)

Measures what fills a retail API bot really gets for the "C2" gotobi trade from `lab/searchA/FINDINGS.md`:
short USD/JPY at 09:54:50 Tokyo on gotobi days, stop 20 pips above the fill, close at 10:30 Tokyo. The backtest
earns about +1.47 pips net if filled within 5 s, +1.15 at 15 s, and loses at 60 s. This bot answers one question:
how fast and at what price do the fills really come. It runs on the **practice account only**: zero real money.

## What it does

Meant to be woken at 00:45 UTC (09:45 Tokyo) on weekdays by a scheduler (cron or a systemd timer):

1. Refuses to start unless everything says "practice" (see Safety). Closes any USD/JPY trade the bot itself left open.
2. Checks the clock: compares the system clock with OANDA's server time (nanosecond `time` of the pricing
   response, lowest-RTT of 5 samples) and with the NTP daemon's own offset (`chronyc` or `timedatectl
   timesync-status`). If the offset is above 250 ms, no trade: it logs why and keeps logging quotes.
3. Polls the USD/JPY quote once a second from 00:50:00 to 00:56:00 UTC and 01:29:00 to 01:31:00 UTC.
4. **Gotobi day**: takes a fresh quote at 00:54:49.7, then sleeps and busy-waits so the market SELL of 10,000 units
   (0.1 lot, FOK, `stopLossOnFill` 20 pips) leaves at 00:54:50.000 UTC. At 01:29:58.5 it checks whether the stop
   closed the trade; if not, it takes a fresh quote and closes the trade at 01:30:00.000. At 01:31:00 it confirms
   the bot has no USD/JPY trade open (closing any it finds).
5. **Other weekday**: shadow mode. Same quotes, no order: the control.
6. Appends a row to `log/trades.csv` and regenerates `log/summary.md`.

Gotobi days: the 5th, 10th, 15th, 20th, 25th and 30th (end of February instead of the 30th), moved to the previous
Tokyo business day when they fall on a weekend, a Japanese holiday (`holidays` package, pinned) or 31 Dec to 3 Jan.
Identical to `lab/searchA/lib.gotobi_days` for 2026 to 2028 (checked: 215 days, no difference).

Eastern time: 00:54:50 UTC is 19:54:50 EST (20:54:50 EDT in summer); the run ends 20:31 EST / 21:31 EDT.

## Safety limits (in code, covered by tests)

- Host is the constant `api-fxpractice.oanda.com` in `fixbot/config.py`; no setting or environment variable can
  change it. The client refuses to start if `OANDA_ENV` is not `practice`, if the account id does not start with
  `101-` (practice), or if the account summary's id or currency (CAD) do not match.
- Allowlist of API calls: read summary, pricing, open trades, one trade; POST a market order; PUT close of one trade.
  Anything else (account settings, transfers, other accounts, positions) raises `SafetyError` before any request.
- Instrument fixed to USD_JPY. Units: 10,000 scheduled, hard cap 10,000 per order.
- Per UTC day (persisted in `log/state/<date>.json`, so a restart cannot reset it): 1 entry, 2 orders (entry and
  exit). Closing the bot's own trade in the start/end flat checks is always allowed (it only removes risk), at most
  3 times a day.
- One position at a time: no entry if a bot trade is already open. The bot only ever closes trades it opened
  (tagged `gotobi-bot` in `tradeClientExtensions`); manual trades and other instruments are never touched.
- Kill switch: if `demo-logger/STOP` exists the bot does nothing at all (no orders, no closes). If a trade is open, it keeps
  its 20-pip stop; close it by hand in the OANDA app.
- The token is read from `../secrets/oanda-practice.env` into the HTTP session header only. It is never printed or
  logged, and HTTP debug logging is off.

## Run

From this folder, with the repo's requirements installed:

```bash
python -m pytest -q tests          # unit tests (no network, no token needed)
python -m fixbot next              # next gotobi day, in UTC and Eastern time
python -m fixbot rehearse          # dry run now: whole timeline compressed into 90 s, never orders
python -m fixbot run --dry-run     # today's real schedule without orders (waits for 00:50 UTC)
python -m fixbot summary           # regenerate log/summary.md
```

`fixbot run` is what the scheduler calls. `fixbot plumbing --yes` sends ONE 1,000-unit practice order on the compressed
timeline (a one-off plumbing test); it counts against that day's order budget.

Credentials: create `forex/secrets/oanda-practice.env` (git-ignored) with `OANDA_ENV=practice`, `OANDA_API_TOKEN=...`
and `OANDA_ACCOUNT_ID=101-...` from your own OANDA **practice** account. Never commit it. The bot refuses any live
account.

Stop: create the file `STOP` in this folder. Resume: remove it.

## Read the log

- `log/summary.md`: trades so far, fill delay (mean and distribution), slippage, spread at fill, net pips, against
  the backtest; shadow days; dry, plumbing and aborted rows.
- `log/trades.csv`: one row a run. Times are UTC. Key columns: `entry_fill_delay_ms` (OANDA fill time minus
  00:54:50.000), `entry_rtt_ms` (send to HTTP response), `entry_slip_pips` (pre-send bid minus fill, + is worse),
  `entry_spread_fill_pips`, the same for `exit_*` (slippage against the pre-send ask), `net_pips`, `pl_ccy` (CAD),
  `flat_after`, and the clock check (`ntp_offset_ms`, `oanda_offset_ms`, `oanda_rtt_ms`).
- `log/quotes/<date>.csv`: one quote a second (bid, ask, spread, OANDA price time, rtt, phase).
- `log/bot.log`: what happened, and why a day was skipped.

`log/` is git-ignored: the logs of our own practice runs are not published.

## Scheduling example

A systemd user timer (or cron) firing at 00:45 UTC on weekdays and running `python -m fixbot run` from this folder.
Example `OnCalendar=Mon..Fri *-*-* 00:45:00 UTC`. Not included as files, since paths are machine-specific.
