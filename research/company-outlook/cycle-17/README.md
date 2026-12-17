# Company Outlook · Cycle 17

15/12/2026 · [Open the interactive report](report/index.html) · [עברית](report/index.html?lang=he) · [Explore the research database](reproduction.md) · [Financial review](finance/review.md) · [Independent QA](qa/README.md)

**Reject the experimental trailing-margin warning for investment use.** On 508 comparable next full years it caught 96 of 202 declines, missed 106 and raised 161 false alarms. The last annual change caught six more declines with 27 fewer alarms. Correcting partial revenue tags at two pipeline companies made the quarterly comparison stronger. No tested method demonstrated reliable 75% prediction of a fully future year. No return or avoided-loss claim follows.

**The strongest reason to investigate a business was sometimes a change of contract.** A customer taking over manufacturing was public well before a quarterly margin screen warned at [Kamada](finance/review.md). [Williams](forensics.md) had more backlog but rising costs on fixed-price work. Neither inventory growth nor sponsor ownership tells an investor which company can actually turn orders into cash. Use the disclosures to direct diligence. The evidence does not support an automatic sale or combining the three models.

[User objective](request.md) · [Lessons from all 16 prior cycles](history.md) · [Frozen design](protocol.md) · [Individual hypotheses and limitations](factors.json) · [Original filing investigations](forensics.md) · [Standalone investing guide](../../../.agents/skills/buffett-davidi-analysis/references/deterioration.md)

## A. Can a company’s own operating deterioration be detected?

At 12/12/Y, test whether 100 × operating income / revenue in the next full fiscal year Y+1 will be more than 0.5 percentage points below FY Y. Both annual figures come from the first eligible FY Y+1 statement. The base year is incomplete at the decision. A severe miss is an unflagged decline from positive operating profit to an operating loss. There were 41 such changes among 202 events. The operating decline differs from the joint peer label. In [Cycle 16](history.md), 109 of 190 declines lacked a negative peer outcome.

The candidate repeats the change from one September trailing twelve-month margin to the next. Build trailing dollars from prior FY less prior nine months plus current nine months. Use matched annual and nine-month originals on both sides. Each window includes all seasons, but the method assumes prior changes continue. It can carry an impairment forward or miss a customer loss. No numerical score, optimization or combined signal was introduced.

### Primary comparison

We started with 781 issuer-years from 378 companies in 62 four-digit US industry groups. The trial emitted 566 warnings or non-warnings, 72.5% of attempts. Fifty-eight had no usable outcome. There were 508 common grades, 65.0% of attempts. The [frozen table](common.csv) replicates the automated tags. The [line-by-line pipeline check](forensics.md) holds eligibility fixed and uses printed totals for own-company metrics. Prefer the corrected Q3 comparison.

| Binary warning on the same 508 | Correct | Accuracy | Balanced | Precision | Recall | Missed | False alarms | Severe misses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Trailing change, both versions | 241 | 47.44% | 47.46% | 37.35% | 47.52% | 106 | 161 | 21 |
| Q3, printed check | 257 | 50.59% | 49.90% | 39.66% | 46.53% | 108 | 143 | 17 |
| Q3, frozen | 255 | 50.20% | 49.49% | 39.24% | 46.04% | 109 | 144 | 17 |
| Last reported annual trend | 274 | 53.94% | 53.35% | 43.22% | 50.50% | 100 | 134 | 19 |
| Nine months, frozen | 237 | 46.65% | 46.47% | 36.36% | 45.54% | 110 | 161 | 17 |
| v6 negative peer call | 272 | 53.54% | 48.73% | 37.50% | 25.25% | 151 | 85 | 28 |
| v7 negative peer call | 280 | 55.12% | 50.13% | 40.00% | 25.74% | 150 | 78 | 27 |
| Never warn or learned majority | 306 | 60.24% | 50.00% | — | 0% | 202 | 0 | 41 |

The v6 and v7 rows score existing negative peer calls as binary alarms. Their original three-way claims still use 500 different complete peer outcomes and give 195 and 255 correct respectively, against 275 for peer Q3. Those three numbers must never be compared with 241 as if the target or sample were the same.

