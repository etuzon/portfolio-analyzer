# What the latest quarter added to Company Outlook

13/12/2026 · F-012 · Cycle 8 · Local research

**Keep annual v6 unchanged.** Adding both quarterly measures raised accuracy from **40.86% to 46.51%** on the following first quarter. Using the latest quarter's direction alone reached **61.56%**. The combined rule missed the [requirements set before grading](protocol.md), and its gain over v6 was uncertain on the less exposed sample. The annual model has a different forecasting horizon. This test provides no evidence about share prices or investment returns.

[Explore the results in English or Hebrew](report/index.html) · [Financial review](finance/README.md) · [Independent QA](qa/README.md) · [Reproduce the study](reproduction.md) · [Open forecasts](prospective.md)

## What changed

For each 12 December forecast, use the preceding annual statements and the latest complete quarter, July–September. The outcome is the following January–March. Compare the same company with the same two or three peers throughout. Sales growth must exceed the peer median by more than 1 percentage point and net margin by more than 0.5 point to count as positive. Both falling short by more than those amounts means negative. Other complete results are neutral. One missing company leaves the comparison ungraded.

We kept the seven annual components and tested three additions. Quarterly sales growth adds up to 12 raw points, quarterly net margin up to 10 and both together up to 22. The combined score gives the quarter 22/67 of the weight. Q3 alone simply repeats the quarter's relative direction. The [locked forecasts](predictions.csv) cover both periods. No rule was trained on the early period.

| Method | Early hits / 637 | Final hits / 744 | Final accuracy | Balanced accuracy | Macro F1 | Opposite directions |
|---|---:|---:|---:|---:|---:|---:|
| Annual v6 | 261 | 304 | 40.86% | 40.60% | 40.41% | 81 |
| v6 + quarterly sales growth | 290 | 339 | 45.56% | 43.92% | 44.36% | 46 |
| v6 + quarterly net margin | 277 | 330 | 44.35% | 43.71% | 43.81% | 58 |
| **v6 + both** | **301** | **346** | **46.51%** | **44.50%** | **45.17%** | **34** |
| **Q3 alone** | **336** | **458** | **61.56%** | **61.18%** | **61.51%** | **29** |
| First nine months | 326 | 410 | 55.11% | 54.65% | 54.85% | 43 |
| Repeat the prior year | 259 | 314 | 42.20% | 39.99% | 40.24% | 61 |
| Always neutral | 335 | 329 | 44.22% | 33.33% | 20.44% | 0 |

Early origins span 2012–19. Only the 2020–25 origins determined the decision. [Early metrics](early-metrics.csv) · [Final metrics and class errors](final-metrics.csv) · [Predeclared checks](final-limits.csv)

## Where the improvement came from

**All of the net gain over v6 came from recognizing more neutral results.** The combination correctly identified 48 more neutral cases while identifying three fewer positives and three fewer negatives. It reduced the most serious errors, where a positive forecast turned out negative or vice versa. Q3 alone caught more of every class and had five fewer reversals than the combined score.

| Actual class | Outcomes | Correct under v6 | Correct with both | Correct with Q3 alone |
|---|---:|---:|---:|---:|
| Positive | 206 | 87 | 84 | 127 |
| Neutral | 329 | 139 | 187 | 209 |
| Negative | 209 | 78 | 75 | 122 |

The combined model issued 82 false positives and missed 122 positives, compared with 130 and 119 for v6 and 65 and 79 for Q3. Of 185 changed calls relative to v6, 87 corrected mistakes, 45 lost a correct call and 53 stayed wrong. Relative to Q3, it corrected 76 mistakes and lost 188 correct calls. [Changes by actual and predicted class](switches.csv)

Adding two constant peer-median contributions pulls the score toward 50 even without company-specific news. This control gave **309 hits** on the final sample. Actual quarterly measures added 37 more. In the early sample the corresponding figures were 298 and 301. The individual gains over v6 were 4.70 points for growth and 3.49 for margin. Once growth was included, adding margin gained just seven more hits, with an issuer interval spanning zero. Adding the two separate gains would overstate the measured improvement.

## How robust was the result?

Differences below are percentage points in accuracy on the same final cases. The [paired comparisons](final-contrasts.csv) include 95% intervals from 5,000 resamples of whole target companies. The final sample covers 359 companies and 60 four-digit industries.

| Comparison | Difference | 95% issuer interval |
|---|---:|---:|
| Growth addition less v6 | +4.70 | +2.01 to +7.36 |
| Margin addition less v6 | +3.49 | +1.38 to +5.71 |
| Both less v6 | +5.65 | +2.68 to +8.48 |
| Both less growth addition | +0.94 | −1.23 to +3.07 |
| Both less margin addition | +2.15 | −0.56 to +4.83 |
| Both less constant contributions | +4.97 | +1.71 to +8.27 |
| Both less nine months | −8.60 | −12.95 to −4.24 |
| **Both less Q3 alone** | **−15.05** | **−19.22 to −10.76** |

