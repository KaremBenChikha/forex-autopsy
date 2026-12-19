# APIs for the paper-trade bot (execution and data)

Written 2026-12-17. Research only: web search and official docs, no sign-up, no login, no API call, no key
read. Fee and spread comparison between Canadian brokers is in `brokers.md` (sibling work), not repeated here.
"not found" means the official page was unreachable (403/404) or silent. "unverified" means secondary source or memory.

Need (from `REPORT.md`): spot EUR/USD (short, every weekday, closed 13:00 London) and USD/JPY (enter 09:55 Tokyo, exit
10:30), market orders at the exact minute, stop loss attached, 0.1 to 0.7 lots, demo account, log real fills and spreads.

## 1. Alpaca and Binance verdict

| | Execution | Data | Verdict |
| --- | --- | --- | --- |
| Alpaca | No | Maybe (rates only, unknown quality) | Not for this project |
| Binance | No | No (perps not usable from Canada) | Not for this project |

### Alpaca
- Forex exists only as market data: `GET data.alpaca.markets/v1beta1/forex/rates` (timeframes 5Sec, 1Min, 1Day) and
  `/v1beta1/forex/latest/rates`, pairs via `currency_pairs`. Data source, full pair list and plan gating: not found
  (direct fetch 404). https://docs.alpaca.markets/us/v1.1/reference/forex-1
