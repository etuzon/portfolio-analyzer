# Do we need the company's own error history?

13/12/2026 · [Independent plan](plan.md) · [Sales and original sources](guidance-cases.csv) · [Paired results](guidance-summary.csv) · [Uncertainty](guidance-limits.csv)

**Keep management's midpoint as the sales benchmark.** An upward adjustment helped in several known samples. On three of the four panels, a correction based only on the other two companies’ errors performed at least as well as the issuer’s own history. When the issuer's correction won, its advantage depended on which companies were included. These findings do not justify a general uplift for guidance or any adjustment to a peer-relative quarterly prediction.

## What was tested

The arithmetic check used all 48 prior estimates from each of [software](../../cycle-4/events/README.md), [memory and equipment](../../cycle-5/events/README.md), [digital platforms](../../cycle-6/events/README.md) and [industrial and automotive chips](../../cycle-7/events/README.md). Each panel has three purposely selected survivors. The first two guidance pilots used different histories. We retained the later studies' original release periods and final splits, with no pooling. Each initial reported USD sales midpoint is checked against the next earnings release and same-period original filing. Where necessary, subtract the first nine months from annual sales in the same currency with the same reporting start and sales tag. Amounts were in dollars before conversion to millions for the table of cases.

The prior adjustment divides the midpoint by the median of the last four midpoint-to-actual ratios available **strictly before** the issue date, excluding a result reported that day. Five of eBay's earlier ranges are ambiguous as to currency basis. Leave out two final cases depending on those ranges. The original paired counts are 24, 24, 22 and 24. Software and platforms each cleared the original minimum 0.5 percentage point reduction in mean absolute percentage error and improved at all three companies. The memory and equipment adjustment increased error at Applied Materials. The industrial and automotive chip adjustment increased error at ON Semiconductor and missed the minimum gain even across all three companies.

For the diagnostic, divide the same midpoint by the median of eight ratios, four from **each other** firm in that study. Use the same strict timing and currency rules. This removes the focal company’s history while retaining a common period and some shared business conditions. The two donor histories can cover different fiscal periods. Using eight ratios also changes the amount of smoothing. The diagnostic cannot isolate the cause of any difference. Three more platform comparisons lacked the required prior evidence at eBay, leaving 19 for the table. All observations are known from earlier cycles.

| Next-quarter reported sales | Matched | Midpoint error | Own correction | Other firms’ correction | Own advantage in points, 95% issuer interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| Software | 24 | 1.36% | 0.55% | 0.43% | −0.13 [−0.23, +0.05] |
| Memory and equipment | 24 | 3.24% | 2.51% | 2.25% | −0.26 [−0.76, +0.47] |
| Digital platforms | 19 | 3.10% | 1.23% | 1.59% | +0.36 [−0.11, +0.59] |
| Industrial and automotive chips | 24 | 1.73% | 1.56% | 1.55% | −0.02 [−0.22, +0.18] |

Mean absolute percentage error averages 100 × |estimate − sales| ÷ sales. Lower is better. The advantage is other firms’ error less the issuer correction’s error. The 5,000 whole-issuer bootstrap draws, seed 1102, are descriptive only. With three issuers, recurring quarters and shared donors the intervals cannot establish reliable statistical confidence. Resampling the seven or eight calendar quarters of issuance instead leaves the software interval negative and the platform interval positive. Issuer dependence remains. These exercises add no independent periods.

Among the 24 software and 22 valid platform cases every latest reported quarter had grown year over year. In the industrial and automotive study, 21 of 24 latest quarters were flat or down. On those 21 the issuer correction reduced mean absolute error by just 0.12 point. Both midpoint and correction matched the year-over-year sales direction on all 24, illustrating why that direction can mask material amount errors. An issuer-adjusted figure outside guidance helped in 22 of 24 software cases and 16 of 16 platform cases, but just two of five memory and equipment cases. No industrial and automotive chip correction fell outside the stated range. Conditional slices are small and overlapping.

## A correction that overshot

[Micron’s 25/09/2024 release](https://www.sec.gov/Archives/edgar/data/723125/000072312524000023/a2024q4ex991-pressrelease.htm) guided to USD 8,700 million, plus or minus 200. The last four previously settled ratios were 3,900 / 4,010, 4,400 / 4,726, 5,300 / 5,824 and 6,600 / 6,811. The same-day result of 7,750 was excluded. The adjustment moved the prediction to 9,157.70. [Initial results on 18/12/2024](https://www.sec.gov/Archives/edgar/data/723125/000072312524000046/a2025q1ex991-pressrelease.htm) showed 8,709 for the quarter ended 28/11/2024. The midpoint's absolute error was 0.10%. Adjustment increased it to 5.15%.

The [original 10-Q](https://www.sec.gov/Archives/edgar/data/723125/000072312524000047/mu-20241128.htm) shows divergent markets. Sequential DRAM sales rose 20% while NAND sales fell 5%. The company reported stronger demand for memory in cloud servers alongside customer inventory reductions in other markets. The 84% year-over-year sales gain partly reflects changing prices. A correct sales direction and a history of beating the midpoint provide little protection against a large error in amount. These disclosures came after the prediction and only explain the miss retrospectively.

## Interpretation and reproduction

The [CFA Institute forecasting overview](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/company-analysis-forecasting) relates choice of method to industry structure, business cycle and reliability. A [review of management earnings forecasts](https://onlinelibrary.wiley.com/doi/full/10.1111/1911-3838.12294) discusses prior accuracy alongside incentives and uncertainty. Both support testing competing explanations. Neither establishes a sales correction. These next-quarter sales comparisons lack the joint growth and net margin outcome against fixed peers that the quarterly model requires. They cannot establish industry causation, predict returns, or supply new prospective grades. Preserve the [software](../../cycle-4/events/forward/README.md) and [holiday](../../cycle-6/events/forward/README.md) forecasts and all their deadlines.

From the repository root, run the following checks. The optional archive flag verifies hashes against the original company facts, earnings exhibits and available periodic filings. The retained cycle 4 financial facts carry filing references. Cycles 5–7 also include inline dollar reconciliations. The recheck uses the recorded exhibit extracts and the original Micron documents, with no new parsing of every sentence in every release.

```bash
F=research/company-outlook/cycle-10/finance
./.venv/bin/python -B "$F/guidance.py" --sources
./.venv/bin/python -B "$F/guidance_limits.py"
```
