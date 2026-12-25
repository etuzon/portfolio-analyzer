# Implementation Guide

## Configuration

Use a YAML file with this shape, adapting names to the target repo:

```yaml
external_import:
  db:
    host: "localhost"
    port: 5432
    database: "portfolio_source"
    username: "portfolio_reader"
    password: "change-me"
    ssl: false

market_data:
  primary: "alpha_vantage"
  fallback: ["financial_modeling_prep", "stooq"]
  experimental_fallback: []
  cache_ttl_hours: 24
  alpha_vantage:
    api_key: "${ALPHA_VANTAGE_API_KEY}"
  financial_modeling_prep:
    api_key: "${FMP_API_KEY}"
  yahoo_finance:
    enabled: false
  google_finance:
    enabled: false

dashboard:
  https_port: 6443
  display_currencies: ["USD", "ILS", "USD/ILS"]

alerts:
  schedule: "0 7 * * *"
  timezone: "Asia/Jerusalem"
```

Load `${...}` values from environment variables when possible. Permit literal passwords because the user requested it, but warn when committing a config file and include the file in `.gitignore`.

## External Portfolio Source DB Access

External portfolio schemas can change by source version. Inspect the live database or source migrations before writing final SQL, keep access read-only, and isolate source-specific mappings behind an adapter.

Start discovery with:

```sql
select table_name
from information_schema.tables
where table_schema = 'public'
order by table_name;
```

Then inspect columns for candidate tables:

```sql
select table_name, column_name, data_type
from information_schema.columns
where table_schema = 'public'
  and table_name in ('Order', 'SymbolProfile', 'Account', 'Platform')
order by table_name, ordinal_position;
```

Expected concepts to map:

- Orders/transactions: symbol, date, activity type, quantity, unit price, fee, currency, account.
- Symbol/security profile: symbol, name, asset class, currency, country, sectors/industry if present.
- Accounts/platforms: used for filtering and attribution.

If bonds are represented as custom assets or activities, surface them with available cost, income, maturity/coupon fields if present, and mark unsupported market-data metrics as missing.

## Provider Adapters

Expose a small internal interface:

```ts
interface MarketDataProvider {
  prices(symbol: string, from: Date, to: Date): Promise<Ohlcv[]>;
  fundamentals(symbol: string): Promise<FundamentalSeries>;
  dividends(symbol: string): Promise<DividendSeries>;
  profile(symbol: string): Promise<CompanyProfile>;
  fx(pair: string): Promise<FxQuote>;
}
```

Use provider-specific adapters behind this interface. Normalize all dates to UTC ISO dates and currencies to ISO 4217 codes. Cache normalized responses in the app database or a local SQLite/Postgres table keyed by provider, symbol, endpoint, and date range.

Yahoo Finance:

- Do not present Yahoo Finance as an official API. Its old public finance API was discontinued; current libraries such as `yfinance` use unofficial/public web endpoints.
- Use only when the user explicitly enables it for personal/internal use and accepts that it can break, rate-limit, or have licensing constraints.
- Prefer it for historical prices/dividends only, not as the source of truth for production alerts or redistribution.

Google Finance:

- Do not present Google Finance as an official REST/JSON API. The historical Google Finance API was shut down, and current access is through the website, Google Sheets `GOOGLEFINANCE`, or third-party scrapers.
- Avoid Google Sheets as a backend data provider for this dashboard because historical data access is limited and operationally fragile.
- Use Google Finance only as an explicitly enabled experimental fallback for display-oriented fields when the user accepts scraping/provider risk.

### Bounded AI Risk Research

Keep issuer discovery, source validation and model eligibility separate:

- Resolve the exact listing and issuer before reading facts. Discovery queries
  may use saved verified issuer names; this does not authorize a different
  issuer's facts. Keep the latest annual foundation and bounded relevant interim
  filings, including foreign 20-F/40-F/6-K disclosures. Follow an exhibit only
  through an actually fetched parent link and the exact issuer/accession. A
  cover's filing or report date does not date a linked exhibit's financial facts.
