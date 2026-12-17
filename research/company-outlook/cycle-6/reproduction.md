# Reproducing the sixth Company Outlook study

[Results](README.md) · [Annual design](protocol.md) · [Quarterly sales](events/README.md) · [Third quarters](interim/README.md) · [Financial review](finance/README.md) · [Independent QA](qa/README.md)

## Verify the record

Run from the repository root with Python assertions enabled. The default replay checks the inventories for cycles 2–6 before and after running the calculations on the retained extracts. It checks the forecasts, grades, financial review, independent calculations, synthetic follow-up tests and the generated viewer. It leaves the real forecasts pending. No command in this section fetches new results.

```bash
folder=research/company-outlook/cycle-6
(cd "$folder" && sha256sum --quiet -c checksums.sha256)
./.venv/bin/python -B "$folder/replay.py"
```

Add either or both options for the archived public documents and two tests of the English and Hebrew viewer in Chrome.

```bash
./.venv/bin/python -B research/company-outlook/cycle-6/replay.py --sources --browser
```

The run used Python 3.14.4, NumPy 2.5.4, httpx 0.28.1, websockets 17.0 and Google Chrome 157.0.8103.38. Preserve the earlier research folders. The worktree was based on `dcd745e31de33ef69f30dce3e9dd9620b49748a3` and already included local changes. That commit alone is insufficient. The [method inventory](protocol.sha256) identifies the exact application files, source inventories, earlier research dependencies and rules. The [application harness](../cycle-2/engine.py) uses an isolated temporary directory, example configuration, mocked stores and in-memory reports with saving disabled.

The additional source checks require the original public archives under `.runtime/f011-cycle2` through `.runtime/f011-cycle6`, including the prospective subdirectory of cycle 3, the cycle 5 rejected response, and the relevant event and financial archives in `.runtime/f011-cycle4-events/forward`, `.runtime/f011-cycle6-events` and `.runtime/f011-cycle6-finance`. Preserve the retrieval receipts alongside them. Running a new collection today could return different files.

## Sequence on 12/12/2026

| UTC | Locally recorded step |
| --- | --- |
| 21:01:13 | [Quarterly sales plan](events/method.utc) |
| 21:01:20 | [Annual financial hypothesis](finance/diagnostic.utc) |
| 21:05:00 | [Raw simulations and expected results](controls.utc) |
| 21:06:56 → 21:07:00 | [Historical sales predictions](events/predictions.utc) then [initial comparisons](events/results.utc) |
| 21:08:03 | [Holiday-quarter plan](events/forward/method.utc) |
| 21:08:47 → 21:08:48 | [Annual design](method.utc) then [two prospective comparisons](shadow.utc) |
| 21:09:44 | [All historical annual predictions](forecasts.utc) |
| 21:10:14 → 21:10:21 | [Early annual results](early.utc) then [final annual results](final.utc) |
| 21:11:01 | [Three pending holiday-quarter forecasts](events/forward/forecasts.utc) |
| 21:11:55 | [Correction for currency scope after grading](events/scope.utc) |
| 21:12:55 → 21:13:01 | [Separate interim plan](interim/method.utc) then [predictions](interim/forecasts.utc) |
| 21:13:11 → 21:13:14 | [Early September results](interim/early.utc) then [final September results](interim/final.utc) |

These hashes and timestamps are local records without external attestation. The archive contains full filing histories. The annual code selects original accessions by the historical cutoff and locks both periods before extracting results. Some outcomes had already appeared as baseline inputs. The sensitivity analysis counts that exposure, including failed attempts. The SEC has reprocessed its historical files, so the dated reconstruction cannot guarantee an exact historical database vintage. The earlier studies informed the choice of the test. All results here are now known.

The quarterly guidance exercise needed historical actuals to predict subsequent quarters. The [sales review](events/README.md) describes the prior availability of periodic reports, the later eBay exclusion and the original comparison. The [September test](interim/protocol.md) was specified after observing the annual sample size, using different outcomes and earlier groups. The exploratory subtraction of January–March from known annual results came later. None of these supplemental tests can promote an annual model.

## Trace a forecast

