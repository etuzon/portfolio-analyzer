# Evidence, economics and forecast tests

[Summary](README.md) · [Pre-analysis plan](study.md) · [Implementation choices](overlay.md) · [Financial review](finance/README.md) · [Statistical limits](independence.md)

## Measurement comes first

Each prediction concerns relative financial performance. A joint positive class requires that reported revenue growth exceeds the original peer median by **more than one percentage point** and current net margin exceeds its own peer median by **more than half a point**. Negative requires both gaps below the corresponding negative cutoffs. Other complete observations are neutral. The calculation uses 100(S/P − 1) for current and prior sales S and P, 100E/S for income E, positive sales and a 1e−10 point tie tolerance. For 110 versus 100 sales, 11 earnings, 8% peer growth and 9% peer margin, the gaps are +2 and +1, hence positive. A 9.9 earnings figure would instead give a zero margin gap and neutral. Missing figures and unavailable peers cannot produce neutral. Growth and margin comparisons have separate medians. A good outcome for a company's stock is a different question.

**Annual v6.** The [unchanged reproduction](../cycle-11/known11.py) checks the prior registered classes. Its seven target-minus-median components are sales growth, net income growth, net margin, operating cash less absolute capital spending over sales, negative debt over sales, current ratio and change in margin. Percentage and percentage-point scales apply except to current ratio. The weights are 12, 10, 10, 5, 2, 1, 5 and the corresponding spreads 20, 30, 20, 15, 30, 0.8, 5. Clip each weight × (1 + gap/spread) / 2 between zero and its weight and round to one decimal. Sum to one decimal and rescale by 100/45 to one decimal. At least 65 is positive, below 35 negative, otherwise neutral. The score is a comparison index. Required inputs, positive prior earnings and denominators constrain the population. No production calculation was modified.

**Quarterly research.** At each 12 December date the latest complete calendar quarter is July–September. Apply the original relative rule to that standalone three-month period. Use the same original members for both sales columns and the single-period income numerator. Derive Q4 outcomes only where the archived annual less nine months audit supports the scope. The first unstarted quarter is Q1. The [new prospective rules](forward/protocol.md) also track Q3 and a second seasonal cycle, with a fixed information set. Measure interim additions to annual v6 separately. A later forecast made with refreshed information would be a different experiment on the same outcome.

## Independent statement checks

