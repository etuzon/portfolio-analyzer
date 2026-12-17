# Evidence and reproduction

15/12/2026 · [Conclusion](README.md) · [Interactive report](report/index.html) · [Financial review](finance/review.md) · [Independent checks](qa/README.md)

Open the HTML file directly in a browser. It includes both languages, all data required to explore the report, and links to original public reports. Those external links need internet access. See [report controls and tests](report/README.md). Nothing here depends on a running Accounts Manager service or a portfolio. No market orders, live databases, validation records or future schedules are involved.

## Query a local copy

[The SQLite research file](evidence.sqlite3) has 38 CSV tables, a bilingual methods table, a manifest and two views. It is a standalone copy of public historical evidence, entirely separate from application data. [The builder](database.py) imports only an explicit list of exposed records. It contains no Finnish evaluation panel or protected material. All source columns are stored as text to retain precision, original units and leading zeros. Empty CSV fields become SQL NULL. A literal conflict remains a conflict. Never cast it directly to zero. The two views return numeric flags where needed.

Open read-only with a SQLite viewer. Equivalent Python from this folder follows.

```python
import sqlite3
db = sqlite3.connect("file:evidence.sqlite3?mode=ro", uri=True)
print(db.execute("""
  SELECT count(*), sum(actual), sum(warning=actual), sum(q3=actual),
         sum(annual=actual), sum(frozen_q3=frozen_actual)
  FROM decisions WHERE horizon='future' AND common_sample=1
""").fetchone())  # (508, 202, 241, 257, 274, 255)
for result in db.execute("""
  SELECT name, year, error, round(outcome_pp, 2), q3_source, result_source
  FROM annual_errors ORDER BY outcome_pp LIMIT 10
"""):
    print(result)
```

* **decisions** has 3,100 rows and the two pipeline companies’ source checks with the original eligibility. An origin year is the year of the 12 December decision. The field called annual refers to the prior reported annual trend. A flag of 1 means warning or event. The q3, annual, warning and actual columns apply the printed correction where available. The other issuers retain the automated amounts. Compare frozen_q3, frozen_early and frozen_actual. The field common_sample marks rows for which all ten main methods and the outcome exist.
* **annual_errors** holds the 106 misses and 161 false alarms on those 508 cases. **ledger** is the unchanged mechanical comparison with all input indicators, predictions and later labels. Do not train on the whole table. The prediction and outcome files are separate in the original research folder.
* **original_inputs** and **original_later** contain date, firm, form, accession, source URL and base amounts. Join the extra facts on cik, period, year AND acc. For example, join a 2023 origin to a Q3 2023 input or FY 2024 outcome for horizon future. Dollar facts are in USD or USD/share. Ratios expressed as percentage changes and margin deltas in the ledger are in percent and percentage points respectively. Absolute profit deltas are signed dollars. Prefix prev_ means a comparative in the same original document. For a stock from a previous September look up that original report separately.
* **israel_notes** links notes_id, q3_id and result_id to israel_sources.id and israel_statements.id. The 36 filing amounts are USD thousands. **backlog**, **guided_cases** and **transfer_cases** use USD millions. **organic** uses percentage rates. See the source manifest for files and hashes. Keep every local sample distinct.

## Research order and source boundaries