- Application-owned storage contexts must close their connections after commit
  or rollback, including setup failures. Concurrent research must not rely on
  cyclic garbage collection to release file descriptors; borrowed connections
  remain owned by the enclosing transaction. This grants no database access to AI.
- Queue planner calls within the shared bridge capacity and existing deadlines.
  A child-local failure must not prevent independent remaining securities or
  branches from being checked. Retain failure diagnostics and completed results;
  authentication failures still stop new work. Resume only unfinished checks.
- Every cached window still spends an operation under the existing eight-call
  ceilings. Start the public-network deadline with the first network operation;
  expiry blocks fresh network access, not inspection of retained snapshots.
  Schedule needed fresh catalog/fragment reads before revisiting cached annual
  sections. Advisory remaining network seconds never extend the deadline or
  operation allowance; all reads remain explicit and counted.
  Reuse parsed records only for the same request, immutable document and verified
  issuer/date/prerequisite context. Validate each quotation against the actual
  returned window, including at finalization. Section hints identify locations,
  not verified facts that the planner has already read.
- An explicit narrative read can omit tables in an oversized SEC HTML report.
  Keep its partial-source limitation visible. It can supply identity and scoped
  descriptive facts, never numerical allocations, model country/bond inputs or
  a claim that information does not exist.
- A bounded SEC generated-table read must follow the actual report link in the
  same accession's fetched `FilingSummary.xml`. Bind issuer and report metadata
  independently; require a unique catalog entry whose actual `Report@instance`
  matches the verified primary document. Missing or ambiguous instance mappings
  cannot inherit the primary report's identity or dates. Preserve the complete table's headings, units and material
  notes, and retain its own immutable snapshot and returned window. Label this
  `selected_table_context`; it supplies source excerpts only, never normalized
  numerical inputs or a claim that the full report was reviewed. Keep existing
  call, byte and retained-document ceilings.
- Store `company_facts` separately from parameters and economic exposure maps.
  Functional/reporting currency, revenue/expense currency and operating geography
  retain their own scope, qualifiers, denominators, dates and source quotations.
  Merge independently scoped observations without refreshing their dates or
  overwriting manual inputs. Compare conflicts by the same issuer, substantive
  scope and period; compatible qualifiers are not contradictory currencies.
  These facts do not change numerical risk policy or close model gaps by
  themselves.
- When a useful exposure passage cannot be normalized safely, retain it as
  `reported_exposure_context`, with quotation provenance distinct from a verified
  normalized fact. Accept only literal contiguous wording actually returned from
  the exact issuer-bound primary snapshot. Derive identity, source, report and
  publication dates, reader limitations and record identifiers on the server.
  Preserve entity/portfolio scope, strategy language, qualifiers, table units,
  denominators and material footnotes. An arbitrary filing opening or company
  mention does not satisfy the useful-evidence requirement. Present it as
  reported source context, never complete country or net currency weights; it
  cannot improve risk-input completeness or change model losses.
- Track issuer ownership at actual line boundaries, including when headings
  lack blank separators. A generic Item/Notes heading cannot restore a foreign
  registrant's scope. Contact addresses, multi-row glossaries, structural labels
  and explicitly described acquisition/JV sections preserve the existing owner;
  they never restore ownership after a different registrant's report begins.
- Distinguish unattempted work, source failures, partial facts and model
  limitations. Successful source access is not evidence of complete inputs or
  universal absence. Verify real authenticated model/tool retrieval against the
  reviewing agent's supported facts; parser fixtures alone do not establish
  application acceptance.

## Metric Definitions

Price high/min:

- Periods: 1 month, 1 year, 3 years, 5 years.
- Source: adjusted OHLCV where available.
- Output: high, low/min, dates of high/low, current price, percent from high, percent from low.

Income trend:

- Prefer revenue or total revenue from annual and quarterly income statements.
- Show absolute values and percent change for the chosen period.

Profit trend:

- Prefer net income; optionally include operating income when available.
- Show absolute values and percent change.

Dividend trend:

- Use paid dividend amounts by ex-date/payment date where available.
- Show absolute amounts per year/quarter and trailing-12-month total.

