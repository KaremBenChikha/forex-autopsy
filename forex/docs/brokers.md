# Forex brokers for a Quebec resident: cost per lot and leverage

Research only, 2026-12-17. Every number was seen on 2026-12-17 at the URL given (web search and page
fetch; no sign-up, no login, no form). Many official broker pages refused automated fetches (HTTP 403: forex.com,
interactivebrokers.ca, questrade.com, pepperstone, ig, fxcm), so several numbers come from review sites and are
marked **[R]**; official broker or regulator pages are marked **[O]**. "not found" means no source was found: nothing
here is guessed. Strategy context: `../REPORT.md` (edge 2 to 4 pips a trade; under about 1 pip all-in it lives, at
2 pips it dies).

Pip math used (my assumptions, not sourced): EUR/USD 1.17, USD/JPY 150, so 1 pip = US$10 per standard lot on
EUR/USD and about US$6.67 on USD/JPY; C$1 = US$0.72.

## 1. Summary: brokers that really serve Quebec residents

All-in = round trip spread + commission, in pips, per 1 standard lot, at the broker's stated typical spread. Spreads
at the Tokyo fix (00:55 UTC) and London midday: **not found for any broker**; they must be measured on a demo.

| Broker (Canadian entity) | Regulator | All-in EUR/USD | All-in USD/JPY | Max leverage EUR/USD (CAD / USD account) | Min deposit | API | Demo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Interactive Brokers Canada Inc. | CIRO, CIPF [R] | ~0.7 pip at 1 lot; 1.0 at 0.5 lot; ~4 at 0.1 lot (US$2 min/order) | 0.6 pip commission + spread (not found) | 33:1 (3%) [R], CAD account not found | $0 [R] | Yes: TWS API, Client Portal REST | Paper account, expiry not found |
| OANDA (Canada) Corporation ULC, Standard | CIRO, CIPF [R] | ~1.0 (0.6 advertised, 1.06 tested) | not found | 20:1 / 33:1 [R] | none [O] | Yes: v20 REST | Yes, no expiry [R] |
| OANDA Canada, Core | same | ~1.4 commission + Core spread (not found) | not found | same | C$10,000 [O] | same | same |
| CMC Markets Canada Inc., FX Active | CIRO, CIPF [O] | 0.59 commission + spread (min 0.0, average not found) | 0.75 commission + spread (not found) | 20:1 (5%) [R], USD account not found | none [R] | not found (MT4/MT5 only) | Yes; MT4 demo closes after 30 days idle [O] |
| Friedberg Direct (AvaTrade in Canada) | CIRO, CIPF [R] | ~0.6 (stated) | ~1.1 (stated) | 20:1 / 33:1 [R] | C$300 / US$250 [R] | not found (MT4/MT5) | 21 days [R] |
| FOREX.com Canada (GAIN Capital, StoneX), Standard | CIRO, CIPF [R] | ~1.3 (median of prior month) | not found | 20:1 / 33:1 [R] | $100 [R] | not confirmed for Canada | 90 days, not renewable [R] |
| FOREX.com Canada, RAW | same | ~1.5 to 1.6 (1.4 commission + ~0.1 spread) | not found | same | same | same | same |
| FXCM Canada (via Friedberg Direct) | CIRO, CIPF [R] | not found (see notes) | not found | not found | 50 CCY [R] | not found | not found |
| Questrade (forex/CFD) | CIRO [R] | ~2.0 (reviewer observed) | not found | not found | $0 [R] | REST (Saxo-based) [R] | 30 days [R] |

## 2. Excluded names

