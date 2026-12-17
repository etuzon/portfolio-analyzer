# Reading the quarterly research report

[English](index.html) · [עברית](index.html?lang=he) · [Study protocol](../protocol.md)

Open the single HTML file in a browser with JavaScript enabled. Calculations and navigation work offline. Source links open in a new tab and need internet access. The language button preserves the selected group, filters and open company rows. The snapshot covers information available on 13/12/2026. It collects no new reports and changes no saved forecasts.

## How to read the evidence

1. **Results** opens at the predeclared decision sample. Select a method, forecast year or four-digit SIC industry. The bars show correct calls as a proportion of graded cases on a 0–100% scale. The adjacent counts give each denominator. The folded tables compare all nine methods with a selected reference and break errors down by class. Use the Q3 or known Q1 samples to compare annual v6 on complete inputs. Annual v6 cannot issue a forecast in the new Q1 historical sample.
2. **Earlier evidence** distinguishes the full sample, cases without an explicit prior quarterly amount and the stricter check of stored extracts and an additional exclusion for interim figures examined in memory during recruitment. The 154 final Q1 grades passing the stored data check reduce to seven when excluding all 1,184 screened companies. Both methods made identical calls on those seven. The financial review found one additional overlap beyond the original inventory. The viewer uses this wider screen where a grade exists. [Exposure summary](../finance/visibility.csv)
3. **Company records** narrows the list below the chart. Search by company, peer or SEC identifier. Open a row to compare forecasts, reported gaps, any reason for withholding a grade and the source filings for every member. SEC links point to the filing itself or its original accession index. A reported value rounded to a boundary can lie on either side at full precision.
4. **Pending forecasts** keeps the 271 original calls and three new panels separate. Each new group has two fixed peers. The comparative filter shows the 22 new groups where at least one earlier figure changed or could not be confirmed. This review took place after the predictions were recorded. [Accounting checks](../recruit/comparatives.csv)
5. **Uncertainty** has independent controls for the full historical samples. The dot marks the paired accuracy difference. Horizontal lines show 95% intervals from separate whole-group resampling schemes. Each chart uses the same symmetric scale across its four rows, with signed endpoints and a zero reference. The sample-size bars show hypothetical planning requirements.
6. **Filings and methods** links the three selected company misses to their actual records. A separate sales comparison shows the 91 previously known cases with usable information from the other companies in each panel. Only the new forecasts can acquire prospective results. [Financial guidance review](../finance/guidance.md)

## Local verification

Run from the repository root. The first command compares the report byte for byte with the locally recorded evidence. Remove the check flag to rebuild it. Browser checks use a temporary Chrome profile. The screenshots directory and local axe-core path are optional.

```bash
R=research/company-outlook/cycle-10/report
./.venv/bin/python -B "$R/build.py" --check
./.venv/bin/python -B "$R/check.py" --axe .runtime/f011-cycle7-report/node_modules/axe-core/axe.min.js --screenshots /tmp/co10-screens
```

The report reuses the earlier bilingual publication's visual language, native HTML controls and expandable issuer rows. A single selected test keeps the comparison on matched evidence. Names, counts, direction labels and interval endpoints remain visible independently of color. The results and uncertainty views use distinct filters because the confidence intervals belong to full samples. [Research data](../data.json) and [the previous report](../../cycle-9/report/index.html) remain distinct, read-only inputs to the builder.

The visual review covered the English desktop and narrow Hebrew layouts, selected examples, the 22-group comparative filter and Andersen’s ownership warning. A separate test opened all three error examples in both languages at 320, 375 and 1,366 pixels. The comparative filter returned the appropriate groups and the examples opened the requested 2025 forecast. Chrome’s simulated deuteranopia and monochrome views preserved labels and numerical comparisons. The tests used a local browser, with no physical device or screen-reader session. These checks do not establish WCAG conformance or forecast validity.
