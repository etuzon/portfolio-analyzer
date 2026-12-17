# Company Outlook · Cycle 12 report

[Open in English](index.html) · [פתיחה בעברית](index.html?lang=he) · [Research record](../README.md)

Open `index.html` in a browser with JavaScript enabled. It is a single-file snapshot. Charts, navigation, searches and company details work offline, with no login or background connections. Clicking a source link opens the publisher’s site in a new tab. Selecting the other language keeps the current section, filters and expanded records. The report contains no application data, credentials, runtime imports or scheduling actions.

## Reading the evidence

The decision for a reviewer is whether to replace annual v6. Read the matched historical results alongside the much smaller number of observations that can avoid company reuse. The controls, historical results and forecasts awaiting outcomes contribute zero prospective validation observations.

- [Decision](index.html#summary) compares five methods on the same known cases. Each bar starts at zero and reaches 100% at full width. Change the horizon to see the denominator and the limit on company reuse. The current annual outcome overlaps the nine-month inputs. Ratings on research priorities describe the work proposed.
- [Accuracy](index.html#history) separates issuance from grading. Choose a method family to compare coverage. Select an individual method to inspect the confusion matrix, 95% intervals and searchable cases. Interval marks use a common zero midpoint and a labelled symmetric range within the chosen comparison. The method may have fewer graded cases than its reference in the full population. Each row recalculates the reference on the same cases. The financial figures in the case rows are original filing tags, which may differ from the frozen inputs.
- [Confidence](index.html#confidence) compares early and later frequencies, charges missed opportunities against avoided errors and examines overlap and exact paired power. Each calibration comparison uses an earlier constant on the identical later observations. Empty estimates remain unscored. The hypothetical effective sample sizes use assumed common shocks.
- [Companies](index.html#audit) covers 784 identifiers including 29 alternates. Select a review population before narrowing the company list. Open a company to inspect original amounts, alternate treatments and filing links. The nine dimensions are categorical. A dash means missing evidence. The extra review of 192 lighter screens is dated separately. The original inputs remain visible, including the reversed tags at Infobird.
- [Peers](index.html#peers) compares 13 predictions under alternative selection and peer counts. Expand each candidate for its economic rationale and primary statements. Alternative inputs never revise the outcome peers.
- [Errors](index.html#mistakes) reconstructs three previously known mistakes from 24 reports. The original target is the first row of each comparison.
- [Forecasts](index.html#pending) separates 409 earlier calls from 1,702 new calls. Select a filing window to filter the register. Earlier sales forecasts link to the six announcements that supplied the ranges. A management sales midpoint does not provide a margin forecast. The new conditional screens add no forecasts.
- [Sources](index.html#sources) shows the four-year international reserve, the validation limits and public research references. The reserve uses filing metadata alone. No new historical result was opened for the report.

## Rebuild and verify

Run from the repository root. The builder uses Python’s standard library and the local research files, including the earlier guidance records in Cycles 4 and 6. It checks joins, link schemes, paired counts, calibration denominators, lost calls, registered identities, forecast disagreements and the three reconstructed errors. Running `--check` detects a stale HTML snapshot without rewriting it.

```sh
python3 -B research/company-outlook/cycle-12/report/build.py
python3 -B research/company-outlook/cycle-12/report/build.py --check
./.venv/bin/python -B research/company-outlook/cycle-12/report/check.py
```

The last command starts an isolated, offline Chrome or Chromium process using the project's synchronous WebSocket client. Supply `--screenshots /tmp/research12ux` to retain previews or `--axe /path/to/axe.min.js` for local accessibility scans. Checks cover both languages, six viewport widths from 320 to 1280 CSS pixels, keyboard search and expansion, language switching, chart proportions, horizon changes, alternative peer counts, direct guidance sources and pagination across all pending and company records. Automated checks and browser inspection do not establish screen-reader compatibility or future publisher availability.

