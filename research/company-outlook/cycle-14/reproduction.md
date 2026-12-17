# Reproducing Cycle 14

14/12/2026 · [Results](README.md) · [Signed questions and limits](protocol.md) · [Independent checks](qa/README.md)

The [report](report/index.html) is a single offline English and Hebrew HTML file. Open it in a browser with JavaScript. The language switch retains the selection. Citations require an Internet connection only when opened. No local server, database, login or portfolio data are involved.

## Local copy and portable calculation

The research-only archive is `.runtime/f011-cycle14-package/company-outlook-cycles-01-14.zip` in the repository. The matching `.sha256` file is alongside it. [Package verification](package14.py) checks every archive member against the [current manifest](checksums.sha256) and [previous inventory](qa/prior.sha256). It includes the earlier 1,896 research files, excluding three pre-existing formatter cache files, and this cycle. No application, runtime archive, software test log, private configuration or backlog is in the zip. Extract into a separate empty directory. Keep all 14 research directories together.

The original run used Linux, CPython 3.14.4, NumPy 2.5.4 and SciPy 1.18.1. From the repository or the extracted root run these commands with the absolute path of a compatible interpreter. The example uses the project virtual environment when present.

```bash
export PYTHON="$PWD/.venv/bin/python"
cd research/company-outlook/cycle-14
sha256sum --quiet --check checksums.sha256
sh replay.sh --tables
```

For a standalone extraction set `PYTHON` to the existing interpreter path before changing directories. The portable mode starts at frozen dated amounts, recomputes factors, forecasts, historical comparisons, industry diagnostics, resampling, simulations, supplementary numerical studies and the exact report bytes. It checks the recorded manifests without changing the original files. This step cannot re-establish the authenticity of a filing, timing of past decisions or independent custody. No fresh web retrieval is involved.

## Original repository and preserved public receipts

Run the following in the original repository, where the ignored public filing caches, selection metadata, regression logs and initial project state are available. Use the repository interpreter, assertions enabled, with websockets 17.0 and a local Chrome installation for the integrated independent check.

```bash
sh research/company-outlook/cycle-14/replay.sh --qa
./.venv/bin/python -B research/company-outlook/cycle-14/package14.py
```

Omit `--qa` to replay the research and original document checks without starting the separate [independent review](qa/checks.py). This uses the dated public archives behind [Cycle 13](../cycle-13/reproduction.md), the earlier FOMC and screening receipts, and the ignored `.runtime/f011-cycle14-earnings`, `.runtime/f011-cycle14-finance`, `.runtime/f011-cycle14-links` and `.runtime/f011-cycle14-test` folders. A new download can contain changed histories or amounts. Preserve the original bytes and hashes. The historical references identify accession, reporting period, form and source. Company Facts entries on their own cannot verify business perimeter or the meaning of a footnote. The cited Hadera Paper PDF text was read online without a locally preserved PDF.

The [QA log](qa/checks.txt) covers the original HEAD, initial worktree fingerprints, backlog scope, locked pending rosters, eligibility screens, amount reconstruction, regression and classification arithmetic, dated commercial evidence and the final browser check. An intentional subsequent project change may fail the initial-state comparison. A failure should be investigated without updating the original reference hashes.

## Reading the files

| Stage | Key evidence | Interpretation |
|---|---|---|
| Origin | [Screen](screen.py), [facts](facts.csv), [roster](roster.csv) | 4,886 extra statement slots at original accessions. 4,798 available before field checks. The larger QA universe includes additional periods for outcomes and controls |
| Isolated methods | [Factors](factors.py), [missing reasons](withheld.csv), [supplement](mixes.py) | 22 single-factor methods plus gross-basis and pooled inventory shares. Pooled means use whichever consistent basis qualifies for that issuer. The original net-only result remains |
| Fitting | [Training](training.csv), [fits](models.csv), [supplemental fits](mix_models.csv) | Origins 2012–18 only. Omit the 2019 origin. Fit one feature plus an intercept, with clipped inputs and training changes, minimum 30 and nonzero variance |
| Calls before joining | [Company](own_calls.csv), [peer](peer_calls.csv), [call digests](calls.sha256), [supplement digests](mixes.sha256) | Earlier exposed observations were available to the researchers. Ordering these files cannot create independent evidence |
| Outcomes | [Join](score.py), [company](own.csv), [peer](peer.csv) | `q1` is next Q1. `fy` and `future` are the entire following year. `year` is the year underway. Never add these overlapping rows together |
| Primary counts | [Statistics](results.py), [metrics](metrics.csv), [controls](benchmarks.csv), [subgroups](groups.csv) | `common` requires the relevant complete control set. `pair` relaxes support to the specified pair as a sensitivity. A blank grade or interval is unknown. Reported denominators can differ |
| Stress checks | [Full versus strict support](q3.csv), [absolute errors](loss.csv), [omission checks](omissions.csv), [quality](quality.md), [reuse](qa/reuse.md) | These challenges followed the main questions. No new qualification or reclassification |
| Financial studies | [Earnings](earnings/README.md), [commercial](finance/reproduce.md), [supply chain](links/README.md) | Separate populations, target units and cutoffs. Each has its own original-source ledger and replay |
| Verification | [Research tests](boundaries.py), [scenario generator](simulation.md), [report builder](report/build.py) | Ten edge tests include tolerance, sign reversals, exact reconciliation, sales recasts, no substitute peer, fit guard, detached scenarios and file preservation |

Counts such as `down_up` are actual-down observations called up. The denominator for an accuracy gain is the number of graded paired records. Severe errors swap positive and negative or up and down. Balanced accuracy averages actual class recalls. Macro F1 averages per-class F1. Undefined values remain blank. The crossed 95% ranges use 5,000 paired resamples with replacement over linked company clusters and forecast years, seed 1102. Single-axis alternatives are retained. Five or six later years give little information about calendar uncertainty. Extreme disagreement bounds allocate every unresolved disagreement to the same side and divide by all paired calls. They address missing grades, leaving missing signals outside that comparison. Regression R² uses the error of the early fitted constant as the denominator.

## Application regression evidence

[Seven batch receipts](regression.csv) cover all 330 test files under the repository guard, using pytest 9.1.1. The original verified run is `20261214T200121472435Z`. Two earlier attempts encountered browser waits for an external Mermaid resource. For the passing run the [test-only Chrome wrapper](runner/google-chrome) kept loopback available, disabled external hostname resolution and used the installed Chrome 157. No application page, application configuration, assertion or test was changed. **5,962 passed, one opt-in local AI check skipped** in `tests/test_risk_chat_independent_qa.py`. Remote asset availability and optional AI behavior were outside that passing evidence. The separate report browser check blocked all HTTP and HTTPS requests.

The normal replay verifies the batch list and prior logs. To rerun the software suite in fresh temporary data directories with example configuration, use `./.venv/bin/python -B research/company-outlook/cycle-14/regress14.py --run` from the project root. Each new run has its own ignored timestamped directory. Never substitute its logs into the frozen research record. No command in the replay initiates a release, settles a pending call or schedules future work.
