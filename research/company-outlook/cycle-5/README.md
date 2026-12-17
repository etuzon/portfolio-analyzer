# Company Outlook · Cycle 5

12/12/2026 · F-011 · Local research · [Explore the comparison in English or Hebrew](report/index.html) · [591 new annual results](annual-review.csv)

**Keep v6 as the baseline.** Checking free cash flow before repeating last year’s direction corrected 17 errors, lost 16 correct calls and left two forecasts wrong. That one extra hit over repetition still left the rule seven behind v6 on 297 final cases. Always predicting neutral won on total hits but missed all 158 positive and negative results. The study establishes no reliable forecasting advantage for v6.

**The next improvement to investigate is how the filings are read.** Missing debt often prevented a comparison. Even when two debt or investment amounts were available, they sometimes measured different things. Separate registrants could also represent one business. Resolving these questions would improve comparability before any further change to weights. The study left the application and original forecasts unchanged.

## Did cash flow identify trends that would last?

For each 30 June forecast we selected the two or three eligible peers closest in sales in the same industry. Where few qualified, even the closest peers could differ greatly in size. A positive result meant that next year’s sales growth and net margin both exceeded peer medians by more than 1 and 0.5 percentage points respectively. A negative result required both to trail by those margins. Other complete cases were neutral. The test concerns annual financial results and says nothing about expected stock returns.

The candidate repeated the latest direction, except when free cash flow as a share of sales pointed the other way relative to peers. Then it picked neutral. Weak cash could signal that profit had yet to turn into receipts. It could also reflect investment for future growth. We made this the [primary test](protocol.md) because the check could have changed 480 of 3,331 earlier predictions. Waiting for v6 to point directly opposite to repetition would have changed only five. [Economic reasoning and example](finance/diagnostic.md)

| Method | Early hits, 2012–18 | Final hits, 2020–25 | Final accuracy | Balanced accuracy | Macro F1 | Reversals |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v6 | 136 / 294 | 123 / 297 | 41.41% | **42.69%** | **41.53%** | 25 |
| Repeat with cash check | 146 / 294 | 116 / 297 | 39.06% | 34.00% | 33.76% | 13 |
| Repeat prior year | 137 / 294 | 115 / 297 | 38.72% | 36.72% | 37.04% | 15 |
| Always neutral | 149 / 294 | 139 / 297 | **46.80%** | 33.33% | 21.25% | 0 |

A reversal predicts positive for a negative result or vice versa. The cash rule had 12 fewer reversals than v6 but recognized only 34 of 158 directional results, compared with 72 for v6. It picked up 31 additional neutral results. Balanced accuracy gives the same weight to recall in each class. Macro F1 averages each class’s balance of precision and recall. [Early figures](early-metrics.csv) · [Final figures and full error matrices](final-metrics.csv)

| Final outcome | Count | Correct, v6 → cash rule | False positives, v6 → cash rule | False negatives, v6 → cash rule |
| --- | ---: | ---: | ---: | ---: |
| Positive | 76 | 37 → 16 | 63 → 34 | 39 → 60 |
| Neutral | 139 | 51 → 82 | 61 → 111 | 88 → 57 |
| Negative | 82 | 35 → 18 | 50 → 36 | 47 → 64 |

## Why the result falls short

The [decision criteria](final-limits.csv) required at least a three-point gain over v6 and evidence of improvement over repetition. The 10-hit advantage over v6 in the early period disappeared in the final period. Compared with v6 the new rule changed 121 final calls, correcting 48 and losing 55. The losses in balanced accuracy and macro F1 both exceeded the one-point allowance.

| Gain in final accuracy, percentage points | Estimate | 95% interval by issuer | By industry | By year |
| --- | ---: | ---: | ---: | ---: |
| Cash rule over v6 | −2.36 | −9.16 to +4.33 | −9.93 to +4.46 | −9.38 to +5.67 |
| Cash rule over repetition | +0.34 | −3.19 to +3.75 | −3.00 to +3.68 | −1.98 to +3.51 |

