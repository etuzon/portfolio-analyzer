---
name: monthly-portfolio-review
description: Review avoidable investment decisions each month over the last 1, 6, 12 and 24 completed calendar months. Use for retrospective portfolio reviews and identifying recurring decision patterns.
---

# Monthly portfolio review

On the configured workstation the user timer `accounts-manager-monthly-review.timer` starts `scripts/run_review.py` on the first of each month at 09:00 Asia/Jerusalem. The user authorized read-only access to the local portfolio and price databases for these runs. That authorization is specific to this workstation's scheduled review. The collector provides scoped investment evidence to the local Codex workflow. Each completed report and its evidence are written privately under `.runtime/monthly-portfolio-reviews/YYYY-MM/` for the month that ended. Running the service again reuses the completed report.

Use the portfolio sources authorized for the run. State the account scope, reporting currency, and the last day of the previous calendar month in the user's reporting timezone. End all four windows on that date. Start each on the first day of its earliest included month. Report the requested dates and the actual coverage for each window in `dd/mm/yyyy`. An import date establishes when a position was recorded. Distinguish it from account inception or a purchase date.

## Reconstruct performance

Include positions sold during the window alongside those still held. Use an opening valuation immediately before the window and a closing valuation at its end, with observation dates for prior trading-day marks. Reconcile opening value, contributions, withdrawals, investment results, and closing value. Match both legs of transfers within the selected accounts. Use dated FX for valuations and flows, and account for distributions, fees, financing and taxes where recorded. Follow the [portfolio performance reference](../principal-financial-analyst/references/portfolio-performance.md) for return methods and benchmark selection. Label material gaps and any unexplained difference. If only some accounts, positions or dates reconcile, present that evidence with its own denominator and interval. Leave the full-period return unknown.

## Evaluate decisions

Apply the [portfolio decision review rules](../../../app/workflows/portfolio-decision-review.md) to the positions, disclosures and spending plans known on each decision date. Include a decision to keep a holding when documented. An unchanged balance alone provides no evidence that the user saw or ignored a warning. Record the publication date of material disclosures and distinguish contemporary statements of intent from later recollections.

Call an error avoidable when contemporaneous evidence shows an execution mistake or a conflict with an established objective, limit or constraint, and a feasible alternative was available then. For each finding, identify the dated action, the evidence the user could have acted on, the alternative and its trade-offs, and a practical check to use next time. Where the user's objective or evidence is missing, describe the decision conditionally and identify what would resolve it. A profitable trade can still breach a limit. A loss can follow a decision that met the user's objectives.

For a recorded bond sale, check the trade confirmation and the bond's maturity and call terms before treating the exit as discretionary. A redemption at par can appear as a sale in the ledger. Describe continued holding as an alternative only when the investor could have kept the bond.

When quantifying an alternative, use the same starting capital, dates, currency and external flows. Match income, costs and tax treatment where supported. Explain any difference in risk or liquidity. Report observed gains or losses separately from hypothetical opportunity cost. Choose the alternative using the options and objectives available at the time. A favorable outcome from a hindsight-selected alternative is insufficient evidence of an error.

## Report once per decision

Give a compact summary for all four windows, then discuss the most material supported decisions. Identify each by date, account scope, instrument and action. Cross-reference that decision in every applicable window and count it once across the review. Overlapping windows and successive monthly reports can describe the same decision. Call a pattern recurring only when distinct documented choices exhibit it. Identify those choices and any counterexamples. If no avoidable decision can be substantiated, say which checks passed and which lacked evidence.
