# Financial risk assessment v1

Contract frozen on 20/11/2026 before implementation. Finance owner: financial
analyst role. This is a dimensional assessment, not a new numerical score or a
calibrated probability. `portfolio-risk-v4` retains its existing instantaneous
stress-loss meaning and frozen historical values.

The user approved the starting selection on 20/11/2026: **20% loss at any point
during 365 calendar days**, with editable controls. `loss_definition=drawdown`
means maximum loss **from each window's starting equity** along that window;
it does not measure a decline from a later high-water mark. The `terminal`
alternative measures the window-end loss. These are analysis settings, not a
suitability claim or a safe-loss threshold.

## Separate questions and units

1. **Company finances**: dated reported amounts, ratios, refinancing obligations
   and disclosed business exposures. These describe financial resilience; they
   are not expected share returns, maximum losses, or default probabilities.
2. **Security exposure**: legal issuer/underlying, signed market value,
   contractual/notional exposure, credit, duration, FX, liquidity and leverage.
3. **Account/portfolio loss**: net equity and joint dated scenario P&L, with
   issuer/sector/country/currency concentrations. Never average company scores or
   add accounts' different worst cases. Scenario loss is not occurrence likelihood.
4. **Funding**: each account's negative ledger cash, its confirmation status,
   financing terms, eligible collateral and cash needed to meet obligations.
   Cash elsewhere does not establish access or collateral eligibility.
5. **Historical downside**: empirical joint scenario losses, VaR/expected
   shortfall and observed threshold exceedance frequency. State horizon, window,
   sample count, return basis, coverage and overlap. Future probability remains
   unavailable without separately validated predictive evidence.

No new aggregate 0–100 index is introduced. Existing stress-loss colors retain
their existing stress-loss meaning; they do not classify company safety.

## Registered account liabilities (21/11/2026)

New contexts supply `loanAccounts`: per-account summaries with
`account_id,currency,value,principal,accrued_interest,annual_interest,loan_count,complete`.
Money is already in reporting currency; currency tags retain native obligation
denomination for FX. Nonnegative `value` is principal plus unpaid accrued
interest. No loans means known zero balance and annual interest not applicable;
failed reads or conversions remain unknown. Frozen contexts without the array
retain original scope; loan-aware outputs add `liability_model=registered-loans-v1`.

Net equity is signed securities plus signed cash minus registered loans.
Independent loans do not duplicate negative cash. New cash 50 plus debt 50
leaves equity unchanged. Payment 50 of accrued interest 10 and principal 40
reduces cash and liability equally; interest cost was recognized on accrual.

Static scenarios hold native principal and accrued interest fixed, with FX
opposite to cash. Native cash 150 minus foreign debt worth 50 gives equity 100;
a 15% rise in the debt currency loses 7.5. Matching foreign cash/debt offset.
Future interest, installments and broker rules are excluded. Historical paths
also hold captured liabilities fixed on common FX paths, without recreating
past loan schedules or predicting repayment activity.

Economic currency buckets include negative loan contributions; the gross asset
denominator stays unchanged. The primary cash/investment table shows assets:
subtract registered loans to reconcile net equity. Funding separates
`recorded_loans`, `loan_principal`, `loan_interest`, `loan_count`,
`loan_annual_interest`, `loan_balance_status`, and `annual_interest_status`.
Annual loan interest is current principal times current rate, not last year's
paid interest. Legacy `annual_interest` remains the negative-cash cost estimate.
Futures collateral shortfall and variation margin are not applicable without
futures; missing applicable inputs stay unknown. Options alone do not establish
futures collateral requirements. See [loan booking contract](account-loans.md).

## Evidence wire format and storage

An item receives `financial_risk` containing `model`, `security_key`, `as_of`,
`identity_token`, `revision`, `company`, `contract`, and optionally `history`.
Each evidence object has `as_of`, `source_url` or nonempty `notes`, and
`verification_status`. Local edits are always `user_entered`; a user cannot
declare a local input independently verified. Blank fields remain missing.
Cached normalized company reports use `provider_cached`, retaining their cached
provider and source lineage; this is not an independent audit or new source
verification. A fund does not inherit its manager's company finances.