- No forex order placement anywhere in the docs index (https://docs.alpaca.markets/us/llms.txt). "Local Currency
  Trading" converts currency for US stock trades and Alpaca states it is not Forex Trading.
  https://alpaca.markets/docs/local-currency-trading-lct
- Paper: "Anyone globally can create an Alpaca Paper Only Account"; paper-only accounts get IEX data only; scope is
  stocks and crypto at least. https://docs.alpaca.markets/us/docs/paper-trading.md
- Canada: live accounts not available (Alpaca Canada "is not yet a CIRO Dealer Member" https://alpaca.markets/ca; Canada
  absent from https://alpaca.markets/support/countries-alpaca-is-available). Market-data subscription for Canadians:
  staff said no, undated. https://forum.alpaca.markets/t/is-the-market-data-subscription-available-in-canada/19519
  Whether the forex rates endpoint works on a Canadian paper account: not found.
- Proxies: no futures (FCM registered Aug 2026, aimed at prediction markets, no CME FX).
  https://alpaca.markets/blog/alpaca-registers-as-futures-commission-merchant-with-the-cftc-and-nfa-to-advance-launch-of-prediction-markets/
  FX ETFs (FXE, FXY) would be US ETFs, not spot: spread of about a cent plus tracking and NAV premium swamp a 2 to 4
  pip edge (inference, no sourced spread data). Overnight session is limit orders only, and paper overnight orders were
  reported not to fill. https://docs.alpaca.markets/us/docs/245-trading-for-trading-api
  https://forum.alpaca.markets/t/live-24-5-trading/18393 The Tokyo fix (00:55 UTC, 19:55 New York) sits just before
  the 20:00 New York overnight start. An ETF proxy does not preserve the edge.

### Binance
- Spot: EUR/USDT and EUR/USDC exist (zero-fee promo only for VIP 2 to 9 and liquidity providers).
  https://www.binance.com/en/support/announcement/5563091ba0384fc69cad2abf04da33a2 JPY pair (USDT/JPY): not found.
  Spot fee schedule and spread: not found; at the commonly cited 0.1% default taker fee (unverified) the cost is about
  10 pips on EUR/USD, 3 to 5 times the edge, plus the USDT/USD basis.
- Futures: Binance launched FX perpetuals 2026-09-18 (first contract USDBRLUSDT, USDT-settled, 24/7).
  https://www.prnewswire.com/apac/news-releases/binance-launches-foreign-exchange-perpetual-futures-expanding-247-access-to-the-largest-financial-market-302883403.html
  One report says EURUSD and USDJPY perps list on 2026-12-18 (https://www.chaincatcher.com/en/article/2313072, page
  now 410, conflicts with "USDT only"): verify on the Binance announcements page. A perp carries funding, a stablecoin
  basis and mark-price divergence; it is not spot FX. Bybit lists EUR/USD and USD/JPY perps already.
  https://cointelegraph.com/news/binance-expands-tradfi-push-with-247-foreign-exchange-perpetuals
- Canada: Binance left in 2023 (https://www.theblock.co/amp/post/230689/bitcoin-binance-pulling-out-of-canada); no
  official 2026 return found, a vendor guide says still unavailable as of 2026
  (https://www.bitget.cloud/academy/binance-canada-availability-regulation-guide-2026, weak source). Binance testnet:
  not checked. Even if reachable, perps are a different instrument: unusable for a Canadian resident, and not a clean
  proxy for this edge.

Alpaca or Binance keys: not needed for this project.

## 2. Broker APIs for a Canadian resident

| API | Canada | Demo with API | Orders (market, stop, TIF) | Streaming | Limits | Linux headless | Pain points | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| OANDA v20 | Yes, OANDA Canada, not Alberta | Free practice account, token from "Manage API Access"; expiry not found | Market order with `stopLossOnFill`; market TIF only FOK or IOC (default FOK), GTD is expiry only | Yes, `/v3/accounts/{id}/pricing/stream`, heartbeat 5 s, max 4 prices/s per instrument | 100 req/s, 2 new connections/s | Yes, plain HTTPS, no gateway | Practice fill realism: not found; 4 prices/s throttle; Alberta excluded | Best fit |
| Interactive Brokers (TWS API, `ib_async`) | Yes (IBKR Canada) | Paper account only after live account is approved and funded | Market + attached stop (parentId, unverified); `goodAfterTime`/GTD: details not found | Yes, forex data free | 50 msg/s (unverified); IDEALPRO min USD 25k, smaller goes to odd-lot book 1 to 2 bp worse; USD 2.50 min commission per order | Yes via IB Gateway + IBC + Xvfb (docker `gnzsnz/ib-gateway-docker`) | Needs gateway process; daily restart; 2FA re-login (weekly, unverified); paper stops simulated | Fallback |
| IBKR Client Portal Web API | Yes | same as above | not checked | not checked | not found | Needs a session kept alive | not found | Skip, TWS API is more mature |
| FOREX.com / GAIN Capital Canada | Yes (CIRO) | Demo advertised; demo API access: not found. AppKey by request to support, about 3 business days (secondary) | not found | Lightstreamer (not verified) | not found | REST, yes | Unofficial Python wrappers only; docs not verified (403) | Second fallback, ask support |
| CMC Markets Canada | Yes (CIRO), MT5 since 2026-06 | USD 10,000 virtual demo | via MT5 only; no REST/FIX found | via MT5 | n/a | MT5 is Windows (Wine bridge) | No API other than MT5 | Fallback only through MT5 |
| IG API | Probably not: Canada listed as excluded by several review sites, no official page found | Free demo key in principle | not found | Lightstreamer | 60 req/min non-trading (IG FAQ), tokens valid 12 h | Yes | Not available to Canadians (likely) | Rule out |
| MetaTrader 5 Python package | via CMC or FOREX.com Canada; OANDA says no MT5 in Canada (secondary) | Demo expiry: not found | Market + SL; pending orders fill at pending price | Terminal quotes | n/a | No: official package Windows-only; Wine bridges `mt5linux`, `mt5-remote`, community-maintained; or MetaApi cloud (free tier 2 accounts, about USD 30/month paid, 6 ms median server latency) | Wine fragility, desktop terminal must run | Fallback |
| cTrader Open API | Brokers serving Canadians: not confirmed | Demo works with Open API; OAuth app registration not verified | not verified | Yes (protobuf) | 50 req/s, 5 req/s historical | Yes (OpenApiPy) | No confirmed Canadian broker | Skip unless a broker is found |
| FIX | IBKR Canada: USD 1,500 per month minimum commission; FP Markets listed (unverified) | Not applicable | Full | Yes | n/a | Yes | Cost far above project size | Skip |
| TradingView webhooks | n/a (trigger, not a broker) | n/a | Needs relay service and a broker | n/a | Server must answer in 3 s, ports 80/443 only, 2FA, paid plan (Essential or higher, unverified), "can occasionally fail" | n/a | Alerts are not exact-minute guaranteed | Skip, a Python scheduler is simpler and tighter |

Sources:
- OANDA: https://developer.oanda.com/rest-live-v20/introduction/ (v20 open to all divisions except Global Markets and TMS),
  https://developer.oanda.com/rest-live-v20/pricing-ep/, https://developer.oanda.com/rest-live-v20/best-practices/,
  https://developer.oanda.com/rest-live-v20/order-df, https://help.oanda.com/ca/en/faqs/open-live-account-ca.htm (Alberta),
  https://www.oanda.com/assets/documents/470/202107_OANDA_Canada_-_API_License_Agreement.pdf (automated systems must be
  tested in the practice environment first), release notes stop at 2018 with no retirement notice
  https://developer.oanda.com/rest-live-v20/release-notes/
- IBKR: https://www.interactivebrokers.com/campus/ibkr-quant-news/keeping-an-ibkr-api-system-running-unattended/
  (daily restart, weekly re-auth, Gateway preferred), https://www.interactivebrokers.com/support/faq/content/paper-account-60341604,
  https://www.interactivebrokers.com/support/faq/content/idealpro-minimum-mean-65996956,
  https://www.interactivebrokers.com/download/newMark/PDFs/commissionsForex.pdf,
  https://www.interactivebrokers.com/support/faq/content/limitations-paper-trading-account-35807733,
  https://github.com/gnzsnz/ib-gateway-docker, https://github.com/ib-api-reloaded/ib_async (v3.1.0 2026-12-07; TWS/Gateway
  10.50.1 or later required from 2026-12-15, 2.x unsupported after December 2026),
  https://www.interactivebrokers.ca/en/accounts/required_minimums.php (FIX)
- FOREX.com: https://www.forex.com/en-ca/trading-tools/api-trading/, https://www.forex.com/en-ca/terms-and-policies/
- CMC: https://www.cmcmarkets.com/en-CA, https://www.cmcmarkets.com/en-ca/market-news/cmc-markets-canada-launches-metatrader-5-integration
- IG: https://net-labs.ig.com/faq.html, https://finder.com/ca/ig-markets
- MT5 and MetaApi: https://pypi.org/project/mt5linux/, https://metaapi.cloud/docs/client/faq/,
  https://www.compareforexbrokers.com/ca/mt5/
- cTrader: https://help.ctrader.com/open-api/
- TradingView: https://www.tradingview.com/support/solutions/43000529348-how-to-configure-webhook-alerts/
- Leverage (retail Canada): secondary only, OANDA Canada EUR/USD 20:1 https://oanda.com/ca-en/trading/spreads-margin;
  CIRO primary text not found.

Gaps that matter: OANDA practice fill realism, practice account expiry, and whether the practice account needs a funded
live account first (not found). IBKR `goodAfterTime` (not found). Order sizing: 0.1 to 0.7 lots is 10,000 to 70,000 units,
so on IBKR part of the size would be odd-lot (worse fills) below the USD 25k IDEALPRO threshold.

## 3. Historical data for the stress test

| Source | Cost | Granularity | Real spread? | Depth | Limits and notes |
| --- | --- | --- | --- | --- | --- |
| Dukascopy datafeed (https://www.dukascopy.com/swiss/english/marketwatch/historical/) | Free | Tick bid and ask (hourly `.bi5`), bars derived | Yes, real ECN-style top of book, tighter than retail | 2003+ (unverified) | Throttled at about 15 s per file in the audit; `dukascopy-node` has batch and pause options (https://github.com/Leo4815162342/dukascopy-node); no explicit licence found |
| HistData.com (https://www.histdata.com/f-a-q/) | Free (SFTP paid USD 7/month) | M1 bid bars; tick files with bid and ask in Generic ASCII | M1 no (bid only); ticks yes but quality uneven (unverified) | 2000+ (unverified) | Clock is EST nominally but the audit found it follows DST, see `REPORT.md` section 3 |
| TrueFX (https://www.truefx.com/truefx-historical-downloads/) | Free, registration | Tick bid and ask, millisecond | Yes, aggregated feed | 2009+ (unverified, page does not say) | Not checked: pairs list, licence |
| OANDA candles `price=BA` (https://developer.oanda.com/rest-live-v20/instrument-ep, page 404 here) | Free with practice token | S5 and up | Yes, real OANDA bid and ask (S5+BA depth and 5000 per call: unverified) | not found | Shows the broker you would trade; 5 s resolution |
| IBKR `reqHistoricalTicks` BID_ASK (https://interactivebrokers.github.io/tws-api/historical_time_and_sales.html) | Needs IBKR account | Tick | Yes | not found | 1000 ticks per request; forex support not stated |
| Tick Data LLC (https://www.tickdata.com/product/historical-forex-data/) | Paid, price not found | Tick | Yes, since 2008 | 2008+ | Licensed per user |
| LSEG Tick History (https://lseg.com/en/insights/fx/revolutionising-fx-price-transparency-with-tick-history-pcap) | Enterprise, price not found | Tick | Yes | not found | Overkill |
| Polygon.io (now Massive, unverified) | Not confirmed | Forex quotes (BBO) endpoint documented | Not confirmed | not found | Check docs before paying |
| Databento | n/a | No FX dataset (https://databento.com/docs/venues-and-datasets) | n/a | n/a | Not available |
| Twelve Data, Alpha Vantage, Finnhub, EOD, Kaggle | not researched | mostly bars | Mostly no | | Bid-only bars cannot test a 2 to 4 pip edge |

Ranking for spread realism at the Tokyo fix (00:55 UTC) and London open: Tick Data (paid) > Dukascopy ticks (free, add a
fixed extra-pip haircut because ECN quotes are tighter than retail) > TrueFX ticks > HistData ticks > OANDA S5 BA
(cross-check sample) > any bid-only bars. Suggested stress test: Dukascopy ticks plus haircut, spot-checked against OANDA
S5 BA. The paper-trade log itself will be the best spread record for the actual broker.

## 4. Clock and scheduling

- Compute every trigger as a timezone-aware wall time, then convert to UTC: 09:55 `Asia/Tokyo` (UTC+9, no DST), 09:00 and
  13:00 `Europe/London`. Python `zoneinfo` reads the IANA database; keep `tzdata` current.
  https://docs.python.org/3/library/zoneinfo.html Store and log only UTC.
- Mismatch window: US DST starts the second Sunday of March and ends the first Sunday of November; EU/UK starts the last
  Sunday of March and ends the last Sunday of October. London open in UTC moves by one hour while Tokyo does not, so the
  Tokyo-to-London gap changes twice a year, and New York vs London differs for 1 to 3 weeks. Add a unit test that asserts
  the UTC trigger for each trade on every DST boundary date 2021 to 2027, and an assertion that the bot's UTC trigger for
  Tokyo is always 00:55 UTC.
- Local clock: use chrony, not `systemd-timesyncd` (SNTP only). https://chrony-project.org/comparison.html Check
  `chronyc tracking` before each window and refuse to trade if offset exceeds a threshold (for example 50 ms).
- Fire: sleep until T minus about 50 ms, then spin on `time.time_ns()` until T (jitter of plain schedulers is 1 to 10 ms,
  unverified). Keep the HTTP session warm (keep-alive) and pre-build the order body.
- Broker clocks: OANDA has no server-time endpoint (use the `time` field in pricing responses and transaction
  timestamps; unverified from one report). IBKR `reqCurrentTime`. MT5 `TimeCurrent` is broker server time, not UTC.
  cTrader and IG: not checked.
- Scheduled orders: OANDA GTD is expiry only (`gtdTime` cancels the order), market orders are FOK or IOC, so there is no
  start-after: the bot must send at T. IBKR `goodAfterTime` exists in TWS API: format and behaviour not found. MT5
  pending orders fill at the pending price, not market at T.
- Latency: REST round trip 50 to 300 ms (unverified, from memory). The REPORT shows a 5 minute delay kills most of the
  yen_short edge, so tens to hundreds of ms matter little for euro_short but are worth measuring for the yen fix, where
  spread widens at the fix. The bot's log must record t_decision, t_sent, t_ack, t_fill, quote time and quote bid/ask at
  T, so slippage versus the backtest open price is measured, not assumed.

## 5. Recommendation

- **Execution (demo): OANDA v20 practice account** (OANDA Canada). Confirmed for Canada (except Alberta), free, plain
  HTTPS plus streaming, stop loss on fill, no gateway or desktop app, runs headless. Caveats to test in week 1:
  practice fills may be idealized (not found; compare with a few live-quote snapshots), practice expiry unknown, and
  whether a practice account needs a funded live account first (not found).
- **Data:** OANDA pricing stream (the same bid/ask the orders fill against) for the live log; Dukascopy ticks (free, real
  bid/ask) for the historical stress test, with OANDA S5 BA as a cross-check. Buy Tick Data only if the stress test
  looks decisive and the free data is in doubt.
- **Fallback: Interactive Brokers (`ib_async` + IB Gateway in Docker)**, if OANDA practice proves unrealistic or the
  broker choice in `brokers.md` lands elsewhere; it needs an approved funded live account before paper, a Gateway
  process, and 2FA re-login chores. Second fallback: MT5 via CMC or FOREX.com Canada through a Wine bridge or MetaApi.

### Build outline (about 10 lines)
1. `schedule.py`: table of trades (name, zone, local time, days), `zoneinfo` to UTC, gotobi calendar (5th, 10th, ...,
   Friday before if weekend), holiday skip; DST boundary tests.
2. `clock.py`: chrony offset check, monotonic-to-UTC spin until T, abort if offset too large.
3. `broker.py`: thin interface (`quote()`, `market_order(units, sl)`, `close(trade_id)`), OANDA implementation with a
   `requests.Session` kept warm; swappable for IBKR.
4. `sizing.py`: units from equity, trade weight and stop distance, copied from `strategies/claude.py` constants.
5. `stream.py`: pricing stream writer, every bid/ask tick to a daily file (spread around each fix for free).
6. `runner.py`: a systemd service with one coroutine per trade: pre-warm, send at T minus latency, record t_sent, t_ack,
   fill price, then close at the exit time; stop loss always attached on entry.
7. `log.py`: SQLite or CSV of every order with the fields in section 4, plus bar-open price from the stream at T for
   slippage versus the backtest.
8. `report.py`: weekly average slippage, spread at entry and exit, and edge in pips versus the REPORT (stop if the
   yen_short real edge after costs is under about 1 pip).
9. Safeguards: kill switch if the clock offset, stream gap or API error appears, one order per trade per day, demo base
   URL hard-coded, no live endpoint in the code.
10. Credentials from an environment file outside the repo, never logged.

## Open questions
- Does OANDA practice need a funded live account, does it expire, and how idealized are practice fills? (Test with a
  few small orders during the first week.)
- Which broker does `brokers.md` pick? If it is not OANDA, the demo API must be the same broker's to keep the fill
  realism.
- Will Binance list EURUSD and USDJPY perps on 2026-12-18, and could a retail client in Quebec legally use them? (Expected no.)
- IBKR `goodAfterTime`, attached stop behaviour and forex historical tick availability: official docs returned 403.
- IG Canada status and FOREX.com Canada demo API: confirm with their support if a fallback is needed.
