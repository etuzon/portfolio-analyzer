# Quarterly sales guidance in the semiconductor cycle

12/12/2026 · F-011 cycle 5 · [Study plan](protocol.md) · [Forecasts](predictions.csv) · [Actual sales and errors](cases.csv) · [Decision tests](limits.csv)

**Keep management’s original sales forecast visible. The evidence for automatically correcting it is mixed.** On 24 new forecasts issued in 2024–25, adjusting for four previous errors improved mean absolute percentage error (MAPE) from **3.24% to 2.51%**. The gain exceeded the required half point, but the test also required an improvement at each company. Applied Materials did slightly worse. The adjustment still merits the [three separate software follow-ups](../../cycle-4/events/forward/README.md). These historical comparisons give zero annual score points or validation credit.

## How much did earlier errors help?

Each firm contributed eight earlier and eight final forecasts. For the final period we divided management’s initial midpoint by the median of the company's last four midpoint-to-sales ratios settled **before** the announcement day. We excluded the result released on that day from this correction. Repeating growth applies the newly announced year-over-year sales ratio to the corresponding quarter one year before the target. [CFA Institute on forecast methods](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/company-analysis-forecasting) highlights sensitivity to industry and business cycles. Here the [earlier software result](../../cycle-4/events/README.md) faces a new test on a memory producer and two equipment suppliers.

| Company, 2024–25 | Midpoint MAPE | Adjusted MAPE | Repeat growth MAPE | Adjustment closer than midpoint |
| --- | ---: | ---: | ---: | ---: |
| Micron | 5.98% | 5.53% | 14.87% | 5/8 |
| Applied Materials | 1.39% | 1.46% | 2.76% | 5/8 |
| Lam Research | 2.34% | 0.54% | 9.03% | 8/8 |
| All three | 3.24% | 2.51% | 8.89% | 18/24 |

**The midpoint passed its separate comparison** against all three simple forecasts by at least one percentage point overall and beat each at every issuer. Its final signed error was −3.24%. Results exceeded 23 midpoints and equaled one. Nineteen sales amounts were inside the published ranges. Micron accounted for all five above the high end. The earlier period had 20 inside, three above and one below. A management range carries no assumed confidence level.

| Forecast | 2022–23 MAPE | 2024–25 MAPE | Final signed error | Final absolute errors over 1% | Final direction hits | Final reversals |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat last quarter | 11.42% | 8.06% | −6.61% | 20 | 21 | 1 |
| Repeat year-ago quarter | 29.60% | 20.73% | −20.08% | 23 | 1 | 0 |
| Repeat growth | 15.20% | 8.89% | −3.51% | 19 | 21 | 2 |
| Midpoint | 3.68% | 3.24% | −3.24% | 21 | 23 | 0 |
| Adjusted midpoint | — | 2.51% | −0.62% | 15 | 23 | 0 |
| Always up | — | — | — | — | 20 | 3 |