`company` contains `fiscal_date`, `filing_date`, `period_start`, `currency`,
`sector`, `industry`, `source_kind`, `metrics`, `business_exposures`, and
`specialized`. Metrics include revenue, net_income, operating_income,
interest_expense, operating_cash_flow, capital_expenditures, cash, current_assets,
current_liabilities, long_term_debt, total_debt, debt_due_12m and
committed_facilities. `business_exposures` contains dimension/key/weight records
with weights in [0,1]; absence never establishes diversification. Specialized
financial-business data remain separately labelled instead of being scored by
industrial-company leverage ratios.

`contract` contains `kind` (option/future), `underlying_key`, `underlying_price`,
`multiplier`, `maturity_date`, `option_type` (call/put), `strike`,
`exercise_style` (european/american), `settlement` (cash/physical),
`implied_volatility`, `risk_free_rate`, `dividend_yield`, `premium_fully_paid`,
`quote_basis` (per_unit/per_contract), `futures_price`, `market_value_basis`
(market_value/unsettled_pnl/posted_margin), and `margin_posted`. Rates and
volatility are decimal annual units; multiplier converts one contract to
underlying units. Position quantity is signed contracts. Missing contracts,
payoff convention, valuation or FX make the affected result unavailable.
The optional Boolean `margin_in_cash` records whether posted collateral is
already included in ledger cash. With `market_value_basis=posted_margin`, count
it once: add a separate collateral asset only when `margin_in_cash=false`, add
no second asset when true, and leave equity unavailable when unknown.
Because contract evidence is stored per security while collateral belongs to a
particular account/position, `margin_account_id` must match the holding account
before `margin_posted` and its cash-inclusion assertion can establish that
position's collateral. Missing/mismatched binding stays unknown. Opening more
contracts does not prove that broker collateral stays at its earlier amount.
The optional signed `unsettled_pnl` is an account-bound **current position money
amount in the holding's settlement currency**. It is not a futures unit price
or notional. It uses the same `margin_account_id` binding, despite that field's
original name. Funding evidence amounts remain in the account currency;
contract `margin_posted`/`unsettled_pnl` amounts use settlement currency and must
be converted explicitly when the account currency differs.

The application retains account-specific observations in an internal
`position_values` map, keyed by exact account ID. The public write shape stays
`data.company`/`data.contract`; saving a contract with a position account merges
that account's amounts/provenance atomically while preserving the other entries.
The map is not an arbitrary client-writable document. Per-account observations
include as_of/source/notes, unsettled P&L, collateral and inclusion, and paid
premium status when relevant. Shared contract terms remain security-wide. At
enrichment, remove shared position amounts and merge only the exact account's
entry. Missing entry is unknown, never another account's value. Preserve the
separate original observation dates; the minimum of shared and position source
dates may be used conservatively for combined eligibility. Editing shared terms
does not refresh older position observations. One revision CAS protects the
whole merge and stale writes are rejected; clearing local evidence clears all
local position entries explicitly. Saved simulation inputs freeze these facts.

Position money observations additionally retain an application-owned signature
of their exact account/security ADD/REMOVE/BUY/SELL/SHORT ledger fields. Capture
the signature inside the atomic evidence save and compare it during live
enrichment. A later actual position mutation, same-day edit, correction or
round-trip with unchanged final quantity invalidates those position amounts;
another account and note-only annotations do not. A source observation preceding
the latest scoped trade cannot establish the current position amount. Preserve
stale observations for review, withhold them from current valuation and ask for
updated position evidence. The signature is not client-writable. Frozen
simulations keep their captured data; hypothetical projected trades do not
revalidate against later live ledger state or mutate the real ledger.
The internal `position_signature` is a 64-character lowercase SHA-256 hex digest;
`position_latest_trade_date`, when present, is an ISO storage date. Reads expose
computed `binding_status=ok|unavailable` and an actionable `binding_reason`
(`position_trades_changed` or `position_observation_predates_trade`). Clients
cannot assign these internal binding fields. Saving an observation before the
latest scoped trade returns 422 `financial_risk_position_observation_predates_trade`
without changing stored evidence or its revision.