1. [Sampling](sampling.csv) accounts for 49,957 baseline rows, including 3,507 usable only as possible peers and 46,450 target attempts. The [source inventory](sources.csv) contains 61 quarterly submission files and 8,841 identified SEC Company Facts responses. Of 8,842 requested companies, 7,862 had reusable files. The shared rate-limited collector accepted 979 of 980 additional requests. Three responses for Flora Growth, CIK 0001790169, lacked the required identifier, consistent with the [earlier rejection](../cycle-5/rejected.csv). The 2023–25 attempts stay excluded. No financial amount came from these responses.
2. Keep identifiers as text, including leading zeros. Join annual files on `year` and `cik` within phase. The historical `year` code is YYYYMM for the June or December window. Both seasons share one `calendar_year` in annual resampling. The `early-` and `final-` baseline and actual gzip files hold JSON lines with dates in ISO format and amounts in unscaled USD. Trace accession, fiscal dates and fact concepts for the target and each original peer. The `attempts` files include missing measures and exclusions. The `extra-` predictions and grades use a separate peer pool and share the source extracts.
3. In the [primary](annual-review.csv) or [additional](additional-review.csv) table, compare `v6`, `persistence`, `neutral` and `change_persistence` with `actual`. The `change_spread` is the company’s annual change in net margin less the median peer change in percentage points. The earlier `change` rule checks v6 directly. The `change_conflict` field flags changes to repetition, while `changed_call` compares with v6. Keep missing grades out of accuracy. The contrast tables specify the reference. Multiply differences in accuracy by 100 to express them in percentage points.
4. The `unseen_group` flag requires every outcome accession to be absent from earlier studies’ annual inputs. The `unused_group` flag also excludes this study’s inputs. The `off_calendar` flag marks April–August roster ends. Presence in the June 2026 roster is descriptive only. The `new_coverage` flag marks calls lost if the closest sales matches are chosen before checking completeness. See [coverage](coverage.csv) and [subgroups](final-subgroups.csv).
5. The [quarterly sales comparison](events/scope-paired.csv) uses sales in USD millions and the corrected scope. Its inputs and the [quarterly statement extracts](interim/sources.csv) are separate. The [April–December check](interim/transfer-inputs.csv) uses USD. Do not combine those outcomes with annual grades or add them to application history.

## Economic releases

The [recorded conditions](conditions.csv) link each release to the original observation. June uses May unemployment and the most recent policy decision by month-end. December uses November unemployment and the December decision. After grading, we [checked the text of all 50 releases](conditions_check.py) and recorded [source hashes](conditions-archives.csv). The 13 June labor releases were retrieved for this additional check. Twelve June policy releases and all 24 December releases match the earlier file hashes. The archived HTML for the [16/06/2021 decision](https://www.federalreserve.gov/newsevents/pressreleases/monetary20210616a.htm) was unavailable locally. The newly retrieved page differed in bytes from the earlier receipt and confirmed the recorded 0.25% ceiling. Both hashes remain visible. No forecast or subgroup changed.

## Checks performed

```bash
./.venv/bin/python -m pytest -q -rs --disable-warnings -o cache_dir=.runtime/f011-cycle6/regression/full.cache
```

The single full run exited successfully with 5,947 passed, one opt-in local AI check skipped at `tests/test_risk_chat_independent_qa.py:92`, and 5,678 warnings in 980.89 seconds. The log is in `.runtime/f011-cycle6/regression/full.log`. [Independent QA](qa/README.md#reproduce) reported 226 passes before its shell received SIGTERM after the summary. A narrower run of 39 checks exited normally. These tests overlap the full run. They use isolated data for saved history, legacy migration, retries, validation and both interface languages. No production account or history was accessed.

The [viewer check](report/check.py) exercises 96 combinations of language, period, filter and width from 320 to 1,280 CSS pixels. The test expectation for 13/32 was corrected to match browser rounding at 40.625%. No score changed. [Independent viewer checks](qa/offline.py) cover 64 combinations, keyboard use and right-to-left text. Both use emulated Chrome viewports. No physical phone or assistive technology was tested.

## When results arrive

Both FY2026 groups were recorded on 12/12/2026. The original follow-ups reject same-day refreshes. On a later date with new filings, run each original check and its two research comparisons separately.

```bash
./.venv/bin/python -B research/company-outlook/cycle-2/followup.py --refresh
./.venv/bin/python -B research/company-outlook/cycle-5/shadow.py --compare original
./.venv/bin/python -B research/company-outlook/cycle-6/forward.py --compare original
./.venv/bin/python -B research/company-outlook/cycle-3/settle.py --refresh
./.venv/bin/python -B research/company-outlook/cycle-5/shadow.py --compare screened
./.venv/bin/python -B research/company-outlook/cycle-6/forward.py --compare screened
```

The original 95 and separately screened 50 use different sales requirements. Review the dated snapshots under `.runtime/f011-cycle2/followups/` and `.runtime/f011-cycle3/prospective/followups/`. The comparison scripts read complete snapshots under the original rules and check dates and hashes. Both returned no later snapshot on the recording date. Never count repeated checks or multiple methods as new observations. Leave missing, late and conflicting FY2026 outcomes ungraded through the deadline of 06/03/2028.

For the two groups of three quarterly forecasts follow the [software instructions](../cycle-4/events/forward/README.md) and [holiday-quarter instructions](events/forward/README.md#when-results-arrive) individually. Use first releases through 31/03/2027 and original filing confirmation through 30/04/2027. Record new evidence separately and retain the original amounts and dates. No schedule was started.