Direction compares year-over-year growth with ±1% boundaries. Earlier sales rose 12 times, fell ten times and were flat twice. Final sales rose 20 times, fell three times and were flat once. Both guidance methods caught every rise and decline in the final sample. On the [one flat result](https://www.sec.gov/Archives/edgar/data/6951/000000695124000017/exhibit991q22024earningsre.htm), Applied Materials reported $6,646 million versus $6,630 million a year earlier. The [original $6,500 million midpoint](https://www.sec.gov/Archives/edgar/data/6951/000000695124000006/exhibit991q12024earningsre.htm) implied a decline. The correction to $6,723 million implied growth. [All comparisons and direction counts](summary.csv)

### Why the result varies

- **A correction can overshoot.** Applied Materials [guided to $7,100 million](https://www.sec.gov/Archives/edgar/data/6951/000000695125000005/exhibit991q12025earningsre.htm) on 13/02/2025 and [reported exactly that](https://www.sec.gov/Archives/edgar/data/6951/000000695125000017/exhibit991q22025earningsre.htm). A median ratio of 0.979574 raised the estimate to $7,248 million, a 2.09% miss. The size of three misses outweighed five improvements at this company.
- **A price change can dwarf the correction.** Micron’s [17/12/2025 midpoint](https://www.sec.gov/Archives/edgar/data/723125/000072312525000044/a2026q1ex991-pressrelease.htm) of $18,700 million became $19,407 million. Against [sales of $23,860 million](https://www.sec.gov/Archives/edgar/data/723125/000072312526000004/a2026q2ex991-pressrelease.htm), the absolute error fell from 21.63% to 18.66%. The [original 10-Q, page 29](https://www.sec.gov/Archives/edgar/data/723125/000072312526000006/mu-20260226.htm) explains that average DRAM and NAND selling prices rose much faster than shipped volumes. That explanation arrived after the forecast.
- **Lam drove the average gain.** Omitting Lam left 0.19 points of improvement, versus 0.87 without Micron and 1.13 without Applied Materials. The gain was 0.07 points in 2024 and 1.39 in 2025. Lam’s [quarter ending 31/03/2024](https://www.sec.gov/Archives/edgar/data/707549/000070754924000067/lrcx-20240331.htm) ran 98 days. The other 47 target periods ran 91. Restricting every period in the growth comparison to 13 weeks leaves 20 final forecasts and a 0.54-point gain.

**Dependence matters.** The three surviving firms share industry shocks and consecutive adjustments reuse observations. In a [post hoc sensitivity check](sensitivity.csv), leaving out any single final case kept the gain between 0.63 and 0.98 points. Repeating whole companies instead gives 27 ordered samples of three companies with replacement. Only 19 clear the half-point hurdle on average. This illustrates sensitivity to company mix and cannot establish a success probability. The original per-issuer test still fails.

All 48 comparisons are new quarterly forecasts. Four Applied Materials fourth-quarter results used annual filings also present in earlier annual studies. Excluding the two such final cases reduced the sample to 22 and left a 0.76-point gain. Removing any earlier annual filing used to check the four lagged results would eliminate Applied Materials entirely. We retained every firm. [Document overlap](overlap.csv)

## Did later updates add information?

We [reviewed](inputs/review.csv) 20 additional [Item 7.01 filings](inputs/updates.csv) and 11 linked HTML exhibits under a [separate rule](updates.md). Two reports supplied a replacement range. Both midpoint changes exceeded 1%. The revisions came much closer to fiscal end and helped once. They never replaced the initial calls. Amounts below are USD millions.

| Company and dated update | Initial midpoint | Revised midpoint | First result | Days to fiscal end | Absolute error before → after |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Applied Materials, 12/10/2022](https://www.sec.gov/Archives/edgar/data/6951/000119312522261327/d370937dex991.htm) | 6,650 | 6,400 | [6,749](https://www.sec.gov/Archives/edgar/data/6951/000000695122000037/exhibit991q42022earningsre.htm) | 18 | 1.47% → 5.17% |
| [Micron, 11/08/2025](https://www.sec.gov/Archives/edgar/data/723125/000110465925075940/tm2522933d1_ex99-1.htm) | 10,700 | 11,200 | [11,315](https://www.sec.gov/Archives/edgar/data/723125/000072312525000024/a2025q4ex991-pressrelease.htm) | 17 | 5.44% → 1.02% |

- Applied expected tighter export rules to reduce sales by roughly $400 million, with supply improvements offsetting part of the damage. [Reuters on 12/10/2022](https://www.investing.com/news/stock-market-news/applied-materials-cuts-fourthquarter-revenue-estimate-2910933) discussed a possible impact next quarter and risks to other suppliers. Its revised sales range matched management’s. The $400 million estimate describes a specific impact. Deducting it again would count the same shock twice.
- Micron attributed its increase to DRAM pricing and execution. [Reuters on 11/08/2025](https://www.investing.com/news/stock-market-news/micron-technology-raises-fourthquarter-results-forecast-4182863) added conference commentary and industry context on high-bandwidth memory demand. It supplied the same quarterly range. Neither article generated an extra forecast or grade.
- [Micron on 09/08/2022](https://www.sec.gov/Archives/edgar/data/723125/000072312522000039/mu-20220809.htm) warned that sales could reach or fall below $6,800 million. Actual sales were $6,643 million. On [28/11/2023](https://www.sec.gov/Archives/edgar/data/723125/000110465923121460/tm2331627d1_ex99-1.htm), management said sales were approaching $4,700 million, two days before quarter-end. The [Reuters story](https://www.investing.com/news/stock-market-news/micron-expects-first-quarter-gross-margin-to-approach-breakeven-3244844) also flagged higher expenses. Actual sales were $4,726 million. [Applied’s 02/10/2025 disclosure](https://www.sec.gov/Archives/edgar/data/6951/000162828025043753/amat-20250929.htm) estimated a $110 million quarterly export headwind. All three lack an unambiguous new midpoint. [Revisions and timing](revisions.csv)

The Reuters stories carried same-day updates. The publication pages do not establish a common timezone. We make no intraday or market-return claims. Other disclosure channels could contain updates outside this screen.

## Sources and reproduction

The [SEC submissions index](inputs/filings.csv) classified Applied’s 16/05/2024 filing as Item 2.01. The [original cover](https://www.sec.gov/Archives/edgar/data/6951/000000695124000017/amat-20240516.htm) explicitly reports Item 2.02. We checked every cover against its [dated earnings exhibit](inputs/exhibits.csv). Lam’s [25/01/2023 earnings announcement](https://www.sec.gov/Archives/edgar/data/707549/000070754923000005/lrcx_exhibitx991xq2x2023.htm) followed its cover’s earliest event by two days. We used the release date.

All 51 [statements](inputs/releases.csv) matched current and year-ago sales from [original reports](inputs/periodic.csv). Twelve current quarter amounts used annual sales less nine months. All 91 selected [Company Facts](inputs/facts.csv) values agreed with matching consolidated USD facts without segment or scenario qualifiers in [71 original inline filings](inputs/inline.csv). Forecasts came 60–74 days before fiscal end and 83–98 days before results. Periodic filings followed those results by 1–29 days. [Reconciliation](reconciliation.csv) · [SEC downloads](inputs/sources.csv) · [Document inventory](inputs/originals.csv)

On 12/12/2026 the [method](method.utc) preceded collection, the [update rule](updates.utc) preceded retrieval of supplementary update documents, and the [predictions](predictions.utc) preceded [scoring](results.utc). Extraction required reading historical reports that also became later inputs. Local timestamps and hashes have no outside attestation. Raw data uses ISO dates and USD, forecast and result tables use USD millions. Run the first two commands from the repository root for offline replay. The remaining checks use the retained SEC archive. Missing files may trigger downloads and changed content can fail the hash check.

```bash
events=research/company-outlook/cycle-5/events
archive=.runtime/f011-cycle5-events
./.venv/bin/python -B "$events/compare.py"
./.venv/bin/python -B "$events/sensitivity.py"
./.venv/bin/python -B "$events/normalize.py" "$archive"
./.venv/bin/python -B "$events/originals.py" "$archive"
./.venv/bin/python -B "$events/inline.py" "$archive"
```