| Name | Reason | Source |
| --- | --- | --- |
| Wealthsimple | No forex or CFDs [R]; official confirmation not found | https://invezz.com/ca/reviews/wealthsimple-review-canada/ |
| Moomoo Canada | Stocks, ETFs, options only; "Forex" is a quotes menu [R] | https://www.moomoo.com/ca/learn/moomoo-canada-review |
| IG | Not available to Canadians [R]; no official statement found. ("IG Wealth Management" is an unrelated Canadian firm.) | https://finder.com/ca/stock-trading/ig-markets, https://www.daytrading.com/ig?geo=CA |
| Pepperstone | Not available to Canadian residents [R] | https://www.finder.com/ca/pepperstone-forex-trading |
| IC Markets (ic.com) | Its AML page says it does not serve residents of the US, Canada, Iran, North Korea [O] | https://ic.com/aml-policy/ |
| Fusion Markets | Current FAQ lists Canada among countries it cannot take [O]; offshore entities only (VFSC, FSA Seychelles) | https://fusionmarkets.com/FAQ |
| Tickmill | Canada listed as unsupported [R] | https://tradersunion.com/brokers/forex/view/tickmill/available-countries/ |
| FP Markets | Unclear (review sites conflict); offshore entities only, no CIRO. Higher risk | https://www.fxstreet.com/brokers/reviews/fp-markets |
| Eightcap | Accepts Canadians only through offshore entities (SCB Bahamas, FSA Seychelles) [R]. **Offshore only, higher risk: no CIPF, no Canadian recourse** | https://dailyforex.com/forex-brokers/eightcap-review/canada |
| BlackBull, Vantage, Exness, XM | Canadian status not found; none is CIRO. Offshore at best | - |
| Dukascopy | Swiss (FINMA); Canada policy unclear, not CIRO | https://www.dukascopy.com/swiss/english/forex/forex-trading-canada/ |
| Plus500CA | Excludes Quebec [R] | https://www.compareforexbrokers.com/ca/canada/accepting-clients/ |
| TabTrade, Fintrix | Not CIRO (Mauritius FSC) | https://www.compareforexbrokers.com/ca/canada/accepting-clients/ |

