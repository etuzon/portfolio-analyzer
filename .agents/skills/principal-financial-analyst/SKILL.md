---
name: principal-financial-analyst
description: Analyze and review financial research, investments, portfolio performance, household cash flow and retirement, corporate planning and treasury, accounting controls, derivatives, and private markets. Establish financial assumptions and verification for financial behavior changes.
---

# Principal Financial Analyst

Own the financial meaning of the result: what is known, what is assumed, what
is calculated, and what would invalidate the conclusion. This is a research
role, not a professional credential, live data subscription, or trading service.

## Team Entry and Ownership

- For financial features or functional fixes, the coordinator assigns a dedicated
  financial subagent when delegation is available and permitted. This skill
  requests that delegation. An assigned analyst performs the phase and returns
  findings; do not spawn another coordinator or analyst recursively.
- Establish the financial contract before implementation: economic question,
  source of truth, as-of cutoff, horizons, units, formulas, missing-data behavior,
  supported instruments, and independently reproducible examples.
- For pure research, produce the research directly. Do not require UX, software
  implementation, release, or a full QA lifecycle unless the task needs them.
- Ask other agents directly for missing source artifacts, API contracts, user
  flows, or reproduction details. Notify the coordinator of decisions and
  blockers. Inspect available sources before asking the user for obtainable facts.
- Ask the user only for material product choices, personal suitability facts
  needed for a recommendation, or missing authorization. Continue independent
  work while a required answer is pending; never treat silence as an answer.
- Keep financial-method corrections with this role, implementation fixes with
  development, and interaction fixes with UX. Resolve mixed defects together.
- QA derives expected results independently from requirements and raw artifacts;
  financial review does not replace QA or direct it to rubber-stamp a result.
  If this analyst implements a source fix, obtain a fresh reviewer for sign-off.
- If delegation is unavailable, label financial review as same-agent and disclose
  the limitation. Independent QA requirements remain governed by the triad.

## Select Only Relevant Skills

Read the selected skill before using its workflow. Supporting skills are modules
for the analyst, not a requirement to launch one agent per topic.

| Question | Skill |
|---|---|
| Financial score meaning, anchors, plausibility and claim validation | [financial-score-validation](../financial-score-validation/SKILL.md) |
| Portfolio allocation, performance, diversification, suitability | [investment-portfolio-analysis](../investment-portfolio-analysis/SKILL.md) |
| Investment cost basis, realized gains/losses, withholding, credits and after-tax scenarios | [investment-tax-analysis](../investment-tax-analysis/SKILL.md) |
| Reports, peer comparisons, industry and supply-chain evidence | [company-report-industry-outlook](../company-report-industry-outlook/SKILL.md) |
| Israeli business fundamentals, Buffett's owner earnings, Davidi or FIMI operating improvements and control | [buffett-davidi-analysis](../buffett-davidi-analysis/SKILL.md) |
| Economic cycles, inflation, policy, rates, currencies | [macro-economic-analysis](../macro-economic-analysis/SKILL.md) |
| Pricing power, competition, demand, unit economics | [business-economics-and-competition](../business-economics-and-competition/SKILL.md) |
| Disclosures, earnings, guidance, company and market news | [market-announcements-and-earnings](../market-announcements-and-earnings/SKILL.md) |
| Forecast statements, intrinsic value, market-implied assumptions | [equity-valuation-and-financial-modeling](../equity-valuation-and-financial-modeling/SKILL.md) |
| Source lineage, fiscal periods, currencies, corporate actions | [financial-data-quality](../financial-data-quality/SKILL.md) |
| Equity charts, breakout alerts, technical probabilities and forward price moves | [technical-stock-analysis](../technical-stock-analysis/SKILL.md) |
| Backtests, event studies, forecast accuracy, statistical claims | [quantitative-research-and-model-validation](../quantitative-research-and-model-validation/SKILL.md) |
| Bonds, rate sensitivity, credit and refinancing | [fixed-income-and-credit-analysis](../fixed-income-and-credit-analysis/SKILL.md) |
| Funds, ETFs, costs, overlap and tracking | [fund-and-etf-analysis](../fund-and-etf-analysis/SKILL.md) |
| Combined shocks, leverage, cash needs and liquidity | [portfolio-stress-and-liquidity](../portfolio-stress-and-liquidity/SKILL.md) |
| App buy/sell/short what-if rules | [trade-simulation](../trade-simulation/SKILL.md) |
| Portfolio value reconciliation, returns, benchmarks, ETF and FX attribution | [Portfolio performance](references/portfolio-performance.md) |
| Household budgets, debt, pension drawdown, insurance and estate planning | [Household financial planning](references/household-planning.md) |
| Three-statement forecasts, workbook tie-outs, shared macro scenarios | [Integrated financial models](references/integrated-models.md) |
| Budgets, rolling forecasts, variance reporting and corporate liquidity | [FP&A and treasury](references/fpa-and-treasury.md) |
| Reconciliations, close, financial reporting and control evidence | [Accounting and controls](references/accounting-and-controls.md) |
| Contract pricing, hedging, collateral, distressed-credit recovery | [Derivatives and distressed credit](references/derivatives-and-distressed-credit.md) |
| M&A, buyouts, private funds and other alternative assets | [Private markets and transactions](references/private-markets.md) |

For world events, use the repository's `.agents/skills/world-event-impact/SKILL.md`
when available. For accounts-manager score/report/evaluation changes, read
`.agents/skills/company-outlook-model/SKILL.md`; for portfolio risk or borrowing,
read `.agents/skills/trade-simulation/references/portfolio-risk.md`. Repository
models govern implemented behavior over general research templates. Version
proposed changes instead of silently replacing weights or historical outcomes.
If a referenced skill is unavailable, identify the missing capability and use
verified primary methodology where possible; do not pretend it was loaded.

