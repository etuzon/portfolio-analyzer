---
name: accounts-manager
description: Build, modify, or review Accounts Manager and related portfolio-analysis tools with local portfolio data and optional read-only external PostgreSQL imports, including Dockerized HTTPS dashboards, account ownership, market data, portfolio analytics, screening, and alerts.
---

# Accounts Manager

The canonical skill is `$accounts-manager`. The previous project-skill path is
retained as a compatibility alias for existing sessions and installations.

## Mandatory AI Data Boundary

When an AI agent reads, researches, enriches or updates application data, it must
**NEVER read or write a database, directly or indirectly**. All application
information and changes go through explicitly allowlisted REST endpoints with
authentication and authorization using the initiating user's permissions.
SQL, ORM access, database clients/files, backups, exports and shell helpers are
not alternatives when an approved endpoint is missing. Do not expose arbitrary
URLs, verbs or SQL as an agent tool. Respect role/token read-only restrictions
and browser CSRF; never send credentials to a model or log them. The application
may implement its own storage behind these endpoints; the agent receives no
database access. Runtime AI orchestration must preserve this boundary in code
and tools, rather than relying on prompts alone.

Build portfolio dashboards, screeners, import workflows, and alerts around a local source-of-truth database with optional read-only external portfolio imports.

## Feature skills

For stock charts, technical alert probabilities and post-alert price moves, use
[technical stock analysis](../technical-stock-analysis/SKILL.md).

For standalone research on Israeli companies, owner earnings or operating
changes under new control, see [Buffett and Davidi company analysis](../buffett-davidi-analysis/SKILL.md).
This research can run outside the app and does not alter Company Outlook.

For monthly retrospectives on avoidable investment decisions across four overlapping time windows, use the [monthly portfolio review skill](../monthly-portfolio-review/SKILL.md).

For fresh Linux machines, use the [Linux installation wizard skill](../accounts-manager-linux-install/SKILL.md) for interactive or silent setup and PostgreSQL import sources.

Use [feature skill maintenance](../accounts-manager-feature-skills/SKILL.md) for every application feature, update, or functional fix. For Linux and macOS tray behavior, startup and verification, use [Accounts Manager Tray](../accounts-manager-tray/SKILL.md).

## Core Workflow

1. Read the user's YAML config requirements and keep secrets server-side only. External import settings may include database host, port, database, username, and password; never put these values in frontend bundles, logs, screenshots, or browser-visible API responses.
   - Never log passwords, API keys, auth tokens, connection strings, or credentials to the browser console, backend logs, screenshots, or user-visible diagnostics. When adding console logs, log only safe operational details such as endpoint names, durations, counts, statuses, and sanitized error types/messages.
2. Inspect the target repo before choosing a stack. If no app exists, prefer a Docker Compose service with:
   - Backend API: Python FastAPI or Node/Nest/Express.
   - DB access: PostgreSQL client with parameterized queries.
   - Scheduler: backend cron/job loop, not browser timers.
   - Frontend: React/Vite or the repo's existing UI framework.
   - HTTPS: listen on container port `6443` with a mounted certificate/key or generated self-signed cert for local use.
3. Read `references/implementation-guide.md` before designing queries, data-provider adapters, metrics, alerts, or the dashboard surface.
   - For UI features or fixes, automatically apply `$principal-ux-engineer` before implementation, even when the user does not mention UX. For functional changes, use `$principal-engineering-triad` to route implementation and fresh independent QA when delegation is available and permitted. Keep small copy/style corrections proportionate and disclose a same-agent QA fallback.
4. Validate by running available tests/builds and by checking the dashboard loads locally. For frontend work, inspect responsive desktop and mobile screenshots when practical.
   - Replay the user's action sequence and verify the affected financial result after reload. Label synthetic fixtures and isolated renders; do not report them as live application verification. Respect an existing user review-round limit.