No AMF, OSC or CSA warning was found for any excluded name, but the live registers were not queried, so this is not
a clearance (https://lautorite.qc.ca/en/general-public/media-centre/investor-warnings).

TradingView integrations (https://www.tradingview.com/brokers/, 14 brokers listed): the ones offering forex are
OANDA, FOREX.com, CMC Markets and Interactive Brokers, all covered above. Questrade and moomoo are listed there but
for stocks/options only. Which of them TradingView enables for Canadian accounts: not found (country filter needs
JavaScript).

## 3. Canadian rules that matter

**Leverage (CIRO).** CIRO sets minimum margin per currency in four groups (IDPC Rules ss. 5460 to 5469), varying by
the account's base currency, and raises a rate when volatility passes a threshold. Latest bulletin: Rules Bulletin
26-0256, as at 2026-12-01 (https://www.ciro.ca/node/34461, current table not opened: 403). Last figures seen: EUR
3.00% in both CAD and USD base accounts; JPY 3.00% vs USD and, since the August 2025 update, 3.00% vs CAD
(https://www.ciro.ca/node/27741, https://www.ciro.ca/node/29406, search excerpts). Brokers may ask more than CIRO:
OANDA, FOREX.com, Friedberg and CMC publish 5% (20:1) on EUR/USD in a CAD account and 3% (33:1) in a USD account [R].
**What it means here:** at Claude's own size (`SIZE_TIMES 1.0`) the trades need about 3x (euro) to 7.6x (yen_buy,
which REPORT.md says to drop anyway), so 20:1 is ample. The full-size 17x yen_buy would still fit under 20:1 but
would tie up most of the margin. A USD base account gets 33:1 and avoids converting every P&L from USD.

**Quebec.** Forex and CFDs are derivatives under the Quebec Derivatives Act; a dealer must be qualified/registered
with the AMF to offer them to Quebec residents (s. 82,
https://lautorite.qc.ca/en/professionals/securities-and-derivatives/regulation-of-derivatives-markets-in-quebec).
All brokers in table 1 are reported as Quebec derivatives dealers or AMF-authorised [R]. No Quebec-specific leverage
cap was found.

**Tax (confirm with an accountant).** Canada has no forex-specific rule: capital vs business income is a question of
fact (CRA IT-95R, IT-479R factors: frequency, holding period, intention, knowledge). About 350 automated round trips a
year with holds of minutes to hours points strongly to business income: 100% taxable, losses fully deductible, no
$200 FX exemption (that applies only on capital account). The capital gains inclusion rate stays at one half (the
2/3 increase was cancelled on 2025-03-21). Revenu Quebec says frequent currency trading may be a business. Sources:
https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/it95r/archived-foreign-exchange-gains-losses.html,
https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/it479r/archived-transactions-securities.html,
https://www.pm.gc.ca/en/news/news-releases/2025/03/21/prime-minister-mark-carney-cancels-proposed-capital-gains-tax-increase,
https://www.revenuquebec.ca/fr/citoyens/votre-situation/valeurs-mobilieres.

Swap/financing: every trade closes the same day (13:00 London, 10:30 Tokyo), so overnight financing does not apply.
Not compared.

## 4. Per-broker notes

### Interactive Brokers Canada Inc. (Montreal)
- Entity CIRO and CIPF member (https://www.interactivebrokers.com/disclosures, seen in search). Quebec: no exclusion
  found; head office is in Montreal [R] (https://www.compareforexbrokers.com/ca/canada/accepting-clients/).
- Pricing: one account (IBKR Pro), interbank spread + commission. Commission 0.20 bps of trade value at the lowest
  volume bracket (0.15 / 0.10 / 0.08 bps at higher monthly volume), **minimum per order US$2.00** at Tier I (1.50,
  1.25, 1.00 at higher tiers) [O, search excerpt] (https://www.interactivebrokers.ca/en/pricing/commissions-spot-currencies.php).
  Conflict: an older IBKR PDF shows 1 bp with a $2.50 minimum
  (https://www.interactivebrokers.com/download/newMark/PDFs/commissionsForex.pdf). Use the current page.
- EUR/USD spread ~0.21 to 0.23 pip average [R] (https://www.forexbrokers.com/reviews/interactive-brokers); "as narrow
  as 0.1 pip" (https://www.compareforexbrokers.com/ca/canada/lowest-spread). USD/JPY spread: not found.
- The US$2 minimum binds below ~US$100k notional per order: 0.1 lot EUR/USD costs $4 round trip = 4 pips + spread.
  Orders below ~US$20,000 to 25,000 are odd lots, filled 1 to 2 bps worse [R] (https://ibkb.interactivebrokers.com/).
- Margin: EUR/USD 3% (33:1) [R] (https://www.compareforexbrokers.com/ca/interactive-brokers-review/); official page
  https://www.interactivebrokers.ca/en/trading/marginRequirements/margin_canadian_currencies.php not readable (403).
  USD/JPY: not found.
- Min deposit $0, no inactivity fee [R]; base currencies and conversion fee: not found; market data fees: not found.
- Execution: agency, routes to the IDEALPRO ECN [R]. Slippage policy: not found.
- Platforms: TWS, IBKR Desktop, Client Portal, mobile, TradingView; no MT4/MT5/cTrader [R].
- API: TWS API (Python and others), Client Portal REST [R]. Paper trading: yes, expiry not found.

### OANDA (Canada) Corporation ULC
- CIRO and CIPF [R] (https://www.compareforexbrokers.com/ca/oanda-review); official legal page mentions CIRO and a
  Quebec item (https://www.oanda.com/resources/legal/canada). Quebec served, Alberta not [R].
- Standard (spread only) and Core (spread + commission, C$10,000 minimum, "spreads from 0.0")
  (https://www.oanda.com/ca-en/trading/our-pricing).
- EUR/USD Standard: 0.6 pip advertised for typical sizes [R]; 1.06 pip tested
  (https://www.compareforexbrokers.com/ca/canada/lowest-spread); other reviews 0.9 to 1.3. USD/JPY: not found.
- Core commission C$1 per 10,000 units per side [R] = C$20 = ~US$14.4 per lot round trip = ~1.4 pip before spread.
  Conflict: one review quotes US$6 per lot round turn (probably the US schedule). Official Canadian figure: not found.
- Spreads widen around opens, closes and news; no session data (https://www.oanda.com/ca-en/trading/spreads-margin/).
- Margin "from 3.3% on EUR/USD" [O] (our-pricing); 5% CAD account / 3% USD account [R]. USD/JPY: not found.
- No minimum deposit; units from 1 on OANDA platforms, 0.01 lot on MT4 [R]. Base currencies incl. CAD and USD [R].
  Conversion 1% of mid on v20 sub-accounts; inactivity C$20/month after 12 months idle [O]
  (https://www.oanda.com/ca-en/trading/our-charges/). Data fees: not found.
- Execution model and slippage policy: not found. Platforms: OANDA web/mobile, TradingView, MT4 [R].
- API: v20 REST (named in [O] our-charges). Demo: does not expire [R].

### CMC Markets Canada Inc.
- CIRO and CIPF [O] (https://cmcmarkets.com/en-ca/forex-trading/forex-active-trader); Quebec derivatives dealer [R]
  (https://www.compareforexbrokers.com/ca/cmc-markets-review/).
- Standard (spread only, EUR/USD min 0.5 pip [R]) and FX Active: spreads from 0.0 on six majors incl. EUR/USD and
  USD/JPY, commission 0.0025% per side (= $2.50 per $100,000) [O]
  (https://cmcmarkets.com/en-ca/support/faqs/fx-active). Average spreads not published [R]. Minimum commission per
  order: not found. Whether FX Active terms in Canada match the UK/AU documents: not confirmed.
- Margin EUR/USD 5% (20:1) [R]; USD/JPY: not found. No minimum deposit; CAD and USD accounts; P&L conversion
  +/-0.50%, deposit conversion 1%, inactivity C$15/month after 1 year [R]. Min trade size: not found.
- Execution: CMC is counterparty to all trades (market maker) [O/R]. Slippage policy: not found.
- Platforms: CMC web (with TradingView link), MT4; MT5 on a separate account [R]. API: not found. Demo: CMC platform
  demo stays open; MT4 demo closes after 30 days without login [O].

### Friedberg Direct (Friedberg Mercantile Group Ltd., AvaTrade platforms)
- CIRO dealer, CIPF member; page updated 2026-12-13; 2022 CIRO settlement ($223,000) over accounts migrated from AVA
  Trade Ltd; Quebec served [R] (https://www.compareforexbrokers.com/ca/avatrade-review/).
- Spread only: EUR/USD 0.6 pip, USD/JPY 1.1 pip, firm-stated, no period [R]. Margin 5% CAD / 3% USD on EUR/USD [R].
- Min deposit C$300 / US$250; inactivity $50 after 3 idle months, $100/yr after 12 [R]. Min lot, conversion fee,
  execution model: not found. Platforms MT4, MT5, WebTrader [R]. API: not found. Demo 21 days [R].

### FOREX.com Canada (GAIN Capital - FOREX.com Canada Ltd., StoneX)
- CIRO, CIPF, Quebec derivatives dealer [R] (https://www.compareforexbrokers.com/ca/forex-com-review/).
- Standard: EUR/USD 1.3 pip median of the prior month (page dated 2026-08-31) [R]. RAW
  (https://www.forex.com/en-ca/trading-accounts/raw-spread-account/): US$7 per US$100k per side [R], spread ~0.1 [R].
  Conflict: a US page says $5. USD/JPY: not found.
- Margin 5% CAD / 3% USD [R]. Min deposit $100; inactivity C$20/month after 12 months [R]. Fill scorecard (May to Jun
  2026, excl. MetaTrader): 100% under 1 s, 0.002 s average [R]. Execution model: not found.
- Platforms MT4, MT5, TradingView, own [R]. API for Canada: not confirmed. Demo 90 days [R].

### FXCM Canada (through Friedberg Direct)
- CIRO, CIPF [R] (https://www.finder.com/ca/fxcm-friedberg-direct). Active Trader needs $25,000 equity, commission
  $40 (Tier 1) / $30 (Tier 2) per 1M, charged on open and close, for 50M+ monthly volume
  (https://www.fxcm.com/ca/accounts/active-trader/, search excerpt): this strategy at 0.1 to 0.7 lot (~10M to 30M a
  month) would not qualify. Designated accounts US$5 or C$7 per 100k per side [R]
  (https://www.compareforexbrokers.com/ca/canada/tradingview/). EUR/USD "average low spreads 0.2" [O, excerpt]
  (https://www.fxcm.com/ca/trading-details/spread-costs/). Everything else: not found. Worth a closer look.

### Questrade (Questrade Global forex/CFD)
- CIRO, Quebec AMF-qualified for CFDs (https://www.osc.gov.on.ca/en/SecuritiesLaw_ord_20160929_211_questrade.htm).
  Spread only, advertised from 0.8, reviewer saw ~2 pips on EUR/USD [R]
  (https://www.forexbrokers.com/reviews/questrade). Too wide for this edge. Saxo-based platform, no MT4/MT5 [R].

## 5. Shortlist for this strategy

Criteria: low cost per round trip at 0.1 to 0.7 lot, reliable automated execution, CIRO-regulated and open to Quebec.

| Rank | Broker | Why | Cost of a 0.5 lot EUR/USD round trip (US$) |
| --- | --- | --- | --- |
| 1 | Interactive Brokers Canada | Lowest true cost at 0.5 lot and up, agency ECN (no dealer on the other side), full API, CIRO, Montreal | 0.2 bps x $58,500 = $1.17 per side, raised to the **$2.00 minimum** x 2 = $4.00 + spread ~0.2 pip x $5 = $1.00 → **~$5.00 (1.0 pip)** |
| 2 | OANDA Canada (Standard) | Simple spread-only pricing, v20 REST API, demo with no expiry, unit-level sizing, CAD/USD accounts | ~1.0 pip x $5 → **~$5.00** (range $3.00 at 0.6 pip to $5.30 at 1.06 pip) |
| 3 | CMC Markets Canada (FX Active) | Lowest published commission, CIRO, AMF; but market maker, no public API (MT4/MT5 bots only), average spread unpublished | 0.0025% x $58,500 = $1.46 per side x 2 = **$2.93 + spread (average not found)**; minimum per order: not found |

Notes on the shortlist:
- At 0.1 lot IBKR's minimum makes it ~4 pips: bad. Below ~0.5 lot, OANDA or CMC are cheaper. IBKR also fills
  orders under ~US$20,000 to 25,000 as odd lots.
- Friedberg Direct (0.6 / 1.1 pip stated, MT4/MT5) is the alternative to CMC; its numbers are firm-stated, not
  measured, its demo lasts 21 days, and it had a 2022 CIRO settlement.
- None of these costs include slippage at the 9:55 Tokyo fix, which REPORT.md shows is where the yen edge lives.

## 6. Could not confirm

- Spreads at 00:55 UTC (Tokyo fix) and London midday for any broker: must be logged on a demo.
- USD/JPY typical spread for IBKR, OANDA, CMC, FOREX.com; USD/JPY margin at every broker.
- The current CIRO FX margin table (Bulletin 26-0256, 2026-12-01): page refused.
- OANDA Core commission in Canada (C$1/10k per side vs US$6/lot round turn); FOREX.com RAW ($7 vs $5 per side).
- CMC FX Active minimum commission per order, Canadian terms, and API.
- IBKR base currencies, conversion fee, paper account limits; whether TradingView trading works for each Canadian
  account.
- Whether any regulator warning exists for the offshore names (registers not queried live).
- Slippage/requote policies: none published by any broker found.
