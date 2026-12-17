# Why the first panel covered only 7%

**Eleven original 10-Ks supply enough evidence to complete the inputs for 39 more of the first panel’s 1,320 attempts.** That would move input coverage from 92 (6.97%) to 131 (9.92%) if those specific reconciliations were accepted. The examples were chosen to investigate exclusions. They add **zero** graded outcomes and **zero** prospective validation credit. They did not change the v6 parser or the cycle 2 sample.

## How one missing figure affects several companies

The [first review](../README.md) recorded 92 graded comparisons, 477 with incomplete measurements, 359 with too few eligible peers, 320 without a usable starting comparison and 72 requiring another industry model. I reconstructed the debt and free cash flow gaps in all 477 incomplete comparisons from the archived SEC Company Facts responses. The same issuer can be a target and a peer in several comparisons.

| Missing ratio | Affected comparisons | Gaps confined to peers | Only this ratio missing |
| --- | ---: | ---: | ---: |
| Long-term debt / revenue | 419 | 182 | 141 |
| Free cash flow / revenue | 294 | 142 | 43 |

Both ratios failed together in 239 comparisons. In 86 of those, every other metric was present. A missing ratio does not prove the numerator is absent. Six comparisons had debt available across the group but lacked a usable revenue denominator. Thirteen had operating cash flow and capital spending available but lacked that denominator.

| Underlying input unavailable to v6 | Issuer and cutoff pairs | Comparisons affected |
| --- | ---: | ---: |
| Long-term debt | 211 | 413 |
| Capital expenditure | 68 | 204 |
| Operating cash flow | 66 | 163 |
| Positive revenue | 52 | 52 |

Counts overlap. Of 546 issuer and cutoff pairs in these comparisons, 317 lacked at least one of the four inputs. Of the 477 comparisons, 89 had a single missing raw input with all other required metrics present. That input was debt in 54, capital expenditure in 33 and operating cash in two. These cases offer a way to improve data coverage while preserving peer counts and the fixed 45-point denominator.

## What the original filings establish