[SEC machine-readable data](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets) locate claims. The original report, equity statement, cash statement and footnotes govern the interpretation. A matching tag and API value can reflect the same underlying error. The [CFA financial analysis framework](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/financial-analysis-techniques) motivates looking beyond ratios. The [IFRS principal and agent analysis](https://www.ifrs.org/projects/completed-projects/2022/principal-versus-agent-software-reseller-ifrs-15/) motivates examining control before transfer. Neither supplies the forecasting thresholds.

1. Confirm legal identity, group control, filing order, form, fiscal dates, exact prior comparison, currency, original accession and receipt hash. Compare undimensioned consolidated contexts only. Keep restated comparatives alongside the earlier filing with its own date. Reconcile signs, powers of ten, precision, instant versus duration and conflicting tags. Never add overlapping alternatives or assign zero on absence.
2. Trace consolidated profit less the signed minority allocation, redeemable or other allocations and any preferred deductions. Distinguish parent income, basic common earnings and management adjustments. Use a comparable revenue denominator. Even parent earnings divided by group sales mixes claims. An across-the-board switch to group income can import missing or incorrect tags. Check both years for the annual numerator.
3. Inspect recognition, agency presentation, price, volume, acquisition timing, divestiture, FX, discontinued operations, policy revisions, exceptional charges and small bases. Reconcile amounts at reporting precision. Preserve the alternative and unresolved residual. An acquisition adjustment on one line cannot establish a full organic bridge. Review charges for recurrence and consequences for future capital needs before considering any removal.
4. Compare cumulative operating cash to the **same** period's earnings. The narrow free cash proxy subtracts cash paid for equipment. A second measure may include separate software spending only if there is no overlap. Review restricted cash, principal, debt carrying amount, current maturities, leases, interest coverage, covenants and maturity dates. Ratios and text matches trigger inquiries. Missing disclosures cannot establish solvency, absence of leverage or the ability to refinance.
5. Store nine assessments independently. A passing source check cannot offset an unresolved income discrepancy. Keep source, accounting, period, revenue, earnings, cash flow, financial stability, corporate events and peer suitability visible. [Definitions, warning counts and rationale](finance/README.md#evidence-by-dimension) · [Detailed company file](finance/companies.csv) · [Group file](finance/groups.csv)

### What we verified

The [initial issuer screens](coverage.csv) cover 443 detailed calendar-quarter checks, 149 earlier annual checks and 192 additional registration checks. One representative original per CIK is shown. A different period can have a different risk. The [2,111 group rows](group_screen.csv) aggregate the most restrictive warning in each dimension across required members. An alternate peer has its own record. Suitability is assigned only to reviewed pairs. Groups with no economic review remain unknown in that dimension. The limited designation allows remaining warnings. No company received unrestricted verification.

| Evidence at the initial check | Companies | Group-period rows |
|---|---:|---:|
| Limited checks passed | 687 | 1,522 |
| Accounting question | 52 | 313 |
| Insufficient evidence | 26 | 63 |
| Exceptional event | 19 | 143 |
| Unsuitable or unresolved pair as controlling reason | Assessed on pairs | 70 |

The later [192-company review](finance/extension/README.md) added 30,100 supported original amounts. Its separate notes preserve 375 unsupported items. At [Infobird](https://www.sec.gov/Archives/edgar/data/1815566/000173112226000522/e7504_20f.htm), subtracting a minority loss of $17,455 from the $57,203,388 group loss gives a $57,185,933 owner loss. The two concepts are reversed. [MicroCloud](https://www.sec.gov/Archives/edgar/data/1841209/000182912626002773/microcloud_20f.htm) and [iQSTEL](https://www.sec.gov/Archives/edgar/data/1527702/000166357726000346/iqst10q3_093026.htm) repeat consolidated amounts where an allocation is needed. These four period-specific exceptions touch 14 pending rows including 13 primary inputs. No direction changed on recomputation. The original primary, benchmarks and initial screens stay locked. Always inspect the supplement before treating those amounts as evidence. All ten additional debt conflicts have separate reconciliations.

The [18 comparative groups](finance/cases.csv) involve 19 companies and 32 comparisons. In 28 changed quarters a bridge is possible, sometimes including unresolved display or scope items. Four missing first reports have corroboration only. [Case notes](finance/notes.psv) and [additional notes](finance/addenda.psv) distinguish revision, accounting policy, perimeter and timing. Open amounts include Jazz cumulative sales differences of $53k and $60k, Spruce differences of $1k, and incompletely identified BranchOut transactions. At Dolphin, standalone pretax income plus tax benefit gives $230,277. Equity and the difference of cumulative periods give $230,278. A dollar difference in interest is a lead. No evidence establishes a minority allocation or a precise cause. Keep the original $230,277.

The [debt investigation](finance/debt.csv) includes an Xperi receivable misclassified as debt, an unexplained $265k at Caris and a noncurrent subtotal at Rocket Lab. At [Abbott](https://www.sec.gov/Archives/edgar/data/1800/000162828026070154/abt-20260930.htm), reported 14.46% growth, 5.95% after a single acquired-line subtraction and [management's 7% comparison](https://www.sec.gov/Archives/edgar/data/1800/000162828026066601/abt-2026q3xexhibitx991.htm) measure different effects. FX alone gives 14.8% on management's basis. Keep the reconciliation scope visible.

## How much did statement verification help?

The historical test uses a narrower check than the full company review. It confronts 850 annual and 850 interim inputs against original filings. The [annual](annual_match.csv) and [quarterly](quarter_match.csv) records include 45 and seven XML parse failures. Retain conflicting and unsupported contexts. Matching core amounts alone admits 743 and 832 issuer rows. The stricter structural check admits 655 and 766, including a borrowing consistency check even where debt is absent from the quarterly formula. The additional scope tests leave 646 and 757. Group earnings pairs remain absent in 249 and 420 respectively. This small historical reader supports the observed document conventions only. A numeric transcription check cannot establish the economic validity of every label.

| Matched intervention | Annual, hits vs v6 | Following Q1, hits vs Q3 |
|---|---:|---:|
| All members pass the structural screen, no change of amounts | 140 vs 140 / 304 | 299 vs 299 / 512 |
| All members pass scope checks, use group profit where explicit | 131 vs 129 / 286 | 292 vs 295 / 505 |
| Demand explicit group earnings throughout, prior Cycle 11 definition | 65 vs 66 / 135 | 48 vs 48 / 75 |
| Text-selected input peers alone | 248 vs 264 / 581 | 356 vs 381 / 619 |
| Text-selected inputs and partial group earnings, prior Cycle 11 definition | 242 vs 261 / 574 | 356 vs 381 / 619 |

Partial substitution keeps owner earnings where the required explicit group pair is absent. It is deliberately restricted to a sensitivity test. The +2 annual change comes from four wins and two losses against the same v6 calls. The crossed paired range is −1.33 to +3.58 points. For Q1 there is one gain, four losses and one extra severe reversal, with a range of −3.22 to 0.00. [Paired statistics](metrics.csv) · [Common support](common.csv)

On identical original groups the structural screen changes availability alone. Annual accuracy inside versus outside was 140/304 versus 193/419. Q1 was 299/512 versus 159/232. Removing the unrelated debt requirement in the amount-only sensitivity gives 429/699 versus 29/45. Thus the difference partly reflects how a screen changes the sample. No monotone link between financial evidence and accuracy is demonstrated. The richer current-period dashboard has yet to face a future result. [Amounts and acceptance](field_coverage.csv) · [Outcome breakdown](field_accuracy.csv)

## Can an economic peer replace a statistical match?

[Hoberg and Phillips](https://www.nber.org/papers/w15991) motivate examining the products firms actually offer. Similar descriptions can still mask distinct customers, contract duration, inventory, funding and pricing power. The [review rubric](peers/rubric.md) requires a product or end-market link, revenue and cost drivers, geographic and capital sensitivity, and review of ownership. A means close, B conditional, X excluded and U unresolved. Forty-three of 45 profiles include a numerical mix measure. These describe different axes of exposure and cannot be summed. Adjacent products and a shared currency alone are weak support.

The two-person challenge found 13/18 exact grade matches and 14/18 A-or-B decisions in agreement. Financial review disputed four enterprise software analogues. The second reader had seen earlier examples. Counting only matches selected by the person assigning their grade inflates apparent comparability. [Independent decisions](finance/second.csv) · [Agreement](reviewers.csv) · [Profiles, pairs and 247 calls](peers/review.json)

* On 13 pending targets the original comparison had 14/26 acceptable slots and five close ones. Automated distance with fallback increased these to 15 and seven. Expert and hybrid sets of two covered 11 targets, and strict A-only two-peer sets covered four. With one, two and three qualifying names, expert coverage was 12, 11 and nine. Twilio had a defensible carrier-fee analogue in Bandwidth, without a second suitable company. Choice Hotels' fee model differs from asset ownership or timeshare credit. MaxLinear's neutral class became negative using a connectivity supplier in place of solar equipment. Original outcomes still use the registered companies.
* Of 325 consecutive graded Q1 pairs, 247 changed their original input membership. Text sets changed 223 times in 269 available comparisons. Mean Jaccard distances were 0.452 and 0.532. These are different supports. Changed directions can reflect underlying results too. Of 522 larger groups, 255 were deletion-stable (169 hits), 267 unstable (154 hits). Two-peer groups cannot lose a member while meeting a two-peer minimum. [Stability](stability.csv)
* Nearest two by annual sales gave 318 vs 333/723 annually and 423 vs 458/744 on Q1. Three and five gave 241 vs 241/495 and 141 vs 153/307 annually, 323 vs 323/522 and 182 vs 183/315 for Q1. Common control, customer channels and shared suppliers still threaten independence. Distinct registrants alone do not settle it.

### Identical outcomes for the four economic alternatives

An independent reader examined only the 29 sanitized FY2023 business descriptions in four industries, keeping [classifications](peers/historical.csv) separate from grades. The coordinator had prior exposure. The reviewer chose economic classes without outcomes. The closest two within each admitted class by absolute log sales distance are used for prediction. The entire original grading basket stays fixed. Only three four-company classes supplied two peers, leaving 12 possible targets. The strict predeclared joint screen produced **zero** comparisons. Report that failure first.

The following [post-result diagnostic](expert_recheck.csv) uses [explicit reconciliations](expert_bridges.csv) for debt, rounding and scope. It removes a debt-only flag for a quarterly rule without a debt term and uses the explicit debt-free statement at Select Water. It cannot replace the failed strict study. The [first pass](diagnostics/first_bridge/expert_recheck.csv) retained ten annual comparisons before that evidence was isolated.

| Known outcome | Available | Original | Statement reconciliation | Economic peers | Both |
|---|---:|---:|---:|---:|---:|
| Current FY, v6 | 12 | 9 | 9 | 10 | 10 |
| Implied Q4, Q3 benchmark | 11 | 10 | 10 | 6 | 6 |
| Following Q1, Q3 benchmark | 12 | 9 | 9 | 9 | 9 |
| Following Q2, Q3 benchmark | 12 | 5 | 5 | 5 | 5 |

Liberty supplies the single annual gain. Ranger shifts from neutral to positive on an actual negative outcome, creating an additional severe error. There are at most three disjoint comparisons. The [financial challenge](finance/README.md#post-result-investigation-of-the-reviewed-2024-sample) independently ties original balances to the alternatives. Applying the partial profit convention after debt reconciliation reduces the original annual result to 8/12. Favoring one result after seeing the other periods would be selection by success.

## Which quarterly additions survived?

The [lag supplement](lag_design.md) uses only the [first-quarter facts](first_quarter.csv) and [second-quarter sales](q2.csv) from already exposed issuers. Holding the Q1 outcome and original group fixed gives these single changes. Each row compares only cases where both issued and the same original grade exists. Missing is distinct from either a neutral decision or a miss.

| Predictor of following Q1 | Graded | New hits | Q3 hits | New reversals | Q3 reversals |
|---|---:|---:|---:|---:|---:|
| Same season Q1 | 723 | 330 | 446 | 49 | 29 |
| Previous standalone Q2 | 676 | 346 | 415 | 38 | 26 |
| Average Q1 and Q2 gaps | 665 | 324 | 410 | 37 | 26 |
| Average Q2 and Q3 gaps | 676 | 401 | 415 | 29 | 26 |
| Average Q1, Q2 and Q3 gaps | 665 | 352 | 410 | 33 | 26 |
| Average only the Q2 and Q3 growth gap | 676 | 387 | 415 | 28 | 26 |
| Average only the net margin gap | 676 | 423 | 415 | 25 | 26 |
| Sequential Q2 to Q3 growth in place of year-over-year growth | 740 | 397 | 454 | 37 | 29 |
| Sequential growth gap less last year's same change | 740 | 375 | 454 | 30 | 29 |
| Operating instead of net margin | 638 | 371 | 384 | 32 | 26 |
| Half the change in operating margin added to net margin | 578 | 334 | 347 | 31 | 23 |
| Neutral on contrary change in gross margin | 105 | 59 | 63 | 3 | 5 |
| Neutral on contrary operating cash confirmation | 719 | 356 | 443 | 4 | 28 |
| Neutral on contrary remaining obligations | 38 | 20 | 13 | 0 | 3 |

[Method-level metrics](metrics.csv) · [Lag comparisons](lag_metrics.csv) · [Machine-readable predictions](experiments.csv) · [Original additions](../cycle-10/protocol.md)

Averaging net margin alone gained 1.18 points with a crossed range around −2.4 to +4.6. It misses the three-point rule. Cash confirmation uses the relative gap of nine-month operating cash less owner profit divided by sales. It avoided 24 severe errors at the cost of 87 fewer hits. Changing a call to neutral is still making a forecast. Remaining performance obligations relative to last annual sales measure contracted activity. They omit some short contracts and variable demand. They are a poor universal substitute for customer orders. Only six linked components and at most seven issuer-disjoint groups remain. Of the 20 hits, 19 are neutral. Balanced accuracy is 33.55% and macro F1 30.03%. On the current year those calls lost 15 to 18/38 against v6.

No comparable guidance panel met all conditions for a joint direction with complete peer sales and margins, matching period, basis and sufficient settled prior errors. The original six sales calls therefore remain separate. On [exposed guidance controls](../cycle-10/finance/guidance-summary.csv) mean absolute percentage error for raw, issuer-adjusted and other-firm adjustments was 1.36%, 0.55% and 0.43% for Cycle 4's 24 cases. On the 19 common Cycle 6 cases the values were 3.10%, 1.23% and 1.59%. Transfer varies by market. A management range midpoint remains a sales benchmark.

### Is an entire future year different?

The [post-result supplement](future_year.md) keeps every original forecast group of 2020–24 and uses only annual amounts already present in [Cycle 7](../cycle-7/final-annual.jsonl.gz). Apply the exact dollar periods, positive sales, current owner profit and common sales tag to the next January–December year. On the contemporaneous cross-check all 723 graded labels reproduce. The 69 origin-2025 attempts are excluded in advance because FY2026 was unfinished. Every later result here was previously known or reconstructible.

Only **133 of 781** groups had all members in the next-year records. By the first missing reason, 619 groups lacked a roster member, 19 lacked unambiguous sales, six lacked earnings and four lacked originals. More than one member can fail. Attrition strongly selects survivors. Prior-year persistence, the designated reference candidate for a whole future US year, matched 59 versus 66 for nine months (−5.26 points, paired crossed range −25.24 to +14.78). Severe reversals were 12 versus ten. Q3 matched 78, with a difference versus nine months ranging from −4.45 to +20.32 points. Annual v6 matched 52 with 18 severe errors. Neutral matched 61. Only 25 groups avoid reuse, with 24 connected components. No expert comparison survived. The result argues against treating the current-year nowcast as an estimate of future-year accuracy. Preserve the registered candidate even though it trailed. [All attempts](following.csv) · [21 method comparisons](following_metrics.csv)

### Company types and economic conditions

Sales below $1 billion, $1 billion to below $10 billion and at least $10 billion define small, medium and large for [these strata](subgroups.csv). Annual hits are 115/263, 189/387 and 29/73. Q1 hits are 161/270, 252/392 and 45/82. Q1 after a quarterly loss gives 104/174. Among others, annual operating cash below income gives 55/81 versus 299/489 for the balance. This weak ordering cautions against penalizing working-capital growth mechanically. Existing peer-relative measures already incorporate industry movements. Among five SICs with 30 or more Q1 observations, the Q3 lead over nine months ranged from 2.9 points in software (7372) to 26.5 in management consulting (8742). Shared shocks and different sample sizes limit such comparisons. Do not create sector-specific rules after observing these differences.

The [dated macro sources](../cycle-7/conditions.csv) give pre-selection May US unemployment and June Federal Reserve upper limits. At unemployment of at least 5%, Q3 matched 137/248 versus 321/496 below it. It matched 232/354 when the policy upper limit was at least 4%, versus 226/390 below. Switching to nine months on either signal alone produced 450 or 433 hits respectively versus 458. These lagged stress proxies do not establish causality. The [leave-stratum-out results](regime.csv) help identify concentration. A company-specific claim would require more cycles and local exposures.

## Evidence, support and abstention

[Calibration](calibration.csv) uses 2012–18 to estimate the historical frequency of **the reference class being correct** in each stratum. Skip 2019. Evaluate on known 2020–25 cases. Accuracy equals correct / graded among issued. Coverage equals issued / attempted. Binary Brier loss is the mean of (early frequency − hit)². Calibration error is the count-weighted mean absolute distance of early frequency from later group accuracy. Use only supported levels in both method and constant. These are descriptive calibration diagnostics of correctness, distinct from a three-class probability distribution.

For Q1 with zero, one or two supporting signals, earlier frequencies were 55/132, 133/238 and 85/157. Subsequent accuracy was 70/128, 197/320 and 191/296. The nonmonotone training order and drift make probability labels premature. Brier loss was 0.2441 against 0.2462 constant, with error 8.82 percentage points. On annual the tier gives 0.1581 versus 0.2494, partly because the support signal already includes much of the year. Annual evidence status alone scored 0.2531 and 5.91 points error versus 0.2494 and 3.15. On implied Q4 only 453/482 had trained evidence levels, with Brier 0.2389 versus 0.2357 on those same rows. [Matched losses by year and direction](matched_calibration.csv)

**How to read the labels.** A historical tier counts agreement with annual persistence and nine months. The support variable alone marks reduced support on an opposite direction, no supporting signal or demonstrable deletion instability. It cannot certify evidence quality. The label “standard” in this intermediate variable includes flagged cases and cases without a deletion test. The planned **joint** rule is the restricted column, which also requires the evidence screen. Historical event, reported-basis, missing evidence and weak-peer flags use the narrower Cycle 11 data. They cannot be treated as the detailed prospective review. Q1 accuracy was 251/392 under standard and 207/352 under reduced. Only 20/29 on the joint rule is supported by a tiny sample. The 41/54 limited-evidence cases and 25/30 weak-peer cases contradict simple ordering.

On 850 Q1 opportunities, unanimity issued 346, of which 296 were graded. It withheld 448 graded outcomes and 56 unknown. It avoided 181 errors including 24 direct reversals, yet lost 82 correct positives, 78 correct negatives and 107 correct neutral calls. It withheld a total of 126 positive and 139 negative realized outcomes including missed calls. Valuing each correct call at one and withholding at zero, the change is −86 at equal error cost and +95 at double error cost. Break-even is 267/181 = 1.475. The restricted rule issued only 31, losing 438 hits to avoid 277 errors. The loss convention ignores severity differences, trading costs and actual payoffs. No abstention receives credit for being right. [All trade-offs](abstention.csv)

The later [secondary registration](support/design.md) freezes interventions before outcomes, separately from immutable primary calls. The evidence filter retains 1,306 of 1,702, the support filter 1,319 and both 990. Of seven observable deletion tests six change a direction. Only 113 tests have complete group income and one changes a class. The remaining sensitivities are unknown. These are prospective counts only.

## Diagnosing errors from original filings

[All 24 original reports, including peers](failures.csv) reproduce the target and median components. The cases were selected to understand mechanisms. They cannot estimate the share of all errors caused by each mechanism.

* [Viad](https://www.sec.gov/Archives/edgar/data/884219/000095017024123522/vvi-20240930.htm) had disclosed the $535m GES sale agreement before forecasting. The business closed the transaction on 31/12/2024. [Pursuit's next Q1](https://www.sec.gov/Archives/edgar/data/884219/000095017025068127/prsu-20250331.htm) shows $37.579m versus $37.231m of recast tourism sales. A −96.14 point margin gap followed. A neutral-to-negative miss combines a known perimeter warning, seasonal exposure and an unsuitable old comparison.
* [American Axle](https://www.sec.gov/Archives/edgar/data/1062231/000106223124000094/axl-20240930.htm) sales fell from $1,551.9m to $1,504.9m. Its peer-relative growth was still +3.33 points. [The next Q1](https://www.sec.gov/Archives/edgar/data/1062231/000106223125000050/axl-20250331.htm) had $1,411.3m sales and $7.1m earnings, turning both gaps negative. Persistence missed deterioration already visible in absolute volumes.
* [Core Laboratories](https://www.sec.gov/Archives/edgar/data/1958086/000095017024117122/clb-20240930.htm) had +8.97 and +3.05 point gaps. [The following quarter under test](https://www.sec.gov/Archives/edgar/data/1958086/000095017025058900/clb-20250331.htm) reports sanctions affecting demand and a suspended shipment. The owner loss of $154k left gaps of −10.54 and −0.57. A direct reversal cleared the margin boundary by just 0.07 points. The timing supports an external shock as a possible explanation. Different business exposures and threshold sensitivity compete with it.
* The [earlier original-statement investigation](../cycle-11/methods.md#what-went-wrong) found misclassified costs and nonoperating income. Those are measurement issues. No correction to a known observation is allowed to erase an original miss.

## Controlled failures

[First controls](controls.csv) · [Additional independent denominator grid](extra_controls.csv) · [Executed states](simulation_results.csv) · [Harness](simulate12.py)

Three operating cash and refinancing regimes, nine revenue bases, seven growth and seven margin levels and twenty clean or stressed settings produce 26,460 checks. The first three bases gave 8,820, below the planned minimum. Six further bases were fixed and hashed before the expanded run. Integer rounding and a zero-prior case lead to 25,800 distinct configurations. An integer cross-product oracle checks an independent decimal and floating-point path using synthetic inline reports. Simulations include issuer, period, segmentation, tags, scale, sign, currency, conflicting duplicates, missing profit, attribution, preferred deductions, liquidity, cash spending, corporate events, unconnected or affiliated peers and conflicting signals. Each test isolates one intervention within an economic regime.

Outcomes were 13,230 accounting holds, 3,969 insufficient, 2,646 peer holds, 1,323 event holds, 1,323 reduced support and 3,969 limited. Changing the claimed numerator altered 588 classifications. The reader receives an independent statement value for contradiction tests and explicit peer and event flags. It cannot discover every misleading issuer disclosure or hidden control link unaided. These are tests of logic under chosen inputs. The counts have no empirical frequency or forecast interpretation.
