# Reproduce Cycle 12 locally

[Research and results](README.md) · [Prior obligations](history.md) · [Future observations](forward/reproduction.md) · [Independent checks](qa/README.md) · [Presentation](report/README.md)

Open [the standalone report](report/index.html) with JavaScript enabled. Select English or Hebrew in the header. Its content, charts and search are local. External filing and reference links require Internet access. A file URL with the query `?lang=he` opens the Hebrew view. No server, login, external fonts, polling or scheduled job is needed.

## What is fixed

All signed records are local SHA-256 and UTC receipts. They establish reproducibility against the retained bytes. They supply no independent external time attestation. The initial [prior manifest](prior.sha256) and [production baseline](qa/production.sha256) are relative to the repository root and include pre-existing local edits. Checks of those baselines are appropriate only against that snapshot. The remaining manifests are relative to their own directories.

| Stage | Inputs and independent boundary |
|---|---|
| Acquisition | [Prior filing histories](checkpoint.csv), [annual](legacy.csv) and [Q3](q3_sources.csv) receipts, [new frame](forward/frame.csv), attempts, exclusions, source digests and full original URLs. Receipt times use actual UTC. No protected outcome acquisition. |
| Financial verification | [First financial design](finance/plan.md), original SEC context parser, signed bridges and exception log. The [post-registration supplement](finance/extension/scope.md) uses only previously captured originals. Original tag agreement is weaker than reliable accounting classification. |
| Peer selection | [Economic rubric](peers/rubric.md), [profile decisions](peers/decisions.psv) and [separate challenge](finance/second.csv). Reviewers used dated disclosures without subsequent results. The earlier-history analyst had partial familiarity. A historical reviewer received sanitized Item 1 passages. No historical holdout credit. |
| Development | [Exposed diagnostics](study.md), [earlier quarters](lag_design.md), [subsequent year](future_year.md) and [prospective rules](forward/protocol.md) are separate. The new forecast worker uses a no-network namespace and admitted arrays. Selection and forecast software had a common development owner. |
| Registration | [Design](forward/design.sha256), [membership and code](forward/membership.sha256) and [calls](forward/registration.sha256) were sealed in order. [Support criteria](support/design.md) and [secondary screen](support/screens.sha256) were frozen separately after primary registration and before any outcomes. They cannot revise the predictions. |
| Later collection | A future independent outcome custodian collects only during each original window, preserves first originals, hashes and all failures, then gives a blinded statement reviewer observation evidence without predictions. Full multi-period responses stay with the custodian. |
| Grading | A separate grader verifies the evidence and signed registration, computes one original endpoint per target and period and retains immutable first grades. Actual custody and human separation at that future stage remain untested. [Original sequence](history.md#the-original-settlement-order) · [New manual controls](forward/reproduction.md#independently-reconcile-and-grade) |

The financial reviewer and QA independently checked calculations. The development owner of the registration was separate from the principal financial reviewer, the economic classifier and the independent QA reviewer. The coordinator developed exposed statistical diagnostics and integrated the study. The report had a dedicated UX owner and an independent browser review. These are role and process separations on one shared machine. No assertion of seven independent administrators, a clean historical holdout or blinded human prior knowledge follows.

## Offline checks

Run from the original project root using Python 3.14 with assertions, the repository virtual environment, NumPy, SciPy, HTTPX, pytest, WebSockets, Bubblewrap, a system Python and headless Chrome or Chromium. Preserve the public research archives from earlier cycles and the seven Cycle 12 research cache folders in the ignored project runtime directory. None of these commands uses the private application configuration, live stores or a financial service credential.

```bash
set -e
C=research/company-outlook/cycle-12
sha256sum --quiet -c "$C/prior.sha256" "$C/qa/production.sha256"
(cd "$C" && sha256sum --quiet -c checksums.sha256)
bash "$C/replay.sh"
bash "$C/qa/check.sh"
./.venv/bin/python -B "$C/qa/disjoint.py"
./.venv/bin/python -B "$C/report/build.py" --check
```

The replay reads previously downloaded originals and verifies stored outputs. It reconstructs the sanitized input passages in a temporary folder and compares historical labels, hypotheses, error cases, screen counts, exact power, company overlap, 26,460 controlled scenarios and secondary screens. It then reruns the financial, peer and registration checks including 22 primary financial tests, two supplementary tests and 33 prospective tests. No live reader mode is invoked. The report uses deterministic bilingual material from [narrative12.py](narrative12.py) stored in [content.json](content.json). To intentionally rebuild the presentation in a working copy, run that script followed by the [presentation build and browser checks](report/README.md#rebuild-and-verify).

The [QA log](qa/checks.txt) includes the final report digest. Each of its 3,645 distinct source addresses matched the cited filing evidence, dated receipts or earlier linked records. [Eight research links](link_checks.csv) returned HTTP 200 when checked. Stored receipts avoid repeating requests and preserve timing. A fresh network test of those eight, without rewriting receipts, is available via `links12.py --recheck`. No continuous link availability is assumed. The report was checked on emulated desktop and phone sizes, keyboard, accessibility tree and automatic accessibility tests. Physical devices and a live screen reader were outside this review.

The [project regression](regression.csv) ran 329 files as seven disjoint lists under the repository test guard. It passed 5,947 tests with the existing opt-in local AI acceptance test skipped. The initial partial execution was superseded by a full rerun and contributes no additional passes. The batch tool defaults to verifying existing logs. In the original workspace use `regress12.py --run` to run a new batch in new temporary stores with the example configuration and a distinct log folder. The standard project command remains `./.venv/bin/python -m pytest`. The isolated research tests above are additional.

## Preservation and future admission

The [superseded diagnostics](diagnostics/README.md) record negative findings and repaired controls. No change to an archived label, registration or original acceptance condition is authorized. Follow the **corrected** reader only on request and within its UTC dates. Fresh receipts must go to separate snapshots. Keep a failed corporate continuity or financial tie-out visible at the deadline. Do not backfill it from a later comparison.

The [recruitment tool](forward/recruitment12.py) is offline by default. The 297 ungrouped candidates in 161 cells do not admit another eligible triple. Protect 312 other identifiers reserved from acquisition. Before using any reserve, require an independently controlled intake, issuer-family crosswalk, report publication dates, pre-specified population, calendar, currency and economic comparison, outcome and primary hypothesis, and a newly dated lock. Do not select survivors, rotate targets for extra observations or grant credit to a newly tested formula on an already exposed outcome.

The portable research copy contains the papers, programs, derived data and receipts from all twelve cycles. It excludes raw local filing caches, credentials, private settings, application code, test logs and account data. The HTML stands alone. Reading the records and verifying their research hashes works without those caches. Source-level replay, production comparisons and some QA checks need the original workspace.

Run `python3 -B research/company-outlook/cycle-12/package12.py` from the project root to verify the local ZIP or build it if absent. The research manifests are its only file lists. Every decompressed member is checked against SHA-256. The archive and its own checksum reside under `.runtime/f011-cycle12-package/`. The folder contains no automatic process.
