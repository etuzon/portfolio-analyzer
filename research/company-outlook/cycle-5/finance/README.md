# Does requiring cash support improve the annual forecast?

12/12/2026 · F-011 cycle 5 · Independent financial review

**Keep v6 and the current validation thresholds.** On 297 final results the proposed filter matched just one more than repeating the current direction. It missed seven more than v6 and 23 more than calling every result neutral. A lower number of severe errors came with many fewer directional predictions. No alternative passed the requirements for a change.

The [financial questions](diagnostic.md) and [dependence check](dependence.md) were recorded before opening the new outcomes. Using decimal arithmetic, I checked all 833 forecasts against dated annual facts, selected peer order within each recorded pool, seven v6 components, all four primary calls, the opposing-v6 diagnostic and 591 observed outcomes. The calculation uses the [independent decimal functions from cycle 2](../../cycle-2/finance_check.py). It reads the same SEC extracts as the study. The [filing audit](filings.md) gives additional evidence from original documents. These are historical research comparisons. The separate prospective ledgers remain open.

## Why fewer reversals require context

| Model | Early hits / 294 | Final hits / 297 | Final positive or negative calls | Correct directional calls | Opposite predictions |
|---|---:|---:|---:|---:|---:|
| v6 | 136 | 123 | 185 | 72 | 25 |
| Cash-filtered repetition | 146 | 116 | 104 | 34 | 13 |
| Repetition | 137 | 115 | 139 | 50 | 15 |
| Always neutral | 149 | 139 | 0 | 0 | 0 |

An opposite prediction is a positive call on a negative outcome or the reverse. The [final results](../final-metrics.csv) include 158 directional outcomes. The filter correctly identified 16 of 76 positives and 18 of 82 negatives. v6 identified 37 and 35. The filter improved neutral hits from 51 to 82, losing 38 correct directional calls. Opposite predictions as a share of directional calls were 13/104 (12.50%) and 25/185 (13.51%) respectively. The calls differ across methods, so this descriptive comparison cannot attribute the difference to cash confirmation. Balanced accuracy fell from 42.69% to 34.00% and macro F1 from 41.53% to 33.76%.

v6 measures current relative strength. A 50 indicates parity when all inputs match. Values near 0 or 100 can result from capped components across several factors. A 77.8 score does not imply a 77.8% chance of positive performance. The forecast concerns next year's sales growth and net margin versus the original peers. It supplies no stock-return, solvency or valuation estimate.

## What did the cash check itself contribute?

Each conflict changes a directional call to neutral. A win means that only the cash-filtered call matched, a loss means that only repetition matched. A third possibility is that the original direction was opposite and neither call matched. [Details](diagnosis.csv) · [Individual calls](calls.csv)

| Conflict | Calls | Grades | Wins | Losses | Neither | Ungraded |
|---|---:|---:|---:|---:|---:|---:|
| Early, all | 74 | 49 | 27 | 18 | 4 | 25 |
| Final, all | 51 | 35 | 17 | 16 | 2 | 16 |
| Final, originally positive | 27 | 20 | 10 | 9 | 1 | 7 |
| Final, originally negative | 24 | 15 | 7 | 7 | 1 | 9 |
| Final, already evident in operating cash | 32 | 20 | 10 | 8 | 2 | 12 |
| Final, only after capital spending | 19 | 15 | 7 | 8 | 0 | 4 |

