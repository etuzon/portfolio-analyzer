# Does a strong first quarter carry into September?

**There is a reason to test recent filings again.** Repeating the first quarter’s relative direction matched 72 of 125 third-quarter results, compared with 55 for repeating the previous September. The gain disappeared in the latest year. No single industry had 30 observations. This evidence falls short of the [requirements set before looking at third quarters](protocol.md).

## What we measured

The starting point was 2,124 June forecasts in odd years from 2013 to 2025 from [cycles 2](../../cycle-2/README.md), [3](../../cycle-3/README.md), [4](../../cycle-4/README.md) and [5](../../cycle-5/README.md). Their annual outcomes were known. We chose this **separate** test after seeing that cycle 6's annual sample was small. We kept those historical peer groups and did not require their annual forecasts to have received a grade. There was no overlap between September filings used as predictors and September filings evaluated as outcomes. The [interim estimates](predictions.csv) were sealed before any target third quarters were extracted. An annual result can incorporate a third quarter, so these are different measurements on familiar businesses.

Take the original standalone January–March sales and net income filed by 30 June. Compare year-over-year sales growth and net margin with the original peer medians. Both gaps must exceed 1 and 0.5 percentage points, respectively, for positive. Both below −1 and −0.5 mean negative. Otherwise the result is neutral. Predict that same category for July–September and use the first original third-quarter filing by 31 December. The seasonal benchmark repeats the prior July–September comparison. All methods keep the same firms, years and outcome. The two annual forecasts serve as references across horizons. The app does not predict third quarters.

[The 2,124 attempts](attempts.csv) include missing evidence. Both original 10-Qs and the annual group had to qualify before the call. Exact 31 December fiscal ends alone ruled out 832 cases after the reserved-issuer screen. We retained 346 forecasts and graded **290** across both periods. The missing 16 final results reflected a missing eligible filing for four targets and 12 peers. A missing exact date or filing in these archives does not establish a missed legal deadline. [Original SEC sources](sources.csv) · [Early results](early-grades.csv) · [Final results](final-grades.csv)

| Reference for September | Early hits / 165 | Final hits / 125 | Final accuracy | Balanced accuracy | Macro F1 | Reversals |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First quarter | 92 | 72 | 57.60% | 57.50% | 57.50% | 5 |
| Previous September | 77 | 55 | 44.00% | 41.09% | 41.40% | 9 |
| Always neutral | 83 | 56 | 44.80% | 33.33% | 20.63% | 0 |
| Annual persistence | 84 | 54 | 43.20% | 39.56% | 39.56% | 10 |
| Annual v6 | 73 | 53 | 42.40% | 44.02% | 42.60% | 13 |

The first-quarter signal recognized 17 of 31 positives, 32 of 56 neutrals and 23 of 38 negatives. It corrected 37 errors relative to the seasonal reference and lost 20 hits. The advantage of **13.60 points** had a 95% interval from +0.81 to +25.62 points when resampling whole issuers. Resampling industries gave −1.84 to +24.71 and resampling years gave −16.67 to +23.40. Linking all forecasts that share any company across years left 28 groups, with an interval of 0.00 to +24.63. Only three years contributed. Even assigning all eight unresolved disagreements against the first-quarter signal leaves a gain of 6.38 points on all 141 calls, but that bound only covers these cases. [Class errors and intervals](final-metrics.csv) · [Linked-group checks](diagnostics.csv)

| Forecast year | First quarter | Previous September | Annual v6 | Cases |
| --- | ---: | ---: | ---: | ---: |
| 2021 | 24 | 13 | 13 | 47 |
| 2023 | 39 | 30 | 30 | 60 |
| 2025 | 9 | 12 | 10 | 18 |

The weakest year was smaller than the 30-case regression threshold. The largest industry had just 24 cases. [Results by year and industry](final-groups.csv) · [Predeclared decision](final-limits.csv)

## How much of the annual comparison was already known?

A full-year result includes the first quarter. As an **exploratory check after grading**, we took those same interim predictions and compared them against previously studied annual outcomes. We then removed January–March from both years’ sales and from current-year net income for every member. We recomputed growth, margin and peer medians using those residual amounts and compared with the original first-quarter signal.

Of the 141 final forecasts, 40 lacked a previously graded annual result. Nine more had unavailable or incompatible amounts and seven failed the starting-year or recast check. The remaining 85 include all original peers regardless of Q3 availability. We required aligned calendar dates, common supported sales tags, positive residual sales, identical NetIncomeLoss definitions by tag, no observed conflicting first-quarter amount in the annual extract and reproduction of the earlier annual direction. Across both periods, [only 63 of the 164 annual company filings](../finance/README.md#interim-evidence) included a first-quarter sales amount to cross-check. Only 62 included first-quarter income. Matching tags cannot rule out changes in consolidation or discontinued operations.

| Same 85 groups | Repeat Q1 | Previous September | Repeat annual | Neutral | Annual v6 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Known annual result | 50 | 44 | 41 | 34 | 34 |
| Calculated April–December result | 43 | 41 | 40 | 39 | 35 |

Against annual persistence the apparent nine-hit advantage fell to three. Relative to v6 it fell from 16 to eight. Resampling shared-company groups put the latter difference on April–December results between −8.43 and +24.73 percentage points. The calculation changes the target. It cannot isolate a causal effect. April–June had already elapsed on the forecast date, and July–September contributes to both this residual and the first experiment. These comparisons add **zero** new annual grades. [Raw amounts](transfer-inputs.csv) · [Exclusions and directions](transfer.csv) · [Both periods](transfer-summary.csv) · [Exact calculation](transfer.py)

## Reproduce

From the repository root run the following. Replace `replay` with `archives` to also check the public SEC archives under `.runtime/`. The stored extracts are sufficient for the default replay. The [annual report](../README.md) explains the other studies.

```bash
folder=research/company-outlook/cycle-6/interim
./.venv/bin/python -B "$folder/study.py" replay
./.venv/bin/python -B "$folder/transfer.py"
./.venv/bin/python -B "$folder/diagnostics.py"
```
