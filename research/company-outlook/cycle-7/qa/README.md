# Independent review · 12/12/2026

**Passed for local research. Keep v6 unchanged.** The proposed nine-month rule failed the requirements to beat every comparator and to have a positive issuer interval against the third quarter. There is no additional validation credit. The retained forecasts need real subsequent observations and issuer review.

## What I checked

I built separate readers and calculations for the [protocol](../protocol.md). I reused earlier QA implementations for the unchanged annual rule, classification metrics and issuer, industry and year resampling. The historical oracles do not call this cycle’s forecast or grading functions. The prospective test exercises the corrected reader directly with artificial submissions. The archive checks use the original local copies. This review shares source data with the study.

- Verified the local receipts in order from the 3,675 synthetic controls through method, predictions, early and final grades. Local hashes establish consistency and provide no external certification of blinding. Earlier filings contained historical quarterly amounts. Even the subset of 382 final groups without explicit prior standalone figures shares other evidence with past studies. Only 91 also exclude periods embedded in subsequent forecast inputs. Of those, 52 additionally exclude previously used Q3 filings.
- Re-read 61 rosters, 6,847 SEC Company Facts archives and 937 issuer submission histories. Checked 41,602 archived annual origins, three unavailable sources, 7,804 filing selections or absences and 1,141 event flags. Reconstructed eligibility for all 41,605 attempts, peer selection, 1,680 predictions and separate grades for the following Q2, full year and implied Q4. Rechecked class errors, 5,737 batches, subgroups, thresholds and sensitivity tables. The implied Q4 assumes accounting comparability across reports.
- Recomputed debt and cash measures for both pending annual panels. Direct debt and the sum of its parts differed for 17 and six issuers respectively. Verified the alternative scores and 52 finance comparisons. The [Everspin example](../finance/example.csv) agrees with the original sales amounts in the [September report](https://www.sec.gov/Archives/edgar/data/1438423/000162828025049703/mram-20250930.htm) and [June report](https://www.sec.gov/Archives/edgar/data/1438423/000162828026053558/mram-20260630.htm). The standalone quarter had $18.736 million in revenue, compared with $33.608 million for the half year.
- Checked guidance separately across 132 SEC filing identities, 89 USD facts, 51 earnings exhibits and 48 paired forecasts. Reviewed the 273-entry Microchip archive index and six relevant notices. The [original guidance](https://www.sec.gov/Archives/edgar/data/827054/000082705425000061/exhibit991q4fy25.htm) supports the $1,020 million lower bound. The [later update](https://ir.microchip.com/news-events/press-releases/detail/1315/microchip-technology-raises-financial-guidance-for-sales-and-eps-for-first-quarter-of-fiscal-year-2026) recalled it as $1,025 million. The final 24 cases show a 0.172 percentage point reduction in mean absolute percentage error after adjustment. ON worsened. Only three issuers and prior archive exposure limit inference.

## Decision check

Across 676 graded final Q2 cases, nine months got 347 right and Q3 got 383 right. The difference was −5.33 percentage points. Among 179 changed calls, nine months corrected 57 Q3 errors and turned 93 correct calls into errors. Both methods missed the other 29. The 95% paired interval was −8.81 to −1.72 points by issuer and −8.95 to −1.65 by 58 connected groups sharing members. The largest group covered 66 observations. Assigning the 37 missing disagreements either way spans −8.59 to +0.12 points over all 850 calls. Resampling does not resolve missing outcomes. Replacing only growth yielded 371 hits and replacing only margin yielded 356. Those are post-grade explanations.

The earlier 95 and 50 annual calls and two panels of three guidance calls remain pending. Two guidance issuers overlap the annual panels. The [new Q2 comparison](../prospective.md) extends 29 and 31 annual cases with 10 and four disagreements. Its two receipts preserve identical forecasts. Tested the corrected forecast year and SIC with all three outcome classes, an amendment, competing later original, event alerts and peer conflict before and after the deadline. No future filings were requested.

## Replay from the repository root

Use the project virtual environment, NumPy, local Chrome and retained study files. The two source checks additionally require the original archives under `.runtime/`. No network access is required.

```bash
qa=research/company-outlook/cycle-7/qa
for check in contracts cases decisions financial guidance future report; do
    ./.venv/bin/python -B "$qa/$check.py" || break
done
./.venv/bin/python -B "$qa/evidence7.py"
./.venv/bin/python -B "$qa/guidance.py" --sources
./.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_outlook*.py tests/test_company_outlook*.py tests/test_company_report_check_history.py tests/test_hebrew*.py tests/test_sec_financial_periods.py
./.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_scheduler_frontend.py::test_shared_editor_frequencies_preserve_drafts_and_validate
```

Chrome 157 passed all 96 offline combinations of English and Hebrew, 320/390/768/1440 pixel widths, two phases, two samples and three horizons. Checked keyboard activation, translations, clipping, counts, bars, intervals and per-class errors. Inspected desktop and mobile captures. The isolated regression run passed 209 tests with 101 existing deprecation warnings. The separate scheduler test passed on independent rerun after the coordinator encountered a browser startup failure. Rechecked 1,340 baseline file hashes against the starting worktree at `dcd745e`.
