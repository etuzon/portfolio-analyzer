# Does nine months of results tell us what happens next?

F-011 · Cycle 7 · 12/12/2026 · Local research

[Explore the results in English or Hebrew](report/index.html) · [Test plan](protocol.md) · [Finance](finance/README.md) · [Independent QA](qa/README.md) · [Reproduce](reproduction.md) · [Pending forecasts](prospective.md)

**Keep v6 and its validation thresholds.** Repeating the direction of the first nine months was effective at estimating a year that was largely reported. For the following April–June quarter, the last three reported months alone did better. The nine-month rule failed its [predefined comparison](final-limits.csv). The study adds no live validation observations. The score describes relative financial performance. These tests say nothing about investment returns.

## What the time horizon changes

Consider the same **410 final company-year comparisons** for which all three results are available. The table counts correct calls. A company can appear in multiple years.

| Result being estimated on 12 December | First nine months | Q3 alone | Annual v6 | Repeat prior year | Always neutral |
| --- | ---: | ---: | ---: | ---: | ---: |
| That full year | **346** | 285 | 194 | 200 | 201 |
| That Q4, estimated by subtraction | 222 | **254** | 166 | 181 | 206 |
| Following Q2 | 209 | **232** | 167 | 171 | 198 |

The median company had already reported **74.37%** of its annual sales. Of the 346 annual successes, **86 missed both shorter periods**. Q4 had already begun and the subtraction can be affected by a change in accounting scope. All three months of the following Q2 were still ahead. Its prior-year comparison is inside the original nine months. [Financial reconstruction and an example from Everspin](finance/README.md) · [Matched results and uncertainty](finance/linked.csv)

## Primary test on the following Q2

For each target, compare year-over-year sales growth and net margin with the median of two or three companies in the same industry. Both gaps must exceed 1 and 0.5 percentage points respectively for a positive call, or fall below −1 and −0.5 for a negative call. Everything else with complete evidence is neutral. Use the same rules for the result. The two interim signals use the same filing, peers and reporting date. Annual v6 and annual repetition serve only as benchmarks here. The application makes no Q2 forecast.

Both periods were [recorded](forecasts.utc) before grading. Of 830 early forecasts made for 2012–19, 560 had results. Of 850 forecasts for 2020–25, 676 had results across 347 target companies and 60 four-digit industries. Only the final period decides the test.

| Method | Early hits / 560 | Final hits / 676 | Accuracy | Balanced accuracy | Macro F1 | Opposite directions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First nine months | 270 | 347 | 51.33% | 50.97% | 50.67% | 41 |
| Q3 alone | 277 | 383 | 56.66% | 56.23% | 56.10% | 31 |
| Annual v6 | 230 | 287 | 42.46% | 42.06% | 41.53% | 74 |
| Repeat prior year | 241 | 297 | 43.93% | 41.33% | 41.61% | 47 |
| Always neutral | 279 | 321 | 47.49% | 33.33% | 21.46% | 0 |

The final sample had 177 positive, 321 neutral and 178 negative results. Nine months produced 95 false positives and 93 misses for the positive class, versus 79 and 80 for Q3 alone. [All classes and confusion matrices](final-metrics.csv) · [Early results](early-metrics.csv) · [Year and industry results](final-groups.csv)

Nine months gained 8.88 percentage points over v6, 7.40 over repetition and 3.85 over neutral. It **lost 5.33 points against Q3**. Of 179 different calls it fixed 57 mistakes, spoiled 93 correct answers and missed 29 that Q3 also missed. It failed the requirement to beat all comparators and the requirement for a positive lower bound against Q3. Q3 led in five of six years. In 2024 the nine-month rule led by one case.

| Resampling unit | Units | 95% interval for nine months less Q3, percentage points |
| --- | ---: | ---: |
| Target issuer | 347 | −8.81 to −1.72 |
| Industry | 60 | −8.74 to −1.72 |
| Forecast year | 6 | −7.92 to −2.36 |
| Groups linked through any target or peer | 58 | −8.95 to −1.65 |

Each [paired comparison](final-contrasts.csv) uses 5,000 draws with seed 1102. Six years give limited evidence about economic regimes. The largest connected group contains 66 observations. None of these intervals resolves missing outcomes. The 174 ungraded cases include 37 disagreements. Giving every unresolved disagreement to one method or the other puts the full-sample gap between **−8.59 and +0.12 points**. [Reasons for missing results](outcome-gaps.csv)

## How much of the evidence is new?

There are **1,236 previously ungraded Q2 outcomes**. They exceed the numerical aim of 500 historical evaluations for a quarterly question. The original Q2 filings differ from those used for prior annual grades. Other filings can disclose the same amounts. The [exposure analysis](finance/README.md) limits what can be claimed.

- Only **5 early and 382 final** comparisons had no explicit standalone Q2 sales or income for any member in the earlier annual or interim extracts. In those 382 final cases nine months matched 207, Q3 matched 224 and v6 matched 170. The issuer interval against Q3 reaches zero.
- Also excluding outcome months embedded in later annual or nine-month forecast inputs leaves 91 final cases, with 48 versus 53 correct. Excluding familiar Q3 inputs as well leaves 52, with 27 versus 30. A separate, stricter check for earlier aggregates leaves only one forecast year.
- The 1,382 same-year annual grades include 1,209 previously graded targets and 169 others with familiar target result filings. All four remaining cases involve familiar peer filings. **No annual group was wholly new.** The 750 implied fourth quarters are diagnostics. Never add these grades, the separate guidance study or the 3,675 simulations to live validation.

## Why so few companies qualify

