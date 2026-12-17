# Reproduce F-011 cycle 3

12/12/2026 · [Decision](README.md) · [Annual protocol](protocol.md) · [Additional forward study](prospective.md) · [Independent QA](qa/README.md)

Open [the interactive comparison](report/index.html) in a browser with JavaScript enabled. The file runs offline. Choose the early or final period and one of three sales checks. The default excludes the six final comparisons that used investment income as sales. Choose **Original sample** to see the frozen 414. The language button keeps both selections when switching between English and Hebrew. Expand **Missed outcomes and reversals by method** for class counts.

## Run locally

Run from the repository root using the project environment, with assertions enabled. The study used Python 3.14.4, NumPy 2.5.4 and HTTPX 0.28.1. The base revision was `dcd745e` with the existing local v6 implementation. The [method manifest](protocol.sha256) identifies the exact application and research files used. A clean checkout of that commit alone lacks those local changes. Preserve the matching version for later checks. If a hash changes, investigate before rerunning. Do not reseal altered predictions.

```bash
cycle=research/company-outlook/cycle-3
./.venv/bin/python -B "$cycle/replay.py"
./.venv/bin/python -B "$cycle/report/build.py" --check
./.venv/bin/python -B "$cycle/report/check.py"
```

The [replay](replay.py) checks both cycles' manifests, recomputes the controls, recreates both annual prediction sets before their grades, compares the sales screens, verifies the forward ledgers and reruns the [event](events/README.md), [finance](finance/README.md) and [QA](qa/README.md) calculations. It uses the retained extracts and in-memory reports. The [v6 wrapper](../cycle-2/engine.py) sets temporary paths, uses the example configuration and substitutes application stores before importing the service. No portfolio or authentication is required. The last command uses an isolated Chromium profile and the Python websockets package to test the report offline.

The following two commands also need the local public archives. The event audit can fetch missing public files if its archive is absent.

```bash
./.venv/bin/python -B "$cycle/replay.py" --source-check
./.venv/bin/python -B "$cycle/events/audit_sources.py" .runtime/f011-cycle3-events
```

- `.runtime/f011-cycle2/` supplies the earlier Q1 submission lists and original 95-call check.
- `.runtime/f011-cycle3/` holds other quarterly lists and 1,930 issuer responses. The `prospective/` subdirectory adds 19 issuer responses. [sources.csv](sources.csv) and [additional-sources.csv](additional-sources.csv) record SEC URLs, UTC retrieval times and SHA-256 values over uncompressed Company Facts JSON or the ZIP's submission list. [sources.py](sources.py) records how public data were sampled and acquired. Live retrievals can differ from the archives.
- `.runtime/f011-cycle3-events/` holds the original quarterly guidance sources. [Exhibits](events/inputs/exhibits.csv) identify their dates and file hashes.

The [protocol receipt](method.utc), [prediction receipt](forecasts.utc), [early](early.utc) and [final](final.utc) results record UTC order on 12/12/2026. The [decision inputs](protocol.sha256) were fixed at 18:51:13, [predictions](predictions.sha256) at 18:53:24, and results at 18:53:39 and 18:53:48. These are local integrity records. There is no external timestamp attestation. The [additional 50](prospective-record.json) were recorded at 18:59:15 after historical analysis and before the target reports.

## Inspect a comparison

Use [annual-review.csv](annual-review.csv) for one row per historical grade. Keep CIKs as ten-character strings. Join on forecast year and CIK. Filter `unsupported_sales` to blanks to omit groups with identified investment-income fallbacks. Also filter `conflicting_sales` to blanks for the stricter check. A flag identifies the issuer and the baseline or outcome filing involved. Leave both columns unfiltered to reproduce the frozen decision.

