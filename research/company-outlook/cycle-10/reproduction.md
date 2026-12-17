# Replay Cycle 10 and check later filings

[Decision](README.md) · [Locked rules](protocol.md) · [Finance](finance/statements.md) · [Independent QA](qa/README.md) · [Report](report/README.md)

This is a local research snapshot. The [HTML report](report/index.html) works by itself in a browser. JavaScript handles the filters and language switch locally. Only the external source links need internet access. The checks below require the workspace with Cycles 1–10, the existing project Python environment and assertions enabled. Run shell blocks from the repository root. Keep the private configuration, application stores and live history outside this work.

## Order of evidence

Local times in this table are UTC on 13/12/2026. Each receipt has full precision. Hashes check consistency. Neither a hash nor a local clock proves that a researcher was blind to public historical information.

| UTC | Record | Meaning |
|---|---|---|
| 18:52:35 | [Design](design.sha256) · [time](design.utc) | Hypotheses, input criteria, horizons, limits, recruitment rules and prior documents |
| 18:54:05 | [Controls](controls.sha256) · [time](controls.utc) | Independent expected answers for 2,187 distinct profiles |
| 18:57:39 | [Membership](recruit/members.sha256) · [time](recruit/members.utc) | The three prospective groups and membership evidence |
| 18:57:48 | [Method](protocol.sha256) · [time](method.utc) | Readers, formulas, grading code, prior checksums, input references and control results |
| 18:57:51 | [Forecasts](predictions.sha256) · [time](forecasts.utc) | Issued calls including the three 2027 panels and known replay |
| 18:57:59 | [Registration](registration.sha256) · [time](registration.utc) | Membership and predictions together before grading |
| 18:58:10 | [Early](early-results.sha256) · [time](early.utc) | First set of outcomes, locked before final extraction |
| 18:58:16 | [Final](final-results.sha256) · [time](final.utc) | Final set of outcomes and separate earlier grades |

Initial input computation and provisional forecasts preceded the combined receipt. The locked code reproduced them byte for byte before new grading. The analysis scripts applied the prespecified tests after grades were sealed. Later economic, accounting, guidance transfer, crossed resampling, leave-out, recruitment exposure and sample-size sensitivities are diagnostics. No reclassification, new threshold or changed forecast was applied after grading. The preserved design, forecast, grading and control scripts retain their original bytes, including unused imports and immediately invoked loop helpers.

## From retained extracts

```bash
set -e
P="$PWD/.venv/bin/python"
d=research/company-outlook/cycle-10
(
  cd "$d"
  sha256sum --quiet -c checksums.sha256
  for name in design controls protocol predictions registration early-results final-results
  do
    sha256sum --quiet -c "$name.sha256"
  done
  (cd recruit && sha256sum --quiet -c members.sha256)
  (cd finance && sha256sum --quiet -c plan.sha256)
  "$P" -B register.py replay
  for script in statistics10 leakage10 dependence10 viewer_data
  do
    "$P" -B "$script.py"
  done
  "$P" -B report/build.py --check
  "$P" -B follow10.py
  "$P" -B check_follow10.py
  sha256sum --quiet -c checksums.sha256
)
```

The replay compares reconstructed evidence with the existing immutable files. Use the complete snapshot and keep its receipts. A failed checksum needs investigation. Do not replace the original files with a new download. The [full metrics](metrics.csv) and [pairwise rows](contrasts.csv) express rates as fractions. Income and sales are in USD before any displayed scaling. Growth and margin gaps are in percentage points. A blank method means no admissible call. A blank actual means no grade. The known replay has its own [calls](known-predictions.csv) and [grades](known-grades.csv).

## From local public archives

These additional checks use preserved responses under the ignored `.runtime/` directory. Original public data can change. Current downloads cannot serve as replacements for archived bytes. The HTML and tables can be inspected without those archives.

