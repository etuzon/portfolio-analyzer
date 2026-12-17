# Independent financial review

12/12/2026 · F-011, cycle 4 · Research only

**Keep the existing v6 method unchanged.** Matching peers by net margin reduced exact matches in both periods. It also increased opposite-direction mistakes in the final test from 29 to 30. Neither method has demonstrated the accuracy required for a validated forecast. The score compares recent financial performance with selected peers. A value of 86.7 does not imply an 86.7% chance of outperforming.

## What the peer change actually did

I specified [these diagnostics](diagnostic.md) before the historical predictions were sealed. The [protocol](../protocol.md) keeps the original size group fixed for all outcomes. Both scores use the same seven components, weight out of 45, clipping and cutoffs. The neutral anchor is 50. Scores below 35 predict negative, and scores of 65 or more predict positive. An actual positive requires both sales growth and net margin to beat the original peer medians by more than 1 and 0.5 percentage points respectively. The opposite gaps give negative. All other eligible outcomes are neutral. The method predicts relative operating results over the next annual statement, with no claim about security prices.

| Historical comparison | Graded | Size hits | Margin hits | Always neutral | Repeat prior result |
|---|---:|---:|---:|---:|---:|
| Early 2012–19 | 271 | 139 | 134 | 122 | 159 |
| Final 2021–25 | 347 | 149 | 144 | 167 | 163 |
| Final with at least four eligible peers | 168 | 82 | 77 | 73 | 80 |
| Final where membership changed | 157 | 73 | 68 | 69 | 72 |
| Final where direction changed | 59 | 26 | 21 | 29 | 25 |
| Final without prior-cycle baseline exposure in the reference group | 66 | 28 | 30 | 32 | 35 |

The final subsets overlap. Of the 59 changed calls, 21 corrected misses, 26 lost hits and 12 stayed wrong. The final accuracy difference was −1.44 percentage points, with a paired issuer 95% bootstrap interval from −5.46 to +2.56. Balanced accuracy fell from 43.74% to 41.21% and macro F1 from 0.426 to 0.407. Always neutral reflects the most common outcome and has just 33.33% balanced accuracy. Repeating the prior relative result has 45.85% balanced accuracy. [Performance by class](../final-metrics.csv) and [all decision checks](../final-limits.csv) show why there is no case for adoption.

- **Comparability.** Across the 157 changed peer sets, mean absolute net-margin distance fell from 16.77 to 8.04 percentage points. Mean absolute log sales distance rose from 0.68 to 1.41. On the 59 changed calls, the largest absolute change in component contribution came from earnings growth, averaging 10.23 points on the 100-point scale. Margin itself moved 4.96 points on average. Similar current margins can coincide with very different earnings trajectories. [Restaurant Brands](economic.md) illustrates this mechanism and how two issuers can represent the same economic result.
- **Room to choose.** The other 179 final grades had at most three eligible peers. The alternative could only reorder them. For the 168 cases offering a choice, I enumerated all 13,960 eligible triples. Giving each target one vote using its fraction of correct triples, a uniform random choice would yield 72.90 expected hits, against 82 for size and 77 for margin. The early equivalent was 62.64 expected hits across 118 targets and 4,341 triples, against 63 and 58. These are descriptive controls. They create no additional observations.
- **Missing outcomes.** Of 449 final forecasts, 236 allowed a choice, 216 changed membership and 77 changed direction. Of the 102 missing grades, only 18 differed in direction. Even assigning every such disagreement to margin yields a gain of just (18 − 5) / 449 = 2.90 percentage points across all final forecasts, below the required 3 points. Assigning all against it gives −5.12 points. The [coverage table](../coverage.csv) shows substantial losses where a peer was missing. Attrition among firms absent from the 2026 roster was particularly high.
- **Prior exposure.** No graded reference outcome accession matched a prior-cycle outcome in the retained annual archives checked here. The same report can already have appeared as a later baseline. Restricting the entire reference group to outcome accessions absent from cycles 2 and 3 baseline attempts gives the 66 final cases above. The gain interval there is −5.63 to +11.27 points. Excluding this cycle's baselines too leaves just seven final cases and five early ones. Repeated issuers, shared peers, related entities and shared business cycles limit effective sample size. A single clustering choice cannot remove all four sources of dependence.

[Per-call diagnostics](peer-details.csv) include ungraded forecasts with empty outcomes. [Summary](peer-summary.csv) uses graded forecasts only. Each gap averages the absolute differences between the target and its selected peers, then averages across cases. Contributions can offset. Changes in contribution use the component points after rounding to tenths and before rounding the final score.

