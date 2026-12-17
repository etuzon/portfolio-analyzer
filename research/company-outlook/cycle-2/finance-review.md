# Independent financial review • 12/12/2026

**Keep v6.** The financial review accepts the paired historical results for research. The prespecified margin rule fell short of its promotion criteria. The 95 forward comparisons remain pending. No outcome from this exercise counts toward the application’s validation gate.

## Decision on the held-out years

In the 337 final comparisons, the margin rule matched **179 (53.12%)** against 171 (50.74%) for v6, 155 for always neutral and 168 for persistence. It neutralized 27 directional calls, turning 15 misses into hits and seven hits into misses. The other five remained wrong but avoided predicting the exact opposite direction. The net gain came from matching more neutral results. Correct positive calls fell from 45 to 41 and correct negatives from 42 to 39.

| [Predeclared test](protocol.md) | Independent result |
| --- | --- |
| Gain of at least 3 percentage points | **Failed** at +2.37 points. With this denominator the minimum was 11 extra hits. The rule gained eight. |
| Issuer-cluster 95% lower bound above zero | **Failed**. The paired interval was −0.31 to +5.22 points across 187 issuers. |
| Identical coverage and beat both simple benchmarks | Passed on the final sample. The early rule lost to both simple benchmarks, with 326 hits against 360 neutral and 327 persistence. |
| Balanced accuracy and macro F1 within one point of v6 or better | Passed. Balanced accuracy rose from 49.93% to 50.59%. Macro F1 rose from 49.87% to 51.20%. |
| No increase in opposite-direction errors | Passed. Reversals fell from 26 to 21. |
| No loss greater than five points in any year or industry with at least 30 results | Passed where testable. Only one of the 32 final industries reached 30 results. All three final years qualified. |

The paired 95% gain intervals from resampling industries and years were +0.30 to +4.33 and +0.81 to +4.59 points respectively. Three calendar years provide little independent information about cycles. Shared peers also couple comparisons across issuers. Separate resampling by each dimension leaves other dependencies intact.

## Selection and missing outcomes

| Group | Attempts | Forecasts using nearest peers before checking completeness | Forecasts selecting complete peers first | Graded |
| --- | ---: | ---: | ---: | ---: |
| Early | 6,590 | 94 | 898 | 676 |
| Final | 1,703 | 67 | 414 | 337 |
| Forward | 531 | 14 | 95 | Pending |

Final coverage was 24.31% for issued forecasts and 19.79% for graded outcomes. Selecting complete peers changes both the attainable coverage and the peer medians. The gain over the first review’s coverage cannot be attributed to the margin rule or to a parser repair. See the separate [original-filing audit](filing-audit.md).

Eight of the 77 ungraded final outcomes involved a disagreement between v6 and the candidate. If every outstanding result became comparable, the gain could range from zero to +3.86 points across 414 forecasts. This bounds the impact of missing labels on the observed pair, without assigning any missing result a grade. The sample excludes late baseline filers and issuers with non-December fiscal ends. Departures after selection can still distort outcomes. A firm’s absence from a later roster does not establish a delisting.

## One cohort explains the tradeoff

The following check uses the annual 10-Ks for the 30/06/2023 forecast and next-year results, in USD millions. The model uses net income attributable to the issuer where that tag is available.

