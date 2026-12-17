# Reading and reproducing the research

[Findings](README.md) · [Standalone HTML](report/complete.html) · [Browser controls](report/README.md) · [Independent verification](qa/README.md)

The standalone HTML includes both languages and all interactive observations. Open locally in a browser. The original disclosures are accessed by direct links, which require a network and may depend on issuer availability. Keep the folder together for CSVs, source tables and review notes. No running application, credential, portfolio, external submission or future task is involved.

## Query the underlying data

[The SQLite export](evidence.sqlite3) contains 76 source tables totaling 32,013 records, plus source_manifest and four views. These are evidence and repeated presentations of results, not independent experiments. The [builder](database.py) reads an explicit list of published research files only, including four exposed Cycle 17 tables. CSV columns remain text to preserve precision, units and leading zeros. Blank cells become SQL NULL. A literal conflict is never a numerical zero. Query read-only. Run this example in the Cycle 18 directory.

```python
import sqlite3
db = sqlite3.connect('file:evidence.sqlite3?mode=ro&immutable=1', uri=True)
print(db.execute("""
    SELECT count(*), sum(event), sum(warning=event), sum(q3=event),
           sum(cycle17=event), sum(severe AND NOT warning)
    FROM matched_year
""").fetchone())  # (69, 21, 41, 38, 32, 5)
for row in db.execute("""
    SELECT name,decision,assessment,round(change_pp,3),q3_source,result_source
    FROM annual_errors WHERE severe ORDER BY change_pp
"""):
    print(row)
```

