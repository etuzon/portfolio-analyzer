# Company Outlook · Cycle 11

**13/12/2026 · F-011 and F-012 · Local research only**

[Interactive report in English](report/index.html) · [דוח אינטראקטיבי בעברית](report/index.html?lang=he) · [Methods and results](methods.md) · [Financial review](finance/README.md) · [Independent QA](qa/README.md) · [Reproduce](reproduction.md)

**Keep annual v6 unchanged. Put the next effort into verifying financial statements before issuing forecasts.** We found real errors that can reverse a forecast, but neither replacing the earnings numerator across the board nor using business descriptions to pick peers improved accuracy. The existing model also has material weaknesses. On previously evaluated annual observations, repeating the prior year and always choosing neutral both beat v6. Maintaining it preserves the comparison while independent evidence accumulates.

A fresh SEC check covered all 380 companies behind the 348 existing forecasts. **None had an eligible new result.** Four additional panels contain 61 forecasts for future standalone quarters. All **409 forecasts in 15 separate panels** are pending. No new prospective accuracy estimate is available. The 500 independent historical evaluation target also remains open. There has been no change to original predictions, grades, thresholds, application scoring or history. No monitoring, release or deployment.

## Which changes helped?

These are **known US outcomes** at the 12 December origins in 2020–25. Compare each row horizontally on exactly the same companies, peers for grading and results. The smaller sample is the intersection where all four methods issued a call and the original outcome was available. The income test uses group profit where supported. The peer test uses similarity of dated business descriptions within industry.

| Outcome | All four can be graded | Original | Income change alone | Peer change alone | Both |
|---|---:|---:|---:|---:|---:|
| Year then ending, annual v6 as reference | 574 | 261 · 45.5% | 259 · 45.1% | 245 · 42.7% | 242 · 42.2% |
| Following Q1, standalone Q3 as reference | 619 | 381 · 61.6% | 378 · 61.1% | 356 · 57.5% | 356 · 57.5% |

The combined change lost 19 annual and 25 quarterly hits. Severe positive-to-negative or negative-to-positive errors increased from 58 to 60 and from 23 to 31. Allowing for both linked firms and shared years, the 95% resampling ranges for the change in accuracy span −8.26 to +1.39 and −8.37 to +0.56 percentage points. These are descriptive ranges across six years. They give little reason to expect a material gain. [Identical samples](common.csv) · [All 119 comparisons](metrics.csv) · [Joint sensitivity](crossed.csv)

* **Annual.** On all 723 graded groups out of 850 attempts, v6 matched 333, prior-year repetition 369 and neutral 351. Nine months matched 600. Those months already account for most of the year being measured. The result says little about a year wholly in the future.
* **Following Q1.** On 744 graded groups out of 850 attempts, standalone Q3 matched 458, nine months 410, annual v6 plus both Q3 terms 346, neutral 329, prior-year repetition 314 and v6 alone 304. This supports keeping Q3 as a separate research benchmark. These dates, issuer groups and results were already known.
* **Reliability.** When both other signals agreed with Q3, 191 of 296 graded forecasts were correct (64.5%). Accuracy was 61.6% without the filter. The filter issued only 346 of 850 calls, withheld 267 correct predictions including 160 directional signals, and avoided 24 severe errors. The four financial evidence checks did not consistently order accuracy. Neither measure justifies publishing a probability. [Calibration](calibration.csv) · [Rates](bands.csv)

## What changed after reading the statements?

