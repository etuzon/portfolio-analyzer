---
name: quantitative-research-and-model-validation
description: Design and audit investment backtests, event studies, factor analysis, and forecast validation with chronological data and explicit uncertainty. Use for financial performance or predictive claims, not as a substitute for software regression tests.
---

# Quantitative Research And Model Validation

For financial score design or review, also use
[financial-score-validation](../financial-score-validation/SKILL.md). Separate
dimensional quantities and declared heuristics from empirically calibrated
ratings. Count synthetic simulations, software checks and independent economic
observations separately; none can silently substitute for another.

Declare the question, target, horizon, information set, universe, benchmark,
metric, and inclusion/exclusion rules before measuring success.

- Separate implementation checks from evidence of prediction or investment
  performance. Passing software tests proves neither.
- Use publication cutoffs, macro vintages, dated constituents, delisted securities
  where relevant, and consistent corporate actions. Disclose coverage gaps instead
  of claiming a bias-free backtest.
- Separate calibration, chronological holdout/walk-forward, and prospective
  forecasts. Freeze models/predictions before outcomes. Do not select horizons,
  labels, thresholds, or exclusions after seeing successes.
- Avoid overlapping train/test information. Count independent economic units,
  not repeated saves or correlated views of the same company/event. Use time/group
  aware uncertainty methods as relevant and disclose dependence limitations.
- Specify simple/log, price/total, native/investor-currency, benchmark, cash-flow,
  and timing conventions. Include fees, spreads, turnover, financing, and instrument
  availability assumptions for executable-strategy claims.
- Separate correlation, factor exposure, predictive association, and causality.
  Event studies need event/estimation windows, expected-return model, and confounder
  assessment. Post-news movement alone is not causal proof.
- For classification show class frequencies, confusion counts, coverage, baseline,
  and uncertainty. Evaluate probability calibration and proper scores where used;
  evidence confidence differs from outcome probability.
- Test target alignment before model selection. On rows with both labels,
  count genuine adverse outcomes a perfect classifier of the proxy would
  still miss. When comparing warning rules, report additional false alarms
  per miss saved and uncertainty on both rates. Avoid assigning an
  unrequested cost ratio. For a partly observed year evaluate the unknown
  residual separately. Show the fallback's share and matched results with
  and without it. When even perfect missing grades could change a decision,
  preserve that uncertainty.
- For continuous forecasts report suitable errors and benchmark comparisons. Do
  not compute percentage errors blindly around zero.
- Record material variants, missing/ungraded results, and selection rules.
  Inconclusive stays ungraded instead of becoming a success/failure or silently
  excluded observation.
- Version changes and evaluate on untouched evidence. Do not promise an accuracy
  target or tune until an arbitrary pass percentage appears.

- Count warnings gained and lost in each outcome class against both the
  latest quarter and last annual result on identical support. Equal recall
  can conceal different missed companies. Report review burden, severe misses,
  issuance, loss to follow-up and uncertainty by connected issuers and time.
  Retire a test sample once opened. Audit algebraically duplicate flags before
  testing combinations. See [worked comparisons](../buffett-davidi-analysis/references/deterioration.md).

Return protocol, lineage, frozen configuration, subgroup/horizon results,
uncertainty, exclusions, and precise claim boundaries. For accounts-manager use
its versioned outcome contract and validation gate; do not claim stock-return
prediction from a model tested only on future accounting comparisons.

## Challenge apparently accurate rules

Compare the prediction vector with simpler calendar, industry and constant rules on identical records. Check within-year dispersion. Remove each origin and economic group in turn. Report newly found and lost severe cases alongside paired changes in alarms. An 8/9 cancellation screen was identical to a single-year flag. A definition discovered after grading requires a new test.

See [contract evidence, numerical checks and counterexamples](../buffett-davidi-analysis/references/contract-evidence.md).

## Collections and remaining exposure

Check both warned and unwarned risk on identical disclosure support after baseline silence. Remove shared economic clusters as well as issuers. An exposed calendar pattern can vanish outside a few recurring names. See [worked examples and counterexamples](../buffett-davidi-analysis/references/collections.md).

## Testing a recovery

For every warning withdrawn, count both avoided false alarms and lost true detections, including severe cases individually. Report the same paired denominator beside subgroup results. Bound missing disagreements and remove whole issuers, economic groups and periods in sensitivity tests. Look for identical decisions hidden under different rules. A three-quarter median below a common threshold duplicates two votes out of three on complete data.

See [recovery tests and counterexamples](../buffett-davidi-analysis/references/recovery.md).

## Conditional follow-up and risk sets

Keep the originally issued decision, the paired graded subset, the later action and the first time it was possible. A first-quarter review cannot earn the original lead. In the US, 194 apparent recoveries included 180 graded cases. Withdrawing those traded 143 avoided false alarms for 37 lost detections including five serious. When diagnoses select opposite outcomes, matched differences cannot estimate predictive accuracy.

See [worked cases on warning reviews, funding and ownership](../buffett-davidi-analysis/references/triage.md).

## Effective comparisons

Count the cases in which a new input can actually change the decision. A cash receipts test changed four of 141 matched outcomes and lost its apparent advantage when each issuer was retained once. Keep the original abstentions and a separate source-recovery sensitivity. [Cycle 22 evidence and limitations](references/cycle-22.md).

## Keep later comparison-year facts out of the initial decision

A weak comparison year can precede another decline. Among 163 exposed US Pressure alerts where the completed year later fell more than half a margin point below the September trailing year, 73 deteriorated again, including 19 serious transitions. The annual filing followed the decision by a median 77 days. Earlier earnings announcements require their own timestamps. Retain every warning and flag unavailable reconstructions separately. [Cycle 23 diagnostic and first-issuer checks](../../../research/company-outlook/cycle-22/loop/results/cycle-23/findings.md).

For a timing indicator, compare the same unfinished-year outcome against simple continuation and count separately which original alerts could change. Carrying the prior Q4 margin at Q3 sales changed only its revenue weight. It got 233/404 timing labels right versus 295/404 using nine-month margin and selected none of the 22 comparable extra Pressure reviews. Clearing its 62 flags would lose 22 genuine annual detections including three serious cases. Reject this use. [Paired results and exposure limits](../../../research/company-outlook/cycle-22/loop/results/cycle-23/annotation.md) · [Property gain, plant maintenance and impairment examples](../../../research/company-outlook/cycle-22/loop/results/cycle-23/veto-cases.md).
