# Independent financial review of the quarterly experiments

13/12/2026 · [Financial plan](plan.md) · [Locked protocol](../protocol.md) · [Guidance](guidance.md) · [Statement reconciliation](statements.md)

**Retain annual v6 and keep these quarterly methods in research.** Repeating the latest quarter remains the strongest simple benchmark for the main test. The acceleration rule made more correct calls worse than it repaired. It also produced one additional severe reversal. The large retrospective exercise contains only seven graded final Q1 groups outside all the exposure screens. The two methods agreed on every one of those seven. There is still no prospective result. The most useful next step is to verify accounting comparability and eligibility at both ends of each forecast.

## What was independently checked

* Reconciled all 271 previous pending forecasts and their deadlines to the original panels, checked the same 149 company histories against the latest SEC snapshot, and reran the [prior raw financial audit](../../cycle-9/finance/ledgers.py). No new eligible filings appeared.
* Recomputed the 2,187 controlled cases, the 5,283 historical attempts, 1,680 prior attempts and all 77 new forecasts from the signed inputs. Used separate decimal arithmetic and the earlier financial verifier for annual component inputs. Recomputed forecast classes, annual scores where supported, matched grade counts, confusion matrices and financial gaps without importing the cycle 10 scoring implementation.
* Compared the pre-grade files and timestamps to the frozen manifests. Confirmed 95 metric rows, 296 paired comparisons and four dependence checks on 90 primary or Q3 comparisons. Rechecked power calculations, material subgroup limits and the initial September Federal Reserve releases. Separately reconciled signed quarterly inputs and selected errors to original filings. The [financial checks](statements.md) describe what was verified from filing bodies.
* The historical samples and the model were fixed before grading. The expanded exposure checks, economic slices, accounting sensitivities and case reviews below are diagnostics selected after grading. They supply no new grades. Timing evidence consists of local timestamps and hashes.

## How much evidence is new?

Previously evaluated company-quarters stay known even if peer membership changes. Early and final Q1 give 1,402 and 1,293 newly graded historical comparisons in the annual-incomplete sample. The seasonally matched Q3 exercise gives 448 and 533. **A new grade can reuse already available figures.** Keep the four estimates separate. No additional validation credit attaches to 1,381 previously graded Q1 results.

| Nested checks on final Q1 evidence | Grades | Q3 hits | Acceleration hits |
| --- | ---: | ---: | ---: |
| Entire final sample | 1,293 | 716 | 702 |
| No earlier explicit quarterly sales or income in the registered data files | 1,010 | 561 | 554 |
| Also check prior supporting financial files | 1,009 | 560 | 554 |
| Also remove earlier same-tag arithmetic matches | 981 | 546 | 538 |
| Also remove recoverable amounts from retained current extracts | 157 | 92 | 89 |
| Also remove overlapping aggregates, equal to the stored strict grade count | 154 | 91 | 89 |
| Also remove all 1,184 issuers examined for quarterly recruitment eligibility | 7 | 5 | 5 |

The extra previously disclosed case involves Jazz in an Elanco group. The [cycle 8 supporting records](../../cycle-8/finance/example-sources.csv) include Q1 2024 comparative sales of USD 901.983 million and net income of −14.618 million in accession 0001232524-25-000027. The registered label remains intact. [Independent visibility audit](visibility.csv) and [row evidence](exposure.csv).

Even unsuccessful 2026 recruitment screens could expose Q1 through subtraction of Q2 and Q3 from nine months. The [reconstruction](screen-facts.csv) found an exact same-tag match for at least one Q1 sales or income amount in 146 of the 154 graded groups. In 56, both 2026 amounts matched for all three members. That alone does not establish availability of all comparison-year inputs. The [2025-origin screen](screens.csv) finds 13 attempts and seven grades with no member among the 1,107 Q3 filings screened. Removing all interim screens also drops the ungraded Cloudastructure group, leaving [12 attempts and seven grades](../recruitment-exposure.csv). The sole 2024-origin stored strict attempt was ungraded and had a screen overlap. The remaining seven all come from one year. No early Q1 or historical Q3 grade survived even the stored strict test. Raw SEC archives contain other periods. The screens measure identified exposure and cannot prove complete historical blindness. The aim of 500 genuinely fresh historical outcomes remains unmet.

## Main decision

Next Q1 tests the additional coverage of a quarterly method where v6 lacks required annual inputs. Missing annual components give no score. Annual persistence still uses available sales and margin. The settlement unit is one company relative to its original peers. A positive direction requires both year-over-year sales growth and net margin to exceed peer medians by more than 1 and 0.5 percentage points respectively. Negative direction uses the corresponding strict lower bounds. The models estimate neither stock returns nor investment suitability.

| Final Q1 model | Correct out of 1,293 | Accuracy | Balanced accuracy | Macro F1 | Opposite signs | Positive FP / FN | Negative FP / FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Latest standalone Q3 | 716 | 55.38% | 55.60% | 55.28% | 76 | 191 / 164 | 153 / 145 |
| Acceleration | 702 | 54.29% | 54.25% | 54.05% | 77 | 189 / 163 | 157 / 159 |
| Nine months | 669 | 51.74% | 50.77% | 50.98% | 86 | 197 / 189 | 148 / 176 |
| Annual persistence | 538 | 41.61% | 38.22% | 38.30% | 126 | 214 / 260 | 167 / 240 |
| Always neutral | 589 | 45.55% | 33.33% | 20.86% | 0 | 0 / 366 | 0 / 338 |

