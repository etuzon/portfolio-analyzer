# Independent QA review

12/12/2026 · Cycle 4 · Local research · Working tree based on `dcd745e` with the locally modified v6 application

**Keep v6 and leave F-011 open.** The annual challenger lost five hits in 347 final graded comparisons. The issuer interval spans zero. Even resolving every outstanding disagreement in its favor would leave the gain below the required three percentage points. The historical quarterly result merits a separate prospective check. No change to the live model, grading or validation follows.

I checked the [annual protocol](../protocol.md), [financial controls](../finance/diagnostic.md), [quarterly protocol](../events/protocol.md) and [model contract](../../../../.agents/skills/company-outlook-model/SKILL.md). I opened the new annual extracts after notification of the forecast and grade locks. The four local receipts verify the order of the method, predictions, early results and final results. The last early deadline preceded the first final forecast. Local hashes document consistency and ordering without outside timestamp attestation. My numerical checks use separate code, including unchanged [cycle 3 reviewer calculations](../../cycle-3/qa/annual.py), without importing the production scoring engine.

## Annual evidence

| Check | Reproduced result |
| --- | --- |
| [Sources](sources_check.py) | Rebuilt 61 quarterly rosters, all 20,316 attempts and the unfiltered 1,776-member 2026 roster. Checked 3,716 issuer archives, each original annual accession and filing date, retained USD facts, the next eligible filing or its absence, and the 450-day cutoff. The 21,131 records include 815 outcome records, some explicitly unavailable. |
| [Controls](controls_check.py) | Exact fractions reproduced both peer choices and both scores and directions for every one of 1,890 distinct synthetic financial profiles. These are implementation checks with zero validation weight. |
| [Forecasts](financial.py) | Rebuilt annual eligibility, shared sales concepts and conflicting amounts, calendar alignment, growth, margins, debt, liquidity, cash and individual factor rules. Matched 355 early and 449 final calls. The original groups yielded 271 and 347 grades. All 186 unresolved calls stayed ungraded. No issuer and outcome date duplicated a grade from the first three studies. |
| [Prior exposure](spec.py) | The early and final samples had 46 and 66 graded groups whose reference results had never been cycle 2 or 3 baselines, including failed attempts and forward studies. Only five and seven remained when also excluding cycle 4 baselines. The historical results include related or previously examined statements. |
| [Coverage and decisions](outcomes.py) | Matched 3,220 batches, 182 paired summaries, class counts, false positives and negatives, reversals, balanced accuracy, macro F1, subgroup results and 5,000 paired resamples by issuer, industry and year. The peer interest-coverage rule had zero eligible early outcomes and 12 final outcomes. The 23 covered early rules and 24 final rules used their respective matched comparators. |
| [Peer diagnostic](sensitivities.py) | Checked all 4,341 early and 13,960 final triples in the eligible choice groups and all seven score contributions. For 168 final opportunities, random selection implied 72.90 expected hits, against 82 for size and 77 for margin. These correlated combinations do not increase the observed sample. |

Size matched 149, margin 144, persistence 163 and neutral 167 of 347 final outcomes. The alternative corrected 21 errors, lost 26 correct calls and remained wrong in 12 changed directions. It produced 30 severe reversals against 29. The issuer interval for the gain was −5.46 to +2.56 points. In 2024 the decline was 5.56 points, breaching the five-point limit. Among 66 groups without prior baseline exposure the alternative matched 30 versus 28 for size, with an issuer interval of −5.63 to +11.27 points. Eighteen of the 102 unresolved final calls disagreed. Over all 449 final calls, the possible improvement ranges from −5.12 to +2.90 points.

