# Independent Company Outlook release protocol

The [planning calendar](../app/outlook_custody.py) follows the [original order](../research/company-outlook/cycle-12/history.md), [Cycle 12 reader rules](../research/company-outlook/cycle-12/forward/reproduction.md) and [Cycle 13 handoff](../research/company-outlook/cycle-13/handoff.md). It uses published counts and dates. The 409 earlier calls remain in 15 panels. The 1,702 later calls occupy 127 cells summarized in 12 planning windows. These are overlapping observations. The 181 supplemental issuers and their FY2026 prerequisite add zero trials.

The software leaves the original files, issuers, eligibility, methods, tests, windows and publication order under independent control. The application has no custody role. Its scheduled job accepts only final, independently signed, identity-free summaries. There is no network acquisition, grading, model selection, research restart or validation credit on this path. No keys or release location are configured by default.

## Release calendar

Use the exact key in the manifest and filename. Multiple keys in a row remain separate. Counts follow key order. Source dates are inclusive UTC. The final column is the earliest possible certification date, subject to completion of every independent check. It never extends evidence collection.

| Release keys | Counts | Original evidence window | First certification |
| --- | --- | --- | --- |
| `c4-guidance`, `c6-guidance` | 3, 3 | After recording, first announcement by 31/03/2027 and first periodic confirmation by 30/04/2027 | 01/05/2027 |
| `c12-q4-2026`, `c12-us-2026`, `c12-foreign-2026` | 181, 175, 21 | 01/01/2027–30/06/2027 | 01/07/2027 |
| `c8-q1-1`, `c8-q1-2` | 29, 31 | 01/04/2027–30/06/2027 | 01/07/2027 |
| `c10-q1-1`, `c10-q1-2`, `c10-q1-3` | 11, 4, 62 | 01/04/2027–30/06/2027 | 01/07/2027 |
| `c11-q1-1`, `c11-q1-2`, `c12-q1-2027` | 27, 5, 72 | 01/04/2027–30/06/2027 | 01/07/2027 |
| `c7-q2-1`, `c7-q2-2` | 29, 31 | 01/07/2027–30/09/2027 | 01/10/2027 |
| `c11-q2-1`, `c11-q2-2`, `c12-q2-2027` | 26, 3, 146 | 01/07/2027–30/09/2027 | 01/10/2027 |
| `c12-q3-2027` | 181 | 01/10/2027–31/12/2027 | 01/01/2028 |
| `c2-annual`, `c3-annual` | 95, 50 | Strictly after each original recording through 06/03/2028 | 07/03/2028 |
| `c12-q4-2027`, `c12-us-2027`, `c12-foreign-2027` | 181, 181, 21 | 01/01/2028–30/06/2028 | 01/07/2028 |
| `c12-q1-2028` | 181 | 01/04/2028–30/06/2028 | 01/07/2028 |
| `c12-q2-2028` | 181 | 01/07/2028–30/09/2028 | 01/10/2028 |
| `c12-q3-2028` | 181 | 01/10/2028–31/12/2028 | 01/01/2029 |

