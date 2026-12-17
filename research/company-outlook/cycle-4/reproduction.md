# Reproducing the fourth Company Outlook study

[Decision and results](README.md) · [Annual method](protocol.md) · [Quarterly method](events/protocol.md) · [Independent review](qa/README.md)

## Replay the recorded evidence

Run from the repository root with Python assertions enabled. The first command checks the files in this directory. The second also verifies the cycle 2 and 3 inventories, reruns the studies from their saved extracts, checks the financial and QA calculations, verifies the pending calls and checks the [offline report](report/index.html) against the results. No new observation is requested.

```bash
(cd research/company-outlook/cycle-4 && sha256sum --quiet -c checksums.sha256)
./.venv/bin/python -B research/company-outlook/cycle-4/replay.py
```

Two additional checks are available independently or together.

```bash
./.venv/bin/python -B research/company-outlook/cycle-4/replay.py --sources --browser
```

- `--sources` rebuilds the annual extracts from archived public SEC responses and verifies the quarterly releases, original filings and annual recording-day evidence. It requires the retained archives under `.runtime/f011-cycle2`, `.runtime/f011-cycle3` including `prospective`, `.runtime/f011-cycle4` and `.runtime/f011-cycle4-events` including `forward`. The quarterly collectors can request missing public documents. A current download can differ from the retained snapshot. Preserve the original response and investigate a mismatch.
- `--browser` runs two separate English and Hebrew checks on the local HTML using disposable Chrome profiles. The page also opens directly without a server.
- The [runner](replay.py) executes [cycle 4 controls](controls.py) explicitly. The frozen annual script also runs the earlier cycle 3 controls through its shared imports. Only the 1,890 distinct cycle 4 profiles count toward this cycle. The 1,575 earlier profiles provide an additional regression check.

The tested environment used Python 3.14.4, NumPy 2.5.4, httpx 0.28.1, websockets 17.0 and Chrome 157. The working tree was based on `dcd745e31de33ef69f30dce3e9dd9620b49748a3` with existing local changes. The [method manifest](protocol.sha256) identifies the application and research inputs by hash. The base commit alone does not capture those changes. The [scoring harness](../cycle-2/engine.py) uses the example configuration, a temporary data directory, mocked stores and in-memory reports with saving disabled. It reads no portfolio or production history.

## Sequence on 12/12/2026

| UTC | Local record |
| --- | --- |
| 19:56:07 | [Historical quarterly method](events/method.utc) |
| 20:01:34 | [Quarterly predictions](events/predictions.utc) before [quarterly grades](events/results.utc) in the same second |
| 20:01:44 | [Annual method and code](method.utc) including the expected controls |
| 20:02:11 | [Both sets of annual predictions](forecasts.utc) |
| 20:02:17 | [Early annual results](early.utc) |
| 20:02:23 | [Final annual results](final.utc) |
| 20:14:41 | [Three quarterly forecasts for open periods](events/forward/record.json) |

These timestamps and SHA-256 hashes document the local order and allow changes to be detected. They have no external timestamp attestation. The historical filings were already public. An earlier outcome can appear in a later forecast's baseline. The [coverage and ownership audit](audit.py) and [sales review](lineage.py) followed the annual results and left the original calls and grades intact.

## Reading a forecast

[The source inventory](sources.csv) records the URL, retrieval time, archive folder and SHA-256 of the uncompressed Company Facts response or quarterly `sub.txt`. It covers 61 rosters and 3,716 issuer responses, including 443 new responses retained under `f011-cycle4`. [Sampling counts](sampling.csv) give exclusions for each origin. The [2026 roster](roster-2026.csv) is used only for the later attrition check.

1. Choose `early-` for 2012–19 or `final-` for 2021–25. Join on forecast `year` and ten-digit `cik`. Preserve leading zeros on CIK and industry codes. Human-readable dates use day/month/year. Raw records use ISO dates.
2. In `baseline.jsonl.gz` and `actual.jsonl.gz`, each line identifies an issuer and original filing or a reason evidence is unavailable. Each fact gives the reporting concept, start date or null for a balance, end date and unscaled USD amount. The 815 outcome records include shared peers and unavailable reports.
3. `attempts.csv` records eligibility and exclusions. In `predictions.csv`, `pool` lists eligible peers, `peers` the sales group and `other_group` the margin group. Compare `v6` and `margin_peers`, with scores in `score` and `other_score`. The fields `sales` and `margin` are separate exploratory rules. A blank indicates unavailable evidence where a value is required.
4. `grades.csv` retains every call, including unresolved groups. `comparisons.csv` includes only graded calls. [The combined ledger](annual-review.csv) presents both periods. The field `actual` is the observed direction and `outcome` is the fiscal end. `unseen_group` excludes reference result filings that were cycle 2 or 3 baselines. `unused_group` also excludes cycle 4 baselines.
5. In the metrics and paired tables, multiply accuracy, gain and their bounds by 100 to obtain percentages or percentage-point changes. Fields ending in `_pp` are already in points. Use each rule's matched rows. The [quarterly study](events/README.md) uses a separate sample and reports revenue in USD millions.

## Regression and verification

The standard full-suite command is `./.venv/bin/python -m pytest`. For this run the coordinator collected 5,948 test IDs from 329 files and ran six disjoint file groups with separate pytest caches. The recorded IDs in each group matched collection exactly. All groups exited successfully with 5,947 passes, one skipped opt-in local AI check (`tests/test_risk_chat_independent_qa.py:92`) and 5,681 warnings. Local collection, groups, logs and cache records are under `.runtime/f011-cycle4/regression/`.

Independent QA also ran [205 focused checks](qa/README.md) covering saved history, English, Hebrew, Help, reporting periods and validation. These overlap the full suite. The report passed 96 browser states and a separate 64-state review, including narrow emulated screens. No physical device was tested. An additional Ruff scan flagged style, imports and loop variables in the research scripts. The flagged callbacks run within their iterations. The sealed scripts were preserved for replay.

## Later observations

The two annual forecast sets were recorded on 12/12/2026. Same-day refreshes are rejected. When original FY2026 reports appear, verify the stored predictions first, then run the on-demand checks from the repository root. These two commands contact the public SEC service.

```bash
./.venv/bin/python -B research/company-outlook/cycle-2/followup.py --refresh
./.venv/bin/python -B research/company-outlook/cycle-3/settle.py --refresh
```

Review dated snapshots under `.runtime/f011-cycle2/followups/` for the [original 95](../cycle-2/forward-predictions.csv) and `.runtime/f011-cycle3/prospective/followups/` for the [separate 50](../cycle-3/prospective-predictions.csv). Check `complete.json`, `grades.csv` and, when available, `metrics.csv`. Preserve every original member, rule and dated observation. The second group requires unambiguous sales in both years. Leave missing, conflicting or late evidence ungraded through the 06/03/2028 deadline.

Follow the [separate quarterly instructions](events/forward/README.md) for first results by 31/03/2027 and original filings by 30/04/2027. No monitoring schedule was created. None of these records count toward application validation.
