# Company Outlook · Cycle 19

15/12/2026 · [Interactive report](report/index.html) · [עברית](report/index.html?lang=he) · [SQLite evidence](evidence.sqlite3) · [Reproduce](reproduction.md) · [Request](request.md)

**The 75% reliability objective remains unmet. Keep v6 unchanged. Do not trade, clear an existing alarm or change a score using these rules.** A practical improvement today is to ask what portion of the next year's profit is still exposed, look back past a single good quarter and date the first contradictory evidence. That calls for selective investigation. No prospective accuracy or return improvement was established.

The strongest test against the collections hypothesis came from the firms where **both** v6 and Q3 gave no warning. Of 237 known annual outcomes, 98 deteriorated and 13 moved from operating profit to loss. Only 20 had a tagged write-off rate. **Six of ten warnings and six of ten non-warnings deteriorated.** None of the 13 severe cases was newly caught. Twelve lacked the needed rate and Beasley had a falling, ambiguously defined debit. The [financial reviewer](finance/review.md) found that every one of the six apparent hits would still deteriorate excluding both years’ credit charges. In [QA’s independent Australian test](qa/challenge/README.md), written-off amounts missed Hills and warned on Brambles on the two direct pairs.

The most useful additional facts concerned the economics of the customer rather than the allowance line. [Maytronics' residential backlog](https://brand.maytronics.com/m/713ae8b6af8423a6/original/Maytronics-2023FY-PR-EN.pdf#page=32) nearly halved. [Gray's customers generally prepaid political advertising](https://www.sec.gov/Archives/edgar/data/43196/000143774923030854/gtn20230930_10q.htm). [A local regulator](https://www.aqmd.gov/docs/default-source/news-archive/2023/ccl-oa-approved-sept7-2023.pdf) had already ordered landfill abatement before the Waste Connections charge-off signal. Different firms needed different questions.

## What would one extra review find?

In 781 US December decisions, 749 had both baseline calls. Of those, 665 had a comparable outcome. On those same 665 the union of v6 down and Q3 deterioration caught **164/262**, including **40/53** severe transitions, with **264** false alarms. It was correct 303 times. Aiming for accuracy alone would reward silence, correct 403 times while missing every decline. Of 260 cases where both baselines were silent, 23 still lack a comparable outcome.

Each row below adds only this one check, preserving existing warnings. There is no claim that the checks can be added together. The first count is graded evidence out of 237. Added alarms refer to companies without the specified decline, which may nevertheless have other difficulties. Reviews count additional graded warnings. [All switches](overlay.csv) · [Silence and missingness](silent.csv) · [Fallback policies](memory.csv)

| Extra warning | Available | Declines caught | Of which severe | Added alarms | Reviews per catch | Break-even cost ratio |
|---|---:|---:|---:|---:|---:|---:|
| Write-offs / sales | 20 | 6 | 0 | 4 | 1.67 | 0.67 |
| Current contract assets / sales | 47 | 10 | 0 | 12 | 2.20 | 1.20 |
| New warranties / sales | 16 | 4 | 1 | 4 | 2.00 | 1.00 |
| Receivables / sales | 176 | 32 | 7 | 47 | 2.47 | 1.47 |
| Receivable cash absorption / sales | 160 | 40 | 6 | 46 | 2.15 | 1.15 |
| Q3 sales down | 237 | 29 | 5 | 28 | 1.97 | 0.97 |
| Peer median operating margin change below −0.5 pp | 216 | 40 | 8 | 48 | 2.20 | 1.20 |
| Earlier Q1 decline, exploratory | 236 | 30 | 6 | 56 | 2.87 | 1.87 |
| Previous year's Q3 decline, exploratory | 232 | 46 | 8 | 59 | 2.28 | 1.28 |
| v7 down | 237 | 12 | 3 | 20 | 2.67 | 1.67 |
| Cycle 17 | 191 | 18 | 3 | 26 | 2.44 | 1.44 |
| Cycle 18 | 32 | 2 | 1 | 5 | 3.50 | 2.50 |
| Nine months | 237 | 19 | 5 | 31 | 2.63 | 1.63 |
| Last full year | 236 | 39 | 4 | 54 | 2.38 | 1.38 |

The last column is extra false alarms divided by extra detections. To justify the addition, avoiding a missed decline would have to be worth more than that multiple of a false alarm, assuming no separate cost of reviewing true alarms. If all reviews cost money, use the preceding column and the benefit per discovery. The table assigns no loss weights. For the sector test, counting **only** a severe transition as success would require 88 reviews for eight discoveries, with 80 non-severe results. The two older-quarter controls were prompted by outcomes and cannot be promoted. [Methods and financial disposition](methods.md)

**How early?** For the [13 joint misses](causes.csv), the median interval from Q3 filing to the eventual annual filing was 488 days. The first qualifying target-year quarterly filing was only 273 days away, or 272 using the located releases. From the actual December decision the release interval was 232 days. In nine cases Q1 or Q2 of the **origin** year had already warned. The median first such signal in the origin-to-target grid was 92 days **before** Q3. These are possible windows for investigation. No method earned 488 days of incremental warning. [Timing, amounts, alternative explanations and credit events](investigations.md)

## Replacements on the same rows

[Cycles 1–18 and all 69 earlier disagreements](history.md) · [Native model outcomes](native.csv) · [All paired comparisons](pairs.csv) · [Common samples](common.csv) · [Coverage](coverage.csv)

The native three-way **peer** benchmark remains separate. On 500 historical FY+1 peer outcomes v6 matched 195, v7 255, Q3 peer repetition 275, nine months 249, persistence 208 and neutral 231. The [implemented contract](../../../app/outlook_scoring.py) evaluates peer-relative revenue growth and net margin. No distinct stored v6 absolute early warning was found. In the following tables only the negative classification acts as an alarm. Experimental transfers to other horizons do not change production.

| Method vs Q3 on its own matched support | Issued / 781 | Graded pairs | Correct vs Q3 | Detections gained / lost | Alarms added / cleared | Severe gained / lost |
|---|---:|---:|---:|---:|---:|---:|
| Write-off rate | 46 | 45 | 23 vs 17 | 6 / 1 | 5 / 6 | 0 / 0 |
| Current contract asset rate | 112 | 96 | 52 vs 48 | 13 / 6 | 15 / 12 | 0 / 3 |
| Warranty rate | 38 | 34 | 20 vs 19 | 4 / 3 | 5 / 5 | 1 / 1 |
| v6 down | 781 | 665 | 350 vs 330 | 41 / 99 | 68 / 146 | 9 / 25 |
| v7 down | 781 | 665 | 370 vs 330 | 30 / 81 | 41 / 132 | 8 / 20 |
| Cycle 17 | 566 | 508 | 241 vs 257 | 30 / 28 | 50 / 32 | 5 / 9 |
| Cycle 18 | 87 | 79 | 47 vs 45 | 3 / 11 | 8 / 18 | 1 / 5 |

On the 45 write-off pairs, accuracy was **51.1%**, balanced accuracy 51.3%, recall 52.6% and precision 43.5%. This trails v6 (25 correct), ties v7 (23) and trails both last year and silence (26). Q3 got 17, nine months 16 and the sector control 18. Against Cycle 17 only 36 overlapped, 17 vs 15. Against Cycle 18 only five overlapped, 3 vs 4. The quarter comparison's apparently favorable +13.3 points has a linked-group and year 95% resampling range of **−12.5 to +38.6 points**. No replacement or veto is safe. [Uncertainty and sample sensitivity](methods.md#uncertainty-and-risk-of-selection)

The expanded common panel including Cycle 18 and the sector control has only 63 observations. Correct counts in order are v6 37, v7 39, Cycle 17 29, Cycle 18 36, Q3 35, nine months 30, prior FY 32, sector 36, historical frequency and never 43, always 20. Requiring the individual rate as well leaves only 5, 15 and 4 respectively. Omitting Cycle 18 leaves 453 common controls and 36, 79 and 22 for each rate. Empty intersections have no estimate.

## Would acting have helped?

**Blanket avoidance hurt.** For all 23 write-off warnings, a dollar invested at the next regular session's open after the filing and sold at the target year's final close averaged **+15.93%** after gross dividends and illustrative costs, against zero on cash. Cash won 11 times. On the ten extra reviews after both baselines were silent, the shares averaged **+23.62%**. Cash won four times. Among the six correct warnings the mean share return was still +1.62%, and on the four false alarms it was +56.62%. These are equal-weight, overlapping historical opportunities, not annualized portfolio returns. The experiment uses the filing and its own rule. It does not backdate the December peer call. [All actions](returns.csv) · [Sensitivity](return_summary.csv) · [Timing and price evidence](investigations.md#the-investment-test)

## Three different decisions

1. **Financial early warning.** Use the [cash and contract checks](investigations.md) to identify an unresolved balance, cost overrun, refinancing need or unprotected volume. Investigate earlier warnings and contradictory evidence. Reject automatic substitution, voting schemes and automatic clearance.
2. **Business quality.** Last annual signs beat write-offs on both two-year tests. Check cash after necessary reinvestment, utilization, effective pricing, management's delivery versus dated commitments, lender rights and financial capacity to recover. [Israeli investigations](finance/israel.md) · [Buffett and Davidi/FIMI decisions](investors/README.md)
3. **Growth.** The order bridge anticipated Maytronics' direction but overstated operating profit by ₪136.14m. The simple fixed-cost extrapolation was worse than no change, even after excluding its extreme error. [Company models](finance/design_growth.md) · [Full results](methods.md#growth-and-business-quality)

## Recommendation for Cycle 20

Before examining results, choose independent company groups and calendar periods with the **same** event, common benchmarks and dated originals. Include failures, restructurings, acquisitions and recoveries in the frame. Require a full Q1–Q3 history and dated releases. Compare sector and earlier-quarter reminders first. Separately test a documented loss of enforceable orders, the margin left after costs to finish and the first month of an unfunded cash deficit. For collections follow the same invoice population from ageing and disputes through subsequent settlement, new expense and financial exposure still outstanding. Seek explicit evidence of mitigation and measure healthy companies facing the same risk. Predefine the cost or review capacity decision before using precision to select anything.

No further use of the Australian challenge for selection. Preserve existing custody, prospective eligibility, horizon order, **30 distinct eligible current-model observations**, **75% direction matches**, **95% Wilson lower bound at least 75%**, and every study-specific safeguard. This work added no prospective observations. All 2,111 pending forecasts remain untouched. No production changes, settlement, enrollment, scheduling, commit or deployment.

[Dedicated financial review](finance/review.md) · [Independent QA](qa/README.md) · [Research protocol](protocol.md) · [Replication and evidence limits](reproduction.md)
