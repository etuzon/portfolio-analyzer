# Reproducing the seventh Company Outlook study

[Decision](README.md) · [Historical design](protocol.md) · [Guidance](events/README.md) · [Finance](finance/README.md) · [Independent checks](qa/README.md) · [Future observations](prospective.md)

## Verify the local record

Run from the repository root with assertions enabled. The default command verifies the inventories of cycles 2–7 before and after replay. It checks the expected simulation results, historical calls, separate outcomes, prior open forecasts, artificial settlements, guidance, financial reconstruction, independent calculations and the generated viewer. It never requests a new observation.

```bash
study=research/company-outlook/cycle-7
(cd "$study" && sha256sum --quiet -c checksums.sha256)
./.venv/bin/python -B "$study/replay.py"
```

Use either or both of the following options to reread the retained public documents and run two browser checks of the English and Hebrew report.

```bash
./.venv/bin/python -B research/company-outlook/cycle-7/replay.py --sources --browser
```

The run used Python 3.14.4, NumPy 2.5.4, httpx 0.28.1, websockets 17.0, pytest 9.1.1 and Chrome 157.0.8103.38. Preserve the earlier research and the [exact application files](protocol.sha256). The worktree already had changes beyond `dcd745e31de33ef69f30dce3e9dd9620b49748a3`. That commit alone cannot reproduce this run. The [v6 harness](../cycle-2/engine.py) uses example configuration, temporary data, mocked stores and in-memory financial statements. Application history and private configuration are outside the study.

The source option needs local public archives and receipts under `.runtime/f011-cycle2` through `.runtime/f011-cycle7`, including the cycle 3 prospective directory and the associated `f011-cycle4-events/forward`, `f011-cycle6-events`, `f011-cycle7-events` and `f011-cycle7-finance` directories. Current online documents can differ from the original bytes. Use the recorded extracts for a portable replay. The exact original filings, company identity, news context and narratives also require judgment.

## Sequence on 12/12/2026

| UTC | Record |
| --- | --- |
| 21:34:45 | [Financial hypothesis](finance/diagnostic.utc) |
| 21:34:55 | [Separate guidance method](events/method.utc) |
| 21:38:23 | [Simulation inputs and expected answers](controls.utc) |
| 21:41:00 → 21:41:05 | [Guidance predictions](events/predictions.utc) and [results](events/results.utc) |
| 21:42:25 | [Additional issuer notice review plan](events/audit-plan.utc) |
| 21:43:47 | [Historical method, sources and code](method.utc) |
| 21:44:11 | [Historical calls and both pending panels](forecasts.utc) |
| 21:44:20 | [Issuer review](events/audit.utc) |
| 21:44:26 → 21:44:46 | [Early grades](early.utc) and [final grades](final.utc) |
| 21:49:36 | [Prospective Q2 comparison selected after grading](registration/follow.utc) |
| 21:51:23 | [Corrected settlement reader](follow.utc) with byte-identical forecasts |

Receipts and SHA-256 hashes document local order. They have no independent timestamp authority. The two studies ran separately. Prior research, annual inputs, issuer metadata and files containing future reports were available before grading. The main study fixed both periods' forecasts before extracting the new Q2 results. The decision used the 2020–25 period once. There was no fitting after early results. See [guidance exposure](events/scope.md), [annual and quarterly overlap](README.md#how-much-of-the-evidence-is-new) and the [SEC archive description](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets). The historical archives have been reprocessed. This reconstruction cannot certify a perfectly unseen point-in-time sample.

## Trace a company and its peers

