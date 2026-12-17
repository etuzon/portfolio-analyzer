# Company Outlook • cycle 2

12/12/2026 · F-011 · Local research · [First review](../README.md) · [Frozen protocol](protocol.md) · [All historical calls and outcomes](historical-comparisons.csv)

**Keep v6.** Requiring net margin to support a directional call yielded eight extra correct forecasts in 337 unseen historical comparisons. That is a **2.37 percentage point** gain. We required at least 3 points and an issuer-based 95% interval entirely above zero. The interval ran from **−0.31 to +5.22 points**. The result is consistent with a small loss as well as a useful gain.

The outcome is whether next year's revenue growth and net margin both beat their respective peer medians by more than 1 and 0.5 percentage points, both fall short by those amounts, or are mixed. Exact boundaries are neutral. This exercise provides no evidence about stock returns.

## What changed in the forecasts

The candidate kept a v6 positive only when current net margin was more than 0.5 percentage points above the peer median. A negative required the reverse. Other calls became neutral. Both rules received the same original filings and peers. No score, weight or application threshold changed.

| Rule | Early matches out of 676 | Final matches out of 337 | Final accuracy | Balanced accuracy | Macro F1 | Opposite directions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v6 | 299 | 171 | 50.74% | 49.93% | 49.87% | 26 |
| **Margin confirmation** | **326** | **179** | **53.12%** | **50.59%** | **51.20%** | **21** |
| Always neutral | 360 | 155 | 45.99% | 33.33% | 21.00% | 0 |
| Repeat prior-year direction | 327 | 168 | 49.85% | 47.02% | 47.51% | 23 |

