# What each test measures

[Results](README.md) · [Prior record](history.md) · [Dated protocol](protocol.md) · [Forecast code](issue.py) · [Score code](score.py) · [Separate QA](qa/README.md)

## Observation and outcome

At 12 December of year Y, September Q3 and nine months were public. These are December-calendar US issuers. Earlier inputs use the original accessions, fiscal windows, comparative flows, historical reporting entities, currencies and printed corrections from the published archive. The first valid filing of each target supplies both columns of operating profit O and strictly positive comparable sales R. The event is **100 × (O₁/R₁ − O₀/R₀) < −0.5**. Equality is quiet. An exact check uses 200 × (O₁R₀ − O₀R₁) < −R₀R₁. The historical tolerance and exact check agree on every attached label. A severe case also requires O₀ > 0 > O₁. Do not equate all operating losses, smaller sign changes or lower net earnings with this event.

| Horizon at 12/12/Y | Public portion | Write-off rate correct / graded vs Q3 on identical observations |
|---|---|---:|
| Q4 Y, quarter in progress | Nine months, Q4 accounts unknown | 20/41 vs 29/41 |
| FY Y | Nine months known | 33/50 vs 42/50 |
| Q1 Y+1, first wholly future quarter | No target results | 19/50 vs 26/50 |
| FY Y+1, primary | Neither complete FY known | 23/45 vs 17/45 |
| FY Y+2 vs Y+1 | Neither FY known | 16/34 vs 19/34 |

Q4 is each annual amount less the matched original nine-month amount, with reconciliation and comparable bases required in both years. [Residual](residual.csv) · [Full horizon panels](pairs.csv). The 850 current, 850 Q1, 781 FY+1 and 619 longer attempts total 3,100. A reused clue is one disclosure even if tested four times. 781 primary attempts cover 378 issuers, 61 linked groups and 2020–24 decisions. There are 667 graded primary outcomes. Missing labels include 71 sales-basis failures, 12 conflicting sales and 31 unavailable operating amounts. No forced replacement for acquisitions or delistings. Of 749 Q3 comparisons 84 were unresolved. Two additional known non-events (Viad and Granite Construction) had no eligible Q3 comparison. [Individual reasons](ledger.csv) · [Year and grouping slices](slices.csv)

The local historical freeze after the [reconciliation](baseline.csv) is a reproducibility record. The earlier outcomes, prior rankings, issuer names and data availability were already exposed. US forecasts use the *call* columns of earlier studies, including the existing printed corrections, and newly examined financial fields. No later observation informed the new call formula once frozen. These choices cannot make the US study independent. Earlier unavailable sources, ordinary release timestamps, annual comparative reclassifications and missing histories can all alter what is measurable. [Independent Australian chronology](qa/challenge/README.md) has a separate control, fiscal calendar and one-use lock. That challenge is retired. Never pool it with US or Israeli rows.

## Definitions and decisions for every factor

Each signal is a request to review **the reporting group** for the next full financial year. In [input amounts](inputs.csv) USD flows cover January–September unless labeled Q3. A flow rate compares this nine-month flow divided by sales with the same comparative period in the same document. An instant rate divides September stock by nine-month sales and checks the prior September original and denominator agreement. A “rise” or “fall” is strict. These are proxy exposures. For example, group revenue may bear little relation to credit card spend at risk. The financial path, relevant business, mitigation and examples are in the [factor cards](factors.json), [credit review](credit_cases.csv) and [casebook](investigations.md).

Each input link, filing date and UTC acceptance is in the [ledger](ledger.csv) or [peer inputs](sector_inputs.csv). For a peer comparison, use the **last** supporting filing, never simply the focal firm's publication date. The December decision is the common evaluation point. The Q3 source date identifies when that particular statement became available. Earlier releases and agreements can precede it. Missing, conflicting, out-of-domain, unavailable or noncomparable inputs abstain. Unknown recoveries, limits, unpaid orders, remaining hours, FX offsets and denominators do not become zero. A negative net debit cannot pass a gross nonnegative screen. Signed contract adjustments and cash movements keep their sign. Reproductions of old dollar tests retain their original support.

Every row below compares that factor alone to Q3 on its own matching rows. The first number counts graded pairs. Changes in detections and alarms are net. A plus sign in the last numeric column means more false alarms. **No factor is authorized as a decision rule.**

