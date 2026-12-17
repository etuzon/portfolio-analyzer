# Company Outlook · Cycle 4

12/12/2026 · F-011 · Local research · [Interactive comparison in English and Hebrew](report/index.html) · [All 618 graded forecasts](annual-review.csv)

**Keep v6.** Choosing peers with similar net margins produced five fewer correct forecasts than choosing peers by sales. Removing comparisons involving two related Restaurant Brands companies left a tie. Both methods trailed the two simple benchmarks on the final sample. The evidence supports neither a switch nor a claim that the score reliably forecasts next year's results.

**Check the source of sales and the ownership of peers before changing the weights.** The filing review found a second way for nonfinancial companies' other income to enter v6 as sales. It also found two different registrants reporting the same business. The research preserved the application, existing predictions, schedules and validation thresholds.

## What changed when peers changed?

On each 30 June, the reference forecast used up to three companies in the same four-digit industry with the closest revenue. The alternative selected peers by the smallest net-margin gap, breaking ties by sales proximity. Both used the same seven v6 inputs, weights and thresholds. We graded **every** forecast against the original sales-based group. That kept the definition of a correct answer fixed. [Decision rules fixed before grading](protocol.md)

A positive outcome requires next year's sales growth and net margin to exceed their respective peer medians by more than 1 and 0.5 percentage points. Both below by those amounts means negative. Everything else, including equality at a boundary, is neutral. Persistence repeats the previous comparison. This test concerns accounting outcomes and gives no estimate of share returns.

| Method | Early hits, 2012–19 | Final hits, 2021–25 | Final accuracy | Balanced accuracy | Macro F1 | Opposite directions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v6 with similar sales | 139 / 271 | 149 / 347 | 42.94% | 43.74% | 42.55% | 29 |
| v6 with similar net margins | 134 / 271 | 144 / 347 | 41.50% | 41.21% | 40.68% | 30 |
| Repeat prior year | 159 / 271 | 163 / 347 | 46.97% | **45.85%** | **45.92%** | 18 |
| Always neutral | 122 / 271 | 167 / 347 | **48.13%** | 33.33% | 21.66% | 0 |

Always neutral missed all 180 positive and negative outcomes. Giving each class equal weight makes persistence the stronger benchmark. Macro F1 averages each class's F1 score. An opposite-direction error calls a positive result negative or a negative result positive.

**How much choice was there?** Of 347 graded final calls, only 168 had more than three eligible peers. Exhaustively checking 13,960 possible triples gave 72.90 expected hits under uniform selection, compared with 82 for sales and 77 for margin. The group changed in 157 cases. The average absolute margin gap fell from 16.77 to 8.04 points, but the selected companies were farther apart in size. Only **59 directions changed**. The change corrected 21 calls, spoiled 26 and left 12 wrong. Earnings growth contributed the largest average absolute score change in those 59. [Independent peer calculations](finance/peer-summary.csv)

| Final class | Actual results | Correct, sales → margin | False positives, sales → margin | False negatives, sales → margin |
| --- | ---: | ---: | ---: | ---: |
| Positive | 90 | 47 → 39 | 72 → 68 | 43 → 51 |
| Neutral | 167 | 67 → 71 | 69 → 77 | 100 → 96 |
| Negative | 90 | 35 → 34 | 57 → 58 | 55 → 56 |

A false positive predicts the row's class incorrectly. A false negative misses that class. [Final metrics and confusion counts](final-metrics.csv) · [Early metrics](early-metrics.csv)

**The decision does not depend on the unresolved outcomes.** The observed difference was −1.44 percentage points. Paired 95% intervals were −5.46 to +2.56 points by issuer, −4.92 to +1.72 by industry and −4.22 to +0.80 by year. All include zero. Of the 102 ungraded final calls, the forecasts differed on 18. Even awarding every disagreement to margin matching would give at most 13 extra hits in 449 calls, or **+2.90 points**, below the required +3. The opposite extreme is −5.12 points. No missing case received a grade. [Coverage and bounds](coverage.csv)

Balanced accuracy and macro F1 both fell by more than the permitted point, reversals increased and the 2024 decline of 5.56 points exceeded the five-point limit. Only one industry had 30 or more final observations. Shared peers, repeated issuers and five final years limit precision even with 5,000 paired resamples per grouping. [Decision checks](final-limits.csv) · [Industry and year detail](final-subgroups.csv)

## How independent were the observations?

We excluded every forecast company-year used as a target or peer in earlier annual tests, the entire first review and quarterly-study issuers, and both pending annual groups for 2025 origins. Some result documents had already served as inputs for a different year. The 618 grades are newly tested issuer-years across 362 registrants and 59 industries. They are dependent observations. [Sampling](sampling.csv) · [Chronology](reproduction.md)

| Final comparison | Cases | Sales | Margin | Neutral | Persistence | Margin less sales, 95% issuer interval in points |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All new outcomes | 347 | 149 | 144 | 167 | 163 | −5.46 to +2.56 |
| No original group result filing used as input in cycles 2 or 3 | 66 | 28 | 30 | 32 | 35 | −5.63 to +11.27 |
| Exclude either Restaurant Brands entity from both selected groups | 330 | 135 | 135 | 160 | 154 | −3.89 to +3.58 |
| Exclude even potential exposure through the eligible pool | 321 | 132 | 131 | 155 | 151 | −4.18 to +3.35 |

The 66-case check was prespecified. Margin matching gained two hits but again trailed both simple rules. Only seven groups had no result filing appear as a baseline even in this cycle's chronological pass. [Exposure checks](final-sensitivity.csv)

