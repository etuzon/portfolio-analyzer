# Reproduce the second review

Run from the Accounts Manager repository root. The calculation used Python 3.14.4, NumPy 2.5.4, HTTPX 0.28.1 and the existing project environment. The base Git revision was `dcd745e` with pre-existing local v6 code. The [protocol checksums](protocol.sha256) identify the exact working-tree copies. A clean checkout of that revision alone does not reproduce this state.

## Offline checks

```bash
cycle=research/company-outlook/cycle-2
./.venv/bin/python "$cycle/replay.py"
```

The [runner](replay.py) verifies [artifact hashes](checksums.sha256), recomputes scores and outcomes, regenerates metrics, repeats the control grid and exercises the research ledger with synthetic results in a temporary directory. Run with normal Python assertions enabled. Calculations use the original v6 parser, score and evaluation code. [engine.py](engine.py) substitutes in-memory reports and mocks the application stores before import with temporary configuration and storage paths. No user portfolio or credentials are needed. The runner fails if sealed inputs or original model files differ. When testing another model, preserve this folder and use a new research directory.

The additional local source check depends on the two ignored public archives already present in this workspace.

```bash
./.venv/bin/python "$cycle/replay.py" --source-check
```

- `.runtime/f011-cycle2/` holds the SEC Company Facts responses and quarterly filing metadata. [sources.csv](sources.csv) records UTC retrieval times, original URLs and SHA-256 of the decompressed JSON or the ZIP's `sub.txt` member. [collect.py](collect.py) and [roster.py](roster.py) document collection. Fresh online responses can change, so use the saved evidence for an exact repeat.
- `.runtime/company-outlook-review-20261212/` contains the first review's public evidence used for the [filing audit](filing-audit.md) and the two adverse-code checks. The [guidance pilot](events/README.md#reproduce) also includes small local extracts and a separate online check of the 16 originals.
- The [financial review](finance-review.md) independently calculates the results from the archived monetary facts. The [QA review](qa-review.md) records source, boundary, history and language checks. These are separate reviews of the same research evidence.

## Reading the files

| Files | Contents |
| --- | --- |
| [Protocol](protocol.md), [early seal](early.sha256), [final seal](final.sha256), [forward seal](forward.sha256) | The protocol was hashed before scoring. Both historical prediction sets were sealed before grading the early years. The final outcomes were opened afterward. Local digests detect changes against the retained files. There was no third-party timestamping service. |
| [Early](early-baseline.jsonl.gz), [final](final-baseline.jsonl.gz) and [forward](forward-baseline.jsonl.gz) baseline extracts | One UTF-8 JSON record per sampled issuer-year, compressed with gzip. Each fact contains a concept, start or null for an instant, end and reported USD value. The record supplies the CIK, original 10-K accession, filing date and annual period. Source dates in these machine files use ISO format. |
| [Early](early-attempts.csv), [final](final-attempts.csv) and [forward](forward-attempts.csv) attempts | Every attempted target, industry, missing fields and baseline exclusion reason. The unfiltered peer list is ordered by revenue distance before requiring all seven metrics. |
| [Early](early-predictions.csv), [final](final-predictions.csv) and [forward](forward-predictions.csv) predictions | Join on year and ten-digit CIK. Preserve leading zeros. Peers are CIKs in the same year's file. Scores are v6 points out of 100. Spreads are percentage points except current ratio and interest cover in multiples. The debt sign is reversed so positive means lower debt relative to sales. Blank factors are unavailable. |
| [Early](early-actual.jsonl.gz) and [final](final-actual.jsonl.gz) outcome extracts, [early](early-grades.csv) and [final](final-grades.csv) grades | The first qualifying annual observation or the reason for its absence. Filing dates are ordered target first, then its frozen peers. A changed sales comparison flags a difference in the next filing's comparative amount, without identifying its cause. |
| [Early](early-batches.csv) and [final](final-batches.csv) batches | Up to ten targets per industry and origin with scoreable and graded counts, mean accuracy, predicted/actual counts and coverage level. The batches do not determine peers. |
| [Early](early-metrics.csv) and [final](final-metrics.csv) metrics, [paired subsets](paired-subsets.csv) | Accuracy, balanced accuracy, macro F1, gain and uncertainty are fractions. Multiply by 100 for percent or percentage points. A column such as positive_as_negative counts actual positives predicted negative. Corrected and spoiled count changes relative to v6. |
| [Grid](simulations.csv) and [verdicts](simulation-results.csv) | Row number, starting at 1, links each synthetic input and independent decimal expectation to observed results. Seven sales levels × seven margins × three free cash flow margins × three debt burdens × three current ratios give 1,323 distinct cases. Each has two constant peers. Separate missing-field and tolerance tests are outside this count. |

## Check the next reports

The [research ledger](forward-record.json) was recorded on 12/12/2026. [May unemployment of 4.3%](https://www.bls.gov/news.release/archives/empsit_06052026.htm) put the forward cycle diagnostic in the tighter group. This uses the same May convention as the June replays. It ignores later macroeconomic developments. With only nine disagreements between the margin rule and v6, the forward sample may not resolve the uncertainty.

```bash
./.venv/bin/python research/company-outlook/cycle-2/followup.py --refresh
```

This is an on-demand check for a later date. It requests public SEC facts only for unresolved members, keeps the first observed filing, and writes a new UTC-stamped directory under `.runtime/f011-cycle2/followups/`. Read the grades and, once there are comparable outcomes, the metrics in the latest completed snapshot. A partial download is excluded from the next run. A change to any file listed in the prior snapshot’s checksum record stops the check. Later checks reuse the verified observation extract, without reading the raw downloads again. An absent peer leaves the comparison pending until the deadline and ungraded afterward. A later amendment cannot rescue an incomplete original. Running without the flag repeats the initial observation against its original archive.

The prospective application gate remains separate. These research records must never be copied into user history or treated as server-recorded validation observations.


## Verification on 12/12/2026

- The full local regression command was `./.venv/bin/python -m pytest -q --disable-warnings`. **5,947 passed and one was skipped** in 962.35 seconds. The skipped case requires explicit opt-in for a separate live local AI risk-chat test. Pytest recorded 5,679 warnings. The detailed progress log is at `.runtime/f011-cycle2/pytest.log`.
- Independent QA reran 158 focused tests, including saved history, the validation gate and English and Hebrew rendering. These used isolated test stores and fixtures. No private forecasts were read or modified. The in-app Help in both languages still describes the existing validation gate. This cycle introduced no application or interface change.
- All 1,323 controlled cases matched the frozen expectations. Independent checks compared roster membership, issuer identities, accession dates and retained facts with the original public archive. Simulated future checks exercised missing peers, recovery, duplicate records, changed results and rejection of later revisions. Future real-world accuracy is unknown.