The [audit of all 77 Cycle 10 groups](finance/README.md) covers 231 issuers. The original 22 comparative warnings and 46 earnings-scope warnings overlap in 13 groups. Correct-period searches and statement review reduced the comparative set to 18 for follow-up. Of 68 earnings differences, 67 reconcile arithmetically, including a preferred allocation. Only five groups have an explicit consolidated total for every member. The partial change moves one Q3 call, [Andersen](https://www.sec.gov/Archives/edgar/data/2065708/000206570826000009/andg-20260930.htm), from negative to neutral. A different continuing-income test changes one other call, [Sylvamo](https://www.sec.gov/Archives/edgar/data/1856485/000185648526000044/syl-20260930.htm). The original calls remain the ones to grade.

The distinction matters even when the class stays the same. [Abbott](https://www.sec.gov/Archives/edgar/data/1800/000162828026070154/abt-20260930.htm) reported 14.46% sales growth. Its [7% comparable figure](https://www.sec.gov/Archives/edgar/data/1800/000162828026066601/abt-2026q3xexhibitx991.htm) also adjusts acquisition scope and other items. [Tuya](https://www.sec.gov/Archives/edgar/data/1829118/000110465922052200/tuya-20211231x20f.htm) reported a loss where one machine-readable total had the opposite sign. [Six original statements](finance/quarter-sources.csv) show how a cost tagged as sales and another peer's nonoperating income can determine which quarterly rule appears to win. [Company investigations](methods.md#what-went-wrong) · [Original and alternative inputs](finance/members.csv) · [Peer groups](selection.csv)

## Independent evidence and its limits

The [ten prior studies](history.md) are exposed. Two additional [isolated historical tests](validation.md) withheld actual values from a separate forecast process, excluded previously exposed identifiers, signed the forecasts and then extracted outcomes. They examined different reporting populations and periods. Neither validates v6. Their results are now known.

* Three foreign annual waves produced 429 calls and 210 mechanical grades across 107 issuer-set and year combinations. There were 97 distinct sets across years, [at most 46](independence.csv) with no company repeated. The final wave yielded 33/68 with partial group income versus 34/68 with persistence. All three changed directions came from one shipping trio. Different currencies, IFRS and US GAAP were kept in separate groups.
* The additional Q2-to-Q3 experiment produced 47 calls and 20 mechanical grades. Only five connected groups across two productive origins remain. The single apparent gain is sensitive to the two revenue defects. The 2019 wave produced no calls.
* The local process cannot certify that public information was unknown to all people. Statistical dependence, adverse selection from issuer exclusions, scope defects and missing outcomes all reduce evidential weight. The [3,528 controls](controls-results.csv) test arithmetic only. The [power calculation](methods.md#how-many-pairs) gives about 989 annual or 1,139 Q1 independent graded pairs for a three-point text-peer effect under the respective observed discordance rates. Cycle 10's 915 is specific to its own comparison.

## Ranked decisions

These correspond to the interactive report. Evidence strength refers to the decision, so a strong case for keeping a benchmark does not imply high forecast accuracy. Risk is the risk of following that recommendation, with the last row rating the proposed automation. The rankings are judgments. No return series, trading strategy or monetary value of an error was assumed.

| Rank | Decision | Expected benefit | Evidence | Effort | Financial risk |
|---:|---|---|---|---|---|
| 1 | Keep annual v6 and the original gates as a stable comparison | High | High · no replacement qualified | Low | Low with explicit accuracy limits |
| 2 | Verify dates, control, sales and profit before grading or normalizing | High | High · confirmed statement errors | Moderate | Low with both bases preserved |
| 3 | Track reason-specific evidence gaps separately from direction | High | Moderate · actionable exceptions, weak ordering by count | Moderate | Low as an internal check |
| 4 | Expand prospective testing across independent years and ownership groups | High | High · current evidence too dependent | High | Low in a separate study |
| 5 | Withhold unsupported classifications in future research and test broader filters | Moderate | Moderate · many missed hits under broad exclusions | Moderate | Moderate selection risk |
| 6 | Keep standalone quarters in separate research | Moderate | Moderate · promising known Q1 comparisons | Moderate | Moderate horizon risk |
| 7 | Verify peer economics manually and defer automatic swaps | Moderate | Moderate · real mismatches and weaker automatic replacements | High | Moderate judgment risk |
| 8 | Defer public probabilities and automatic earnings substitution | Low benefit from automation now | Low · poor transfer and few changes | High | High risk of false precision |

## Next observations

Follow the [original order](history.md#existing-evaluation-sequence), [older ledger](forward/ledger.csv), [additional contracts](forward/protocol.md) and [manual verification guide](forward/reproduction.md). Record first guidance announcements through 31/03/2027 separately from filings through 30/04/2027. The seven Q1 panels have filing windows from 01/04/2027 to 30/06/2027. The four Q2 panels run from 01/07/2027 to 30/09/2027. Keep the 95 and 50 annual calls separate through 06/03/2028. Verify control, identity, periods and financial presentation of every original member. Preserve ineligible, missing and failed observations.

For the next genuinely independent test, arrange separate custody of dated input extracts and outcome access, verify family ownership before selection, choose one primary comparison for each horizon and recruit across reporting seasons. Freeze all terms before disclosing results. A second formula or a target rotation adds no independent event. The [live requirements](../../../.agents/skills/company-outlook-model/SKILL.md) still require at least 30 eligible current-model observations, at least 75% matches and a 95% Wilson lower bound of at least 75%. None of this research counts toward them.
