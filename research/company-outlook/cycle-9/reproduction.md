# Reproduce the check and inspect later filings

Use the repository root and the project Python environment. These are research files. All public-source downloads are separate from application data. None of these commands schedules monitoring, changes a score or imports an observation into live validation.

## Dated check

The earlier [methods and evidence](scope.md) govern. Both annual refresh commands below ran on 13/12/2026. The [two separate receipts](annual-receipts.csv) identify the exact local snapshots under `.runtime/f011-cycle2/followups/20261213T182303Z/` and `.runtime/f011-cycle3/prospective/followups/20261213T182414723352Z/`. Keep the two snapshots and the original research archives for raw replay.

1. The original reader requested and verified 95 [SEC Company Facts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) responses and found no eligible annual reports. The screened reader retrieved 50 submissions histories and found no eligible 10-K accession. No screened Company Facts requests were necessary.
2. [submissions9.py](submissions9.py) collected 99 additional SEC submissions histories in `.runtime/f011-cycle9/2026-12-13/`. The 50 screened histories are reused. Two holiday issuers also appear in the annual panels. The [register](sec.csv) gives the response digests, latest filing and acceptance, and last original periodic accession and link. The indexed period can differ from the financial statements. The 50 screened timestamps use the UTC archive write times because that reader retained a run timestamp and no separate per-response times. Retain those file times for a byte-identical replay.
3. [checkpoint.py](checkpoint.py) verifies the earlier manifests, both original snapshots, all identities, dates, prior annual and interim accessions and the absence of results at this specific check. It stops for review if the data differ. It never converts a future result into a pending record or treats a missing source as evidence of no filing. [Independent finance](finance/README.md) repeated all 149 submissions requests, confirming their hashes. No quarterly collector was run against future dates.
4. The original comparison commands in cycles 5–8 located the screened snapshot, but reported no original snapshot despite its receipt. On import, [cycle 3](../cycle-3/sources.py) assigns its own path to the shared collector before [cycle 2](../cycle-2/followup.py) constructs its history path. [annual9.py](annual9.py) sets only the research readers’ in-memory history paths to the two actual archives, checks receipts and invokes the same comparison functions. It reads the original grades and rebuilds them from the evidence under the original rules. All four comparisons found both panels, with zero graded cases. No source or snapshot was moved or edited.
5. Independent QA flagged a same-day ordering error in the new SEC register. The correction uses filing date, then acceptance timestamp, then accession. It changed the displayed latest accession for 23 issuers and no eligibility decisions. The full 149 histories were rechecked. The latest acceptance on 12/12/2026 UTC corresponds to a filing on 11/12/2026 US time.

The recorded responses are point-in-time observations. Live SEC data can change. Do not redownload them to recreate an old vintage. An archived receipt is a local consistency check, without external timestamp attestation.

## Offline replay

Run with Python assertions enabled. The first two checks need the archived responses and snapshots. The two analysis scripts and the report builder use the portable study files. The annual bridge reads all available completed snapshots, so it may print additional observations on future dates. Repeated snapshots of a result do not add observations.

```bash
study=research/company-outlook
review="$study/cycle-9"
./.venv/bin/python -B "$review/checkpoint.py"
./.venv/bin/python -B "$review/annual9.py"
./.venv/bin/python -B "$review/check_annual9.py"
./.venv/bin/python -B "$review/design.py"
./.venv/bin/python -B "$review/history.py"
./.venv/bin/python -B "$review/report/build.py" --check
./.venv/bin/python -B "$review/report/check.py"
./.venv/bin/python -B "$study/cycle-8/controls8.py"
./.venv/bin/python -B "$study/cycle-8/check_follow8.py"
(cd "$review" && sha256sum --quiet -c checksums.sha256)
```

