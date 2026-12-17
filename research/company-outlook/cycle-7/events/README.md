# Chip sales during an inventory downturn

12/12/2026 · F-011 · [Cycle 7](../README.md) · [Plan](protocol.md) · [Calls](predictions.csv) · [Results](cases.csv) · [Decision](limits.csv)

**Keep management’s initial range visible.** Correcting the midpoint for four earlier misses brought mean absolute percentage error (MAPE) from **1.73% to 1.56%** across 24 final quarters. The improvement of 0.17 percentage point missed the required 0.50 point and the correction worsened results at ON Semiconductor. It did improve 16 individual estimates.

**A decline in sales can still beat guidance.** Nineteen final quarters had falling sales year over year. Seventeen of those came in above the midpoint. For the 19 declines, the correction reduced average error by just 0.025 percentage point. The other five quarters, all growing, contributed 0.152 of the overall 0.172 point improvement. We selected this industry to test the correction against weaker demand after [cycle 6](../../cycle-6/events/README.md). Only two of 24 final results fell below the midpoint. A full test of repeated downside surprises still needs evidence.

## What the forecasts got right

Use the first next-quarter consolidated USD sales range shown in each scheduled earnings announcement from 01/01/2022 through 31/12/2025. The 24 announcements through 31/12/2023 supply the early comparisons. The 24 from 01/01/2024 onward form the final test. Each firm contributed eight in each phase. All 48 reconciled. In the final period, guidance appeared with 53–71 days left in the quarter and 84–105 days to results. Existing orders, cancellations, production schedules and distributor inventory may have helped management update its expectations. We did not isolate these effects.

| Sales estimate | Early MAPE | Final MAPE | Final direction hits | Reversals | Final misses over 1% |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initial midpoint | 2.29% | 1.73% | 24 / 24 | 0 | 15 |
| Adjusted midpoint | — | 1.56% | 24 / 24 | 0 | 13 |
| Repeat latest quarter | 5.96% | 7.60% | 22 / 24 | 2 | 24 |
| Repeat latest growth | 5.17% | 8.91% | 22 / 24 | 2 | 21 |
| Repeat year-ago quarter | 13.40% | 25.88% | 0 / 24 | 0 | 24 |
| Always up | — | — | 5 / 24 | 19 | — |

Midpoint error beat all three simple amount references at each company and cleared the separate one-point overall margin. The range contained 17 early and 20 final results. All four final misses were above the high end. Midpoint forecasts averaged 1.28% below actual revenue. The adjusted estimates averaged 0.46% below.

Year-over-year growth above 1% is up, below −1% down and otherwise flat. Neither midpoint method missed an up or down direction in the final sample, but it contained **no flat outcomes**. Three-class balanced accuracy is therefore unavailable there. Announcements in the early period included 14 increases, seven declines and three flat results. The original midpoint matched 20 of 24 and missed all three flat results. [Confusion counts and error measures](summary.csv) · [Per-class errors](direction-errors.csv)

| Final sample | Initial MAPE | Adjusted MAPE | Closer after adjustment |
| --- | ---: | ---: | ---: |
| Texas Instruments | 2.09% | 1.53% | 7 / 8 |
| ON Semiconductor | 1.32% | 1.55% | 4 / 8 |
| Microchip Technology | 1.79% | 1.60% | 5 / 8 |
| 2024 announcements | 1.32% | 1.40% | 6 / 12 |
| 2025 announcements | 2.14% | 1.72% | 10 / 12 |

