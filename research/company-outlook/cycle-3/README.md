# Company Outlook · Cycle 3

12/12/2026 · F-011 · Local research · [Forecasts and outcomes](annual-review.csv) · [Protocol](protocol.md)

**Keep v6.** Requiring free cash flow to confirm the model's direction improved accuracy against v6. Simply repeating last year's relative direction still did better in both periods. A filing check also found that v6 sometimes uses investment income as sales. Once we remove the affected comparisons, the improvement over v6 is uncertain.

**Prioritize the sales input before testing another change to the score.** The affected predictions and results remain intact for inspection. The research made no changes to the application, model, history, schedules or validation thresholds.

The [interactive comparison in English and Hebrew](report/index.html) opens on the 408 final cases that exclude investment income used as sales. Choose **Original sample** for all 414 cases in the table below.

## How often did the forecasts match?

The test asks whether a company's **next annual revenue growth and net margin** both beat the medians of its original peers by more than 1 and 0.5 percentage points respectively, both trail by those amounts, or give a mixed result. Exact boundaries are neutral. Persistence repeats the previous year's classification. The test measures accounting outcomes. It provides no evidence about share returns.

Cash confirmation keeps a positive v6 call only when the company's free cash flow margin exceeds the peer median, and a negative only when it falls below. Otherwise it calls neutral. Free cash flow is operating cash flow less the absolute amount of capital spending. The numeric score stays the same. Collection timing and investment can push cash flow in the opposite direction to reported earnings. [Research on accruals and profitability](https://www.sciencedirect.com/science/article/pii/S0165410118301253) explains why both demand and input costs matter. The [SEC's guidance on free cash flow](https://www.sec.gov/rules-regulations/staff-guidance/corporation-finance-interpretations/non-gaap-financial-measures) cautions against treating it as cash available after all commitments.

| Same outcomes for each rule | Early, 2012–2020 | Final, 2022–2025 | Final accuracy | Balanced accuracy | Macro F1 | Opposite directions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v6 | 254 / 545 | 197 / 414 | 47.58% | 48.92% | 47.68% | 31 |
| Cash confirmation | 263 / 545 | 211 / 414 | 50.97% | 48.94% | 49.50% | 20 |
| Always neutral | 245 / 545 | 192 / 414 | 46.38% | 33.33% | 21.12% | 0 |
| **Prior-year persistence** | **282 / 545** | **218 / 414** | **52.66%** | **50.69%** | **51.36%** | **17** |

**Where the extra hits came from.** Cash changed 63 final calls to neutral. It corrected 33 neutral outcomes, lost 10 correct positives and nine correct negatives, and turned 11 opposite-direction errors into neutral misses. Balanced accuracy, which gives each class equal weight, barely moved. Selecting the same number of calls at random by year, original direction and industry would have yielded about 204 hits on average. Cash got 211. Only 28 changes were in groups where the rule had a choice of which calls to change. [Independent calculation](finance/diagnostic.md) · [Expected hits](finance/selection.csv)

| Final outcome | Count | Correct, v6 → cash | False positives, v6 → cash | False negatives, v6 → cash |
| --- | ---: | ---: | ---: | ---: |
| Positive | 116 | 65 → 55 | 72 → 48 | 51 → 61 |
| Neutral | 192 | 80 → 113 | 74 → 104 | 112 → 79 |
| Negative | 106 | 52 → 43 | 71 → 51 | 54 → 63 |

A false positive means predicting the row's class incorrectly. A false negative means missing that class. Macro F1 averages the three class F1 scores. [Full confusion counts and uncertainty](final-metrics.csv) · [Early results](early-metrics.csv)

**The prespecified decision was negative.** On the frozen final sample cash beat v6 by 3.38 percentage points, above the required 3 points. The paired 95% interval was +0.23 to +6.77 points resampling 215 issuers, +0.28 to +6.53 across 51 industries and +1.48 to +5.33 across four years. Annual gains ranged from +0.76 to +5.38 points. Repeated peers and common economic shocks still link these observations. Cash fell seven hits short of persistence. No four-digit industry reached the 30 cases needed to assess its regression limit. The largest had 29. [Decision checks](final-limits.csv) · [Industry and period detail](final-subgroups.csv)

## What changes when sales are verified?

In [Johnson Outdoors' 2022 filing](https://www.sec.gov/Archives/edgar/data/788329/000114036122045097/jout-20220930.htm), sales were **$743.355 million** and interest income was **$0.807 million**. The annual parser selected the interest figure when it did not recognize the sales tag. That made a 5.99% net margin look like 5,513%. With the same peers, using reported sales in both years changes the score from 77.3 to 47.3, moving a positive call to neutral and eliminating one apparent cash win. [Original amounts and source links](finance/revenue-facts.csv)

The financial review identified 12 affected early grades and six final grades. The following checks are **post hoc**. Each uses identical cases for all models. No original grade was overwritten.

| Final comparison | Cases | v6 hits | Cash hits | Neutral hits | Persistence hits | Cash gain over v6, points | 95% issuer interval, points |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 414 | 197 | 211 | 192 | 218 | +3.38 | +0.23 to +6.77 |
| Exclude groups using investment income | 408 | 193 | 206 | 190 | 215 | +3.19 | −0.24 to +6.51 |
| Also exclude groups with different sales amounts | 342 | 165 | 176 | 162 | 184 | +3.22 | −0.29 to +6.67 |
| Substitute reported sales, keep peers fixed | 414 | 198 | 211 | 194 | 219 | +3.14 | 0.00 to +6.52 |

The same issue can affect which peers qualify, their size ordering and the realized outcome. Different sales concepts can cover different businesses within one company. Excluding every differing amount costs coverage and does not establish that each such filing was wrong. [Screened metrics](review-metrics.csv) · [Filing review and alternatives](finance/README.md) · [Affected groups](finance/revenue-groups.csv)

## Coverage and selection

We used [SEC filing rosters](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets) and [Company Facts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). The 1,930 new issuers exclude all companies attempted in the first two annual reviews and the quarterly pilot. Both sets of predictions were sealed before either set of grades was computed. Skipping the 2021 origin kept all early deadlines before the first final forecast. **959 new graded company-years** cover 399 issuers in 79 industries. The 1,575 synthetic cases are separate. [Source register](sources.csv) · [Sampling](sampling.csv) · [Prediction receipt](forecasts.utc)

| Stage | Attempted | Nearest peers selected first | Complete peers selected first | Graded | Graded share of attempts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Early | 7,941 | 158 | 723 | 545 | 6.86% |
| Final | 3,329 | 92 | 492 | 414 | 12.44% |
| Total | 11,270 | 250 | 1,215 | 959 | 8.51% |

Checking completeness before sorting peers by sales preserves 45/45 required weight units. It added 965 calls and 764 grades. In the final period, the additional 342 grades yielded 165 cash hits versus 158 for v6. The remaining 72 yielded 46 versus 39. Final target gaps included 1,591 missing debt ratios, 1,279 unavailable earnings growth rates and 569 missing cash margins. These counts overlap. Unknown debt and capital spending stayed missing. [Missing evidence](missing.csv) · [Paired sensitivity](sensitivity.csv)

Of 78 ungraded final calls, 54 lacked a usable peer result and 24 lacked a target result. The rules disagreed on 16. If all 492 were resolved the paired gain could range from −0.41 to +6.10 points. We assigned no grades to missing cases. Among issuers absent from the 2026 sample, only 38 of 65 final predictions could be graded, versus 376 of 427 still present. Selection, changes in filing status, acquisitions and delistings can all matter. Eligibility favors established firms with positive prior earnings and comparable, complete reporting. Excluding prior rosters also changes the mix of survivors. [Coverage and attrition](coverage.csv)

## What else we tested

- **Operating margin** gave 201 hits against v6's 181 and persistence's 200 in 374 final comparisons. After excluding the six affected groups it tied persistence at 197 of 368. The industry-specific rule tied persistence at 211 of 403 before exclusions and trailed by one afterward.
- **Other individual factors.** Against 197 v6 hits, net margin gave 213, sales growth 204, earnings growth and margin change 194 each, lower leverage 196 and liquidity 178. Prioritizing fiscal proximity over sales size gave 196. We did not select a winner from these exploratory tests. [Paired results](final-paired.csv)
- **Debt service.** Comparing operating income to positive interest expense across entire groups covered only 24 final cases. The target-only shortfall rule changed none of 81 calls. Testing free cash flow against the current portion of long-term debt gave 125 of 253 versus 122 for v6 and 139 for persistence. That balance can differ substantially from scheduled principal. [Five original filings and a debt sensitivity](finance/filing-audit.md)
- **Economic conditions.** Cash gained seven hits in 377 early cases with May unemployment of at least 5%. No final year met that condition. When the June federal funds target upper bound was at least 4%, cash gained ten in 338 final cases. It gained four in the other 76. These are small numbers of years and do not establish a causal effect. [Original labor and Federal Reserve releases](conditions.csv)
- **Guidance and news.** Across 80 additional quarterly calls at five companies, management's midpoint reduced final mean absolute sales error from 3.09% for repeating growth to 2.50%. Adjusting for earlier errors reduced it to 1.79% but hurt lululemon. Only 11 of 40 outcomes were inside the range. All three sales declines came from Jabil. Neither rule passed its decision limits. Releases and duplicate news stories earned no annual points. [Study, revisions and original sources](events/README.md)

## Next annual reports

| Research ledger | Companies | Industries | Cash differs from v6 | Graded by 12/12/2026 |
| --- | ---: | ---: | ---: | ---: |
| [Original forecasts](../cycle-2/forward-predictions.csv) | 95 | 18 | 14 | 0 |
| [Separate cycle 3 forecasts](prospective-predictions.csv) | 50 | 14 | 10 | 0 |

The 95 were recorded earlier the same day. A same-day refresh was correctly refused and the archived check still showed all pending. No investment-income fallback was found in those baselines. Ten issuers report different sales amounts across concepts, affecting 30 groups. Preserve these groups and flag the ambiguity when interpreting them. [Per-group flags](prior-ledger-sales.csv)

The new [prospective protocol](prospective.md) requires unambiguous sales in both periods for every member when predicting and grading. Its 50 issuers are disjoint from the original 95. Keep the panels separate. Both deadlines are **06/03/2028**. Missing or late evidence receives no grade. No schedule was enabled. [On-demand checks and reproduction](reproduction.md)

The application still requires at least 30 eligible prospective observations, 75% direction matches and a 95% Wilson lower bound of at least 75%. These research files contribute zero validation cases. A model change requires credible improvement on unseen data and explicit user approval.

[Independent financial review](finance/README.md) · [Independent QA](qa/README.md) · [Reproduction and test evidence](reproduction.md) · [Cycle 2](../cycle-2/README.md)
