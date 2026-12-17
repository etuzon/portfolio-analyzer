# Company Outlook · Cycle 20

15/12/2026 · [Interactive report](report/index.html) · [עברית](report/index.html?lang=he) · [Request](request.md) · [Frozen study](protocol.md) · [Independent QA](qa/README.md) · [Reproduction](reproduction.md)

**Keep v6 unchanged. No tested clearance rule preserved every severe detection.** Three consecutive profitable quarters with both sales and operating margin at least as high as in the same season a year earlier removed **18 US false alarms and 18 correct warnings**. One of those companies, Kronos, moved from operating profit to loss. A new Brazilian study also lost a severe case, Cinesystem. A better immediate use for the research is to investigate what the current margin still depends on. No automatic cancellation, purchase, sale or score change is supported.

[Company investigations](investigations.md) · [Financial analyst](finance/README.md) · [Buffett and Davidi research](investors/README.md) · [All 60 changes including unknowns](withdrawals.csv) · [Every decision](ledger.csv)

## What would have changed for an investor?

The incumbent here is the **research combination** from Cycle 19. It warns when v6 points down, the standalone Q3 operating margin is down more than half a percentage point year over year, or the comparable industry median crosses that threshold. The first two inputs are required. A missing peer signal leaves the pair intact. The actual production question concerns peer-relative performance.

On 12/12 of each year Y we look ahead to the full Y+1 financial year. The outcome is an operating margin decline **greater than** 0.5 percentage point against Y in the same first annual report. A severe case also requires a switch from positive operating profit to loss. Fifty-three of the 262 US declines met that definition. Each rate below has its own denominator. All US rows in this first table have the same 665 graded decisions, including 403 without the event. Percentages rounded for reading.

| US policy | Correct | Accuracy | Balanced | Precision | Recall | Detected | False alarms | Severe caught | Change in accuracy, pp and descriptive 95% range |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Cycle 19 combination | 295 | 44.4% | 50.2% | 39.5% | 77.9% | 204 | 312 | 48/53 | Reference |
| Clear after three strong quarters | 295 | 44.4% | 49.0% | 38.8% | 71.0% | 186 | 294 | 47/53 | 0.00 [−2.40, +2.55] |
| Clear after two | 305 | 45.9% | 49.7% | 39.2% | 67.6% | 177 | 275 | 44/53 | +1.50 [−1.17, +4.20] |
| Require falling peer sales for peer alert | 304 | 45.7% | 50.0% | 39.4% | 70.2% | 184 | 283 | 45/53 | +1.35 [−1.73, +4.56] |
| Drop peer-only warnings | 303 | 45.6% | 48.5% | 38.3% | 62.6% | 164 | 264 | 40/53 | +1.20 [−2.98, +4.98] |
| Three strong quarters plus thin-margin reminder | 292 | 43.9% | 48.6% | 38.5% | 71.0% | 186 | 297 | 47/53 | −0.45 [−3.05, +2.35] |
| Retain alerts and remember Q1 or Q2 weakness | 270 | 40.6% | 48.9% | 38.8% | 87.8% | 230 | 363 | 51/53 | −3.76 [−8.26, +0.16] |
| Pooled logistic | 334 | 50.2% | 53.0% | 41.7% | 66.0% | 173 | 242 | 28/53 | +5.86 [−5.86, +17.63] |
| Industry logistic | 331 | 49.8% | 50.7% | 40.1% | 55.3% | 145 | 217 | 24/53 | +5.41 [−5.24, +15.67] |
| Two-level tree | 334 | 50.2% | 52.1% | 41.1% | 60.7% | 159 | 228 | 22/53 | +5.86 [−6.54, +18.47] |
| Always warn | 262 | 39.4% | 50.0% | 39.4% | 100% | 262 | 403 | 53/53 | −4.96 [−11.68, +1.99] |
| Never warn | 403 | 60.6% | 50.0% | Undefined | 0% | 0 | 0 | 0/53 | +16.24 [+3.08, +31.34] |

