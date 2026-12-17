# Reproduce the local study

15/12/2026 · [Decision](README.md) · [Main protocol](protocol.md) · [Post-result questions](diagnostics.md) · [Analyst protocol](finance/protocol.md) · [Independent checks](qa/README.md)

Open [index.html](report/index.html) directly in a browser. All charts, warning comparisons, forecast filters and translations are in the file. Choose עברית to switch to Hebrew. The report works offline. Opening a cited public filing separately requires network access.

## Rebuild

From the Accounts Manager repository root, the following commands use Python 3.14.4, NumPy 2.5.4 and the standard library. Run without Python optimization so assertions remain active.

```sh
dir=research/company-outlook/cycle-16
./.venv/bin/python -B "$dir/replay.py"
./.venv/bin/python -B "$dir/replay.py" --archives \
    --originals .runtime/f011-cycle16-originals
(cd "$dir" && sha256sum --quiet -c checksums.sha256)
```

The first run uses frozen numeric extracts and named earlier research files. The second additionally verifies and re-extracts the local public SEC archives and authenticates the selected filing downloads against the study hashes. Neither command needs Internet access, the app, configuration, a database, pending forecasts or protected evaluation files. Both rebuild in temporary directories and compare each relevant output byte for byte, including 27 primary CSV tables, the full JSON, eight finance tables and the HTML report. Keep the directory tree intact for replay. A standalone copy of the HTML is sufficient for reading.