The candidate changed 27 final calls. It identified 15 additional neutral results, missed four previously correct positives and three previously correct negatives, and converted five severe reversals into neutral misses. The [Marriott and MGM example](finance-review.md#one-cohort-explains-the-tradeoff) shows how the same rule helped one issuer and hurt another. Both simple benchmarks beat the candidate in the early period.

| Actual result | Cases | v6 correct | Candidate correct | False positives, v6 → candidate | False negatives, v6 → candidate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Positive | 91 | 45 | 41 | 49 → 34 | 46 → 50 |
| Neutral | 155 | 84 | 99 | 69 → 81 | 71 → 56 |
| Negative | 91 | 42 | 39 | 48 → 43 | 49 → 52 |

False positives count predictions of the row's class when the result belonged to another class. False negatives count missed cases of the row's class. Balanced accuracy averages recall across all three classes. Macro F1 averages the three class F1 scores. See the [final matrices and intervals](final-metrics.csv) and [decision checks](final-limits.csv).

The gain was +0.81, +1.92 and +4.59 points in 2023, 2024 and 2025. Resampling 187 issuers, 32 industries and three years separately gave the issuer interval above, +0.30 to +4.33 points by industry and +0.81 to +4.59 points by year. Three years provide little evidence about variation across cycles. Only one industry had the 30 grades needed to test the industry regression limit. Shared peers and repeated companies create dependence even after each separate resampling check. [Year and industry detail](final-subgroups.csv)

## Where the sample came from

We used quarterly [SEC filing rosters](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets) and [SEC Company Facts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). The sample covers 1,467 issuers across the historical and forward rosters. We excluded **all 132 first-review issuers**, including from the peer sets. The 1,013 new graded company-years cover 374 issuers in 41 industries. Each counts once. The 1,323 synthetic checks count separately.

| Forecast date | Attempts | Nearest peers chosen before completeness check | Forecasts with complete peers selected first | Graded | Share of attempts graded |
| --- | ---: | ---: | ---: | ---: | ---: |
| 30 June, 2012–2021 | 6,590 | 94 | 898 | 676 | 10.26% |
| 30 June, 2023–2025 | 1,703 | 67 | 414 | 337 | 19.79% |
| Historical total | 8,293 | 161 | 1,312 | 1,013 | 12.22% |
| 12/12/2026 | 531 | 14 | 95 | Pending | — |

**Coverage comes from the peer rule.** We required the same industry code and fiscal end, all seven metrics and two or three qualifying peers. Selecting the nearest companies by revenue among those with complete reports gave 1,151 additional forecasts. Eligibility remained at 45/45. On the final sample, 55 grades came from groups that would already have qualified, with 35 candidate hits against 33 for v6. The other 282 grades yielded 144 versus 138. This reshapes peer medians and favors complete reporters. A different universe, fiscal calendar and original-accession rule preclude interpreting the change from cycle 1's 7% as a model improvement. [Coverage](coverage.csv) · [Paired comparisons](paired-subsets.csv) · [Exclusions](exclusions.csv)

**Missing evidence matters.** Of the 77 ungraded final forecasts, 52 lacked a qualifying peer result, 22 lacked a qualifying target result and three had a mismatched comparison period. Only eight involved competing calls. If all 414 settled, the paired gain could range from 0 to +3.86 points, without assigning grades to any of those 77. Absence from the 2026 sample was associated with lower follow-up coverage, 23/47 (49%) versus 314/367 (86%). Absence can reflect turnover, filer status, the sample cap, mergers or delisting. The study retains historical companies that fell out of the sample, but attrition and selection bias remain.

**Reporting dates matter.** The 2022 gap kept all early deadlines before the final test. We froze both historical sets of calls before opening grades and used the first qualifying annual filing for each outcome. The next original filing itself reported a different prior sales figure for at least one cohort member in 67 final comparisons. The earlier input stayed fixed. Among the other 270 comparisons the margin rule matched 147 and v6 matched 141. The study uses original annual accessions to constrain revisions. The live service may have later information available by a given cutoff. See the [source register](sources.csv) and [method](protocol.md).

**The first review's missing inputs deserve targeted repairs.** Eleven original annual filings supplied evidence for 39 additional input-complete comparisons in that old panel. None entered this test. A missing current debt balance cannot be assumed zero. A capital spending tag covering the full amount at Lilly covered only part at EOG. For 55 of 230 final targets with all three debt tags, the total differed from the component sum. A separate substitution check changed 13 final numeric scores and no directions. [Filing audit](filing-audit.md) · [Financial review](finance-review.md#debt-quality-within-scored-forecasts)

## What to test next

**Free cash flow margin is the strongest lead for a fresh comparison.** Keeping a directional v6 call only when free cash flow margin agreed gave 185/337 (54.90%), 19 reversals and 50.52% balanced accuracy. Its 14 extra hits came from correcting 30 calls while losing 16 hits. This was one of several exploratory tests. It trailed both simple benchmarks in the early period. Choosing it now on these same outcomes would overstate the evidence.

| Separate exploratory test | Early hits | Final hits | Interpretation |
| --- | ---: | ---: | --- |
| Revenue growth | 309 | 165 | Demand growth alone lost six final hits against v6. |
| Net-income growth | 296 | 170 | A volatile earnings base gave little separation. |
| Change in net margin | 300 | 175 | Four additional final hits. |
| Free cash flow margin | 325 | 185 | The final gain came with fewer correct directional calls. |
| Lower long-term debt / revenue | 300 | 161 | Final balanced accuracy fell to 40.37%. |
| Current ratio | 319 | 177 | More correct neutral calls, lower balanced accuracy. |
| Cash confirmation only for SIC 10–39 | 306 | 177 | A broad mining, construction and manufacturing split. |
| Cash confirmation only in years with elevated unemployment | 317 | 171 | No elevated-unemployment year in the final sample. |
| Peers selected by CIK order | 301 | 154 | Lost 17 final hits on the original reference outcome. |

Cohort interest coverage was available for **zero early and nine final** grades. Seven of those nine matched, tying persistence. A [target-only follow-up](interest.md) changed one of 87 final calls. Its 45 hits trailed neutral (50) and persistence (49). No dependable debt-service conclusion follows. [Early results](early-metrics.csv) · [Final results](final-metrics.csv)

The cycle test used the [original May unemployment releases](labor.csv) available each June, with 5% as a declared cutoff. In the 452 early cases above or at that cutoff, cash confirmation raised matches from 194 to 212. It remained inactive in the 224 other early cases and all final years. The [June 2020](https://www.federalreserve.gov/newsevents/pressreleases/monetary20200610a.htm) and [June 2023](https://www.federalreserve.gov/newsevents/pressreleases/monetary20230614a.htm) Federal Reserve statements describe materially different demand and financing environments. A single employment cutoff cannot establish the phase of a business cycle or the cause of a change in accuracy.

**Guidance helped estimate sales in a narrow pilot.** Across 14 AMD and NVIDIA quarters the midpoint's mean absolute percentage error was 5.22%, compared with 12.59% for repeating last quarter. Both predicted rising year-over-year sales every time, and only two actuals fell within guidance. Ten results were announced before the periodic filing. In 1,709 original 8-Ks, both potentially adverse Item 2.04 cases were issuer-directed redemptions. A code alone cannot establish distress. No annual points were assigned for announcements, press coverage or guidance. [Pilot, dated sources and past-error test](events/README.md)

## Forward comparison

The [95 paired forecasts](forward-predictions.csv) cover 18 industries. Nine margin calls and 14 cash calls differ from v6. The [recording receipt](forward-record.json) and [checksums](forward.sha256) preserve what was recorded. All 95 were [pending on 12/12/2026](forward-initial-check.csv). The annual period is still open, and the deadline is 06/03/2028. This is a local research record with no active monitoring schedule. It contributes zero observations to the application's validation gate.

Use the [reproduction instructions](reproduction.md) to check later results. Keep each original group intact. Require fresh evidence and user approval before changing the model. The application continues to require at least 30 qualifying prospective observations, a 75% match rate and a 95% Wilson lower bound of at least 75%.

[Independent financial review](finance-review.md) · [Independent QA](qa-review.md) · [Reproduction and test evidence](reproduction.md)