Profit/market cap:

- Compute `net_income_ttm / market_cap` when both are available.
- Label as an earnings-yield-like ratio; avoid calling it valuation advice.

Industry:

- Prefer provider company profile industry; fall back to external source symbol-profile metadata.

Support/resistance:

- Run per period: 1 month, 1 year, 3 years, 5 years.
- Find local highs/lows with a configurable lookback window.
- Cluster levels within 1%-2% or an ATR-derived tolerance.
- Rank by touch count, recency, and volume near level.

Moving averages:

- Compute SMA for 7, 10, 15, and 30 trading days from adjusted close.
- Include price-vs-MA and MA slope direction.

Volume:

- Include latest volume, 20-day average, 90-day average, relative volume, and trend direction.

## Filtering And Search

Filters should work independently and combine with AND semantics by default:

- Portfolio metadata: account, platform, asset class, currency, country, sector, industry.
- Holdings: symbol/name search, position value, quantity, allocation, unrealized profit/loss, realized profit/loss.
- Fundamentals: income/profit/dividend growth direction, minimum percent increase, maximum decrease, missing-data inclusion.
- Technicals: near support/resistance, above/below moving averages, relative volume threshold.
- Valuation proxy: profit/market-cap minimum/maximum.

Return clear result metadata: matched filters, last refreshed time, provider used, and missing-data count.

## Corrections and Derived Financial State

Manual transaction entry and holding Buy/Sell share the market-based price
contract. USD bond quotes are dollars per $100 face and are normalized to
dollars per $1 face. ILS TASE trades enter agorot, including the TLV and Tel Aviv
market aliases. Issuer or account location alone does not establish agorot.
Dividend, interest and fee entries use currency units. Editing a legacy price
opens its monetary equivalent in the current input unit. An edit that preserves
the numeric value preserves both the stored price and the original raw entry.
Verify a USD bond quote of 97.591 on $21,000 face ($20,494.11 before accrued
interest and fees), alongside TASE and non-TASE ILS trades and a legacy edit.

In this repository, portfolio heatmap, correlation, X-Ray, dividend calendar,
benchmark comparison, trading journal, mean-variance optimization, VaR and
portfolio buy/sell/watch alarms include only authoritative account records whose
type is exactly `Investment`. Apply `app.investment_scope.investments` at engine
boundaries; never infer eligibility from a holding label or default an unknown
account type. Exclude ESOP/RSU, Bank and Long-Term Savings accounts from selectors,
holdings, cash, transactions and snapshot aggregates. Preserve journal notes and
legacy benchmark inputs while keeping excluded-account history out of results.
Reproduce account reclassification, stale selected-account recovery, journal
shortcut visibility and aggregate benchmark membership changes when altering
these paths.

Imported market fields may name a source such as `YAHOO` rather than an exchange.
Do not discard its existing cache automatically or assume a US listing. Resolve
it through saved recognized exchange metadata and compatible currency before
using cached prices, keeping unknown identity unavailable. Reproduce a provider
label with saved Nasdaq/NYSE metadata and a recent cached price pair, then a
currency mismatch or missing exchange; analytics reads must not fetch providers
or substitute undated cost basis for a current price.

Heatmap rectangles preserve exposure proportions while fitting labels against
their measured rendered dimensions, including resize and font-load changes.
Wrap long symbols before omitting secondary labels; keep full hover, keyboard
and touch details available. Stocks/Bonds/Funds filters govern totals, weights,
account panels and missing-value lists together. Bond values use already
normalized currency per unit. Unrealized P/L follows the ledger's long/short
remaining-cost convention; current-FX conversion is not historical ILS return.
Use plain Hebrew such as `נייר ערך במפה` and
`החזקות שלא מוצגות במפה`, avoiding the unclear word `אריח`.