Derivative identity also binds the registered underlying, option type, strike,
expiry and multiplier. Registration term changes invalidate old financial-risk
overrides and reject stale identity tokens; they cannot silently become the
same contract under a stable ticker. Direct-company evidence keeps its existing
issuer identity contract. An invalidated override remains recoverable through
review and an explicit new local save, without editing raw ledgers.

### Current derivative valuation bridge

This bridge is frozen before implementation and applies to current snapshots
only. Quantity is signed contracts. Given an actual dated normalized option
premium quote P and multiplier m, current marked value is
`q*P*m` for `quote_basis=per_unit`, or `q*P` for `per_contract`. Require an
eligible observation date, finite quantity/quote/multiplier, nonnegative quote,
positive multiplier and explicit option mark conventions. Conversion of the
observed quote to one underlying-unit premium occurs exactly once before
scenario repricing. A zero mark needs an actual dated zero-premium observation;
absence never becomes zero.

Futures settlement price establishes notional and scenario P&L, **never an
equity asset equal to quantity times settlement**. `market_value` and
`unsettled_pnl` bases require the explicit account-bound signed current
`unsettled_pnl` amount. `posted_margin` requires the account-bound actual
collateral amount and known cash inclusion. Count separate collateral only
when excluded from recorded cash, and never twice. Missing amount, binding or
inclusion leaves affected equity/percentages unavailable. No held future gets a
fabricated default P&L of zero.

Examples: one option contract, multiplier100, per-unit premium5 and recorded
cash1000 has current marked option value500 and equity1500. A per-contract quote
500 yields the same value. A future with F0=100,m=10,q=1 has notional1000;
with explicit unsettled P&L0 and cash1000 it has equity1000. Additional posted
collateral100 already included in cash adds no second asset; if explicitly
excluded, it adds100 once. A reported unsettled loss-25 contributes-25, not a
1000 asset. Unsupported/unknown facts remain unavailable.

The bridge preserves original recorded ledger cash, cost basis, realized P&L
and frozen history. Current evidence cannot silently reinterpret past trade
quote units, multiply old cash entries, debit them again, or rewrite saved
observations. If old recorded cost units cannot be reconciled with current
contract units, label profit/basis comparisons unavailable or current-valuation
only instead of manufacturing an investment gain.

Funding is keyed by account ID and includes `as_of`, provenance, `cash_status`
(confirmed_borrowing/settlement_timing/unknown), `annual_rate`, `repayment_date`,
`eligible_collateral`, `maintenance_requirement`, `available_cash` and
`transferable`. All money amounts use that account's currency. A ledger negative
cash balance is displayed even when borrowing classification is unconfirmed.
Evidence of transferability is required before using cash elsewhere.

Funding amounts use the account currency. `maintenance_requirement` is a money
amount, not a ratio. Current maintenance shortfall is
`max(0,maintenance_requirement-eligible_collateral)` when both are known; this is
not a modeled future broker margin call. Futures variation-margin need is the
largest negative net **futures** P&L for one account under a common scenario,
separate from the account's total equity loss and from settlement obligations.

History is cache-only and bounded to 5000 dated points per series. A price point
has date, close and optional adjusted_close. Price basis is consistent across
the selected scenario window. FX histories are existing saved CUR/ILS dated
observations. Other base-currency series require a same-date ratio of CUR/ILS to
BASE/ILS. Do not carry current FX backward or forward-fill unknown historical FX.

## Financial calculations and eligibility

For ordinary businesses, display the following when all required raw inputs
are finite, period/currency comparable, and publication date is known by cutoff:

- Interest coverage = operating_income / positive interest_expense. Zero
  interest expense is separately disclosed and does not produce infinity.
- Current ratio = nonnegative current_assets / positive current_liabilities.
- FCF = operating_cash_flow - abs(capital_expenditures).
- Net/FCF margin = 100 times income/FCF divided by positive revenue.
- Net debt = nonnegative total_debt - nonnegative cash, only with actual total
  debt; long-term debt must not substitute for total debt.
- Near-term refinancing gap = max(0, debt_due_12m - cash -
  committed_facilities), only when every term is known and comparable. This is
  a static balance-sheet comparison, not a full cash-flow forecast.