* **decisions** lists all 3,100 US attempts. **matched_year** contains 69 common grades and their note scope. **annual_errors** lists 16 misses and 12 false alarms. **investor_sources** links 58 financial source records to the analyst's two investigations. **indicators** and **stories** supply the bilingual content. The [Cycle 17 archive](../cycle-17/evidence.sqlite3) is separate.
* **inputs** and **later** contain first filings for exposed CIK, period, year and accession keys. Include all four identifiers. Exact fiscal intervals, accepted timestamps, form and filing dates are required. A shared accession can contain two issuers. Dollar facts are in USD. The prev_ prefix is the comparison in that statement. September historical balances come from separate originals. The [source map](../cycle-16/sources.csv), [field mapping](extract.py), [SEC data documentation](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) and [first-filing rules](../cycle-16/protocol.md) give the retrieval basis. The public archives were obtained later. No contemporaneous vendor availability is implied.
* **calls** is the historical lock with no future labels. **ledger** attaches outcomes and corrections. A 1 means warning, or event in an outcome column. A 0 is a known non-warning or non-event. Blank is unknown. Printed fixes retain original eligibility. Signed dollar differences and per-share comparisons retain signs. Margin changes are percentage points. Sales growth is percent. Filed is the original Q3 date. Lead counts days from 12 December to the later filing, notice from the latest required input date for the main tag test. The current year includes the first nine months. Q4 is the remaining inferred quarter. Q1 is the next entirely future quarter. Long measures FY Y+2 against FY Y+1.
* **matched** first requires every listed method and therefore has a reduced attempts denominator. **pairs** preserves all attempts for each horizon and requires one common reference. **ranking** records matched contributions versus Q3 with total issuance alongside. **subsets** compares to Q3 and annual separately by issuer industry, manufacturing, policy-rate regime, earlier comparative consistency, membership and year. Never sum slices. **risks** uses the common forecasts for separate outcomes. **secondary** covers pairwise alternatives. The 8-K screen uses the [earlier event ledger](../cycle-17/later_events.csv) with complete coverage flags. The [SEC form](https://www.sec.gov/files/form8-k.pdf) defines the items. Zero observations of an event in a sample give no measurable recall.
* True positives are declines caught. Precision divides by warnings. Recall divides by declines. Specificity divides correct non-warnings by non-events. Balanced accuracy averages recall and specificity. An undefined ratio stays blank. Severe misses require an operating decline beyond the threshold and a strictly positive-to-negative turn. Gained, lost, added and removed are record-level changes vs the named reference. The net accuracy difference in points is 100 × (gained − lost + removed − added) / grades. Missing disagreement bounds put all unresolved differences against or for the candidate over issued pairs. Undefined forecasts never count as agreement.
* Intervals resample entire transitive target/peer components and origin years independently with replacement, then multiply the two counts for each observation. Both methods receive the same weight. Seed 1812, 5,000 draws, percentile endpoints 2.5% and 97.5%, positive denominators only. Fewer than two groups or years suppresses an interval. The accuracy and paired differences are descriptive, unadjusted for many tests. They do not replace the existing Wilson threshold. The strict mathematical decline test was checked independently against the inherited 1e−10 point tolerance. No grade changed.
* **notes** and **note_metrics** preserve the distinction between full movement, closed runoff, limited and explicit attribution. Initial locators and first_review are historical breadcrumbs. Search the dated original for the account label and the amounts together. Text-reader line locators can move. The annual check searched for reported amounts using known numbers, including adjacent statement or discussion lines. It was not blinded. **losses** stores USD observations and a separate printed scale. Each interpretation uses printed units. [QA original checks](qa/originals.csv), [loss amounts](qa/loss_receipts.csv) and [pipeline amounts](qa/pipelines.csv) are separate.
* **quality** tests persistence over both full years. **growth** uses the previous cycle's matched numeric forecasts, harmonized for affected sales bases in [reconcile.py](reconcile.py). A lower operating margin here means any decrease. The primary warning has a separate half-point hurdle. The trend control for EPS uses nine-month diluted EPS directly. No summing per-share amounts. Compare [original](growth_original.csv), [correction log](growth_audit.csv) and [entire component excluded](growth_excluding.csv). The old and recomputed residual Q4 flags agree.
* [Homebuilder inputs](builders_inputs.csv) and [outcomes](builders_outcomes.csv) use USD thousands and houses. [MYR](project_inputs.csv) uses USD millions, with a separately reported claims balance. [Israeli exposures](finance/method.md) record the currency scale and reported price basis for each source. [Independent order tests](qa/challenge.md) use each issuer’s published currency and scale. [Market](market.csv) is a separate holding-period illustration from original performance indices. AMC is a price series. Paramount’s two classes count as one decision. [Additional tables](market_supplement.csv) came from separate copies. No result is folded into an accounting signal.

## Research order and reproducibility

[Protocol](protocol.md), [timestamp](protocol.utc) and [digests](protocol.sha256) precede the US calculations, following earlier studies and a concept availability scan. [Frozen predictions](freeze.sha256) precede matching to the later filings. Prior outcomes were public and already exposed. Hashes document the order locally and do not create blinded evidence. The control histories and pipeline sensitivity are inherited. Note refinements, attrition, project revisions, growth repair, holdings and source challenges are subsequent diagnostics. The [builder exercise](builders_design.md) was selected after the main test and annual document URLs were discoverable beforehand. The [analyst design](finance/method.md) and the [reviewer's list](qa/selection.md) have separate timestamps and purposes. Both independent historical samples stay retired. No unused selection rows enter this export.

Use the project checkout and its existing Python environment. The replay creates an isolated temporary sibling and checks regenerated tables and views without modifying prior cycles. It uses local historical snapshots only with the archive option. It never starts the application. The verified environment used Python 3.14.4, NumPy 2.5.4 and SQLite 3.46.1.

```sh
py="$PWD/.venv/bin/python"
cd research/company-outlook/cycle-18
sha256sum --quiet -c checksums.sha256
"$py" -B replay.py --archive
```

Without local SEC snapshots omit the archive flag. The replay still requires the earlier project research for exact prior history and labels. [The independent suite](qa/README.md#reproduction) documents its source checks and runtime. [The two offline UI checks](report/README.md) use Chromium, Playwright Core and axe-core. The optional supporting archive contains the current study files and the four prior tables embedded in SQLite. Earlier relative project links require the full checkout. Fingerprints check integrity. Software tests cannot establish reliable prediction.