Add security manually in Portfolio Data → Securities registers a missing
instrument in the catalog. Lookup checks exact saved symbols or aliases first,
then calls the authenticated, read-only `/api/security/instrument-reference` endpoint. It uses
Nasdaq Trader listing directories, exact TASE stock numbers, configured
market-data providers, and a verified Public bond reference for an exact US
CUSIP or ISIN. Bond reference fields include the name and maturity when supplied.
These issue-level facts are independent of the selected US bond market. Select
OTC after an exact match and verify that both fields stay populated. Ignore stale
lookup responses and preserve fields the user edits. Unavailable or ambiguous
matches leave manual entry available. An existing identity stays unchanged and
the editor directs the user to Edit. Save returns to the catalog and works with
zero accounts. Use beside a catalog entry opens transaction entry when the user
wants to record a holding. Employee option vesting uses the dedicated workflow.
Verify a known symbol, a fresh public CUSIP, and a catalog save with zero accounts
that leaves the transaction ledger unchanged.

Securities lists the name, symbols, type, market, currency and row actions in
aligned columns, then stacks rows on narrow screens. Select a colored type
filter to show that type. Counts on filters cover the full catalog. Sort by
name, symbol, type or market using a column heading or the narrow-screen sort
controls. Filter and sort the loaded list locally. Verify focus, action access
and both directions at desktop and mobile widths.

Broker administration keeps the institution list separate from the New/Edit
popup. Cancellation leaves data unchanged; saving protects against duplicate
requests, stale editor/session responses and draft loss on errors. Nested popup
focus returns to the parent broker list. Broker administration is not restricted
to Investment accounts; that restriction belongs to investment analytics.

- Trace financial discrepancies from the persisted ledger and original entered units through normalization, cost basis, cash movement, saved history, conversion, API payloads, and the displayed chart. Verify the live data source and record timestamps; isolate and sanitize reproductions without editing runtime data during diagnosis.
- Treat user-entered statement balances and automatically calculated history as different sources. Define and explain override precedence; missing or blank values must not silently become authoritative zero balances. An explicitly entered zero remains a valid distinct value.
- When a transaction is added, edited, deleted, moved between accounts, or moved to another date, refresh or invalidate all affected calculated history and caches. Include both old and new accounts and dates. Preserve independent manual observations according to the application's explicit rules.
- Security price REST batches store explicit dated `web_evidence` corrections locally. Their latest price ranges carry `local_override`, which wins same-day provider ties in dashboard valuation, reports and computed account history; a newer provider day supersedes them. Preserve this marker through refresh overlays and retain independent provider fundamentals/dividends. The bounded `security-price-update` skill uses the separate YAML `price_agent` provider and never gives dashboard chat write access.
- Keep ledger mutation and derived-state updates atomic, or use a documented recoverable/versioned invalidation mechanism. A successful edit must not leave the interface reading stale calculated balances. Reconcile pre-existing stale derived records through the corrected application path when authorized, with a backup and audit evidence.
- Verify a regression sequence that enters an incorrect price or unit, saves it, corrects it, reloads, and checks the ledger, cash, history, and totals. Include missing input, explicit zero, partial and full closure, date/account changes, deletion, and rollback cases where relevant.
- Current cash updates reconcile a finite signed target against known account-currency ledger cash on today's Jerusalem date. Persist the difference as a local `cash_adjustment` with `CASH_IN` / `CASH_OUT`, positive quantity and raw currency price 1; never reinterpret it as income, fees or a security trade, and never rewrite opening cash. Reject unknown, mixed-currency or future cash evidence. Recompute and compare the cash revision inside the write transaction; replay committed request IDs without duplicating movements. An unchanged target creates no ledger row, and a stale no-op revision cannot overwrite later activity. Rebuild affected daily snapshots atomically while preserving manual observations and earlier dates. Keep dashboard, reports, history, risk, planner, simulator and VaR cash handlers aligned. Imports preserve the local cash anchor after reconciliation and report that precedence; currency changes must not reinterpret existing adjustments. Generated cash entries are excluded from positions and security editing.
- Account-history points declare `native_currency`, `native_available` and a reason when unavailable. Native history uses recorded account units without dashboard FX; total native views combine only accounts of one currency and become unavailable when any contributing observation is invalid. Mixed-currency computed evidence, including closed cash movements, remains a gap. Daily snapshots inherit calculated eligibility; explicitly supplied non-daily snapshots retain their recorded precedence. Account denomination follows the current account declaration because legacy snapshots have no separate historic currency. Recorded P/L is not a flow-adjusted period return, and account-value changes are not investment profit. Currency-exposure amounts are equivalents, not cash balances; validate source and conversion rates before showing them.
- For trade-history reporting, work from the complete recorded ledger, including zero-quantity positions. An imported position snapshot is not evidence of its original purchase date or complete trading history; expose unavailable duration or basis rather than inventing them. Keep realized and unrealized P/L, fees, income, and any annualization formula explicit.
- For duration and P/L reporting, inspect existing cost-basis and trade-order contracts before choosing episode or lot rules. State how partial exits, re-entry, short covering, transfers, fees, and income affect the result. Distinguish a monetary annualization from a percentage return; honor the user's requested formula and identify its units. A missing opening date or zero elapsed days makes a per-day or per-year division unavailable, rather than justifying an invented date or a one-day denominator.