1. Retain leading zeros on SEC issuer identifiers (CIKs) and four-digit SIC industry codes. Join on forecast `year` and `cik`. The [attempts](attempts.csv) use the [cycle 6 baseline](../cycle-6/protocol.md) for June selections and [restored June 2020](baseline-2020.jsonl.gz). [QA](qa/evidence7.py) checked 61 rosters and 6,847 archived SEC Company Facts files. The three missing-source cases were earlier unusable Flora Growth records. [Source inventory](sources.csv) identifies 61 roster files and the 937 companies needed for the additional filing checks. [Submissions](submissions.csv) records 1,083 index files, including archived portions.
2. Follow the [eligibility checks](baseline.csv), [metadata flags](events.csv) and [interim inputs](inputs.jsonl.gz). For each candidate, take the first original eligible form by filing date, then test its actual period and accounting concepts. Do not move on to a later filing after a conflict. The screen withheld 175 historical issuer-years for possible control or registration changes. The 1,141 flagged records include other items and the open forecasts. The flags are review leads. Some conflict with the text of the original filing.
3. Find the frozen [prediction](predictions.csv). Compare `nine` and `third` with `v6`, `persistence` and `neutral`. A space-separated list gives the exact peers. Growth and margin spreads are percentage points. The [controls](simulations.csv) include raw USD amounts and expected classifications, with [fixed peers](simulation-peers.csv). All 3,675 distinct cases agreed, including 822 differences between the two interim calls. Artificial inputs test arithmetic and eligibility only.
4. In [early](early-grades.csv) and [final grades](final-grades.csv), `next` is the following standalone Q2, `annual` is the year of the forecast and `fourth` is its estimated fourth quarter. The inherited annual `deadline` field does not select quarterly results. The [filing rules](sources7.py) use the first original 10-Q through 30 September and first original 10-K through 30 June of the following year. The gzip files are JSON lines with unscaled USD amounts and ISO dates. A blank outcome retains its reason and the first affected member. Peer selection ends before grading.
5. The `exposure` field tracks familiarity with **annual** result filings. For **Q2**, `clear` excludes prior explicit quarterly facts, `unembedded` excludes overlap with later forecast inputs and `q3_known` marks an earlier interim accession. See the [definitions](outcomes.py) and [additional comparisons](supplement.py). The prior Q2 baseline, growth and margin [decomposition](components.py), sensitivities and financial examples came after grading. The previously seen groups remain in their own categories.
6. Reconcile the 5,737 batches in [early](early-batches.csv) and [final](final-batches.csv) results. Each batch of up to ten has separate rows for each horizon. In the metrics, each matrix row is an actual class. Balanced accuracy averages recall and macro F1 averages the three class F1 values. Reversals require opposite directional classes. Multiply rate differences by 100 for percentage points. The [primary table](final-contrasts.csv) subtracts the named comparator from nine months. [Q3 comparisons](third-quarter.csv) use Q3 as the candidate.

## Regression and browser checks

```bash
./.venv/bin/python -m pytest -q -rs --disable-warnings -o cache_dir=.runtime/f011-cycle7/regression/full.cache
```

The initial full invocation recorded 5,946 passes, one skip and a setup error. The scheduler fixture read an empty Chromium port file before the browser was ready. All four scheduler tests passed on retry. The full rerun divided the 329 sorted test modules into four disjoint groups using every fourth file, with separate caches and temporary data. Each pytest process exited successfully. The enclosing shell received SIGTERM after all four status files and summaries were saved. The [audit](regression.py) checks all 5,948 unique collected IDs by module, disjoint file lists, per-group counts, exit codes, skip identity and [log hashes](regression.sha256).

| Group | Modules | Passed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| 0 | 83 | 1,829 | 0 | 1,131 |
| 1 | 82 | 1,399 | 0 | 1,682 |
| 2 | 82 | 1,466 | 0 | 1,895 |
| 3 | 82 | 1,253 | 1 | 983 |
| Total | 329 | 5,947 | 1 | 5,691 |

The skip is the opt-in bounded local AI test at `tests/test_risk_chat_independent_qa.py:92`. Check the saved logs locally with `./.venv/bin/python -B research/company-outlook/cycle-7/regression.py`. Preserve the original log directory when repeating the suite. The [independent 209 tests](qa/README.md) cover saved history, validation, source periods and both languages. They overlap the full suite.

[Viewer tests](report/check.py) checked 240 states from 320 to 1,280 CSS pixels. Eight additional automated accessibility scans with axe-core 4.14.1 reported zero violations under the tested rules. [Independent browser checks](qa/report.py) checked 96 states through 1,440 pixels, including keyboard and right-to-left use. These were Chrome viewports. Physical mobile devices and assistive technology were outside the review.

## When results arrive

Use the [on-demand instructions](prospective.md) for the separate Q2 2027 and FY2026 panels. The [prior checks](../cycle-6/reproduction.md#when-results-arrive) must precede the two new FY2026 comparisons. Neither original panel had a later snapshot at recording. The corrected reader was tested with artificial positive, negative, neutral, missing, conflicting and corrupted records. No future observation was requested. Keep the separate [software](../cycle-4/events/forward/README.md) and [holiday](../cycle-6/events/forward/README.md) instructions for the six sales forecasts. No scheduler or live setting was changed.