- The [financial review](finance/README.md) and [independent QA](qa/README.md) give separate replays. The [report](report/index.html) opens locally in a browser without a server. Select **עברית** or open with `?lang=he`. External SEC links need a connection.
- [design.py](design.py) reads only the locked calls. The [pairwise counts](disagreements.csv) use the common interim subset. The [distribution table](distribution.csv) retains the broader annual sets and leaves unobserved metrics empty. The hypothetical interval test uses the same clustered draws as the studies. The gap in each draw equals the sum of paired hit differences divided by total observations sampled. The [aggregate patterns](hypothetical-patterns.csv) group combinations by wins, both wrong and losses. The [summary](interval-design.csv) marks which enumerations were exhaustive. No hypothetical labels were stored in forecasts or grades.
- [history.py](history.py) checks matched CIKs, forecast years, peers and accessions from cycles 7 and 8. Rates and interval endpoints in historical files are fractions. Fields marked `_pp` are percentage points. The 611-case intersection requires both future quarters and the full year. The 668-case transition table requires only the quarters. The [Q1 reversal ledger](historical-reversals.csv) includes each target-year with an opposite-direction error from at least one of the eight methods, once. Keep earlier evidence exposure and selection in view.
- The 1,521 controlled profiles from cycle 8 passed again. Isolated synthetic snapshots exercised both panels across the three horizons, including rejection of corrupted evidence. [The bridge regression](check_annual9.py) ran all four annual readers together on artificial reports. With a missing peer and a conflicting sales amount, the original and screened readers returned 91 and 44 synthetic grades respectively, including 25 in each paired subset. They rejected an altered snapshot. These are arithmetic and workflow regressions only.

## Regression and preservation

The full project suite passed with 5,947 tests, one skip and 5,687 warnings in 944.92 seconds. The skip is the opt-in bounded local AI test in `tests/test_risk_chat_independent_qa.py:92`. The suite includes saved history, eligible observation, period and localization regressions. Testing used the existing isolated configuration guard. No live account history or private data was opened.

```bash
./.venv/bin/python -B -m pytest -q -rs --disable-warnings -o cache_dir=.runtime/f011-cycle9/pytest-cache
./.venv/bin/python -B research/company-outlook/cycle-9/report/check.py --screenshots .runtime/f011-cycle9/report --axe .runtime/f011-cycle7-report/node_modules/axe-core/axe.min.js
sha256sum --quiet -c research/company-outlook/cycle-9/local-evidence.sha256
```

The final command requires the original local run logs and manifests. The offline report checks exercised 1,126 states and 20 automated accessibility scans. Independent QA also inspected every forecast in English and Hebrew at five browser widths. Physical devices and screen readers were outside the tests. Pre-run manifests cover 1,017 prior research files and 671 application, web, test and skill files. All hashes remained unchanged. The only project changes for this check are the new cycle 9 research and the two existing backlog entries. No commit or deployment.

## Next observation, on demand

**Annual.** When FY2026 reports arrive through 06/03/2028, run both original checks first, then read the verified cycle 5, 6, 7 and 8 comparisons. Check the receipt names against both new snapshots. If collection stops, preserve the incomplete folder and retry in a fresh snapshot. Never grade from a missing receipt.

```bash
study=research/company-outlook
./.venv/bin/python -B "$study/cycle-2/followup.py" --refresh
./.venv/bin/python -B "$study/cycle-3/settle.py" --refresh
./.venv/bin/python -B "$study/cycle-9/annual9.py"
```

**Sales.** Check first releases in February–March 2027 and original filings by 30/04/2027. Follow the [software](../cycle-4/events/forward/README.md#manual-outcome-check) and [holiday](../cycle-6/events/forward/README.md#when-results-arrive) instructions separately. The offline record checks validate only earlier amounts. Save any outcome in a new dated research folder. Retain management’s original midpoint, all original directions and each raw comparison.

**Q1.** From 01/04/2027 through 30/06/2027 run the [cycle 8 checks](../cycle-8/prospective.md). **Q2.** From 01/07/2027 through 30/09/2027 run the [cycle 7 checks](../cycle-7/prospective.md) before reading the additional comparisons.

```bash
study=research/company-outlook
# Q1 only during its window
./.venv/bin/python -B "$study/cycle-8/follow8.py" --collect original
./.venv/bin/python -B "$study/cycle-8/follow8.py" --collect screened
./.venv/bin/python -B "$study/cycle-8/follow8.py" --inspect q1
# Q2 only during its window
./.venv/bin/python -B "$study/cycle-7/follow.py" --quarter original
./.venv/bin/python -B "$study/cycle-7/follow.py" --quarter screened
./.venv/bin/python -B "$study/cycle-8/follow8.py" --inspect q2
```

For each horizon retain the first original filing for each member, not a later replacement. Preserve raw UTC receipts and URLs. Check the consolidated statements, unit scale, sales basis, net income, fiscal dates, ownership, acquisitions, discontinued operations and any restated comparatives. Record conflicts and mechanical results separately. Manually verify even unflagged companies before counting a grade. Preserve each missing case until the window closes and leave it ungraded if unresolved. Recalculate the unchanged comparisons on the verified subset, including grouped uncertainty where estimable. Keep any later study separate from this dated report.
