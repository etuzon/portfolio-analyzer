# Reproducing the local study

[Research](README.md) · [Historical scope](history.md) · [Methods](methods.md) · [Source investigations](investigations.md) · [Independent verification](qa/README.md)

Open [the interactive report](report/index.html) in a browser. Use the language button for Hebrew. It contains all four US horizons, coverage, the 69 prior cases, financial investigations, a separate Australian review, investment actions and source links. No server, account, spreadsheet or external library is required to view the data. External sources require a network. Keep the surrounding study folder for the linked audit files. Source dates in machine-readable files use ISO ordering, financial amounts retain their recorded precision, and empty cells remain unknown.

## Rebuild and check

In the full research workspace from the repository root, run these commands with the project Python environment and NumPy. [The replay](replay.py) operates on a temporary copy inside Cycle 19. It uses the earlier published US files, the same exposed and accession-limited US archive and the explicit historical proxies. It does not open the application, a runtime database, prospective records, earlier retired challenges or an unopened pool. A loose copy of only Cycle 19 can be read independently but lacks the older research dependencies for a full reconstruction.

```bash
export OPENBLAS_NUM_THREADS=1
./.venv/bin/python -B research/company-outlook/cycle-19/replay.py
./.venv/bin/python -B research/company-outlook/cycle-19/check_delivery.py
```

