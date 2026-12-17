# Reproducing the fifth Company Outlook study

[Results](README.md) · [Annual protocol](protocol.md) · [Quarterly protocol](events/protocol.md) · [Financial review](finance/README.md) · [Independent QA](qa/README.md)

## Verify this run

Run these commands from the repository root. The first verifies this cycle’s files. The default replay verifies cycles 2–5, reruns the calculations on retained extracts, checks the original predictions, financial work and independent calculations, then checks that the report matches its inputs. Use Python with assertions enabled. The replay has no reason to refresh the open forecasts.

```bash
folder=research/company-outlook/cycle-5
(cd "$folder" && sha256sum --quiet -c checksums.sha256)
./.venv/bin/python -B "$folder/replay.py"
```

For the original documents and two separate checks of the offline English and Hebrew report, add either or both options.

```bash
./.venv/bin/python -B research/company-outlook/cycle-5/replay.py --sources --browser
```

The tested environment used Python 3.14.4, NumPy 2.5.4, httpx 0.28.1, websockets 17.0 and Google Chrome 157. The existing worktree was based on `dcd745e31de33ef69f30dce3e9dd9620b49748a3` with local application changes. The [method inventory](protocol.sha256) identifies the actual sources and application files. Checking out that commit alone will not reproduce this run. The [scoring harness](../cycle-2/engine.py) passes in-memory reports to the application with saving disabled. It uses the example config, a temporary directory and mocked stores. No personal history or database is an input.

The optional archive check requires the public response files retained locally under `.runtime/f011-cycle2`, `.runtime/f011-cycle3` including its prospective directory, `.runtime/f011-cycle4`, `.runtime/f011-cycle4-events/forward`, `.runtime/f011-cycle5`, `.runtime/f011-cycle5-events` and `.runtime/f011-cycle5-finance`. Some quarterly collectors can request missing public documents. The SEC can reprocess a filing or change its current response. Preserve the dated snapshot. A fresh download may not match the recorded digest.

## Order of work on 12/12/2026

The UTC receipts record the local order. They have no external time attestation. This is historical research on already public filings. Collection precedes extraction. Filing rosters determined the sample before scoring. Earlier statements and simulations helped shape the test, and the [financial reviewer](finance/diagnostic.md) counted opportunities using earlier predictions. A dry run exercised the pipeline with known cycle 4 inputs. The [quarterly exercise](events/README.md) uses different companies from the annual trial. Its results are separate.

| Time in UTC | Recorded artifact |
| --- | --- |
| 20:28:11 | [Financial diagnostic](finance/diagnostic.utc) |
| 20:28:48 | [Earnings study plan](events/method.utc) |
| 20:29:32 | [Dependence check](finance/dependence.utc) |
| 20:33:04 | [Supplemental disclosure rules](events/updates.utc) |
| 20:35:20 | [Quarterly predictions](events/predictions.utc) |
| 20:35:25 | [Quarterly results](events/results.utc) |
| 20:36:02 | [Annual method](method.utc) including the simulation specifications and results |
| 20:36:03 | [Incremental annual predictions](shadow.utc) on the two pending panels |
| 20:46:37 | [All 833 annual forecasts](forecasts.utc) |
| 20:46:43 | [Early outcomes](early.utc) |
| 20:46:49 | [Final outcomes](final.utc) |

The annual runner checks the method and forecast receipts before scoring. The [early results](early.utc) are required before extracting the [final results](final.utc). The raw archives contain full histories. The forecast code selects only the original dates and accessions available at that forecast date. For disclosure of overlap we also check whether the following year’s filing served as an input to another forecast. Baselines of failed attempts count as exposures too.

## Read the evidence

1. Use the [source inventory](sources.csv) to locate each SHA-256 hash of an uncompressed SEC Company Facts JSON response or submission roster. It includes URL, retrieval time and archive. [Sampling](sampling.csv) shows the roster reductions. Read CIK and SIC codes as text, preserving leading zeros.
2. Pick the `early-` or `final-` prefix. Join the baseline, attempts, predictions, actuals, grades and comparisons on `year` and `cik`. Each compressed JSON line in `baseline.jsonl.gz` and `actual.jsonl.gz` carries an original annual filing or an exclusion reason. Facts use concept, start or null, end and unscaled USD. Evidence dates use ISO format. Reader-facing dates use day/month/year.
3. The [combined annual ledger](annual-review.csv) contains one row per graded target. The `peers` field lists original peers. The `other_group` field belongs to a secondary margin-matching check. Use `v6`, `persistence`, `cash_persistence`, `neutral` and `actual` to reconstruct the main comparison. `cash_spread` is the company’s free cash flow margin minus the median peer margin in percentage points. `cash` is the earlier check on v6. `cash_conflict` identifies changes to repetition. `changed_call` identifies differences from v6.
4. `expanded` marks a forecast that could not have met the minimum peer count and target requirements with only accelerated and large accelerated filers. `new_peer` indicates at least one selected peer outside these classes. `new_coverage` flags forecasts lost if the closest eligible sales matches are chosen before checking all seven measures. These flags can overlap. [Eligibility ceilings](eligibility.csv) count possible comparisons if particular gaps could all be documented. They do not impute values or produce predictions.
5. `unseen_group` requires all outcome accessions to be absent from earlier studies’ baselines. `unused_group` additionally excludes this study’s baselines. `roster_2026` describes later roster presence. It plays no part in selecting forecasts. Metrics are fractions unless labeled `_pp`. To obtain percentage points multiply a difference in accuracy by 100. Contrast tables name the reference explicitly. The [chart](report/index.html) compares the cash rule with repetition alone. The [decision](final-limits.csv) also tests the gain over v6.
6. [Quarterly forecasts](events/predictions.csv) use USD millions. [Quarterly records](events/cases.csv) follow each original revenue range to the next issuer statement and corroborating filing. No quarterly amount or forecast enters annual scoring.