The [first review](../README.md) graded 92 of 1,320 primary attempts. This study uses a different calendar and a more demanding quarterly comparison. Its own final coverage is 676 of 17,312 attempts, or **3.90%**. Requiring all seven v6 measures, exact calendar periods and usable peers limits coverage well before a result can be observed.

| Eligibility step | Early | Final |
| --- | ---: | ---: |
| December year-end attempts | 24,293 | 17,312 |
| Supported annual sales and comparison | 15,694 | 11,493 |
| Complete comparable calendar inputs | 2,457 | 2,046 |
| At least two potential annual peers | 1,372 | 1,247 |
| Issuer passes interim and control checks | 1,006 | 978 |
| Both interim calls with comparable peers | 830 | 850 |
| Following Q2 grade | 560 | 676 |

Among final attempts with a single missing measure, 2,235 lacked earnings growth, 1,649 lacked debt and 322 lacked free cash flow. A loss or an unavailable accounting comparison can make a growth rate unusable. Keep missing values blank. The [statement review](finance/definitions.md) reconciles debt, leases, capital spending and different issuer definitions of free cash flow. Replacing the debt or cash spending definition separately changed 23 or 32 final v6 scores, without changing a final Q2 class.

Holding the nearest annual group fixed would have allowed 537 final forecasts. Selecting the nearest eligible peers after interim checks added 313. Among the 228 added grades, nine months matched 121 and Q3 matched 139. There was no requirement to survive until 2026. Only 75 of 117 forecasts for targets absent from the June 2026 roster could be graded, versus 601 of 733 for those present. A roster absence cannot establish delisting. Differential coverage can still bias results. [Selection](coverage.csv) · [Missing measures](missing.csv) · [Subsets](samples.csv)

## Alternatives and checks

The [economic rationale](finance/diagnostic.md) is that a longer window smooths one-off effects and a shorter one can reveal recent changes. To check the distinction after grading, we switched just the growth comparison to Q3 and got 371 correct, then just margin and got 356, up from 347. Changing both gave 383. The thresholds interact. Repeating the preceding Q2 gave 287 hits on 636 available cases, versus 332 for nine months and 363 for Q3. [Components](components.csv) · [Seasonal comparison and sensitivities](sensitivity.csv)

Each [annual factor](../cycle-3/protocol.md#hypotheses) was also tested separately against v6 on its own eligible subset. The table gives correct calls for the following Q2. The tests cover demand, profitability, cash conversion, liquidity and financing pressure. Their different sample sizes and the number of comparisons make a ranking unreliable. None changes the primary decision.

| Single change | Graded | With change | Same cases under v6 |
| --- | ---: | ---: | ---: |
| Sales growth / net margin, independently | 676 | 301 / 304 | 287 |
| Earnings growth / margin change | 676 | 288 / 289 | 287 |
| Free cash flow margin / current ratio / lower leverage | 676 | 289 / 306 / 313 | 287 |
| Operating margin | 579 | 268 | 254 |
| Peer interest coverage | 6 | 2 | 1 |
| Suppress positives below 1× interest coverage | 106 | 52 | 51 |
| Suppress positives below 1× free cash flow to current long-term debt | 451 | 190 | 189 |
| Use a different factor by industry | 588 | 262 | 257 |
| Rank peers by net margin | 676 | 271 | 287 |
| Require cash support only with high unemployment / high rates | 676 | 296 / 279 | 287 |

[All matched scores](final-paired.csv) · [June selection conditions](conditions.csv) · [Original release receipts](condition-receipts.csv)

At May unemployment of at least 5%, nine months and Q3 had 92 and 111 hits out of 204. Below 5% they had 255 and 272 of 472. With a June policy ceiling of at least 4% they had 184 and 193 of 335. At lower ceilings they had 163 and 190 of 341. These are lagged US conditions at annual selection. The few years and common shocks prevent a causal interpretation.

## A separate test of management sales guidance

The [48-quarter study](events/README.md) tested Texas Instruments, ON Semiconductor and Microchip. A correction based on four earlier errors reduced mean absolute percentage error from **1.73% to 1.56%** on 24 final forecasts. The rule needed at least half a point of improvement and improvement at all three issuers. ON got worse. Despite 19 year-over-year declines, 17 of those quarters beat management’s midpoint. The evidence for repeated downside surprises remains limited.

One rounded result was visible in news during collection. Excluding it left a gain of 0.13 point. The [notice review](events/issuer-revisions.csv) distinguishes changed ranges from reminders. Keep the original ranges, date revisions separately and give repeated news no extra weight.

## What remains open

- Compare the three [software](../cycle-4/events/forward/README.md) and three [holiday-quarter](../cycle-6/events/forward/README.md) sales calls separately. First announcements are due by 31/03/2027 and filing checks by 30/04/2027.
- After grading, we chose to carry the two already recorded interim signals into a [Q2 2027 comparison](prospective.md). Only 29 of the original 95 and 31 of the separately screened 50 have both measures. They disagree in ten and four cases respectively. Check each group separately through 30/09/2027. Their small size limits what they can establish.
- Keep all 95 and 50 original FY2026 calls intact through 06/03/2028. The [control review](finance/identity.md) flagged 15 and 12 groups respectively for the interim comparison. An acquisition can change the business even when the SEC issuer identifier survives. Review the financial statements before interpreting any mechanical match.

All prospective results are pending. No monitoring was scheduled. The application, validation history and private data remain unchanged. Live validation still requires at least 30 eligible prospective observations, at least 75% matches and a 95% Wilson lower bound of at least 75%. Any model switch needs credible new evidence and approval.
