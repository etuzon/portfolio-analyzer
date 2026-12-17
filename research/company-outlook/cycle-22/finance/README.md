# Company Outlook Cycle 22 · Financial investigation

15/12/2026 · United States · historical diagnosis, no acceptance credit

**Preserve the original warnings.** Pressure found 51 of 53 severe events. In the same 665 comparisons it was correct 286 times. Of its 547 warnings, 332 were false. The positive rate among warnings was 39.31% against 39.40% among all comparisons. This is broad coverage with little separation in aggregate. Its extra 31 investigations relative to Cycle 19 Combined found 11 further deteriorations including three serious ones. None of these observations provides authority to convert warnings into sales.

The highest-value investigation is a reconciliation of **which activity lost contribution, whether customers actually paid and whether owners can finance the wait**. At Stoneridge a rising group result concealed falling program profitability. At TSS collapsing sales concealed a change in the type of business being billed. Kronos achieved a real rebound and then cut production sharply to preserve cash. These examples show why a universal recovery test failed. They do not establish an improved predictor.

## Scope, timing and audit trail

* [Design](design.md), [earlier evidence and rejections](../../cycle-21/finance/README.md), [US original observations](../../cycle-21/ledger.csv). The earlier ledger is read only through its first 781 public US decisions. The historical target is a fall **greater than** 0.5 percentage points from FY Y to FY Y+1 operating margin, at positive sales, measured on the original FY Y+1 comparative columns. For severity also require strictly positive initial operating income and strictly negative ending income. The following studies leave original cutoffs, rules, peers, denominators and horizons intact.
* [Case evidence](context.csv) covers the 332 false alarms, 11 additional correct detections and both misses. It retains 312 earlier false-alarm readings and includes 33 reviews this cycle. [Additional evidence](additional.csv) covers 120 more disagreements, including 25 unresolved outcomes. Of the 298 disagreements between Pressure and one or more of Combined, Earlier Reminders, Combined Changes and Q1 Recovery, 178 are already in the first file. The union is 465 issuer decisions. The source date for a Q1 reassessment is later than the December decision. No late evidence establishes an early success.
* Each short English and Hebrew note records a relevant disclosure, a mechanism or an unresolved question. Some identify strength or an accounting distortion where weakness itself cannot be established. The notes are **investigation leads**. They do not prove attribution, duration or recovery. The first subsequent quarterly date is a checkpoint for interim evidence. A specific customer, invoice, order, covenant or economic claim may remain unavailable even then. The detailed cases below have stronger evidence. At Nature’s Sunshine, the issuer’s [same-day results exhibit](https://www.sec.gov/Archives/edgar/data/275053/000027505321000035/natrq32021earningsrelease.htm) substitutes for inaccessible quarterly HTML in the narrative only.
* [Source register](sources.csv) contains 55 primary filings for the deeper studies with accession, acceptance, disclosure locator, reader window and decision availability. [Filing changes](amendments.csv) lists relevant recent and current reports in the archived issuer submissions for those issuers, except external customer PACCAR. The discovery index does not establish that each underlying exhibit was substantively reviewed. PACCAR timestamps come from its individual filing indexes. Charges dated to a testing period are usable only once public. Reader line numbers can move as HTML rendering changes. Use the accession and subject. Raw HTML was examined through the web reader and is not redistributed. The checksums for submission metadata and archived XBRL facts do not certify HTML content. Dollar amounts in this review are **USD millions** unless specified. Underlying US ledger and cash fields remain USD. Percentage changes are relative unless stated in points.
* Reproduce locally in this folder with Python 3, running `python3 -B panel.py --archive > panel.txt`, `python3 -B additional.py`, `python3 -B sources.py`, `python3 -B studies.py > studies.txt`, `python3 -B followup.py > later.txt`, `python3 -B charge_test.py` and `python3 -B cards.py`. The archive switch requires previously stored, checksum-matched company facts. Omit it to reuse [extracted cash data](new_cash.csv). Submission date verification also requires the read-only Cycle 16 archive. Hand-read facts, disclosure lines and translations are inputs. [Arithmetic](studies.py), [outputs](studies.txt), [coverage](panel.txt) and [interactive text](cards.json) are supplied. No production data store, pending record or settlement is required.

## When weakness falls in the wrong year

On 12/12/Y, the margin for the annual comparison year Y is still unknown. A business can fall substantially before the target window opens. Start with the last public fiscal year, add nine months Y and subtract the corresponding prior nine months separately for profit and revenue. Divide only after doing that reconciliation. Require positive implied final-quarter sales, common sales concepts, September amounts consistent with their prior filing and comparable original annual amounts in the following filings. The last checks explicitly **use later data** and are solely for diagnosis. The [file by company](comparison_year.csv) records the first reason a row cannot be reconciled, before rounding any flags.

| Observed at initial decision | Eligible | Reconciled | Comparison year fell vs September¹ | Ending year fell vs September¹ | Both |
|---|---:|---:|---:|---:|---:|
| All decisions |665|495|182|220|119|
| False alarms |332|240|90|36|33|
| Correct alerts |215|164|73|148|73|
| Misses |47|37|11|33|11|
| Serious misses within misses |2|2|1|2|1|

¹ Each move compares an annual margin to the same September trailing 12 months using the original half-point barrier. Exclusions were 50 concept differences, 41 September revisions, 34 comparison-year revisions, 21 earlier annual revisions, 19 missing values and five missing reports. These subsets may differ economically from the complete sample.

This timing explains a minority of false alarms. In 204 of 240 reconcilable cases, the final margin either improved from the September reference or fell by at most half a point. In 33 of the other 36, the comparison year had already deteriorated by then. Each of the five decision years contributed cases to the group of 36. Among all 332, absolute annual operating profit fell in 19, net income fell in 44 of 328 and cash from operations fell by at least 5% of previous revenue in 55 of 328. These are different tests. Overlap prevents addition and four missing outcomes are left unknown in each of the latter two. In both serious misses the cash test was negative.

### The danger of claiming an early success a year later

[Independent arithmetic](followup.py) recomputes the original and following outcomes from signed annual dollars without using the investigation classifications. Of 332 false alarms, only 141 across 104 issuers had an adjacent graded target in the exposed ledger. Of 71 correctly quiet decisions, 33 across 30 issuers did. The next-year event frequencies were 64/141 and 14/33. For serious events the frequencies were 13/141 and 0/33. The 191 and 38 unavailable cases remain unknown. Ten and three linked rows had differing annual levels across reports. Removing these leaves 12/131 and 0/30 serious events. This loses Quest and preserves the QVC overlap.

**At all 174 subsequent decision dates the first annual grade remained unpublished.** A strategy waiting specifically for a known false alarm was impossible then. Every one of the 13 later losses had its own repeated warning, among 93 repeated warnings after the original false alarms. No serious loss occurred in the other 48 observed cases with a subsequent quiet decision. The next decision overlaps the unresolved first year, selection depends on continued eligibility, observations repeat, and there are few comparison cases. This descriptive asymmetry cannot authorize a new rule. See [timelines and annual reports](later.csv) and [counts](later.txt).

The [subsidiary][41_parent] and [parent][43_parent] reported the same economic shock in 2024, involving 902 of QxH goodwill and 578 of trade names. QVC equity had one affiliated owner. Counting both as independent investor opportunities would be incorrect. Their two rows remain in the original comparison.

### What those 13 later losses contained

This is a post-outcome sensitivity. Add only the specified amount to each annual operating profit in the later filing. Leave sales unchanged. Recalculate the comparison margin from the adjusted comparative. Do not add a subsidiary’s write-down to its parent’s or include both an impairment and the complete disposal loss that contains it. [Exact inputs, filings, margins and headroom](charges.csv) accompany the [calculation](charge_test.py). A positive distance means that this purely mechanical exercise would clear the margin boundary.

| Later filing | Named expense, previous → current | Current operating profit plus expense | Distance |
|---|---|---:|---:|
| [Clarus][36_late] | Adventure goodwill and trademark 0 → 92.311 |24.917|1.878|
| [FIS][37_late] | Asset impairments, chiefly Merchant, 202 → 17,709 |1,590|346.671|
| [NACCO][38_late] | Long-lived assets 3.939 → 65.887 |−4.250|−68.867|
| [IPG Photonics][40_late] | Long-lived assets 1.237 → 27.006 |−181.248|−353.363|
| [QVC][41_late] | QxH 326 → 1,480 |710|−169.566|
| [Blackbaud][42_late] | EVERFI impairment 0 → 390.204 |119.698|78.746|
| [Qurate][43_late] | Same QxH assets 326 → 1,480 |671|−121.132|
| [Quest Resource][44_late] | Assets held for sale 0 → 5.511 |1.051|−0.333|
| [AMC Networks][45_late] | Impairment and other charges 96.689 → 399.513 |359.913|−61.105|
| [Westlake][47_late] | Chlorovinyls goodwill 0 → 727 |−851|−1,600.104|
| [Avantor][48_late] | Distribution goodwill 0 → 785 |538.8|−476.235|
| [Ironwood][39_late] | Acquired research, separate 0 → 1,095.449 |150.019|−117.699|
| [Kronos][35_outcome] | Unabsorbed cost, separate 12 → 111 |74.5|−49.123|

Among the 11 write-down cases, eight become profitable but only three clear the margin boundary. Omitting the nested QVC observation leaves seven and three among ten. The named amounts differ in scope. AMC includes other charges. NACCO’s additional 7.514 inventory write-down is outside the chosen long-lived asset line. Removing it as well would change the sign again. IPG’s 197.7 loss on disposal in Russia is separate from impairment, which included assets in Belarus. Ironwood’s acquisition expense for research and Kronos’s cost of unused capacity are deliberately distinct. A charge can recognize economic damage long after capital was spent. No owner receives a refund from this calculation. Frequency in cases selected for severe outcomes says nothing about how often an exposure would issue a false signal.

## Two serious losses that Pressure missed

### Beasley Broadcast · decision 12/12/2021

**Available then.** Local broadcast advertising benefits from economic recovery and election demand. This is a market-by-market business with fixed station costs, digital competition and licenses whose value depends on future local earnings. [September results][10_q3] showed 26.69% growth and 6.10 points of quarterly margin improvement with no new September impairment trigger. Nine-month cash from operations of −5.977 less equipment of 3.705 left −9.682. Annual coupon on 300 of 8.625% secured notes is 25.875, paid in two installments each February and August until maturity on 01/02/2026. September cash of 48.142 would leave 35.204 on 01/02/2022 and 22.267 on 01/08/2022 after coupons alone. That assumes all other net movements are zero and balances can be used. Prior coupons embedded in cash flow are not subtracted again. Funding shortage dates, parent access and future refinancing costs remain unresolved.

[The earlier test][10_annual] used a 9% discount rate on 30/09/2020. At the decision this was stale. A common reduction in estimated values must be tested separately against each unit’s own carrying amount. For carrying value B, disclosed excess x and reduction h, each charge equals max(0, B × [1 − (1+x)(1−h)]). [Thirteen market calculations](licenses.csv) show the effect of new information.

| When investors could read it | Test date | Carrying value | 5% reduction | 10% | 15% | 20% |
|---|---|---:|---:|---:|---:|---:|
|19/02/2021|30/09/2020|508.558|2.210|10.646|25.085|48.520|
|[23/02/2022][10_base]|30/11/2021|508.414|0|0.773|3.927|15.802|

Despite a November measurement date, the second disclosure was published **after** the decision. Its discount rate had fallen to 8.5%. Las Vegas headroom rose from 0.9% to 10.3% and West Palm’s carrying amount changed. The sensitivity applies percentage shocks to asset values directly. The actual market paths differed.

**Later tests.** On [09/05/2022][10_next], the company reported a West Palm sale for 1.25 and a first-quarter impairment of 1.9. [15/08/2022][10_q2] brought a 9.5% discount rate and 2.8 of license losses in Fort Myers, Las Vegas and Wilmington plus 5.9 of goodwill. These three license markets had only 15.0%, 10.3% and 7.9% headroom at the November test. [27/03/2023][10_outcome] disclosed further fourth-quarter losses of 19.2 on licenses, 8.9 on Boston goodwill, 1.5 on esports goodwill and 12.8 on franchise rights following weaker revenue projections. The detailed rounded components total 53.0. The precise charge was 52.874470, split 38.594470 and 14.28 across the reporting segments.

Revenue rose from 241.426 to 256.381. Operating income fell from 14.660 to −34.301. Reversing the license portion alone leaves about −10.401. Reversing the whole charge gives 18.574, 4.287 above the 14.286 boundary but still below annual note coupons. A restored accounting sign neither pays lenders nor recovers capital spent on franchises. [Cumulus](https://www.sec.gov/Archives/edgar/data/1058623/000105862323000010/cmls-20221231.htm) had its own license losses and a rising full-year margin. The shared rate environment cannot by itself select the loser.

### Stoneridge · decision 12/12/2023

**Available then.** [2022 customer disclosure][21_annual] placed PACCAR at 15%, Volvo 11%, Volkswagen 9%, Ford 7% and Daimler 7%. The top ten accounted for 63%. Vehicle program awards need releases. The value of each depends on units, content, warranty, development reimbursements and price concessions.

[On 01/11/2023][21_q3] quarterly sales rose 5.03%, and operating income rose from 5.863 to 6.512. The 0.649 gain reconciles exactly to Control Devices −2.034, Electronics +2.231, Brazil +0.333 and corporate +0.119. Control Devices operating income fell **27.04%** in the quarter and **31.32%** over nine months. Segment sales including internal transactions rose from 89.375 to 90.077 while its corresponding margin fell 2.32 points. Consolidated external sales exclude internal transfers. Rising materials, 0.7 of troubled supplier support, North American program weakness and higher expenses coexisted with new electronics products and customer repricing. A fading strike could resolve staffing disruptions without reversing lower electric-platform orders. Forecast North American auto output rose from 15.2m to 16.4m units while commercial markets were expected to contract 13.3% in North America and 15.3% in Europe. Test by program, geography and release.

At September the old line had 183.918 drawn, letters of credit of 1.586 and covenant compliance after amendments. [02/11/2023 refinancing][21_refi] replaced that agreement with a 275 secured revolver to 02/11/2026. The 150 expansion was conditional. Deducting old usage and letters, if unchanged and inside the line, gives at most 89.496 nominal unused. Actual drawing depends on eligibility and covenants. The multicurrency sublimit of 100 cannot be added again. SOFR exposure, first liens and lender restrictions remain relevant. Extending maturity reduces immediate rollover risk without restoring unit profits.

**What followed.** The [01/03/2024 report][21_base] identified a 6.3 annual decline in the North American automotive market for Control Devices including strike effects and slower electric adoption. [01/05/2024][21_next] identified a 12.6 first-quarter decline with expiring programs and softer electric demand. [31/07/2024][21_q2] identified a further 11.5 quarterly loss. These are later confirmations. The [03/03/2025 statement][21_outcome] traced 52.9 of pressure to North American autos including expiring programs, without isolating the expiration component.

| Activity | Sales change | Operating income change |
|---|---:|---:|
|Control Devices|−49.459|−7.404|
|Electronics|−10.499|−1.748|
|Brazil|−7.565|−3.472|
|Corporate|—|−0.593|
|Group|−67.523|−13.217|

Electronics showed why collapsing revenue need not mean lost contribution. Customer recovery of spot purchases fell by 14.4 against prior costs of 14.6. The two effects nearly offset at gross profit. European commercial growth of 6.2 included new products. Reduced customer reimbursement relative to development expense weighed on profit. The group overhead share rose from 15.1% to 17.0% even as the reported gross percentage ticked up. The detailed sales explanations in [the calculations](studies.py) leave −0.199 and −0.059 of unallocated movement in Electronics and Control Devices. No residual is silently assigned.

Group sales fell from 975.818 to 908.295, operating profit from 12.836 to −0.381. Reinstating the full 7.404 Control Devices profit drop at unchanged group revenue still leaves 0.383 below the boundary. Replacing 52.9 of sales instead changes the denominator too. At prior margin less half a point h, the required contribution is [h × (908.295 + 52.9) + 0.381] ÷ 52.9 = **15.54%**. Merely breaking even takes 0.72%. The actual contribution and investment to replace programs remain unknown.

## Customer and competitor checks

[PACCAR’s 24/10/2023 release][34_release] preceded Stoneridge’s quarterly filing, though the supplier had already reported earlier weakness. [PACCAR’s 02/11/2023 statement][34_q3] showed nine-month profit up from 2,090.3 to 3,183.5, operating cash up from 1,778.2 to 3,003.3, and inventory up from 2,198.8 at December to 2,622.4. The inventory cash-flow use of 450.0 differs from the balance movement. Currency and scope need separate reconciliation. Cash and securities of 5,906.3 and 1,743.1 and unused credit of 3,510 are group figures. Of 3,980 in lines, 3,000 of commitments also support commercial paper. A financing subsidiary’s 5,500 in medium-term notes is only part of total debt. These facts support investigating future orders separately from a customer delinquency claim. They do not identify the payment of a single Stoneridge invoice.

### Management promises and measurement

[Management record](guidance.csv) compares the unchanged October and November statements against [reported 2024 and comparative results][34_outcome]. No average credibility score is inferred from one forecast date.

| 2024 measure | Forecast range | Actual | Actual less midpoint | Actual less subsequently known 2023 result |
|---|---:|---:|---:|---:|
|US and Canada Class 8 sales, thousands|260–300|268.1|−11.9|−28.9|
|Europe above 16 tonnes, registrations in thousands|260–300|316.1|36.1|−27.2|
|Capital investment|675–725|795.8|95.8|97.5|
|Research and development|470–520|452.9|−42.1|42.0|

The last column is an ex-post flat benchmark unavailable in October. For a contemporaneous flat benchmark, use the 2023 estimated midpoints 305, 320, 662.5 and 415. Its respective absolute errors against 2024 are 36.9, 3.9, 133.3 and 37.9. Forward guidance improved two of four absolute errors. Both demand directions were right. Both spending directions were right. Europeans registered 16,100 more than the forecast cap and capital spending exceeded its cap by 70.8. The 2023 outlook itself already missed European registrations by 13,300 above its range. Distinguish market volumes from management-controlled commitments.

Europe’s heavy market fell 7.92% and DAF share slipped from 15.6% to 14.4%. PACCAR’s all-truck European deliveries fell 28.16%. US/Canada heavy sales fell 9.73%, but share rose from 29.5% to 30.7% and all-truck deliveries fell 2.47%. Registrations, dealer sales and shipments differ. Worldwide deliveries fell from 204,200 to 185,300. The issuer attributed −2,107.6 sales and −1,650 cost to volume. Gross profit lost was 457.6, or **21.71%** of lost revenue, compared with 16.41% original reported truck gross margin. The remaining gross profit changes were price +155.6, cost per truck −557.1, overhead −18.6, warranty, leasing and other −44.8 and currency −34.7. Together they reconcile 4,405.8 to 3,448.6. The observed volume effect includes geography and mix. Do not transfer this fraction to a component supplier.

[Commercial Vehicle Group on 09/11/2023][33_q3] was a useful partial match in truck cab and component demand. Its quarterly operating margin rose 1.25 points as cheaper purchased inputs helped. The other classification peers, Standard Motor and Superior, moved +0.19 and −25.06 points. Their different product lines complicate inference. [CVG later][33_outcome] lost 65.8 in Vehicle Solutions revenue and 20.1 gross profit amid lower orders, program exits, restructuring and freight. Its comparable group profit dropped from 39.873 to −0.758. Both prior rules caught CVG and missed Stoneridge. CVG’s comparative recast excludes it from the September analysis. The matched example challenges sector averaging but does not validate replacing the original peers.

## TSS · a financing question inside a false alarm

### What changed by 12/12/2021

[TSS’s 15/11/2021 filing][11_q3] describes integration, facilities and procurement activities. The 77.91% quarterly sales fall, from 20.763 to 4.587, included about 15.2 less procurement and resale, about 1.1 lower integration and 0.1 more facilities activity. Resale accounts for approximately 94% of the decline. Gross profit declined from 2.773 to 1.921 and operating income from 0.966 to 0.228. Mechanical gross and operating margins rose 28.52 and 0.32 points. Valuing a dollar of equipment resale like a dollar of integration would vastly overstate lost economics. Whether valuable integration work will return needs independent unit orders.

One US-based equipment manufacturer supplied 96% of quarterly revenue and 91% of trade receivables. The identity is unconfirmed in these disclosures. Assigning a familiar computer maker would expose this analysis to a false customer match. Standard integration and resale terms extending 30–60 days leave real timing risk. A large concentration can affect both demand and collections without proving delinquency.

**Receivables.** Earlier balances of 0.922 less allowance of 0.007 became 1.087 less 0.007. The 0.165 increase agrees with operating cash use. The increase alone cannot reveal lapsed terms. Reconcile beginning gross receivables plus billings less direct receipts, transferred principal, credits and write-offs, with other movements separately identified, to closing gross. Reconcile allowances in parallel. If an outside institution purchases receivables without recourse, its payment generates cash and removes the claim while the debtor still owes that institution. Count neither the later debtor payment nor the derecognition a second time. In this case invoice cohorts, default exclusions, insurance, actual payment dates and disputed bills remain unknown.

| Transfer period | Gross transferred | Fee | Fee as % transferred |
|---|---:|---:|---:|
|Q3 2020|23.6|0.035|0.148|
|Q3 2021|9.3|0.043|0.462|
|Nine months 2020|42.3|0.069|0.163|
|Nine months 2021|22.2|0.100|0.450|
|FY 2021, later|37.3|0.177|0.475|
|FY 2022, later|87.8|0.810|0.923|

The fees are shown per dollar transferred without annualization. Duration varies. Gross billings can exceed recognized sales in agent arrangements. Nine-month operating cash of −6.477 followed earlier customer prepayments and more than 10 of supplier payments during the first quarter. Reported equipment purchases of 0.060 are available in the statement even where a generic tag is unavailable. Supplier financing can make both opening cash and subsequent burn misleading.

### Funding at risk

The September cash balance of 11.987 coexisted with 9.232 payable to suppliers inside 10.581 of payables and accruals. Management’s rounded 9.3 for resale work, 4.9 inventory and deferred cost and 3.1 deferred revenue describe overlapping activities. They are not additional independent uses or guaranteed inflows.

The secured credit line was capped at the lesser of 1.5 or 80% of eligible receivables. Some program balances were excluded. Actual reported September eligibility was 0.077 with nothing drawn. At a 3.22% borrowing rate, a 0.25% unused fee, a 1.5 minimum liquidity provision, maximum 3 times senior leverage, minimum 1.5 times fixed-charge coverage and 31/12/2021 maturity, its headline amount overstates available financing. Related-party MHW debt carried a separate claim on assets. Principal 1.595 plus 0.449 accrued in kind less 0.033 discount equals book debt 2.011. Book discount does not relieve cash principal. Six percent cash and six percent in-kind interest ran to 19/07/2022.

[Eight quarterly sensitivities](funding.csv) start on 30/09/2021 with no fresh borrowings, net ongoing activity held flat and opening payables settled in Q4. The narrow receipt case assumes the opening net balance is realized once. The stress case takes no incoming payment. Cash interest is accrued on principal using actual elapsed days divided by 365, plus the same amount accrued into the final debt settlement. The line charge assumes the full unused fee until December. A second set also applies interest to accrued in-kind balances, updated at quarter boundaries. Actual compounding conventions and payment dates could differ.

| Q4 settlement | Q4 receipt | 31/12/2021 | 31/03/2022 | 30/06/2022 | 19/07/2022 after maturity |
|---:|---:|---:|---:|---:|---:|
|9.232|0|2.730|2.706|2.682|0.557|
|9.232|1.080|3.810|3.786|3.762|1.637|
|10.581|0|1.381|1.357|1.333|−0.792|
|10.581|1.080|2.461|2.437|2.413|0.288|

The stressed full settlement first crosses a cash-only proxy for the liquidity requirement in December. Even adding September eligibility leaves less than 1.5. Real covenant-defined liquidity, within-quarter ordering, cash accessibility, discretionary investment and supplier extensions are unknown. Under this stress the first modeled cash shortfall is July and becomes 0.839 when interest also accrues on accumulated in-kind amounts. It is not evidence of a historical default.

### What investors learned later

On [30/03/2022][11_base], TSS disclosed no December borrowing eligibility because operating losses had caused covenant noncompliance. [16/05/2022][11_next] showed customers paying ahead of vendors again, with payables and accruals up 4.0. [FY 2022][11_outcome] recorded sales of 30.637 against 27.410 and operating income of 0.914 against −0.831. Reported gross margin improved from 23% to 29%, while the issuer’s ex-resale comparison went from 44% to 37%. Funding fees rose 0.633, equivalent to 69.26% of 2022 operating profit in size, classified as interest. Do not subtract them again from reported earnings. A large supplier timing reversal returned after year-end. Whether individual invoices were collected is still unknown.

MHW principal and interest were paid on 01/07/2022. The annual financing description reports 2.045 repaid. The warrant holders then received 1,883,326 shares on 19/07/2022 for about 0.367. The sequence rules out attributing the earlier repayment to those later proceeds. The company survived, the share count changed and a correct decision to ignore the annual-margin warning would still have required a financing review.

## Primoris · how much work was protected?

The [08/11/2023 report][24_q3] described utility and energy projects. At 30/09/2023 fixed backlog reconciled as 3,575.0 + 3,647.2 − 2,594.6 = 4,627.6. Including estimated master service agreement work of 2,059.3 produced total backlog of 6,686.9 against 5,472.3 one year earlier. Framework customers could order different amounts. The company expected to recognize about 69% within four quarters, implying 4,613.961 overall, including about 100% of utility work and 56% of energy work. Cancellation cost reimbursement is distinct from a right to full price. Projects can stall for customer or regulatory reasons. Acceptance and collection can lag production.

Unapproved changes of 181.4 were in transaction prices and 164.6 had already been recognized cumulatively. They cannot all be counted as future sales. Accrued losses of 5.417 are an existing liability estimate. Without award identifiers, minimum quantities, customer financing, curtailment terms, penalties, remaining cost, contractual repricing, warranty and remittance dates, protected revenue and profit are unknown. In a sensitivity with no offsetting cost relief, reversing 10%, 25%, 50% or 100% of the recognized balance against the nine months alone reduces the 4.244% reported operating margin to 3.867%, 3.296%, 2.330% or 0.338%. The reversal reduces both numerator and denominator. These hypothetical cumulative corrections cannot measure disputed claims originating in the period.

**Following four quarters.** Use [2023 annual][24_base] minus original nine months plus [2024 nine months][24_follow]. Framework revenue of 2,099.297 − 1,577.291 + 1,673.451 = 2,195.457 was 136.157 or 6.61% above the relevant category estimate. The reprinted Q3 amount changed from 584.026 to 583.785 while the nine-month total matched. All revenue of 5,715.309 − 4,199.760 + 4,625.508 = 6,141.057 includes new work. This total cannot reveal the conversion rate on original projects. Unapproved amounts recognized rose to 207.9 of 223.9 by September 2024 and [206.1 of 220.8 by December][24_outcome]. That stock could contain different work. Annual operating margin ultimately rose 0.558 points. The false alarm and the unresolved contract risks can both be genuine.

## Kronos · a genuine rebound failed

### Initial conditions and economic break-even

[06/11/2024 disclosure][35_q3] described a titanium dioxide pigment business with pressure from price, feedstock, utilities and fixed conversion costs. Third-quarter sales volume rose 21%, selling prices fell 1% and operating profit rose from −25.3 to 38.9. Lower production costs contributed about 24 and the prior quarter a year earlier included 20 of unabsorbed costs. Practical utilization rose from 73% to 92%. Output rose from 102,000 to 141,000 tonnes, including roughly 13,000 incremental tonnes following the remaining Louisiana joint venture acquisition. Sales reached 130,000 tonnes. The company also said demand remained below historical norms and had moderated since the first half. Days in inventory of 60 against 65 in December were affected by costs. Production less sales is a physical reconciliation prompt. Purchased material, yield and changes in ownership can prevent it from equaling the change in finished goods.

The price reduction per tonne that exhausts quarterly operating income, if applied to exactly 130,000 tonnes with no volume, currency or cost change, is 38.9m ÷ 130,000 = **$299.23**. Across all reported sales the corresponding shock is 8.03%. Dividing total group revenue by tonnes cannot establish the pigment selling price. No measured variable cost split or precise fixed-cost floor is available here.

The [scenario identity](design.md) distinguishes the sales exposure E, its contribution fraction c and the susceptible variable input bill I. At price reduction p, unit loss q and inflation i, contribution lost equals E[p(1−q)+cq] + I(1−q)i. Fixed costs are unchanged, variable quantities scale with units and simultaneous price and volume loss is counted once. The following deliberately hypothetical whole-sales stresses use E = 484.7 and I = 150, with a 4% price loss, 10% volume loss and 5% input shock. The starting 38.9 profit implies fixed expense cE − 38.9. Input inflation alone would require 25.93% on this assumed bill to exhaust profit. No evidence supports selecting any row as the true cost mix.

| Assumed c | Implied fixed expense | Volume loss to zero | Sales at volume break-even | Combined stressed sales | Combined operating income |
|---:|---:|---:|---:|---:|---:|
|20%|58.04|40.13%|290.200|418.781|5.007|
|30%|106.51|26.75%|355.033|418.781|0.160|
|40%|154.98|20.06%|387.450|418.781|−4.687|

In reality, output and sales diverged, fees and storage costs changed, earlier production moved through inventory, and material prices fell. A stationary contribution fraction cannot reconcile all of those changes. Reject substituting the 21% reported gross margin.

### What waiting bought

| First quarterly evidence used | Units sold, thousand tonnes | Produced, thousand tonnes | Utilization | Operating profit |
|---|---:|---:|---:|---:|
|[07/05/2025][35_next] Q1|136|143|93%|38.4|
|[06/08/2025][35_q2] Q2|132|125|81%|7.4|
|[06/11/2025][35_q3b] Q3|126|126|80%|−19.2|
|[09/03/2026][35_outcome] Q4 by subtraction|118|86|55%|−63.1|

[Quarterly bridge](kronos.csv). A genuine first-quarter improvement in units, pricing, gross profit and operating profit accompanied a lower unit cost. It did not establish customer replenishment through the next shock. By the second quarter the firm described customers hesitating to build stocks, reduced operating rates and higher costs flowing from earlier production. Idle costs were about 20 in Q2, 27 in Q3 and 54 in Q4. Q4 sales were **higher** than the prior 110,000 tonnes while production was far below the previous 136,000. Annual inventory days fell from 82 to 57. The firm attributed much of that decline to inventory reductions to preserve cash. Q4 amounts are approximate differences of rounded published values.

The [annual report][35_outcome] identifies competing suppliers Chemours, Tronox and LB Group and notes competitor capacity exits. New market share can coexist with declining selling prices. Management placed the four largest producers at 42% of worldwide capacity. This is later evidence. The actual quarterly and annual utilization figures should be retained as published. A single fixed plant capacity cannot be inferred by averaging quarterly utilization percentages, particularly around the Louisiana acquisition and Canadian closure.

Full-year volume sold rose from 504,000 to 512,000 tonnes while production fell from 535,000 to 480,000. Pricing removed roughly 75 from sales. Higher sales volume added about 38 and foreign exchange about 24. Combined, those explain −13 of −27.7, leaving −14.7 of other effects including possible mix. Unabsorbed cost rose from 12 to 111. The 99 increment mattered more than the reported revenue decline. Removing only the increment from the 36.5 operating loss yields 62.5 profit, still 49.299 short of the annual threshold. Removing each year’s own disclosed idle cost gives the separate two-column sensitivity above. At unchanged 2025 volumes and costs a price increment of $71.29 per tonne would reach arithmetic zero. Timing, customer acceptance and capital required for durable restoration remain unknown.

### Cash and shareholder claims

The Q3 2024 filing already showed the quarterly dividend cut from $0.19 to $0.05, 156.8 net spent on Louisiana, a $53.7 subordinated loan from Contran and $25 drawn on a revolver. The secured euro coupon after the exchange and additional issuance was €351.174m × 9.50% + €75m × 3.75% = €36.174m annualized, versus €15m on €400m previously. Face amounts differ. The transaction extended much of the maturity to 2029. The [subsequent refinancing][35_outcome] of the last €75m at 9.50% implies an extra €4.313m each full year. Do not mix euro coupons with USD accounting flows, or subtract paid interest twice. Covenant compliance does not automatically free subsidiary cash for the parent.

Reported cash from operations fell 72.5 → 2.5 despite a 119.7 favorable relative shift in working capital use. Purchases of property and equipment rose 29.5 → 42.9, including 26 of 2025 environmental spending. Residual cash after all equipment spending was 43.0 → −40.4. Subtracting distributions gives −12.2 → −63.4 before acquisitions and financing. These are coverage checks. Exact maintenance reinvestment, incremental acquisition return and sustainable owner earnings cannot be read off the residual. Existing shareholders faced lower dividends and higher fixed claims even if the enterprise could refinance.

## Disagreements within the same broad sector

**Plastics.** At [Myers on 01/11/2023][17_q3] quarterly sales fell 228.065 → 197.798 with roughly 24.9 adverse volume and mix, 5.1 weaker pricing and 0.3 adverse currency. The quarterly margin nevertheless improved 0.73 points. [FY 2024][17_outcome] reported 836.281 against 813.067, including 102.7 from the Signature acquisition, −60.2 volumes, −18.9 pricing and −0.4 currency. The rounded residual is 0.014. Operating profit fell 72.405 → 44.480. Restoring even the 22 goodwill charge leaves 3.811 below the event boundary. Pressure found this decline. Apparent consolidated growth from a purchase would have disguised it.

[Avient on 02/11/2023][23_q3] reported customer inventory reductions despite positive acquisition and currency effects. Its product mix and raw-material spread need different investigation from storage products and distribution. [FY 2024][23_outcome] reported 3,142.8 → 3,240.4 sales and 196.8 → 329.3 operating profit. Demand improved and cheaper inputs helped. Subtracting favorable changes in remediation expense 34.6, insurance recoveries 33.0 and lower restructuring charges of 12.9 and 9.0 leaves 239.8, still 53.09 above the boundary. This sensitivity holds all other changes fixed and proves neither an enduring spread nor clean owner earnings.

**Regulated utilities.** [Tampa 2023][18_q3] transferred gas operations from 01/01/2023. Quarterly sales of 912 included 160 of gas and 752 of electricity. The following 795 came from electricity, a 43 increase by printed figures versus 42 in the narrative. The apparent 117 decline cannot proxy physical demand. [The following September][28_q3] included 34 lower storm recovery with matching expenses inside a 71 sales decline. [Unitil in 2023][19_q3] reported electric volume down 4.9% and adjusted electric gross profit up 0.8. [FY 2024][19_outcome] electric gross profit under accounting rules fell 0.1 as 3.2 of tariff and customer gains met 3.3 of higher depreciation. Gas gross profit rose 6.0. Neither company met the deterioration test in these cases. In contrast [Old Dominion Electric Cooperative][20_q3] targets net margin linked to 20% of interest expense and board equity provisions. [Its 2024 report][20_outcome] showed profit from operations falling 65.097 → 44.871 on higher revenue. Lower interest helped explain a 6.2% decline in net margin dollars. Operating margin fell 1.98 points. Regulated recovery of specific expenses does not guarantee a stable operating ratio. This cooperative is not an ordinary listed common stock opportunity.

Two [supplemental product disagreements](extra.csv), generated by `python3 -B extra.py`, sit outside the 465 original investigations. [Evertec in 2021](https://www.sec.gov/Archives/edgar/data/1559865/000155986521000054/evtc-20210930.htm) attributed transaction growth partly to stimulus and partly to mobile adoption. [Tampa in 2022](https://www.sec.gov/Archives/edgar/data/96271/000095017022024587/ck0000096271-20220930.htm) attributed 43 of 119 higher electricity revenue to fuel recovery and 20 to early asset retirement recovery. Mechanisms differ even for identical directions of sales change.

## How to use these diagnoses

1. **Demand and durability.** At a fresh decision, record each supported and competing cause separately. State affected products, comparable units, customer releases, geography, costs that will remain, and the first dated disclosure capable of refuting the interpretation. Weather, strikes and delivery timing can be checked at the next shipment or publication. Expiring programs require a replacement award, launch economics and realized orders. An absence of information cannot establish a temporary problem.
2. **Collections and protected income.** Ask for the same invoice cohort and original order cohort. A lower balance after factoring, better total framework sales, inventory liquidation or utilization after forced cuts is insufficient. Require evidence on pricing net of pass-through, repeat volume, working capital and cash after necessary investment. A new loan or disposal can protect the company while harming outside owners.
3. **Maintain the warning and date the reassessment.** An improved quarter, healthy customer, protected tariff or favorable adjustment alone cannot cancel the initial observation. The earlier Kronos, Cinesystem, M. Dias Branco, RNI and Tecnisa counterexamples remain adverse evidence. No case-specific adjustment here changes the grades. Any later confirmation has its own information clock.
4. **Independent studies.** Preselect a new issuer and peer panel using product, program, geography and pre-existing capacity. Before opening outcomes, freeze how to reconcile volume sold against production and the share of operating profit in exposed segments. Include healthy, failed and acquired comparators. Record missing exposures and correlated parents explicitly. Evaluate each addition alone on the same eligible rows, including investigations saved, exact serious events lost, lead time and both reliability gates. Only then investigate combinations. None of the disclosure-based distinctions above has demonstrated independent incremental predictive value.

[10_annual]: https://www.sec.gov/Archives/edgar/data/1099160/000119312521048932/d48230d10k.htm
[10_base]: https://www.sec.gov/Archives/edgar/data/1099160/000119312522050000/d291732d10k.htm
[10_next]: https://www.sec.gov/Archives/edgar/data/1099160/000119312522144976/d333846d10q.htm
[10_outcome]: https://www.sec.gov/Archives/edgar/data/1099160/000119312523080428/d333750d10k.htm
[10_q2]: https://www.sec.gov/Archives/edgar/data/1099160/000119312522220686/d341117d10q.htm
[10_q3]: https://www.sec.gov/Archives/edgar/data/1099160/000119312521321590/d164391d10q.htm
[11_base]: https://www.sec.gov/Archives/edgar/data/1320760/000143774922007676/tssi20211231_10k.htm
[11_next]: https://www.sec.gov/Archives/edgar/data/1320760/000143774922012634/tssi20220331_10q.htm
[11_outcome]: https://www.sec.gov/Archives/edgar/data/1320760/000143774923008857/tssi20221231_10k.htm
[11_q3]: https://www.sec.gov/Archives/edgar/data/1320760/000143774921026742/tssi20210930_10q.htm
[17_outcome]: https://www.sec.gov/Archives/edgar/data/69488/000095017025034598/mye-20241231.htm
[17_q3]: https://www.sec.gov/Archives/edgar/data/69488/000095017023057417/mye-20230930.htm
[18_q3]: https://www.sec.gov/Archives/edgar/data/96271/000095017023062262/ck0000096271-20230930.htm
[19_outcome]: https://www.sec.gov/Archives/edgar/data/755001/000095017025017154/utl-20241231.htm
[19_q3]: https://www.sec.gov/Archives/edgar/data/755001/000095017023059748/utl-20230930.htm
[20_outcome]: https://www.sec.gov/Archives/edgar/data/885568/000095017025040959/ck0000885568-20241231.htm
[20_q3]: https://www.sec.gov/Archives/edgar/data/885568/000095017023059939/ck0000885568-20230930.htm
[21_annual]: https://www.sec.gov/Archives/edgar/data/1043337/000104333723000013/sri-20221231.htm
[21_base]: https://www.sec.gov/Archives/edgar/data/1043337/000104333724000007/sri-20231231.htm
[21_next]: https://www.sec.gov/Archives/edgar/data/1043337/000104333724000089/sri-20240331.htm
[21_outcome]: https://www.sec.gov/Archives/edgar/data/1043337/000104333725000012/sri-20241231.htm
[21_q2]: https://www.sec.gov/Archives/edgar/data/1043337/000104333724000106/sri-20240630.htm
[21_q3]: https://www.sec.gov/Archives/edgar/data/1043337/000104333723000056/sri-20230930.htm
[21_refi]: https://www.sec.gov/Archives/edgar/data/1043337/000104333723000061/sri-20231102.htm
[23_outcome]: https://www.sec.gov/Archives/edgar/data/1122976/000112297625000008/avnt-20241231.htm
[23_q3]: https://www.sec.gov/Archives/edgar/data/1122976/000112297623000056/avnt-20230930.htm
[24_base]: https://www.sec.gov/Archives/edgar/data/1361538/000155837024001719/prim-20231231x10k.htm
[24_follow]: https://www.sec.gov/Archives/edgar/data/1361538/000155837024014294/prim-20240930x10q.htm
[24_outcome]: https://www.sec.gov/Archives/edgar/data/1361538/000155837025001397/prim-20241231x10k.htm
[24_q3]: https://www.sec.gov/Archives/edgar/data/1361538/000155837023018043/prim-20230930x10q.htm
[28_q3]: https://www.sec.gov/Archives/edgar/data/96271/000095017024124278/ck0000096271-20240930.htm
[33_outcome]: https://www.sec.gov/Archives/edgar/data/1290900/000162828025012913/cvgi-20241231.htm
[33_q3]: https://www.sec.gov/Archives/edgar/data/1290900/000162828023038031/cvgi-20230930.htm
[34_outcome]: https://www.sec.gov/Archives/edgar/data/75362/000095017025023145/pcar-20241231.htm
[34_q3]: https://www.sec.gov/Archives/edgar/data/75362/000095017023058179/pcar-20230930.htm
[34_release]: https://www.sec.gov/Archives/edgar/data/75362/000095017023054708/pcar-ex99_1.htm
[35_next]: https://www.sec.gov/Archives/edgar/data/1257640/000155837025006743/kro-20250331x10q.htm
[35_outcome]: https://www.sec.gov/Archives/edgar/data/1257640/000110465926025219/kro-20251231x10k.htm
[35_q2]: https://www.sec.gov/Archives/edgar/data/1257640/000155837025010527/kro-20250630x10q.htm
[35_q3]: https://www.sec.gov/Archives/edgar/data/1257640/000155837024014630/kro-20240930x10q.htm
[35_q3b]: https://www.sec.gov/Archives/edgar/data/1257640/000110465925107746/kro-20250930x10q.htm
[36_late]: https://www.sec.gov/Archives/edgar/data/913277/000110465923026079/clar-20221231x10k.htm
[37_late]: https://www.sec.gov/Archives/edgar/data/1136893/000113689323000028/fis-20221231.htm
[38_late]: https://www.sec.gov/Archives/edgar/data/789933/000078993324000016/nacco-20231231.htm
[39_late]: https://www.sec.gov/Archives/edgar/data/1446847/000155837024001275/irwd-20231231x10k.htm
[40_late]: https://www.sec.gov/Archives/edgar/data/1111928/000111192825000023/ipgp-20241231.htm
[41_late]: https://www.sec.gov/Archives/edgar/data/1254699/000125469925000014/qvc-20241231.htm
[41_parent]: https://www.sec.gov/Archives/edgar/data/1254699/000125469924000004/qvc-20231231.htm
[42_late]: https://www.sec.gov/Archives/edgar/data/1280058/000128005825000010/blkb-20241231.htm
[43_late]: https://www.sec.gov/Archives/edgar/data/1355096/000155837025001837/qvcga-20241231x10k.htm
[43_parent]: https://www.sec.gov/Archives/edgar/data/1355096/000155837024002032/qrtea-20231231x10k.htm
[44_late]: https://www.sec.gov/Archives/edgar/data/1442236/000095017025037891/qrhc-20241231.htm
[45_late]: https://www.sec.gov/Archives/edgar/data/1514991/000151499125000009/amcx-20241231.htm
[47_late]: https://www.sec.gov/Archives/edgar/data/1262823/000126282326000016/wlk-20251231.htm
[48_late]: https://www.sec.gov/Archives/edgar/data/1722482/000162828026007118/avtr-20251231.htm