| Issuer and original filing | 2022 income / revenue | 2022 net margin | 2023 income / revenue |
| --- | ---: | ---: | ---: |
| [Marriott](https://www.sec.gov/Archives/edgar/data/1048286/000162828023003485/mar-20221231.htm) | 2,358 / 20,773 | 11.35% | [3,083 / 23,713](https://www.sec.gov/Archives/edgar/data/1048286/000162828024004372/mar-20231231.htm) |
| [MGM](https://www.sec.gov/Archives/edgar/data/789570/000078957023000008/mgm-20221231.htm) | 1,473.093 / 13,127.485 | 11.22% | [1,142.180 / 16,164.249](https://www.sec.gov/Archives/edgar/data/789570/000078957024000005/mgm-20231231.htm) |
| [PENN](https://www.sec.gov/Archives/edgar/data/921738/000092173823000010/penn-20221231.htm) | 222.1 / 6,401.7 | 3.47% | [−490 / 6,362.9](https://www.sec.gov/Archives/edgar/data/921738/000092173824000012/penn-20231231.htm) |
| [Red Rock](https://www.sec.gov/Archives/edgar/data/1653653/000165365323000004/rrr-20221231.htm) | 205.457 / 1,663.786 | 12.35% | [176.004 / 1,724.086](https://www.sec.gov/Archives/edgar/data/1653653/000165365324000004/rrr-20231231.htm) |

Marriott’s starting margin exceeded its peer median by just 0.13 points. MGM’s trailed by 0.13. Both v6 scores indicated positive comparisons, at 81.1 and 74.0. The shadow rule changed both to neutral. A year later Marriott’s revenue growth and margin exceeded peer medians by 10.53 and 5.94 points, so the rule lost a hit. MGM’s growth exceeded the median by 19.51 points but its margin trailed by 3.14, so the rule gained one. The same industry code groups companies with materially different lodging and gaming operations. Different ownership shares also affect how much consolidated income reaches the parent.

## Debt quality within scored forecasts

Some issuers supply all three debt tags but give different scopes to the figures. The original v6 calculation retained the explicit total. As a **post hoc input sensitivity only**, I replaced it with the sum of the two same-filing components wherever all three existed, keeping the group and every other input fixed. The exercise used no outcome labels to choose a preferred value.

| Group | All three debt tags | Unequal totals | Changed scores | Changed v6 directions |
| --- | ---: | ---: | ---: | ---: |
| Early | 466 | 123 | 74 | 2 |
| Final | 230 | 55 | 13 | 0 |
| Forward | 49 | 17 | 2 | 0 |

Two original reports show why neither source should automatically override the other. [Aqua America, 31/12/2018](https://www.sec.gov/Archives/edgar/data/78128/000007812819000002/wtr-20181231x10k.htm) uses 1,604.233 for subsidiary debt alone. Its consolidated carrying value is 2,398.464 noncurrent plus 144.545 current, reconciling to 2,563.660 less 20.651 issuance costs. Conversely, [Stoneridge, 31/12/2022](https://www.sec.gov/Archives/edgar/data/1043337/000104333723000013/sri-20221231.htm) has a 167.802 revolver outside the generic noncurrent tag. Adding it to 1.450 current recovers the 169.252 total. Investigate conflicts against the notes before changing any active normalization rule. The table does not establish which measure was correct in every case.

## Other hypotheses and scope of review

Cash confirmation had 185 final matches but only 325 early matches, behind both early simple benchmarks. Treat the final result as a hypothesis for fresh testing given multiple variants and shared outcomes. Full-cohort interest coverage yielded no early grades and nine final grades. The separate [target-only rule](interest.md) changed just two of 61 eligible early calls and one of 87 final calls. These observations cannot establish a dependable debt-service effect. The [quarterly pilot](events/protocol.md) offered a short-horizon revenue check. All 14 outcomes and the prior-quarter benchmark pointed up year over year. The pilot cannot validate annual joint direction.

Run `./.venv/bin/python research/company-outlook/cycle-2/finance_check.py` from the project root. The independent check uses decimal arithmetic on archived USD facts without importing the application or the research scoring modules. It matched the 1,407 sealed scores and calls, 1,013 historical grades, confusion counts, balanced accuracy, macro F1, reversal counts, paired primary gain intervals and decision thresholds. It checks the timing and peer identities of included reports and counts exclusions from the attempt and grading ledgers. It does not certify every excluded filing or every underlying XBRL tag. No forecast was rescored in storage.

**Financial sign-off is limited to the research conclusion.** Further prospective evidence, unchanged application validation requirements and user approval are still required for any model switch. The direction describes next-year financial statements relative to peers. No claim about share prices, returns or individual investment suitability follows.
