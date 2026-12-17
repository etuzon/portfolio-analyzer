# Verification and reproduction

[Decision](README.md) · [Design](protocol.md) · [Prior research](history.md) · [Isolated experiments](validation.md) · [Finance](finance/reproduce.md) · [Forward tests](forward/reproduction.md) · [Offline report](report/README.md) · [Independent QA](qa/README.md)

This is a research snapshot dated 13/12/2026. The [English and Hebrew HTML file](report/index.html) can be copied and opened directly. It contains the charts, searchable records, both languages and original source links. Source sites require network access. No application, account, live history, private configuration or background service is needed.

## Order of decisions

* The [reading inventory](readings.csv) identifies the prior documents. [Original research hashes](prior.sha256) cover the earlier study files, including all earlier forecasts. The [exclusion list](excluded.txt) is intentionally broad. Do not regenerate it against a changed workspace. A checksum detects later edits, with no assurance about external chronology.
* Separate plans govern [the financial audit](finance/plan.md), [additional checks](finance/supplement.md), [the 61 new calls](forward/protocol.md), [the annual experiment](blind/design.md) and [the additional quarterly experiment](quarter/design.md). The [timeline](validation.md) distinguishes design, locking inputs and calls, and reading outcomes. The final review of issuer disclosures followed the locks for those two historical experiments.
* The [known US comparison](protocol.md) was recorded at [19:36:51 UTC](protocol.utc) after the foreign forecast lock. Earlier US labels, prior failed designs, previously encountered issuers and the 2026 open inputs were already known. US diagnostic results, parser robustness, crossed confidence intervals, remaining roster capacity and disjoint group counts have no holdout status. No frozen research result was replaced during replays.
* The [controller](blind/runner.py) filters mixed-period archives before launching the [offline worker](blind/method.py). The [quarterly controller](quarter/qtest.py) uses the same worker under a separate registration. The data custodian and local operator can still access public archives. Anyone repeating this procedure now has access to both results. Reproducing the bytes does not create new information.

## Verify locally

Run these commands from the repository root with Python assertions enabled. The project environment used Python 3.14, NumPy, SciPy, httpx, Bubblewrap and Chrome. The prior cycles must still be at their original paths. Local raw SEC material and original test receipts live under the existing research folders in .runtime. No new SEC requests are necessary for these checks. Preserve the source snapshots and receipts. A later response with a different digest belongs to a new observation.

```bash
set -e
P="$PWD/.venv/bin/python"
study=research/company-outlook/cycle-11
(
  cd "$study"
  sha256sum --quiet -c checksums.sha256
  sha256sum --quiet -c prior.sha256
  sha256sum --quiet -c controls.sha256 protocol.sha256
  for d in blind quarter forward finance
  do
    (cd "$d" && sha256sum --quiet -c ./*.sha256)
  done
  "$P" -B control_check.py
  "$P" -B report/build.py --check
)
```

With the original cached input snapshots, run the following additional checks. The signed forecast and settlement scripts compare with existing files byte for byte. In particular, keep all 13 additional 2026 submission history snapshots in the second vault. The quarterly settlement reader can request missing histories. For a strictly offline replay with incomplete archives, stop at the preceding checks. The two full-text readers require the archived statements. Do not run publication downloads over the original evidence.

```bash
set -e
P="$PWD/.venv/bin/python"
study=research/company-outlook/cycle-11
(
  cd "$study"
  "$P" -B blind/runner.py forecast
  "$P" -B blind/runner.py settle
  "$P" -B quarter/qtest.py forecast
  "$P" -B quarter/qtest.py settle
  for script in inputs11 words11 known11 statistics11 structural11 sensitivity11 capacity11 independence11 viewer11 regression11
  do
    "$P" -B "$script.py"
  done
  "$P" -B report/build.py --check
  sha256sum --quiet -c checksums.sha256
)
bash "$study/qa/check.sh"
```

[Financial rechecks](finance/reproduce.md) include original inline statements, accession-level facts, arithmetic, open peer alternatives, the selected foreign reports and the Kodiak reconciliation. [Prospective rechecks](forward/reproduction.md) cover all 11 existing panels and the four new ones, including nine passing synthetic tests of the follow-up reader. Use the future collection instructions only on demand in the specified filing windows. The [browser checks](report/README.md) cover the complete bilingual snapshot.

## Evidence map

| Files | Content and scope |
|---|---|
| [Inputs](inputs.csv) · [Scores](scores.csv) · [Calls](calls.csv) · [Historical outcomes](replay.csv) | 2,389 issuer periods, 1,695 supported annual scores, 1,757 Q3 references including 77 still open. Historical rows are keyed by mode, year and CIK. Only the 1,680 earlier groups have outcome rows on the two horizons. Empty cells mean unavailable. |
| [Annual statements](documents.csv) · [Extra statements](extra.csv) · [Passages](passages.csv) · [Peer sets](selection.csv) | Archives and checksums for 1,559 annual filings. Preserve leading zeros in CIKs and accession numbers. Amounts use unscaled reporting currency. Rates are percentages, differences in rates use percentage points. English and Hebrew labels reside in [labels](labels.psv). |
| [Examples](examples.psv) · [Case sources](case-sources.csv) · [Professional sources](references.psv) | The 12 detailed US examples are reviewed after grading. Original-document receipts include issuer, role, period, SEC accession and digest. |
| [Results](metrics.csv) · [Common coverage](common.csv) · [Intervals](crossed.csv) · [Industries and years](subgroups.csv) · [Dependence](overlap.csv) · [Membership limits](independence.csv) | Where issuances differ the reference is recomputed on the intersection. Repeated groups contribute to descriptive counts only. The annual and quarterly outcome ledgers remain distinct. |
| [Calibration](calibration.csv) · [Rates](bands.csv) · [Stability](stability.csv) · [Power](power.csv) | Tier and evidence diagnostics, losses relative to a constant, peer and direction changes, assumptions about rates and clustering. |
| [Foreign roster](blind/population.csv) · [Quarterly roster](quarter/population.csv) · [New recruitment attempts](forward/attempts.csv) | Eligibility, failures and source coverage. The compressed base and outcome files inside each historical experiment hold forecasts and extracted facts. [No issue in 2019](quarter/2019.sha256) is retained. |

The acquisition programs [documents11.py](documents11.py), [extra11.py](extra11.py), [errors11.py](errors11.py), [blind/collect.py](blind/collect.py) and [quarter/acquire.py](quarter/acquire.py) describe how public evidence was acquired. Their network modes are unnecessary for reviewing this study. The later full-text parser and overlap controls are diagnostics and do not redefine the original tests.

## Application regression and preservation

The [seven batches](regression.csv) covered all 329 application test files exactly once with the repository's isolated test fixture. **5,947 passed, one skipped**. The skipped test at tests/test_risk_chat_independent_qa.py line 92 requires an unrelated opt-in local AI check. The [summary reader](regression11.py) verifies coverage, return codes and log digests against the retained local batch lists and logs. The application suite does not establish financial validity. No user history, live database or private configuration was queried to verify it.

```bash
set -e
for batch in part0 part1 part2 part3 part4 part5 last-files
do
  ./.venv/bin/python -B -m pytest -q -rs --disable-warnings -p no:cacheprovider "@.runtime/f011-cycle10/$batch.txt"
done
```

Independent QA verified all 1,273 earlier research files and 674 application, reference and test files against the starting workspace. Earlier unrelated worktree changes are preserved. No production implementation, release, credentials or scheduled monitoring were needed.
