# Reading and checking the research report

Open [index.html](index.html) in a browser with JavaScript enabled. The language control changes the entire report between English and Hebrew. A URL ending in `?lang=he` starts in Hebrew. All research shown in the interface is embedded in the file. External filings require a network connection. Audit links under Methods require the rest of the study folder.

## Trace a result

1. Start at Overview. The striped bars show the reference and the solid bars show the tested method on identical decisions. The separate denominators count outcomes without a decline, severe declines and all graded decisions. Each bar starts at zero and fills at 100%.
2. Choose **Lost severe case** for the US or Brazil. Open the company row with a click or Enter. Compare its prior quarters with the next annual results. Expand the additional evidence to see growth forecasts, later quarterly filings and the two-year quality result. Source links open in new tabs.
3. In Early warning choose any method and comparison. **All graded pairs** uses identical decision years and companies on both sides. **Review changes** also includes ungraded disagreements. The separate fixed-sample comparison requires every listed method. A blank grade or absent call never counts as success.
4. Decisions lets you search by company, year, identifier, industry, outcome and type of change. Clear filters to remove a mistaken restriction. Tables can be scrolled using the keyboard after focus. On phones the section selector replaces the navigation row.
5. Business quality asks whether both consecutive full years were positive on the chosen measure. Growth compares numerical errors, with the same observations for every method within each measure. Investigations gives the evidence and opposing outcomes. Investment impact separates a user-selected cost assumption from the historical US share comparison.

The report never reads the application and sends no orders or registrations. It does not refresh data or load remote scripts. The browser session holds the filters. Refreshing restores defaults.

## Rebuild locally

From the repository root after generating the study tables, returning the research cards and finishing the findings, run the following commands.

```sh
./.venv/bin/python -B research/company-outlook/cycle-20/report/build.py
node --check research/company-outlook/cycle-20/report/report.js
NODE_PATH=/tmp/outlook16-ui/node_modules AXE=1 node research/company-outlook/cycle-20/report/verify.cjs
```

The builder uses the Python standard library. It packs named CSV tables as headers and row arrays, and embeds the analyst case files and bilingual findings. Rebuilding replaces only the local report. For browser checks, use Node with `playwright-core` and `axe-core` on the module search path. Set `CHROME` to override the Google Chrome executable and `OUT` to an existing directory for local screenshot inspection.

The script exercises English and Hebrew at desktop, 390 and 320 CSS pixels. It checks bar lengths against the original US counts, paired scope, individual filings, the two lost severe cases, filters, keyboard expansion, language changes, empty results, pagination, quality and growth controls, case selection, cost sensitivity and offline operation. With `AXE=1` it scans selected desktop English and mobile Hebrew states. It reports load and search timing and cumulative layout shifts for the local browser run. The development targets were a usable overview within one second and an individual search under 100 milliseconds on this local browser. Automated checks and the keyboard walkthrough do not establish screen-reader conformance or forecast reliability.