The last two rows are **post hoc**. [Restaurant Brands International Inc.](https://www.sec.gov/Archives/edgar/data/1618756/000161875625000087/qsr-20241231.htm) controls and consolidates [its partnership](https://www.sec.gov/Archives/edgar/data/1618755/000161875525000010/qsr-20241231.htm). The two reported identical operating results and selected each other as peers. In 2025 both scores went from 86.7 positive to 31.8 negative when the peer group changed. Both outcomes were positive. Their different identifiers can therefore count the same operating change twice. Matching amounts flagged the pair, and the filings established control. This check cannot identify every related business. [Worked example](finance/economic.md) · [Affected groups](related-groups.csv) · [Recalculated metrics](robustness.csv)

## Coverage and financial evidence

| Period | Attempts | Complete before sales check | After sales check | Graded | Graded share of attempts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Early | 13,393 | 388 | 355 | 271 | 2.02% |
| Final | 6,923 | 496 | 449 | 347 | 5.01% |
| Total | 20,316 | 884 | 804 | 618 | 3.04% |

The remaining sample deliberately excludes earlier tested groups. Its coverage cannot be compared directly with the original 7%. In the final period, 3,876 attempts lacked debt to sales, 3,233 lacked earnings growth and 1,465 lacked free cash flow margin. These overlap. Checking completeness before selecting peers raised final coverage from 39 to 449 forecasts and from 35 to 347 grades, always requiring the full 45 weight units. On the 312 additional grades, margin matched 131 against 136 for sales. [Missing inputs](missing.csv)

Follow-up was unequal. Of the final targets in the 2026 filing roster, 304 of 375 forecasts could be graded, versus 43 of 74 for absent targets. A roster exit may reflect changes in filing status, acquisitions or delisting. Among the 102 ungraded comparisons the first missing or incompatible member was the target in 30 and a peer in 72. We kept the original group in each case. [Grade ledger](final-grades.csv)

- **Sales.** Requiring a shared, unambiguous sales concept in both years removed 80 otherwise complete forecasts and changed peers in 69 more. This can exclude valid totals alongside narrower lines. [Tucows' 2021 filing](https://www.sec.gov/Archives/edgar/data/909494/000143774922004915/tcx20211231_10k.htm) shows $304.337 million of revenue. The bank-income fallback combined net interest with other income that already included it, producing $10.426 million. Substituting filed sales in both years changed v6 from 44.2 neutral to 14.4 negative with the same peers. That comparison never entered the grades. [Three original examples](finance/unsupported.csv) · [Sales decisions](sales-screen.csv)
- **Earlier records.** Across the graded reference groups in cycles 2–4 and the two pending annual baselines, we found no use of that bank-income sum. The scan reproduced the 18 affected cycle 3 grades using investment income. Among the ten flagged issuers in the original 95, nine chosen sales values matched the consolidated total. Using the correct total for [Otter Tail](https://www.sec.gov/Archives/edgar/data/1466593/000146659326000008/ottr-20251231.htm) changed 38.7 to 38.4 with no change in direction. [Source audit](lineage.csv) · [Ten filings, debt and cash flow](finance/filings.md)
- **Debt.** Of 235 final targets reporting both a debt total and current and noncurrent components, 53 differed. Substituting the components changed 19 original scores and 18 alternative scores, with no directional change. Lease treatment, fees and capital spending definitions still matter. [Debt sensitivity](finance/debt-sensitivity.csv)

## Other tests

The separate confirmation rules for sales growth, net margin, cash flow, earnings growth, margin change, lower leverage and liquidity matched 159, 158, 154, 151, 154, 150 and 152 of 347 respectively. None beat both simple rules. Operating margin matched 142 of 305 versus 134 for v6 and 145 for persistence. The industry rule matched 139 of 317 versus 136 and 148. Comparing cash with current debt matched 109 of 230 versus 104 and 112. Only 12 comparisons had positive interest expense and the needed operating data throughout. [Matched cases for each rule](final-paired.csv)

Cash confirmation gained three hits over v6 in the 94 final cases with a June federal funds upper bound of at least 4%, and two in the other 253. It lost one hit in the 144 cases with May US unemployment of at least 5%, all from 2021. These splits cannot separate business conditions from year and sample composition. [Dated economic releases](conditions.csv)

**Quarterly sales guidance merits a separate follow-up.** Across 48 new historical forecasts from Adobe, DocuSign and Zoom, the last four settled errors supplied a correction for the 24 final forecasts. Mean absolute percentage error fell from 1.36% to 0.55%. Repeating recent growth gave 0.71% and did better at DocuSign. All outcomes grew, so simply predicting growth also got every direction right. Coverage of the same news added no extra observations or annual points. [Releases, news and limitations](events/README.md)

## Still pending

| Separate research records on 12/12/2026 | Pending | Later check |
| --- | ---: | --- |
| [Original FY2026 annual forecasts](../cycle-2/forward-predictions.csv) | 95 | Original members and rules through 06/03/2028 |
| [FY2026 annual forecasts requiring unambiguous sales](../cycle-3/prospective-predictions.csv) | 50 | Separate members and rules through 06/03/2028 |
| [New quarterly forecasts](events/forward/forecasts.csv) | 3 | First results by 31/03/2027, corroborating filings by 30/04/2027 |

The quarterly estimates were recorded after the historical study and before those quarters ended. All three adjusted estimates exceed management's high end. Adobe's guidance includes an extra week. [Quarterly checks](events/forward/README.md) · [Annual checks](reproduction.md)

No monitoring schedule was enabled. The application still requires 30 eligible prospective cases, at least 75% exact matches and a 95% Wilson lower bound of at least 75%. This study contributes zero validation cases. A switch requires credible evidence on new outcomes and user approval.

[Financial review](finance/README.md) · [Independent QA](qa/README.md) · [Reproduction and regression results](reproduction.md) · [Cycle 3](../cycle-3/README.md)
