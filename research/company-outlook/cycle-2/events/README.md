# Guidance and disclosure pilot

**Keep these signals out of the annual score.** Guidance improved the estimate of quarterly sales in this small sample. It gave no additional information about the direction of year-over-year growth. The only two potentially adverse filing codes we found both concerned issuer-directed debt redemptions.

[Plan frozen before collection](protocol.md) · [14 paired cases](cases.csv) · [Summary by issuer and period](summary.csv) · [Filing counts](incidence.csv)

## Did management improve the revenue estimate?

We checked seven consecutive next-quarter forecasts each for AMD and NVIDIA, issued during 2020–2021. They come from the original review universe. None count toward the new annual test or prospective validation. The [CFA Institute Research Foundation review of earnings guidance, pp. 89–90](https://rpc.cfainstitute.org/sites/default/files/-/media/documents/book/rf-publication/2004/rf-v2004-n3-3927-pdf.pdf#page=97) describes why management may have useful information and strategic reasons to influence expectations. That motivated a test against simple baselines and a separate check of past errors. The study here measures consolidated quarterly revenue in USD millions.

The table shows mean absolute percentage error relative to the first announced result. Smaller is better. Each row compares forecasts on identical outcomes.

| Issuer and period | Cases | Guidance midpoint | Repeat last quarter | Repeat year-ago quarter | Inside guidance range |
| --- | ---: | ---: | ---: | ---: | ---: |
| AMD | 7 | 5.72% | 14.06% | 36.10% | 2 |
| NVIDIA | 7 | 4.71% | 11.13% | 36.43% | 0 |
| First four each | 8 | 5.08% | 14.53% | 31.88% | 2 |
| Final three each | 6 | 5.39% | 10.02% | 42.11% | 0 |
| **All** | **14** | **5.22%** | **12.59%** | **36.27%** | **2** |

The midpoint beat the previous quarter 12 times and the year-ago quarter 14 times. Actual sales exceeded the top of the advertised range 12 times. The mean signed error was −5.10% of actual sales. A published range carries no assumed confidence level.

**Past errors.** For each of the final three calls per issuer, the model divided the midpoint by the median ratio of previous forecasts to actuals. Only earlier release dates qualified, so there were three, four and five observations respectively. On 26/01/2021, for example, [AMD guided to $3,200 million](https://www.sec.gov/Archives/edgar/data/2488/000000248821000009/q420991.htm). Its three earlier signed errors were +0.78%, −4.24% and −8.96%. Their unrounded median implied $3,342 million after correction. [Actual sales were $3,445 million](https://www.sec.gov/Archives/edgar/data/2488/000000248821000054/q12021991.htm). Error fell from 7.11% to 2.99% in absolute terms. Across the final six calls, correction lowered mean absolute error from 5.39% to **1.66%** (AMD 6.18% to 1.99%, NVIDIA 4.61% to 1.32%).

**Why this cannot validate a new factor.** Both companies grew more than 1% year over year every time. Both guidance and the previous quarter predicted that in all 14 cases. The year-ago baseline always predicted flat sales. The sample contains no downturn and only two firms in one industry, with related demand shocks. Six corrected cases cannot distinguish persistent management bias from a temporary boom. The outcome excludes margins and relative peer performance. Testing next-quarter guidance and its past errors across industries, weak years, withdrawn forecasts and the annual forecast horizon remains necessary.

## What was known when?

* Each guide applied to the quarter already underway, with 60–74 calendar days to fiscal end and 84–98 days to the next release. Treat each release, its 8-K exhibit and coverage of the same forecast as one event. Check the same issuer, quarter, basis and disclosure date. Do not count subsequent updates as fresh initial guidance. All 16 releases matched their 8-K filing dates and periodic revenue figures. The 10-Q or 10-K followed the announcement by 1–5 days in 10 of 14 outcomes. Four were filed the same day. A filing-only cutoff can therefore miss earlier public results. Filing dates, EDGAR acceptance times and news publication times are distinct.
* [NVIDIA, 13/02/2020](https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-fourth-quarter-and-fiscal-2020), reduced its estimate by $100 million for potential coronavirus disruption. The resulting $3,000 million midpoint already included this allowance and excluded the pending Mellanox acquisition. [Reuters that day](https://uk.investing.com/news/stock-market-news/nvidia-forecast-tops-expectations-on-cloud-sales-despite-coronavirus-hit-2051942) reported the same facts alongside stronger cloud demand. [NVIDIA announced $3,080 million](https://www.sec.gov/Archives/edgar/data/1045810/000104581020000063/q1fy21pr.htm). As an illustration after the test, deducting the same $100 million twice would have increased absolute error from 2.60% to 5.84%. The release cannot identify what revenue would have been without the disruption.
* [NVIDIA’s next guide on 21/05/2020](https://www.sec.gov/Archives/edgar/data/1045810/000104581020000063/q1fy21pr.htm) included Mellanox after closing on 27/04/2020. [Reuters on 21/05/2020](https://www.investing.com/news/stock-market-news/nvidia-forecasts-secondquarter-revenue-above-estimates-2179889) described this change and divergent demand across end markets. Mellanox contributed [14% of reported Q2 revenue](https://www.sec.gov/Archives/edgar/data/1045810/000104581020000145/q2fy21pr.htm). Simple baselines lack this acquisition. NVIDIA's [53-week FY2021](https://www.sec.gov/Archives/edgar/data/1045810/000104581021000010/nvda-20210131.htm) also included a 14-week fourth quarter. Its $5,003 million equals $16,675 million for the year less $11,672 million for nine months. These comparisons measure reported sales, including changes in reporting scope and period length.
* [AMD on 28/04/2020](https://ir.amd.com/news-events/press-releases/detail/944/amd-reports-first-quarter-2020-financial-results) incorporated pandemic conditions in its $1,850 million estimate with a $100 million half-width. Its separate warning about demand in the second half concerned another period. Neither that warning nor a later wire update replaces the initial guidance. Reuters pages show same-date updates without a verified timezone. They serve as corroboration only. There is no independent press signal or intraday timing claim.

## Do filing codes identify distress?

The [SEC guide to Form 8-K](https://www.sec.gov/files/investor/pubs/readan8k.pdf#page=2) distinguishes results announcements from changes to obligations. We inspected the [SEC submissions history](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) for 2020–2021 for the first review's 58 original names. We required history reaching each year's start and included the archive pages covering the window. The XOM identifier in the original snapshot had no history for these years. We left its two issuer-years unknown. Selection from a modern list favors survivors, so these counts cannot estimate distress prevalence.

Across **114 covered issuer-years**, 1,709 original 8-Ks fell on 1,605 distinct issuer-days. Item 2.02 appeared on 499 filings across 489 issuer-days. Filings can overlap or contain multiple items. We excluded amendments and counted each issuer and accession once. Only two filings carried Item 2.04. None carried 1.03 or 4.02.

| Filing | Economic interpretation | Dates with a 10-point recent disclosure deduction |
| --- | --- | --- |
| [Autodesk, 03/02/2020](https://www.sec.gov/Archives/edgar/data/769397/000076939720000002/a8-kxfebruary2020item1.htm) | The issuer elected to redeem $450 million in notes on 04/03/2020 plus interest and a premium. The notice accelerated a cash payment. | 03/02/2020–03/03/2020 |
| [Dollar Tree, 01/12/2021](https://www.sec.gov/Archives/edgar/data/935703/000110465921145538/tm2133298d6_8k.htm) | A refinancing accompanied a $1 billion redemption with a $43.8 million premium. The notice had gone out on 16/11/2021. The filing's earliest event was 29/11/2021. | 01/12/2021–30/12/2021 |

Neither filing establishes a default. In a separate implementation check, the existing recent-disclosure calculation deducted 10 points for 30 dates per filing and zero on each adjacent date. These are 60 overlapping daily effects from two events. The check covers only the disclosure adjustment, before any score floor or ranking. A fixed 30-day penalty cannot establish the duration of economic harm. No annual scores changed. Further testing needs defaults and voluntary redemptions separated, comparable control issuers and their subsequent financial results.

## Reproduce

The [release data](inputs/releases.csv) retain original exhibit links, retrieval times, hashes, actual revenue from the financial tables, and next-quarter guidance from the outlook sections. Blank guidance on the two terminal releases lies outside the study. We followed the exhibits from their 8-K covers. The [filing metadata](inputs/filings.csv) include event date, filing date, acceptance in UTC, accession and primary document. The [revenue facts](inputs/revenues.csv) retain raw USD amounts, periods, concepts and filing identifiers. [Source hashes](inputs/sources.csv) identify the 12/12/2026 public snapshots. Dates in source extracts retain machine-readable formats. The outcome cutoff is 31/12/2021.

Run these commands from the repository root. The first replay uses only the small files here. The second checks the two full public filing snapshots retained locally from cycle 1. The third retrieves all 16 primary exhibits from EDGAR to verify each hash, release date, actual and in-scope guidance range.

```bash
pilot=research/company-outlook/cycle-2/events
./.venv/bin/python "$pilot/pilot.py"
./.venv/bin/python "$pilot/check_flags.py"
./.venv/bin/python "$pilot/verify_exhibits.py"
```

All three checks ran locally. The financial reviewer independently reproduced all 14 cases, nine summary groups and both incidence years. For an optional fresh source audit, run `./.venv/bin/python "$pilot/extract.py" /tmp/f011-event-audit` with a new output directory. This requires the original cycle 1 public snapshots and online archive access. EDGAR archive pagination can change. Keep the frozen extracts for exact reproduction.
