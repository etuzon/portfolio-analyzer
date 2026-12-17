# Independent QA · Company Outlook readiness

**Independent verdict · Ready for the tested local software scope.** Development resolved the three evidence defects below. The final focused run passed 274 checks, including all 26 publication and longitudinal cases. A separate fresh-process restart test passed. No unresolved software defect remained in this scope.

**🛑 Blocked · Operational readiness is incomplete.** The coordinator reported a separate UX helper import outside pytest that attempted runtime initialization and encountered a read-only write failure. A test import guard was added. This QA phase did not inspect runtime state and cannot certify absence of side effects. The development owner must coordinate authorized incident review and the [operator checks](runbook.md) before any deployment decision. Changes are local. No release or operational sign-off is granted.

**17/12/2026 UTC · Local working tree.** The review used the current, uncommitted application and test files. The baseline is the maintained [annual v6 contract](../../.agents/skills/company-outlook-model/SKILL.md#prospective-validation). A comparison against the Git tip alone would include earlier v5 work and would misidentify this change. No new predictive evidence was created.

## Independent acceptance checks

I used isolated pytest runs under [the test guard](../../tests/conftest.py). The application handled disposable storage. All signers, delivery roots, report timelines and new financial records were synthetic. I used public planning documents and packaged, already exposed history. I did not inspect private settings, production state, sealed registrations or protected outcomes, request real filings, launch research, provision authorities or deploy.

| Risk | Tested evidence and result |
| --- | --- |
| Evidence and issuer continuity | [Publication regression](../../tests/test_monitor_publication_qa.py) and [lifecycle](../../tests/test_monitor_lifecycle.py) exercise authenticated issuance and evaluation, revised periods, missing originals, provider failure, delisting, changed CIK, currency and accounting basis, stub periods, late or conflicting evidence, retries and incomplete peers. A recovered first filing can settle a case. Unsupported evidence earns no hit. |
| Loss or duplication | [Monitor checks](../../tests/test_outlook_monitor.py) exercise competing grades and reviews, deletion, replay, recovered scans, import-only rows and conflicting restores. The first terminal grade survives. An opaque synthetic application backup restored the monitor snapshot and required a new session. Revoked, disabled or transferred schedules stopped subsequent checks. |
| Research custody | [Public windows](../outlook-custody.md), [signature tests](../../tests/test_outlook_custody.py) and [release drill](../../tests/test_monitor_release_drill.py) cover 30 calendar entries, 29 releasable windows and all inclusive UTC boundaries through 01/01/2029. Missing authority, invalid signatures or counts, conflicting deliveries, partial receipts, writer interruption and recovery were exercised. No inbox reads on dashboard requests. |
| Annual gate and comparisons | The [numerical tests](../../tests/test_monitor_financial_audit.py) independently recompute 45 historical model summaries and 36 matched contrasts, including intervals, cluster omissions and multiple testing. I reran those checks against packaged rows and separately checked synthetic live and shadow metrics. My run excluded the nine source-CSV tests. The [financial review](financial.md) covers those additional source comparisons. |
| Interaction and access | [Browser tests](../../tests/test_outlook_monitor_ui.py) exercise the authenticated read-only snapshot, bilingual navigation, chart values and keyboard activation, filtering, source detail, retry, sign-out, stale responses and denied access. An unauthenticated read failed and a Viewer could only read. Six additional one-off Chromium journeys checked the effective 390, 820 and 1,440 px widths in English and Hebrew, font readiness, all five sections via Enter, active-state feedback, visible control names and horizontal containment. See [screenshots and limits](ux.md). |

## What the synthetic numbers establish

In the [six-year test](../../tests/test_monitor_publication_qa.py), equal complete reported inputs gave a score of 50 and a neutral call. Across the 2026–2031 origins, the first five outcomes were neutral, neutral, positive, neutral and positive. The sixth remained pending. Thus the observed accuracy was 3/5 or 60%, coverage was 5/6, and the 95% Wilson interval from solving (3 − 5p)² = 1.959963984540054² × 5p(1 − p) was 23.07–88.24%. The neutral class had three true positives and two false positives. Positive recall was zero. Negative recall and balanced accuracy were unavailable.

The neutral benchmark and the frozen prior-year control matched v6 on those same five outcomes. Each paired difference was zero, with one unresolved agreement. Only one issuer group was present. No crossed interval or adjusted significance was available. The latest observed year weakened from 100% to 0%, triggering investigation only. Two reviews per day over 93 additional dates left exactly 90 distinct recent days on display. The stop after Cycle 30, stagnation eight, no promotion and no replication remained intact.

The independent public total is 409 + 1,702 = 2,111 across 15 + 127 original panels. The simulated handoff withheld one per panel, yielding 1,969 descriptive grades. Two releases covering the same 181 supplemental issuers added no trials. Their FY2026 prerequisite had no release. In a separate Q1 drill, one absent peer and one late original left 27 of 29 gradable. The service ignored the envelope before the close on 30/06/2027. The verified tally appeared on 01/07/2027 with nine correct outcomes. Signatures and synthetic counts cannot prove independent acquisition, source completeness, ownership separation or future performance.

An accuracy of 27/30 fails on the Wilson lower endpoint. At 28/30 the arithmetic passes. A 37/42 result also fails despite a lower endpoint displayed as 75.00%. Neither passing the arithmetic nor receiving a signed handoff restarts research or authorizes a model switch.

## Reproduced failures

1. **A changed annual start displaced the original.** Issue a neutral forecast on 01/06/2026 with sales of 100 and net income of 10 for each member. The first report on 15/02/2027 gives one member sales of 120 and income of 24 for the year ending 31/12/2026. On 10/03/2027 a later version moves the start from 01/01 to 02/01 and reports 100 and 10. All eight combinations of SEC or generic inputs, target or peer, and forward or reverse input order initially counted a false neutral hit. After the development correction, the original target gaps were +20 and +10 percentage points. A single changed peer gave −10 and −5 points. All eight correctly recorded a miss. Four additional cases withheld the grade until the missing original was restored and preserved the later filing separately.
2. **Quarterly evidence counted as annual.** In a generic annual response, mark an otherwise matching amount as `form=10-Q`, `period=Q4` or `fp=Q1` without supplying a start date. Repeat on the target, one frozen peer and prior sales. All nine combinations initially scored 100 against a neutral forecast. An explicitly quarterly amount is inadmissible even when the provider was asked for annual reports. After the correction all nine withheld credit. The two initial isolated reproductions also passed in the guarded pytest runtime.
3. **Conflicting evidence disappeared on save.** During registration alone, label either the current or previous statement of the target or one peer as `10-Q`. Supply clean annual data during the following check. Initially all four combinations earned false validation credit because the saved baseline lost the conflict marker. On independent re-test all four retained the neutral v6 score of 50 and contributed zero validation outcomes, zero matches and zero shadow pairs. The gate reserves the original decision before excluding it, preventing a clean retry from displacing the first forecast.

## Capacity and recovery

I reviewed the [coordinator’s load harness](../../tests/benchmark_outlook_monitor.py) and its recorded measurements. The reported evaluation rates below use **newly evaluated** records divided by the evaluation time at each increment. A cumulative record count would overstate throughput. The three simultaneous reads matched the original bytes. The two invocations of the periodic job persisted a single daily review. This exercises the callback and idempotence in a local process, without establishing real-time scheduler availability.

| Total | New evaluations | Evaluations/s | Cold / warm response, s | Longest of three warm reads, s | Browser / drill-down, ms | Peak process GiB | Storage MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10,000 | 10,000 | 475 | 2.51 / 0.13 | 0.23 | 131 / 60 | 0.77 | 95.7 |
| 50,000 | 40,000 | 419 | 8.42 / 0.29 | 0.52 | 296 / 97 | 1.97 | 477.7 |
| 100,000 | 50,000 | 536 | 16.01 / 0.53 | 0.94 | 510 / 118 | 3.76 | 955.2 |

Browser times measure an already produced response over local loopback through the next rendered frame, separately from API computation. Memory is the test process high-water mark, including the client. The 100,000-row response expands to 212.3 MiB. Cold reads, repeated invalidation, memory headroom and recovery are material sizing risks. No production response budget, live provider throughput, browser memory or physical touch device was tested.

The normal synthetic full-backup API exercise used a small volume and checked restoration of a deleted miss, review history and reauthentication. The larger test requires an offline operator snapshot because the expanded web import cap is 512 MiB. Its first compact fixture occupied only 500,064,256 bytes and did not exercise the intended over-limit recovery path.

The [revised synthetic volume rehearsal](../../tests/benchmark_outlook_recovery.py) held 848,007,168 bytes. The coordinator’s run recorded 0.21 seconds to take the snapshot and 16.30 seconds to restore, reopen and read the response, including 0.19 seconds for the restore copy. The API reproduced the original response bytes and 66,666 matches on 100,000 cases. Local copy speed cannot be assumed for off-site recovery. See the [operational controls](runbook.md) for independent inventory checks, the separate release archive and the quiescent restore requirement.

## Test scope and reproducibility

Run under the repository test guard from the project root. The release drill launches child interpreters with only temporary public signing data for process interruption and restoration. It has no access to the real signing environment.

```bash
./.venv/bin/python -m pytest -q --disable-warnings --tb=short \
  tests/test_outlook_custody.py tests/test_monitor_release_drill.py \
  tests/test_monitor_lifecycle.py tests/test_monitor_publication_qa.py \
  tests/test_outlook_monitor.py tests/test_outlook_monitor_ui.py \
  tests/test_monitor_financial_audit.py tests/test_outlook_evidence_v6.py \
  tests/test_outlook_scoring_v5.py tests/test_sec_financial_periods.py \
  -k 'not warning_and_quality_from_signed and not magnitude_common_support and not peer_decisions_and_grades and not disjoint_questions_and_ungraded'
```

The final invocation completed in 127.60 seconds with 274 passed, nine deliberately deselected and 92 warnings. The source-CSV checks were outside my direct review scope. No selected tests were skipped. The financial and UX runs overlap with this total.

I separately ran the [restart test](../../tests/benchmark_outlook_restart.py) using `./.venv/bin/python -m pytest -q --disable-warnings --tb=short tests/benchmark_outlook_restart.py`. It passed in 7.41 seconds. Two fresh processes with network connections blocked started the application against one disposable installation. Both activated the review job, with 24-hour recurrence, one instance, coalescing and one-hour misfire grace. Both denied anonymous reads. The authenticated response after restart retained the one miss and one daily review without promotion or releases. These process checks cannot establish long-term availability.
