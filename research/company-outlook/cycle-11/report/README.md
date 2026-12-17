# Reading Cycle 11

[English](index.html) · [עברית](index.html?lang=he) · [Research record](../README.md)

The report is a fixed local snapshot. Open the HTML file in a browser with JavaScript enabled. No server, login, application data access or installation is required. The charts, filters and company records work offline. Source links open in a new tab and need internet access. The language button keeps the same section, filters and open company details.

## Reading order and design contract

The first decision for a reader reviewing Company Outlook is whether new evidence warrants replacing annual v6. The most damaging misreading would be to count previously known outcomes, simulated cases, pending forecasts or overlapping groups as new independent observations. Keep horizons and samples separate. Display the date and basis of evidence before accuracy. Pair the decision with the limitations on that evidence and the research alternatives that failed.

* Compare models on one outcome and cohort at a time. Each proportion needs a visible denominator or a clear definition. Horizontal bars begin at zero. Confidence intervals belong to their named comparison only. Accuracy among issued calls must be read alongside coverage and the errors and correct calls that were withheld.
* Search for a target, peer or SEC identifier. Check the direction, evidence gaps, original peer group and available alternatives before following the source filing. In the accounting review, compare reported amounts and alternate treatments with the frozen call still visible. A missing amount must never appear as a zero.
* Inspect dates and pending forecasts separately. A reader must be able to tell which records belong to a prior panel and which are new. A second formula on the same company and observation period does not add a grade.
* Preserve native controls, descriptive labels, HTML tables, logical reading order, keyboard focus and readable signs in both writing directions. Reflow dense rows at narrow widths. Language changes must retain the reader’s selection. Empty searches should explain how to return to all records.

The implementation follows the earlier reports' navy header, teal highlights and expandable company rows. Names and identifiers retain their original spelling. Navigation uses browser history. Filter changes are local and reversible. There is no background refresh or telemetry. The generated page reads its embedded data only. Source failures cannot alter the snapshot. If the file is incomplete, rebuild it from the preserved research files.

## Evidence and navigation

* [Decision](index.html#summary) compares all four main methods on the [same known cases](../common.csv). The largest [subsets without company reuse](../independence.csv) across years are 46 of 210 annual foreign observations and six of 20 separate quarterly observations. Overlapping economic shocks still matter.
* [Accuracy](index.html#results) compares 119 method rows in seven samples. The reference hit count is recalculated for the same paired cases as each method. The number issued uses all attempts. US searches cover 850 known annual estimates and 850 next-quarter forecasts, including missing results. Open a row to inspect the inputs and each available alternative peer set. The detailed filing filter selects five annual and seven quarterly reviews.
* [Confidence](index.html#confidence) shows observed rates next to estimates from the earlier sample where available. The linked-group intervals, alternative clustering checks and joint year-and-group sensitivity have different assumptions. Dot plots use percentage points and a zero midpoint. The axis limits adapt to each selected family. Compare lost correct forecasts with severe reversals avoided.
* [Filing audit](index.html#audit) covers 77 Cycle 10 groups and 231 issuers. The 22 comparative warnings and 46 income-attribution warnings overlap in 13 groups. A second review matched both figures in 430 of 462 standalone comparisons. Twenty-eight differed and four remained incomplete. The original warnings stay visible. The adjusted figures are for sensitivity analysis.
* [International](index.html#international) retains all 429 historical calls, including the 219 without usable outcomes. The 210 mechanical results cannot demonstrate 500 unseen observations. The 2024 income adjustment affected the same three shipping companies. See the [validation record](../validation.md) for isolation and exposure limits.
* [Pending forecasts](index.html#forecasts) separates 348 existing forecasts and [61 new ones](../forward/README.md). All 15 panels await eligible outcomes. The [errors and sources](index.html#reading) view includes the six original reports behind the Kodiak test. Changing accounting treatments after grading cannot earn forecast credit.

## Reproduction

Run from the repository root. Packaging uses only Python's standard library. The optional browser checks require Chrome or Chromium and the project's Python environment with the synchronous WebSockets client.

```bash
report=research/company-outlook/cycle-11/report
./.venv/bin/python -B "$report/build.py" --check
./.venv/bin/python -B "$report/check.py"
./.venv/bin/python -B "$report/check.py" --cases
```

Omit `--check` on the first command to regenerate the single HTML file. The builder verifies prior report snapshots, forecast membership and original directions, joins the [accounting evidence](../finance/supplement.md), and checks counts, paired rates and signed differences against the research records. It does no network retrieval or grading. Changes to the page belong in the template, CSS and JavaScript files.

Pass `--axe /path/to/axe.min.js` to the standard browser check to scan with an existing local copy of axe-core. Pass `--screenshots .runtime/f011-cycle11-ux/review` to either browser check to capture local screenshots. The test uses an isolated temporary browser profile with network access emulated offline. The reporting snapshot remains usable when copied away from the source files.

## UX verification on 13/12/2026

Both languages were exercised across eight viewport widths from 320 to 1,280 CSS pixels. The report passed 1,196 browser states and 34 automated axe-core scans. The 95th percentile time to change samples and open the first available row was at most 25.2 ms across the four test batches on the test machine. The checks covered the seven sections, keyboard navigation, filtering, language and detail retention, chart widths versus numeric values, amounts, select labels, pending panels, missing records and simulated color-vision differences. The full US record pass opened both input panels on all 1,700 records per language and checked link presence, clipping and the direction of a Hebrew negative value. The detailed reviews include source links. These tests check presentation and local integrity. They do not establish the accounting validity of every tagged value, live external link availability or universal accessibility. Verification used browser emulation and visual review. Physical devices and screen-reader speech remain untested.