The high **90.6%** starting figure measures severe recall. Overall accuracy was **44.4%**. The three-quarter test reduced false alarms by 5.8% relative, with 76 missed declines versus 58 before. False-positive rate fell from 77.4% to 73.0%. Its Wilson lower limit on accuracy was 40.6%. Accuracy change after adjustment for the four planned suppression comparisons was within −3.15 to +3.52 points. Dropping any one year could move the raw change to either side of zero. The same was true for any one linked group omitted in turn. On the 603 unchanged-comparative decisions, the policy removed only 16 false alarms while still losing 18 detections. The complete later-quarter subset excludes Kronos. Restricting to it would hide the loss.

**Earlier signs.** Keeping all warnings and recalling Q1 or Q2 declines found three severe cases, including one in a company with substantial Israeli operations, Playtika. It created **77 extra graded reviews for 26 additional detections**, including those three. Nine further changed calls have unknown outcomes. On this definition and ignoring separate penalties for severity, a missed decline must cost more than 51/26 = 1.96 false alarms for this expansion to lower error cost. The primary cancellation would require the cost to be **below 1**. Review cost on every alert is a different objective. No observed value for an investor’s time or loss tolerance is assumed.

**How early?** Among 204 correct US alerts the median was 441 calendar days to the target annual filing and 148 days to the first located target-year Q1–Q3 decline among the 196 with a dated sign. After clearance these become 442 and 148 days on 186 and 179 cases respectively. Q3 itself was filed a median 38 days before the decision, and the latest peer filing 34 days before it where available. A filing can follow a release. These are upper bounds on discovery, with incomplete quarterly histories. No incremental advantage over prices or market knowledge was measured. [Clocks](clocks.csv) · [All severe misses under the primary rule](severe_review.csv)

