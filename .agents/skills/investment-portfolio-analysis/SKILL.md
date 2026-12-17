---
name: investment-portfolio-analysis
description: Analyze personal investment portfolios, asset allocation, diversification, correlations, investment costs and suitability for an individual's goals and time horizon. Use for investment research or implementing portfolio analytics; not broker execution.
---

# Personal Investment Portfolio Analysis

For personal allocation recommendations, first establish goals, horizon, liquidity needs, emergency reserves, debt, loss tolerance and capacity, spending currency, jurisdiction, taxes and existing holdings. When these are unknown, give conditional scenarios and identify the missing facts rather than inventing a suitable allocation. Software analytics can proceed without collecting a personal suitability profile.

Evaluate the whole portfolio, including concentration, overlapping fund exposures, asset classes, currencies, leverage, liquidity, fees and taxes. Distinguish historical measurements, heuristic scores, assumptions and forecasts. Do not present a skill as a professional credential or claim guaranteed returns.

For decision reviews, follow the [portfolio decision review rules](../../../app/workflows/portfolio-decision-review.md). This is also the policy supplied to the model on ordinary dashboard chat turns. It covers issuer sizing across accounts, BDC regular-dividend coverage, changes to the earnings case, and matching currency exposure to spending. Preserve the as-of cutoff and the selected portfolio denominator in follow-ups. A review uses the signed-in user's approved reads. Historical open positions with dated marks are available through the compact positions view of trade history. If the tools lack the required quarterly inputs, ask for a dated issuer excerpt and identify it as user-supplied. A repeatable check is to compare two consecutive undercovered quarters with a case where the second quarter's regular payout is unknown. Only the former establishes persistent undercoverage.

Verify financial guidance, current product facts, costs and tax rules with primary sources. Prefer regulators, official fund documents, exchanges and provider methodology. State the observation period, source, missing coverage and important assumptions alongside analytical conclusions.

For cost basis, realized gains/losses, withholding, tax credits, or after-tax comparisons, apply [investment-tax-analysis](../investment-tax-analysis/SKILL.md). Keep portfolio performance and tax-recognized amounts distinct; jurisdiction-specific rules and missing tax inputs must not be inferred from holdings display values.

For correlation, use percentage returns rather than price levels. Prefer consistently adjusted price histories when available and disclose unadjusted data and native-currency versus investor-currency returns. Never splice raw local prices into an adjusted series. Align identical start/end intervals; do not forward-fill missing prices into zero returns. Deduplicate identical listings across accounts while retaining exchange identity. Require and expose a declared minimum sample; constant series or insufficient overlap produce unavailable results, never zero. Display actual dates and per-pair counts. Pairwise samples can differ and the resulting matrix is not automatically suitable for optimization.

Explain correlation from −1 to +1 as historical linear co-movement. Near zero does not establish independence or safety; correlations can change in a crisis. Asset-return correlations do not reflect the direction or size of a person's long/short exposure. Do not replace a portfolio-risk score with average pairwise correlation.

For performance and risk, separate price return from total return, realized from unrealized results, and time-weighted from money-weighted performance. Account for cash flows and currency conversion explicitly. Avoid annualizing short samples without showing the assumption and uncertainty. Verify financial calculations with independent numerical examples and meaningful missing-data cases.

Use [portfolio performance and reconciliation](../principal-financial-analyst/references/portfolio-performance.md) to calculate returns, reconcile account transfers, or explain benchmark differences. Use [household financial planning](../principal-financial-analyst/references/household-planning.md) when spending, debt or retirement withdrawals drive the decision.

Useful primary references: [SEC investor guidance on allocation and diversification](https://www.investor.gov/introduction-investing/getting-started/asset-allocation), [NIST correlation definition](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/correlat.htm). Check current guidance when giving advice.

## Price the cost of confirmation

Reconcile the same listed claim, exchange calendar and distributions between the initial open and the delayed open through a common exit. Compare the early and delayed legs only on complete pairs. With adjusted returns, avoid adding dividends again. Separately count gains forgone and losses avoided. Independent one-dollar opportunities with overlapping horizons cannot be summed into an investable portfolio.

See [worked cases on warning reviews, funding and ownership](../buffett-davidi-analysis/references/triage.md).

## Test whether the accounting call matters to the trade

Measure both the loss avoided and the gain forgone on identical executable dates. An illustrative perfect-knowledge rotation beat passive by 0.55 percentage points on 555 decisions and trailed by 0.82 without one winner. Separate overlapping windows, delayed decisions and untraceable exits. [Cycle 22 evidence and limitations](../../../research/company-outlook/cycle-22/money/README.md).