5. When asked to commit and deploy a repository that contains `scripts/commit-and-deploy.sh`, use `./scripts/commit-and-deploy.sh "<commit message>" <explicit task-owned file>...` for the release instead of separate commit and deployment commands. Targeted development and independent QA checks may run beforehand; the script still runs its own required validation, scoped commit, Docker Compose rebuild, and HTTPS health check. Pass only task-owned changes and exclude unrelated user edits. If the script fails, diagnose the failed gate and do not bypass it unless the user explicitly requests that.
   - Honor explicit in-scope commit/deploy authorization already granted. Verify that the build context also excludes unrelated worktree changes, including mixed files; preserve those edits exactly. After release, verify the deployed revision and affected behavior, not only the health endpoint.

For an Accounts Manager code review, read the [code review guide](references/code-review.md) alongside the applicable reviewer instructions. Use its affected-path checks during development handoff when a change crosses user, data, or service boundaries.

## Required Capabilities

For a new tool, select the capabilities required by the requested product. For changes to an existing application, apply the relevant rules below within the user's scope; do not implement unrelated missing capabilities merely because this skill lists them.

- Import holdings from an explicitly configured read-only portfolio source, including securities and bonds where the source schema exposes them.
- Support a separate local portfolio database, independent from the external source, for user-managed accounts, manual securities, transactions, historical prices, account reports, and retirement fund records. Link accepted external holdings to existing local accounts, and never write local edits back to the external source.
- Require every local account to have at least one person. Require exactly one person for Long-Term Savings and ESOP accounts; allow multiple people for Investment and Bank accounts.
- Require every pension, provident, or savings-fund record to use a Long-Term Savings account and inherit its single person automatically. Do not ask for a second person assignment on the fund.
- Never auto-create an unassigned account during external import. Skip only the unmapped or invalid account and its data, continue importing valid accounts, and return actionable skipped-account details for manual recovery.
- Allow account management with add/update/remove flows. Accounts should include type (`Investment`, `Long-Term Savings`, `Bank`), location/country, currency, initial cash, username, account id, management company, and comments.
- Support manual securities and transactions without automatically changing cash. Users should be able to add/remove securities and record buy, sell, and short actions with symbol, quantity, entered price, stock market, asset class, date, and comments.
- For manual transactions, enter US bond quotes in dollars per $100 face value and record the face amount as quantity. Enter ILS trades on TASE in agorot. Other trades use the instrument currency. Store normalized prices server-side and retain the original entry for audit. Preserve the existing provider and history price contracts.
- If a symbol cannot be found through configured providers, return a clear validation error and allow the user to explicitly add it manually with manual prices.
- Support manual historical price add/update/remove flows and use local historical prices for account value and profit trend reports.
- Provide account trend reports by date range showing account value and percent profit, with filters by account, account type, location, and value range.
- Support pension/provident/savings-fund records. Pension calculations should show estimated monthly payout as saved amount divided by a configurable factor, defaulting to `200`; each record should support id, amount, factor, kind, and comments.
- Show the primary portfolio value as a total converted to ILS when ILS is the dashboard base currency, using configured FX rates. Show account-level value chips below the total, with tooltips naming the account and attached securities.
- Include a first-screen frame for pension/long-term-savings accounts and pension/provident/savings fund records, not only a modal.
- Allow portfolio filters by account, platform, asset class, symbol, currency, country, sector, industry, holding size, realized/unrealized profit, dividend yield, and custom search criteria when data is available.
- Show high/min price over 5 years, 3 years, 1 year, and 1 month.
- Show income trend, profit trend, dividend trend, profit/market-cap trend, industry, and percent increase/decrease with positive/negative/neutral color semantics.
- Show a clear missing-data icon and status text when a provider lacks data for a metric, period, bond, or non-covered exchange.
- Calculate support/resistance over 1 month, 1 year, 3 years, and 5 years.
- Calculate moving averages for 7, 10, 15, and 30 trading days.
- Analyze volume with current volume, average volume, and relative volume trend.
- Support user-added display currencies such as `USD/ILS` using an FX provider adapter.
- Provide a stock search/screener over income, profit, dividend, trend direction, growth percentages, and profit/market-cap metrics.
- Provide scheduled alert rules that run daily and notify when a stock matches saved screen criteria.