FP and FN denote false positives and missed cases for the named class. See [full confusion counts](../metrics.csv). Acceleration adds half the change in the peer-relative growth gap to its Q3 level. Of 149 changed calls, 61 corrected Q3, 75 spoiled it and 13 missed with both. The loss of 1.08 points, lower balanced accuracy and macro F1, additional reversal and 2 fewer hits in 33 SIC 3674 cases all violate the [decision criteria](../limits.csv).

Grading reached 1,293 of 1,753 attempts. Among the 460 unresolved, 98 lacked the target accession, including 18 with a peer also missing. Another 208 lacked a peer accession. The remaining 154 had accessions but failed period, measure or evidence checks. Later roster membership was associated with higher ascertainment, 1,027/1,324 versus 266/429. Missing outcomes may be systematic. The 59 unresolved disagreements allow a best possible net gain of 45/1,753 or 2.57 points, still below the registered three-point minimum. This bound concerns the signed sample alone.

On the other horizon the final matched Q3 test gives 249 acceleration hits against 248 for seasonal repetition in 480 common grades. The entire 533-grade group has 274 for Q3 alone, 214 for v6 and 232 for the previous combined quarterly addition. Known Q1 results on 1,381 grades give Q3 alone 794, v6 565 and the combined addition 647. Those are different forecasting horizons from the annual target. [Matched comparisons](../contrasts.csv) use only common evidence for each pair.

## Other candidates and abstention

The [CFA Institute’s forecasting framework](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/company-analysis-forecasting) motivates examining demand, cost drivers and horizon separately. Its [financial analysis guidance](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/financial-analysis-techniques) distinguishes liquidity, interest coverage and profitability. These sources do not establish the thresholds or coefficients. Each row tests one change against Q3 on its own common final Q1 grades.

| Test and economic question | Paired grades | Hits versus Q3 | Severe reversals versus Q3 |
| --- | ---: | ---: | ---: |
| Is the margin lead changing? | 1,293 | 692 vs 716 | 90 vs 76 |
| Do operating costs signal pressure earlier? | 1,139 | 614 vs 629 | 85 vs 71 |
| Does operating cash back reported earnings? | 1,234 | 588 vs 683 | 26 vs 73 |
| Does operating profit cover interest better? | 29 | 20 vs 17 | 1 vs 2 |
| Is current liquidity stronger? | 1,230 | 623 vs 680 | 31 vs 73 |
| Do peers share the sales direction? | 1,293 | 618 vs 716 | 23 vs 76 |
| Exclude flagged transactions and accounting breaks | 879 | 476 vs 476 | 50 vs 50 |
| Require Q3 and nine months to agree | 926 | 536 vs 536 | 49 vs 49 |

The cash, interest, liquidity and peer conditions convert contrary calls to neutral. The cash and industry filters reduce extreme errors at a high cost in missed directional cases. Only 36 of 1,753 could receive the interest test. Its 29 grades came from two years, with only six changed predictions. The 95% linked interval for the gain spans −3.57 to +25.00 points. A narrower tag limits coverage. Making a missing expense zero would overstate protection.

Both abstentions retain signed Q3 predictions. Agreement issued 1,268/1,753 calls. Its 57.88% conditional accuracy leaves out 180 correct calls and 27 reversals among 367 otherwise graded decisions. The scope screen leaves out 240 hits and 26 reversals in 414. A higher conditional rate alone cannot establish the value of withholding. Missing or inconsistent financial evidence should prevent a verified grade. Track decision coverage and the severe errors avoided alongside the opportunities lost. Keep management guidance separate for the [documented horizon and reporting-basis reasons](guidance.md).

## Confidence and common conditions

The descriptive paired 95% gain intervals in percentage points were −2.82 to +0.61 by 884 targets, −2.62 to +0.34 by 120 connected groups, −2.78 to +0.44 by 125 industries and −2.16 to 0.00 by six origin years. A single connected group contains 219 observations. The different intervals address one dependence pattern apiece. A common shock can reach several industries. Six years give weak evidence on future regimes.

Checked all six initial September [G.17 releases and timestamps](../g17.csv), including [03/12/2025](https://www.federalreserve.gov/releases/g17/20251203/). Each release predates 12 December. The final column gives the preliminary **year-over-year September change in US industrial production**, a volume measure. Dollar revenue also depends on prices, geographic mix and currency. For US-address manufacturing targets, acceleration gained four hits on 276 grades in three falling years and lost ten on 323 in the other three. Each side had 13 missing disagreements. Both results can change sign. In 125 of 811 attempts at least one peer had a foreign or unknown address. Mining had 16 and 45 grades and utilities one and eight. Broad SIC mappings and issuer addresses do not establish exposure. [Regime bounds](economy.csv) are diagnostic only.

The [paired power method](https://www.stata.com/manuals/pss-2powerpairedproportions.pdf) uses discordance in **correctness**, 136/1,293, excluding changes that left both answers wrong. For a desired difference d and discordance p, round up (1.960 × √p + 0.842 × √(p − d²))² / d², using full normal quantiles in [the calculation](decision.py). At 80% power with two-sided 5% size, this suggests 915 independent complete pairs for three points and 328 for five. The discordance assumption is uncertain and comes from an exposed sample. Dependence, fewer disagreements and incomplete filings require separate planning across new economic periods. See [alternative assumptions](../power.csv).

The new 11, 4 and 62 forecasts use 231 mutually distinct CIKs with no prior live CIK overlap. They change just one, one and six Q3 decisions respectively. Even if all changed decisions favored acceleration and met every evidence requirement, the smallest possible two-sided exact paired sign p-values under independent equal odds would be 1, 1 and 0.03125. With only five informative changes the last bound rises to 0.0625. This is an information limit, with no new acceptance rule. Keep the three panels separate. No panel can demonstrate stability across years yet.