## Alerts

Store alert rules as structured records:

```json
{
  "name": "Dividend growth candidates",
  "enabled": true,
  "criteria": {
    "dividendTrend": "up",
    "profitTrend": "up",
    "minProfitMarketCap": 0.04
  },
  "notification": {
    "channels": ["dashboard"]
  }
}
```

Run daily via cron inside the backend container or a dedicated worker. Persist run history so the UI can show whether "no matches" means no qualifying stocks or a failed provider call.

## Docker And HTTPS

Expose HTTPS on port `6443`.

Recommended Compose shape:

```yaml
services:
  accounts-manager:
    build: .
    ports:
      - "6443:6443"
    volumes:
      - ./config.yaml:/app/config.yaml:ro
      - ./certs:/app/certs:ro
    environment:
      CONFIG_PATH: /app/config.yaml
```

For local development, generate a self-signed certificate only if cert files are missing. For production, require user-provided certs or a reverse proxy.

## UI States

Use these metric states consistently:

- `ok`: render value and trend.
- `stale`: render value with provider/status warning.
- `partial`: render available series with gaps called out.
- `missing`: render a missing-data icon plus a short label such as "No dividend data".
- `error`: render retry/status details without exposing secrets.

Never hide a holding solely because market-data enrichment failed unless the user selected a filter that excludes missing data.

### Cached Analytics and Refresh Lifecycle

- Separate retaining financial evidence from considering it fresh. SEC companyfacts and ticker metadata may remain saved indefinitely for offline use, but online provider reads must enforce the configured refresh interval. Refresh expired raw data from official endpoints, replace it only after a valid successful response, and preserve old raw/normalized evidence and honest stale status on failure. A new as-of cutoff can be reconstructed from retained raw facts without downloading again; filter by filing date to prevent lookahead. Never reset a failed refresh timestamp or report stale-only availability as a completed no-newer-report check. Regressions: `tests/test_sec_report_refresh.py`.

- In company-outlook UI, label supporting evidence as `Analysis data coverage` / `היקף הנתונים לניתוח` with Broad/Moderate/Limited, and keep it visually neutral. Active v6 coverage measures usable shared financial metrics and comparable peers; count-only rules describe legacy records. Follow the versioned repository [.agents/skills/company-outlook-model/SKILL.md](/etuzon/projects/ai/accounts-manager/.agents/skills/company-outlook-model/SKILL.md) for exact weights, incomplete-score handling, frozen outcomes and prospective validation. Color outlook labels and final-score tiles by outcome strength while retaining readable text; do not imply broad data coverage means a positive forecast. A company report check must process every pending or retryable forecast for that symbol using its own baseline, cutoff and direction; share request-level report results/failures, leave other symbols and completed forecasts untouched, and allow valid siblings to finish after a per-forecast failure.

- Saved forecast cards must show the analyzed annual report date and make clear that pending status concerns comparison with a newer report. Explain score/outlook labels and data-confidence labels through hover/focus tooltips on the existing labels, with no separate info button; distinguish confidence in supporting report coverage from a favorable or certain outcome. State rank scope and direction explicitly (1 strongest, last weakest among the actual compared group); a one-company set cannot establish relative strength. Keep saved evidence immutable when clarifying legacy narrative.

