---
name: fixed-income-and-credit-analysis
description: Analyze bond cash flows, price and yield conventions, duration, convexity, credit, covenants, refinancing, and inflation linkage. Use for fixed-income valuation and portfolio rate/credit exposure, including Israeli and foreign bonds.
---

# Fixed Income And Credit Analysis

Resolve instrument, currency, par, quote convention, settlement, coupon schedule,
maturity, seniority, issuer, and embedded options. A ticker or current yield does
not establish cash flows or credit quality.

- Read offering documents and issuer evidence. Retain day count, frequency,
  business-day rules, amortization, indexation, options, covenants, and collateral.
- Separate clean price, accrued interest, and dirty settlement amount. Prices may
  be percent-of-par or normalized currency values; normalize exactly once.
- Distinguish coupon, current yield, YTM, yield to call/worst, and realized return.
  State compounding, reinvestment, default, settlement, and option assumptions;
  quoted yield is not a guaranteed holding-period return.
- Separate risk-free curve, spread, liquidity, and FX. Do not apply spread twice
  when it is already part of an all-in yield shock.
- For small parallel yield changes, consistently use modified duration/convexity:
  `delta_price/price ≈ -Dmod*delta_yield + 0.5*C*delta_yield^2`, yields in decimals.
  Reprice for large/nonparallel changes or use appropriate effective/key-rate
  models for embedded options. Label approximations and inputs.
- Inflation-linked bonds require base index, lag, linkage rules, and nominal/real
  distinctions. Floaters need reset/reference-rate terms and retain spread risk.
- Evaluate liquidity, coverage, leverage, maturities, covenant headroom,
  refinancing, seniority, and recovery. Ratings are dated opinions, not default
  probabilities or replacements for issuer analysis.
- Separate default probability, loss given default, exposure, and horizon for
  credit-loss estimates. Do not convert heuristic scores or spreads to calibrated
  default probabilities without a justified model.

- For refinancing, bridge opening principal through repurchases, new
  proceeds, fees, hedge purchases and remaining maturity. Separate coupon,
  yield and dilution. Check whether customer payment support and undrawn
  facilities survive a volume shock. See [SolarEdge and Tadir-Gan](../buffett-davidi-analysis/references/deterioration.md).

Return cash-flow/quote assumptions, valuation/sensitivities, credit evidence,
liquidity/refinancing risks, and missing terms. Use `$financial-data-quality` for
normalization and `$portfolio-stress-and-liquidity` for combined exposures.
Use the [distressed-credit recovery workflow](../principal-financial-analyst/references/derivatives-and-distressed-credit.md#distressed-credit-recovery) when legal priority and distributable value drive returns.

## Stress drawable liquidity

Bridge facility limit to the contractual borrowing base and then to usable cash after reserves, draws, letters of credit and operating minima. Stress lost sales together with ineligible collateral through each payment and test date. Record first public warning, waiver expiry, petition, confirmation and audit dates separately. A later filing code alone cannot date distress.

See [contract evidence, numerical checks and counterexamples](../buffett-davidi-analysis/references/contract-evidence.md).

## Collections and remaining exposure

Reconcile the stated line to actual cash availability through collateral, reserves, payroll timing and cure rights. Read the triggering instrument before interpreting an acceleration or receivership filing. See [worked examples and counterexamples](../buffett-davidi-analysis/references/collections.md).

## Testing a recovery

At each waiver expiry recalculate actual borrowing availability, unrestricted cash and the contractual minimum. Show the effect of acceleration on management’s projected runway. Include any waived breaches and the cost of the waiver.

See [recovery tests and counterexamples](../buffett-davidi-analysis/references/recovery.md).

## Drawability through the stress

Use the lower applicable facility and borrowing-base limit, deduct drawings and reserved amounts, test covenants and collateral after the shock and confirm amendments through the cutoff. Quest had $25m committed but a $21.844m borrowing base. With $5.395m drawn and $0.870m cash, at most $17.319m was available before further restrictions. A funding date needs timed receipts and obligations.

See [worked cases on warning reviews, funding and ownership](../buffett-davidi-analysis/references/triage.md).

## Drawability and customer settlement

A ceiling is an upper bound. TSS disclosed only $77,000 of eligible borrowing against a $1.5m limit. Separate invoice transfers from debtor settlement. Model usable cash on each due date and verify covenant definitions, expiry and recourse before counting an alternative. [Cycle 22 evidence and limitations](../../../research/company-outlook/cycle-22/finance/README.md).
