# Independent review of cycle 8

13/12/2026 · F-012 · [Study](../README.md) · [Decision criteria](../protocol.md)

**Passed for local research. Keep annual v6 and its validation thresholds unchanged.** The combination improved on annual v6 for the following Q1, yet missed the requirement to beat the latest quarter and the first nine months. There is no new annual validation credit. Future reports and a separate review of each company's accounting scope remain necessary.

## Decision check

Among 744 final grades, both additions together matched 346 results, annual v6 matched 304, nine months matched 410 and Q3 alone matched 458. The gain of 42 over v6 consisted of 48 more correct neutral calls and three fewer correct calls in each of the positive and negative classes. Reversals fell from 81 for v6 to 34 for the combination. Q3 alone had 29.

| Difference in final accuracy | Percentage points | Paired 95% interval by issuer | By connected group |
| --- | ---: | ---: | ---: |
| Both versus v6 | +5.65 | +2.68 to +8.48 | +3.48 to +7.94 |
| Both versus Q3 alone | −15.05 | −19.22 to −10.76 | −19.86 to −10.10 |

The 58 connected groups join companies sharing targets or peers across years. Q3 led the combined score in all six final years and all five industries with at least 30 cases. Assigning every ungraded disagreement to either method puts the difference versus Q3 between −18.24 and −8.12 points across 850 forecasts. In 281 final groups with no explicit earlier first-quarter figure, the issuer interval against v6 included zero. Arithmetic on prior aggregate amounts recovered at least one original amount in 189 of those groups. Across both stages the stricter count of 284 grades without explicit prior amounts fell short of 500. Only 58 final grades also lacked identified earlier aggregates, all in one year.

## Evidence and limits

I prepared the independent calculations from the protocol, earlier QA readers and annual and interim inputs before examining the new Q1 outcomes. I waited for the prediction, early and final receipts before inspecting those results. Historical calculations use separate QA code on the study's shared sources. The hashes confirm local file consistency and ordering of the recorded times. They cannot establish independent blinding or a real-time data vintage.

- [Forecasts and controls](oracle.py) reproduced 41,605 attempted company-years, all 1,680 historical calls and the 29 and 31 pending groups from raw USD inputs. Checked each annual contribution, quarterly gap, normalized result and control. Rational arithmetic confirmed 1,521 distinct synthetic profiles, including 432 on a direction boundary. Simulations tested arithmetic only.
- [Original evidence](evidence8.py) verified 682 SEC issuer histories for Q1, 1,680 member periods, 32 missing originals, five mismatched report dates and 371 flagged filings. Reconstructed all grades and exclusions, including frozen peers, earliest filings, dates, concepts, USD units, event coverage and prior exposure. Rechecked the inherited 61 rosters, 6,847 Company Facts archives and 937 submission histories. Two early Q3 metadata dates differ from the quarter end. The protocol preserved cycle 7's exact financial periods for Q3 and required matching report dates for Q1.
- [Primary tests](results8.py) reproduced 88 classification summaries, 224 paired comparisons, 1,086 subgroup and batch counts, and both decision tables. Recomputed class errors, balanced accuracy, macro F1, bounds and 5,000 whole-cluster draws per dimension with seed 1102. [Secondary checks](secondary8.py) verified prior exposure, coverage, switches and 132 summaries plus 36 paired comparisons on separate horizons. The matched final panel of 611 adds no extra observations.
- [Accounting checks](financial8.py) verified the hashes of 148 original SEC filings, 1,841 interim statement cells and nine annual cells. Checked 240 accounting sensitivities, 18 illustrative variants and 2,329 reconstructions from earlier extracts. For example, [Global Payments](https://www.sec.gov/Archives/edgar/data/1123360/000112336026000093/gpn-20260930.htm) reported USD 280.888 million of parent earnings including USD 201.804 million from discontinued operations. Using only continuing profit changes the combined score from 66.7 to 64.5. The registered call stands. Full accounting continuity remains unverified across the broader historical sample.
- [Follow-up](future8.py) exercised both Q1 panels with artificial submissions and a simulated SEC client. Checked competing originals, amendments, currencies, control events, exact dates and tolerance boundaries, missing and conflicting evidence, all three directions, pending through 30/06/2027, ungraded afterward, manual confirmation, sealed snapshot replay and rejection of a damaged snapshot. No future filings were requested. Prior annual calls (95 and 50), Q2 calls (29 and 31) and guidance panels (three and three) remain separate and unchanged.
- [Offline report](viewer8.py) passed 80 Chrome 157 states covering English and Hebrew, five widths from 320 to 1,440 pixels, two periods, two samples and both benchmarks. Checked keyboard interaction, localization, overflow, links, controls, markers, intervals and per-class counts. Inspected English desktop and Hebrew mobile screenshots. The study and pending tables agree with their records.

The focused regression suite passed all 209 tests, including saved forecast history and both languages, with 101 existing UTC deprecation warnings. The first run completed in 651.99 seconds on a slow filesystem. After the terminal session was interrupted, a separate run on temporary memory-backed storage returned exit code 0 in 15.99 seconds. Both logs are retained under `.runtime/f012-qa/`. The independent run used Python 3.14.4, NumPy 2.5.4 and the starting worktree at `dcd745e`. Verified that all 1,526 baseline file hashes for app, web, tests and earlier research remain unchanged. No private history, live deployment, release or scheduled checks were part of this review.

## Reproduce

From the repository root, run these commands with assertions enabled. The archive checks use the local copies of the recorded SEC files. Omit `--archives` and the cycle 7 source check when only the portable evidence is available. The browser check uses an isolated local Chrome profile.

```bash
qa=research/company-outlook/cycle-8/qa
for part in oracle results8 secondary8 future8 viewer8
do
    ./.venv/bin/python -B "$qa/$part.py" || exit 1
done
./.venv/bin/python -B "$qa/evidence8.py" --archives
./.venv/bin/python -B "$qa/financial8.py" --archives
./.venv/bin/python -B research/company-outlook/cycle-7/qa/evidence7.py
TMPDIR=/tmp CONFIG_PATH="$PWD/config.example.yaml" ./.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_outlook*.py tests/test_company_outlook*.py tests/test_company_report_check_history.py tests/test_hebrew*.py tests/test_sec_financial_periods.py
```
