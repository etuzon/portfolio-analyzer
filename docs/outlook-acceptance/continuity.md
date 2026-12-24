# Checking for gaps in collection

**24/12/2026 UTC · 🛑 Blocked for live operation.** Independent oversight needs to verify all 151 active calls and their frozen peers back to each recording. Ask the standing custodian for dated proof of duty coverage, attempts, original receipts, incidents and independent copies. Assign a separately authorized alternate wherever proof is missing. Keep the original gap on record. No live evidence was inspected here.

The [public schedule review](validation-24.md) and [local preflight](preflight-24.json) cannot settle these questions. Preserve the two [incident timelines](incident.md) and earlier backups. Development owns remediation and repeat acceptance after independent clearance. The [site checks](activation.md#7-deployment-acceptance-checklist) remain open. No collection, grading, model change, Cycle 31 or deployment was started.

## Capacity decision before 01/01/2027

Do not rely on a 60-second sweep for the January workload. In an isolated exercise, 607 invented SEC sources with perfect reuse across overlapping annual and Q4 orders took 67.44 simulated seconds at nine requests per second, with zero latency and no older pages. A second exercise assigned one history page to each source and 150 ms per response. The next sweep took 182.10 simulated seconds. Every source completed, yet **all 607 exceeded the illustrative 180-second gap**. These are controlled examples for a subset of work. Live response times, shared quota and actual overlap are unverified.

The infrastructure lead should measure full sweeps including other users, feeds, prior obligations, attachments, retries and recovery under the actual shared limit. Verify independent fallback coverage for any shortfall. Do not relax deadlines, skip history or increase provider limits. Check the [source and monitoring procedure](season-operations.md) and preserve the pre-January obligations even if January preparation fails.

## Independent operator procedure

Only authorized custody operators should use [the checker](../../collector/continuity.py) on an isolated host. Keep operational controls, journals and results outside this repository, the dashboard and AI tools. Do not mount a live spool or activate a second writer.

1. Witness the latest completed batch number and head against the independent checkpoint. Record outstanding queue entries and the UTC cutoff separately. Use a private read-only snapshot at `/snapshot` with only `batches/` from genesis through that head. Require the audit account alone to have access. Do not include source objects, proof files, credentials or vault access.
2. On a separate authenticated read-only control mount, supply the original blinded `/control/orders.json` and a confined `/control/continuity.json` with exactly the fields below. Oversight authenticates the controls and reconciles each order with the original roster, recording instant, frozen peers and independent alternatives. The program cannot establish those facts.
3. With networking disabled, run `python -B -m collector.continuity` in the custody image, overriding its normal entrypoint. Do not use the application container. The image must include the calendar at `collector/calendar.json`. Keep the audit host clock synchronized. Do not send operational output to the application.
4. Record the aggregate result and cutoff in the restricted duty record. Reconcile gaps against the independent observer, shifts, original attempts, delivery alarms, dated receipts, time proofs and both vaults. Check each announcement and periodic deadline independently. After a failure, retain the snapshot, resolve the cause and repeat on another witnessed copy. Never replace a missing first publication with a later one.

| Control | Required value |
| --- | --- |
| `purpose` | `independent-continuity-v1` |
| `valid_from`, `valid_until` | UTC instants ending in Z. The audit must run within this interval, excluding its end. |
| `as_of` | Witnessed UTC cutoff ending in Z, no earlier than the last included event and no later than the audit clock. Historical results describe that cutoff only. |
| `sequence`, `head` | Positive integer batch number and independently authenticated SHA-256 head for that exact snapshot. |
| `orders_sha256` | Independently authenticated SHA-256 of the exact original order file. |
| `gap_seconds` | Positive whole seconds from the applicable monitoring agreement. Do not increase this value to clear warnings. |

## Interpreting the result

Exit 2 means review required. An invalid snapshot or authority returns only a fixed warning and `coverage_verified=false`. A valid report gives UTC and aggregate counts. Exit 0 means no indicated timing exceptions within that snapshot. **Coverage always remains unverified.** A historical snapshot cannot prove present operation.

- `orders_due` counts supplied orders that have opened by the cutoff, including closed windows. These are not forecast counts. `missing_source_classes` counts absent SEC sources by opened window and absent issuer feeds for the two guidance windows. One order per class can satisfy this narrow check while omitting many peers.
- `orders_without_complete_scan` counts due orders lacking an in-window completed scan. `orders_over_gap` counts orders where the interval exceeds the budget between successive root receipts or completions, from opening to the first, from the last to cutoff or close, or from a root receipt to scan completion. Only successful scans completed before the exclusive close advance these clocks. Reused reads retain their first receipt. An interval exactly equal to the budget does not exceed it.
- `incomplete_scans`, `unfinished_root_reads`, `scans_crossing_announcement`, `scans_crossing_close` and `alarms` are historical event counts. They can overlap. The crossing counts concern completed scans. Alarms include scheduled deadline reminders. Reconcile them individually even after a successful retry.
- The checker inspects linked batch metadata. It does not open original documents, verify receipt authenticity, validate releases, infer a complete inventory or certify staffing. Empty feeds can pass timing checks. Missing or uncertain outcomes remain pending while open and ungraded at close.

## Reproduce locally with invented inputs only

From the repository root run `./.venv/bin/python -m pytest -q tests/test_season_continuity.py`. The examples exercise the collector with a synthetic clock and transport. For the broader rehearsal use the [focused commands](season-operations.md#verification-and-release-boundary). No production parameters are needed.

## Current local source package

The [12-file source archive](../../.runtime/outlook-continuity.SeD9SYMr/collector-source.tar.gz) supersedes the 22/12/2026 package for this review. The files matched the working sources byte for byte. The package adds the offline diagnostic and requires integer sequence and format fields in the shared batch reader. It contains no site settings, operational evidence or credentials. Reproduce the digest with GNU tar and gzip from the repository root.

```bash
tar --sort=name --mtime='UTC 1970-01-01' --owner=0 --group=0 --numeric-owner -cf - \
  collector/{Dockerfile,Dockerfile.dockerignore,__init__.py,continuity.py,journal.py,monitor.py,plan.py,service.py,sources.py,vault.py,watchdog.py} \
  docs/outlook-acceptance/calendar.json | gzip -n | sha256sum
```

Expected SHA-256 is `f39b9ed40b421397f5cf35cc0f4f14fe35c5a5de2ff5e6f57f7babb101823e2a`. This checks local package identity only. Independent review, dependency control, installation and witnessed staging are still required.

## Local verification on 24/12/2026

The final focused pytest run passed 524 tests with 70 datetime deprecation warnings. This included the whole-season rehearsal and the Hebrew interface audit. The full repository suite and live site were outside the run.

```bash
./.venv/bin/python -m pytest -q tests/test_season_*.py tests/test_review_outlook_v5.py \
  tests/test_outlook_{incident,operations,custody,monitor,monitor_ui,validation}.py \
  tests/test_monitor_{release_drill,lifecycle,publication_qa}.py \
  tests/benchmark_outlook_season.py tests/test_hebrew_interface_audit.py
```

Independent QA identified two defects. The first lost a valid response when one feed's next page became another feed's root. The second accepted inconsistent response and batch metadata in a newly pinned snapshot. Both passed independent retesting. The separate 230 checks overlapped the focused run and included synthetic cases and English and Hebrew Help at 320 and 1,440 pixels. The public preflight returned exit 2 as expected. Seven settings were unspecified, six live checks unverified and six decisions reserved for independent human review.
