# Evidence, definitions and local replay

15/12/2026 · [Findings](README.md) · [Interactive reader](report/standalone.html) · [Independent review](qa/README.md) · [Design](protocol.md) · [Chronology](sequence.md) · [Handoff](handoff.md)

## Open without a server

Open report/standalone.html in a current browser. Select Hebrew or English at the top. The single file contains everything needed to explore the data offline. Preserve the report directory and adjacent folders in the extracted archive for local evidence links. The publisher links need a connection. The archive contains extracts, calculations, code and source receipts. The original captures, private and runtime data, historical repositories and external skills are outside the portable archive. A repository checkout provides prior relative links. Raw-byte replay requires the original locally held public captures.

From this directory, this first check uses only standard Python and the portable files. The full manifest excludes the manifest itself, the compressed distribution and working downloads.

```sh
python3 -B verify.py
sha256sum -c --quiet manifest.sha256
```

In the same research workspace verify the prior and production boundaries independently. The pre-work skills include earlier changes by others. The prefix inventory records unchanged content separately from Cycle 22 additions. The role and finance guides and earlier research were indexed at the outset. Do not regenerate the pre-work hashes using current files.

```sh
sha256sum -c --quiet readings.sha256 universe.sha256 protocol.sha256 first.sha256 freeze.sha256 skills_after.sha256
(cd ../../.. && sha256sum -c --quiet research/company-outlook/cycle-22/preserved.sha256)
```

For the independent full source, numeric and reader checks, use the existing virtual environment, local Chrome with Playwright Core and axe-core. Use the independent source replay only on the original captures. It checks the saved first readings without replacing them. There is no reason to rerun any download, issue any calls, change the database or settle anything. The checks exercise research materials only. The application's test suite and deployment workflow were outside scope.

```sh
P="$(pwd)/../../../.venv/bin/python"
export OPENBLAS_NUM_THREADS=1
"$P" -B qa/replay.py
"$P" -B qa/reader.py
(cd money && "$P" -B test_money.py)
(cd money/shanghai && "$P" -B check.py)
NODE_PATH=/tmp/outlook16-ui/node_modules node report/smoke.cjs
NODE_PATH=/tmp/outlook16-ui/node_modules node report/smoke.cjs index.html
NODE_PATH=/tmp/outlook16-ui/node_modules AXE=1 node qa/browser.cjs
```

Use the local Node module path and CHROME_BIN of the host where needed. To reconstruct the graded analysis in a scratch copy with the same directory layout, start with the frozen files and original source captures. The original inputs and calls are immutable.

```sh
"$P" -B scope.py
"$P" -B observe.py
"$P" -B evaluate22.py
"$P" -B bridge.py
"$P" -B diagnosis.py
"$P" -B extended.py
"$P" -B export_tables.py
"$P" -B publish.py
"$P" -B report/bundle.py
```

[Independent QA](qa/README.md) includes the results, individual screen checks and limitations. The ten local links in the investment sections resolve from the original report location. Study dates appear as day/month/year in the interface. CSV dates use ISO format and UTC source timestamps. Identifiers are text. Preserve leading zeroes. An empty observation or em dash means unknown. Entered zeroes really are zero.

## Sequence and sources

| UTC on 15/12/2026 | Checkpoint |
|---|---|
| 15:34:00 | [Frame](universe.md) and selection algorithm recorded before target retrieval |
| 15:37:37 | [Protocol](protocol.md), original comparator code, inputs contract and roster locked |
| 15:41:04 | [2015 predictions](calls2015.csv), code for both cohorts and [US diagnostic calls](us_calls.csv) locked before reading later input comparisons |
| 15:42:17 | [Full predictions](predictions.csv) and [freeze](freeze.sha256) locked |
| 15:43:20 | [Independent receipt](qa/preserved.txt), before acquisition |
| 15:43:55 – 15:50:02 | [546 target PDFs](targets_pdf.csv) acquired by the reviewer after locks |
| 15:52:43 | [Independent initial readings](qa/first_read.txt) preserved before the primary ledger |

