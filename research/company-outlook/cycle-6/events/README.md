# Quarterly sales at Amazon, eBay and Meta

12/12/2026 · F-011 cycle 6 · [Study plan](protocol.md) · [Eligibility of every forecast](scope.csv) · [Paired results](scope-paired.csv) · [Three new open forecasts](forward/README.md)

**The adjustment came closer than management's midpoint in all 22 comparable final cases.** Mean absolute percentage error fell from **3.02% to 1.20%**. The adjustment raises a midpoint when the issuer has repeatedly underestimated sales. Here all 22 results exceeded the midpoint and rose more than 1% year over year. Simply predicting growth also got all 22 directions right. A separate check found that even one common upward adjustment performed about as well. Keep the original range visible and test the adjustment separately again. These results add zero annual points or validation credit.

## Which observations qualify?

We collected **48 new quarterly forecasts** from the three Nasdaq issuers. The early period covered announcements from 01/07/2022 through 30/06/2024. Final announcements ran from 01/07/2024 through 30/06/2026. The six-month shift from the [previous study](../../cycle-5/events/README.md) avoids comparing sales across the move of [eBay Korea into discontinued operations](https://www.sec.gov/Archives/edgar/data/1065088/000106508821000027/exhibit991erebayq22021.htm). Each issuer contributed 16 initial ranges.

**QA correction after scoring.** The initial extraction treated the revenue line in billions of dollars as nominal sales because the adjacent line separately described organic currency-neutral growth. A second Business Outlook section in [eBay's 03/08/2022 release](https://www.sec.gov/Archives/edgar/data/1065088/000106508822000019/exhibit991erebayq22022.htm) and the next four through [26/07/2023](https://www.sec.gov/Archives/edgar/data/1065088/000106508823000018/exhibit991erebayq22023.htm) describes guidance on an FX-neutral basis with acquisition and disposition adjustments. That qualification creates an unresolved difference from reported net revenue. The [next release](https://www.sec.gov/Archives/edgar/data/1065088/000106508823000036/exhibit991erebayq32023.htm) omits it.

- **43 ranges** have comparable stated amounts. Omit the five ambiguous early calls. For the [standalone midpoint](scope-nominal.csv) this leaves 19 early and all 24 final observations.
- **41 comparisons** qualify for the paired study. For the adjustment, the 31/07/2024 and 30/10/2024 eBay forecasts also relied on those early ranges. We kept both out of the matched final sample. We did not replace or shorten any history.
- [Original predictions](predictions.csv), [initial calculations](cases.csv) and [first summary](summary.csv) remain intact. Before the correction, the adjustment came closer in 23 of 24 final cases and reduced error from 2.88% to 1.17%. The two removals include the only loss. The [corrected comparison](scope-paired.csv) applies the original basis restriction after observing outcomes, so treat it as a qualified historical finding. Both analyses pass the same primary hurdle and fail the secondary one.

## Does past guidance improve the estimate?

Each final estimate divides the original midpoint by the median of the last four valid quarterly midpoint-to-sales ratios settled strictly before announcement day. For example, [Amazon on 01/08/2024](https://www.sec.gov/Archives/edgar/data/1018724/000101872424000128/amzn-20240630xex991.htm) gave a midpoint of 156,250 in USD millions. A median ratio of 0.974666 lifted that to 160,311. Against [reported sales of 158,877](https://www.sec.gov/Archives/edgar/data/1018724/000101872424000158/amzn-20240930xex991.htm), the adjustment overshot but cut absolute error from 1.65% to 0.90%.

| Final sample | Cases | Repeat growth MAPE | Midpoint MAPE | Adjusted MAPE | Gain vs midpoint |
| --- | ---: | ---: | ---: | ---: | ---: |
| Amazon | 8 | 1.57% | 2.15% | 0.71% | 1.44 pp |
| eBay | 6 | 3.48% | 3.20% | 1.28% | 1.92 pp |
| Meta | 8 | 3.66% | 3.77% | 1.64% | 2.13 pp |
| Combined | 22 | 2.85% | 3.02% | 1.20% | 1.82 pp |

The adjustment passed the [half-point test](scope-limits.csv) and helped each company. The midpoint failed the secondary requirement to beat each of three simple forecasts by a point overall and improve at every company. The same conclusion holds on all 24 final nominal ranges, where repeating recent growth achieved 2.78% error versus 2.88% for the midpoint. Repeating growth applies the latest sales growth rate to last year's corresponding quarter.

| Forecast | Early MAPE, 19 | Final MAPE, 22 | Final signed error | Misses over 1% | Final direction hits | Reversals |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Latest quarter | 8.80% | 9.06% | −3.70% | 21 | 18 | 2 |
| Same quarter last year | 9.89% | 13.76% | −13.76% | 22 | 0 | 0 |
| Repeat growth | 3.14% | 2.85% | −1.13% | 17 | 21 | 0 |
| Midpoint | 2.65% | 3.02% | −3.02% | 22 | 21 | 0 |
| Adjusted midpoint | — | 1.20% | −0.51% | 10 | 22 | 0 |
| Always up | — | — | — | — | 22 | 0 |

Sales exceeded the upper bound in 11 of 19 earlier cases and 18 of 22 final cases. The rest lay inside the range. The adjustment exceeded the top of the range 16 times in the final sample. Direction uses a ±1% flat band for growth from the year-ago quarter. There were 17 rises and two declines early. The final paired sample includes no flat or declining quarter. We cannot estimate the adjustment's reliability in downturns.

## Why the result may not transfer

- **A shared bias may explain much of the gain.** After reviewing results, we kept only the 16 eligible sales results published before 01/07/2024 and computed a single median midpoint-to-result ratio of 0.972656 across all three issuers. Dividing every final midpoint by this same number achieved **1.16%** error. Fixed, separate medians for each company gave 1.30%, and using the published high end gave 1.38%. The rolling method beat the common adjustment on 12 of 22 cases but lost narrowly on average. These [diagnostics](bias-summary.csv) use [dated inputs](bias.csv) and were chosen after seeing the outcome. They cannot establish which method to use next.
- **Consecutive calls share observations and economic conditions.** Omitting one company at a time left a 1.64–2.04 point gain. The gain was 1.43 points in the second half of 2024, 2.11 in 2025 and 1.50 in the first half of 2026. Three surviving platforms facing some of the same demand and currency shocks provide very limited evidence about other firms. The [semiconductor study](../../cycle-5/events/README.md) already found a company where the adjustment increased error.
- **Earlier annual evidence overlaps.** We found no prior quarterly test of these firms. Four of 22 final outcomes used an annual filing already present in cycles 2–5. Omitting them left 18 observations and a 1.69 point gain. Removing both prior outcome and direct input exposures left 11 and a 1.78 point gain. Counting documents behind all lagged ratios too left **one** observation. [Exposure by case](overlap.csv) · [Sensitivity analysis](scope-sensitivity.csv)

## Did other disclosures add a sales forecast?

We reviewed [18 unscheduled Item 7.01 filings](inputs/updates.csv), their 22 linked HTML exhibits and one more Item 2.02 outside regular earnings. None supplied a new numerical sales estimate. Our [review](updates.csv) distinguishes the filing date from the fiscal close. The [document inventory](inputs/originals.csv) links back to the [scheduled and additional results](inputs/filings.csv) or [other disclosures](inputs/updates.csv) by accession. The two lists distinguish event dates from SEC acceptance times.

- [Meta on 09/11/2022](https://www.sec.gov/Archives/edgar/data/1326801/000132680122000116/meta-20221109.htm) revised cost and investment assumptions and explicitly maintained Q4 revenue guidance at USD 30–32.5 billion. A cost reduction does not imply a corresponding sales reduction.
- [eBay's January 2024 filing](https://www.sec.gov/Archives/edgar/data/1065088/000155278124000014/e24018_ebay-8k.htm) combined job reductions with a qualitative reference to results near or above the high end of guidance. The [23/01/2024 Reuters report](https://www.investing.com/news/stock-market-news/ebay-to-slash-1000-jobs-scale-back-contracts-3281163) discussed about 1,000 jobs. The quarter had ended 23 days earlier. Sales eventually reached 2,562 against a midpoint of 2,500 in USD millions. We had no explicit revised sales midpoint to score.
- [eBay on 01/10/2024](https://www.sec.gov/Archives/edgar/data/1065088/000155278124000543/e24400_ex99-1.htm) said a UK seller fee change was already reflected in the outlook. On [31/10/2025](https://www.sec.gov/Archives/edgar/data/1065088/000155278125000382/e25398_ebay-8k.htm) management clarified that 4–6% growth concerned Q4 gross merchandise volume, after an interview misstated the horizon as a year. Neither disclosure changes the quarterly net revenue estimate.

[Reuters on Amazon](https://www.investing.com/news/stock-market-news/amazon-forecasts-fourthquarter-sales-below-estimates-2924370) discussed pressure on holiday budgets. [Reuters on Meta](https://ca.investing.com/news/economy/meta-raises-2024-expenses-forecast-to-support-ai-development-3366321?ampMode=1) discussed rising full-year spending. Both repeated the [Amazon](https://www.sec.gov/Archives/edgar/data/1018724/000101872422000021/amzn-20220930xex991.htm) and [Meta](https://www.sec.gov/Archives/edgar/data/1326801/000132680124000044/meta-03312024xexhibit991.htm) management ranges. The stories also quoted separate expectations for the same sales quarters. For Amazon the quoted value was 7.78% above the midpoint and missed by 4.02% versus 3.49%. For Meta it was 1.43% higher and missed by 2.00% versus 3.38%. These [descriptive comparisons](news.csv) use [contemporaneous reporting](inputs/news.csv), without independent pre-announcement timestamps for the estimates. No additional grade, pre-release consensus claim, causal inference or news score follows.

## Reproduce and inspect

All 51 earnings statements matched current and prior-year consolidated sales in the [original periodic reports](inputs/periodic.csv). We verified 79 eligible [USD sales facts](inputs/inline.csv) in 63 original 10-Qs and 10-Ks. Twelve current quarter amounts used annual less nine months. [Reconciliation](reconciliation.csv) · [SEC source receipts](inputs/sources.csv) · [Dated releases](inputs/exhibits.csv). In the 41 paired observations forecasts preceded fiscal end by 33–67 days and results by 63–112 days. Filings followed on the same or next date. Stored dates use ISO format, original sales are in unscaled USD and the forecast tables use USD millions.

On 12/12/2026 the [method](method.utc) preceded SEC collection. Earlier outcomes had to be read for later predictions. The full periodic filing archive and structured checks also included the most recent quarter. We sealed [predictions](predictions.utc) before extracting the final three earnings **releases** into [settlements](settlements.csv) and comparing results at [21:07:00 UTC](results.utc). No claim of externally attested timing or complete blinding. We subsequently recorded the [three Q4 estimates](forward/README.md) and [currency correction](scope.utc). [Independent financial calculations](../finance/nominal.csv) and [QA checks](../qa/scope.py) reproduced the exclusions and paired results. The corrected results and original results use separate hashes. This study made no changes to the application, schedules or earlier records.

Run both historical checks in order from the repository root. The first reproduces the frozen initial comparison. The second applies the currency and lag exclusions and is required to reproduce the headline. The last verifies the open calls. Add `--sources` to any command to check retained files in `.runtime/f011-cycle6-events` and its forward subdirectory. Missing records fail the check. The commands do not refresh public data.

```bash
folder=research/company-outlook/cycle-6/events
./.venv/bin/python -B "$folder/study.py"
./.venv/bin/python -B "$folder/scope.py"
./.venv/bin/python -B "$folder/forward/record.py"
```
