# Independent acceptance review · F-011 and F-012

**🛑 BLOCKED · 17/12/2026 UTC.** Production acceptance is incomplete. The application administrator and an independent security reviewer must resolve the [runtime initialization incident](incident.md) against a trusted pre-event baseline. Development owns any remediation and the affected acceptance rerun. Independent custody and site recovery also lack witnessed evidence. The changes reviewed here are local. I did not authorize or perform a deployment.

| Decision | Evidence and remaining gate |
| --- | --- |
| Software | The focused local checks below passed after development corrections. This covers the tested synthetic workflows. The coordinator owns the complete regression and capacity record. |
| Runtime integrity | **Blocked.** Three different simulated histories reached the reported loan failure. Reconcile actual configuration access, exposure, storage effects, sidecars and journal continuity under independent human control. |
| Independent custody | **Unverified.** Oversight must verify separate principals and alternates, authority and possession, pre-outcome commitments, every ordered cell, disclosures and independent inventory continuity. |
| Infrastructure | **Unverified.** Operators must witness effective mount isolation, time, TLS, permissions, provider access and throttling, one scheduler, alerts, approved budgets, off-site restore and rollback on intended infrastructure. |
| Reporting season | **Coverage unverified.** Oversight must confirm the six guidance and 145 annual calls already running and evidence preservation for all fixed openings from 01/01/2027. The original clocks continue. |
| Deployment | **Blocked.** Require incident closure, reconciled registrations, witnessed custody and staging, fresh acceptance, explicit release authorization and the repository's release checks. |
| Predictive validation | **No new credit.** No live rate measured. Retain annual v6, the Cycle 30 stop and all 2,111 pending calls. No challenger, further campaign or promotion was approved. |

## Independent checks