| Factor | Formula and economic test | Pairs | Δ detections | Δ alarms | Disposition |
|---|---|---:|---:|---:|---|
| wrate | Write-off debit rate rises. Resolve the original customer. | 45 | +5 | −1 | Investigate by cohort. Reject blanket use. |
| baddebt | Write-off dollars rise | 45 | +7 | +1 | Scale confounding. Reject. |
| netwrite | Gross debit less explicit recoveries, rate rises | 8 | +2 | +3 | Too few identifiable ledgers. Experimental. |
| absorption | Signed receivable cash use rate rises | 487 | +12 | −16 | Investigation only. A smaller cash release also trips it. |
| provision | Signed bad-debt adjustment rate rises | 222 | +5 | +11 | Reject as an incremental loss estimate. |
| reserve | Allowance / (net receivables + allowance) rises | 282 | +12 | +2 | Reconcile scope and ageing first. Experimental. |
| arload | Net receivable instant rate rises | 487 | +9 | 0 | Review credit sales, terms and later receipts. |
| crate | Current contract asset instant rate rises | 96 | +7 | +3 | Reject replacement. Three severe cases lost. |
| assetcur | Current contract asset dollars rise | 102 | +13 | +14 | Investigate acceptance rights. |
| assetloss | Contract asset loss rate rises | 4 | −1 | −1 | Insufficient evidence. |
| remaining | Remaining performance obligation dollars fall | 184 | −8 | −11 | Reject. Obtain cancellations, delivery and price terms. |
| unbilled | Current unbilled dollars rise | 40 | +4 | +7 | Experimental. Normal milestones also qualify. |
| wrtyrate | New warranty accrual rate rises | 34 | +1 | 0 | Investigate by programme. One severe gained and one lost. |
| warranty | New warranty dollars rise | 34 | +3 | +1 | Volume confounded. Experimental. |
| payments | Warranty settlement rate rises | 30 | +2 | +2 | Check cash, replacement parts and labour separately. |
| reestimate | Revision to prior warranties positive | 18 | +4 | +4 | Check remaining claims. Do not charge twice. |
| standardrate | Standard warranty additions rate rises | 12 | +1 | −1 | Too little distinct coverage. |
| debtgap | Current long-term debt exceeds cash | 408 | −59 | −81 | Reject as operating predictor. Read debt terms. |
| rentgap | Same with current operating lease liability added | 321 | −38 | −55 | Reject. Liability is not a due-date ladder. |
| creditgap | Current long-term debt exceeds cash plus disclosed remaining line | 23 | −3 | −6 | No positive call on graded pairs. Drawability unknown. |
| intrate | Net interest paid rate rises | 409 | +6 | +21 | Financing review only. Interest is below operating profit. |
| overhead | Q3 selling, general and administrative costs / sales rise | 396 | +15 | +11 | Investigate hiring and fixed commitments. |
| gross | Q3 gross margin falls | 336 | +3 | +6 | Compare mix and cost recovery. Reject veto. |
| salesdown | Q3 nominal sales fall | 665 | −32 | −53 | Reject replacement. Keep simple control. |
| fixed | Flat gross margin, unchanged expenses below gross, repeat sales growth | 336 | −28 | −24 | Reject unbounded extrapolation. |

The [actual amounts and tags](extended.csv), [mathematical overlap](duplicates.csv) and [original support](old_support.csv) prevent counting the same piece of evidence twice. No pair with positive joint coverage has identical support and identical decisions across the full US roster. Agreement on a sparse intersection can be accidental. In the historical frequency control, 124/277 previously quiet and 106/242 previously warned groups of observations deteriorated in the [earlier training cells](../cycle-17/training.csv). Both rates are under half. The FY+1 calls thus duplicate never-warn wherever available. A repeated Q3 sales multiplier exactly duplicates Q3 for revenue growth. Neither duplication merits a second vote. A new fitted model lacks independent training, tuning and testing populations.

## Uncertainty and risk of selection

