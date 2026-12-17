# Three accounting checks after grading

12/12/2026 · USD millions unless stated · These checks explain financial meaning and possible bias. They leave the original predictions, grades and decision unchanged.

## How one operating business generated two reversals

The [Restaurant Brands International Inc. 2024 report](https://www.sec.gov/Archives/edgar/data/1618756/000161875625000087/qsr-20241231.htm) describes the corporation as the sole general partner controlling and consolidating the partnership. The [partnership report](https://www.sec.gov/Archives/edgar/data/1618755/000161875525000010/qsr-20241231.htm) confirms the relationship. Both filed on 21/02/2025. At 31/12/2024 each showed 8,406 of consolidated revenue, 1,445 of consolidated net income, 1,503 of operating cash and 201 of capital spending. Earnings available to common holders differed at 1,021 and 1,442. The score used the shared consolidated result. Counting CIKs separately double counts operating performance even though the claims on earnings differ.

On 30/06/2025 each company selected the other first under both rules. Bloomin’ Brands and Dave & Buster’s completed the size group. Wingstop and Nathan’s Famous completed the margin group. The [fiscal periods and amounts](restaurant-inputs.csv) show why matching on profitability can sacrifice scale. Wingstop and Nathan’s reported 625.807 and 148.182 in sales, versus 8,406 for the target.

| Input | Target | Size median | Margin median | Size points | Margin points |
|---|---:|---:|---:|---:|---:|
| Sales growth | 19.71% | −3.29% | 19.71% | 12 | 6 |
| Earnings growth | −15.89% | −54.06% | 22.48% | 10 | 0 |
| Net margin | 17.19% | 2.73% | 17.19% | 8.6 | 5 |
| Four other contributions combined | | | | 8.4 | 3.3 |
| Total out of 45 | | | | 39 | 14.3 |

The [seven contributions](restaurant-points.csv) give 86.7 positive versus 31.8 negative on the 100-point scale. Earnings growth alone moves 22.2 points on this scale. Comparing falling earnings with a still steeper decline explains the original maximum credit. Both companies occupy a peer slot with an exact match to the target, making a neutral contribution on two large components under margin selection.

The [corporation](https://www.sec.gov/Archives/edgar/data/1618756/000161875626000017/qsr-20251231.htm) and [partnership](https://www.sec.gov/Archives/edgar/data/1618755/000161875526000009/qsr-20251231.htm) each reported sales of 9,434 and earnings of 1,075 for 31/12/2025 on 20/02/2026. Common earnings differed again at 776 and 1,074. The last size peer filed on 31/03/2026. Sales growth was 100 × (9,434 / 8,406 − 1) = 12.2294%. Net margin was 100 × 1,075 / 9,434 = 11.3950%. Against the original peer medians of 0.1398% and 0.2082%, both relative gaps clear the positive thresholds. So the positive grade can coexist with falling absolute profitability. The same shock produced two negative-to-positive reversals.

In the [post hoc exclusions](../robustness.csv), removing every final group with either entity selected by either rule leaves 135 hits for each out of 330. Removing all groups with either in the eligible pool leaves 132 size hits and 131 margin hits out of 321. Always neutral has 160 and 155 hits respectively. The specific five-hit loss is sensitive to this dependence. The evidence still fails to establish a gain. A future panel should identify controlled groups at the forecast date using the consolidating entity, ownership disclosures and reconciled statements. Identical reported amounts are a warning that warrants verification. They cannot establish control by themselves.

## Why other income is unsafe as a sales fallback

These are all three [final legacy calls with unsupported sales](unsupported.csv). Each original filing contained a two-year customer-revenue series including assessed tax matching the consolidated statement. The protocol uses that tag only to detect conflicting amounts. I used the verified series in memory for these examples, first holding the legacy peers fixed and then reselecting by sales. Only AMETEK’s membership changed. No additional calls or grades entered the study.

| Report | Current / previous sales | Legacy amounts | What was substituted |
|---|---:|---:|---|
| [AMETEK, 18/02/2021](https://www.sec.gov/Archives/edgar/data/1037868/000103786821000007/ame-20201231.htm) | 4,540.029 / 5,158.557 | 2.7 / 4.6 | Investment and interest income in Note 16. The resulting 32,312.56% margin compares with 19.22% on sales. |
| [Johnson Outdoors, 11/12/2020](https://www.sec.gov/Archives/edgar/data/788329/000114036120028143/jout-20201002.htm) | 594.209 / 562.419 | 1.413 / 2.109 | Interest income. Sales grew 5.65% as reported, including an extra fiscal week. Interest fell 33.00%. |
| [Tucows, 01/03/2022](https://www.sec.gov/Archives/edgar/data/909494/000143774922004915/tcx20211231_10k.htm) | 304.337 / 311.202 | 10.426 / 0.232 | Net interest plus total other income already including that interest. The resulting growth is 4,393.97% versus −2.21% on sales. |

For Tucows, the 20.030 gain on the Ting customer assets less 4.617 of net interest expense and 0.370 of other expense yields 15.043. Deducting interest again yields 10.426. The previous 3.843 less 3.611 yields just 0.232. Using both statement totals instead changes a 44.2 neutral comparison to 14.4 negative even with identical peers. This is a documented source error. It establishes a need for fail-closed normalization and manual review of broader sales tags, without measuring how many other issuers would pass such a review.

## Debt and cash boundaries

Of 449 final forecasts, 235 targets reported both total long-term debt and a current/noncurrent pair. The sum differed from the total in 53. Substituting the pair wherever both paths existed, including among peers, changed [19 size scores and 18 margin scores](debt-sensitivity.csv). No direction changed in either phase. That limited threshold sensitivity does not resolve differences in debt definitions. The debt weight is 2 out of 45. Debt to revenue also says little about due dates or refinancing cost.

[Separate filing examples](filings.md) reconcile short-term and noncurrent classification, fees and nuclear fuel purchases. Free cash flow here is operating cash less the absolute value of the selected capital outlay. It can omit other recurring investment, and it is measured before mandatory financing uses. Coverage of a reported current long-term debt balance by this proxy cannot establish the ability to pay all obligations.