Annual periods must be verified 335–395 days with balance-sheet facts at exact
fiscal end, and fiscal/filing dates no later than cutoff. A fiscal end alone
does not establish publication. Reports older than 550 days remain stale.
Banks require disclosed capital adequacy, asset quality, liquidity/funding and
earnings; insurers and REITs need appropriate specialized dimensions. Missing
specialized evidence means insufficient, not a generic company score.

Current-input freshness gates are declared application policies, not universal
market standards: marks and derivative market inputs require an observed date
within seven calendar days; funding terms used as current require a source
observation within 31 days; annual financial evidence requires the fiscal and
publication eligibility above and the 550-day report window. Static contractual
dates do not acquire a new source observation when notes are edited.

Security credit retains eligible dated issue/issuer/sovereign opinions and their
scope; a fund-manager opinion is not an underlying holdings opinion. A confirmed
zero coupon's continuous-yield duration equals its actual remaining ACT/365.25
time. Coupon duration is positive-future-cash-flow PV-weighted time under the
current supplied continuous yield. Neither is an invented category duration.

Liquidity observations are separate and partial. A dated 20-observation average
traded volume may support `100*abs(position units)/average daily traded units`
when units and instrument identity match. A fresh price alone does not date an
otherwise undated volume average. Volume does not establish executable spread,
depth, liquidation time, borrowing availability or future volume. Those remain
unknown without their own evidence; no financial-risk penalty is fabricated
from the absence of liquidity data.

For positive reconciled net equity E, joint scenario loss is
`L_s = -sum_i(P&L_i,s)`, and percent loss is `100*L_s/E`. Preserve signed raw
P&L, money loss and uncapped percentages; capped display indices never cap
economic loss. Nonpositive or unknown E means percent unavailable. Aggregate
same legal issuer across positions/accounts, including verified look-through;
without look-through a fund's issuer must not substitute for underlying issuers.

Retain the existing v4 scenario as a separately identified legacy measure.
Additional severe scenarios must include -99% concentrated-equity loss and
upward moves for shorts; these are illustrative shocks, never maximum-loss
ceilings. They cannot imply a 99% maximum for stock or finite maximum for shorts.

The separately versioned severe-scenario set uses these analyst assumptions:

- Broad equity shocks -40% and +40%, coupled with bond **curve-only** parallel
  shifts +200bp and -100bp respectively. These are new illustrative joint paths,
  not relabelled v4 recession/rally cases. Plain nominal noncallable bonds use
  their actual confirmed zero maturity or complete positive future cash flows
  at the supplied flat continuously compounded yield. No invented duration or
  credit spread substitutes for missing terms. Credit/country losses remain
  separate questions; a curve-only replay does not establish comprehensive
  bond credit risk or recovery.
- Isolated legal-issuer equity price -99% and +200%. Dependent derivatives and
  verified overlapping fund holdings share the same underlying move. A
  corporate debt recovery loss cannot be inferred from the equity shock.
- Fixed FX plus all foreign currencies -15% and +15% against the reporting
  currency, compounded after local repricing. Signed foreign cash and debt share
  the same FX path. These shifts are assumptions, not currency forecasts.
- Option implied volatility +10 and -10 **percentage points**, floored at zero,
  with time/rate/dividend conventions retained. European valuation uses
  Black–Scholes; American valuation uses a 160-step Cox–Ross–Rubinstein tree with
  early exercise. Unsupported/no-arbitrage tree cases remain unavailable.
- Shared sector equity -50% requires dated issuer/underlying classification.
  Shared country equity -50% requires disclosed economic allocation, applying
  the shock by its actual weight. Partial allocations are not normalized;
  unknown allocation remains incomplete. Domicile or account country alone does
  not establish business exposure. These common shocks illustrate co-movement,
  rather than claiming measured correlation or occurrence probability.

The financial owner froze this severe set on 20/11/2026 before implementation.
Money P&L and loss percentages above 100% remain uncapped. A supported result
does not claim the set exhausts every risk or establishes a maximum loss.

