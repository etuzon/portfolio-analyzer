# Company Outlook · Cycle 18

15/12/2026 · [Interactive report in English](report/complete.html) · [דוח אינטראקטיבי בעברית](report/complete.html?lang=he) · [Research database](evidence.sqlite3) · [Reproduction](reproduction.md)

**Public disclosures sometimes identified the endangered business well in advance. The tested rules could not do so reliably.** The contract warning caught 5 of 21 next-year operating declines and missed 5 of 8 transitions into loss. The latest quarter caught 12 declines and missed one transition. A higher count of correct calls concealed the loss of seven detections. No new method clears the required standard for a reliable 75% prediction. **Reject adoption. Keep the three questions separate.**

The useful early observations identified what could still change. At [NACCO](forensics.md) costs were outrunning contractual price resets. At [Tefron](finance/israel.md) a customer indication backed by materials commitments offered less protection than an order for finished goods. At [Yellow](forensics.md#missing-statements-and-business-exits) a $500m lending facility translated to $12.8m of management-accessible credit in March 2023. These supported a product-level downside case or an urgent financing review. They did not identify the timing or price of a successful sale.

[Mandate](request.md) · [Lessons from 17 earlier cycles](history.md) · [Frozen method](protocol.md) · [Company evidence and investment outcomes](forensics.md) · [Israeli investigations](finance/israel.md) · [Financial challenge](finance/review.md) · [Independent QA](qa/README.md) · [Standalone analyst guidance](../../../.agents/skills/buffett-davidi-analysis/references/contract-evidence.md)

## A. Financial early warning

### The same companies, dates and outcome

At 12/12/Y the first fully future year is FY Y+1. For December filers compare its operating profit divided by consolidated sales with FY Y from **the same first eligible FY Y+1 filing**. The event requires a fall greater than 0.5 percentage points. The base year still has an unfinished quarter. A severe event here also moves from positive operating profit to an operating loss.

The original hypothesis was that fewer dollars earned over nine months from obligations already outstanding on 1 January may indicate a thinning base of committed work or slower delivery. Compare with the prior nine months in the same Q3 filing. Require nonnegative amounts bounded by the original opening balances with total and component checks. A lower value warns. This differs from extrapolating the margin itself but can still reflect contract duration, billing practice or product mix.

Of 781 attempts for 2020–24, 174 had two nonnegative tag amounts. Another 67 lacked a necessary component, 13 failed component reconciliation, five had a part above the total and two exceeded opening. **87 issued calls (11.1%)**, 72 with every comparator, 69 with an outcome (8.8%). There were 31 issuers, 18 linked groups, five years and 21 events. See [individual decisions](switches.csv) and [all 3,100 scheduled observations](ledger.csv). None is a new prospective prediction.

| Method on those 69 | Correct | Accuracy | Balanced | Precision | Recall | Misses | False alarms | Severe misses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Contract revenue tag | 41 | 59.4% | 49.4% | 29.4% | 23.8% | 16 | 12 | 5 |
| Cycle 17 trailing margin | 32 | 46.4% | 45.4% | 26.5% | 42.9% | 12 | 25 | 3 |
| Latest quarter | 38 | 55.1% | 55.7% | 35.3% | 57.1% | 9 | 22 | 1 |
| Nine months | 33 | 47.8% | 46.4% | 27.3% | 42.9% | 12 | 24 | 2 |
| Previous annual change | 34 | 49.3% | 47.5% | 28.1% | 42.9% | 12 | 23 | 4 |
| v6 negative peer call | 41 | 59.4% | 46.7% | 23.1% | 14.3% | 18 | 10 | 6 |
| v7 negative peer call | 44 | 63.8% | 51.2% | 33.3% | 19.0% | 17 | 8 | 5 |
| Historical split classifier | 48 | 69.6% | 50.0% | — | 0% | 21 | 0 | 8 |
| Never warn | 48 | 69.6% | 50.0% | — | 0% | 21 | 0 | 8 |
| Always warn | 21 | 30.4% | 50.0% | 30.4% | 100% | 0 | 48 | 0 |

The old peer models answer a different question about relative revenue growth and net margin. Their stored negative calls are tested here as binary alarms. On [the wider 508 matched outcomes](matched.csv) corrected Q3 scored 257, annual 274, Cycle 17 scored 241, v6 272, v7 280 and silence 306. The new rule cannot cover those 508. Its 59.4% cannot be compared directly with Cycle 17’s 47.4% on that wider sample. [The prior review](history.md) preserves the original three-way results.

### What changes in an investor’s review queue?

* **Switching from Q3** adds three detections and loses ten. It adds seven false alarms and removes seventeen. The new severe detection is Kodak. The five lost are Discovery, NACCO, Paramount, LSB and AMC Networks. Assuming constant costs within each error class, the reduction of ten net false alarms offsets seven additional misses only at a miss-to-alarm cost ratio of 10/7. Above it Q3 is preferable on these counts. The calculation assigns no loss weight and omits different severities. A review and a sale have different consequences.
* **Uncertainty.** Accuracy’s descriptive 95% range is 40.81–77.36%. The paired advantage over Q3 is 4.35 points, range −16.28 to +28.13, from 5,000 crossed group and year draws. Omitting 2020 reverses the lead to 32/58 vs 33/58. Omitting one linked group leaves +2 to +4 correct calls. All three unresolved common cases have identical Q3 and contract calls. Their results cannot change the net three. Selection, repeated hypotheses, overlapping dates and five common year shocks remain. [Omission tests](qa/omissions.csv)
* **Selective warning.** Before requiring every control, 24 warnings cover 3.1% of attempts. Six of 20 known warnings materialized, with 18 declines among 59 non-warnings and 238 among 588 graded abstentions. Only three of the 53 severe cases with known outcomes were flagged across the full roster. A prior-original consistency check yields five hits in 19 graded warnings. There is no demonstrated high-confidence subset. [Counts](selective.csv)
* **Timing.** The five correct common warnings preceded annual filings by a median 442 days. Only 20 days separate the decision and the start of the target year. Intermediate results, bond prices and contract disclosures may move first. No one-year trading lead is established.

### Definition risk and empirical ranking

[Reviewing the 87 notes](notes.csv) identified ten general movements, three closed quarry-right runoffs, eight limited streams and 66 other explicit opening attributions. A movement table may release obligations created after January. At Allison, 130 opening + 37 new − 29 recognized = 138. The previous year 131 + 42 − 35 also gave 138. Without other movements, releases from the two opening cohorts lie in 0–29 and 0–35 respectively. A decline is unidentified. At Paycom, using $19.138m of prior total recognition instead of the $13.548m opening portion reverses the direction against $16.185m. [Detailed examples](finance/review.md)

| Post-result scope check on comparable decisions | Grades | Contract correct | Q3 correct | Detected by contract / Q3 |
|---|---:|---:|---:|---:|
| Mechanical tag with balance checks | 69 | 41 | 38 | 5 / 12 |
| Explicit opening attribution, including limited products | 59 | 33 | 33 | 4 / 12 |
| Also accept quarry runoff | 60 | 34 | 34 | 4 / 12 |
| Remove known limited streams from explicit set | 54 | 29 | 30 | 3 / 11 |
| Also remove printed ties | 52 | 28 | 28 | 3 / 10 |
| Also require stable earlier amounts and later comparatives | 48 | 25 | 24 | 3 / 9 |

The last row uses future information for diagnosis only. No remaining label certifies groupwide demand. The [complete indicator ledger](factors.json) distinguishes 20 new mechanical comparisons, eight issuer-specific price, volume and construction probes, 43 published historical probes and 49 filing questions. [Ranked contributions](ranking.csv) show accuracy differences, coverage, gains, losses and severe changes against Q3 on each method’s own matched cases. None has verified predictive superiority. Differing samples invalidate a winner across rows.

1. **For additional detections**, rising current contract assets found ten net additional declines at fifteen net extra false alarms on 83. Rising bad-debt write-offs gained five for two on 36. Warranty accruals gained three for one on 31. The latter missed one severe case Q3 caught and gained another. These warrant reading collection and warranty notes, without formula weights.
2. **For fewer reviews**, a negative catch-up adjustment improved ordinary accuracy by 15 points on 20 while catching zero of five declines. Falling remaining obligations saved twelve net false alarms but lost six net detections on 146. A single transfer-to-receivable comparison and no usable loss-provision comparison cannot support a ranking.
3. **For severe changes**, prefer retaining the Q3 comparison as a challenge on the common 69. All estimable intervals for the 20 fully matched accuracy differences versus Q3 include zero. The old [2012–17 statistical split](../cycle-17/training.csv) saw 124/277 declines without and 106/242 with a Q3 warning and chose silence in both branches. There are too few independent origins and events for selecting or tuning a richer learner. No composite or recalibrated score was fitted.

### Other periods and risks

| Horizon | Common grades | Contract correct | Cycle 17 | Q3 | Nine months | Previous annual |
|---|---:|---:|---:|---:|---:|---:|
| January–March Y+1 | 89 | 49 | 59 | 59 | 59 | 41 |
| FY Y, nine months known | 80 | 42 | 73 | 58 | 70 | 36 |
| FY Y+1 | 69 | 41 | 32 | 38 | 33 | 34 |
| FY Y+2 vs Y+1 | 56 | 31 | 28 | 26 | 30 | 28 |

In the current year the large 73/80 includes nine known months. On isolated, still unreported Q4, the contract rule scored 40/77 against Q3’s 50/77. [Wider pairwise slices](subsets.csv) for FY+1 include 79 outcomes. Contract results were 11/17 manufacturing and 36/62 elsewhere, 32/52 in years with a higher June US policy target vs 15/27 otherwise. By origin year the results were 10/14, 5/13, 9/15, 16/23, 7/14. Only seven historically disjoint observations remained (both methods 4/7). Exclusion of the older classifier’s training members left 20/30. All these US histories were previously exposed.

* **Profit to loss.** On 62 profitable bases the tag caught three of eight turns with 12 false alarms vs Q3’s seven with 20. Among 71 observations, it caught five of 25 operating profit declines and five of 26 net profit declines.
* **Cash.** Define substantial stress for this study as an operating cash decline at least 5% of base sales. The tag caught one of ten with 16 false alarms vs seven and 27 for Q3. At 2% and 10% it caught four of 19 and zero of two. The one positive-to-negative operating cash transition was caught with 17 false alarms. Interpret these as scenarios. [All controls and endpoints](risks.csv)
* **Credit.** Three of 14 current-asset shortfalls were caught, with 15 false alarms. No 1.03 or 2.04 event supports recall estimation among the 72 matched calls. Missing statements, refinancing difficulty, covenant breach, petitions, restructurings, delisting and insolvency are distinct. [Yellow, MRC and Hill](forensics.md#missing-statements-and-business-exits) show why a separate event ledger matters.

### Independent one-use historical challenge

The reviewer selected five Nordic construction groups using an earlier government directory and three wind equipment makers using an earlier industry source. One wrong-year document caused withdrawal before scoring. One other perimeter broke comparability. Broad order books gave **4/4** for contractors with one decline, and **1/2** for wind with one missed decline. Only Vestas supplied a strict pair of firm commitments, a correct non-warning with no event. Its first +1.83 point improvement became −5.46 on a later policy. These dates and issuers were kept from method development. The challenges are retired. They are different tests, neither externally blind trials nor confirmations of US contract recognition. The unqueried source rows and prior protected reserves remain unused. [Sampling and original documents](qa/challenge.md)

## B. Business quality

On 67 comparable two-year histories, the contract rule spotted 4 of 18 failures to sustain positive operating profit with eight false alarms. The last annual sign caught four with one. For positive operating cash after all cash PP&E in both following years, each caught two of nine failures, with eight vs two false alarms. [Detailed comparisons](quality.csv). These screens cannot identify maintenance capital, durable advantage or return on incremental capital.

Estimate through-cycle owner cash after working capital, replacement investment, leases, claims on cash and dilution. Track additional normalized after-tax operating profit against the positive capital deployed to produce it, including integration, goodwill and elapsed time. Avoid assigning returns when acquisitions have no traceable cohort. [GEICO, Tesco, Precision Castparts, a missed station](forensics.md#buffett-and-davidi-as-testable-hypotheses), [Tefron, Lipman and Partner](finance/israel.md) distinguish execution, structural erosion, entry price and control rights. [The GEICO cost reconciliation](qa/ownership.md) shows why a later book basis can misstate original investment.

**Investment consequence.** The [post hoc return check](market_design.md) covers eight severe events and twelve false alarms. Eleven decisions have readable index pairs in the original statements. Four more were recovered separately. Paramount’s two share classes diverged during the same operating loss. Activision and Parsons were both false alarms and produced roughly −28% and +37% respectively during the next holding year. These observations reject a mechanical mapping to negative returns. They cannot estimate avoided losses. [Results, dates and caveats](forensics.md#investment-outcomes)

## C. Growth and profit forecasts

* **Billing estimates.** Add the change in total contract liabilities to nine-month sales, then subtract the change in net contract assets. The resulting growth rate had 19.89 percentage points mean absolute error predicting reported sales growth across 43 vs 16.31 for Q3 and 13.50 for zero. Dropping the asset adjustment yielded 20.85 vs 16.08 for zero on 160. These flows mix billing terms, currency, refunds, acquisitions and reclassifications. In [separate directional comparisons](growth.csv) the opening signal underperformed flat forecasts on revenue, both margins, operating income, net income and diluted EPS. An organic estimate requires an explicit constant-perimeter bridge.
* **Homebuilders.** Backlog dollars missed home closing revenue growth by 25.70 points, units 21.08, implied price 12.04, net orders 31.57, Q3 sales 12.82 and zero growth 9.54 across nine. Unit count times implied price already equals book dollars. Meritage’s September 2023 book fell 44.86%, yet FY2024 deliveries rose 11.70% and sales 4.70%. New work can be booked and delivered within a quarter. Releases supplied three cancellation pairs on mixed bases. [Nine comparable 10-Q cancellation rates](finance/cancels.csv) yielded 8/9, exactly a 2022 indicator shared by all three firms. Removing 2022 removes every decline. [Volume, price, gross margin and sensitivity](builders_metrics.csv)
* **Israel.** [ZIM and ICL](finance/israel.md) illustrate prices falling from a peak before falling year on year. Repricing only exposed freight and potash sales repeated all eight Q3 decisions, getting 3/8. Both volume cases got 4/8, with different severe-event detection. Six of eight years deteriorated, so warning always got 75% with 50% balanced accuracy. ZIM’s initial adjusted EBIT guidance contained one of five outcomes. By Q3 it contained three, the same number as the implied remaining quarter. ICL’s 2025 potash price is $316 vs $333 per tonne in different reports. Neither entered a prediction. [Raw company scenarios](finance/resets.csv)

## Source integrity and Cycle 19

Independent QA caught a storage denominator still used for growth controls and later changes after a correction to the main warning. Transco Q3 2020 changes from +19.93% to −3.06%. [111 corrected fields](growth_audit.csv) preserve the old values. The [original partial error](growth_original.csv) of 20.83 became 20.85, vs 21.48 after dropping the whole linked group. The principal 69 did not include the affected issuers. [Independent reconstruction](qa/growth_reconciliation.csv) and [finance’s review](finance/review.md) agree. We checked all 316 annual sales and operating amounts on 79 graded tag decisions against original reports, examined 87 notes and investigated the [worst operating losses at 29 issuers](losses.csv). This targeted check does not certify every field of the wider panel.

1. **Start from a population before outcomes.** Keep failures, merger exits and private survivors on the roster. Use independently held company groups and non-overlapping calendar blocks. Verify disclosure coverage before choosing a test. Preserve unopened evidence. Do not reuse either external challenge.
2. **Test what remains exposed.** For contractors independently extract unapproved change orders, remaining fixed-price cost exposure and loss already accrued. For exporters test contract reset dates against net input exposure. For stressed firms test the next funding gap on drawable liquidity. Separate exposures, no composite. Freeze units, bases, abstentions, controls and analysis before results.
3. **Test usefulness separately.** Compare with Q3, annual and calendar or sector controls. Report severe switches, the review burden, timing before earlier public news, uncertainty and coverage. A later investment experiment would need an independently defined action, exposure, security class, price after publication, distributions, costs and realistic alternative. No new prospective research was enrolled.

The existing 30-distinct-eligible minimum, both 75% requirements including the Wilson lower bound and all study-specific gates remain in force. This is a local historical investigation. Production v6, experimental v7, prior work and all 2,111 pending forecasts are unchanged. No commitment was created, settled, pushed or deployed.
