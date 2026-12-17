# Company Outlook · Cycle 22

Open [English](index.html) or [עברית](index.html?lang=he). A [portable copy](standalone.html) embeds the data, scripts and styles. Keep the surrounding folders for local evidence links. External source links require a connection. The reader sends no automatic network requests and needs no login or server.

* Start with the share of serious events caught, the share of correct decisions and the share of warnings that were false. Each has its own denominator.
* In [Early warnings](index.html#models), select an evidence panel, measure and ordering. The second column holds serious detection alongside the selected measure. When serious detection is selected, the second column shows false alarms. Check paired eligibility and timing before drawing conclusions. The accuracy interval uses the 95% Wilson formula with z = 1.959963984540054. A dash marks missing or undefined values, including precision when there are zero warnings.
* In [Company files](index.html#cases), search both languages at once. Filter by industry and reason for review. Reasons can overlap. Open a row with Enter or a tap. Reset clears the selection. Page controls show 18 records at a time.
* On smaller screens open Contents to choose a section. Swipe across a wide table, or focus its region and use arrow keys. The language switch preserves filters and the active chapter.

After generating data.js, run `python3 report/bundle.py` from the cycle folder. With Playwright Core available, run `node report/smoke.cjs` and `node report/smoke.cjs index.html` for local browser checks. The script accepts CHROME_BIN.

Development exercised a structural fixture of 738 rows, 12 model records and 20 sections in Chrome at widths of 320, 375, 1100 and 1350 pixels. Visual inspection caught a wrapping chapter index, corrected and rechecked. The sample supported keyboard expansion, empty results, reset, language change, chart controls and supplementary percentage charts. Selected screens passed axe checks on that fixture. Initial fixture loading took about 18 ms locally. This is separate from final data and independent QA. Screen reader speech was not tested.

## Final data review

The [independent checks](../qa/README.md) cover the integrated report and both local editions. The reader contains 18 chapters, 963 company records, 240 plotted method rows on multiple matched panels, and 5,202 ordered comparisons. Each model with an asterisk first appears in Cycle 22. Use the dedicated comparison selector to compare the same graded rows for any two methods. The company search starts with 781 exposed US records. Switch markets for the separate 182 Shanghai decisions. Dates and signed monetary sequences in Hebrew run left to right within the paragraph. The original 600482 illustration and verified reversal fix are documented in QA.

For a portable copy, unpack the archive and open report/standalone.html. The neighboring money folders supply the CSV links. The embedded comparisons, company text, charts and calculator remain usable without external files. Full data provenance and reconstruction commands are in [the reproduction guide](../reproduction.md).