1. The [protocol](protocol.md) and [original hashes](protocol.sha256) precede extraction. The inherited [public archive method](../cycle-16/protocol.md) applies. Preserve 12 December origins for calendar filers across 2020–25, with horizons ending at Q1 2026 or FY2025. Base sales and income come from the first eligible original non-amended filing. Acceptance and filing dates must be within the applicable window. Preserve each document’s own comparative. Exclude incompatible concepts, missing or conflicting values, nonpositive sales, nonpositive residual sales and broken period overlaps. See [EDGAR API documentation](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) and the [source index](../cycle-16/sources.csv). Archived public retrieval dates come later than the simulated decisions. This is a retrospective reconstruction with dated observations, not a real-time historical feed.
2. [Extraction](extra.py) is restricted to the exposed targets and accession windows. There are 2,587 extra input records and 2,189 later issuer, period and accession records, including three shared filings, across 401 potential target issuers. They are new variables extracted from existing public material. They are **not** 4,776 newly independent filings. [Events at decision](inputs_events.csv) and [subsequent events](later_events.csv) include blank placeholder rows for no selected item and coverage flags. [Item definitions](https://www.sec.gov/files/form8-k.pdf). No reported item is evidence of absence only for that filing screen and coverage window. Issuer distress can go unreported.
3. [Forecast generation](predict.py) uses only original inputs and pre-2020 training outcomes. [The frozen predictions](predictions.csv) and [their hashes](predictions.sha256) precede outcome extraction. [Grading](study.py) checks prior labels exactly. Identity and population remain fixed. Local timestamps and digests document order. Earlier historical results were already known. They cannot prove external custody.
4. [Challenges](diagnostics.md), [guidance](guidance_design.md), [industry transfer](transfer.md) and [reinvestment and organic tests](business.md) are after the main findings. [Controls](controls.py) compare each factor with Q3 and annual, and then with all controls on factor-specific common support. [Printed totals](printed.csv) are hand-transcribed from the [listed filings](printed_sources.csv). [Source sensitivities](scope.py) recheck the identity joins, recalculate own-company comparisons and remove a complete connected group. No frozen forecast was changed.
5. [The analyst](finance/review.md) cross-checked the original panel, reconstructed 15 annual-note decisions from 36 Israeli documents and reviewed individual cases. [Independent QA](qa/README.md) checked the arithmetic, labels, intervals, original documents and browser. Its [separate historical sample](qa/helsinki.md) has 55 original issuer reports. QA froze the selection and inputs before its outcomes, then retired the comparison. Do not use it for development. The unused portion was not queried. There is no new blind trial of a future year.

## Reading the tables

* [All methods](metrics.csv) pairs each method with the Q3 signal and an observed outcome. [Common](common.csv) restricts first to the ten main controls with simultaneous availability. Its attempts column is therefore smaller than the starting roster. [Subsets](subsets.csv) uses method-specific pairs. [Additional targets](other_common.csv), [growth](growth.csv), [quality](quality.csv) and each note study use their own matched denominators. [Factor formulas and cautions](factors.json) are mirrored in the report. The 43 warning hypotheses are single tests. A signal’s contribution is the change versus its matched reference. It is neither a causal attribution nor a model weight.
* Issued counts include both warnings and non-warnings. Paired requires the control. The n column additionally requires a graded outcome. Missing inputs and missing outcomes remain in the ledger. No replacement peer or imputed observation. TP is an event caught, FP a false alarm, FN a miss and TN a correct non-warning. Accuracy is (TP + TN)/n, balanced accuracy is the average of recall and specificity. Precision is TP/(TP + FP), recall TP/(TP + FN). Macro F1 averages class-specific F1. Undefined statistics are blank. A severe miss requires a margin event crossing from positive to negative operating income.
* Wins minus losses over n is the paired difference in accuracy. Saved and added refer to net misses prevented and extra false alarms relative to the exact control. Bounds on ungraded cases put every unresolved disagreement in turn against and for the tested method over all issued pairs. These are distinct from uncertainty intervals.
* For each interval, independently sample linked issuer components and origin years with replacement and multiply the counts at each intersection. Use 5,000 draws and seed 1712, retaining nonzero denominators. Report 2.5th and 97.5th percentiles. Suppress intervals without at least two groups and years, with an additional class check for miss and false-positive rates. These are descriptive, unadjusted for multiple testing. They cannot remove selection, shared macro shocks or look-ahead in prior research choices. See [the QA challenge](qa/README.md) for a separate resampling implementation and year-only test.
* Eligibility by scheduled origin prevents requiring future survival. The initial roster itself was historically selected. Administrative loss to follow-up, changing business scope, the public archive’s selection and reporting of optional note disclosures can all bias results. There is no precise population error estimate for the eligible firm universe.

## Local replay

From this directory, with Python 3.14, NumPy and the existing exposed historical folders present, use the following commands. No application imports or external access are required. The archive option additionally needs the existing local public SEC source snapshots. The default replay uses the four provided extracts. Both operate in a temporary output directory and compare the results byte for byte.

```sh
sha256sum --quiet -c checksums.sha256
../../../.venv/bin/python -B replay.py
../../../.venv/bin/python -B replay.py --archives
../../../.venv/bin/python -B database.py
```

[Replay](replay.py) checks 2,408 deterministic threshold fixtures plus invalid domains, ties, changed comparatives, invalid residuals and EPS. They contribute zero financial evidence. The original filing replay regenerated 32 CSVs including the four extracts. The SQLite build checks its integrity, counts, issuer-period-accession joins and the two views. It refuses to replace a different existing file. Hash equality of a rebuilt SQLite file requires the same SQLite version. The [browser](report/README.md), [finance](finance/review.md) and [QA](qa/README.md) folders give their separate commands.

The regression run used isolated temporary data and the example configuration. It returned 5,962 passes and one opt-in local AI funding-chat test skipped, with 5,701 warnings. This unrelated skip does not affect the historical arithmetic or offline browser acceptance. A separate before/after hash comparison checked 600 application, web and test files. The web dashboard and all runtime workflows are outside this study.