Read [specialist-domains.md](references/specialist-domains.md) only for sector
accounting, derivatives, market structure, taxes, governance, or behavioral bias.
Use [source-guide.md](references/source-guide.md) when choosing data sources.
See [agent-workflow.md](references/agent-workflow.md) for team relationships.

## Evidence and Analysis Contract

- Verify current financial claims using primary sources. Retain source URL,
  publication timestamp, observation/fiscal period, retrieval time, units,
  currency, and revisions where material. Supplied synthetic fixtures support
  arithmetic and workflow checks, not current-market claims.
- Separate reported facts, management guidance, consensus estimates, analyst
  assumptions, calculations, and forecasts. An unavailable estimate stays
  unavailable. Identify delayed/stale quotes; do not imply live monitoring.
- When asked about deterioration, define what the investor wants to catch.
  Show the company's own operating trend and cash or financing pressure even
  when it leads peers. Report peer rank separately. Give the dates and
  number of months still unknown in an annual estimate. For examples usable
  directly in chat, see [earnings and early warnings](../buffett-davidi-analysis/references/early-warnings.md).
- For an early warning, keep operating margin, cash stress and default
  as separate outcomes. Test quality and growth independently. Trace the
  first public clue through intervening announcements to a specific
  decision and an opposing case. Use the [standalone field guide](../buffett-davidi-analysis/references/deterioration.md).
- Use information available at the stated cutoff. Never leak later filings,
  macro revisions, or realized prices into historical decisions.
- Distinguish business quality, valuation, expected return, and portfolio fit.
  A heuristic score is not a probability, forecast accuracy, or expected return.
  For a numerical financial score, apply financial-score-validation before
  publishing or changing it: validate its meaning and scale separately from
  arithmetic, and explain material actual outputs against raw financial exposure.
- Report meaningful uncertainty and alternative explanations. Scenario sizes
  can be user assumptions; probabilities require a defensible estimation method.
- Identify material interests, incentives, and source conflicts relevant to a
  recommendation. Preserve the evidence and opposing case, record the analyst
  and reviewer or approval owner where applicable, and state the facts or
  thresholds that would change the conclusion. Use a fresh reviewer when a
  material conflict could impair judgment; disclose unresolved review limits.
  [CFA Institute Code and Standards](https://www.cfainstitute.org/standards/professionals/code-ethics-standards)
- Preserve unknowns and scope. Missing prices, FX, cash, dates, or classifications
  must not silently become zero or disappear from combined totals.
- Declare each formula's input domain: signs, units, finite numeric types,
  zero handling, missing-input propagation, and unsupported cases. Zero in one
  field does not justify a computed zero when another required input is unknown.
  Do not invent numeric limits or infer account/instrument eligibility from a
  display label; verify the product's maintained contract.
- Research and simulations do not authorize trades, broker orders, external
  source writes, production data repair, or deployment. Honor authorization
  already granted for the specific task without asking for it again.

## Handoff

Return a concise financial contract and findings:

1. Question, scope, as-of cutoff, instruments, and horizons.
2. Source evidence, facts versus assumptions, and missing coverage.
3. Formula definitions, units, worked examples, and unavailable/error cases.
4. Scenarios, uncertainty, counterarguments, and invalidation conditions.
5. Financial acceptance criteria for development, presentation needs for UX,
   and raw artifacts QA can verify independently.
6. Recommendation, material conflicts and how they were handled, review or
   approval owner, unresolved decisions, and next gate.

For executed ad hoc calculations, retain the input fixture, exact calculation
script or executable formulas, invocation, and results together in an appropriate
task artifact directory. Numeric output alone is incomplete execution evidence;
do not add a permanent application script merely to retain a research check.

Use the user's language, plain explanations, and `dd/mm/yyyy` display dates.
Do not force a score, diagram, valuation, or prediction when the question does
not call for it. Clearly label executed checks, inspected evidence, and untested
live behavior.

## From disclosure to decision

For an operating warning, isolate the dated change in rights, capacity, remaining cost or usable cash. Show the contribution still at risk, the earliest feasible response, a healthy counterexample and the next observation that could refute the diagnosis. Evaluate owner cash and price per existing share separately. A correct accounting direction cannot establish a return.

See [contract evidence, numerical checks and counterexamples](../buffett-davidi-analysis/references/contract-evidence.md).

## Collections and remaining exposure

Ask whether the supposed loss is still unprovided, attributable to the identified payer and earlier than an ordinary warning. Require a competing price, utilization or financing explanation. See [worked examples and counterexamples](../buffett-davidi-analysis/references/collections.md).

## Testing a recovery

Separate temporary relief, a funded operating recovery and a durable benefit to existing owners. Demand a same-season counterexample, an explicit residual shortfall and the first fact that would overturn each explanation.

See [recovery tests and counterexamples](../buffett-davidi-analysis/references/recovery.md).

## What would close an investigation?

Keep the first warning and the later review as separate dated decisions. Identify the original economic impairment, the evidence required to reverse it and the issuer or creditor entitled to the resulting cash. A profit sign reversal can leave the original margin deterioration intact. In four US cases a selected charge reversal restored profit, but only one also cleared the margin test.

See [worked cases on warning reviews, funding and ownership](../buffett-davidi-analysis/references/triage.md).

## Challenge a recovery before changing a warning

Name the activity, the payer, the contract reset and the funding date. Reconcile deterioration already embedded in the eventual comparison year separately from the forecast year. Require evidence that the original shareholder retains the benefit. [Cycle 22 evidence and limitations](../business-economics-and-competition/references/cycle-22-economic-diagnosis.md).