```bash
set -e
d=research/company-outlook/cycle-10
./.venv/bin/python -B "$d/checkpoint.py"
./.venv/bin/python -B "$d/register.py" replay --sources
./.venv/bin/python -B "$d/conditions10.py"
sha256sum --quiet -c "$d/local-evidence.sha256"
sha256sum --quiet -c .runtime/f011-cycle10/c10-app.sha256
(cd research/company-outlook && sha256sum --quiet -c ../../.runtime/f011-cycle10/c10-prior.sha256)
```

* [Archive index](archives.csv) maps each ten-digit CIK or quarter to a source, UTC retrieval and decompressed SHA-256. The corresponding local path is `.runtime/{archive}/{cik_or_quarter}.gz`. [Recruitment and prior comparatives](recruit/README.md) have their own snapshot paths. [Checkpoint](checkpoint.csv) and [sector releases](g17.csv) use `.runtime/f011-cycle10/check/` and `.runtime/f011-cycle10/g17/`.
* Follow the separate [finance](finance/statements.md), [QA](qa/README.md) and [browser](report/README.md) replay instructions for independent calculations, original filing checks and layout coverage. The [Lydall accession](https://www.sec.gov/Archives/edgar/data/60977/000162828019012700/ldl-201993010q.htm) illustrates why filing dates matter. The inherited Q3 input uses 29/10/2019. The dated roster lists 30/10/2019. The new outcome lacks matching facts on that date and remains ungraded.
* The [seven regression batches](regression.csv) cover all 329 collected test files exactly once. Two long single-process attempts ended with SIGTERM. The file batches completed with 5,947 passes and one skip out of 5,948, including the original guard for isolated test data. The opt-in live AI acceptance test at `tests/test_risk_chat_independent_qa.py:92` was skipped. It concerns a separate application feature. No live session was used.

To repeat the application regressions in the same groups, use the original lists from the local run. A complete ordinary pytest invocation is also sufficient. This step exercises application regressions only.

```bash
set -e
for group in part0 part1 part2 part3 part4 part5 last-files
do
  ./.venv/bin/python -B -m pytest -q -rs --disable-warnings -p no:cacheprovider "@.runtime/f011-cycle10/$group.txt"
done
```

## Later checks on demand only

For the original eight panels use the [Cycle 9 sequence](../cycle-9/reproduction.md#next-observation-on-demand) with [each original contract](../cycle-9/scope.md). Never apply a Cycle 10 gate to an older panel. The source-only check above replays the December observation. It does not discover later reports.

For each new Q1 panel separately, the first qualifying filing window is **01/04/2027 through 30/06/2027**. Only the following collection command requests new public SEC evidence. Run it on demand for one chosen panel during the window. Valid values are `forward`, `forwardMix` and `forwardExt`. Running the reader without arguments verifies the inventory only. Inspection reads completed snapshots locally.

```bash
d=research/company-outlook/cycle-10
panel=forward
./.venv/bin/python -B "$d/follow10.py" --collect "$panel"
./.venv/bin/python -B "$d/follow10.py" --inspect "$panel"
```

Each collection saves a new UTC directory under `.runtime/f011-cycle10/followups/{panel}/`. Inspection verifies the hashes, identities and first filings, then reproduces the comparisons. Incomplete snapshots have no completion receipt. Review missing older submission files and conflicting facts before any interpretation. Never count two snapshots of one forecast twice.

1. Reconcile the original three CIKs, peer roles, ownership and continuity. Check original 10-Q form, filing date, standalone January–March and year-ago periods, USD scale, supported revenue and net income against the original accession. Check the notes on discontinued operations, restructuring, acquisitions, divestitures and retrospective accounting changes.
2. Review every member even when the [comparative checks](recruit/comparatives.csv) show exact agreement. Escalate unresolved parent and group profit attribution, including [Andersen](finance/statements.md). Keep uncertain, missing or late evidence ungraded. Never choose a later filing or alternate peer to obtain a result.
3. Preserve the mechanical output, which explicitly requires manual confirmation. Record corroborated evidence and unresolved cases separately. Apply the [registered rules](protocol.md) within each panel. Report paired denominators, errors, coverage and uncertainty. With one origin there is no across-year stability check. No automatic promotion, monitoring, application writes or deployment.
