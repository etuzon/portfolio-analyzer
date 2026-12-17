# Independent QA · 15/12/2026

**Ready for local research use. Reject the 75% reliability claim and keep annual v6 unchanged.** The [report](../report/index.html) accurately describes an exploratory reconstruction. The only horizon above 75% already included nine reported months. It gained one match on those nine months and lost one in the subset with no issuer reuse. The next full quarter and both wholly future years missed the objective even under the most favorable treatment of every unresolved attempt.

| Target | v7 correct / graded | Comparator on same grades | Unresolved / attempted | Possible fraction across all attempts | No reused issuers, v7 vs comparator |
|---|---:|---:|---:|---:|---:|
| Following Q1 | 442 / 744 | Q3 458 | 106 / 850 | 52.00–64.47% | 30 vs 36 of 63 |
| Current year | 601 / 723 | Nine months 600 | 127 / 850 | 70.71–85.65% | 55 vs 56 of 67 |
| Following full year | 255 / 500 | Q3 275 | 281 / 781 | 32.65–68.63% | 20 vs 23 of 41 |
| Second full year | 127 / 296 | Q3 137 | 323 / 619 | 20.52–72.70% | 14 vs 13 of 30 |

The endpoints divide known hits and known hits plus all unresolved cases by attempts. These hypothetical limits leave every missing grade untouched. The no-reuse screen took the earliest group by year and target ID before looking at outcomes, excluding any later group sharing even one issuer. This leaves common time and sector risk. The horizons overlap.

## What could mislead an investor

- Of 500 graded following years, 300 used the Q3 fallback. On the other 200, v7 matched 98 against 118 for Q3. Among 125 correct neutral calls, 52 missed at least one component band and 29 missed both. Of 245 wrong calls, replacing just the issuer forecast with realized numbers was uniquely sufficient for 101, replacing just peers for 62, either substitution worked for 22 and neither alone worked for 60. These are explanations available after grading.
- Of 190 operating-margin declines on 479 paired following-year observations, 109 did not meet the peer-decline rule. Even a perfect peer classifier would miss them. Separately, on 324 comparable operating results, inventory relative to sales saved 22 misses with one extra false alarm. It saved one miss in the 32 disjoint cases. Of 178 warnings, 37 occurred without an inventory increase. The ratio cannot establish a loss of orders.
- Revenue guidance got 9 of 11 comparable directions. Both missed declines came from Gilat. Correcting for the last miss raised average absolute error from 3.16% to 3.70% of prior sales on ten common cases. None of eight product backlog attempts established comparable timing. Two selected surviving businesses cannot represent Israel.
- I recomputed the main paired cluster intervals and Wilson limits. As another sensitivity, I enumerated all ordered calendar-year resamples with replacement, 46,656 each for Q1 and current, 3,125 for following and 256 for second full year. The central 95% changes in matches versus the table's comparators were −6.63 to +2.07, −2.14 to +2.58, −6.41 to −1.10 and −8.87 to +4.82 percentage points. Calendar resampling alone misses dependence across shared issuers. Few origins, missing outcomes and many exploratory tests preclude a dependable advantage.

## Independent checks

I derived the financial tests from the [frozen protocol](../protocol.md), raw figures and original comparison groups. I then checked the implementation's conservative cross-period sales concepts, overlaps and domain exclusions. All 1,404 named SEC archive digests matched. I reconstructed 320,672 amount, conflict and blank cells across 10,021 original filing row instances, 850 event windows and 154 in-scope 8-Ks. An exact calendar interval can still lack an acceptable fiscal-period tag. For example, [MSA's September filing](https://www.sec.gov/Archives/edgar/data/66570/000006657023000043/msa-20230930.htm) has Q1 metadata on July–September amounts in the archive. A withheld input does not establish missing business activity.

| Evidence | Acceptance covered |
|---|---|
| [Sources](sources.py), [financial reconstruction](oracle.py), [results](results.py) | Dated selection, raw Q3 and nine-month controls, fixed peers, 3,100 primary attempts, 465 implied Q4 calls, modal training cutoffs, fallbacks, 60 standalone and 60 single-warning comparisons, confusion counts, intervals and missing-case limits |
| [Splits](splits.py) | 17,514 subgroup counts, 132 warning splits, 16 failure breakdowns and 2,263 graded explanations. All 5,950 frozen annual components recomputed from signed historical spreads. No new upstream v6 normalization |
| [Finance](finance.py), [additional tests](addenda.py) | All 16 guidance attempts, 48 comparison rows, 22 original document hashes, five paired company examples, eight EPD annual tables, 70 commercial readings, 136 own-margin contrasts and four outcome overlaps |
| [Browser](browser.cjs) | Local file offline in Chrome. English and Hebrew at 320, 390, 540, 1024 and 1440 pixels. All six sections, keyboard skip and focus, language state, four horizons, filters, paging, empty results, ungraded cases, warning detail and neutral calls with component errors. 220 states and 4,120 numeric comparisons passed |

All seven user-level financial skill aliases resolved to the maintained copies. Company Outlook is registered directly as a project skill. I tested the [direct research guidance](../../../../.agents/skills/buffett-davidi-analysis/references/early-warnings.md) with a synthetic Israeli case. With ₪50m operating cash already reflecting a ₪10m stock build, ₪12m sustaining cash spending and ₪15m growth spending, ₪38m remains after sustaining and ₪23m after both. The ₪9m management accrual needs reconciliation. Deducting it again or counting the stock build twice would understate cash. A previous ₪300m segment plus a regrouped ₪60m makes current sales of ₪360m flat. Margin at 9% fell one point while leading peers at 6%. A sponsor's promise needs a funded action, milestone and evidence of what reaches diluted minority shares before crediting recovery.

## Recheck

From the repository root, using Python 3.14.4 and NumPy 2.5.4 in this review, run

```sh
dir=research/company-outlook/cycle-16/qa
./.venv/bin/python -B "$dir/results.py"
./.venv/bin/python -B "$dir/splits.py"
./.venv/bin/python -B "$dir/finance.py"
./.venv/bin/python -B "$dir/addenda.py"
```

For the archive checks, use `sources.py` with the listed public SEC files present and pass the directory of [named originals](../originals.csv) to `addenda.py`. The review used `/tmp/cycle16-primary`. Browser QA used Node 22.22.1, playwright-core 1.62.1 and Chrome 157.0.8103.38. Run `node "$dir/browser.cjs"` with playwright-core on the module path. This session used `NODE_PATH=/tmp/outlook16-ui/node_modules`. The browser opens no live services. I also reproduced 28 study outputs and eight finance tables in temporary directories and matched the generated HTML byte for byte.

**Signed by the independent QA agent · 15/12/2026 · workflow step 11.** Local worktree based on `dcd745e`. HTML SHA-256 `686208aea307b442b2418949b6c9b5550cd0e36e61c0971774108fd5812cc761`. No unresolved acceptance defects for this research scope. I checked numerical examples from the supplied extracts and selected archived originals. I did not independently retrieve every external publication, certify the historical universe or establish external custody. The study adds zero eligible prospective observations. No application access, protected evaluation inspection, pending forecast changes, deployment or release assessment.