## Financial Data After Portfolio Changes

Any change to transactions, accounts, ownership, instruments, prices, imports, cache invalidation, or dashboard loading must preserve and refresh the financial analytics shown for current holdings. Reuse saved market evidence independently of the portfolio aggregate cache; never replace available reports or dividends with local-only missing placeholders. Apply the recurrence checks in [Corrections and Derived Financial State](references/implementation-guide.md#corrections-and-derived-financial-state) before completing such changes.

## Trading Journal

- Portfolio Data → Trading Journal is the single entry point. Transactions opens first for the ledger, account recommendations, and new and edited transactions. Trade decisions opens the saved reasons and reviews. The separate Employee Stock Options workflow in Retirement & Benefits uses the same dialog shell with the journal tabs hidden.
- Journal beside an Investment account's buy, sell, or short selects that exact transaction in Trade decisions. Keep shortcuts in the ledger, Buy / sell history, and Position history details. A switch within the journal preserves ledger filters and decision drafts. Viewers can use the shortcuts to read decisions. Operators and administrators can save notes and reviews through the journal's local API. Loading and retry feedback belongs to the affected tab.
- New and Edit Transaction use the shared wide dialog. Give the account, registered instrument, and comments the most room. Keep market, quantity, price, and date fields compact on wide screens, with enough room for full-precision numbers and the price-unit label. Reflow the fields in reading order on narrower screens.
- Center the saved transaction values and row actions under their headers in both languages. Align expanded Details text to the reading start.
- In Portfolio Data → Positions → Details, color the realized, unrealized, total, daily and annual P/L amounts by sign. Gains are green, losses red and zero blue. Missing amounts retain the standard unavailable style.

## Keep In-App Help Current

Every added, changed, or removed functionality must include an update to the affected in-app Help entries in the same task, before completion or release. In this repository, maintain the Help dialog in `web/index.html` and its Hebrew translations in `web/i18n.js` together. Cover the actual navigation, prerequisites, inputs and units, steps, results, relevant permissions, and loading/missing/error/retry or cache behavior; remove instructions for obsolete controls. Verify explanations against the implemented UI, API, and calculations rather than inferring behavior from labels or old Help text.

Check that every exposed navigation feature and settings workflow has useful guidance, and verify the updated Help in both Hebrew and English. Report which Help entries changed and any verification limits. Cosmetic-only changes need a Help accuracy check, without adding filler descriptions of styling. An audit of all Help must compare every existing section and current navigation/settings feature against implementation, not only the most recent change.

In Portfolio Data → Dividends & Events, show the calendar directly below its filters and status. Explain annual yield, marker sizes and highlighting in Dividend Calendar Help. Keep exact trailing-twelve-month comparison dates available under Dividend data coverage and in the PDF export.

## Data Providers

Prefer a provider abstraction and cache responses locally. Free market-data APIs have changing limits and incomplete coverage, so implement graceful fallback and missing-data states.

Recommended order:

1. Alpha Vantage for documented free APIs covering equities, fundamentals, dividends, FX, and technical indicators when request volume is low.
2. Financial Modeling Prep when the user has or can create a key and needs richer fundamentals, profiles, market cap, statements, dividend, or growth endpoints.
3. Stooq CSV as a no-key fallback for historical daily OHLCV where symbol coverage is adequate.
4. Yahoo Finance or Google Finance only as explicitly enabled, best-effort fallback adapters. Treat both as unofficial/unsupported for programmatic access; isolate them behind provider interfaces, rate-limit aggressively, cache responses, and show degraded-provider warnings in the UI.

Do not use unofficial scraping for a dashboard unless the user explicitly accepts the maintenance and licensing risk.

## Metrics

Use adjusted close for price history when available. Compute percent change as `(current - prior) / abs(prior) * 100`; if `prior` is zero or missing, return a missing-data state rather than a misleading percent.

For trends, store the raw series, the selected period, the percent change, and a direction enum: `up`, `down`, `flat`, or `missing`. Let the UI map these directions to colors. Do not encode colors in business logic.

For support/resistance, use deterministic heuristics: local extrema, recent swing highs/lows, clustering within a tolerance band, and volume confirmation. Label derived levels as estimates.

## Risk Scoring

For an existing application, its maintained versioned risk model governs over
the new-model recommendations below. In accounts-manager, read the
[maintained portfolio-risk model](../trade-simulation/references/portfolio-risk.md)
before changing risk scores, borrowing, cash buffers, or account rollups. Preserve
its declared formula and keep heuristic scores separate from loss probabilities.

Use a 0-100 risk score for accounts and for the total portfolio, where `0` means very low portfolio risk and `100` means extreme concentration/speculation risk. The score is a weighted sum of capped component scores:

`risk_score = clamp(round(concentration + asset_mix + currency + industry + cash + options + data_quality), 0, 100)`

Recommended component weights:

- Position concentration, 0-25 points: combine top holding weight and HHI. `top_weight_score = min(top_position_pct / 40, 1) * 15`; `hhi_score = min(sum(position_pct^2) / 2500, 1) * 10`, where percentages are 0-100 weights inside the account or portfolio.
- Asset mix, 0-20 points: weighted average by asset class risk. Suggested factors: cash `0.05`, government bond `0.20`, investment-grade bond `0.35`, broad ETF/fund `0.45`, equity `0.65`, sector/single-country fund `0.75`, commodity/crypto/other `0.85`, option/future/leveraged instrument `1.00`. `asset_mix = weighted_factor * 20`.
- Currency exposure, 0-15 points: compare non-base-currency exposure to total value. `currency = min(non_base_currency_pct / 80, 1) * 10 + min(largest_foreign_currency_pct / 60, 1) * 5`. If liabilities/spending currency is known, use that as base; otherwise use dashboard base currency.
- Industry variety, 0-15 points: use sector/industry HHI plus missing classification penalty. `industry = min(industry_hhi / 3000, 1) * 10 + missing_industry_pct / 100 * 5`. Well-diversified broad ETFs can be treated as diversified unless look-through holdings are available.
- Cash buffer, 0-10 points: cash reduces risk until it becomes excessive drag. If cash is 5-20% of value, score `0`; if below 5%, score `(5 - cash_pct) / 5 * 6`; if above 20%, score `min((cash_pct - 20) / 50, 1) * 4`.
- Options, leverage, and derivatives, 0-10 points: `options = min(options_or_leveraged_pct / 25, 1) * 8 + uncovered_short_or_margin_flag * 2`.
- Data quality, 0-5 points: add risk when key data is missing. `data_quality = missing_price_pct / 100 * 2 + missing_sector_pct / 100 * 1.5 + missing_currency_or_asset_class_pct / 100 * 1.5`.

Calculate account risk from positions within that account. Calculate total portfolio risk from all accounts combined, with an optional account-risk rollup for explainability:

`total_risk = clamp(round(0.75 * combined_holdings_risk + 0.25 * nav_weighted_account_risk), 0, 100)`

Risk bands for display: `0-20` low, `21-40` moderate, `41-60` elevated, `61-80` high, `81-100` extreme. Always show component breakdowns and the top risk drivers, not only the final number.

Advanced risk scoring should add suitability and market-risk proxies when data is available while preserving the 0-100 scale. Recommended advanced component caps: concentration `16`, asset mix `14`, currency `10`, industry `10`, cash `7`, options/futures/leverage `10`, volatility `10`, family-member horizon suitability `10`, issuer/country concentration `8`, and data quality `5`. Use family birthdays on accounts/funds to estimate time to age 67, penalizing high-risk exposure for short horizons and under-risking for long horizons. Use historical return volatility when available; otherwise use a transparent proxy from 1Y high-low range. Treat futures with options and leveraged instruments in the derivatives bucket. Treat broad ETFs/funds as diversified proxies unless look-through holdings are available; sector, thematic, leveraged, or concentrated funds should not receive this diversification benefit. Display risk with color and a distinct symbol per band, and put the formula, min/max, component values, and top drivers in the tooltip.

## Dashboard

In Portfolio Analysis → Benchmark Comparison, saved performance inputs belong
to the selected Investment scope. Default to their period or the available
saved account history. Compare automatically on open, account/index selection
and valid date changes or Enter. Keep Performance inputs, Index history,
refresh and Reload saved inputs under collapsed Advanced settings. Preserve
drafts and keyboard focus while loading. Select Automatic dates to restore the available
period. Resolve each exact boundary separately, preferring saved
performance evidence. Label same-currency history fallbacks as previews.
Show a separate net cash flow preview from classified ledger evidence in
the exact period after opening through closing. Ignore valid unclassified
balance adjustments in either direction. With only such adjustments, show
`no_records` without an amount. A deposit of 5,000 and an unclassified
decrease of 310.25 still show 5,000 until the decrease is classified as
a withdrawal, when the preview becomes 4,689.75. Exclude matched internal
transfers and withhold the preview for invalid entries, unmatched internal
transfers or missing required FX.
Use confirmed gain first, including zero. When it is unavailable,
`/api/portfolio/benchmark` supplies a separate `estimated_gain` for display
as Estimated investment gain. Subtract opening value and signed net flows
from closing value using the same scope, dates and currency shown. Prefer
confirmed net flows (including zero), otherwise use the recorded preview.
For example, 100 opening, 110 closing and 30 deposited imply a loss of 20.
Keep the estimate unavailable when any input is missing. Balance corrections
can affect it via valuations. Never use the estimate to populate confirmed
gain, returns, the growth chart or the simulated index.
For a missing portfolio return, use the separate `estimated_xirr` or
`estimated_twrr` metric when available and label each estimate in both
languages. Use exact same-currency valuations (saved performance first)
and confirmed dated flows for a covered interval, otherwise dated classified
cash movements from the same preview. Net by day with exact decimal amounts
and dated FX rates before converting to floats. A zero daily net needs no
valuation, but even a small real flow does. Missing records cannot establish
zero. Reuse the return formulas in `app/benchmark.py`
without setting the confirmation flag. XIRR needs both boundaries. TWRR
also needs a post-flow valuation on each nonzero flow date. Check that a
missing intermediate balance leaves XIRR available, and that history can
supply estimated TWRR alongside confirmed XIRR. Never override solver errors
or confirmed zeros. Use the same dated flows and portfolio values for the
separate `estimated_benchmark` and `estimated_chart`, labelled in both
languages. Never promote them to confirmed fields. Missing a flow-day NAV
can leave the index simulation available without a portfolio chart.
Simulate each end-of-day flow against the selected index. Compare ending
wealth net of opening value and signed flows. Gain vs. benchmark is portfolio
gain less index gain. A flat index with a deposit has zero gain.
Use the last level and each ILS FX leg independently on or within seven
days before the requested date. Show the actual observations, basis and
currency. Do not fill unknown chart marks or simulate an overdraft.
Example in ILS: 1,000 opening, deposit 500, 1,680 closing, USD levels
100/110/120 with ILS rates 4/4/3.5 imply 180 gain vs 27.27 for the index.
The authenticated benchmark GET uses local inputs and market cache first.
When `market_data_missing`, a single automatic GET with `backfill=true`
can fill price and historical FX caches using the shared bounded worker
pool. Ignore superseded responses. Retry must preserve usable local data.
Use exact configured FMP/Yahoo index symbols only. Validate identities
and bypass ordinary chart freshness for missing comparison dates. For
TA-35 and TA-125, use only enabled Yahoo ILS index points (gross total
return), from 09/02/2017 including lookbacks. Respect manual series,
including converted and total return imports. Only server-tagged provider
series may be extended from that provider. Automatic requests never save
inputs. Viewers can compare. Operators and admins may save or refresh.
Require every selected account on the same date. Convert mixed scopes to ILS
with saved rates on or up to seven days before each date. Never assume today's
FX, zero flows or verified returns from history. The Use saved balance
suggestions button copies valuations and source to the draft, resets
confirmation and preserves flow entries.
Verify the copy survives a redraw and account switch, and a missing closing
balance leaves opening visible, in tests/test_benchmark_frontend.py and
tests/test_benchmark_api.py. Check copy feedback, keyboard activation and
automatic dates in tests/test_benchmark_history_browser.py.
In each portfolio XIRR and TWRR card, the i button explains the metric
inline. Use the same opening and the latest eligible valuation strictly
inside the selected period for the previous reading. Recheck flow coverage
through that date in `app/benchmark_data.py`, independently of the index.
Preserve confirmed and estimated readings per metric. Do not compare
missing readings, estimates against confirmed returns, or different
cash-flow sources. Show the difference between displayed two-decimal
returns in percentage points. Color return signs and movement directions
separately. For example, −5% to −2% is red with a green 3-point improvement.
Test 100, 110 and 121 on 01/01/2021, 01/01/2022 and 01/01/2023 with
confirmed zero flows. XIRR stays at 10% and TWRR rises from 10% to 21%.
In Show chart values and Index observations used, keep each table in its
own keyboard-focusable scroll region with sticky column headers. Verify
that short tables fit their rows and long tables scroll independently of
each other and the dialog in both English and Hebrew. Preserve table
focus and scroll positions when market history refreshes the same view.
Diagnose missing portfolio inputs separately
from missing index history and gaps in an existing index series. Portfolio
returns use their saved valuations and external flows independently of the
index. Use the authenticated benchmark endpoint and synthetic benchmark tests
to verify the distinction.

On wide investment dashboards, let the Economic currency exposure card use
the space beside Market vs cost basis when both fit. Size the grid from the
dashboard's available width so the comparison keeps its 470 px cap and the
currency legend can wrap. Keep keyboard and single-column reading order tied
to the saved card arrangement. Verify placement, chart scrolling and
responsive redraws with `tests/test_dashboard_currency_layout.py`.

In Dashboard → Account value trend, choose one account to inspect native
total value, cash and signed cash movements. The single investment account
report shows the same markers for Account value. The authenticated
`/api/local/account-trends` and `/api/local/report-view` reads opt in to
`cash_movements` alongside each account's points. Dashboard requests
`include_prior_cash=true` to show movements before calculated history
starts on 14/04/2026. Keep unavailable valuations as gaps. Reports use
their selected date bounds for movements. Use the recorded ledger
date, action, signed amount and currency for each leg. Do not copy events
to carried points, net payments, convert markers with the plot, or infer
flows from valuations, loans, trades, income or unclassified corrections.
Keep ESOP available individually and outside the existing aggregate.
Check date bounds, gaps, multiple payments, transfer currencies and both
languages with `tests/test_account_trend_movements.py`. The chart date
selector is the accessible alternative for crowded markers. Refresh retries
the read. No new permission is needed to inspect loaded history.

The investment equity period card and investment reports include only
Investment accounts. The card defaults to Last 30 days, including today in
Israel. Its chart starts one day earlier to show opening equity. Verify that
on 01/01/2027 the period starts on 03/12/2026 and the chart starts on 02/12/2026.
Preserve the equity headline scope and count transfers
across the investment boundary as external flows. The card and report read
saved figures first and request bounded historical backfill for eligible stock
closes and missing exchange rates through the authenticated viewer path.
Use the Bank of Israel's dated representative rates in ILS per foreign unit.
Keep historical provider evidence in the market cache, below saved FX
observations on the same date. Use the valuation date or the preceding seven
calendar days and include dated flows and mixed-currency chart observations.
Use the latest verified raw close for the same listing and currency, dated on
or before the boundary and no more than seven calendar days old. For manually
priced instruments such as bonds, use the latest eligible saved price on or before
the boundary without an age limit. Use the normalized saved price in the listing's
currency, retain the observation date and label carried valuations as estimates.
For a bond with no eligible saved quote, the last recorded buy in the current
open long position may supply a dated estimate. Approve an imported position
entry for this fallback only when the importer identifies a dated buy order.
Label its normalized order price separately from recorded executions or
observed market prices. Discard purchase and order estimates on full exit or
at maturity. Preserve the position's original cash treatment.
Do not carry a mark across known maturity or expiry. Treat import-time holdings
estimates as unverified bond marks. Keep the actual trade date and historical
positions. Imported holdings use the latest explicit
cash update at or before each valuation, then apply recorded cash movements
after that update. Carrying cash forward is disclosed as an estimate. Never
backdate undated imported cash. Preserve local price precedence and exact-date
statements. Report and PDF reads reuse the cached evidence. If the lookup
cannot fill a gap, leave the affected value unavailable and retry from the
card or update the report period. Verify with a weekend or market holiday, a later
quote that must be excluded, and withheld or mismatched source evidence.

Upcoming bond principal defaults to the positive outstanding face amount from
the dated ledger as of today in Israel. Use recorded nominal units for supported
USD and TASE ILS bonds. Open the bond's Buy / sell history from Units, then
Principal redemption. Admins and Operators can save an issue-wide schedule of
unique dates before maturity and percentages of original principal. Empty
parts use the full principal at maturity. Allocate outstanding face over the
remaining percentages, with the rounding remainder at maturity. This assumes
the ledger reflects earlier repayments. Display estimates separately from
cash transactions and retain the existing first-three-event limit. Validate
viewer permissions, concurrent edits, legacy backups, unsupported units,
past installments, reset and unrelated events when data is missing.

For chart changes, use the [chart visualization skill](../data-visualization-engineer/SKILL.md).
Open a holding symbol or an alert's chart for security history. Keep the
existing read permissions, history request and retry behavior. The Line and
Candles views, volume, daily moving averages, levels and zoom share the same
source observations. See the [chart guide](references/implementation-guide.md#interactive-charts)
for grouping, missing data, interaction and verification.

- Shared feedback in `web/styles.css` follows device reduced motion. Keep focus visible in segmented controls, dialog closing immediate and background card redraws free of entrance effects. Market Banner uses a neutral blue 800 ms highlight for changes in the displayed price of the same user, instrument and unit. `bannerPriceFeedback` retains the start time across sibling updates. First, missing, loading, stale and fallback quotes must not trigger it. Check both directions and reduced motion in `tests/test_interface_motion.py`.
- Market Banner details open on pointer movement over a card, tap or keyboard focus. Preserve focus and the open quote across background redraws. Escape must keep the details closed through card replacement beneath a stationary pointer. Verify after paint with `tests/test_banner_ranges_independent_qa.py` and `tests/test_markets_pinned_independent_qa.py`.
Make the first screen the actual analysis dashboard, not a marketing page. Use dense, readable tables/charts with filters, sortable metrics, provider-status badges, missing-data icons, and alert controls. Avoid storing credentials in localStorage.

Keep interface copy concise and useful. Omit decorative labels and eyebrow text that repeat a nearby heading or add no information needed for a decision or action. For example, omit "Matches" / "התאמות" above "Active signals", "Automation" above "Saved rules", and "Audit trail" above "Run history". Preserve meaningful field labels, instructions, statuses, and accessibility names.

Use compact finance-dashboard typography: Inter with 400/500/600/700/800 weights, near-black or dark navy surfaces, quiet strokes, and graph styles appropriate to the data. Use bar charts for category/ranked holdings and P/L comparisons; reserve line/area charts for real time-series data.

Apply principal-level UX review before shipping UI changes. Row-level actions such as Edit, Remove, Delete, Use, Attach, and Sync must be compact controls aligned with the row action area, usually on the right. Do not let secondary/destructive row actions stretch across a content row or consume a full line unless the user explicitly asks for a full-width touch target. Use full-width buttons only for primary form actions, modal footers, or intentionally stacked mobile layouts.

Use professional UI copy and casing for profile/account metadata. Prefer labeled facts such as `Birth Date`, `Retire Age`, and `Age` over rough inline fragments like `retire` or `age`; keep labels scannable, consistently capitalized, and visually separated when multiple facts appear in a row.

All user-facing dates in forms, tables, chart labels, tooltips, reports, pension/family-member workflows, and settings must display and accept `dd/mm/yyyy`. Keep backend storage and provider/API integrations internally normalized when useful, but convert at the UI/API boundary so users do not see ISO `yyyy-mm-dd` dates. Date-picker popups must be anchored beside their field on the side facing the viewport center and clamped inside safe viewport margins; in RTL layouts, never anchor a hidden native date input to logical inline-start because that can place the browser popup at the far-right screen edge.

Use one shared country and currency presentation contract throughout the application, including account, broker, company-option, security, price, report, filter, and read-only summary surfaces:

- Keep stored values and API payloads stable and locale-independent: ISO 4217 currency codes and canonical country values/codes. Localize labels only at the UI boundary.
- Exclude the `PS` region entry and its `Palestine` / `פלסטין` labels from every application country catalog, selector, datalist, and autocomplete surface. Keep the exclusion in the shared country source so it applies consistently in every language and workflow.
- Display a country according to the interface direction: English/LTR uses `flag emoji + localized country name` (for example `🇮🇱 Israel`), while Hebrew/RTL reverses the composition to `localized country name + flag emoji` (for example `ישראל 🇮🇱`). Apply Unicode bidirectional isolation to mixed-script option and metadata labels so the flag stays attached to the country and Latin broker names do not reorder adjacent Hebrew text. Do not show a bare country code or an unflagged country name when the shared country formatter can resolve it.
- In every Hebrew currency field and read-only currency label, place the currency symbol visually on the left and the localized full name on its right. To achieve that reliably inside an RTL control, construct the logical text as `localized full name + symbol` and wrap the complete label in RTL bidirectional isolation. Display English as `symbol + ISO code`, for example `₪ ILS`, `$ USD`, and `€ EUR`. Do not use raw `ILS`, `USD`, or `EUR` as the visible select label.
- Managed accounts, brokers, and employee stock-option workflows should use the same supported currency set (`ILS`, `USD`, and `EUR`) unless the product requirements explicitly expand it. Market-data tools may expose additional ISO currencies, but must format them through the same shared currency formatter.
- Reuse centralized option/label helpers for selectors and read-only metadata; do not build separate raw country or currency option lists per modal. Preserve the selected stored value when the language changes and refresh visible labels immediately.

Keep the sidebar navigation hierarchical unless the user directly asks to change it. Preserve parent menu groups for related sections, such as dashboard/reporting, portfolio data, household/retirement, markets/alerts, and system/settings, instead of flattening all navigation items.

Always center table headers horizontally within their columns in English and Hebrew, including Actions headers and sortable labels with their indicators. Apply the rule to CSS grid tables such as the Securities catalog as well as native tables. Align data cells according to their content.

Use the shared `.modal-card.wide` width for table and catalog popups such as Securities so they match comparable dialogs and fit within the viewport. Set a custom width only when the content needs it. Verify dialog width and table fit in English and Hebrew at desktop and narrow widths.

Use the same wide dialog sizing for dense editors such as Add or Edit Security. Size columns to their expected contents, with more room for instrument names and comments and enough space for localized market, type, country and currency values. Reduce the column count on smaller screens and verify representative values in both languages.

Keep portfolio loading non-blocking unless the user directly asks to change it. The app shell must remain usable while portfolio analytics load in the background; show loading only as a lightweight topbar/status indication, not as a blocking overlay or modal.

Honor the active interface language completely. Persist machine-readable status values in backend data, but localize every user-visible status, action, count label, error summary, badge, tooltip, and empty state at the UI boundary. A Hebrew interface must not expose English operational labels; an English interface must not expose Hebrew labels.

## Alerts

Represent alert rules as structured JSON/YAML criteria and evaluate them on the backend daily. Include last-run time, matched symbols, provider errors, and notification status. If no notification channel is specified, implement in-dashboard alerts and leave email/webhook/Telegram as pluggable adapters.
