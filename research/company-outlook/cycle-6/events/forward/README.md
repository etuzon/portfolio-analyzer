# Three open holiday-quarter forecasts

Recorded **12/12/2026 at 21:11:01 UTC** · [Method](protocol.md) · [Original figures](forecasts.csv) · [Receipt](forecasts.utc)

**All three are pending.** They concern reported USD sales for 01/10/2026–31/12/2026. We recorded the forecasts after the October guidance and the historical analysis, with only 19 calendar days left until quarter-end. They use the information available at each original announcement. We have no results yet. They receive no annual validation credit. Keep these separate from the [three earlier software forecasts](../../../cycle-4/events/forward/README.md).

Amounts in USD millions, rounded only for display. The last column is the result that would give both forecasts the same absolute error. Because each adjusted forecast is higher, the adjustment wins only **above** this amount. A higher forecast gives no information about the probability of reaching it.

| Issuer and original release | Management range | Midpoint | Adjusted | Repeat growth | Tie with midpoint |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Amazon, 29/10/2026](https://www.sec.gov/Archives/edgar/data/1018724/000101872426000038/amzn-20260930xex991.htm) | 240,000–247,000 | 243,500 | 248,399.00 | 239,175.57 | 245,949.50 |
| [eBay, 28/10/2026](https://www.sec.gov/Archives/edgar/data/1065088/000106508826000209/exhibit991erebayq32026.htm) | 3,190–3,240 | 3,215 | 3,336.18 | 3,370.85 | 3,275.59 |
| [Meta, 21/10/2026](https://www.sec.gov/Archives/edgar/data/1326801/000162828026066700/meta-09302026xexhibit991.htm) | 73,000–76,000 | 74,500 | 76,932.45 | 75,507.35 | 75,716.23 |

The midpoint and adjusted amount both imply year-over-year growth above 1% in all three cases. All adjusted amounts exceed the top of management's range. For Amazon and Meta the tie falls inside guidance. At eBay even the high end would favor the midpoint. The file retains the last-quarter and year-ago benchmarks, all directions and the original dates.

## What the forecasts assume

Each adjustment divides the midpoint by the median of four [guidance-to-result ratios](lagged-errors.csv), spanning Q3 2025 through Q2 2026. The result released on guidance day stays outside that history. Amazon's four ratios give 0.980278. The unrounded ratio raises its midpoint from 243,500 to 248,399. The growth benchmark instead multiplies 213,386 by 201,944 / 180,169. All 12 lagged ratios are also part of the earlier historical exercise. The future results are the only new observations.

- [Amazon](https://ir.aboutamazon.com/news-release/news-release-details/2026/Amazon-com-Announces-Third-Quarter-Results/) included a currency drag of roughly 0.6 percentage points. Timing shifts around Prime Day complicate repeating third-quarter growth.
- [eBay](https://investors.ebayinc.com/investor-news/press-release-details/2026/eBay-Inc--Reports-Third-Quarter-2026-Results/default.aspx) included Depop in the range after completing the deal on 30/07/2026. Q3 includes only part of a quarter of acquired sales. Q4 can include a full quarter. Year-over-year growth therefore mixes changes in the business with changes in demand. The early currency-neutral caveats in the [historical study](../README.md) affect none of the four ratios.
- [Meta](https://investor.atmeta.com/investor-news/press-release-details/2026/Meta-Reports-Third-Quarter-2026-Results/default.aspx) already included an estimated currency drag of about one point. Its [filed first half](https://www.sec.gov/Archives/edgar/data/1326801/000162828026050705/meta-20260630.htm) of 117,111 plus [third quarter](https://www.sec.gov/Archives/edgar/data/1326801/000162828026066773/meta-20260930.htm) of 64,601 equals 181,712 for nine months. The three individual quarters total 181,713, a difference consistent with rounding to millions. We retained the filed cumulative amount.

Do not apply these effects a second time. Common holiday spending, advertising demand and exchange rates can move all three results together. The [submission review](inputs/filings.csv) found no intervening replacement or withdrawal in six later 8-Ks. One eBay filing preceded its guidance. See [topics reviewed](inputs/review.csv), [source exhibits](inputs/exhibits.csv), [investor relations cross-checks](inputs/investor-relations.csv) and [filing amounts](inputs/inline.csv). The review includes targeted public searches for changes after each October announcement through recording. It cannot rule out every other communication. No schedule is running.

## When results arrive

From the repository root, run the first command for the frozen forecasts or the second to include the archived SEC originals. Both are read-only checks of the recorded evidence. Neither checks for new results.

```bash
folder=research/company-outlook/cycle-6/events/forward
./.venv/bin/python -B "$folder/record.py"
./.venv/bin/python -B "$folder/record.py" --sources
```

1. Use the original CIK and [EDGAR submissions](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) plus issuer releases. Require the **first** complete reported sales announcement for this fiscal quarter strictly after recording through **31/03/2027** inclusive. Keep subsequent updates separate. Record the release and fiscal dates, filing identity, source links, retrieval times and hashes in a new dated research snapshot. Preserve the original files.
2. Confirm consolidated USD quarter sales against the original 10-K through **30/04/2027** inclusive. If needed, subtract the first nine months in the [original 10-Q](inputs/inline.csv) from annual sales using the same consolidated revenue concept, currency and 01/01/2026 start. In USD millions the subtractions are Amazon 584,069, eBay 9,429 and Meta 181,712. Check reported scope, including Depop. Keep missing observations pending while evidence is outstanding. Leave late, conflicting or unverifiable cases ungraded.
3. For a positive verified result in millions, compute 100 × (forecast − result) / result from the full-precision forecasts. Compare absolute and signed errors and inclusive range coverage. Classify growth against the saved year-ago quarter as up above +1%, down below −1%, otherwise flat. Compare all methods and always up on identical verified cases. Retain individual results and paired wins. Even three correct cases cannot establish a reliable forecasting edge.