**Costs depend on the decision.** Against the printed Q3 check, 62 calls improved and 78 worsened. The candidate caught two net additional declines at the price of 18 additional false alarms. With constant unit costs only, the break-even cost of a miss is nine times the cost of a false alarm. Four more profit-to-loss turns were missed. The original automated comparison implied 17/3 or 5.67. Either trade-off might be acceptable to someone reading notes, but selling holdings on every alarm would have a different cost. No cost ratio, loss weight or price response was assumed.

**Reliability.** Repeated companies and overlapping peers form 59 connected groups across only five origin years in this comparison. A crossed resampling of groups and years gives a descriptive 95% range of 36.93–55.61% for candidate accuracy and −11.23 to +4.19 points for its difference from corrected Q3. Omitting the entire pipeline-linked group yields 233 vs 251 vs 268 correct out of 496 for trailing, Q3 and annual. In the corrected pairs, even resolving all 16 missing disagreements favorably would at most tie Q3 across the 566 issued pairs. That bound says nothing about the 215 other attempts. See [source sensitivities](scope_metrics.csv).

### Time matters

The following table uses the automated comparison from [the original design](protocol.md). The [revised table](forensics.md) covers all four horizons. The first quarter in this study means the first **wholly future** quarter, January–March. Q4 is already partly elapsed in December.

| Horizon | Attempted | Same grades | Candidate | Q3 | Last year | Interpretation |
|---|---:|---:|---:|---:|---:|---|
| Q1 Y+1 | 850 | 778 | 424 | 467 | 376 | Transferring nine-month change lost to the latest quarter. |
| Year Y | 850 | 685 | 600 | 522 | 318 | Add prior Q4 dollars to nine observed months. Nine months alone got 593. |
| FY Y+1 | 781 | 508 | 241 | 255 | 274 | Trailing change failed. |
| FY Y+2 vs Y+1 | 619 | 431 | 211 | 232 | 205 | Half of the two-year nine-month change also lost to Q3. |

Current-year accuracy was 87.59%. [The advantage over nine reported months](nowcast.csv) was just 1.02 points [−1.16, +3.61], with four more misses and eleven fewer false alarms. For [Q4 by itself](residual.csv), repeating prior Q4 dollars predicts no decline. That got 365/659 versus 432 for Q3. The impressive annual result largely reflects already known economics.

A one-split [statistical classifier](training.csv) learned the majority outcome given a Q3 warning from resolved 2012–17 history. For FY+1 the observed decline counts were 124/277 without a warning and 106/242 with one. It chose silence in both branches. It also chose silence for FY+2. Given the effective sample, recurring issuers, disclosure selection and exposure to many prior tests, fitting a flexible machine-learning model and selecting winners here would create more tuning opportunities than credible independent tests.

### Which clues merit further work?

