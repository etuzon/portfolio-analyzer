# F-014 technical signal research

Use this standalone Linux runner to test the probability of a gain after a confirmed signal. It has its own files, worker, limits and bilingual dashboard. The default path needs no network or credentials. It never writes to the source CSV, dashboard application, portfolio or Company Outlook journal.

## V5 results filings and market volatility

[Read the V5 study and operating guide](v5.md) for the three tests of
prior SEC results filings and Cboe VIX history against 34 controls.
The [local dashboard](http://127.0.0.1:8716/) includes source coverage.
Run `./.venv/bin/python research/technical-analysis/v5.py serve --port 8716 --open`
from the repository root with the completed V2–V4 journals and verified
source files. V5 has no untouched outcomes and cannot activate predictions.

## V4 feature experiments

[Read the V4 comparison and operating guide](v4.md) for the V3 calibration
diagnosis, seven individual feature tests and 16 model rankings. The
[local V4 dashboard](http://127.0.0.1:8715/) reads the completed V2 and
V3 evidence and stores a separate journal. All scores are historical.

## V3 machine-learning dashboard

[Open the V3 guide and results](v3.md) for training, checkpoints, model rankings,
learning curves, feature importance and the independent audit. V3 reads the
completed V2 archives. It keeps its own journal. From the project root run

```bash
./.venv/bin/python research/technical-analysis/v3.py serve --port 8714 --open
```

## Open the V2 dashboard

Run from the Accounts Manager repository root, using the project environment. Install the research dependencies once if needed.

```bash
./.venv/bin/python -m pip install -r research/technical-analysis/requirements.txt
./.venv/bin/python research/technical-analysis/run.py serve --port 8714 --open
```

Open [the local dashboard](http://127.0.0.1:8714/). Choose **One cycle** or **Continue automatically**, then **Start research**. **Stop after this cycle** lets the worker finish and archive the current cycle. **Resume** continues a paused run or retries an interrupted one from its last intact checkpoint. Closing the browser or server leaves an active worker running. Reopen the dashboard on the same directory to reconnect. The loopback dashboard is for a trusted local computer. Keep its address private and do not expose it through a proxy.

Select an archived cycle to compare the two directions, four horizons and two data-quality settings. The ZIP includes the frozen hypothesis, estimates, exclusions, calendar folds, per-ticker results, calibration, audit and decision. Its dated records are local research data. Keep them private. Read [the first campaign review](review.md) for the observed results.

The worker runs offline by default. **Request separate Codex reviews** opts into external model calls for this campaign and may incur charges. Only the fixed method, aggregate metrics and summary history are sent. Role instructions and responses are separate from numerical execution. The shared restricted transport disables search, shell and other tools. Reviews can block a decision. They cannot generate executable models, change thresholds, bypass a stop or promote predictions. This setting is locked after Start. Local-only campaigns store empty external review objects.

## CLI

```bash
P=research/technical-analysis/run.py
./.venv/bin/python "$P" compare
./.venv/bin/python "$P" status
./.venv/bin/python "$P" reproduce 1
./.venv/bin/python "$P" export 1 /tmp/f014-cycle-1.zip
```

Reproduce runs the archived experiment again in a temporary directory and compares all eight model files and independent audit output. Export requires a new destination file. To test the controls with a separate, empty journal, keep the same directory for all commands. A repeated run on the same CSV provides no new validation evidence.

```bash
P=research/technical-analysis/run.py
D=$(mktemp -d)
./.venv/bin/python "$P" --state-dir "$D" start --one --wait
./.venv/bin/python "$P" --state-dir "$D" resume --auto
./.venv/bin/python "$P" --state-dir "$D" stop --wait
./.venv/bin/python "$P" --state-dir "$D" compare
./.venv/bin/python "$P" --state-dir "$D" serve --port 8766 --open
```

The default journal is ignored under `research/technical-analysis/.work/`. The source is `/etuzon/data/finance/accounts-manager/training-datasets/NASDAQ100_Historical_Data.csv`. Use global `--csv` only for a byte-identical copy. This run pins the file hash in `journal.py` and `audit.py`. Code hashes, package versions and input identity must agree on resume and replay. Restore missing files from a trusted backup if verification fails. Preserve existing evidence when investigating a blocker. There is no automatic reset, deployment, trading or model promotion.

## Frozen evaluation

- Freeze the 20-session high or low at the origin. Find the first strictly crossing close within H sessions. The target is a closing price H sessions after confirmation above the next open. A lower break tests a rebound. A missing trigger is excluded. Require the entire 2H grid window and restart at data gaps. The guarded sample also restarts on absolute moves over 40%.
- Use upper breaks over five sessions as the primary question. Report lower breaks and 10, 20 and 60 sessions separately. Reconcile 16 cells against the original V1 results in `reference.csv` before fitting. The original local study is in `.runtime/f014-csv/`.
- Use shared 2021–2026 calendar test years. Training includes only earlier fully matured labels. Test windows crossing year boundaries are excluded. Preprocessing uses training data only. The two historical controls can update as earlier labels mature. Compare on exactly matched events.
- The five prespecified candidates are regularized logistic regression, shallow random forest, shallow gradient boosting, logistic with candle inputs and logistic with lagged breadth. Each is separately fitted at origin and confirmation. The origin model tests whether waiting adds information.
- Brier loss is mean squared probability error. Smaller is better. Positive gains favor the candidate. A constant 50% forecast has loss 0.25. Calibration error weights absolute forecast versus observed gaps across five probability bins. Bias is mean forecast minus observed rate.
- Require at least 500 matched alerts, 30 tickers, 12 quarters and three years. Require calibration error at most 0.05 and absolute bias at most 0.03. Both primary samples must gain at least 0.002 against V1 and historical ticker frequency with a positive lower 95% bound. The standard primary comparison must also clear that test against the best previous confirmation candidate. Use 2,000 paired quarter resamples. Half-year intervals are sensitivity checks against the within-cycle controls.
- Stop on a QA veto, insufficient primary evidence, a Director stop, two consecutive cycles without verified progress or five total. A user pause permits later resumption. A finished campaign stays closed. The audit independently rebuilds events, data transforms and scoring. It also checks logistic fit conditions and issued probabilities. Trees have no independent second implementation.
- Use only for development. The CSV was previously examined, lacks dated membership and explicit actions, and cannot establish prospective performance. Block intervals condition on fitted models and omit selection uncertainty.

## Tests

```bash
DATA_DIR=$(mktemp -d) CONFIG_PATH="$PWD/config.example.yaml" ./.venv/bin/python -m pytest -q research/technical-analysis tests/test_technical*.py
```

The browser tests use an available Chromium installation. The optional review transport is stubbed in these tests.