The 2026 roster split left 304 grades from 375 final calls among present issuers and 43 of 74 among absent issuers. Absence need not mean delisting. Excluding either related Restaurant Brands entity from both methods' selected groups left 135 hits apiece in 330 comparisons. Excluding their entire eligible pools left 132 size and 131 margin hits in 321. [Restaurant Brands' filing](https://www.sec.gov/Archives/edgar/data/1618756/000161875625000087/qsr-20241231.htm) supports treating the two registrants' operating results as dependent. Their presence changes the size of the estimated difference.

## Accounting and future observations

- [Revenue lineage](revenue.py) checked 11,030 sales fields in the graded reference groups for cycles 2–4 and both annual forward panels. No selected amount came from summing financial income items. All 42 investment income amounts were in cycle 3. In cycle 4, 139 attempted baselines with an investment-income fallback stayed outside the screened calls.
- [Accounting examples](economics.py) reproduced the three unsupported final examples, the related issuers' score breakdown and the test of nonnegative current and noncurrent debt components. I checked [Tucows’ original statement](https://www.sec.gov/Archives/edgar/data/909494/000143774922004915/tcx20211231_10k.htm). Its 2021 sales were USD 304.337 million. The fallback gave USD 10.426 million. Substituting sales in both periods changed 44.2 neutral to 14.4 negative with the same peers. The example added no grade. Using the paired debt amounts changed 19 size scores and 18 margin scores in the final panel, with no direction changes.
- I verified both original annual ledgers separately, including the 95 and 50 pending calls, hashes, memberships, original directions and 06/03/2028 deadline. [The filing sensitivity](sensitivities.py) reproduced all ten two-scope issuers and 30 affected groups. Reported consolidated sales changed one score and no directions. Swapping both years to the competing concept across the ten changed three v6 calls. I checked [Otter Tail's sales and debt note](https://www.sec.gov/Archives/edgar/data/1466593/000146659326000008/ottr-20251231.htm) and [Talen's separate fuel purchases](https://www.sec.gov/Archives/edgar/data/1622536/000162253626000017/tln-20251231.htm). Other manual filing interpretations remain the financial reviewer's responsibility.
- Isolated synthetic follow-ups exercised missing peers, invalid dates, first-filing preservation, blocked same-day refreshes, incomplete observations, retry and damaged snapshots. They changed no frozen research calls. No real settlement was attempted on the recording day.

## Quarterly evidence

[The independent replay](guidance.py) verified 51 original releases and their filed sales, announcement dates, prior periods, 48 forecasts and 110 summaries. I checked the [DocuSign range](https://www.sec.gov/Archives/edgar/data/1261333/000126133324000027/q424ex-991er.htm) against [reported sales](https://www.sec.gov/Archives/edgar/data/1261333/000126133324000083/q125ex-991er.htm), and [Zoom’s point guidance](https://www.sec.gov/Archives/edgar/data/1585521/000158552124000025/zm-20240226ex991.htm) against [the following statement](https://www.sec.gov/Archives/edgar/data/1585521/000158552124000091/zm-20240430ex991.htm). Over 24 final comparisons the adjustment cut mean absolute percentage error by 0.8065 points and improved every issuer. Growth persistence beat unadjusted guidance. Always predicting growth also matched all 24 directions. This provides no evidence on flat or falling quarters.

[The follow-up check](followups.py) reproduced the lookback comparison on known outcomes and the separate three-company ledger recorded at 20:14:41 UTC on 12/12/2026. I verified 18 releases, 12 strictly earlier observations, original sales and all estimates. [Adobe](https://www.sec.gov/Archives/edgar/data/796343/000079634326000177/adbeex991q426.htm) included an extra week. Its annual filing was pending. I also checked the [DocuSign](https://www.sec.gov/Archives/edgar/data/1261333/000126133326000108/q327ex-991er.htm) and [Zoom](https://www.sec.gov/Archives/edgar/data/1585521/000158552126000170/zm-20261031ex991.htm) sales ranges. No subsequent 8-K appeared in the dated snapshots. Other disclosure channels may be incomplete. All three calls remain pending and outside annual validation.

## Interface and regression

[Offline Chrome 157](offline.py) passed 64 combinations of English and Hebrew, both periods, four samples and widths of 320, 390, 768 and 1,440 CSS pixels. Checked keyboard navigation and expansion, selection persistence, RTL, counts, percentage bars, interval marks, errors and table values against recomputed results. Narrow mobile emulation and desktop screenshots were readable. Both my harness and the report owner's 96-state check initially finished the assertions but encountered a disposable Chrome profile cleanup race. Both passed with normal exit after cleanup handling was updated. No physical-device or assistive-technology test was performed.

The focused application suite passed 205 tests with 101 warnings, including saved history, legacy and retry behavior, English and Hebrew rendering, and prospective eligibility. Help and code retain 30 prospective observations, a 75% match rate and a 95% Wilson lower bound of at least 75%. At 30 observations, 27 hits fail and 28 pass. The coordinator reports the full regression separately. I used isolated fixtures and example configuration. No live account, user history, deployment or monitoring change was involved.

## Reproduction

Run with assertions enabled from the repository root. Tested with Python 3.14.4 and NumPy 2.5.4. The offline report check also needs Chrome and the project test fixtures.

```bash
qa=research/company-outlook/cycle-4/qa
for check in controls_check financial outcomes sensitivities economics revenue guidance followups offline; do
  ./.venv/bin/python -B "$qa/$check.py" || exit 1
done
./.venv/bin/python -B research/company-outlook/cycle-2/check_followup.py
./.venv/bin/python -B research/company-outlook/cycle-3/check_settlement.py
./.venv/bin/python -B research/company-outlook/cycle-3/qa/recovery.py
./.venv/bin/python -B research/company-outlook/cycle-4/report/check.py
./.venv/bin/python -B -m pytest -q tests/test_*outlook*.py tests/test_hebrew_localization.py \
  tests/test_company_report_check_history.py tests/test_sec_financial_periods.py
```

The following additional checks require the retained public SEC archives in the cycle 2, 3 and 4 folders under `.runtime/`.

```bash
qa=research/company-outlook/cycle-4/qa
./.venv/bin/python -B "$qa/sources_check.py"
./.venv/bin/python -B "$qa/guidance.py" --sources
./.venv/bin/python -B "$qa/followups.py" --sources
```