## When results arrive

The two prospective ledgers were recorded on 12/12/2026. Same-day annual refreshes are rejected. On a later date when original FY2026 reports arrive, run the original two public SEC checks, then review the matching files separately.

```bash
./.venv/bin/python -B research/company-outlook/cycle-2/followup.py --refresh
./.venv/bin/python -B research/company-outlook/cycle-5/shadow.py --compare original
./.venv/bin/python -B research/company-outlook/cycle-3/settle.py --refresh
./.venv/bin/python -B research/company-outlook/cycle-5/shadow.py --compare screened
```

The first and third commands create separate dated research snapshots under `.runtime/f011-cycle2/followups/` and `.runtime/f011-cycle3/prospective/followups/`. Review each receipt and grade file. [The comparison script](shadow.py) checks the original prediction seals, snapshot hashes and dates, reconstructs each result under the original rule and compares the new predictions on exactly the same settled cases. It reads complete snapshots only, does not pool panels and does not count repeated checks as additional cases. Keep outcomes missing, late or conflicting through 06/03/2028 ungraded.

Follow the [three separate quarterly instructions](../cycle-4/events/forward/README.md) for first releases by 31/03/2027 and original periodic filings by 30/04/2027. Check Adobe’s extra week and prior 10-K. The [tie values](quarterly-thresholds.csv) are comparisons of predictions only. A positive reported sales amount closer to one of two forecasts has the lower absolute percentage error because both errors use the same denominator. No monitoring was scheduled. Do not import research outcomes into application history.

## Collection and exceptions

[Sample selection](sample.py) included 44,437 attempts and 8,170 distinct registrants. Earlier public archives supplied 3,793 Company Facts responses. The existing collector scheduled 4,377 additional public requests with a single rate limiter. A response lacking the issuer field interrupted the download after 3,810 accepted responses. [Recovery](retry.py) continued from the saved inventory, applied the original retry delays and treated the missing identifier as an invalid response. This wrapper does not change the frozen roster, financial parser or candidate rules. Do not re-run collection against a sealed sample.

The [rejected response](rejected.csv) requested Flora Growth, CIK 0001790169. It returned HTTP 200 with an entity name and facts but no CIK. A URL and name alone cannot verify the returned identity under the study contract. The 2023, 2024 and 2025 attempts retain their source exclusion. The raw rejected response is held separately in the local public archive. No financial value came from it.

## Test evidence

In a single complete run of `./.venv/bin/python -m pytest` with quiet reporting and a separate cache, 5,947 passed and one opt-in local AI acceptance check was skipped at `tests/test_risk_chat_independent_qa.py:92`. The suite reported 5,685 warnings. The recorded test identifiers matched all 5,948 collected tests in 329 files. Logs are under `.runtime/f011-cycle5/regression/`.

An earlier six-way run failed one check for closing market quote details with Escape in `tests/test_banner_ranges_independent_qa.py:123`. Its stale-response checks had passed. The same test passed three times in isolation, all 1,017 tests in its file group passed on rerun and the complete single-process run passed without any application or test edits. The cause of the transient failure remains unknown. Independent QA ran 226 focused tests including this interaction, saved prediction history, original filing periods, English and Hebrew rendering and Help. These overlap the suite and use isolated fixtures. There was no production login or personal history access.

An intermediate financial QA check expected a matching noncurrent balance for all six negative current debt facts. Four had a counterpart. The other two had a direct total but no separate noncurrent fact. [QA now checks both cases](qa/finance_check.py) and reproduced the original results. This required no change to forecast inputs or grades.

The [offline report test](report/check.py) exercised 96 combinations of language, period, sample and viewport width. [Independent QA](qa/offline.py) checked 64 combinations, including keyboard use and right-to-left layout. Both used Chrome with simulated widths. No physical phone or assistive technology was tested.
