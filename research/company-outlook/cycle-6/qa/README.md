# Independent review of Company Outlook cycle 6

**Ready for the local research record. Keep v6 and leave F-011 open.** The margin-change check lost three hits against repetition in 38 primary final comparisons. The 314 new annual grades fell short of the aim of 500. Quarterly results answer different questions. No result qualifies for live validation.

12/12/2026 · Worktree based on `dcd745e` with existing edits. I used the [maintained model](../../../../.agents/skills/company-outlook-model/SKILL.md), [annual protocol](../protocol.md), [quarterly sales rules](../events/protocol.md) and [third-quarter protocol](../interim/protocol.md). I examined the new outcome sets after their respective locks. The receipts establish local ordering without independent time attestation.

## Annual evidence

| Independently reconstructed | Forecasts | Grades | v6 | Margin check | Repeat | Neutral |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Primary early | 113 | 72 | 42 | 39 | 44 | 30 |
| Primary final | 41 | 38 | 14 | 17 | 20 | 20 |
| Additional early | 176 | 110 | 46 | 42 | 47 | 43 |
| Additional final | 123 | 94 | 43 | 44 | 44 | 49 |

- [Source replay](archives.py) matched 61 rosters, 49,957 baseline records, the 3,375-member 2026 roster and 8,841 issuer archives. I verified 51,060 records including explicit absences. The remaining three source gaps trace to an earlier response with no issuer ID. No grade relies on it.
- [Financial replay](accounting.py) reconstructed 46,450 target attempts, 167 early and 40 final duplicate exclusions, both peer orders, all seven score inputs and the first subsequent filing or its absence. All 204 additional grades involved at least one reused peer outcome. The 110 primary groups avoided previously tested outcomes. Only 32 of the 38 final results avoided all earlier baseline exposures too. All 38 arose from December forecasts. Current roster absence cannot establish delisting. The three unresolved final groups all involve [Maxim](https://www.sec.gov/Archives/edgar/data/743316/000119312521257603/d203144d8k.htm), acquired before the forecast date.
- [Coverage](eligibility.py) and [performance](decisions.py) checks reproduced batch counts, attrition, missing inputs, class errors, reversals, matched comparisons, subgroup limits and 5,000 paired resamples by issuer, industry and calendar year. The primary final gain of 7.89 points versus v6 had an issuer interval of −5.56 to +20.51. Against repetition the loss was 7.89 points and the interval was −17.50 to 0.00. Only five changed predictions were graded. One fixed an error and four lost hits. No industry or year reached 30 cases.
- [Independent financial checks](finance_check.py) verified 32 annual breakdowns and eight intervals linking groups through shared companies. Only six such groups remained in the final primary panel. Their interval versus v6 was −8.33 to +21.62 points. I also reproduced all 23 comparisons in the [filing sensitivities](../finance/sensitivities.csv). Using [Pro-Dex’s later revision](https://www.sec.gov/Archives/edgar/data/788920/000155335022000745/pdex_10k.htm) of [original income](https://www.sec.gov/Archives/edgar/data/788920/000155335021000795/pdex_10k.htm) from USD 4.450 million to 5.821 million would move v6 from 60.0 to 66.0 and change the margin check to positive. This substitution would violate the information cutoff.
- The [prior coverage audit](../finance/filings.md) matched. Of 2,345 otherwise complete debt gaps, 154 had a broader lease-inclusive total matching the paired balances. At most 116 additional groups could qualify if every definition were verified. No missing amount was filled. [IBM](https://www.sec.gov/Archives/edgar/data/51143/000005114325000015/ibm-20241231_d2.htm) reported USD 49,884 million noncurrent plus 5,059 million current, giving 54,943 million. [Knight-Swift](https://www.sec.gov/Archives/edgar/data/1492691/000149269125000013/knx-20241231.htm) reported USD 799.063 million of operating cash and 819.150 million of purchases, leaving −20.087 million. The held-for-sale amount alone gives the wrong sign.

## Separate quarterly studies

**First versus third quarter.** [Independent reconstruction](interim.py) checked 2,122 historical 10-Q requests against 543 issuer archives. It reconciled 346 predictions and 290 grades, including 72 of 125 matches against 55 for seasonal repetition in the final period. The first-quarter rule lost 9 to 12 in 2025. No industry reached 30 outcomes. Linking overlapping groups gave a final interval of 0.00 to +24.63 points against seasonal repetition. The [exploratory replay](transfer.py) checked 164 pairs of annual and quarterly filings. On identical sets of 85 final groups, first-quarter results matched 50 already-known full years and 43 calculated April–December outcomes. Seasonal repetition matched 44 and 41 respectively. Unknown changes of scope can remain after subtraction. April–June had already elapsed.

**Management guidance.** The [quarterly replay](quarterly.py) checked 52 Item 2.02 disclosures, 51 scheduled releases, 79 consolidated USD facts in 63 filings, the original 48 estimates and 154 summaries. I compared the [Amazon](https://www.investing.com/news/stock-market-news/amazon-forecasts-fourthquarter-sales-below-estimates-2924370), [Meta](https://ca.investing.com/news/economy/meta-raises-2024-expenses-forecast-to-support-ai-development-3366321?ampMode=1) and [eBay](https://www.investing.com/news/stock-market-news/ebay-to-slash-1000-jobs-scale-back-contracts-3281163) Reuters reports with the recorded figures. The first two repeated management ranges and added estimates. The third supplied restructuring context. These yielded no independent guidance revisions.

I returned an ambiguity to the disclosures owner. The first five eBay releases, including [26/07/2023](https://www.sec.gov/Archives/edgar/data/1065088/000106508823000018/exhibit991erebayq22023.htm), described guidance as exchange-rate neutral. The [corrected comparison](scope.py) excludes them and two final estimates dependent on their errors. I verified 43 nominal ranges, 41 paired comparisons and 22 final pairs. On those 22 the adjustment lowered mean absolute percentage error from 3.02% to 1.20% and helped all three companies. A pooled correction examined afterward reached 1.16%. [Repeated company and filing exposures](overlap.py) and uniformly above-midpoint sales limit generalization.

## Open forecasts and application checks

- [Exact rational arithmetic](controls.py) matched all 4,410 distinct simulation profiles. The filter moved 144 positive and 36 negative calls to neutral. These are arithmetic checks only.
- [Annual follow-up](pending.py) retained separate 95 and 50 company ledgers. The new rule differed from repetition on 16 and seven calls. [Synthetic snapshots](snapshots.py) retained 92 and 44 grades with one unavailable peer and one conflicting sales line under the different rules. Tests rejected altered and mistimed snapshots. The real 145 remain pending under their 06/03/2028 deadline.
- The [three new fourth-quarter estimates](open_quarters.py) used 12 strictly prior ratios. Meta’s first half of USD 117,111 million plus 64,601 million matched the filed nine months, one million below the sum of three separately rounded quarters. The three earlier software calls remain separate. All six are pending, with first announcements through 31/03/2027 and original filings through 30/04/2027.
- The [offline viewer](offline.py) passed 64 combinations of English and Hebrew, both periods, four filters and widths of 320, 390, 768 and 1,440 CSS pixels in Chrome 157. I checked keyboard focus, language switching, RTL, counts, intervals, charts, tables and overflow, and inspected representative mobile and desktop screenshots. These were emulated viewports.
- The isolated run reported 226 passed with 105 warnings. Its shell returned SIGTERM after the pytest summary. The narrower rerun exited normally with 39 passed and six deprecation warnings. It covered saved and retryable history, old versions, the Wilson gate, v6 evidence and both frontend suites. The coordinator’s full log showed 5,947 passed, one skipped opt-in local AI check and 5,678 warnings. These tests overlap. There was no private data, production login, live history check, physical device or assistive technology review.

## Reproduce

Use Python with assertions enabled from the project root. These checks reuse earlier reviewers’ evidence readers and numerical routines. The annual, third-quarter and guidance calculations are independent of the study’s scoring engine. Synthetic snapshot tests exercise the follow-up code.

```bash
qa=research/company-outlook/cycle-6/qa
for check in controls pending snapshots accounting decisions eligibility quarterly overlap scope open_quarters interim transfer finance_check offline; do
  ./.venv/bin/python -B "$qa/$check.py" || exit 1
done
./.venv/bin/python -B "$qa/archives.py"
for check in quarterly scope open_quarters interim finance_check; do
  ./.venv/bin/python -B "$qa/$check.py" --sources || exit 1
done
./.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_*outlook*.py \
  tests/test_hebrew_localization.py tests/test_company_report_check_history.py \
  tests/test_sec_financial_periods.py tests/test_banner_ranges_independent_qa.py tests/test_hebrew_interface_audit.py
./.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_company_outlook_evaluation_frontend.py \
  tests/test_company_outlook_v5_frontend.py tests/test_outlook_evidence_v6.py \
  tests/test_outlook_validation.py::test_server_recording_time_is_immutable_and_ignores_client_value \
  tests/test_outlook_validation.py::test_point_accuracy_alone_cannot_pass_the_wilson_bound \
  tests/test_outlook_validation.py::test_legacy_database_migration_does_not_invent_server_recording_time \
  tests/test_outlook_validation.py::test_pending_oldest_forecast_does_not_let_a_successful_retry_take_its_place
```

The archive steps need retained public response files under `.runtime/`. The viewer uses a temporary Chrome profile. No future refresh or schedule was started.