- Resampling by industry gave −19.91 to −10.28 points for both versus Q3 alone. By origin year the interval was −19.88 to −10.80. Joining every group sharing any target or peer left 58 clusters, the largest with 70 cases. The linked interval was −19.86 to −10.10. Six years provide limited evidence about future economic conditions.
- Q3 led the combined model in all six final years and all five industries with at least 30 grades. At May unemployment of at least 5%, Q3 and the combined score had 137 and 107 hits out of 248. Below that threshold they had 321 and 239 of 496. When the June policy ceiling was at least 4% the counts were 232 and 162 of 354, versus 226 and 184 of 390 at lower ceilings. These [lagged conditions](../cycle-7/conditions.csv) describe exposure at annual selection. They cannot establish causality. [Year, industry, economic and batch results](final-groups.csv)
- There were 106 ungraded final cases. Q3 and the combination disagreed on 43. Even if every such disagreement favored the combination, its deficit over all 850 forecasts would still be 8.12 points. The opposite extreme gives 18.24 points. The [unavailable results](final-gaps.csv) remain ungraded.
- With pre-forecast Item 2.01 and subsequent event flags removed, Q3 and the combination got 206 and 161 of 330 right. The combined approach had 11 severe reversals against Q3's 12 on this subset. Index flags cannot rule out a change in ownership or accounting scope.

## How much evidence was fresh?

We graded **1,381 distinct Q1 outcomes** for the first time. Historical archives contain later disclosures. Previous studies used some Q1 reports as inputs or included quarterly amounts in other filings. We checked the target and every peer in the earlier structured extracts. Counts below are overlapping subsets.

| Prior exposure screen | Early grades | Final grades | Final v6 | Final both | Final Q3 |
|---|---:|---:|---:|---:|---:|
| All newly graded Q1 cases | 637 | 744 | 304 | 346 | 458 |
| No previously used Q1 filing accession for any member | 446 | 515 | 212 | 238 | 320 |
| No prior explicit Q1 sales or profit for target | 130 | 462 | 201 | 218 | 287 |
| No such explicit amount for any member | 3 | 281 | 127 | 139 | 176 |
| Also no identified subtraction route | 0 | 92 | 36 | 44 | 56 |
| Also outside prior larger period totals | 0 | 58 | 24 | 27 | 35 |

There were **592 company-quarter grades across 390 companies** without prior explicit target figures. Only **284 grades** met the stronger whole-group test, below the aim of 500. In the 281 final cases, both gained 4.27 points over v6 with an issuer interval of −0.36 to +8.97. Q3 alone led both by 13.17 points. The [financial reconstruction](finance/exposure.csv) found that at least one member's current-period amount could be recovered by subtraction in 189 of the 281. The strictest 58 grades come from a single forecast year. No historical subset can guarantee that the information was unseen. [Exposure counts](exposure.csv) · [Earlier evidence](finance/derived.csv)

## Coverage and source checks

The [annual and interim screens](../cycle-7/coverage.csv) left 1,247 final candidates with complete annual evidence and enough potential peers out of 17,312 initial attempts. After the interim and control checks, 978 companies remained. Of those, 850 still had enough eligible peers. All eight methods made the same number of forecasts by design and 744 could be graded, **4.30% of attempts**. Holding the nearest annual groups fixed before interim checks would have left 537 calls. All three quarterly additions face the same evidence requirements in this paired test. It does not measure what each could cover on its own with relaxed rules. [Coverage](coverage.csv)

- Among records missing a single required annual measure, 2,235 lacked usable earnings growth, 1,649 lacked comparable long-term debt and 322 lacked free cash flow. Preserve the missing values. See [annual omissions](../cycle-7/missing.csv) and [original accounting checks](../cycle-7/finance/definitions.md).
- For targets absent from the June 2026 roster, 91 of 117 forecasts could be graded. For those present it was 653 of 733. No later listing was required. Different rates of missing outcomes can still bias the comparison.
- [Global Payments' original 10-Q](https://www.sec.gov/Archives/edgar/data/1123360/000112336026000093/gpn-20260930.htm) reports USD 280.888 million attributable to the parent in Q3 2026, including a USD 201.804 million tax benefit from discontinued operations. Removing that benefit in isolation moves the combined score from 66.7 to 64.5 and changes positive to neutral. The Worldpay acquisition also contributed about USD 1.4 billion to quarterly sales. Keep the actual filing and prediction, and record the [sensitivity](finance/scope.csv) separately.

## Why the horizon matters

In the 611 final cases with all three outcomes, nine months best estimated the largely reported full year. Q3 alone led on both future quarters. The annual and Q2 figures come from cycle 7 and add **zero** new evaluation cases. [Matched comparisons](horizons.csv) · [Paired differences](horizon-contrasts.csv)

| Correct out of 611 | Annual v6 | Add growth | Add margin | Add both | Q3 alone | Nine months |
|---|---:|---:|---:|---:|---:|---:|
| Same full year | 283 | 335 | 301 | 348 | 444 | **513** |
| Following Q1 | 253 | 281 | 273 | 291 | **386** | 351 |
| Following Q2 | 258 | 286 | 278 | 294 | **349** | 319 |

## Next observation

The [separate 29 and 31 forecasts](prospective.md) were recorded before grading. Check Q1 2027 against original filings through **30/06/2027**. Preserve the existing Q2, annual and sales-guidance studies, with management's original midpoint as the sales benchmark. No schedule is running. The 1,521 [controlled simulations](simulation-results.csv) checked arithmetic only. These research comparisons receive zero live validation credit. The application, thresholds, saved forecasts and deployment are unchanged. Any switch still requires credible prospective improvement and user approval.