* Accuracy = (TP + TN) / graded pairs. Precision = TP / warnings. Recall = TP / events. Balanced accuracy averages recall and specificity. Unavailable ratios remain blank. [Pairs](pairs.csv) include discordant counts, ungraded pairs, worst and best changes assuming opposite resolutions of unknown discordances, and descriptive uncertainty. [Common panels](common.csv) hold the support constant within each panel. Separate broader comparisons never borrow another row's denominator.
* For write-offs, current contract assets and warranties the respective accuracy, balanced accuracy, precision, recall and optimistic independent Wilson floors were **51.1 / 51.3 / 43.5 / 52.6 / 37.0**, **54.2 / 54.4 / 41.7 / 55.6 / 44.2**, **58.8 / 58.6 / 50.0 / 57.1 / 42.2** percent. There were only 20, 22 and 9 linked groups. The 5,000 crossed whole-group and whole-year resamples multiply the two sets of draw frequencies. Seed 1912. Bonferroni descriptive ranges across these three accuracy differences vs Q3 are −20.0 to +45.5, −21.6 to +33.4 and −50.0 to +67.3 points. Eleven unresolved contract discordances alone permit a change between −6.3 and +13.5 points including unresolved pairs. Five adjacent years are not five independent cycles. No generalization from exploratory subsets or apparently high accuracy.
* [Group and year exclusions](omit.csv) leave the write-off replacement with +3 to +6 detections when dropping a year and +4 to +6 when dropping one linked group. Its union with either benchmark already warning gives zero to three extra correct calls after year deletion. Warranty net detections can turn negative after a group deletion. Manufacturing write-off accuracy was 11/14 against 6/14 but elsewhere 12/31 vs 11/31. All ten true positives belonged to the three years tagged with a higher June Fed target, none to the other two. The two sets also differ in composition and economic shocks. The inherited disjoint subset had only four eligible pairs. [Silent subgroup stress](robustness.csv) retains individual years, groups, industry codes and macro slices.
* **Veto.** Requiring confirmation of Q3 by each rate would clear 6, 12 and 5 alarms and suppress 1, 6 and 3 detections, including 0, 3 and 1 severe cases. Requiring the same of v6 would clear 4, 7 and 5 alarms and lose 3, 3 and 1 detections. On the benchmark union the losses are 3, 7 and 3. A veto safe for one example is not generally safe.
* **Selective alerts.** [Requiring both dollars and intensity to rise](selective.csv) retains only 23, 55 and 14 of 781. Of 23, 47 and 13 graded alerts only 10, 20 and 8 materialize. These policies leave 252, 242 and 254 known declines outside, including 51, 51 and 52 severe. Missing observations remain abstentions.
* **Source corrections.** [46 original note pairs](notes.csv) include net movements, mixed estimates, rounding and ambiguous scope. PLPC’s net wording corrected three provisional labels. [Preliminary](as_tagged/notes.csv) and final calls match. On 34 separate or gross pairs the rate scored 17 vs Q3's 12, with eight true and ten false alarms. Strict explicit gross leaves just six pairs, 2 vs 2 correct. [Alternative allowance definitions](finance/scope_changes.csv) cover PLPC, EXL and Magnite. [Changed cells](field_effects.csv) and [before/after comparisons](field_scores.csv) retain all affected signals by horizon and benchmark. The alternative provision series falls from 95 to 94 correct on 222, reserve stays 140/282. Unreviewed scopes outside this annual panel cannot be certified. Matched annual inputs are in [statements](statements.csv). GCP’s segment result was excluded. No financial measure was rewritten to improve a result.

## Alternative outcomes

[Secondary tests](secondary.csv) use their own eligible populations, including outcomes without a comparable margin. Of 545 profitable bases 55 turned negative, while 53 also qualified as severe. Of 650 positive cash-flow bases 32 turned negative. Operating cash flow fell by at least 5% of prior sales in 142/687, absolute operating income fell in 265/685, net income in 287/710 and current assets were below current liabilities in 130/718. The latter measures a balance-sheet gap only. [The ten event filings](events.csv) on 780 complete histories include three with item 1.03 and eight with item 2.04, one overlapping. There is no defensible general refinancing-difficulty label.

On the identical write-off pairs, positive-to-negative operating transitions scored 19 vs 24 correct of 37, cash sign reversals 19 vs 27 of 43. At 2%, 5% and 10% cash-flow deterioration, correct counts were 22 vs 24, 20 vs 26 and 22 vs 26 on 44 each. At 5% the signal caught 6/13 and raised 17 false alarms. Lower operating and net income recorded 21 vs 17 and 23 vs 19 on 45. Shortfalls scored 24 vs 22. Neither filing item occurred among the 45 fully comparable write-off rows. Recall for those items is undefined there.

## Growth and business quality

The [forecast matrix](growth.csv) preserves 18,600 entries. Q3, last annual change, Cycle 17 trend and zero change are scored on matching rows. [Absolute error, bias, direction and median error](errors.csv) are separate by horizon. Revenue is percentage growth, margins are percentage-point changes, profit and net income are signed dollar changes and diluted EPS is a change in USD per share. Cycle 17 uses the change in the September trailing twelve months for annual operating measures and repeats the nine-month EPS change because per-share measures are non-additive. Comparison of dollar errors across issuers overweights large companies. The following are FY+1 mean absolute errors.