## Evidence quality and coverage

The stricter sales check retained 355 of 388 early and 449 of 496 final legacy forecasts. It changed the size peers on 36 and 33 retained calls respectively. Exclusion and peer replacement change the comparison population. Requiring the same unique positive amount supported by a common sales tag in both years of each filing reduces ambiguity but can reject legitimate businesses. It cannot rule out differences in accounting policy, acquisitions or reclassifications across years. [Three unsupported legacy sales cases](economic.md) show why investment and other income cannot establish sales. [Ten original forward filings](filings.md) also show why multiple reported sales amounts need financial interpretation. The one verified sales correction moved one score by 0.3 and no directions. These checks leave both annual prospective panels unchanged.

## Earnings announcements

I reconciled the 48 historical next-quarter forecasts with the original periodic filing facts. For the three latest settled examples I also checked the six linked original earnings exhibits in [this table](guidance-examples.csv). On the 24 final cases, dividing the guided midpoint by the median of the last four midpoint-to-actual ratios settled **before** the announcement reduced mean absolute percentage error from 1.361% to 0.554%. All three issuers improved against the midpoint. For [Adobe’s 10/12/2025 guide](https://www.sec.gov/Archives/edgar/data/796343/000079634325000135/adbeex991q425.htm), USD 6,275 million divided by 0.986135 gives 6,363.23 million versus [6,398 million reported on 12/03/2026](https://www.sec.gov/Archives/edgar/data/796343/000079634326000048/adbeex991q126.htm).

Repeating the recent year-over-year growth rate gave 0.706% error overall and beat the adjusted figure at DocuSign, 0.740% versus 0.878%. Always up was correct on all 24. The adjustment passes its narrow historical error test. Three selected growing subscription companies give little information about downturns, acquisitions, changes in guidance behavior or annual peer-relative results.

I checked the [separate quarterly ledger](../events/forward/forecasts.csv) recorded on 12/12/2026 at 20:14:41 UTC against the [18 public exhibits](../events/forward/inputs/exhibits.csv), four strictly lagged errors per issuer and filed sales. The three adjusted estimates in USD millions all exceed their issuer ranges and remain pending.

| Source | Quarter | Midpoint | Adjusted | Growth persistence |
|---|---|---:|---:|---:|
| [Adobe, 09/12/2026](https://www.sec.gov/Archives/edgar/data/796343/000079634326000177/adbeex991q426.htm) | Fiscal Q1 2027 | 7,325 | 7,453.20 | 7,092.13 |
| [DocuSign, 03/12/2026](https://www.sec.gov/Archives/edgar/data/1261333/000126133326000108/q327ex-991er.htm) | Ends 31/01/2027 | 911 | 921.02 | 917.19 |
| [Zoom, 23/11/2026](https://www.sec.gov/Archives/edgar/data/1585521/000158552126000170/zm-20261031ex991.htm) | Ends 31/01/2027 | 1,295.5 | 1,311.86 | 1,308.64 |

Adobe's 14-week quarter already includes management's estimated USD 520 million extra week. Adding it again would double count it. Last year's shorter quarter limits the seasonal comparison. Adobe's latest annual filing was pending at recording. The [DocuSign 10-Q](https://www.sec.gov/Archives/edgar/data/1261333/000126133326000112/docu-20261031.htm) and [Zoom 10-Q](https://www.sec.gov/Archives/edgar/data/1585521/000158552126000173/zm-20261031.htm) corroborate reported sales. No quarterly observation receives annual validation credit.

## Reproduction and limits

From the repository root, run with assertions enabled.

```bash
for file in review economic filings guidance upcoming; do
    ./.venv/bin/python -B "research/company-outlook/cycle-4/finance/${file}.py" || exit 1
done
```

These scripts independently reconstruct the forecast pools, scores, direction changes, grades, paired comparisons and key decision limits from the retained inputs. They verify the main historical manifests and run separate checks on the quarterly files. They use decimal arithmetic and selected helpers from the [cycle 2 finance audit](../../cycle-2/finance_check.py), with no application or cycle 4 forecasting imports. The 1,890 distinct simulated cases verify arithmetic and selection only. The 1,074 changed synthetic calls carry no accuracy weight.

I reviewed the linked public filings and professional sources on 12/12/2026. The executable checks use the dated public extracts and manual filing readings above. I did not independently recreate the entire SEC roster or inspect the original statement for every archived fact. [Research on peer selection and statement overlap](diagnostic.md) motivated the comparison but does not establish that these peers are economically interchangeable. None of the calculations here changes a frozen record, validates a trading recommendation or authorizes a release.
