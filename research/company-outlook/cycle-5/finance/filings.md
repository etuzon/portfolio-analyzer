# What the original annual filings reveal

12/12/2026 · Independent financial review after grading · USD millions unless specified

**The same operating business could still appear on both sides of a comparison.** Two groups survived in the final period. The cash filter also turned a correct positive prediction into a neutral one at a company investing in new facilities. Neither finding changes the sealed forecasts. [36 SEC documents and retrieval hashes](filings-sources.csv) · [Calculations](filings.py)

## How two registrations can count the same sales twice

The protocol excluded firms with identical year end, sales, net income and operating cash. The [predeclared secondary check](diagnostic.md) relaxed the net income condition. Exact sales and operating cash coincidences appeared in 47 early and 10 final baseline rows. The protocol had already quarantined 33 and 6 respectively. Of the remainder, 4 early and 2 final rows became forecasts. In the final phase, the two rows were Clearway companies.

- [Clearway Energy, Inc.](https://www.sec.gov/Archives/edgar/data/1567683/000156768322000006/cwen-20211231.htm) controlled and consolidated [Clearway Energy LLC](https://www.sec.gov/Archives/edgar/data/1637757/000163775722000004/cwen-20211231.htm). Each reported 1,286 sales, 701 operating cash and 151 capital spending for 2021. Each selected the other first in 2022. At the corporation, a net loss of 75 less a loss of 126 allocated to outside holders leaves **51 attributable to the company**. The LLC reported a loss of 63 and allocated a loss of 173 to outside holders, leaving **110 attributable to the LLC**. The selected income numerators were positive while both consolidated totals were losses.
- [Revlon](https://www.sec.gov/Archives/edgar/data/887921/000119312513055685/d439691d10k.htm) conducted its operations through [Revlon Consumer Products](https://www.sec.gov/Archives/edgar/data/890547/000119312513055716/d439791d10k.htm). For 2012 both reported 1,426.1 sales and 104.1 operating cash. Earnings were 51.1 versus 71.2. Avon's only two peers were both registrations of this business. By 2020 their [reported](https://www.sec.gov/Archives/edgar/data/887921/000088792121000003/rev-20201231.htm) [figures](https://www.sec.gov/Archives/edgar/data/890547/000089054721000003/rcpc-20201231.htm) matched on all three amounts and the protocol excluded both.

**Broader post hoc check.** Among actual targets and peers, a match on just fiscal end and sales found eight early and two final pairs. We checked ownership in the reports. [Cinemark USA](https://www.sec.gov/Archives/edgar/data/885975/000156459021010404/ck885975-10k_20201231.htm) was wholly owned by [Cinemark Holdings](https://www.sec.gov/Archives/edgar/data/1385280/000156459021009190/cnk-10k_20201231.htm). Both reported 686.310 sales for 2020, with operating cash of −334.903 and −330.098. Additional early pairs had shared operations through [National CineMedia](https://www.sec.gov/Archives/edgar/data/1527190/000119312512124601/d282214d10k.htm), [Park-Ohio](https://www.sec.gov/Archives/edgar/data/1068148/000119312513128676/d440963d10k.htm) and [Red Rock Resorts and Station Casinos](https://www.sec.gov/Archives/edgar/data/1653653/000165365317000004/redrockresorts10-kx12x31x2.htm). The [register](affiliates.csv) links each pair, fiscal date, filing and amount. Equal sales alone would be insufficient to establish control. Unequal sales can also occur within one group.

| Final sensitivity, exact matches | Graded | Cash filter | v6 | Repetition | Neutral |
|---|---:|---:|---:|---:|---:|
| Original | 297 | 116 | 123 | 115 | 139 |
| Omit either 2022 Clearway entity that year | 290 | 115 | 122 | 113 | 134 |
| Omit a comparison containing both members of a confirmed pair that year | 289 | 116 | 123 | 114 | 132 |
| Omit either member in each identified year | 287 | 115 | 122 | 113 | 131 |
| Omit any identified member in all years | 275 | 108 | 116 | 107 | 124 |

Each row starts with the original sample and removes affected comparisons without replacing peers. Results are [also reported for the early sample](affiliates-impact.csv). None of these exclusions makes the filter outperform v6 in the final period. Future reference groups should check control and the scope of profit before using a second registrant as a peer.

## How capital spending changed the Life Time prediction

I checked all six original statements for this comparison. The forecast date was 30/06/2025. All reports end on 31 December. Amounts in the table are from the 2024 reports. The [input table](filings-inputs.csv) also gives 2023 comparative sales and 2025 results.

| Original 2024 filing | Sales | Income used | Operating cash | Capital spending | Debt | Cash after spending / sales |
|---|---:|---:|---:|---:|---:|---:|
| [Life Time](https://www.sec.gov/Archives/edgar/data/1869198/000186919825000009/lth-20241231.htm) | 2,620.995 | 156.240 | 575.117 | 524.535 | 1,535.741 | 1.93% |
| [Planet Fitness](https://www.sec.gov/Archives/edgar/data/1637207/000163720725000016/plnt-20241231.htm) | 1,181.654 | 172.042 | 343.873 | 155.061 | 2,170.529 | 15.98% |
| [Aureus Greenway](https://www.sec.gov/Archives/edgar/data/2009312/000164117225001168/form10-k.htm) | 3.298361 | −0.183700 | 0.089676 | 0.126679 | 0.192378 | −1.12% |

Life Time's sales growth of 18.24% led the two-peer median by 16.70 points. Net margin led by 1.47 points. Both repetition and the 77.8 v6 score predicted positive. Operating cash margin led by 6.03 points. After capital spending the lead became a **5.50-point deficit**, so the candidate forecast neutral.

Life Time described new centers under construction. Cash from operations less capital spending net of construction reimbursements was 575.117 − 524.535 = **50.582**. The company reported free cash flow of **273.580** by also including 207.421 of sale-leaseback proceeds and 15.577 of land sales. Substituting its figure alone changes the gap to +3.01 points and restores the positive call. Proceeds from selling assets can carry future rent obligations or deplete land holdings. They need separate treatment when comparing operating performance.

In [2025 Life Time](https://www.sec.gov/Archives/edgar/data/1869198/000186919826000010/lth-20251231.htm) reported 2,995.255 in sales and 373.671 of income. The verified result was positive. The comparison was unusually sensitive to a very small company. [Planet Fitness](https://www.sec.gov/Archives/edgar/data/1637207/000163720726000011/plnt-20251231.htm) reported 1,324.144 of sales and 219.104 attributable to the parent. [Aureus Greenway](https://www.sec.gov/Archives/edgar/data/2009312/000149315226014320/form10-k.htm), an operator of two golf clubs, lost 3.677030 on sales of 2.964377. Its −124.04% margin lowered the two-peer median to −53.75%. Life Time's margin was 12.48%, below Planet Fitness at 16.55%. Membership in one four-digit industry and nearest sales size still allowed a very different business model and scale. This one retrospective example cannot establish which cash definition is more predictive.

## A missing metric can conceal a disclosed amount

- [SLB, 22/01/2025](https://www.sec.gov/Archives/edgar/data/87347/000095017025007638/slb-20241231.htm) had 36,289 of 2024 revenue and 11,023 noncurrent debt. A combined 1,051 line includes short-term borrowings and the current portion of long-term debt. The supported tags lacked both a direct total and a separate current amount. The debt metric alone was missing. Treating the entire combined line as current maturities would require verification.
- [TreeHouse Foods, 14/02/2025](https://www.sec.gov/Archives/edgar/data/1320695/000132069525000007/ths-20241231.htm) reported cash flow from continuing operations of 265.8 less 139.7 capital spending, or 126.1 on sales of 3,354. The inline fact uses `PaymentsToAcquireOtherProductiveAssets`, outside the two supported concepts. Only the cash metric was missing. Neither case was rescored or added to coverage.

## Debt can cross the v6 boundary

In [GoodRx's 2020 filing](https://www.sec.gov/Archives/edgar/data/1809519/000156459021012614/gdrx-10k_20201231.htm), principal of 681.126 less 14.209 of unamortized issuance costs and discounts equals 666.917, or 7.029 current plus 659.888 long term. A peer, [Playtika](https://www.sec.gov/Archives/edgar/data/1828016/000182801621000014/playtika-20201231.htm), reports 2,209.8 after deducting current maturities of 104.6. The direct tag equals the noncurrent amount, so the pair totals 2,314.4. Switching just GoodRx or just Playtika to the pair moves GoodRx's score from 34.7 to 34.9. Substituting all available pairs moves it to **35.1** and changes negative to neutral. The cash filter has no debt component.

Six early filings used in the comparisons had a negative current debt fact. Four had otherwise complete pairs, and two lacked the noncurrent counterpart. In each complete pair the filing shows the current amount as a deduction from total debt. At [Computer Sciences](https://www.sec.gov/Archives/edgar/data/23082/000002308212000039/csc330201210-k.htm), 2,740 less 1,254 of short-term borrowings and current maturities leaves 1,486. Adding the signed fact to 1,486 would produce only 232. All six had a direct total, including the [four reconciliations](signed-debt.csv). They retain it in both scenarios. No sign adjustment was inserted into the historical data.
