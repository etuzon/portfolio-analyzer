# Company Outlook production-readiness review

**17/12/2026 UTC · F-011 and F-012 · 🛑 BLOCKED**

The reviewed local software can register, evaluate and display the tested synthetic cases. **Do not deploy on this review.** A test helper attempted to initialize runtime storage outside the isolated test setup. An independent administrator must account for that access before the release gate can close. The service also needs independently staffed custody, verified publication sources and a recovery rehearsal on its intended infrastructure. No release was attempted.

**Research decision.** Keep production v6 and the stop after Cycle 30. Stagnation remains eight. Both authorized attempts are exhausted. This review awards **zero prospective observations**. No live validation rate was measured. A signed research tally, a favorable historical result or even a qualifying synthetic numerical result cannot authorize another cycle, promotion or trading.

**Time-sensitive action.** Oversight should verify coverage of the already running guidance and annual windows and independent preservation arrangements before **01/01/2027**. A software delay does not extend any deadline. The [calendar](../outlook-custody.md#release-calendar) distinguishes the first FY2026 and Q1 2027 evidence windows from the dates on which a signed summary may first be read.

## Evidence and ownership

| Work product | Scope |
| --- | --- |
| [Financial and statistical audit](financial.md) | Source reconciliation, confusion matrices, timing, errors, bias, uncertainty, multiplicity, missing evidence, independent financial signoff |
| [Independent QA](qa.md) · [test record](verification.json) | Adversarial reproductions, acceptance, full-suite totals, timing, checksums |
| [Capacity and recovery](performance.md) | 10k, 50k and 100k histories, concurrent responses, browser, scheduler, two-process restart and over-limit restore |
| [UX findings and 12 screenshots](ux.md) | English and Hebrew, keyboard, RTL, desktop, tablet and mobile |
| [Custody protocol](../outlook-custody.md) · [runbook](runbook.md) | Roles, calendar, pinning, signature chain, release acceptance, exceptions, incident ownership, backup and rollback |
| [Research Director assessment](director.md) | Earlier controls, contradictions, historical context, replication and stopping criteria |
| [Implementation guide](../outlook-monitor.md) | Dashboard operation, service boundaries, formulas and interpretation |

## Mandatory incident review

During Chromium debugging a UX agent imported the UI test helper in a standalone process. That bypassed the repository's pytest isolation. Its dependency chain imported `app.main`, reached configuration loading and constructed `LocalPortfolioStore` at runtime paths. SQLite rejected a schema write as read-only in `account_loans.initialize_schema`. This violated the no-agent-database-access safeguard. No application rows, configuration values or credentials appeared in the captured error. The error alone cannot establish whether private configuration was opened or what earlier initialization statements did. Runtime integrity remains **unverified**.

The helper stopped. No agent investigated the runtime files further. The UI and capacity helpers now fail before app imports outside the guarded test environment. The test configuration also clears inherited release paths, pins and SEC contact settings. Tests used disposable installations, synthetic reports and temporary test signers. No synthetic fixture was sent to the live service. These changes prevent the reproduced import path from recurring. They cannot establish the earlier process's effects.

**Owner and exit condition.** The application administrator and independent security reviewer must reconcile the incident using protected system audit logs and a trusted pre-review baseline, document access and any changes, and resolve any unexplained state under the incident procedure. The development lead owns containment and a clean repeat of affected acceptance after any remediation. Keep AI agents away from application databases and private settings. Even a clean technical rerun cannot supply this missing operational evidence.

## Coverage matrix

| Requirement | Local result | Remaining acceptance evidence |
| --- | --- | --- |
| Architecture, security and integrity | Audited issuance, journal, eligibility, authorization, caching, release verification, statistics and browser path. Corrected false credits, custody replay and access issues below. | Incident resolution, administrator validation of existing registrations and off-host continuity |
| Independent custody | Public ledger arithmetic reconciles 409 + 1,702 = 2,111 across 15 + 127 original panels. All 30 calendar entries and 29 releasable keys exercised. | Independent verification of actual locks, people, role separation, sealed membership and timing. No protected records opened for this review. |
| Registration through final result | Synthetic 2026–2031 decisions, amendments, absent peers, disputed evidence, outages, concurrent evaluation, signed releases, restart and restoration tested | Real collection reliability and each original reader remain external |
| Statistical verification | Independent reconstruction of 45 summaries, nine historical panels, 36 matched contrasts, 216 intervals and 180 omission ranges. Separate live, shadow and release checks. | Underlying historical provenance limitations, fresh outcomes and original replication tests |
| Dashboard | Bilingual Chromium verification at 390, 820 and 1,440 px, keyboard, filters, charts, drill-downs, evidence, refresh, failures and access | Physical devices, assistive technology, other browsers and deployed identity integration |
| Capacity and availability | Three measured sizes, large recovery, repeated reviews and real startup in separate processes | Approved latency, memory and recovery targets, actual provider throughput, multi-day availability and failover |
| Operational readiness | Runbook and exception workflow prepared | Named owners, witnessed approvals, alerts, signed inventory, staging restore and rollback |
| Final acceptance | [Engineering and finance evidence](verification.json) covers the reviewed local files. Research and deployment remain separate decisions. | Mandatory safeguard incident open. Production acceptance incomplete. |

## Defects and corrections

| Failure observed or risk identified | Correction and verification |
| --- | --- |
| Eight combinations of reporting order, target or peer and provider moved an original filing forward when the annual start changed. An actual miss could earn 100. | Keep the earliest disclosure for the fiscal end. Refetch at that date, preserve the revision and withhold inaccessible originals. All eight now retain the miss. See [publication QA](../../tests/test_monitor_publication_qa.py). |
| Nine quarterly target, peer or growth amounts mislabeled by an annual feed graded as annual. A later clean comparison concealed quarterly inputs in four more cases at issuance. | Reject inconsistent form, period and fiscal-period metadata even without a start date. Freeze target and peer conflicts, including the prior comparison. Exclude disputed inputs after reserving the first forecast. Original v6 scores stay visible. |
| Same-day competing disclosures, amendments, spliced comparatives, malformed dates or changes of basis could distort evidence. | Check filing identities, publication dates, accession, form, accounting and peer evidence. Carry conflicts only into the affected comparison. SEC normalization cache revision changed independently of v6. |
| Symbol-only registrations followed by a CIK, changed listing or mismatched peers could gain a second attempt or enter one view only. | Reserve aliases with stable registration order. Check identity, cohort, contract, dates and 120-day alignment at issuance and outcome. Reuse one eligibility decision. Verify terminal losses through deletion, retry, import and restoration. |
| Scheduled batches could continue after authority changed. Default SEC client identification lacked a production contact. | Recheck owner, schedule and permissions between cases and on recovery. Support an operator-approved public contact. Verify disabled, reassigned and revoked runs. |
| An interrupted archive or a removed envelope could lose the original acceptance decision. | Reserve a canonical digest before linking the signed file. Require both on reads, reverify signatures and reject conflicting retries. Test interruptions at both links and simultaneous writers. The off-host inventory remains essential. |
| Readers rebuilt statistics and repeated large payloads. | Reuse statistics by transactional revision and time boundary. Compress large directional resampling and shadow transport. Retain fresh authorization, custody and review checks. See [measured costs](performance.md). |
| Comparison scales, empty states, rationale, drill-downs and focus could obscure findings. | Added labeled axes, explicit denominators, keyboard year selection, filtered search, source context, refresh focus and localized retry. Updated bilingual Help and the maintained model skill. |

## Repository verification

The complete collection contained **6,188 tests in 337 files**. All files were assigned once to eight isolated pytest processes. Initial results on the final application were **6,185 passed, two failed and one skipped**. The two failures were outside the Outlook changes. The banner detail reopened after a redraw and a parallel research test observed one current security when two children had started. Both checks failed under concurrent load. A timing dependency is plausible and its cause is unproven. No unrelated code was changed. The optional bounded local AI acceptance in `test_risk_chat_independent_qa.py` was skipped by its own configuration.

**After reruns, 6,187 passed and one was skipped.** The two failed checks each passed three consecutive isolated repetitions. Both entire affected groups passed on the same code under reduced load, 768 and 971 tests. The reconciled total uses each file once and includes 5,747 warning reports across processes, including deprecated datetime calls. This was not a failure-free first run. The two intermittent checks remain a regression risk.

Independent QA passed 274 focused checks and the two-process drill. Finance passed 127 checks including nine historical source checks omitted by QA. Browser verification included 15 tests. These totals overlap the repository suite. The three opt-in performance and restart drills are separate. See [test record](verification.json) for the coverage reconciliation.

## Simulation and interpretation

- The [five-year HTTP run](../../tests/test_monitor_lifecycle.py) issued 2026–2030 forecasts. Two misses, including a corrected original, survived repeat evaluation. Three hits gave 60%. Removing one mock envelope withheld its tally on the next read without altering the native result.
- Independent QA repeated six origins through 2031 with five grades and one pending. Accuracy was 3/5, coverage 5/6 and the two-sided 95% Wilson interval 23.07–88.24%. With a single linked group, crossed inference was unavailable. Two reviews on each of 93 dates left the latest 90 days. A decline prompted investigation. Neither promotion nor replication was recorded.
- In the [Q1 drill](../../tests/test_monitor_release_drill.py), a pre-publication commitment fixed 29 invented groups. One missing peer and one late original left 27 grades and nine matches. Amendments did not substitute. No tally was accepted on 30/06/2027. The correctly signed aggregate appeared on 01/07/2027.
- The full calendar drill stepped immediately before and at each public boundary through 01/01/2029. It used synthetic ordinal partitions and signatures. One exclusion per original panel yielded 1,969 descriptive grades in that scenario. Two supplemental tallies on the same 181 issuers added zero trials. The FY2026 prerequisite had no release. All six dispositions were exercised. Neither the synthetic panel allocation nor the test signers establish facts about the real registrations.
- Delisting, changed issuer, delayed disclosure, missing peers, currency and accounting changes, stubs, contradictory statements and revised-only evidence preserved the attempted denominator. Recovery could admit a provable timely original. Invalid signers, altered counts and broken archive pairs withheld release. [Recovery details](performance.md#recovery) distinguish application startup, web backup, large offline restore and signed archive replay.

## Decision risks and production gates

**Selection and timing.** Missing reports, exits and unresolved controls can change apparent accuracy. Provider history can omit the first original, and issuer identifiers cannot detect every economic change. Dated historical rows without accession identities are weaker evidence. Prior deletion, conflicting historic inputs and losses before journal installation cannot be reconstructed automatically. Preserve failures, frozen peers and both sides of every comparison. Never rebuild a decision from later knowledge.

**Interpretation.** Pressure caught three additional serious cases but added 20 false alarms. The two-year quality gain of five hits can reverse on missing disagreements. The latest operating-profit sensitivity worsened mean absolute error by 3.69 percentage points. Q3 beat v7 by 16 hits on 744 common Q1 outcomes. No challenger qualified. The [financial audit](financial.md) distinguishes the [Wilson interval](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm) from clustered sensitivities and [Holm adjustment](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/p.adjust.html). Overlapping cohorts, repeated looks and exposed choices preclude a fresh prospective claim. The Director's review trigger can fire on a release with no grades, a mix shift or a single deteriorating origin. Treat these as requests for human investigation.

**Operational dependencies.** One trusted pin, a single scheduler owner, reliable UTC, service storage, independent role availability and first-publication capture are critical dependencies. A local receipt cannot detect destruction or replacement of both files by an administrator. Four signatures cannot prove four independent people. The application does not execute the protected original readers, certify independence, operate an off-host alert service or continuously discover amendments after a terminal grade. Complete the [runbook gates](runbook.md#5-deployment-and-rollback-gate) before release.

The opening and closing controller comparisons were byte-identical. The public backlog still identifies Cycle 30 and the stop. The scoring source matched its pre-review working copy. The exposed history digest was unchanged. No Cycle 31, Spirit reopening, production key provisioning, intentional production configuration change, commit, deployment or model promotion occurred. The work is local to the previously modified workspace. These checks establish no claim about runtime database state.
