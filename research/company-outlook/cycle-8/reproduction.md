# Reproduce cycle 8

[Findings](README.md) · [Test rules](protocol.md) · [Financial reconstruction](finance/README.md) · [Independent checks](qa/README.md) · [Future filings](prospective.md)

## Verify the record

Use the repository root and run with assertions enabled. The default replay uses the stored public extracts. It checks the original files before replay, reruns the fixed models and synthetic cases, compares the historical results, reads the open ledgers without collecting evidence, and verifies the financial tables, report and independent checks. A recalculation cannot overwrite different locked content.

```bash
study=research/company-outlook/cycle-8
(cd "$study" && sha256sum --quiet -c checksums.sha256)
./.venv/bin/python -B "$study/replay.py"
```

Use either or both options for archived SEC evidence and local browser tests. All three invocations below are offline. The last requires the retained axe-core package.

```bash
./.venv/bin/python -B research/company-outlook/cycle-8/replay.py --sources --browser
./.venv/bin/python -B research/company-outlook/cycle-8/report/build.py --check
./.venv/bin/python -B research/company-outlook/cycle-8/report/check.py --axe .runtime/f011-cycle7-report/node_modules/axe-core/axe.min.js
```

The study used Python 3.14.4, NumPy 2.5.4, httpx 0.28.1, websockets 17.0, pytest 9.1.1, Chrome 157.0.8103.38 and axe-core 4.14.1. The working tree included changes beyond commit `dcd745e31de33ef69f30dce3e9dd9620b49748a3`. Preserve the files identified by [the method manifest](protocol.sha256) and prior research folders. The commit alone cannot reproduce this experiment. The earlier [v6 harness](../cycle-2/engine.py) uses temporary storage settings, example configuration, mocked application stores, and supplied financial statements. It saves no application forecasts.

The source option needs the [cycle 7 archives](../cycle-7/reproduction.md) under `.runtime/f011-cycle*` and the original documents under `.runtime/f012-finance`. Source URL, retrieval time and uncompressed content hashes accompany [Company Facts](../cycle-7/sources.csv), [SEC submissions](../cycle-7/submissions.csv), [Q3 originals](finance/sources.csv), [annual evidence](finance/annual.csv), [illustrations](finance/example-sources.csv) and [events](finance/transactions.csv). Re-downloading the SEC services today can return different data. Company identity, business continuity and the interpretation of footnotes require separate judgment.

## Order of observations on 13/12/2026

| UTC | Evidence |
|---|---|
| 18:06:47 | [1,521 synthetic profiles and expected outcomes](controls.utc) |
| 18:09:26 | [Method and decision rules](method.utc) |
| 18:09:28 | [All forecasts](forecasts.utc) |
| 18:09:49 | [Early results](early.utc) |
| 18:10:04 | [Final results](final.utc) |

The [financial plan](finance/plan.md) preceded the model lock. Before the lock we examined prior exposure by date and concept, earlier research, synthetic calculations, and sample input rows from the existing cohorts. The combined candidate was the sole primary test. No new Q1 outcome extraction began before all forecast files were recorded. Both periods were forecast together, then graded in order. Timestamps and SHA-256 receipts are local consistency checks without external time certification. Raw archives containing future periods existed before the experiment. Their reconstruction cannot establish an unseen historical vintage.

## Trace a forecast

1. In [predictions.csv](predictions.csv) use forecast year and CIK together, preserving leading zeros. The [annual roster](../cycle-7/attempts.csv) and [interim extracts](../cycle-7/inputs.jsonl.gz) identify selection and original accession numbers. The dated annual inputs come from the early and final June selections in cycle 6 plus the [2020 restoration](../cycle-7/baseline-2020.jsonl.gz). Open calls use their original annual baseline files. Each space-separated list of filings follows target then peers in stored order.
2. [model8.py](model8.py) reruns v6 and verifies the seven annual contributions against the original total and direction. Growth, margin and both add the corresponding Q3 components. The three columns beginning with `flat_` show the same relative weights with added gaps fixed at zero. [controls8.py](controls8.py) uses a separate decimal calculation over nine annual profiles, 13 growth rates and 13 margins with [fixed synthetic peers](simulation-peers.csv).
3. [quarter8.py](quarter8.py) selects the first original Q1 filing per issuer and period. The [early](early-first.jsonl.gz) and [final](final-first.jsonl.gz) extracts store unscaled USD amounts, filing identity, source dates and event flags. A missing `actual` in [early](early-grades.csv) or [final](final-grades.csv) grades means no grade. The first failure is in `reason` and `missing` lists all affected members. These records also carry the explicit prior-exposure, subtraction and aggregate flags. Read the [independent subtraction checks](finance/README.md) for limitations.
4. [measure8.py](measure8.py) uses one row per target and period. Rates in CSVs are fractions. A positive change favors the model named first. Each confusion row is an actual category. Balanced accuracy averages recall, macro F1 averages the three class F1 values. A missing class leaves both unavailable. Intervals resample the same rows for both methods, linked by target, industry, origin year or shared companies in separate comparisons. [Final checks](final-limits.csv) determine whether the proposed rule met the research criteria.
5. [diagnostics8.py](diagnostics8.py) reopens the known cycle 7 annual and Q2 labels only after the two Q1 locks. The matched rows require all three outcomes. Switches and alternative subsets explain behavior without changing the selected candidate. [check_follow8.py](check_follow8.py) exercises both remaining annual readers and the Q1 and Q2 readers with artificial responses, including corrupted snapshots. The [real observation procedure](prospective.md) is separate.

## Regression and presentation

```bash
./.venv/bin/python -m pytest -q -rs --disable-warnings -o cache_dir=.runtime/f012-cycle8/regression/repeat.cache
sha256sum --quiet -c research/company-outlook/cycle-8/regression.sha256
```

The full suite reported **5,947 passed, 1 skipped, 5,683 warnings** in 919.24 seconds. The skip was the opt-in bounded local AI acceptance test at `tests/test_risk_chat_independent_qa.py:92`. The runner restarted during execution. Pytest continued to completion and wrote its final summary to the retained log. The original wrapper exit status was lost. The independent 209 focused tests passed again with a recorded zero exit status, covering saved history, prospective validation, source periods and localization. Those tests overlap the full suite. The optional hash check uses the locally retained logs and timings.

The [report checks](report/check.py) covered 160 English and Hebrew browser states. Eight axe-core scans detected no violations under the rules exercised. [Independent checks](qa/viewer8.py) covered 80 more states across widths from 320 to 1,440 CSS pixels, including keyboard use. These were browser viewports. Physical devices and assistive technology were outside the test.