- Show the annual forecast's all-company track record in the latest saved result and its history card. Follow the forecast accuracy section of `company-outlook-model` for eligibility, horizon, benchmark, limits and permissions. Preserve disclosure focus and updated cards during a refresh. Cover empty samples, genuine zero, threshold rounding, bilingual Help and read-only retries in `tests/test_company_outlook_accuracy.py`.

- Saved company-forecast checks need per-card checking, completion, failure and retry feedback. Distinguish never checked from a completed check with no newer report using saved evidence, not transient UI state. Persist checked_at for every completed check separately from evaluated_at/accuracy, preserve it through backup/restore, and show the real local dd/mm/yyyy check time. Legacy no-report outcomes may establish that a check occurred but must not receive invented timestamps. Keep the stored no-new-report explanation visible and attach manual-check guidance to a hover/focus tooltip on the status badge without a separate info control. Provider failures, missing baseline/reports, or stale-only fallbacks cannot establish that no newer report exists; keep the previous completed result and expose retry instead. Preserve other cards' focus/open help during list refresh, distinguish a successful evaluation from a failed summary refresh, and invalidate late history responses on sign-out or user changes. Regressions: `tests/test_company_outlook_evaluation_frontend.py`.

- Security and signal charts must render the selected symbol and a localized loading state immediately. Reuse saved provider quotes before network calls only when they cover the visible date interval; preserve live fallback for gaps and merge local price overrides. Load chart history independently of transaction/price lists, reject superseded symbol/period responses, and expose provider failures or timeouts inside the modal with an enabled retry. Keep true empty history distinct from failed loading, including stale-cache fallback after provider errors. Regressions: `tests/test_security_chart_history_cache.py` and `tests/test_security_chart_loading_frontend.py`.

- Version aggregate caches when adding required quote evidence such as `current_date`. Rebuild legacy undated aggregates from saved dated market/local history without provider I/O or rewriting the ledger/raw cache; a cache refresh timestamp is not a quote date. Keep the actual quote-age checks. For truly stale manual instruments, show the symbol, account, last quote date, and a correctly prefilled price-history action instead of instructing the user to refresh data that has no automatic provider. Cover an upgrade with a still-valid legacy cache, restart/reload, preservation of reports/dividends, and recovery after a real local price update.
- Recompute current holding market value and unrealized P/L when dated market quotes change, using each account's own quantity and remaining cost basis. Keep synchronous, cached-first, background and progress-overlay paths on the same calculation, including ordinary symbols without a secondary symbol. Use the latest valid dated normalized quote; preserve newer local marks, manual-only instruments, cash, realized income and historical observations. Verify the full path from persisted positions through provider refresh and API to visible holding/account totals and browser reload. Tests that only confirm quote availability, or require values to remain unchanged after a quote changes, do not establish valuation correctness.
- Account value/profit trends, current reports, saved-history tables, report PDFs and MCP report/account/trend tools must share the dashboard's matching-source-revision normalized quote evidence through its non-blocking cache path. Build the report preview/chart/table atomically through `/api/local/report-view`, and capture PDF inputs together; independent parallel requests may observe different market-refresh progress. Provider quotes win equal-date ties; strictly newer saved quotes win. Use a quote only on/after its actual observation date. Recompute generated `daily` history points on read when dated evidence changes, without rewriting stored observations or backups; preserve manual/imported statement values (including today) and prevent daily capture from overwriting them. A current holdings report can therefore differ from a manually recorded same-day statement. Keep native-currency missing-data guards, dashboard FX conventions, frozen benchmark/return evidence and fund history independent. Verify stale daily captures, historical quote edit/delete/reload, current report/PDF reconciliation, zero/invalid/future quotes, source-revision races and manual-statement preservation. Regression: `tests/test_history_current_valuation.py`.