1. The earlier finance work is documented in [history](history.md). The US panels read only the first 781 disclosed decisions from mixed Cycle 21 files. Original prediction calls and grades are unchanged. Existing Brazilian, Australian and other retired evaluation observations were not opened for reuse. Earlier aggregate findings are historical constraints. The first US filter is a hard row bound, followed by a sample check.
2. Other data channels explored included SEC bulk downloads, Brazilian archive access, a Korean download returning an HTML page and vendor-only histories. These could not supply the intended new comparable original-and-timing evidence here. No target from them entered the study. The new evaluation is a convenience sample from Shanghai. The title filter favors explicit industry names, misses some diversified groups, excludes other exchanges and leaves survivorship and historical archive availability risks. It is not a worldwide random sample. It adds exposure to 2015 producer-price deflation and the later demand, supply and fuel shocks. The exposed US history, separate Israeli case studies and earlier published foreign results cannot make those two origins a full cycle test.
3. [Roster source receipts](roster_sources.csv) and [screen](screen.csv) retain 1,849 origin reports. Select the first full original for 600/601 by title year, public notice date, publication tie break and archive identifier. Filter original-language full reports, omit indicated summaries and amendments, and sample at most ten per dated title family by SHA-256 as documented in [universe](universe.md). The exploratory 600519 input is excluded. No requirement for continued listing, future report or a tradable share entered the roster.
4. The [input index](inputs_index.csv) links to full issuer publications mirrored by Eastmoney. [726 input receipts](inputs_pdf.csv) have URLs, PDF and text hashes, dates and issuer codes. Two earlier reports for 601968 were absent. [Official industry mapping](industry.csv) uses archived CSRC classifications from [27/10/2015](https://www.csrc.gov.cn/csrc/c100103/c1452013/1452013/files/1616066699533_72958.pdf) and [28/10/2019](https://www.csrc.gov.cn/csrc/c100103/c1451997/1451997/files/1616066678064_24727.pdf). The original selection family is distinct from the contemporaneous industry. [2015 product evidence](products2015.csv) and [2019 product evidence](products2019.csv) require operation-related language in the latest available prior annual statement for a named candidate. The selected text is a locator. It cannot verify equal size, geography, product weight or downstream exposure. US narrower groupings in [methods.py](methods.py) are exploratory and based on exposed companies.
5. [2015 inputs](facts2015.csv), [2019 inputs](facts2019.csv) and [target receipts](targets_pdf.csv) use layout-preserving PDF text. Use consolidated results, both comparative periods, RMB scales and the original published amounts. Chinese revenue uses 营业收入. When 营业总收入 conflicts, abstain from operating comparisons. 营业利润 spans a different perimeter than US operating income. Net profit includes minority interests. Sales receipts include timing, prepayments and possible VAT. Do not equate them with invoice settlement. Q2 is half year less Q1 for current and comparative quarters, exposed to interim reclassifications. The 2015 block was locked first because FY2018 disclosures for the later cohort could include comparisons for 2017. The second block uses the same locked code. New block labels became exposed only after prediction lock. Custody is local and cannot prove external isolation.
6. In [raw_reported.csv](raw_reported.csv), the dash in the note column of [600482, lines 5549–5559](https://pdf.dfcfw.com/pdf/H2_AN202104291488651450_1.pdf#page=120) was read as a minus. QA reconstructed operating profit of +480,440,689.39 plus 191,006,874.07 minus 8,679,830.12, equal to pretax profit of 662,767,733.34. Less tax of 84,841,673.38 gives net profit of +577,926,059.96. The [following report](https://pdf.dfcfw.com/pdf/H2_AN202204281562166174_1.pdf#page=120) repeats both numbers. [observe.py](observe.py) verifies the tie before correcting the two fields in [reported.csv](reported.csv). This corrects a spurious serious label and prevents a false operating failure in B. No prediction changed.
7. [Scope checks](scope.csv) retain attempts, reject a reverse purchase at 600090 and a mining-to-dairy replacement at 600882, and retain the steel restructuring at 601005. [Rejected comparisons](rejected_identity.csv) are diagnostic only. Same-business recasts remain in their original report, including 600132, 600562, 600727 and 601003. Stability of the subsequent comparative is separately checked. The 25 missing annual operating results comprise seven sales failures, six date/unit failures, six missing statement layouts, three mixed finance totals, two identity changes and one operating line. The sensitivity reads extra independently tied reports for 600562, 600846, 600422 and 600971 plus 600276 for net only. It restores three classified grades and one outside support. Main grades and frozen abstentions stand.
8. Publication dates for the [October 2015](https://www.stats.gov.cn/english/PressRelease/201511/t20151110_1270701.html) and [November 2019](https://www.stats.gov.cn/english/PressRelease/201912/t20191211_1716924.html) producer price evidence preceded the decisions. The contextual interpretation was made after grading. No macro forecast was fitted.

## Calculation map

* [Method key](method_key.csv) gives both languages and stars. [Predictions](predictions.csv) contain original model inputs, standalone periods, peer identifiers, change forecasts and initial calls. [Ledger](ledger.csv) appends dated follow-up and outcomes. Year Y is the decision origin. Within a market the join key is code and year. Keep both as strings when joining. Raw financial amounts are local currency units unless the exhibit says millions. Percent levels and percentage point changes both use a factor of 100. No doubling. In [source reconciliations](finance/README.md) and [investor work](investors/README.md), use the units and availability on each linked original.
* A uses O for signed operating profit and R for comparable positive sales. The exact test is 200 × (O₁R₀ − O₀R₁) < −R₀R₁. Severe additionally requires O₀ > 0 > O₁. At 100 of sales, 5 to 4.5 is not an event. 5 to 4.49999 is, and 5 to −1 also qualifies as serious. The inherited numerical tolerance is checked against the strict cross-product on reported observations. A margin boundary in money equals R₁ × (O₀/R₀ − 0.005). Clearance is actual O₁ minus the boundary. Under constant quantity and costs a positive profit O is exhausted by a price cut of O/R or inflation of O/(R−O) on every operating cost if that denominator is positive. In China the latter is an accounting residual with investment and finance effects.
* A reference and candidate must both classify and have a known grade. 'issued' counts all classifications by the candidate, 'paired' counts joint issuance, 'unresolved' counts joint classifications without a known outcome, 'n' is common support. 'all_reviews' includes every candidate alert before exclusions. 'reviews' is the graded number. Keep coverage n/attempts separate from issuance. Accuracy is (true positives + true negatives)/n. Precision divides true positives by all graded alerts. Recall divides by events. Specificity divides true negatives by non-events. False-positive rate is one minus specificity. Balanced accuracy averages recall and specificity. Serious recall divides serious hits by all serious events on joint support. Undefined denominators stay blank. Gross changes and net gains are both reported. For missing switches the bounds assume all disagreements break against or for the candidate.
* [Follow-up](changes.csv) describes an observed transition at the next Q1 or next December. A G after an alert in the mechanical follow-up file indicates apparent improvement only. [Retention](retained.csv) keeps the investigation open. Unknown evidence remains blank or '?'. Pressure-based red requires data for both gross profit and receipts. For the original Cycle 21 staged benchmark keep its original initial red definition. Follow-up escalation requires a Q1 margin event plus falling sales or an operating loss. Apparent repair requires positive margin, nondeclining sales and margin. The matched reader uses reassessment days for a later recovery action. The raw table preserves initial lead too. A staged trigger uses the day it first fired. Missing interim filings do not permit a release. Annual lead is days to publication among correct alerts, interim lead is to the first available observed decline among those with one. The investor's action follows the applicable filing, never precedes it.
* Economic groups use the connected group keys from prior US evidence and official Shanghai sector, retaining a separate code where unavailable. [Earlier coefficients](../cycle-20/fits.json) are fixed. Pooled and industry logistic use standardized inverse hyperbolic sine transforms of Q3 margin, Q3 change, nine-month change and Q3 sales growth with ridge penalty on slopes. The earlier tree is at most two splits deep. Training was in earlier Brazilian development years. No new fitting, threshold search, survival regression or joint model selection. First-shock and censoring dates, sufficient nonoverlapping events and out-of-time calibration are unavailable for a credible survival fit. Use [omissions](omit.csv) and [additional panels](diagnostic_panels.csv) to assess inferences.
* On prespecified comparisons 5,000 draw repetitions multiply whole economic-group and whole origin-year multinomial weights, seed 2112. Compute paired differences within each draw. Omit undefined denominators from the interval calculation. Equal tails at 95% and 98⅓% for the three new primary contrasts. Other trials are descriptive. Wilson uses z=1.959963984540054 on the unrounded count ratio. The binomial interval ignores the clustering that can make it too narrow. Do not choose a subgroup after seeing the results. [Quality](quality.csv) and [growth](growth.csv) use separate estimands and missing data. The additional three-quarter arithmetic mean was calculated as a post-lock diagnostic after the component forecasts were fixed. The six frozen controls, product and sector panels use complete support for each outcome.
* [Price protocol](money/protocol.md) contains US fees, adjustment method, merger checks and alternate scenarios. [Shanghai protocol](money/shanghai/protocol.md) was written before the multi-company calculations. A public Dongfeng price-feed availability probe had already displayed the first two historical bars. These prices were investigated after the financial study and provide no independent validation. [Shanghai prices and distributions](money/shanghai/README.md) restore the 510300 payment and exclude histories with unresolved missing sessions. [Investor cases](investors/selection.md) lock a separate execution convention and securities. Their original release dates, passive benchmarks, currency bases and timing cannot be combined. No executable foreign investor access or FX-adjusted global return is established.

## Files worth retaining

The code in [disclosure.py](disclosure.py), [extraction.py](extraction.py), [markets.py](markets.py), [methods.py](methods.py) and [china.py](china.py) preserves the collection and prediction sequence. Use the existing receipts. The earlier [history index](reading_index.csv), [initial guide list](guides_before.csv), [app hashes](preserved.sha256) and [skill changes](skills_changed.csv) distinguish the preserved work from the new research. Keep .work in the original workspace for source audit, excluded from the portable file and repository. No automatic checks are scheduled.