| Evidence | How to use it |
| --- | --- |
| [Early calls](early-predictions.csv) and [final calls](final-predictions.csv) | Read the issue date, fiscal date, original filing accession, v6 score out of 100, CIKs and candidate directions. The original issuer comes first, followed by space-separated peer CIKs. A blank rule has insufficient support. Rates and margins use percentage points. Coverage and liquidity ratios are multiples. |
| [Early grades](early-grades.csv) and [final grades](final-grades.csv) | Follow every forecast, including ungraded cases. The first failed check identifies the unavailable member. For graded cases filing dates are target first, then peers in saved order. A differing comparative sales amount flags a difference without inferring a restatement. |
| [Early](early-baseline.jsonl.gz) and [final](final-baseline.jsonl.gz) baseline extracts, [early](early-actual.jsonl.gz) and [final](final-actual.jsonl.gz) observations | Each compressed line is a JSON record. Use the original accession and date for the whole row. Fact entries contain concept, start date or null for an instant, end date and USD value. SEC fields use ISO dates. Exact fiscal ends come from reported periods. |
| [Coverage](coverage.csv), [missing inputs](missing.csv), [attempts](final-attempts.csv) and [batches](final-batches.csv) | Separate the sample, eligibility and follow-up. Batches group at most ten attempts within year and industry. The first matching reason controls the exclusion count. Individual missing fields overlap. |
| [Metrics](final-metrics.csv), [subgroups](final-subgroups.csv), [paired comparisons](final-paired.csv), [sales checks](review-metrics.csv) | Rates and intervals are fractions. Multiply by 100 to display percentages or gain in points. A column such as `positive_as_negative` counts actual positive results called negative. `corrected` and `spoiled` compare with v6. The paired file evaluates each variant and simple benchmarks on that variant's available rows. [Finance sensitivities](finance/revenue-sensitivity.csv) already express gains in percentage points. |
| [Controlled inputs](simulations.csv) and [results](simulation-results.csv) | One-based row number links each USD statement to the decimal oracle and observed output. Five revenue levels × five margins × seven free cash flow margins × three debt burdens × three liquidity ratios give 1,575 cases. Two peers are held constant. Both signs of capex are covered. Missing data, dates, exact boundaries and retries have separate checks. |

## Check future filings

Run only on a later date when reports are available. These are on-demand public data checks. They create separate UTC-stamped research directories. No schedule, account write or model change is involved.

```bash
./.venv/bin/python research/company-outlook/cycle-2/followup.py --refresh
./.venv/bin/python research/company-outlook/cycle-3/settle.py --refresh
```

Read the latest completed `grades.csv` and, when present, `metrics.csv` under the corresponding folder. Keep the ledgers separate. Check the original issuers and dates in every completed comparison before interpreting any improvement.

- **Original 95** use `.runtime/f011-cycle2/followups/` and the [original method](../cycle-2/reproduction.md). The recording-day refresh correctly stopped before making another observation. The archived recording-day check reproduced all 95 pending. [Sales scope flags](prior-ledger-sales.csv) are for interpretation only.
- **Additional 50** use `.runtime/f011-cycle3/prospective/followups/`. The [checker](settle.py) verifies the recorded ledger and prior completed snapshots. It uses SEC submissions to identify the first original filing and Company Facts from that accession. On retry it permits additions to incomplete evidence for the same filing while retaining prior facts. A source outage leaves affected groups ungraded. Different sales amounts, an incomplete comparison, late publication or a missing frozen peer cannot earn credit. A truncated submissions window can also prevent verification. Both panels have a 06/03/2028 deadline.
- The [study test](check_settlement.py) and [independent recovery test](qa/recovery.py) use isolated temporary folders and fictitious future filings. Their generated grades provide no evidence of predictive accuracy. The first real FY2026 outcome checks are still pending.

## Local verification

- The offline replay and the replay against archived SEC filings both passed. The event source audit matched all 85 scheduled releases, the four supplementary SEC updates and the saved source hashes. The [financial reviewer](finance/README.md) reconstructed the ledger from original monetary amounts, and [independent QA](qa/README.md) checked the source rosters, accounting, exclusions, calculations, receipts, missing data and retries.
- The offline chart passed 72 combinations across six widths, both periods, all three sales screens and both languages. Independent QA checked another 48 combinations, including keyboard interaction, mobile emulation, Hebrew direction and selection persistence. Testing used a disposable browser profile. Physical devices and assistive technology were outside these checks.
- Independent QA passed 205 isolated application tests covering Outlook, saved history, validation and localization. English and Hebrew Help still describe the same comparison and thresholds. The research added no application behavior or in-app Help changes. No user history was inspected.
- The initial full suite ran with `./.venv/bin/python -m pytest -q --disable-warnings -rs`. It had 5,946 passes, one opt-in skip and one timeout waiting for the initial sign-in page in `test_actual_authenticated_browser_question_funding_preview_and_explicit_save`. The whole affected risk-chat module passed on rerun, with 11 passes and the same skip. Independent QA also passed the timed-out test separately. The root cause of that timeout is undetermined. No test, browser timeout setting or application code was changed.
- A second full run with `--tb=short` reached 100% with 5,947 pass markers and one skip. The process ended with status 143 before its final summary, so this run alone could not confirm a clean exit. The two local logs are `.runtime/f011-cycle3/pytest.log` and `.runtime/f011-cycle3/pytest-recheck.log`.
- The final regression check passed. I collected all 5,948 tests and split the 329 files across six independent pytest processes with separate caches. Each process exited successfully. The recorded test IDs matched the original collection exactly, with 5,947 passes, one skip for the opt-in live local AI check and 5,682 warnings across the six runs. The earlier timeout passed again. The file groups, process logs and test lists are in `.runtime/f011-cycle3/regression/`. For a single-process rerun, use the full-suite command above.