- Keep the provider's display exchange separate from stored holding identity. Legacy imports may store a provider name such as `YAHOO` in `stock_market`; preserve an evidence-backed company-profile exchange through enrichment, per-account attachment, serialization, cached first response, and reload. Do not rewrite transaction/listing identity to repair a tooltip. Verify a saved profile exchange survives aggregate-cache invalidation and that genuinely missing exchanges stay unavailable.

- Keep per-user assistant chats, conversation context, chat-retention preferences and global logging settings out of financial change signatures. Saving or migrating chat history or changing log retention must not evict portfolio analytics or launch market-data refreshes. Verify create/reply/settings/migration leave the financial token unchanged, while account, transaction and price changes still invalidate it; preserve chats in backups independently.
- Keep portfolio-dependent quantities, costs, account ownership, and calculated history separate from company reports, dividend history, prices, and provider evidence. On an edit, deletion, account move, import, or instrument change, rebuild the displayed analytics against current holdings and start an appropriate background market refresh. Invalidate the aggregate portfolio without erasing independent market evidence.
- Serve saved financial and technical evidence on the first non-blocking response without provider network calls or cache writes. Match symbol, secondary symbol, market, currency, instrument class and listing conventions; an unqualified US ticker does not establish another exchange's instrument. Preserve manual/unlisted instrument restrictions.
- Distinguish refreshing, usable cached data, completed missing data, and failed refreshes. Pending must not display Missing, zero, All data available, or false 100% coverage. Keep values that are known and label unavailable values honestly. Localize loading, completion, failure and retry states in every supported language.
- Dashboard Data gaps count confirmed missing-field occurrences per position, including separate positions in different accounts. Deduplicate repeated field labels within a position; present loading and failed checks separately, including field-level states on an otherwise ready row. Keep row counts, summary and snapshot cards, multiline previews and complete details consistent with the loaded dashboard scope. List every affected security/account and reason; do not truncate diagnostics to the top three fields. The read-only details use loaded evidence, support keyboard and touch, and retain reading position during background updates.
- Use portfolio change/progress notifications instead of repeatedly fetching the complete dashboard while enrichment runs. Keep one lightweight stream open; unchanged idle notifications do not fetch data. Progress updates only the status count, and completion applies one coherent snapshot. Edits and explicit Refresh still reload current source data. Reconnect after transport interruptions while retaining displayed evidence; expose manual Refresh when a snapshot or notification connection cannot load. Guard browser responses, subscriptions and worker publication by the current request/revision/generation so old work cannot overwrite a newer portfolio. Publish cache records atomically. Preserve the entire page footprint, scroll, focus, selection, filters, expanded details and nested scrolling during actual result replacement, including the holdings table.
- Required regression sequence: seed real-format saved SEC/provider reports, dividends and prices; display a portfolio; enter a mistaken transaction; correct quantity/price/date/account; reload; then add/delete a position and change account ownership. Assert current holdings and costs, retained/recomputed financial values, closed-position behavior, currency/market identity, and no request-path provider I/O. Cover an aggregate cache clear, no prior aggregate cache, more than the previous polling limit, out-of-order responses/workers, provider and network failure, explicit retry, and true missing provider data.
- A corrected screenshot, manual cache clear or data refresh is recovery evidence only. Completion requires a durable regression test of the dependency and loading lifecycle; preserve that test in future refactors.

- A background market refresh must be bounded and observable by unique security, not by account-position count. Deduplicate identical listings across accounts; preserve each account's quantities, cost basis and long/short conventions. Use bounded concurrency and a configurable batch time budget, and publish completed securities immediately on the server with distinct queued, updating, ready and failed states. The dashboard deliberately retains its displayed snapshot while reporting aggregate progress, then applies the terminal snapshot once; never mark retained metrics freshly updated based only on a progress notification. On budget expiry retain cached evidence, end pending status and offer retry; reuse still-running requests across retries to avoid overlapping writes and unbounded threads. Re-test mixed fast/blocked/failed securities, duplicate accounts versus different listings, source edits/deletions during work, late completion, retries, exact progress counts, and final partial-failure messages.

## Holdings startup

- Only synchronize company outlook scores from `renderRows` once
  `state.authenticatedAppStarted` is true. Rendering and sorting before
  startup must not request scores. After sign-in, check the annual score
  request and recent scores for visible rows.