**Returns.** All 41 US cancellations now have an entry and exit, including five without a comparable accounting grade. One dollar per decision invested at the first regular opening after 12 December and held through the next year’s last regular close returned **−7.26% gross, −7.44% net on average**, with a **−11.29% median net**. Cash at zero won 26 times. Removing 2021 changes the mean to **+0.44%**. The 18 avoided false alarms averaged +1.37% net but only eight shares beat cash. The 18 lost detections averaged −9.98%, with seven winners. The five missing financial results averaged −30.02%. These are overlapping, equally weighted scenarios with 0.10% each way and no taxes. No inference about portfolio alpha. [Individual returns](returns.csv) · [Sensitivity](returns_summary.csv) · [Share and dividend evidence](investigations.md#what-the-shareholder-received)

## A · Comparisons that survive matching

Each column pair below gives the three-quarter rule first, then the comparator on **the same companies and dates in that row**. Some previous measures had few eligible disclosures. A different support answers a different question.

| US comparator | Matched | Correct | Detected | False alarms | Severe caught | Accuracy change, pp |
|---|---:|---:|---:|---:|---:|---:|
| v6 down | 665 | 295 / 350 | 186 / 65 | 294 / 118 | 47 / 15 | −8.27 |
| Experimental v7 down | 665 | 295 / 370 | 186 / 72 | 294 / 105 | 47 / 19 | −11.28 |
| Cycle 17 trailing margin | 508 | 231 / 241 | 141 / 96 | 216 / 161 | 36 / 20 | −1.97 |
| Cycle 18 recognition from opening deferrals | 79 | 37 / 47 | 17 / 6 | 35 / 14 | 8 / 3 | −12.66 |
| Cycle 19 write-off intensity | 45 | 13 / 23 | 7 / 10 | 20 / 13 | 2 / 2 | −22.22 |
| Standalone Q3 | 665 | 295 / 330 | 186 / 123 | 294 / 196 | 47 / 31 | −5.26 |
| Nine months | 665 | 295 / 304 | 186 / 119 | 294 / 218 | 47 / 31 | −1.35 |
| Last full year | 663 | 295 / 348 | 186 / 138 | 293 / 192 | 47 / 28 | −7.99 |
| Industry median | 596 | 264 / 292 | 169 / 101 | 263 / 167 | 42 / 21 | −4.70 |

[All 1,465 ordered pairs](pairs.csv) include coverage, unresolved disagreements, false-positive rate, accuracy, balanced accuracy, precision, recall, matched changes, gains and losses, lead times and uncertainty. [Single-method supports](summary.csv) differ. [Fixed intersections](common.csv) for the primary rule contain 453 US decisions for the core controls, 63 with Cycle 18 added and only **five** with the further write-off requirement. Those five do not support an inference. A model requiring two bad quarters duplicates the median operating-margin warning on complete data. It found only 28 of 52 US severe cases, with 202 false alarms on 652. Dropping peer-only warnings duplicates the earlier two-source rule. No extra votes for identical decisions.

**New evidence.** The US work extends an already exposed history with standalone June filings. Of 781 attempts across 378 issuers, 749 had both required inputs, 665 graded across 317 issuers and 61 connected groups. Brazil uses newly obtained historical filings with 1,278 earlier development attempts in 2012–15 and **1,185 later attempts across 399 CNPJs** in 2017–20. The earlier data informed only the fitted models. Of 524 later comparable outcomes, 208 had no complete base inputs and contained 17 of the 33 severe events. Only 422 had base inputs and 316 could also be graded. **Coverage of the Brazilian base comparison is 26.7% of attempts**, against 85.1% in the US. The missing firms could behave differently. No pooling or transfer of US eligibility. [Frame and omissions](attrition.csv)

Brazil uses last annual deterioration in place of unavailable v6. Annual and Q3 evidence are required. A single alert from those or the available industry signal suffices. The 3.05 subtotal can contain equity income. There are 156 issuers, 23 sectors and four origins in the 316 comparisons.

| Brazil on common base | Correct | Accuracy | Balanced | Precision | Recall | Detected | False alarms | Severe caught |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Annual, Q3 and industry | 149 | 47.2% | 50.8% | 44.8% | 82.9% | 116/140 | 143 | 12/16 |
| Three strong quarters | 155 | 49.1% | 52.1% | 45.7% | 79.3% | 111/140 | 132 | 11/16 |
| Two strong quarters | 148 | 46.8% | 49.4% | 43.9% | 72.1% | 101/140 | 129 | 10/16 |
| Peer sales confirmation | 157 | 49.7% | 52.6% | 46.0% | 77.9% | 109/140 | 128 | 9/16 |
| Earlier reminder | 143 | 45.3% | 50.0% | 44.3% | 92.1% | 129/140 | 162 | 14/16 |
| Pooled logistic | 169 | 53.5% | 53.9% | 47.9% | 57.1% | 80/140 | 87 | 11/16 |
| Two-level tree | 165 | 52.2% | 52.8% | 46.8% | 57.9% | 81/140 | 92 | 9/16 |

The difference of +1.90 points has a range of −0.80 to +5.51, or −1.74 to +6.94 with the four-comparison adjustment. Median days to annual filing and first located quarterly decline were 460 and 154.5 before, 459 and 154.5 after. On 234 stable comparatives, eight false alarms were avoided and five detections lost. All 19 Brazilian switches were traced. The locked archive had 16 grades. Original regulator files for [Cedro, Multiner and TOTVS](cvm_sensitivity.csv) later brought the total to **13 false alarms avoided and six detections lost** in a separate sensitivity. No revision to original grades. Even assigning every unknown US cancellation to a healthy firm would leave Kronos missed. [Worst and best cases](missing_bounds.csv) · [Omitted groups and years](omissions.csv)

**Sector versus universal.** Earlier Brazilian training supplied 425 complete rows from 186 issuers. The model uses Q3 operating margin, its change, nine-month change and sales growth in Q3. Three deterministic Brazilian test folds exclude their own issuers from earlier supervised fitting. Two infrastructure fits lacked 30 distinct issuers. The US transfer uses all earlier eligible Brazilian training firms. On 376 common Brazilian predictions the industry families were correct **202 vs 201**, added five net detections and four net false alarms and caught 15 vs 14 of 21 severe. Accuracy difference +0.27 pp [−7.61, +7.86]. On 665 US transfers **331 vs 334**, the families added two severe detections and lost six. Difference −0.45 pp [−5.61, +4.75]. The 278 Brazilian rows overlapping the base and family models are a different comparison. Neither a common classification nor a shallow tree establishes economic comparability. [Fits and withheld models](fits.json) · [Industry results](slices.csv)

## B · Can the business stay profitable?

A failure means at least one nonpositive year in Y+1 and Y+2. Require both years observed. Compare the new test of two prior profitable years plus three profitable standalone quarters against the last annual sign. For cash use operating cash less cash PP&E and nine months in place of the three quarters. These proxies do not determine distributable owner earnings, leverage safety or fair price.

| Matched comparison | New / last correct | Failures caught | False alarms | Accuracy | Balanced | Precision | Recall | Wilson lower | Difference, pp and 95% range |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| US operations, 471/619 | 353 / 365 | 85 / 46 | 75 / 24 | 74.95% | 72.3% | 53.1% | 66.4% | 70.84% | −2.55 [−10.37, +4.74] |
| US cash, 399/619 | 296 / 304 | 72 / 46 | 63 / 29 | 74.19% | 71.2% | 53.3% | 64.3% | 69.68% | −2.01 [−11.14, +5.39] |
| Brazilian operations, 137/884 | 106 / 111 | 36 / 28 | 23 / 10 | 77.37% | 78.5% | 61.0% | 81.8% | 69.68% | −3.65 [−15.03, +7.53] |

A high point estimate in the smallest panel fails even the numerical lower-bound test and answers a different question. [Full comparisons](quality.csv) also score older warnings as negative controls for this outcome. The additional history found more failures and rejected more successes. Valuation, recurring maintenance, leases, receivable sales, share dilution and minority claims need their own evidence.

## C · How much will results change?

Use the median of three standalone quarterly changes against the same prior-year seasons. All five methods must have the needed figures for that particular financial measure. Sales is percentage growth. Margin changes are percentage points. Profit and earnings changes are signed amounts divided by prior-period sales times 100. No percentage growth on a negative profit base. No fabricated dollar forecasts from a binary peer direction.

| Measure | US n | US median / flat mean absolute error | Brazil n | Brazil median / flat mean absolute error |
|---|---:|---:|---:|---:|
| Sales | 682 | 33.04 / 19.60 | 255 | 30.14 / 25.20 |
| Operating margin | 650 | 41.06 / 24.64 | 255 | 38.77 / 32.76 |
| Net margin | 663 | 85.09 / 53.40 | 255 | 77.40 / 65.08 |
| Operating profit change | 650 | 31.93 / 16.01 | 255 | 35.81 / 29.11 |
| Net income change | 663 | 89.87 / 61.58 | 255 | 70.12 / 59.86 |

**Flat beat the median in all ten mean and median absolute error comparisons.** This survived removing each single group or year and removing all rows for the worst-error issuer per measure. The US median got the sign of sales growth right 65.2% of the time and the sign of margin change right 44.3%. A zero forecast can win on size and miss every nonzero direction. [Five-way errors, signed bias, directions and intervals](growth.csv) · [Extreme errors and exclusions](growth_tail.csv). For the operating event, the median is also compared with all warning controls in [pairs](pairs.csv) under `central`. Forecast errors cannot be compared across different units or against methods that supply no numerical forecast.

## Reliability, decisions and Cycle 21

The [prior peer benchmark](../cycle-19/native.csv) is unchanged. On its 500 historical FY+1 outcomes, v6 matched 195, v7 255, Q3 275, nine months 249, persistence 208 and neutral 231. Production still requires **at least 30 distinct eligible current-model observations, at least 75% direction matches, and a 95% Wilson lower bound of at least 75%**, plus the original horizon, peer identity, inclusion, sequencing, source, independence and custody conditions. **Zero** cases from this work qualify. Earlier exposed histories remain exposed. Retire the newly opened tests and cases. No live system was used, no forecasts settled, registered or scheduled, and no changes made to the 2,111 pending forecasts.

1. Give the next evaluation to an independent custodian. Freeze disjoint issuer groups, actual product and regional competitors, entry dates, healthy comparators, failures and exits. Use new periods and new evidence. The Brazilian revision gap makes retrieval of original submissions before sampling especially important.
2. Compare the existing warning with a separate review queue on identical information dates. Test the price and contribution still exposed after contracts, physical volume and costs to finish. Date the first contradictory evidence. Track actual collection by invoice cohort, lender conditions and fixed outlays through the first uncovered month.
3. Agree a review budget or time cost in advance. Record hours, time to action, severe cases retained, missed opportunities and same-share returns after distributions and costs. Preserve a warning when its supposed protection cannot be established. Require no lost severe case, no net decline detection loss and robustness to group and year exclusions before advancing a suppression candidate.
4. Keep the quality and growth targets separate. Compare two-year owner cash after required investment against the last annual sign. For growth predefine a unit-and-price forecast on an unchanged operating perimeter, publish unknown exposure and compete with zero change. Keep all failures. No proposed test here has been scheduled or registered.
