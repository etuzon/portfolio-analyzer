# Read the Cycle 18 report

Open [the portable English report](complete.html) or [the Hebrew edition](complete.html?lang=he) directly in a browser. This file includes all displayed data, styles and scripts. Reading the report and exploring its charts and predictions work offline. The file contains a research snapshot and has no connection to the running application.

The [folder version](index.html) uses the same interface. Keep `index.html`, `style.css`, `report.js` and the generated `data.js` together for that version. In both versions, source links open separately and require internet access. Keep the research folder intact for links to local evidence.

## Follow a warning back to its source

1. On [Findings](index.html#results) the opening panel always refers to the headline study. Select a count for missed declines, false alarms or correct decisions to inspect those cases. Changing the comparison group below the summary affects its chart, table and paired comparison.
2. Choose a study group and measure. The bars use a 0–100% scale. Thin lines under the accuracy bars show supplied uncertainty ranges. The dashed line marks the objective. Expand **All counts, rates and accuracy ranges** for the underlying counts and endpoints. Missing estimates appear as dashes. An undefined precision when no warning was issued stays undefined.
3. Under the chart, choose two methods to see which decisions changed. Selecting a nonzero count opens the corresponding [predictions](index.html#companies). The comparison uses the same records with a result and both decisions. The second method is the reference. A new detection means the first method caught a decline that the second missed.
4. Filter by company, year, industry and result. The year refers to the decision date. A missing forecast differs from an issued forecast whose outcome is unavailable. Open a record to inspect the original source, the cutoff, subsequent disclosures and other methods. Time until a filing cannot establish advance notice before a share-price move. **Reset filters** stays in the selected study group.
5. On [Indicators](index.html#factors), examine the explanation and false alarms for each factor. The optional net sorts use detected declines or false alarms minus the same count for the third quarter within each factor’s matched group. Ranking observed differences across groups is descriptive. The tested companies, dates and sample sizes can differ.
6. Search the [case studies](index.html#studies) by company or topic. A direct link connects company cases to the prediction explorer when the exact name appears in a single case study and one comparison group. Keep [business quality](index.html#quality) and [growth](index.html#growth) separate from the warning test. [Methods and files](index.html#validation) covers the limits, next research and [review records](index.html#validation?at=files).

The language switch preserves the current query, selections and expanded rows. The browser’s Back button returns to the previous section. Keyboard users can tab to a disclosure and press Enter or Space to open it. Wide tables support keyboard scrolling.

## Implementation and checks

The [data contract](schema.md) specifies the structure supplied by the study generator. All narrative text is escaped when building the interface. The report renders no external scripts, fonts or images. Filters operate in memory. Lists of company decisions show ten records at a time. The research files contain the full underlying observations.

After regenerating the study data, run the portable exporter and its checks from the Cycle 18 folder. These two commands use only the Python standard library.

```sh
python3 -B report/export.py
python3 -B report/check_export.py
```

The exporter accepts a single JSON object from `data.js`, preserves the numerical text and stores the data as non-executable JSON in the HTML. The browser permits the specific embedded script by its SHA-256 digest. The checks verify the exported file against the four source files, the script digest and escaping of unusual text and rejected input.

The optional browser checks use Node.js with `playwright-core`, `axe-core` and a Chromium-compatible browser. From the Cycle 18 directory run

```sh
CHROME_BIN=/usr/bin/google-chrome node report/verify.cjs
CHROME_BIN=/usr/bin/google-chrome node report/verify.cjs report/complete.html
```

Set `REPORT_SCREENSHOTS` to a temporary output directory for snapshots. A path to an inlined HTML file may be passed as the first argument. Only the normal report-folder check expects the linked study files to be present.

The checks compare rendered bars, intervals, graded counts and method switches with the supplied study observations. They exercise language switching, disclosure controls, search, filters, missing results, navigation, paginated decisions, narrow screens and keyboard access. These checks measure the presentation. They cannot verify the financial interpretation, establish forecasting reliability, establish full accessibility compliance or verify whether externally linked websites are reachable.

## Browser results on 15/12/2026

A local Chromium run used Google Chrome 157.0.8103.38, Playwright Core 1.62.1 and axe-core 4.14.1. Both versions were opened from disk with the browser offline. The report contained 29 comparison groups, 2,332 entries across those groups, 120 indicators and 15 cases. An issuer and date can appear in several groups. The entry count is consequently larger than the number of independent decisions.

Each edition passed the following presentation checks.

- All 84 page, language and width combinations rendered without document overflow. The tested widths were 320, 390, 768, 900, 1,100 and 1,440 CSS pixels.
- The chart checks compared 4,496 displayed values with the input counts and checked the interval endpoints where supplied. The run also checked 2,168 counts against decision records, 224 changes in paired forecasts and 592 result-filter counts. These totals include both languages.
- Fourteen automated accessibility scans per edition reported no violations on the tested desktop states. A separate keyboard-only run in English and Hebrew opened missed declines, switched to false alarms, recovered from an empty search and reached an original filing link. Visual review included narrow and wide layouts, Hebrew reading order, signed numbers and grayscale and simulated deuteranopia on the opening chart.
- The corrected average errors for the partial billings estimate and zero-growth comparison appeared as 20.85 and 16.08 percentage points in both languages. The tests also followed the links between company studies and predictions for ZIM, ICL and MYR Group in both directions.
- The single-file report requested no second resource. In a separate local timing check at 390 and 1,440 pixels in each language, 16 opens reached the end of the browser’s DOMContentLoaded event in 35–63 milliseconds. Search changes including synchronous layout took under 12 milliseconds in this environment. These timings exclude display refresh, a physical device and network delays.

No live user sessions, physical mobile devices or screen readers were tested. The financial review and independent QA are separate from these developer checks.