* [Archive map](sources.csv) lists exact URLs, retrieval times, paths under the ignored `.runtime/` directory and SHA-256 digests of decompressed data. The 1,404 files represent 646 issuers across early and later groups. [SEC documentation](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) distinguishes company facts and submission histories. A current API response may differ from the archived response.
* [Originals](originals.csv) gives the keys, links and digests of 14 filings for seven examples and eight Enterprise Products Partners reports. The cached public HTML files use the key as filename without an extension in the directory passed to `--originals`. This option checks all 22 hashes and matches the annual spending and profit rows in the eight reports. [QA](qa/addenda.py) separately checks selected source text. The cached documents stay outside the deliverable. The [financial analyst's release figures](finance/annual.csv), [issuer bridges](finance/local.csv) and [sources](finance/sources.csv) include manually transcribed amounts. [PDF receipts](finance/receipts.csv) record six original downloads. The commercial test uses [18 prior issuer exhibits](../cycle-14/finance/sources.csv) through the [original extract](../cycle-14/finance/commercial.csv). Replay recalculates the tables and does not automate a new reading of these releases.
* The four dated manifests cover the [protocol](protocol.sha256), [locked calls](calls.sha256), [isolated tests](single.sha256) and [later diagnostics](diagnostics.sha256). The local UTC records on 15/12/2026 were 07:34:30, 07:37:39, 07:38:43 and 07:43:25 respectively. The [remaining upstream hashes](upstream.sha256) and [final manifest](checksums.sha256) cover reproduction dependencies and the completed package. These are local integrity checks. They cannot create external custody, a contemporaneous historical archive or a blind sample.
* To verify the [financial skill snapshot](skills.sha256) separately, run `(cd "$dir" && sha256sum -c skills.sha256)`. Future skill edits can legitimately change these hashes. Seven user-level aliases already resolve to the maintained financial skills. The Company Outlook model skill is registered at project level. The study does not require the skills to be installed to run.

## What to audit

| Stage | Files and controls |
|---|---|
| Cohort | [common.py](common.py) reconciles the disclosed [historical controls](../cycle-7/predictions.csv) with the [earlier roster](../cycle-14/roster.csv). Keep each original group. The 629 early origins from 2012–17 supply only the empirical frequency alternative. Exclude 2018–19 origins to keep every training outcome due by 30/06/2020. The 850 later company-years start on 12/12/2020 and end on 12/12/2025. Later targets stop earlier when the outcome window has yet to close. |
| Reports | [archive.py](archive.py) matches filing date and UTC acceptance date, original form, accession, fiscal-period label, start and end, USD amounts and year-specific comparatives. Stock amounts use period end. The annual cutoff is 30/06 the following year, Q1 is 30/06 the same year and Q3 is 12/12. The first qualifying original form can follow a press release. The main methods use the forms. The financial analyst's guidance study uses the original releases. No after-hours trading claim follows. |
| Evidence | [Inputs](inputs.csv) had 6,005 original reports in 6,093 requested slots, [early outcomes](early.csv) 1,827/1,965 and [later outcomes](later.csv) 2,189/2,318. There are 8,473 distinct accessions across these overlapping tables. [Events](events.csv) reflects 154 item-bearing 8-K filings in 850 windows. No matching item means no identified filing under the specified filter only. The [June central bank decisions](../cycle-7/conditions.csv) were already public at origin. |
| Forecasts | [model.py](model.py) estimates each member before comparing target and peer medians. See [member projections](projections.csv), [calls](calls.csv), [fixed early modes](modes.csv) and [warnings](signals.csv). Conflicts, failed overlapping-period checks and invalid denominators can force a whole-group fallback or leave a warning unobservable. The input and outcome files can share an accession across different years. Each forecast accesses only its stated prior periods. |
| Grading | [evaluate.py](evaluate.py) compares against the original later disclosure, with every frozen peer required. All overlapping [Cycle 14 labels](../cycle-14/peer.csv) including ungraded cases matched. FY+2 follows the same members. The Q4 diagnostic uses the earlier [historical residual outcome](../cycle-7/final-grades.csv). [study.py](study.py) builds comparisons with 5,000 paired draws per resampling method, seed 1102. The joint draw multiplies the independent multiplicities of the connected issuer group and the origin year. No positive sample weight means no observation for that draw. |
| Investigation | [diagnostic.py](diagnostic.py) tests operating deterioration, commercial evidence and capital spending. [challenge.py](challenge.py) checks alternate explanations for inventory and prepayments. [explain.py](explain.py) uses [historical v6 components](../cycle-8/final-grades.csv) and substitutes actual company and peer results one at a time **only after grading**. Later numbers never change forecast accuracy. |
| Review | [Financial review](finance/review.md) and [QA](qa/README.md) describe the reviewers' independent calculations, tests of contrary examples, residual limitations and run commands. [Report builder](report/build.py) checks class counts against the ledger and embeds the evidence offline. |

An initial isolated-test tally compared in-memory numeric operating outcomes with strings. I corrected the type comparison and reran those counts before sealing the isolated tests and computing combined comparisons. No forecast, hypothesis, definition or threshold changed. Independent QA recomputed the operating counts. A packaging test also exposed a missing copy of the small capital spending input into the temporary directory. Both offline runs now include it.

Company facts were retrieved retrospectively. The archived facts can reflect later indexing, periods can be reclassified and a matching tag cannot establish common economic scope. The pre-existing universe favors comparable US dollar reporters with December fiscal years. Frozen membership and unresolved exit bounds reduce the effect of survivorship within that universe. They cannot recover every excluded issuer or eliminate exposure to earlier results. Outcomes from the small named case studies are intentionally separate. **No prospective accuracy credit.**

## Verification outside the report

Independent QA ran the offline report in Chrome at five widths in English and Hebrew, including right-to-left navigation, keyboard focus, filter combinations and 4,120 numeric checks. No physical screen-reader test was performed. The [QA record](qa/README.md) includes browser versions and replay commands. All eight affected skill definitions passed the local skill validator.

The isolated targeted regression run passed 160 tests with 91 existing UTC deprecation warnings. See [captured output](regression.log). From the repository root the command was equivalent to the following.

```sh
work=$(mktemp -d)
env PATH="$PWD/research/company-outlook/cycle-14/runner:$PATH" \
    CONFIG_PATH="$PWD/config.example.yaml" DATA_DIR="$work" PYTHONDONTWRITEBYTECODE=1 \
    ./.venv/bin/python -B -m pytest -p no:cacheprovider -q -rs \
    tests/test_outlook_evidence_v6.py tests/test_outlook_scoring_v5.py \
    tests/test_sec_financial_periods.py tests/test_outlook_validation.py \
    tests/test_company_outlook_accuracy.py tests/test_company_report_check_history.py \
    tests/test_company_outlook_recent.py
```

The project test isolation guard stayed in place. This was a research review with targeted regression tests. The full application suite and live deployment checks were outside this work. No production change, commit or deployment.