I derived the expected populations and deadlines from the [earlier settlement order](../../research/company-outlook/cycle-12/history.md#the-original-settlement-order), [Cycle 12 public plan](../../research/company-outlook/cycle-12/forward/README.md) and [supplemental handoff](../../research/company-outlook/cycle-13/handoff.md). The [signed delivery protocol](../outlook-custody.md), [annual gate](../../.agents/skills/company-outlook-model/SKILL.md#prospective-validation) and [prior review](../outlook-readiness/README.md) set the acceptance rules. The [prior test record](../outlook-readiness/verification.json) identified two intermittent failures to replay.

| Risk | Observed behavior |
| --- | --- |
| Unintended initialization | [Isolation tests](../../tests/test_outlook_incident.py) rejected standalone helper imports before application initialization, lookalike paths, a replaced or symlinked root and reintroduced settings. The recording double simulated failure during WAL setup, failure at revision insertion and completion of the first context before the same loan error. None reached normalization or authentication. This cannot reconstruct the actual event. |
| False clearance | The comparator handled 17 synthetic groups. Unknowns stayed unknown, differences remained visible and even an all-match input required human verification. A valid space-padded 8,192-byte input succeeded and 8,193 bytes failed. Duplicate fields, invalid encodings and malformed inputs did not echo the submitted values. |
| Premature or duplicate release | The [calendar](calendar.md) and templates matched the public counts. The 15 earlier panels total 409, the 127 later cells total 1,702 and the eight original Q1 2027 series total 241. I tested all 30 entries at UTC−08 and UTC+03, including one microsecond before and exactly at the next UTC midnight. Only 29 keys could release. Both supplemental tallies add zero trials. The FY2026 supplemental base never released. Exact retries added nothing. |
| Signed evidence | [Custody](../../tests/test_outlook_custody.py) and [release drills](../../tests/test_monitor_release_drill.py) rejected wrong signers, out-of-order or future proofs, extra or duplicate fields, bad counts, incorrect pin or ordinal order, links and conflicting retries. A valid padded envelope of 131,072 bytes was accepted and stored canonically. One more byte was rejected. No dashboard inbox ingestion occurred. |
| Quarterly timeline | The invented 29 groups had one missing peer and one late original. Comparing the repeating three forecast classes with the four outcome positions on the remaining 27 gives nine matches. No amendment rescued either exclusion. The signed tally failed one microsecond before the simulated 12:00 UTC signature on 01/07/2027 and succeeded at that instant. |
| Recovery and accountability | Competing writers reserved one tally. Writer exits at each hard-link step, interrupted sync, exact replay, damaged and partial archives and a fresh process after restore were exercised. A missing pair could vanish from the application without a local error. The independently pinned synthetic inventory caught its loss. Matching empty sets left signed-pair verification unknown. Operators still need an authenticated current off-host checkpoint. |
| Authorization and availability | Anonymous monitor reads failed. An authorized Viewer could read with no-store caching and could not start scans or change schedules. Missing CSRF, revocation, disabled and transferred schedules prevented unauthorized work. Retries preserved a dismissed alert. Simulated 403, 429, 503 and timeout responses did not populate a successful cache entry. Recovery used a new request. |
| Native and shadow results | [Six simulated origins](../../tests/test_monitor_publication_qa.py) produced three hits in five grades with a sixth pending. Neither shadow results nor 29 signed summaries changed the denominator. Two reviews on each of 93 successive dates left 90 distinct daily entries. Decline led to review only. The unrounded Wilson lower endpoint of 74.999610% at 37/42 failed. Even the synthetic 28/30 pass did not promote or establish replication. |
| Browser and restart | English and Hebrew monitor fixtures exercised keyboard navigation, filtering, stale response rejection, retry and denial at desktop, tablet and narrow widths. These were disposable Chromium sessions with synthetic or isolated API responses. The [two-start test](../../tests/benchmark_outlook_restart.py) retained the same miss and one review, required authentication and scheduled one recurring job. The [small opaque backup](../../tests/test_monitor_lifecycle.py) recovered the negative grade and required a fresh login. |

## Findings returned to development

The first independent probes identified the following issues. Development corrected them and added [maintained regression cases](../../tests/test_outlook_operations.py). I repeated the original reproductions after the corrections.

| Severity | Reproduction and initial result | Retest |
| --- | --- | --- |
| High | With fake Docker, loading the deployment helper left its wizard state at the host default. The path was identified by source review. No host state was examined to reproduce it. | The test now points to a disposable wizard root. An invalid synthetic marker failed there. The guard also clears inherited bridge and delivery overrides. |
| High | Set the scratch directory inside the synthetic handoff inbox and supply a positive space target. The filesystem probe wrote there. | It failed before publishing anything. The maintained checks also cover overlap with the archive and inventory directory. |
| High | Point the writable application data bind at the parent of the release root or the certificate bind at its inbox. The handover accepted the alias. | Both paths were rejected. In the fake handover the mismatch stopped before any mutation. |
| High | Hard-link the authenticated inventory into the synthetic inbox. The checker reported a match. | The checker refused the multiply linked inventory. The independent export must be read-only and single-link. |
| Medium | Give the SEC contact a dotted-only mailbox, a leading or trailing domain hyphen, or a reserved example subdomain. Malformed contacts passed. An invalid numeric option echoed its argument. | All five invalid contact cases failed and the argument parser returned a fixed diagnostic without the submitted marker. Format checks cannot attest delivery or permission. |

The fake-Docker rehearsal also covered opt-in mounts, a new plan, an unchanged current plan, a legacy migration, omitted settings, source disagreement and injected build, startup and health failures. The legacy rollback scenarios kept or restarted the old service. The generated private overrides were removed. A simulated successful response cannot establish actual Compose behavior, host mount identity, durability, restart integrity or rollback of a current installation.

The two [previous intermittents](intermittency.md) each passed three consecutive paired repetitions in separate pytest processes. Escape kept the banner closed after two rendered frames, focus survived and deliberate movement reopened the correct cached detail. Controlled workers exposed the expected published child IDs and security identities before and after out-of-order completion. Both checks also ran in the focused set. This does not establish the exact cause of the original failures.

## Execution record and limits

I reviewed the local uncommitted tree based on `dcd745e`, using Linux and Python 3.14.4. The tested SHA-256 prefixes were `82f7eeac61d6` for the incident utility, `3166b209bb3a` for preflight, `c3d693ad5ce3` for the deployment helper, `68fbe2230374` for the isolation guard and `bb04e244ca1b` for the custody verifier. These identify source files only.

The final maintained selection passed **232 tests**, with one deliberately deselected packaged-history comparison, no skips and 79 warnings in 93.41 seconds. This included all seven loan browser regressions following changes to the shared Chromium fixture. The [no-input preflight](preflight.json) reported three narrow passes for installed distributions, public package digest and calendar counts, seven unconfigured inputs, six unverified checks and six requiring people. My independent invocation exited 2 with deployment authorization false. No live settings were supplied.

An additional **67 temporary adversarial checks** passed after the corrections, with one warning in 1.66 seconds. These covered the individual UTC boundary cases, raw byte limits, simulated handover and rollback, malformed and conflicting inventories, redaction and the defect reproductions above. I removed the one-off test file after the rerun. The permanent regressions, focused set and coordinator's suite overlap. Do not sum their results.

```bash
PORTFOLIO_CODEX_DIR=/synthetic-disabled-bridge \
  ACCOUNTS_OUTLOOK_HANDOFF=/synthetic-disabled-handoff \
  OUTLOOK_RELEASE_DIR=/synthetic-disabled-release OPENBLAS_NUM_THREADS=1 \
  ./.venv/bin/python -m pytest -q --disable-warnings --tb=short \
  tests/test_outlook_incident.py \
  tests/test_outlook_operations.py \
  tests/test_outlook_custody.py \
  tests/test_monitor_release_drill.py \
  tests/test_monitor_lifecycle.py \
  tests/test_monitor_publication_qa.py \
  tests/test_outlook_monitor.py \
  tests/test_outlook_monitor_ui.py \
  tests/benchmark_outlook_restart.py \
  tests/test_parallel_research_qa.py::test_parallel_window_out_of_order_progress_and_branch_dependency \
  tests/test_banner_ranges_independent_qa.py::test_history_deduplicates_and_late_response_cannot_change_active_identity \
  tests/test_company_outlook_report_checks_qa.py::test_all_companies_are_checked_with_distinct_frozen_cutoffs_and_safe_partial_status \
  tests/test_company_outlook_report_checks_qa.py::test_manual_overlap_is_fenced_and_zero_forecasts_remain_an_honest_result \
  tests/test_company_outlook_report_checks_qa.py::test_schedule_persists_fires_with_in_app_deduped_dismissible_alert_and_fences_revoked_owner \
  tests/test_banner_ranges_independent_qa.py::test_keyboard_and_touch_can_read_detail_and_escape_closes \
  tests/test_banner_ranges_independent_qa.py::test_hover_ranges_dates_units_partial_missing_and_detail_layout \
  tests/test_monitor_financial_audit.py::test_unrounded_gate \
  tests/test_monitor_financial_audit.py::test_same_company_cik_arriving_on_retry_is_one_decision \
  tests/test_monitor_financial_audit.py::test_director_thresholds_trigger_review_only \
  tests/test_monitor_financial_audit.py::test_monitor_counts_one_frozen_case_even_with_a_shadow_and_multiple_references \
  tests/test_account_loans_frontend.py \
  -k 'not exposed_comparisons_match_published_denominators'
```

The packaged public history appeared in isolated monitor snapshots. I did not repeat the historical source-data audit, the 100,000-record drills, a real Docker inspection, authenticated deployment, provider requests, live collection, registration review, key ceremony or human incident investigation. I used no private settings, production stores, protected evidence or real delivery inputs. No research was started. The passing local tests cannot resolve any of those outstanding operational checks.

**Next gate.** Oversight verifies uninterrupted preservation separately and immediately. The administrator and independent reviewer document the incident disposition, then development repeats affected acceptance after remediation. Require independent sign-off on the intended environment before seeking any deployment decision.