## Interactive charts

- The security details and alert views use `/api/security/history`. Keep
  `web/app.js` responsible for loading, retry, controls and the original date
  selection. `web/security-chart.js` renders adjusted closes in Line mode.
  In Candles, the open and close bound the body, with wicks to the high and
  low. Hollow means a rise, filled a fall, and a dash equal open and close.
  Preserve single-price observations as dots and fall back to Line when
  OHLC is unavailable. Keep the summary on adjusted closes. Draw averages
  and Bollinger Bands from the daily prices shown in each mode, including
  up to 199 earlier daily bars from `overlay_history` for calculation only.
  The previous 20-candle range excludes the current day and single-price
  dots. Use each day's adjusted highs and lows in Line and reported highs
  and lows in Candles. For warm-up, reuse up to 45 calendar days before
  the chart start from local history and the selected listing's saved
  prices when the normal request covers less. Preserve provider ranking,
  live request dates, signal inputs and coverage checks.
  Honor `break_before` on both arrays as a drawing break for a missing US
  trading session. Keep the rolling window of available chart closes.
  Chart overlays work while technical data loads or fails. Extra or missing
  provider dates must never remove valid chart closes.
  Below the chart, connect plotted sessions in the same provider
  segment across saved non-trading dates. Retain gaps for missing sessions
  and readings. The cursor still shows the exact date and its own values.
  See the [technical analysis guide](../../technical-stock-analysis/SKILL.md)
  for session boundaries and provider-based events. Never assign a level
  to a different date when its anchor leaves the visible window.
- The single opt-in Chart and candlestick patterns checkbox controls the
  20 pattern types, including the five legacy formations. Keep unrelated
  indicator events separately selectable. Use the signed-in technical
  report's dated shapes. Keep outlines on matching individual raw candles
  and highlight dates on adjusted, grouped, incomplete or differing bars.
  Verify selection, keyboard, zoom and status separately from alerts with
  `tests/test_chart_formations.py`.
- Chart marker has a localized tooltip accessible by hover, focus or its
  info button. Show the original event direction separately from its dated
  status. The display score never changes any saved condition or alert.
  Show previous, selected and next results along with the full same-rule,
  same-direction totals through the provider report date. Use one sample
  across selections and zoom levels. Rebuild it when the report changes.
  See the [technical analysis guide](../../technical-stock-analysis/SKILL.md)
  for expiry, missing data and direction test cases.
- Expand chart moves the same panel into a native dialog. Keep its symbol,
  date, type, period, overlays, zoom, status and retry controls together.
  On phones, use Chart controls to reveal the settings. Verify that closing
  restores the inline panel, keyboard focus and selected range without
  another request. Close the dialog on sign-out and parent dismissal.
- Group adjacent complete candles by available width for display only.
  Show first open, maximum high, minimum low, last close, dates, count and
  total volume when every volume is known. Break at explicit gaps and
  single-price rows. Zoom, daily averages and the visible period change
  keep the original data. Hover, tap or use Shift with Left or Right to
  inspect. Arrow keys pan, plus and minus zoom, and Escape resets zoom
  before closing the dialog.
- `web/portfolio-charts.js` renders account, long-term and benchmark history
  from each view's existing data. Inspect with hover, tap, arrows or Home
  and End. Escape returns to the latest date. Keep dates chronological in
  both languages, preserve gaps and use the same strokes in keys and paths.
  Long-term savings repeats the current fund amount across dates and
  carries account balances forward between records. An explicit missing
  balance breaks the affected series. Preserve genuine zeros.
  Market vs cost basis uses the existing currency converter with signed
  amounts, a shared zero line and striped cost bars. A missing amount or FX
  rate leaves that bar unavailable. Preserve any known local amount on focus.
- Run the isolated Chromium tests in `tests/test_security_plot.py`,
  `tests/test_portfolio_chart_graphics.py` and `tests/test_account_card_alignment.py`.
  Check sparse and dense histories at phone and desktop widths in English
  and Hebrew. Verify a grouped candle by zooming into its individual dates.
