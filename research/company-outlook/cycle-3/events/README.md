# Guidance, announcements and news

12/12/2026 · [Study plan](protocol.md) · [Forecasts](predictions.csv) · [80 comparisons](cases.csv) · [Results by issuer and year](summary.csv) · [Decision limits](limits.csv)

**Keep guidance out of the annual score.** For five companies, management's midpoint estimated next-quarter sales better on average than three simple forecasts. Its advantage over repeating the latest growth rate fell from 1.56 percentage points of error in the early period to **0.58 points** in the final period. We required one point and improvement at four companies. Only the second condition held.

A correction based on past errors cut the midpoint's final error by **0.71 points**. It cleared the half-point target but worsened results for lululemon, missing the requirement for improvement at every company. The [previous pilot](../../cycle-2/events/README.md) covered two chipmakers during a boom. The wider comparison shows why that result warrants caution.

## What the initial ranges added

Each issuer contributed eight early calls in 2022–23 and eight final calls in 2024–25. All 80 had usable ranges. The table shows **mean absolute percentage error** against the next earnings release. Lower is better. Growth repeats the latest year-over-year sales growth on the same quarter last year, a useful comparison for seasonal businesses.

| Final sample | Last quarter | Year ago | Growth | Midpoint | Corrected | Inside range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Airbnb, travel | 26.25% | 10.10% | 3.24% | 2.08% | 1.15% | 1/8 |
| Accenture, consulting | 4.33% | 5.47% | 2.34% | 1.66% | 1.13% | 5/8 |
| Salesforce, software | 3.10% | 8.36% | 1.13% | 0.58% | 0.56% | 4/8 |
| Jabil, manufacturing | 3.42% | 16.37% | 5.60% | 6.26% | 3.83% | 1/8 |
| lululemon, apparel | 22.03% | 6.98% | 3.11% | 1.95% | 2.28% | 0/8 |
| **Final 40** | **11.83%** | **9.46%** | **3.09%** | **2.50%** | **1.79%** | **11/40** |
| Early 40 | 12.56% | 14.56% | 3.91% | 2.36% | — | 14/40 |

Actual sales finished above 27 final ranges and below two. The midpoint beat repeating growth 21 times. Correction beat the midpoint 28 times and reduced mean signed error from −2.34% to −0.42%. Its benefit measured 0.29 points in 2024 and 1.14 in 2025. Dropping each issuer in turn gave benefits from 0.28 to 0.97 points. Omitting Jabil gave the smallest gain. These checks show sensitivity to the sample. The ranges have no assumed confidence level.

[Sales direction](direction.csv) is year-over-year growth beyond ±1%, with both endpoints flat. Both midpoint and correction matched 38/40, repeating growth 36/40 and repeating last quarter 28/40. Only three outcomes were flat and three declined. The midpoint got every rise and fall right but called two flat quarters down. Its balanced accuracy was 77.78%, macro F1 was 75% and it made no up/down reversals. All declines were Jabil's, following its [sale of Mobility](https://investors.jabil.com/news/news-details/2023/Jabil-Completes-the-Divestiture-of-Mobility-Business/default.aspx). Its [November quarter filing](https://www.sec.gov/Archives/edgar/data/898293/000162828025001058/jbl-20241130.htm) attributes much of one segment's 46% decline to that sale. Without Jabil there were no declines and the midpoint and growth benchmark both matched 30/32. Five selected surviving firms offer little evidence about recessions, non-guiding companies or withdrawals. This test says nothing about share returns or the joint annual revenue and net-margin outcome.

## Past errors and timing