The last two rows are a separate split of the same 51 cases. A capital program can suppress current cash while a business expands. Conversely, delaying capital spending can temporarily support cash. The [Life Time comparison](filings.md#how-capital-spending-changed-the-life-time-prediction) illustrates both a definition problem and an extreme difference in peer size. A simpler alternative would have neutralized a repetition only if v6 pointed in the exact opposite direction. It applied once early, costing one hit, and never in the final sample.

## How independent were the observations?

The [paired resampling](shared-groups.csv) links all graded comparisons sharing an issuer, directly or indirectly, across years and roles. The early 294 grades used 200 CIKs in 48 groups. The 297 final grades used 223 CIKs in 52 groups. The largest final group accounts for 35/297 observations.

| Cash filter relative to | Final change in accuracy | 95% interval with linked groups | Range omitting one group |
|---|---:|---:|---:|
| v6 | −2.36 points | −10.00 to +4.53 | −3.44 to −1.36 |
| Repetition | +0.34 points | −2.98 to +3.74 | −0.34 to +1.02 |

Neither interval establishes improvement. Omitting any one group still leaves v6 ahead. Dependence can remain across CIKs through common control or shared business conditions. The [post hoc ownership review](affiliates-impact.csv) found two related pairs in the final forecasts. Even after excluding any case involving their four CIKs in any year, v6 led by eight hits in 275 grades.

## Why coverage remains low

| Stage | Early | Final |
|---|---:|---:|
| Baseline attempts | 25,515 | 18,922 |
| Passed source and sales rules | 16,021 | 12,363 |
| No missing v6 metrics | 1,804 | 1,481 |
| Eligible with enough peers | 444 | 389 |
| Observed whole group | 294 | 297 |

In the [coverage analysis](coverage.csv), the final 12,363 with supported sales included 7,614 lacking profit growth, 7,273 lacking the debt ratio and 2,234 lacking free cash flow margin. These counts overlap. Only one metric was missing in 2,650, 2,345 and 369 cases respectively for those three inputs. Completing a metric would still require comparable, eligible peers. Among the 2,234 cash gaps, 1,923 had operating cash but no supported outlay. Among the debt gaps, 940 had only a noncurrent amount and 294 only a current one. No missing amount was set to zero.

The [fixed-peer sensitivity](sensitivity.csv) replaces one input definition at a time across all members with aligned evidence. Among 389 final predictions, 176 used at least one firm with differing direct and combined debt amounts. Switching to available nonnegative current and noncurrent pairs changed 29 scores and two v6 directions. Of 32 groups with differing capital spending tags, four scores changed and no directions changed. [The filings](filings.md) show why issue costs, classification of short-term debt, cash acquisitions and capital spending need distinct treatment. A [separate example on known cycle 4 data](capital.md) shows that changing a single peer's spending definition can reverse the cash signal.

## Prospective and quarterly checks

[Both annual ledgers](forward.md) retained their original inputs and forecasts. The cash filter changed 19 of 95 and 10 of 50 repetition calls. All 145 results remain pending. [Three prior software forecasts](../../cycle-4/events/forward/README.md) also remain pending. The [semiconductor check](guidance.md) reproduced the results of 48 historical quarterly comparisons. The adjustment improved average error but missed the requirement to improve each company. None of these checks adds annual validation credit.

## Reproduction

Run from the repository root after the annual and quarterly outputs exist. No network is required. The scripts validate existing tables without overwriting them. To verify the retained original HTML files in the local research archive, append `--sources` to each of the last three finance commands.

```bash
finance=research/company-outlook/cycle-5/finance
./.venv/bin/python -B "$finance/opportunity.py"
./.venv/bin/python -B "$finance/recording.py"
./.venv/bin/python -B "$finance/coverage.py"
./.venv/bin/python -B "$finance/review.py"
./.venv/bin/python -B "$finance/guidance.py"
./.venv/bin/python -B "$finance/capital.py"
./.venv/bin/python -B "$finance/forward.py"
./.venv/bin/python -B "$finance/filings.py"
./.venv/bin/python -B research/company-outlook/cycle-4/finance/upcoming.py
```

The 2,940 simulated cases checked arithmetic and boundaries. The cash rule changed 192 synthetic directions. No simulation contributes a grade. In the actual annual data, INC Research reported identical income of 112.630 under two starts one day apart in accession `0001610950-17-000005`. The independent reconstruction selected 01/01/2016 to match sales. The only difference was the duplicate period boundary. No published value was changed.
