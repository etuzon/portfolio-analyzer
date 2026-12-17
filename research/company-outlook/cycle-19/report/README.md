# Company Outlook · Cycle 19

Open [index.html](index.html) locally. The language button switches between English and Hebrew. A URL ending in `index.html?lang=he` opens the Hebrew version directly. Each section has a fragment link, such as `#cases` or `#explorer`. Filters are local to the open page. The report itself requires no network connection or installation. Source filings and market data links open externally. The audit links in Decisions assume the full study directory.

## Reading the results

The initial matrix counts decisions, including repeated issuers. Each mark represents one graded decision for which both the latest quarter and the v6 transfer were quiet. The false-alarm comparison displays each signal independently. Catches include severe catches. Stripe length shows the additional false alarms on the same linear scale as the solid catches. Color, shape or pattern and text distinguish each category.

The Comparisons page keeps the common and paired samples separate. Its inspection button opens exactly those graded records. The Predictions filters can also show ungraded decisions, abstentions and known non-events. Each decision opens a filing timeline and its available amounts. The original 69 include bilingual investigation notes. Other sections keep the US historical results, Australian test, selected case studies, returns, business quality and forecast errors distinct.

## Rebuild and verify

From the repository root, after producing the graded Cycle 19 evidence, run the following commands.

```sh
./.venv/bin/python -B research/company-outlook/cycle-19/report/build.py
node --check research/company-outlook/cycle-19/report/report.js
AXE=1 node research/company-outlook/cycle-19/report/verify.cjs
```

The build uses Python's standard library and only local study files. It writes the standalone HTML with embedded data, JavaScript and CSS. The Hebrew counterpart to each English investigation note in `revisit.csv` is keyed by its stable row number in `revisit-he.txt`.

The optional browser checks use Node with `playwright-core` and `axe-core` on its module path, plus Google Chrome. Set `NODE_PATH` for an external dependency directory or `CHROME` for an alternate executable. Set `OUT` to an existing directory to save screenshots. The checks use offline browser contexts, both text directions, narrow and wide screens, keyboard activation, matched cases, investigation links and filter recovery. Automated checks do not establish screen-reader conformance or financial reliability.