[Aschauer and Preussner's review](https://research.wu.ac.at/en/publications/the-accuracy-and-informativeness-of-management-earnings-forecasts-5/) discusses how management's forecasting record, incentives and uncertainty relate to earnings guidance. We tested whether previous sales errors help here. For [Airbnb on 13/02/2024](https://www.sec.gov/Archives/edgar/data/1559720/000119312524033706/d646462dex991.htm), the median midpoint divided by actual sales across seven earlier settled calls was 0.98114. We excluded the result announced that day. Dividing $2,050 million by the unrounded median gave $2,089 million. [Sales reached $2,142 million](https://www.sec.gov/Archives/edgar/data/1559720/000119312524134183/d813800dex991.htm). Repeating growth gave $2,120 million, closer than either.

The [plan](protocol.md) predates collection. Every release serves as evidence for one quarter and can also announce the following quarter's range. This is a chronological reconstruction. Each forecast uses only the current and earlier releases, the comparable sales printed in the current release, and the original prior-year report already filed. Same-day settlements never enter the past-error correction. The [forecast file and inputs](predictions.sha256) were sealed before calculating comparative results. The forecasts were issued with 33–77 days left in the quarter, a median of 62. Results arrived 65–112 days later. In 41/80 cases the periodic filing followed the release by 1–32 days. The other 39 shared the same date. Five lululemon 8-K covers listed earlier events than the earnings release. Use the earnings date for those results.

## What a later update changes

The 85 original Item 2.02 filings comprised 80 scheduled calls and five terminal releases. There were no extra Item 2.02 updates. A [supplementary check](supplement.md) found updates through other channels. With only 2–20 days left, four numerical revisions lowered paired error from 3.45% to 1.42%. All four moved closer. These selected updates have a timing advantage and add no new outcomes. [Sources](revisions.csv) · [Results](update-results.csv)

* On [09/01/2023](https://www.sec.gov/Archives/edgar/data/1397187/000139718723000002/lulu-20230109xex991.htm), lululemon raised expected quarterly sales by $50 million at the midpoint but changed expected gross margin from a 10–20 basis point increase to a 90–110 basis point decline. [Reuters](https://www.investing.com/news/stock-market-news/lululemon-athletica-raises-fourthquarter-revenue-forecast-2976025) discussed discounting and costs, rounding prior sales guidance. We used the issuer's figures. [Reported gross margin](https://www.sec.gov/Archives/edgar/data/1397187/000139718723000011/lulu-20230129xex991.htm) fell 300 basis points. Adjusted margin fell 70, excluding a material inventory charge. A single positive sales label would have missed the margin risk.
* On [13/01/2025](https://www.sec.gov/Archives/edgar/data/1397187/000139718725000004/lulu-20250113xex991.htm), lululemon raised sales and gross margin together. [Reuters](https://www.investing.com/news/stock-market-news/lululemon-raises-sales-profit-forecasts-following-robust-holiday-demand-3808763) highlighted stronger full-price selling. [Reported gross margin](https://www.sec.gov/Archives/edgar/data/1397187/000139718725000012/lulu-20250202xex991.htm) rose 100 basis points, and an extra week helped reported sales. Both Reuters stories carried same-day updates without a verified timezone. They corroborate the disclosures and supply no additional independent sales forecast. The [12/01/2026 update](https://www.sec.gov/Archives/edgar/data/1397187/000139718726000005/lulu-20260112xex991.htm) indicated the higher end of the old range. We left its revised point blank.
* [Jabil on 28/11/2023](https://investors.jabil.com/news/news-details/2023/Jabil-Updates-Fiscal-2024-Outlook/default.aspx) attributed softer orders to inventory corrections expected to last into the following quarter. It cut the midpoint from $8,700 million to $8,350 million. [Sales reached $8,387 million](https://www.sec.gov/Archives/edgar/data/898293/000119312523294910/d887670dex991.htm). Its new $7,000–7,600 million range for the next quarter also appeared in the December release. We counted that forecast once on the scheduled release date. Subsequent changes in business scope prevent attributing later sales to inventory alone.

## Reproduce

Run from the repository root. The first two commands use only the compact files here. They verify the frozen inputs, replay all 80 calls and check the results separately using decimal arithmetic. The third also verifies the locally archived public [SEC](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) sources. An empty cache directory instead requests a new online audit. SEC archive boundaries and raw hashes can change.

```bash
events=research/company-outlook/cycle-3/events
./.venv/bin/python -B "$events/compare.py"
./.venv/bin/python -B "$events/diagnostics.py"
./.venv/bin/python -B "$events/audit_sources.py" .runtime/f011-cycle3-events
```

All three ran locally. The [release tables](inputs/releases.csv) retain issuer units and dollar guidance in millions. [Exhibit URLs and hashes](inputs/exhibits.csv) link to [earnings](inputs/filings.csv) and [other filings](inputs/updates.csv) by accession. These include UTC acceptance and retrieval times. We read Jabil's supplemental issuer release and the two Reuters pages online on 12/12/2026. Those pages are outside the automated SEC check. Source files use ISO dates.

The [periodic facts](inputs/facts.csv) and [source register](inputs/sources.csv) support [reconciliation](reconciliation.csv) of all 85 announcements. Use original quarterly amounts or fiscal year less original nine months. Airbnb reported $1,902 million for Q4 2022, consistent with $8,399 million less $6,497.454 million to its displayed precision. The other 84 matched exactly. Jabil announced on 18/03/2026. Its 08/04/2026 filing served only to cross-check that release after the 31/03/2026 cutoff.