We kept each pair of predictions together in 5,000 resamples of 212 issuers, 48 industries or six years. Six years give limited evidence of stability. Connecting all companies that shared a comparison across years left 52 groups and an interval of −10.00 to +4.53 points against v6. Removing any one group still left the candidate behind v6. [Paired comparisons](final-contrasts.csv) · [Shared companies](finance/shared-groups.csv)

- **Previously examined filings.** No prior graded company-year or prior outcome accession served as a new outcome. Some results had been inputs to later forecasts. In 55 final groups with no outcome filing used as an input in earlier cycles, cash matched 23 and v6 matched 29. The issuer interval for the gain was −23.92 to 0.00 points. Excluding inputs to this cycle too left only 13 groups and a 7–6 split. This small subset cannot establish an advantage. [Exposure checks](final-sensitivity.csv)
- **Economic conditions.** The five-point annual loss limit failed in 2020 (33 vs 41 hits of 99) and 2023 (14 vs 21 of 38). When the US policy rate ceiling was at least 4%, cash trailed v6 by 5.62 points, against 0.96 at lower rates. It trailed by 2.63 points when May unemployment reached 5% or more and 2.07 otherwise. The [original releases](conditions.csv) were available by the forecast dates. Year and industry mix can explain these differences. Only electric services (SIC 4911) reached 30 grades, with 16 vs 17 hits of 35. [Year and industry comparisons](final-subgroups.csv)
- **Investment spending.** Of 35 graded changes from repetition, 15 arose only after subtracting investment from operating cash. Those corrected seven calls and lost eight. At [Life Time](https://www.sec.gov/Archives/edgar/data/1869198/000186919825000009/lth-20241231.htm), USD 575.117 million of operating cash less 524.535 million of capital spending left 50.582 million. The company included property sales and sale-leasebacks to reach 273.580 million. The study’s narrower definition turned a correct positive forecast neutral. [Breakdown](finance/diagnosis.csv) · [Reconstructed comparison](finance/filings.md#how-capital-spending-changed-the-life-time-prediction)

## Why so few companies qualified

The first study graded [92 of 1,320 attempts](../README.md), about 7%. This study sampled historical SEC filing rosters, opened eligibility to all filing classes, excluded earlier comparisons and checked the sales figure in both years. These choices change the denominator. The difference in grade rates cannot measure an improvement or decline in application coverage.

| Forecast years | Attempts | Complete before sales check | Issued | Graded | Graded share of attempts |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2012–18 | 25,515 | 499 | 444 | 294 | 1.15% |
| 2020–25 | 18,922 | 582 | 389 | 297 | 1.57% |
| Combined | 44,437 | 1,081 | 833 | 591 | 1.33% |

The [sample](sampling.csv) covered 8,170 registrants. We verified 8,169 Company Facts responses. One [unverified response](reproduction.md#collection-and-exceptions) lacked the issuer identifier, leaving three attempts without a source. Across both periods 377 issuers in 77 industries contributed grades. We skipped 2019 so that the last early deadline fell before the first final forecast. The [forecast receipts](reproduction.md#order-of-work-on-12122026) precede early and final grading. We used the original annual filings available at each cutoff. In 47 final comparisons at least one company’s next filing changed the previous year’s sales figure. The comparison in the new report determined the outcome and never changed the original prediction.

**The expanded sample added 233 of the 297 final grades.** Those comparisons required a target or enough peers beyond the two accelerated filing classes. Cash matched 93, v6 matched 95, repetition 91 and neutral 113. Among the other 64, cash matched 23 and v6 28. The new rule itself added zero coverage. Applying the sales check removed 193 potential final forecasts and changed the peers for 84 others. Choosing the nearest peers before checking completeness would have left only 30 forecasts and 27 grades. [Coverage counts](coverage.csv) · [Subsets](attrition.csv)

**Debt deserves a filing review.** Of 12,363 final attempts that passed the sales check, 2,345 lacked only debt relative to sales, 369 only free cash flow margin and 2,650 only earnings growth. Of 2,234 missing cash margins, 1,923 had operating cash but lacked a supported outlay. If every debt gap could be resolved, the peer and timing rules would allow at most 2,416 additional forecasts. Resolving every cash gap alone could add up to 316. Resolving both could add up to 3,191, including 666 cases where only peers needed evidence. These ceilings assume no other gaps and make no prediction of how many outcomes could be graded. Missing amounts remain unknown. [Missing inputs](missing.csv) · [Tag audit](finance/coverage.csv) · [Eligibility ceilings](eligibility.csv)

**Missing results may bias the comparison.** Of 92 final exclusions, 61 arose from peers and 31 from targets. In 59 cases there was no next eligible report by the deadline. In 33 cases sales conflicted or lacked support. We could grade 256 of 312 forecasts for issuers present on the 2026 roster and only 41 of 77 for those absent. Absence alone cannot establish delisting. If all 45 unresolved disagreements with v6 went the same way, the gain across 389 calls could range from −13.37 to +9.77 points. These are extreme bounds. We assigned no outcomes to missing cases. [Exclusions](exclusions.csv) · [Bounds](bounds.csv)

## What the original statements changed

- **Compare consolidated entities.** The exact duplicate screen missed related businesses. [Clearway’s 10-K](https://www.sec.gov/Archives/edgar/data/1567683/000156768322000006/cwen-20211231.htm) describes the consolidation of its LLC. [Cinemark’s 10-K](https://www.sec.gov/Archives/edgar/data/1385280/000156459021009190/cnk-10k_20201231.htm) identifies the sole stockholder of Cinemark USA. A later sensitivity check excluding any comparison involving either pair in any year left 108 cash hits, 116 v6, 107 repetition and 124 neutral among 275 final cases. The original results stand. [Filing review](finance/filings.md) · [Independent checks](qa/README.md)
- **Read the cash statement.** In a known group from cycle 4, [Maxar’s filing](https://www.sec.gov/Archives/edgar/data/1121142/000155837022001597/maxr-20211231x10k.htm) showed USD 135 million of physical investment and USD 99 million of software spending. Taking the combined outlay once reduced its free cash flow margin from 8.25% to 2.66%. This changed a peer’s forecast from neutral to positive. Across the open ledgers, checking four differing tags against the statements changed one v6 score from 49.8 to 49.6 and no directions. [Peer calculation](finance/capital.md) · [Pending forecasts](finance/forward.md)
- **Check debt scope.** Current maturities, finance leases, principal and carrying value need separate reconciliation. Substituting the available current plus noncurrent amounts changed 29 final scores and two directions in 389 forecasts. A second investment tag changed four scores and no directions. These substitutions measure sensitivity. A different tag is insufficient evidence to correct a prediction. [Accounting alternatives](finance/sensitivity.csv)

## Other approaches tested separately

The [secondary tests](final-paired.csv) kept the same outcomes for every available comparator. The previous cash check applied to v6 got 130 of 297 right. Changing peer selection to net margin got 125. Confirming v6 with the current ratio got 135, below 139 for neutral, with balanced accuracy of 40.05%. Confirming with sales, net margin, earnings growth, margin change or debt relative to sales yielded 115, 125, 121, 130 and 126 respectively. No combination was selected after seeing the results.

Operating margin confirmation matched 111 of 270 against 106 for v6. The industry-specific rule matched 112 of 276 against 109. Interest coverage was available for 38 cases and matched 18, tying both simple benchmarks. Free cash flow relative to current long-term debt matched 86 of 204 against 84 for v6 and 96 for neutral. A current balance is an imperfect proxy for repayment obligations. Missing or nonpositive denominators stayed unavailable. [Factor definitions](../cycle-3/protocol.md) · [Full comparison](final-metrics.csv)

The [2,940 controlled statement profiles](simulations.csv) produced 1,960 distinct sets of seven ratios. The cash rule changed 192 directions. [Every expected result matched](simulation-results.csv). These synthetic checks test arithmetic, eligibility and boundaries. They contribute zero evidence of forecast accuracy.

## What transferred to quarterly sales?

The [quarterly study](events/README.md) repeated the software experiment at Micron, Applied Materials and Lam Research. It covers 48 new quarterly forecasts. For the 24 final announcements in 2024–25, we divided each original guidance midpoint by the median of the last four midpoint-to-result ratios settled strictly before the announcement. These are sales estimates, separate from the annual direction test.

| Final mean absolute percentage error | Micron | Applied Materials | Lam Research | All 24 |
| --- | ---: | ---: | ---: | ---: |
| Repeat recent growth | 14.87% | 2.76% | 9.03% | 8.89% |
| Management midpoint | 5.98% | **1.39%** | 2.34% | 3.24% |
| Adjust for past errors | **5.53%** | 1.46% | **0.54%** | **2.51%** |

**Keep the original midpoint visible.** It beat the simple sales estimates at all three companies. The adjustment came closer on 18 of 24 calls and cleared the half-point overall hurdle. It failed the requirement to help every company. Without Lam the average improvement fell to 0.19 points. Both guidance methods matched 23 quarterly directions, compared with 20 for always predicting growth. The sample includes only three surviving companies in one industry. [Independent filing reconciliation](finance/guidance.md)

Four Applied Materials fourth-quarter results relied on [annual filings seen in prior research](events/overlap.csv). Excluding the two affected final cases left a 0.76-point gain on 22 forecasts. The published ranges included 19 of 24 final outcomes. Micron accounted for all five above the range.

Of 20 additional disclosures, only two gave a replacement range. Micron’s revision improved the absolute error by 4.42 points. Applied Materials’ revision made it worse by 3.70 points. The associated news repeated the ranges, so it earned no separate observation or points. Each initial forecast remained fixed. [Release dates, filings and reporting](events/README.md#did-later-updates-add-information)

## What to check next

All three [software forecasts](../cycle-4/events/forward/README.md) were still open on 12/12/2026. For a positive reported amount, the two absolute percentage errors are equal halfway between the forecasts. The adjustment wins only **above** that value, which exceeds management’s high end in every case. These are arithmetic thresholds, with no estimate of the probability of reaching them.

| Company | Midpoint | Adjusted | Tie with midpoint | Above guidance high by |
| --- | ---: | ---: | ---: | ---: |
| Adobe | 7,325.00 | 7,453.20 | 7,389.10 | 39.10 |
| DocuSign | 911.00 | 921.02 | 916.01 | 4.01 |
| Zoom | 1,295.50 | 1,311.86 | 1,303.68 | 5.68 |

Sales in USD millions, rounded for display. Use [full precision](quarterly-thresholds.csv) and compare first results by 31/03/2027 with original filings by 30/04/2027. [Adobe’s release](https://www.sec.gov/Archives/edgar/data/796343/000079634326000177/adbeex991q426.htm) includes an extra week in its estimate. Adding that contribution again would overstate the forecast.

For FY2026 the [original 95](shadow-original.csv) and [separate 50](shadow-screened.csv) remain pending. We recorded the incremental direction before opening the new annual outcomes. Relative to repeating the prior year, the cash rule changed 19 and 10 forecasts respectively. Relative to v6, it differed on 35 and 21. Preserve the separate cohorts, the second group’s two-year sales requirement and the deadline of 06/03/2028. [Later checks](reproduction.md#when-results-arrive)

This cycle contributes zero cases to application validation. The application still requires 30 eligible prospective observations, at least 75% exact matches and a 95% Wilson lower bound of at least 75%. Repeated checks, historical grades and synthetic profiles cannot satisfy that test. No monitoring schedule is running. The study made no application changes. A switch requires credible new evidence and user approval.

[Protocol](protocol.md) · [Financial review](finance/README.md) · [Independent QA](qa/README.md) · [Reproduction and test results](reproduction.md) · [Cycle 4](../cycle-4/README.md)
