# Reproduction and custody · 13/12/2026

[Decision](README.md) · [Report guide](report/README.md) · [Protocol](protocol.md) · [Design details](methods.md) · [Independent QA](qa/README.md) · [Future grading](handoff.md)

## Read or rerun

Open [the report](report/index.html) in a browser with JavaScript. The complete English and Hebrew data, charts, search and translations are in one file. The language button preserves the active section. External filing links need Internet access. The report makes no background requests.

The local run used Linux, Python 3.14.4 in the project environment, system Python in Bubblewrap, NumPy 2.5.4, SciPy 1.18.1 and pytest. The offline browser exercises used Chrome 157 and websockets 17.0. See [QA execution](qa/checks.txt) and [UX checks](report/README.md). Keep assertions enabled. A different NumPy or SciPy version can change the last digits of reproducible output. Use a working copy for any further experiment. Never regenerate dated inputs or locks over the original.

From the repository root, the first pair of checks verifies every previous research file and 598 existing application and test files against the earlier local baseline. A later unrelated application edit can cause the latter to differ. The new manifest covers this directory except itself. The original local test and SEC stores are outside the archive.

```bash
set -eu
P="$PWD/.venv/bin/python"
sha256sum --quiet -c research/company-outlook/cycle-13/prior.sha256
sha256sum --quiet -c research/company-outlook/cycle-12/qa/production.sha256
cd research/company-outlook/cycle-13
sha256sum --quiet -c checksums.sha256
bash replay.sh
```

The portable replay requires all 13 research directories in the same project tree, a suitable interpreter in the project environment or the PYTHON environment variable, and Bubblewrap with unprivileged namespaces. It works from retained financial tables without a data download. It recalculates early controls, forecasts, results, intervals, post hoc stress checks, exact planning, simulations, finance worksheets, peer checks and the report, comparing outputs with the saved files. A file mismatch fails. Human judgments are retained with their reasons.

For full raw checks from the same directory, use the original SEC archives and the browser. The original paths are relative to the project's ignored .runtime directory. The [SEC JSON ledger](receipts.csv) and [finance sources](finance/sources.csv) include digests, publication links and original references. The [fresh check](checkpoint.csv) uses f011-cycle13-check and hashes the decompressed responses. Records for any later date cannot reproduce a historical SEC snapshot. These commands never fetch new observations.

```bash
bash replay.sh --archives
bash qa/check.sh
"$P" -B report/check.py
"$P" -B regress13.py
```

The [independent check](qa/check.sh) uses its own reconstruction of dates, raw filings, margins, growth, signs, missingness, inference, planning, peer evidence, custody and browser results. The [UX script](report/check.py) also supports a local axe asset through its --axe option. The 32 direct, nine finance and five peer tests are additional to the original project regression. The [project batches](regression.csv) cover 329 test files with 5,947 passes and one pre-existing bounded local AI opt-in skip. A partial run was interrupted and is excluded. A complete separate run succeeded. The last command above verifies the completed logs and batch inventory in the original workspace. An explicit --run argument starts a fresh run with the same seven disjoint lists under isolated temporary data stores and example configuration, without altering this receipt. The regular repository command remains `./.venv/bin/python -m pytest`.

## Integrity and sequence

| Stage | What the record does and does not establish |
|---|---|
| Scope and prior state | [Reading inventory](reading.csv), [original research digests](prior.sha256), [financial plan](finance/plan.sha256), [peer selection](peers/selection.sha256) and [Cycle 13 protocol](protocol.sha256) precede predictions. Prior outcomes are considered exposed, including reconstructable values. |
| Acquisition | SEC histories and archived facts are selected by issuer, accounting basis, exact period and first original. [Input manifest](inputs.sha256) and [first attempt](initial/README.md) retain the failed interest training assumption and remedy. The 2019-origin gap does not erase historical access. |
| Financial and peer review | [Notes and screens](finance/README.md), [blind decisions](peers/review.sha256) and [separate peer check](finance/second.sha256) preserve interpretations, conflicting labels, review coverage and examples. Input screening did not retrieve future-period results. [Later financial tests](finance/forward_review.csv) do not amend the calls. |
| Development and registration | The [offline worker](change13.py) carries no identifier or file access to the model input archive. A common development owner prepared the source and forecasting software. The [early control](train.sha256), [prospective supplement](forward.sha256) and [historical predictions](hindcasts.sha256) were locked in that order before the [known outcome join](known.sha256). The same historical archive was accessible. Local UTC and SHA-256 permit checks, without digital signatures or external attestation. |
| Exposure and QA | [Statistics](stats13.py), [exploratory reversal](reversal13.py), [post hoc costs](stress13.py), [design power](power13.py), [synthetic specification](controls.sha256) and [independent financial calculation](finance/challenge.py) remain separate from the production formula. [Initial reader failures](diagnostics/reader_initial/README.md) and the [retested follow-up tools](handoff.sha256) are retained. |
| Prospective custody | No future results exist here. Independent custodians must preserve the original financial statements **within their windows**. A separate financial reviewer and grader follow [the handoff](handoff.md). The [earlier sequence](../cycle-12/history.md) and [Cycle 12 settlement](../cycle-12/forward/reproduction.md) continue independently. |

The research archive can be built or verified after the final manifest using `"$P" -B package13.py`. It uses the two allowlists to include Cycles 1–13 only, checks every member, rejects path escapes and writes the local archive under .runtime/f011-cycle13-package. It excludes the application, backlog, configuration and raw stores. Collection, scheduling, release and production changes remain outside this work.