FX routing correction frozen before its implementation: equity and fund
look-through scenarios use the supported `currency_exposures` weights, which
must sum to one without normalization. These are declared **modeled economic
currency sensitivities**, not empirically established revenue-to-share-price
betas. A quote/listing currency is not substituted for unknown economic FX.
For directly held plain bonds, contractual denomination defines the cash-flow
currency; issuer revenue mix is not the bond's FX denomination. Scenario paths
include every supported underlying currency and signed cash currency. Unknown
or inconsistent weights leave affected nonzero-FX paths incomplete. A fixed-FX
conditional revaluation may remain supported but cannot be described as complete
FX or whole-portfolio risk coverage.

Derivative contract payoffs are in the holding's settlement/quote currency.
`underlying_currency` is retained separately. The vanilla derivative FX model
requires an evidenced same-currency underlying and payoff; cross-currency,
quanto, mismatched or unresolved economic currency sensitivities require another
model and remain unavailable under those FX paths. No source silently converts
a foreign underlying price into settlement currency or assumes a quanto hedge.
Supported local contract P&L is converted after repricing, including separately
reconciled collateral/marked P&L assets once. Conditional fixed-FX payoffs are
distinguished from incomplete cross-currency risk.

For a linear future with signed contracts q, multiplier m, current settlement
F0 and scenario settlement F1, local P&L is `q*m*(F1-F0)`. Posted margin is
collateral, not purchase value or maximum loss. Preserve variation-margin funding
needs separately. When market_value_basis=posted_margin and cash inclusion is
unknown, total equity is unavailable rather than counting collateral twice.
Futures notional uses `q*m*F0`, while option underlying notional uses `q*m*S0`.
The illustrative futures repricer applies the same proportional move to F0 as
the selected underlying-price shock. This is an explicit basis assumption; it
does not model basis convergence, delivery spreads or a forecast settlement.

At expiry, call intrinsic value is max(S-K,0), put intrinsic is max(K-S,0).
Signed P&L is q*m*(intrinsic-current option mark) using quote_basis exactly once.
Before expiry, intrinsic-only repricing is insufficient. A named valuation
model must use time, volatility, rates/dividends and exercise style; unsupported
American exercise, corporate actions or physical-delivery funding stay explicit.
Before-expiry scenario prices use **model price changes anchored to the actual
observed mark**, as explicitly agreed by the financial owner before the final
implementation patch:

```text
model_change = model(shocked_spot, shocked_vol, same_time)
             - model(current_spot, current_vol, same_time)
scenario_option_price = max(0, observed_mark + model_change)
P&L = signed_contracts * multiplier * (scenario_option_price - observed_mark)
calibration_gap = model(current_spot, current_vol, same_time) - observed_mark
```

This is a labelled differential-valuation estimate, not a calibrated option
market-price prediction. It preserves zero P&L for unchanged factors while
reporting the model/observed calibration gap separately. The price floor prevents
a fully paid long option from losing more than its current marked premium in
these scenarios. At exact expiry use the contractual intrinsic value directly,
without an anchoring shift; an expired/settled position needs explicit settlement
handling and cannot remain an ordinary live option. Corporate-action and
physical-delivery funding gaps remain visible despite a computable price change.
Reprice protective puts/spreads and underlying jointly at the same underlying
level/date. Fully paid long-option loss is at most remaining premium market
value absent additional contractual obligations; naked short-call loss has no
finite maximum. Do not classify every hedge as increasing account risk.

For empirical losses sorted ascending x1..xn at confidence c=.95, VaR is
`max(0,x_ceil(c*n))`. ES is the average of the worst `(1-c)*n` probability mass,
using a fractional boundary observation, then floored at zero for the displayed
loss amount. Retain raw signed statistics. Historical threshold frequency is
`count(loss/E >= threshold)/n`; count equal-boundary cases consistently. A
material-loss horizon and terminal-loss versus within-window drawdown definition
must be selected before this event is computed. Overlapping windows do not make
independent samples. No binomial precision or predictive probability claim is
authorized from repeated/overlapping observations alone.

