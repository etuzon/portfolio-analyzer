# Cycle 17 interactive report

Open [the report](index.html) directly in a browser. Choose **עברית** or [open the Hebrew version](index.html?lang=he). The file contains its data, scripts and styles. Reading, changing language, filtering and comparing methods work offline. Following an original-source link opens a new tab and requires an internet connection.

- [Findings](index.html#results) compares every model and control on the same cases. Use the measure and period controls to compare accuracy, balanced accuracy, precision, recall or error rates. The paired comparisons below can use more cases when only two methods are required.
- [Indicators](index.html#factors) ranks the separate tests. The error filter compares each indicator with the third quarter on that indicator’s own sample. It never combines warnings. Open a row for its formula, denominators, uncertainty and links to individual predictions.
- [Predictions](index.html#companies) includes ungraded attempts. Select a company, industry, outcome, year or sample. For the next full year, the sample list also includes the backlog study and two guidance groups. The selected rule governs the row summary. Expanded rows show the separate disclosures, source links and later outcomes.
- [Quality and growth](index.html#outlooks) keeps two-year resilience, growth estimates and other adverse events separate. The time control there changes the growth horizon. Each table uses its own common sample.
- [Case studies](index.html#studies) separates facts available at the time, later disclosures and investor decisions. The three-company Israeli study includes the original annual notes, quarterly accounts and eventual results.
- [Reliability](index.html#validation) gives the separate Helsinki review, the training cells, Cycle 16’s original peer results, earlier failures, validation limits and Cycle 18 priorities.

## Rebuild and check

From the Cycle 17 directory, rebuild with Python’s standard library.

```sh
python3 -B report/build.py
```

This reads only the explicit historical CSV and JSON inputs listed in [build.py](build.py), including the prior cycle's published peer metrics. It checks paired counts, complete-case counts, labels, formats, file links and consistency before writing `report/index.html`. A rebuild does not retrieve market data, inspect the reserve, issue a prediction or change the application.

The optional [browser checks](verify.cjs) use Node.js, `playwright-core`, `axe-core` and a local Chromium-compatible browser. Run from an environment where Node can resolve those two packages. Set `CHROME_BIN` if the browser is elsewhere.

```sh
CHROME_BIN=/usr/bin/google-chrome node report/verify.cjs
```

## Browser checks on 15/12/2026

The developer run used Node.js 22.22.1, Playwright Core 1.62.1, axe-core 4.14.1 and headless Google Chrome 157.0.8103.38. It opened the standalone file offline in English and Hebrew at 320, 390, 768, 900, 1,100 and 1,440 CSS pixels.

- All 92 screen states passed layout, language and navigation checks. The browser requested no external resources. Checks also covered keyboard access, focus after filtering, language switching with a record open, empty results, reset, browser history and source-link formats.
- All 9,724 display and filter checks passed. These included chart values against the embedded common sample, counts for each method, period and prediction outcome, missing indicators, and growth measures with and without numeric forecasts.
- After the filing review, the browser checks confirmed the revenue warning on all 30 Transcontinental Gas Pipe Line and Northwest Pipeline records across the four horizons, including ungraded attempts. In each language, searches for CIKs `0000099250` and `0000110019` opened the first next-year prediction and verified the warning, company identifier and filing destination. The original automated comparisons remain visible alongside a separate check using reported totals. The warning applies to calculations that rely on the affected 2018–2021 data.
- The 12 automated accessibility scans found no violations across the six expanded views in both languages at desktop width. Visual review included narrow and wide layouts, Hebrew reading order, signed values and a simulated red–green colour vision deficiency and grayscale on the principal chart.

These are rendering and interaction checks. They do not verify the financial inputs, test whether source sites are reachable or establish full accessibility conformance. Physical devices, live users and screen readers were outside this browser run. Independent research checks are in the [QA directory](../qa/).
