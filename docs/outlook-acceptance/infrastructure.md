# Infrastructure acceptance and recovery

**Staging procedure for authorized administrators.** The [local result](preflight.json) has no site inputs. No production state, live filing, deployment, alert or service credential was used to verify site readiness.

## Preflight

Run from a trusted, reviewed checkout using its pinned virtual environment. The [checker](../../scripts/outlook_preflight.py) imports the public calendar and release verifier only. The default command never discovers service settings, contacts providers, scans the inbox or runs an application startup.

```bash
./.venv/bin/python -B -m scripts.outlook_preflight
```

For a **human-operated staging run**, use only approved public parameters, a quiescent release export and a separately authenticated [inventory export](custody.md#release-and-continuity-checklist). Never supply application backups, private settings, evidence paths, signing keys, credentials or case records. Keep reports under access control. The optional scratch probe writes and deletes a new temporary directory under an existing dedicated directory named `outlook-preflight-scratch`, on the same storage class as the planned archive. Keep scratch, inventory and handoff separate, outside the checkout, on trusted canonical paths without aliases, nested mounts or concurrent path changes.

```bash
./.venv/bin/python -B -m scripts.outlook_preflight \
  --contact "$ACCOUNTS_OUTLOOK_CONTACT" --sec-rate "$SITE_TOTAL_RPS" \
  --schedulers "$SCHEDULER_INSTANCES" --memory-mib "$AVAILABLE_MIB" --required-mib "$APPROVED_MIB" \
  --scratch "$STAGING_SCRATCH" --free-bytes "$APPROVED_FREE_BYTES" \
  --root "$ACCOUNTS_OUTLOOK_HANDOFF" --pin "$ACCOUNTS_OUTLOOK_PIN" \
  --inventory "$INDEPENDENT_EXPORT/inventory.json" --inventory-pin "$SIGNED_INVENTORY_SHA256"
```

The contact is public. Budgets, counts and contact are declarations. Verify them separately under load. Use a positive integer whole requests/second ceiling, one scheduler, and site-approved memory and free space including recovery reserves. The archive check uses actual UTC, compares the supplied checkpoint against every expected pair and rejects unexpected names. It verifies all four signatures, canonical bytes, receipt, digest and signing time against the inventory cutoff. A restored pair missing both files can only be detected with a complete independent inventory. A match to an empty inventory verifies zero signed pairs. Check freshness, authenticity and completeness externally. The checker provides no override for time, no signing and no publication path.

| Status | Meaning and next action |
| --- | --- |
| PASS | Only the named test ran and passed. A declared budget comparison does not measure the host. |
| FAIL | Supplied prerequisite failed or is incomplete. Stop, correct under authority and rerun. |
| NOT CONFIGURED | No input supplied to this run. This says nothing about the live configuration. |
| REQUIRES HUMAN VERIFICATION | Independent evidence or a named authority is essential. Obtain a witnessed decision outside the tool. |
| NOT VERIFIED | An integration, live property or dependent verification was not exercised. Complete it on the intended infrastructure. |

Exit 1 signals a failed check or malformed option, exit 2 leaves manual or unperformed checks. No exit authorizes deployment. Missing executable, dependency, malformed output, interrupted invocation or missing check means unverified. On 17/12/2026 the no-input run returned 2 with **3 PASS, 7 NOT CONFIGURED, 6 NOT VERIFIED and 6 REQUIRES HUMAN VERIFICATION**. The three passes were installed dependency versions, published history digest and public count arithmetic. No site check passed by implication.

## Provider and scheduler controls

* Market-data administrator chooses the approved primary and fallback chain in the existing market-data settings. Verify coverage, licensing, permitted destinations including redirects, timeout and dated issuer, peer, comparative, form, accession, period, basis and currency fields with a nonprotected staging case. The SEC provider is `sec_company_facts`. Its tickers and Company Facts calls use HTTP clients with 20-second timeouts. Provide a public organization and monitored contact via `OUTLOOK_SEC_USER_AGENT`. The development fallback is unacceptable for collection. Keep any vendor credentials in the authorized service configuration only.
* The [SEC access policy](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) specifies identification and a current maximum of **10 requests per second**. Apply an aggregate limit across workers, hosts, retries, crawlers and independent acquisition clients sharing the budget. Leave headroom, queue work and verify the limit with egress telemetry. The application has no organization-wide rate limiter. Confirm the same public identity or a separately approved identity for each actual client. The environment variable covers the facts and ticker adapters, not every external tool.
* [EDGAR submissions and XBRL data](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) are updated over time. Check older submissions pages and preserve originals independently. A current API response or retained cache cannot attest to first publication. Keep normalized `sec-periods-v5` rebuilds separate from raw history. On 403 stop and review identification and access policy. On 429 pause the shared queue and honor Retry-After. For timeout or 5xx use bounded backed-off retries with jitter and alert before loss of coverage. These are operator or gateway controls. Stop on conflicting identity, units or chronology. Record stale or missing evidence and recover only an admissible original. No silent change of provider basis, no automatic grade for a recovered connection.
* One service process owns the scheduler. Confirm one active instance after restart and failover, synchronized UTC and correct site timezone. In **Market Research → Company Analysis → Company outlook → Automatic report checks**, an authorized Admin or Operator configures the initially disabled daily, weekly or monthly report schedule and alarms. Test discovery separately from grading. Verify a Viewer cannot initiate changes. Test revoked, disabled and transferred ownership, alarm deduplication and an interrupted scan. Scheduled checks coalesce with one instance and a 60-second grace. Recovery rechecks the initiator and, for a scheduled run, enabled status and owner. Authority is checked between cases. An already executing case may finish.
* The separate Director review starts at application startup and repeats every 24 hours, one instance, coalesced, one-hour grace. It ingests closed authorized aggregates, records at most one review per UTC day and displays the latest 90. It does not backfill missed days, preserve original evidence or start research. Open **Validation and research** to check the last review. A read rechecks archive signatures, never the inbox.

| Watch and cadence | Response and proof |
| --- | --- |
| Each shift, before cutoffs and at each capture | Custodian compares source availability and dated receipts to active work orders. Page oversight immediately for lost coverage, missing originals, time drift or threatened deadlines. Record alternate independent capture or explicit gap. |
| Each run and daily | Operator checks scheduler owner, next fire, actual start and finish, counts, failure categories, outstanding retries and daily review. Investigate a missed expected run after its grace, concurrent owners, changed permissions, growing backlog or falling coverage. Reconcile before a controlled restart. |
| Every delivery, restart, restore and daily | Publisher and operator compare pending deliveries and expected accepts to independent checkpoints. On rejection, missing pair, invalid pin or differing counts, freeze publication and isolate the delivery. Retain the entire timeline. |
| Continuous host monitoring and each change | Infrastructure owner pages for clock, TLS, backup, disk, latency, memory or service health outside signed budgets. Test the external page and escalation to a named alternate without external test messages from AI. Keep delivery and acknowledgment evidence. In-app discovery alarms are insufficient. |

## Installation and sizing

The [deployment helper](../../scripts/deploy-accounts-manager.py) now supports explicit opt-in at the future, separately authorized release. The base Compose file by itself supplies none of these settings. Set the following in the **operator's release process** through deployment control. No settings were installed.

| Host setting | Service effect |
| --- | --- |
| `ACCOUNTS_OUTLOOK_CONTACT` | Passes the reviewed public contact as `OUTLOOK_SEC_USER_AGENT`. No secret. |
| `ACCOUNTS_OUTLOOK_HANDOFF` and `ACCOUNTS_OUTLOOK_PIN` together | Validates the public root and exact manifest pin. Binds only `trust.json` and `inbox/` read-only, `archive/` writable, under `/run/outlook-releases`. Supplies that canonical `OUTLOOK_RELEASE_DIR` and `OUTLOOK_TRUST_SHA256`. |

Always resupply approved values for an enabled installation. Omission, source or pin drift is a stop for reconciliation. The helper does not authorize a rotation or verify the off-host inventory. Do not bypass it by recreating an enabled service from the base Compose file. Inspect effective settings through approved administrative controls without logging environment contents. Verify no overlap with application state, secrets, bridge, backups, source tree or evidence mounts. Reject aliases, host submounts and untrusted ancestors. Confirm read-only denial inside the service and publisher isolation with synthetic files, including after reboot. [Docker bind mount semantics](https://docs.docker.com/engine/storage/bind-mounts/#use-a-read-only-bind-mount) require checking submounts separately. Test durable atomic hard links, file and directory sync, stable permissions and surviving power loss.

Use [synthetic measurements](rehearsal.md) for initial sizing. At 100,000 records allow for about 1 GB of measured local store, 223 MB expanded response and about 3.8 GiB measured process peak. These figures exclude some clients and site overhead. For a first growth estimate multiply anticipated additional native evaluations by about 10,000 bytes, then budget separately for retries, peer width, revisions, logs, raw reports, journal growth, temporary files, backups and concurrent old/new volumes. The 2,111 separate research calls do not automatically become native registrations. The independent evidence store needs its own measured bytes per full document bundle, version count, retention and redundancy. Approve thresholds from representative staging peaks plus headroom. Measure cold invalidations, three or more overlapping reads, low-memory clients, realistic network, sustained scheduling and failover. A local copy speed is no recovery guarantee.

## Backup, restoration and rollback

1. Before any change, after critical transitions and at the agreed recovery-point cadence, pause publisher, scans and **all** writers. Check that outstanding workers exited. Record the accepted external checkpoint, registration and grade totals including misses, deleted cards, review watermark, schedule owner and intervening events. Protect encrypted, versioned off-host copies of the quiescent full persistent volume and paired release archive. Protect matching configuration and TLS separately. Keep pin, custody originals, signers and inventory outside application backup control. Verify complete hashes against independently signed inventories. Time the full restore including retrieval.
2. Portable exports omit the journal. Inspect a trusted full ZIP before using the authenticated administrator restore path. Limits are **256 MiB compressed, 512 MiB expanded, 10,000 members**. An export can exceed import limits. Never split, truncate or relax the importer to force a restore.
3. For an over-limit installation restore the entire verified, quiescent volume including sidecars and permissions into a fresh isolated location. Keep the original immutable. Never copy selected live files. Restore the matching image and protected settings. Reconcile the release pairs into a separate root with an empty inbox and no publisher. Verify the pin and external inventory before starting. Block external egress and ordinary users during recovery. Startup itself can schedule work, so use a fenced recovery environment with no active production side effects.
4. A human administrator verifies integrity, revokes restored sessions and signs in anew. Reconcile the full journal, first decisions, misses, pending and deleted cards, chronology and accepted pairs with the checkpoint. Verify restart, interrupted-job owner rules, authorized read and anonymous denial, duplicate replay with no additional credit, daily review and no campaign or model change. Recover intervening events from independently verified sources. Require signed reconciliation and measured recovery time and data loss within site objectives before reconnecting users or publishers.
5. If image, health, version, source, authority, counts, archive, performance or continuity checks fail, stop publication and writers. Preserve the failed image, state and receipts for review. Restore the last known compatible image with matching verified state in isolation. The legacy handover can restart its old container on failure. A current-service rollback still needs operator control. An older binary may not record journal events. Keep writers fenced until the journal and every intervening event agree with the external checkpoint. Never discard newer history, remove volumes, run competing services on 6443 or resume from an unverified rollback.