[Rank or filter the 43 indicators](report/index.html#factors) by their isolated performance. [Definitions in both languages](factors.json) explain each numerator, direction, timing and weakness. The 15 prior indicators and 28 extensions stand alone. The default ranking is descriptive. Samples differ. No individual factor earned validated priority or a weight.

| Independent warning | Graded with Q3 | Additional declines caught, net | Extra false alarms, net | Accuracy difference in points, 95% range |
|---|---:|---:|---:|---|
| Inventory / sales rises | 324 | +22 | +1 | +6.48 [−3.55, +16.14] |
| Current contract liabilities / sales fall | 292 | +17 | +1 | +5.48 [−8.84, +21.65] |
| Inventory dollars rise | 348 | +25 | +11 | +4.02 [−7.14, +14.88] |
| Raw materials / sales rise | 143 | +10 | +3 | +4.90 [−12.88, +23.93] |
| Work in process / sales rises | 159 | +9 | 0 | +5.66 [−7.73, +19.23] |
| Finished goods / sales rise | 201 | +8 | −4 | +5.97 [−6.96, +21.72] |
| Current net receivables / sales rise | 489 | +12 | +1 | +2.25 [−6.91, +11.19] |
| Interest expense / sales rises | 365 | −1 | +8 | −2.47 [−12.80, +8.00] |
| Operating cash below net income | 660 | −61 | −134 | +11.06 [+1.29, +20.91] |

These comparisons use frozen inputs, the exact matched Q3 pairs per test and unadjusted ranges. The last row illustrates a misleading ranking. It caught only 60 declines, missed 200 and raised 61 false alarms. Silence got one more call right. Non-reliance filings caught three of 262 declines and auditor switches ten. A warning can improve headline accuracy by rarely firing. No matched current customer-advance tag was available. Current contract liabilities are a different accounting measure. [All tests](metrics.csv) · [Additional matched comparisons](controls.csv) · [Omitting the suspect pipeline group](scope_metrics.csv).

**Challenge the apparent winners.** On 108 common stage observations the prior year got 65 right, inventory dollars 63, raw materials 63, work in process 59, all inventory / sales 58 and finished goods 55. Against total inventory directly, no stage increased correct decisions on its broader paired sample. On 137 observations shared by work in process and all controls, the annual and stage warnings each caught 40 of 62 declines. Each caught 14 the other missed. Work in process raised 34 false alarms versus 30. It showed no clear incremental advantage. The [516 extra comparisons](controls.csv) were prompted by the financial reviewer and preserve these differences across controls. On 271 inventory pairs with all controls present, inventory caught 11 more declines than annual without raising net false alarms. The accuracy difference from annual still ranged from −8.93 to +17.87 points.

**Industry and time.** The trailing rule scored 31.40% in 2022 origins and 53.91% in 2024. It reached 45.56% in manufacturing vs 48.38% elsewhere, and 47.90% with a higher June Fed upper target versus 46.55% otherwise. Only a few common rate changes drive this split. Inventory saved 17 misses with four fewer false alarms in 189 manufacturing pairs, but five with five additional alarms outside. Only one net miss was saved in 32 disjoint cases. [Subgroups](subsets.csv) show the four-digit industries, years and reporting sensitivities. The trailing rule achieved 48.57% on 245 cases with no training member, 45.83% on 48 disjoint decisions and 46.48% on 469 with unchanged comparative income and sales. These restrictions do not restore a previously unseen test.

**A genuinely separate historical check.** An independent reviewer fixed [a dated Finnish sample](qa/selection.md) and froze the calls before consulting the annual outcomes. There were 12 attempts, 11 in scope, nine comparable outcomes and seven shared grades. Across those seven, inventory caught all three declines without a false alarm. Trailing and nine months got six right, Q3 and annual four. The independence-only Wilson lower bound for 7/7 is 64.6%. One market year, a convenience sample, two unusable comparisons and a possible Nokia false alarm if recasts were admitted make that result fragile. At [Neste](qa/helsinki.md), inventories actually fell. Revenue fell faster. No model was changed using the sample. Retire it from future development and validation, leave the remainder unopened and keep all prior protected material isolated. There is no externally blinded future-period test.

### Alternative targets remain separate

[Full indicator-by-outcome results](secondary.csv) and [common comparisons](other_common.csv) score each event on its own eligible records. The following is the same trailing warning applied without refitting. Each Q3 comparison shares its rows. A positive count denotes an event.

| FY+1 outcome | Cases | Events | Trailing missed / false | Q3 missed / false |
|---|---:|---:|---:|---:|
| Lower signed operating profit | 520 | 198 | 106 / 171 | 109 / 154 |
| Lower net profit | 515 | 217 | 117 / 160 | 116 / 142 |
| Lower operating cash flow | 514 | 243 | 120 / 137 | 130 / 128 |
| Lower operating cash less cash purchases of PP&E | 448 | 219 | 108 / 115 | 117 / 103 |
| Operating loss | 520 | 88 | 34 / 209 | 35 / 190 |
| Current assets below current liabilities | 521 | 88 | 51 / 227 | 51 / 207 |
| Reported 8-K item 1.03 or 2.04 | 566 | 4 | 0 / 286 | 0 / 264 |

The last test concerns filings. It cannot identify default probability. Going private can end disclosure. An observed item 2.04 can follow change of control. Neither current assets nor a headline revolver establish usable liquidity. [Bed Bath & Beyond and SolarEdge](finance/review.md) show why one needs borrowing-base availability, redemption obligations, lending conditions and payment dates.

## B. What is known about durable quality?

[Quality study](quality.csv) · [Investment challenge](business.md) · [Owner earnings, control and failed deals](finance/review.md)

* For both future full years to show positive operating profit, use the last annual sign as a simple forecast. It got 368/476 right, 77.31%, but missed 84 of 130 cases with a nonpositive result. Looking back two years caught one additional failure for two extra false alarms. For positive operating cash after all cash PP&E, two years of evidence caught nine additional failures at nine extra alarms versus one year, unchanged 294/386 correct. These are persistence questions. Neither result demonstrates 75% early-warning reliability.
* On [173 observed outcomes with positive comparable net capital additions](reinvestment_metrics.csv), a negative incremental pretax operating return caught 23/39 failures with 41 false alarms. Falling operating profit necessarily gave identical calls. A return below the opening return caught 24 with 66 false alarms. A coincident return cannot establish that investment caused the profit. A credible incremental ROIC requires after-tax operating profit, compatible capital, ramp-up timing, acquisitions and financing reconciliation.
* **Quality remains a business analysis.** [Buffett and Davidi examples](../../../.agents/skills/buffett-davidi-analysis/references/deterioration.md) contrast See’s and Dexter Shoe, Precision Castparts, TAT and Tadir-Gan. Separate recurring obligations, sustaining investment, pricing, market alternatives and a controller’s ability to change operations. The same controller cannot force a buyer to keep purchasing. A public investor may finance dilution without sharing the sponsor’s rights. No numerical moat or management score was fabricated.

## C. How much growth can we forecast?

[Growth across four horizons](growth.csv) · [Error concentration](outliers.csv) · [Organic comparisons](organic_metrics.csv) · [Guidance and pricing cases](forensics.md)

Growth signals follow the [horizon rules](protocol.md) independently of the warning. Sales use a rate, operating and net margins use changes in percentage points and signed profit and EPS use changes in level. EPS uses the reported nine-month direction without splicing quarters. Here a decline is **any** fall, including a 0.1-point margin decline. Compare accuracy within rows only. The zero-change forecast never warns. A positive-growth hit can still have a large numerical error.

| FY+1 decline | Cases | Trend | Q3 | Last FY | Zero change |
|---|---:|---:|---:|---:|---:|
| Sales | 542 | 68.45% | 68.08% | 60.52% | 72.69% |
| Operating margin | 508 | 44.88% | 49.41% | 49.41% | 54.53% |
| Net margin | 510 | 44.71% | 45.69% | 50.59% | 53.33% |
| Operating income | 508 | 48.03% | 52.36% | 55.12% | 62.01% |
| Net income | 510 | 48.04% | 50.39% | 54.71% | 59.02% |
| Diluted EPS | 609 | 46.80% | 50.90% | 52.38% | 59.77% |

The absolute sales growth error averaged 28.69 percentage points against 16.63 for flat sales, despite a median of 9.32 vs 9.51. Liberty Broadband contributed 29.89% of the trend’s total absolute error. Operating-margin change error averaged 37.30 points, 63.53% of it from Comstock. The small denominator and changing business perimeter are economically relevant. The results preserve those errors. These tests keep the automated sales inputs with the [disclosed source limitations](forensics.md).

For [12 matched organic sales releases](organic.csv) at two companies, the first numeric guidance midpoint had 2.625 points mean absolute error, versus 2.667 repeating reported growth and 2.750 repeating organic growth. Management expected organic growth in all 12. It missed the only contraction, [Kimberly-Clark in 2021](https://www.sec.gov/Archives/edgar/data/55785/000005578522000006/kmb_2021q48kex-991.htm), despite correctly [anticipating slower growth](https://www.sec.gov/Archives/edgar/data/55785/000005578521000007/kmb_2020q48kex-991.htm). It anticipated three of four slowdowns with five false alarms. These target years were already underway.

At Diodes and Enphase, Q4 midpoint guidance was useful for Q4 sales, but transferring it as an annual margin warning yielded 7/8 on the handpicked pair and just 3/7 on the other comparable observations in their industry. See [the exclusions and false alarms](forensics.md). Carrying a prior management error forward worsened Q4 sales estimates. Comparing sales, organic growth and volume on the same dates does not imply causation.

## Israel and the investment decision

The [36 source records](finance/sources.csv) support a separate [15-decision reconstruction](finance/notes.csv) for Kamada, TAT Technologies and SolarEdge. It uses lagged annual inventory per annual revenue, distinct from September inventory per quarterly sales. Work in process caught three of four events and raised five false alarms versus Q3 catching two with four. Three events were at SolarEdge. This deliberately selected set cannot establish an Israeli success rate.

* **Kamada.** The [03/09/2019 agreement](https://www.kamada.com/news/kamada-announces-extension-of-glassia-alpha1-proteinase-inhibitor-human-supply-and-distribution-agreement-with-takeda-through-2021-and-expected-transition-of-glassia-manufacturing-to-takeda-2/) disclosed a customer manufacturing transfer. Q3 2020 looked strong. FY2021 operating margin fell 15.11 points. Re-estimate lost product contribution, idle capacity, milestones and royalties separately. Reported growth during a subsequent acquisition is a poor test of the original business.
* **TAT.** Track plant consolidation and delivery performance alongside signed purchase orders and cash needs. The [2024 report](https://www.sec.gov/Archives/edgar/data/808439/000117891325001046/zk2532883.htm) separated 42 of orders from 429 of nonbinding estimates in a 471 headline, all USD millions. It became available in March 2025. Operating cash fell while margin improved.
* **SolarEdge.** Higher manufacturer inventories were observable before the [19/10/2023 announcement](https://www.sec.gov/Archives/edgar/data/1419612/000117891323003352/exhibit_99-1.htm). The company distinguished European distributor cancellations from the war. The [central bank’s workforce estimate](https://www.boi.org.il/en/communication-and-publications/press-releases/a09-11-23/) and [27/11/2023 rate and currency statement](https://www.boi.org.il/en/communication-and-publications/press-releases/c27-11-23/) inform stress scenarios. A national number cannot quantify a factory’s missing shifts. Check actual sites, exports, salaries, capacity, net currency hedges and debt resets. The subsequent write-down did not explain the entire operating loss.
* **Tadir-Gan.** [Orders and payment terms deteriorated together](https://mayafiles.tase.co.il/rpdf/1182001-1183000/P1182043-00.pdf#page=4). Test the peak cash deficit before counting on a turnaround. Distinguish the German subsidiary’s insolvency proceedings from the group’s status.

## Cycle 18 recommendations

1. **Start with source integrity.** Use issuer, accession, fiscal interval and line-item context. Reconcile revenue totals, margin signs, inventory classification, operating scope, comparative restatements and units to the original page. Record a second reviewer’s independent extraction. Prioritize discrepancies over further smoothing.
2. **Test a mechanism.** Examine dated changes to customer commitments and rights to cancel against actual costs to finish, delivery and collection. For manufacturing, require a bridge from inventory stage to the customer and the applicable quarter. Test each observation on its own, including supplier and buyer concentration. No arbitrary points for undated clues.
3. **Define the decision first.** Label an analyst review separately from a sale or a credit intervention. Measure avoided misses, serious misses, false alarms and time available. Determine acceptable burden from real review costs and the investor’s objective before evaluation. No assumed loss weights.
4. **Arrange genuinely new evaluation before any training.** Freeze the sampling frame without conditioning on survival or report availability. Separate legal entities, ownership groups, industries and calendar blocks. Record changes of control and failures. An independent custodian should withhold outcomes and enforce one use. Keep existing protected material and the remaining Helsinki names unopened. Establish enough independent groups and years for an informative lower bound. No new registration has been made.
5. **Only then reconsider a learned rule.** Compare an unchanged single-factor method and simple controls on the same support. If there are enough independent events, analyze calibration with a low-dimensional time-ordered model, blocked by group, and multiplicity-aware comparisons. Reject a combination unless independent evidence supports its additional value and it preserves severe-event detection.

### What remains unchanged

This local study adds **zero** prospective grades. Annual production v6, experimental v7, the existing minimum of 30 distinct eligible cases and both 75% gates, study-specific requirements, 2,111 pending forecasts, overlap handling and protected evidence remain unchanged. Follow the original [dates and sequence](../cycle-12/history.md) and [custody safeguards](../cycle-13/handoff.md). Nothing was scheduled, registered, settled, committed, pushed or deployed.
