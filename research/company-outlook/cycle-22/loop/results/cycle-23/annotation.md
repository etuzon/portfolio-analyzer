# The proposed Q4 flag missed most of the damage

**Keep the warnings. Set aside Q4 Replacement Boundary\* v1 as a prediction tool.** The flag was right in 233 of 404 comparisons. Simply using the first nine months’ operating margin was right in 295. The new proposal can show how much profit a company needs in Q4. It offers no demonstrated way to reduce investigations safely.

The asterisk marks the Cycle 23 proposal. [Interactive comparison](timing.html#timingQuestion) · [Replay plan](annotation-plan.md) · [All 618 reviews](annotation.csv) · [Matched results](annotation-summary.csv) · [Overlap with both references](overlap.csv) · [Serious cases](annotation-serious.csv) · [Three company investigations](veto-cases.md)

## Two questions that lead to different answers

- **Original warning** on 12 December of year Y. Will operating margin in the following year fall by more than 0.5 percentage points from the full year Y? Count a serious event when operating income also goes from positive to negative. This is the unchanged primary US deterioration comparison.
- **New timing question** on the same date. Will the full year Y finish more than 0.5 points below the trailing margin through September? This asks how much bad news may affect the unfinished year. It cannot say whether another decline follows.

The proposed note would never change a warning. Its comparison-year result cannot be substituted for Model A prediction accuracy. The 404 cases were already exposed. Later information was used to check that the reported amounts reconciled, so this is a retrospective test even though the formula uses earlier amounts. The two supplier examples used to develop the idea carry no independent weight.

## Matched timing results

All methods used the same 404 Pressure warnings from 237 issuers in 59 linked groups over five origins. The positive label here is a decline **in the unfinished comparison year**. Entries are counts except percentages. The final column reports the descriptive lower endpoint of a two-sided 95% Wilson interval. Repeated observations limit its interpretation.

| Timing method | Flags | True | False | Missed | Correct quiet | Accuracy | Precision | Recall | Specificity | Wilson low |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Q4 Replacement Boundary\* v1 | 62 | 27 | 35 | 136 | 206 | 57.67% | 43.55% | 16.56% | 85.48% | 52.81% |
| **Continue nine-month margin** | 140 | 97 | 43 | 66 | 198 | **73.02%** | 69.29% | 59.51% | 82.16% | 68.49% |
| Repeat prior Q4 exactly, never flag | 0 | 0 | 0 | 163 | 241 | 59.65% | — | 0% | 100% | 54.80% |
| Always flag | 404 | 163 | 241 | 0 | 0 | 40.35% | 40.35% | 100% | 0% | 35.68% |

The proposed method beat nine-month continuation on 31 cases and lost on 93. Both gave the same answer on 280. The gap was −15.35 points. Resampling groups and decision years separately and multiplying their row weights gave a descriptive 95% range from −24.46 to −5.91 points. Omitting any one group left −16.58 to −14.52 points. Omitting any one year left −16.88 to −13.40 points. Only five origin years are available, and common exposures can cross the recorded groups. These are exploratory sensitivity checks, with no allowance for selecting ideas across many research cycles. [Additional scope](sensitivity-plan.md) · [Uncertainty calculations](sensitivity.csv)

| Decision year | Comparable reviews | Q4 Replacement Boundary\* v1 correct | Nine-month margin correct |
|---|---:|---:|---:|
| 2020 | 68 | 38 | 46 |
| 2021 | 72 | 40 | 54 |
| 2022 | 83 | 43 | 62 |
| 2023 | 91 | 52 | 64 |
| 2024 | 90 | 60 | 69 |
| First graded decision for each issuer, then require a comparable warning | 186 | 105 | 133 |

## Where a new indicator could help

Combined made 584 reviews, of which 516 had grades and 382 supported the timing test. Pressure added 34 reviews. Of these, three had no grade and nine graded cases lacked a comparable accounting reconstruction. The remaining 22 included eight genuine subsequent declines, two serious. **The new flag selected none of these 22.** All 62 flags were already Combined alerts. Restricting the test to the 382 common warnings gave 215 correct timing classifications for the proposal and 280 for nine-month continuation. There was no structured customer release series for an additional matched benchmark.

Pressure made 618 reviews in total. The 71 without grades still required work. Of the 547 graded alerts, the 143 unsupported reconstructions include 42 sales-definition changes, 35 September revisions, 29 revisions to the comparison year, 18 earlier annual revisions, 14 missing amounts and five missing reports. Keep them visible. The 404 supported cases represent 73.86% of graded warnings and 65.37% of all reviews.

| Timing flag on original Pressure reviews | Graded | Subsequent real declines | Original false alarms | Serious among declines |
|---|---:|---:|---:|---:|
| Present | 62 | 22 | 40 | 3 |
| Absent | 342 | 142 | 200 | 37 |
| Unavailable | 143 | 51 | 92 | 11 |
| Total | 547 | 215 | 332 | 51 |

If the flag were used to clear warnings, the 40 avoided false alarms would cost 22 true detections, including **Paramount Global, LSB Industries and Westlake**. That would leave 193 detections and 48 of 53 serious events. Likewise, clearing the 140 nine-month flags would sacrifice 48 detections including 14 serious ones. Neither action was taken. Even perfect hindsight about the 163 observed comparison-year drops would have lost [73 detections including 19 serious](findings.md). These three counts refer to three different sets.

## Why the calculation failed

Use consistent monetary units. Let N and n denote current nine-month revenue and operating margin, r and u the prior Q4 residual revenue and margin, and s current Q3 revenue. Margins below are fractions. T is the actual trailing margin through September. F is the projected annual margin if prior Q4 profitability per sales dollar returns on Q3 sales.

```
T = (N × n + r × u) / (N + r)
F = (N × n + s × u) / (N + s)
F − T = N × (s − r) × (u − n) / ((N + s) × (N + r))
Required Q4 operating income = (T − 0.005) × (N + s) − N × n
```

Flag only if F is strictly below T − 0.005. Equality stays unflagged. If Q3 sales equal prior Q4 sales, the calculation can never flag, whatever has happened to selling prices, utilization or costs. The formula changes only the revenue weight of the old Q4 margin. In **135 of 136 missed comparison-year declines**, the realized Q4 margin component was negative. That component can include exceptional charges. It does not by itself measure physical productivity. The simpler benchmark assumes the nine-month margin continues, so the full-year estimate equals n.

The [implementation](annotation.py) reconstructs the written method with exact fractions and checks equality, a value just beyond it and the supplier arithmetic. No generated implementation was executed. A printed-source override in the existing ledger matters for Transcontinental Gas Pipe Line in 2021. The [original filing](https://www.sec.gov/Archives/edgar/data/99250/000009925021000012/tgpl-20210930.htm) shows Q3 revenue of USD 665.885 million, compared with the storage line of USD 41.950 million in the earlier extraction. No outcomes were used to choose a cutoff.

## What happened to a buyer

[Matched investment records](annotation-returns.csv) · [Original price method](../../../money/protocol.md)

For the 62 flags, 49 had original stock and SPY observations. Invest an independent USD 1 per observation from the first regular open after the decision through the last trading close of the next year. Allow 10 basis points per side, including on SPY. Use the existing adjustments once for distributions and splits. There is no tax, leverage, reinvestment across observations, or foreign exchange conversion.

- The 49 stocks averaged **+7.62%** with a median of **−2.52%**. SPY averaged **+15.66%**. Eighteen stocks beat SPY. Paying 50 basis points per side gave +6.76% and +14.74%.
- Staying in zero-return cash would have avoided USD 8.70 of losses across 25 observations and missed USD 12.43 in gains across 24, on USD 49 in separate allocations.
- Mean stock performance relative to SPY was −8.04 points. Its 5,000-draw group and year range was −30.97 to +14.15. The 13 missing original observations would need an average +30.29 points relative to SPY to offset the gap. Including the two separately restored windows gave 51 observations with a gap of −8.25 points and 11 still missing. Those two additional windows shifted the median stock return from −2.52% to +10.12%. The median is especially sensitive here.

A falling annual margin can accompany a rising share price. Outcome availability and accounting comparability were established later. These results cannot establish a trading advantage or a reliable recovery signal.