Historical sampling uses dated joint **closing observations**, not an intraday
path. For a requested calendar horizon, the implemented endpoint is the first
joint observed close on or after that endpoint, within a maximum seven-calendar-
day tolerance. Thus the empirical sample's actual calendar length may exceed
the requested horizon by up to seven days; it is an approximate-horizon closing-
price statistic, not an exact anytime/intraday breach probability. Retain each
sample's actual start/end dates. Within-window mode uses observed closes through
that selected endpoint and rejects gaps greater than seven calendar days. Missing
observations cannot establish that no loss occurred between them.

## Frozen raw examples for independent review

- One stock 100, cash 0: a -99% illustrative shock loses 99, leaving equity 1.
  100 distinct 1-unit stocks: distress of one issuer loses .99 while a common
  -40% market shock loses 40. Different company finances remain separate.
- Two 50-unit lots of the same issuer are one 100-unit exposure, not two
  independent issuer bets. Two legal issuers in one sector can co-move.
- Stock 200 and confirmed cash -100: initial E=100; -99% loss=198 or 198% of E.
  Positive cash in another account does not erase this account's funding need.
- Future q=1, m=10, F0=100, F1=80: local loss=200 even if posted margin=100.
  Do not infer E=100 from the margin amount; E comes from reconciled assets/cash.
- 100 shares at 100 and one put K=90,m=100,current premium=3 at expiry S=0:
  stock P&L=-10000, put P&L=8700, joint loss=1300 versus initial value=10300.
  Short-call K=100,current premium=5,m=100 at S=300 loses 19500.
- Losses [0,1,...,19] at c=.95: nearest-rank VaR=18 and ES=19. Tail-mass handling
  must also be checked with n not divisible by 20 and with negative gains/losses.

## Acceptance, source cutoff and primary references

Financial method source retrieval: 20/11/2026. Synthetic examples establish
arithmetic and contract coverage, not market or predictive evidence. Independently
retain >=200 purposeful before/after cases with raw inputs, intent, expected
relationship, actual values/units, model version, assumptions and verdict. Cover
identity/concentration, cash/FX/debt, funds/bonds, historical dependence, pricing,
options/futures/hedges, unsupported data and funding. QA derives its own oracle.

Primary methodological references (the app's particular choices are not endorsed):

- [SEC reading a 10-K](https://www.sec.gov/answers/reada10k.htm): business,
  disclosed risks and management's financial discussion.
- [Federal Reserve supervision manuals](https://www.federalreserve.gov/publications/examination-documentation-modules.htm):
  financial-business capital, asset quality, earnings, liquidity and sensitivity.
- [BIS market-risk framework](https://www.bis.org/publications/201901-standards-minimum-capital-requirements-market-risk):
  expected-shortfall approach and material nonmodellable factors.
- [CME futures margin](https://www.cmegroup.com/why-trade-futures): collateral
  distinction from contract exposure.
- [OIC protective put](https://www.optionseducation.org/strategies/all-strategies/protective-put-married-put)
  and [uncovered call](https://www.optionseducation.org/strategies/all-strategies/naked-call-uncovered-call-short-call):
  joint payoff protection and uncapped writer exposure.

The SEC 10-K, CME
[margin explanation](https://www.cmegroup.com/education/courses/introduction-to-futures/margin-know-what-is-needed)
and OIC protective-put pages were retrieved on 20/11/2026. The SEC describes
business and financial disclosures; CME distinguishes margin deposits from
ownership and describes maintenance calls; OIC describes the joint protective
put payoff. These sources support the distinctions, not this application's
particular shock sizes, history sample gate or a calibrated probability.

## Local evidence API

`GET /api/financial-risk/inputs?security_key=...` reads current company/contract
evidence and local editable data. `include_history=true` opts into bounded
cache-only history. `PUT` accepts `security_key`, `expected_identity`,
`expected_revision`, and `data` containing optional company/contract objects;
`DELETE` accepts those guards and clears local overrides. Missing source facts
remain missing; saving user inputs never verifies them. Identity changes hide
the old override and reject stale edits. Revision conflicts reject lost updates.

The equivalent `/api/financial-risk/funding` routes use `account_id` plus the
same guards and `data` shape. Admin/Operator may edit; Viewer may read. These
operations change only local evidence preferences, not positions, cash balances,
trades, public provider caches or external import sources. Existing application
authentication, CSRF and token authorization remain applicable.