The replay verifies the original [US roster](roster.sha256), [protocol](protocol.sha256), [pre-outcome calls](freeze.sha256), [Israeli predictions](finance/freeze.sha256) and [Australian locks](qa/challenge/frozen.sha256). It rebuilds the US extraction, scores, sensitivity analyses, observed Israeli and investor calculations, the already published QA comparison, interactive file and database, runs independent checkers and byte-compares the outputs. The Australian result is now retired. Replay audits the one published test, without selecting a new model on it. Timestamps and local digests demonstrate consistency, not external preregistration. SQLite file bytes can depend on the SQLite library. For content verification use [QA's database audit](qa/db_audit.py).

The [browser guide](report/README.md) explains additional checks using Chrome, Node, Playwright Core and axe-core. Run `node research/company-outlook/cycle-19/qa/review_ui.cjs` on the same external Node module path for the separate tests. The local runs exercised English and Hebrew at desktop and phone widths, including the 320 px cases. There was no physical screen-reader test. The [local source guard](before.sha256) covers the request, backlog and existing application, test and web files selected before work. Historical source and contract preservation are also checked in the replay. No application release files, private configuration or app state enter the research database.

## Query the evidence

[SQLite export](evidence.sqlite3) holds **108 source tables, 55,748 records and 1,699,613 fields**, a manifest and four views. Many are repeats for different scenarios, time horizons and evidence scopes. Do not count them as independent observations. [The builder](database.py) loads the local CSV, PSV and JSON files, cross-checks hashes and ordered cells, validates the views and atomically replaces only the study export. Use immutable, read-only mode when inspecting. Run from this folder.

```python
import sqlite3
db = sqlite3.connect("file:evidence.sqlite3?mode=ro&immutable=1", uri=True)
print(db.execute("select count(*),count(actual),sum(actual),sum(severe) from decisions").fetchone())
# (781, 667, 262, 53)
print(db.execute("""
 select coalesce(wrate,'unknown'),count(*),sum(actual),sum(severe)
 from decisions where both_quiet='1' and actual is not null group by wrate
""").fetchall())
# NULL 217 / 86 / 12, quiet 10 / 6 / 1, alert 10 / 6 / 0
print(db.execute("select name,year,signal,days from joint_misses order by year,name").fetchall())
print(db.execute("select count(*),count(net_pct) from writeoff_actions").fetchone())
# (46, 23)
```

Identifiers including CIK are text. Cast a number explicitly for ordering. Empty delimited fields are NULL. An issued zero means a rule did not trigger, a one means it did. For the linked data, join US decisions on horizon, CIK and origin year, entity facts on CIK and year, and market actions on the note ID. Do not join on a current ticker or name. Each table's path and digest are in source_manifest, directory components separated by underscores. The JSON tables store a key and a serialized payload. The two Australian PSV files retain original component arithmetic. Input statements may include signed amounts even where a particular method had to abstain.

## Evidence map and limits

| Question | Source and calculation |
|---|---|
| Prior results and eligible rows | [Old reconciliation](baseline.py), [roster](roster.csv), [original comparisons](old_support.csv), [historical switches](contract_scope.csv). The historical US database was read immutable and only on the named published tables and views. |
| Frozen fields | [Extract](extend.py) restricts additional fields to original September accessions. [Input values](inputs.csv), [peer list](sector_inputs.csv), [expanded fields](extended.csv), [predictions](predictions.csv), [call definitions](issue.py). Prior extracts in the original project supply the published observations. |
| Grading and missing evidence | [Attach](attach.py), [ledger](ledger.csv), [scoring](score.py), [broad pairs](pairs.csv), [common](common.csv), [slices](slices.csv), [omissions](omit.csv), [additions and vetoes](overlay.csv), [alternative labels](secondary.csv). Use the reference and target columns. Accuracy and interval fields are percentages. Wrong-way switches show up explicitly. |
| Accounting and timings | [Transcribed debit pairs](note_readings.txt), [statement rows](statements.csv), [quarter ledger](timeline.csv), [form index](filing_index.csv), [13 detailed timings](severe_timing.csv), [June and September readings](interim.csv), [issuer supplements](qa/news.csv). Reader line numbers depend on the web rendering. Locate the named consolidated statement or allowance roll-forward and the amounts for a stable cross-check. The small lookup table is a working subset of the form index. |
| Corrections | [Provisional scopes](as_tagged/notes.csv) are the superseded determination, before the PLPC net wording check. [Final readings](notes.csv), [alternative scopes](finance/scope_changes.csv), [effects](field_effects.csv) and [paired recalculations](field_scores.csv) keep the distinction between data scope and changing a rule. |
| Other countries and owners | [Finance receipts](finance/fetches.csv), [publication records](finance/transmissions.csv), [US accepted times](finance/us_dates.csv), [investor sources](investors/sources.csv), [Australian originals](qa/challenge/sources.csv), [outcomes](qa/challenge/later.csv) and [later dated clues](qa/challenge/clues.csv). Preserve the different units and fiscal dates. |
| Market action | [Price observations](prices.csv), [vendor requests](price_sources.csv), [cash amounts](cash.csv), [additional ex-dates](tru.csv), [calculations](market.py), [annual exit register](returns.csv). Underlying series are split-adjusted and the entry/exit columns also show unadjusted prices. See [specific actions](investigations.md#the-investment-test). |

The public SEC HTML reader supplied the 46 inspected allowance notes after [automated downloads](receipts.csv) failed. The failure log and unavailable list are retained so a missing local PDF is not mistaken for missing economics. The US study uses issuer links and manual transcriptions plus the earlier point-in-time extracts. Additional analyst source checks include documents retrieved through the public web reader. These do not claim a local byte hash for every SEC page. No credentials were sought. Some providers serve redirects, changed web pages or unavailable histories. A fresh download is distinct from replaying the recorded evidence.

**Optional price ingestion.** [The vendor downloader](prices_fetch.py) and [raw price extractor](market_extract.py) are provenance utilities, excluded from replay. Reconstruction from the dated source feeds needs lxml and DuckDB. Raw price tables came from [HexQuant](https://huggingface.co/datasets/HexQuant/Stocks-Daily-Price/tree/cdc5ccc0a7b34bd0a5969a538ed49939051969e9/data), four 00000 through 00003 parquet parts in order under .scratch/q0.parquet through q3.parquet. The [four original hashes](quotes.sha256) identify those discarded temporary downloads. The 5Y endpoint moves. Use only matching vintage responses with [recorded hashes](price_sources.csv) in a separate copy if reproducing ingestion. The arithmetic and timing checks run on the supplied observations offline. Paid balances, estimated costs to finish, actual loan drawability, first market knowledge and live fill prices remain unknown wherever original evidence is insufficient.

## Delivery verification

The [final log](replay.log) records two successive sets of digest checks around the calculations, independent verification and comparison of 110 files. The tested environment used Python 3.14.4, NumPy 2.5.4 and SQLite 3.46.1. The [delivery check](check_delivery.py) also checks that the headline tables match the stored comparisons. Open the report after extracting the local archive. Full source reconstruction, references to older cycles, and checks against the maintained skills and the workspace guard require this project's existing directory layout. No raw download cache is packaged.