| Metric | n | Q3 | Annual | Cycle 17 | Flat |
|---|---:|---:|---:|---:|---:|
| Sales growth, points | 542 | 31.07 | 22.44 | 28.69 | 16.63 |
| Operating margin, pp | 508 | 50.76 | 27.43 | 36.97 | 28.49 |
| Net margin, pp | 510 | 97.54 | 91.09 | 82.43 | 63.44 |
| Operating profit, $m | 508 | 356.90 | 381.71 | 430.42 | 332.90 |
| Net income, $m | 510 | 423.67 | 429.18 | 477.14 | 387.22 |
| Diluted EPS, USD | 609 | 3.26 | 4.08 | 4.32 | 3.05 |

For the leverage scenario with current Q3 sales S, preceding comparable sales T, gross profit G and operating income O, hold G/S constant, expenses G − O fixed and extrapolate sales S²/T. Margin change is 100 × (G − O) × (S − T) / S². On 336 FY+1 rows mean absolute error was 221.37 pp vs quarterly 68.84 and flat 38.00. Medians were 4.52, 5.52 and 3.21. [Comstock Q3, revenue and operating loss](https://www.sec.gov/Archives/edgar/data/1120970/000112097022000078/lode-20220930.htm) shows $39,850 vs $362,713 and a $2.924m loss, in dollars. A tiny denominator creates −60,257 pp projected versus +9,879 pp in the [annual filing](https://www.sec.gov/Archives/edgar/data/1120970/000112097024000014/lode-20231231.htm). [Removing this observation](outlier.csv) leaves 12.67 vs 19.07 and 8.62, still worse than flat. [Entire error ordering](leverage.csv). No clipping or new eligibility filter was fitted.

**Organic versus reported.** In a post-result document search among the credit cohort, the clearest explicit consolidated series was Corpay, previously FLEETCOR. Repeat its rounded issuer-defined organic rate, which adjusts for acquisitions, dispositions and macro effects. [Q3 2023](https://www.sec.gov/Archives/edgar/data/1175454/000162828023038098/flt-20230930.htm), MD&A consolidated revenues and non-GAAP reconciliation, gave 10%. [FY2024](https://www.sec.gov/Archives/edgar/data/1175454/000162828025008746/flt-20241231.htm) gave 8%. Error +2 pp versus reported 8.72% − 5.77% = +2.95 pp. [Q3 2024](https://www.sec.gov/Archives/edgar/data/1175454/000162828024046515/cpay-20240930.htm) gave 6% vs [FY2025](https://www.sec.gov/Archives/edgar/data/1175454/000117545426000018/flt-20251231.htm) 10%. Error −4 pp versus reported 6.01% − 13.93% = −7.93 pp using unrounded rates. Organic errors average 3 pp absolute vs 9 pp for zero growth, on just one firm. These are diagnostic readings, with the reported fields under CIK 0001175454. A search miss cannot establish no organic growth. No consistent as-of organic bridge was available across industries.

**Actual businesses.** [The Israeli forecasts](finance/predictions.csv) model segment order conversion and shipping at Maytronics, adjusted guidance and realignment at Delta Galil, and a disposal, realized price sensitivity and partial savings at Strauss. [Errors](finance/errors.csv) include revenue, earnings, margin and EPS. [The financial reviewer](finance/israel.md) separates quantities, exporter currency exposure, local labour disruption, input inflation and financing. Unknown customer reorders and production yields limit precision. The US accounting extrapolation cannot replace this work.

**Quality is a different test.** Failure means a nonpositive result in at least one of Y+1 and Y+2. Of 32 comparable operating-profit histories the rate got 17 right vs 27 for last annual sign, both detecting only 3 of 6 failures. For operating cash less all cash PP&E it got 14/29 against 22, catching 3 vs 2 of 6. On the broader [quarter-matched quality panels](quality.csv), last sign scored 368/476 and 294/386 yet missed 84/130 and 67/113 failures. None of these retrospective percentages validates the primary forecast. Total investment includes expansion and omits some necessary spend. [Operating ownership cases](investors/README.md) test capacity, reinvestment, execution, financing, pricing power and who actually captures a recovery. A repeatable incremental return on new capital cannot be inferred solely from a positive operating result.