I checked the annual filings below on 12/12/2026. All amounts are **USD millions**. Debt is the carrying value of long-term borrowings including current maturities. Free cash flow (FCF) is operating cash flow minus absolute cash capital spending. The [SEC’s guidance on non-GAAP measures, question 102.07](https://www.sec.gov/rules-regulations/staff-guidance/corporation-finance-interpretations/non-gaap-financial-measures) explains why this measure needs a definition and why debt service can still consume cash. The [SEC API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) covers standardized, entity-wide facts. Some information in the filings falls outside those tags.

Each row uses only the named filings and original peer sets. The [reconciliation table](reconciliations.csv) lists the date, accession, computation, revenue denominator, ratio and each affected target. A target counts only when a single verified input would resolve its entire shortfall.

| Filing by fiscal end | Check against the statements and notes | Additional complete inputs |
| --- | --- | ---: |
| AMD [31/12/2022](https://www.sec.gov/Archives/edgar/data/2488/000000248823000047/amd-20221231.htm) and [30/12/2023](https://www.sec.gov/Archives/edgar/data/2488/000000248824000012/amd-20231230.htm) | The first debt note shows no current portion and 2,467 outstanding. In the second, 751 current + 1,717 noncurrent = 2,468. This also equals 2,500 principal less 32 net adjustments. Using just the noncurrent tag would miss 751. | 5 + 5 |
| Dollar Tree [29/01/2022](https://www.sec.gov/Archives/edgar/data/935703/000093570322000020/dltr-20220129.htm) and [28/01/2023](https://www.sec.gov/Archives/edgar/data/935703/000093570323000016/dltr-20230128.htm) | Both maturity schedules put the first outstanding notes in 2025. Deduct the respective 33 and 28.4 discounts and issuance costs from 3,450 principal to recover 3,417 and 3,421.6. | 5 + 3 |
| Eli Lilly [31/12/2020](https://www.sec.gov/Archives/edgar/data/59478/000005947821000083/lly-20201231.htm), [31/12/2022](https://www.sec.gov/Archives/edgar/data/59478/000005947823000082/lly-20221231.htm), [31/12/2023](https://www.sec.gov/Archives/edgar/data/59478/000005947824000065/lly-20231231.htm) and [31/12/2024](https://www.sec.gov/Archives/edgar/data/59478/000005947825000067/lly-20241231.htm) | Each cash flow statement identifies the full property and equipment purchases under the alternate tag `PaymentsToAcquireOtherPropertyPlantAndEquipment`. For 2024, 8,817.9 − 5,057.8 = 3,760.1 FCF, or 8.35% of 45,042.7 revenue. | 5 + 2 + 4 + 6 |
| Alaska Air [31/12/2024](https://www.sec.gov/Archives/edgar/data/766421/000076642125000009/alk-20241231.htm) | Three cash outflows for aircraft and deposits, other flight equipment and other property total 817 + 171 + 293 = 1,281. Exclude the Hawaiian acquisition. FCF = 1,464 − 1,281 = 183. Only United and Southwest become input-complete. Alaska’s own group still lacks other evidence. | 2 |
| Merck [31/12/2023](https://www.sec.gov/Archives/edgar/data/310158/000162828024006850/mrk-20231231.htm) | Continuing operations supplied 13,006, discontinued operations explicitly supplied zero and capital expenditure was 3,863. FCF = 9,143. | 1 |
| United Airlines Holdings [31/12/2018](https://www.sec.gov/Archives/edgar/data/100517/000010051719000009/ual_201810k.htm) | The consolidated cash flow statement confirms that the continuing-operations tag covers the issuer’s operating cash of 6,181. FCF = 6,181 − 4,177 = 2,004. | 1 |

**Timing matters.** Lilly originally reported 7,084.4 operating cash for 2022. Its [next annual report](https://www.sec.gov/Archives/edgar/data/59478/000005947824000065/lly-20231231.htm) shows 7,585.7 for the same year. Using that later comparative in June 2023 would raise calculated FCF by 501.3. The audit uses the [original figure](https://www.sec.gov/Archives/edgar/data/59478/000005947823000082/lly-20221231.htm).

## Where a broad substitution fails

- **Lease and funding scope.** [CSX, 31/12/2024](https://www.sec.gov/Archives/edgar/data/277948/000027794825000008/csx-20241231.htm) reports 606 current plus 17,897 noncurrent, including 10 of finance leases. [Dollar General, 01/02/2019](https://www.sec.gov/Archives/edgar/data/29534/000155837019002383/dg-20190201x10k.htm) includes 366.9 commercial paper and 10.977 capital leases in 2,864.69 of obligations. Keep these combined tags separate pending reconciliation of the entire debt definition. A missing current tag by itself never establishes zero.
- **Partial purchases.** [EOG, 31/12/2024](https://www.sec.gov/Archives/edgar/data/821189/000082118925000011/eog-20241231.htm) reports 1,019 of other property additions alongside 5,353 of oil and gas property additions and a separate 382 investing working-capital adjustment. The same alternate tag that worked for Lilly captures only part of EOG’s spending. [NVIDIA, 29/01/2023](https://www.sec.gov/Archives/edgar/data/1045810/000104581023000017/nvda-20230129.htm) combines property, equipment and intangibles into 1,833. Subtracting that bundle from 5,641 would yield 3,808 under a broader definition. Leave the narrower figure unknown.
- **Different operating scopes.** Of the 66 issuer and cutoff pairs missing operating cash, 63 have a continuing-operations tag. [Texas Instruments, 31/12/2017](https://www.sec.gov/Archives/edgar/data/97476/000156459018002832/txn-10k_20171231.htm) reconciles 5,363 − 695 = 4,668. [Dollar Tree, 01/02/2025](https://www.sec.gov/Archives/edgar/data/935703/000093570325000015/dltr-20250201.htm) has 2,193.3 operating cash from continuing operations and another 669.2 from discontinued operations. Combining both with continuing capital spending alone would mix scopes.
- **Revenue definitions.** [Valero, 31/12/2024](https://www.sec.gov/Archives/edgar/data/1035002/000103500225000005/vlo-20241231.htm) reports revenue of 129,881 including 5,907 of excise taxes. Its 6,683 of operating cash and 2,057 of capital investments are visible. The margins still need a consistent denominator across years and peers.

## Implications for the forecast experiment

The [CFA Institute ratio guide](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/financial-analysis-techniques) distinguishes liquidity, solvency and profitability. Lower debt relative to sales can leave more room to invest, but actual debt service also depends on interest rates, repayment dates and cash generation. An interest coverage ratio omits principal. A strong current ratio may conceal slow inventory. A low FCF margin can reflect productive reinvestment.

[Fairfield, Ramnath and Yohn](https://onlinelibrary.wiley.com/doi/10.1111/j.1475-679x.2008.00313.x) found different benefits from industry-specific forecasts for growth and profitability. [Nissim’s profitability analysis, pp. 35–37](https://www.columbia.edu/~dn75/Profitability%20analysis.pdf#page=36) documents differences in persistence across earnings components. A current margin advantage could persist if it reflects pricing or costs, while a tax gain or cycle peak can disappear. These findings motivate separate tests of growth, margin and cash confirmation. Neither paper validates the project’s weights, the 0.5 percentage point cutoff or the next-year joint direction rule. The latest eligible data should always be fixed at the forecast origin, consistent with the [CFA Institute backtesting guidance](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/backtesting-and-simulation).

**Recommendation.** Retain v6. Test any future extraction change against separately held-out filings. Require a single issuer, period, currency and accession per reconciliation, distinguish gross principal from carrying amount, and preserve unknown inputs when scope cannot be established. Report gains on newly covered companies separately from changes to accuracy on a common sample.

## Reproduce the coverage audit

Run `./.venv/bin/python research/company-outlook/cycle-2/audit_filings.py` from the project root. It checks the digest of the first panel’s `primary/annual.csv` and verifies each required archived SEC response against `sources.tsv` in `.runtime/company-outlook-review-20261212/`. That local archive includes retrieval timestamps and source URLs. Exact replay needs the frozen files. The links above support direct inspection of the manually transcribed note arithmetic. The script checks matching standardized values and never assumes a manual exception applies to another year.

- [Incomplete comparisons](missing-cohorts.csv) records the issuer names behind each gap, retaining the first review’s cohort rules and dates.
- [Issuer inputs](input-gaps.csv) gives the revenue or earnings filing that anchors each fiscal year, other observed tags and the number of affected cohorts. Those tags are leads for review.
- [Selected filings](reconciliations.csv) shows the 11 exact reconciliations and the 39 target and cutoff pairs. No score, outcome or stored history was changed.