**Why ON got worse.** On [03/11/2025](https://www.sec.gov/Archives/edgar/data/1097864/000114036125040094/ef20058125_ex99-1.htm), ON forecast USD 1,480–1,580 million. Its last four midpoint-to-result ratios available strictly before that day were 0.993246, 1.021771, 0.968389 and 0.987268. Exclude results announced that day. Dividing 1,530 by the unrounded median of 0.990257 raised the estimate to 1,545.05. [Reported sales](https://www.sec.gov/Archives/edgar/data/1097864/000114036126004405/ef20065070_ex99-1.htm) were 1,530.1, confirmed by the [10-K](https://www.sec.gov/Archives/edgar/data/1097864/000109786426000006/on-20251231.htm) less the [first nine months](https://www.sec.gov/Archives/edgar/data/1097864/000109786425000019/on-20251003.htm). The unadjusted forecast missed by just 0.1. The quarter had 89 days versus 95 a year earlier. We kept reported dollars and dates.

## What the announcement screen missed

The [SEC inventory](inputs/filings.csv) had 53 Item 2.02 filings. We found 51 scheduled releases including the three final outcomes, plus two preliminary Microchip notices issued **after** quarter-end. Of [ten other Item 7.01 filings](inputs/updates.csv), nine fell between a forecast and its result. Their topics included a five-year growth expectation, capacity, management appointments and technology transactions. None supplied another same-quarter reported sales range in those filings or the linked HTML exhibits. The remaining acquisition announcement came after the last Texas Instruments result. Original disclosures can refer to presentations outside the filing and the screen can miss other channels. [Reviewed documents](inputs/originals.csv) · [Timings](updates.csv)

**Microchip changed its guidance through investor relations.** Two updates cited in subsequent releases prompted a separate review. After grading, we checked 273 [issuer announcement entries](index.csv) over the same period through 31/03/2026. Title screening and review identified [six notices](notices.csv) for five quarters. The two preliminary notices also appeared in the SEC inventory and count once each. No update replaced a sealed estimate or entered its correction history.

| Issuer announcement | Time before quarter-end | Effect on the original midpoint, USD millions | Reported sales |
| --- | ---: | --- | ---: |
| [28/11/2022](https://ir.microchip.com/news-events/press-releases/detail/96/microchip-technology-reaffirms-fiscal-third-quarter-2023-guidance) | 33 days | Reaffirmed 2,156 | 2,169.2 |
| [08/01/2024](https://www.sec.gov/Archives/edgar/data/827054/000082705424000010/ex-991.htm) | 8 days after | Preliminary decline near 22% implies about 1,758 versus 1,859.5 | 1,765.7 |
| [02/12/2024](https://ir.microchip.com/news-events/press-releases/detail/1277/microchip-technology-updates-december-2024-quarter-revenue-guidance-and-announces-manufacturing-restructuring-plans) | 29 days | Slower orders pointed near 1,025 versus 1,060 | 1,026 |
| [29/05/2025](https://ir.microchip.com/news-events/press-releases/detail/1315/microchip-technology-raises-financial-guidance-for-sales-and-eps-for-first-quarter-of-fiscal-year-2026) | 32 days | Stronger bookings raised the midpoint from 1,045 to 1,057.5 | 1,075.5 |
| [02/12/2025](https://ir.microchip.com/news-events/press-releases/detail/1350/microchip-technology-raises-financial-guidance-for-sales-and-eps-for-third-quarter-of-fiscal-year-2026) | 29 days | Indicated the high end of 1,149 versus 1,129 | 1,186 |
| [05/01/2026](https://www.sec.gov/Archives/edgar/data/827054/000082705426000002/ex991.htm) | 5 days after | Preliminary sales about 1,185 for that same quarter | 1,186 |

Only 29/05/2025 gave a new two-sided range. The [08/05/2025 exhibit](https://www.sec.gov/Archives/edgar/data/827054/000082705425000061/exhibit991q4fy25.htm) gave **1,020–1,070**. The later release raised the low to 1,045 but described the old low as **1,025**. Using the original, the midpoint increased **1.196%**, above our strict 1% threshold. The later account would imply 0.955% and reverse that decision. Error fell from 2.84% to 1.67% versus the [filed result](https://www.sec.gov/Archives/edgar/data/827054/000082705425000133/mchp-20250630.htm). The update came 21 days after the original forecast. This one case has a timing advantage.

The December 2024 announcement also refers to 02/11/2024. The [dated earnings exhibit](https://www.sec.gov/Archives/edgar/data/827054/000082705424000205/exhibit991q2fy25.htm) is from 05/11/2024. Both December endpoint references are scenarios. We inferred no new range. The preliminary estimates came after the fiscal close and receive no forecast credit. This selected issuer review cannot establish the prevalence of revisions. [All six calculations](issuer-revisions.csv) · [Additional review plan](audit_plan.md)

## Did news add another forecast?

Two same-day stories repeated the company ranges. Treat each as one announcement. Both added a reported analyst estimate, recorded separately from management guidance. Exact estimate vintages and host time zones were unavailable, so we use no intraday ordering and make no claim about tradable surprises.

- [Reuters on 23/01/2024](https://www.investing.com/news/stock-market-news/analog-chipmaker-texas-instruments-forecasts-quarterly-revenue-below-estimates-3281029) discussed weak automotive orders and industrial inventories. Its LSEG estimate of 4,060 was 12.78% above the [Texas Instruments midpoint](https://www.sec.gov/Archives/edgar/data/97476/000009747624000004/q42023txnex99-er1.htm). With 68 days left, the midpoint missed [3,661](https://www.sec.gov/Archives/edgar/data/97476/000009747624000021/txn-20240331.htm) by 1.67%, the estimate by 10.90%.
- [Investing.com on 10/02/2025](https://www.investing.com/news/stock-market-news/on-semiconductor-stock-tumbles-as-q4-earnings-miss-guidance-disappoints-3859035) reported an estimate of 1,690 against [ON’s midpoint](https://www.sec.gov/Archives/edgar/data/1097864/000119312525023201/d926041dex991.htm) of 1,400 with 53 days left. Against [1,445.7](https://www.sec.gov/Archives/edgar/data/1097864/000162828025022042/on-20250404.htm), errors were 16.90% and 3.16%. The article did not identify the estimate provider.

Amounts are USD millions. These selected stories supply context for one quarter each. They carry no independent points. [Dated news record](inputs/news.csv) · [Comparison](news.csv)

## How much evidence is independent?

All three selected firms appeared in [prior annual comparisons](../../graded-cases.csv) and in a [2020–21 disclosure inventory](../../cycle-2/events/inputs/filings.csv). None had prior quarterly guidance grades. We flagged all annual filings as potentially familiar. Removing six 10-K result cases left 18 final comparisons and a 0.44 point gain. Every final adjustment used at least one prior 10-K quarter for its four lagged errors. Removing those as well would leave zero. Earlier quarterly results serve as later inputs. This historical reconstruction has no live validation credit.

The SEC archive included future documents relative to each historical call. An initial automated pass included all periodic facts. Forecast inputs used only releases and comparatives available by each issue date. Final release extraction followed the prediction lock. A separate news search exposed a rounded Microchip result during collection, recorded in the [pre-grading disclosure](scope.md). Excluding that case reduced the gain to 0.13 point. Excluding all three terminal results left 0.29 point.

Without Texas Instruments the correction increased MAPE by 0.02 point. Across every ordered resample of three whole issuers with replacement, the gain spanned −0.23 to +0.56 point. Across the two announcement years it spanned −0.08 to +0.42. These ranges describe the tiny sample. They cannot establish population confidence. The selected survivors share industry shocks. The distinction between annual growth and a surprise versus guidance matters more here than the 24 perfect direction matches suggest. [Overlap](overlap.csv) · [Sensitivity](sensitivity.csv) · [Attribution](attribution.csv)

## Reproduce

Run from the repository root with assertions enabled. Both commands default to a read-only replay from the retained extracts. Append `--sources` to either command to also check the archived public documents in `.runtime/f011-cycle7-events/`. Keep the earlier research folders. The news excerpts were reviewed manually. The replay verifies the saved observations and arithmetic. It does not retrieve fresh news or trigger a schedule.

```bash
folder=research/company-outlook/cycle-7/events
./.venv/bin/python -B "$folder/study.py"
./.venv/bin/python -B "$folder/issuer_audit.py"
```

[Method](method.utc) → [predictions](predictions.utc) → [results](results.utc) → [additional review plan](audit-plan.utc) → [review results](audit.utc). Local hashes and times lack independent attestation. Inspect [48 release inputs](inputs/releases.csv), [three final releases](settlements.csv), [exhibits](inputs/exhibits.csv), [statement reconciliation](reconciliation.csv), [inline USD evidence](inputs/inline.csv) and [final inline checks](closing-inline.csv). None of these historical studies adds an annual forecast or evidence of stock returns.