The 27 keys above cover all 2,111 original calls. Follow the [earlier reader sequence](../research/company-outlook/cycle-11/history.md#existing-evaluation-sequence) and [original checks](../research/company-outlook/cycle-9/reproduction.md) before secondary comparisons. Preserve original and screened groups for Cycles 7–8, US, mixed and annual-incomplete groups for Cycle 10, and US and mixed groups for Cycle 11. Keep the [Cycle 12 comparisons](../research/company-outlook/cycle-12/forward/README.md) separate by cell. The two Q4 windows concern residuals. Keep both annual and original nine-month columns and reconcile them independently. A later comparative cannot rescue an absent original.

Three additional calendar entries cover the same 181 supplemental issuers. Preserve `c13-2026` originals from 01/01/2027 through 30/06/2027. This prerequisite never enters the manifest or inbox. For `c13-q1-1` the evidence window is 01/04/2027–30/06/2027 and certification starts 01/07/2027. For `c13-2027` the window is 01/01/2028–30/06/2028 and certification starts 01/07/2028. Require both publication and dated receipt in the applicable window. Keep these two descriptive releases outside the original trials and perform their joint review only after both windows close.

## Operational boundary

Use a separate release directory containing only these items.

* A read-only `trust.json` supplied by independent oversight. Pin the SHA-256 of its exact bytes in `OUTLOOK_TRUST_SHA256` through a separate deployment control.
* A read-only `inbox/` containing completed release envelopes. Only the independent publisher should place files here. Publish each envelope atomically as `<window-key>.json`.
* A dedicated `archive/` for durable write-once accepted envelopes and their local receipts. Use a local filesystem with atomic hard links and fsync. Archive copies and an independent inventory must also be kept outside application control.

Set `OUTLOOK_RELEASE_DIR` to the absolute canonical directory path. Keep the root and all directory names under trusted administrative control. Never point it to a research, source, forecast or evidence folder. There are no private keys in these files. Keep all four signing keys with independent principals, outside the dashboard and development team. Do not provision a signing identity for a model or its developer.

All declassification is external. Before enabling a release, oversight verifies the assignments, authority, freeze chronology, capture and review evidence, the exact registered cells and that even a small-cell tally can be safely disclosed. If a required proof is lacking, withhold the release. A local timestamp or matching digest alone cannot establish provenance, independence, completeness or truth. The service can verify signatures, ordering, public deadlines and counts. It cannot investigate collusion, enforce independent roles outside the service or reconstruct the first original from an aggregate.

## Pinned manifest

The only top-level members of `trust.json` are `keys` and `windows`. The former maps `selection`, `custody`, `accounting` and `grading` to distinct raw Ed25519 public keys encoded as 64 lowercase hexadecimal characters. The latter maps each calendar key other than the supplemental base to exactly two fields.

* `lock` is a distinct SHA-256 commitment in lowercase hex to the independently archived window contract. It binds the ordered cell identifiers and all immutable registration receipts, original membership, dates, directions, method and comparator versions, units, publication rules, exclusions, analysis sequence and thresholds.
* `panels` gives the positive integer size of each original cell in that exact order. Ordinals start at one per window. The sum must match the published planning count. Cycle 12 requires 127 cells overall. Each earlier panel and each of the two descriptive supplement tallies has its own key with a single total. Preserve stress and other strata separately in the external analyses.

The manifest must contain exactly 29 releasable windows. Trust and inbox files must be regular single-link files. Verify each key owner and authority independently before installing the pin. Oversight must independently verify the correspondence of ordinals and counts with the original sealed cells. The service never infers the breakdown from outcomes. A key change requires separate verification of continuity and all past receipts. Replacing a pin without this verification can make prior releases unverifiable.

## Version 1 attestations

An envelope is one UTF-8 JSON object with exactly four members. Sign in the specified sequence, using nondecreasing timestamps after the inclusive close and no later than the verification clock. JSON field order on disk has no significance. The meaning of signing each stage under `outlook-release-v1` is fixed below. Each stage includes `at` (UTC ISO timestamp with seconds, optional one to six fractional digits and final Z), `digest` (lowercase SHA-256 of the corresponding independent verification record) and `signature` (128 lowercase hex characters). These times record post-close certification. They do not backdate forecast issuance or substitute for original publication or receipt times.

1. **selection** attests to verified pre-outcome registration, frozen scope and controls, originality, overlap and independent prior locks. Preserve every failure and exit. The verifier has no access to outcomes.
2. **custody** attests to genuine first originals, complete filing and acceptance order, in-window publication and dated receipt where required, and all missing, conflicting or revised documents recorded separately. Confirm any announcement deadline and confirmation deadline separately. Preserve both columns for residual Q4 reconciliations and the FY2026 original prerequisite for supplemental FY2027. The custodian never receives predictions.
3. **accounting** attests to blinded independent reconciliation of statement scope, all required members, periods, amounts, notes, units, exceptions and unsupported cases.
4. **grading** attests to independent grading of the complete frozen population using the signed sequence and original controls. This stage alone includes `cells`. It authorizes release of the enclosed descriptive totals only. Keep each predeclared robustness, coverage, independence and multiple-testing review external, including the joint supplemental review after both windows have closed. A summary cannot pass a validation threshold.

Sign the canonical JSON of the cumulative object below. Here `window` is the public calendar entry with only `key`, `cycle`, `horizon`, `count`, `open`, `close`, `supplement` and `announcement`. Use the exact server field values, including nulls and ISO dates. The manifest supplies `lock` and `panels`. The signing input includes the complete earlier signed stages and the current one without its signature. No later stages are included. Deliver only the four signed stages in the envelope.

```python
chain = {"protocol": "outlook-release-v1", "window": window, "lock": lock, "panels": panels}
for role in ("selection", "custody", "accounting", "grading"):
    chain[role] = unsigned_stage
    message = json.dumps(chain, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    # The corresponding external authority signs this message.
    chain[role] = {**unsigned_stage, "signature": signature_hex}
```

The `cells` array has one object for each pinned ordinal. Each contains only `panel` (ordinal), `graded` (nonnegative integer), `correct` (primary exact matches, null for guidance or no grades) and `reasons`. The reasons object contains a nonnegative count for every category, including zeros. Use exactly one original disposition per ungraded case among `unavailable`, `unresolved`, `incompatible`, `late`, `missing_peer` and `withheld`. Retain detailed reasons externally. Graded plus all dispositions must equal that cell's locked size. The dashboard never pools correct counts across cells.

## Errors and recovery

The service skips unknown filenames, open windows and the base prerequisite. With both settings absent it performs no handoff I/O. Partial configuration fails verification once a release is due. The scheduled ingest rejects duplicate fields, extra attributes, invalid signatures, out-of-order or future signoffs, files over 128 KiB and contradictory counts. The scheduler logs a failure without recording the incoming content. No dashboard read inspects the inbox.

For each eligible signed envelope the local archive first reserves `<key>.sha256` containing the lowercase SHA-256 of canonical signed JSON followed by one LF. It then publishes `<key>.json` containing exactly those JSON bytes. Both files are read-only. Each is staged, synchronized and atomically linked under its permanent name with a directory sync. The receipt is a local consistency check. It conveys no independent authority. A successful read requires a matching pair, a pinned manifest and fresh verification of all four signatures. This protocol changes no external signing input.

| Observation | Required action |
| --- | --- |
| Missing, disputed, incompatible or late evidence | Retain the failed attempt, original chronology and reason externally. Leave it pending during collection and ungraded at close unless the registered checks resolve it on admissible evidence. Never substitute another peer, later filing or revision. |
| Rejected release, untrusted key or invalid manifest | Withhold new publication. Preserve the rejected delivery outside the service. Oversight checks the original approvals, timestamps, scope, keys and pin before any resubmission. Never edit a signed envelope. |
| Interrupted writer or retry | Keep the inbox original. A matching retry completes a receipt-only publication or finishes the directory sync after a link. A fully linked pair may be visible even if the writer stopped before reporting success. Temporary names have no authority. Verify the pair before removing abandoned staging files while writers are stopped. |
| Competing or conflicting submissions | Only one canonical envelope can reserve the window. Identical retries add no tally. A conflicting retry is rejected and cannot replace a verified original. Preserve both versions externally and refer the conflict to independent oversight. |
| Missing envelope with intact receipt | Withhold the tally. Restore the verified backup or resubmit the exact signed original. A different envelope is rejected even if all four signatures validate. |
| Missing receipt with existing envelope, damaged pair or writable archive file | Withhold the tally. Recover the independently verified pair including read-only modes. Never invent a receipt from an uncorroborated local envelope, including one from an older installation. |

### Backup and restart

1. Independent oversight maintains a separately protected, dated inventory of the approved manifest version, exact pin, each expected released key, canonical envelope digest, release time and backup location. Preserve signed deliveries, verification records, all disputes and registrations under their original access controls. Keep the private signers outside application backups.
2. Pause writers for a consistent snapshot. Back up both archive files for each release and the approved manifest. Preserve the pin through a separate control. Compare every expected pair against the independent inventory before declaring a backup complete.
3. Restore first into an isolated canonical root, with read-only files, an empty inbox and no publisher access. Check the key assignments and manifest pin against oversight records. Run the normal read-only verification at actual UTC time. Reconcile all released keys, receipt digests, cell counts and release times with the inventory. Resolve discrepancies before enabling ingest. Preserve conflicting copies for investigation.
4. Restart with the verified directory and original pin. Confirm unchanged tallies, no verification failures and no duplicate grades after an identical retry. Reconcile any deliveries that arrived during recovery through the normal independent process.

A complete rollback, deletion of both files or coordinated replacement can evade local detection. Only independent inventory reconciliation establishes continuity. An entirely absent pair is indistinguishable locally from a window awaiting release. Keep ingest disabled during an unverified restore.

### Local rehearsal

Run `./.venv/bin/python -m pytest tests/test_outlook_custody.py tests/test_monitor_release_drill.py`. These tests use ephemeral synthetic keys, invented cells and temporary files. The drill reproduces all public boundaries through 01/01/2029, signs every releasable window and checks role rejection, interrupted writes, concurrent retries and a fresh process after restoration. It cannot verify external evidence, actual key ownership, independent backup operations or real filing availability.
