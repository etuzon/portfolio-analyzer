# Financial audit of Company Outlook validation

**17/12/2026 UTC · Keep annual v6 and the Cycle 30 stop. Zero prospective credit.** The historical comparisons support investigation. None justifies replacing the annual model, promoting a shadow rule, assigning a probability to a company or trading a security. The tests below check financial arithmetic and how the system handles evidence. Independent replication remains outstanding.

## What was checked

Run from the repository root with the existing isolated pytest configuration.

```bash
./.venv/bin/python -m pytest -q tests/test_monitor_financial_audit.py
```

All **79 tests passed** on 17/12/2026. The [audit tests](../../tests/test_monitor_financial_audit.py) use the [exposed dashboard package](../../reference-data/outlook-history.json.gz), five specifically named historical CSVs and invented records held in memory. They do not launch a campaign, use a portfolio store, acquire new reports, access signing keys or open or hash protected evidence.

| Evidence | Date and scope | Independent check |
| --- | --- | --- |
| [Cycle 16 protocol](../../research/company-outlook/cycle-16/protocol.md), [inputs](../../research/company-outlook/cycle-16/inputs.csv), [later reports](../../research/company-outlook/cycle-16/later.csv) and [calls](../../research/company-outlook/cycle-16/ledger.csv) | 15/12/2026. Decisions each 12 December from 2020 through 2025, ending earlier for longer horizons. Graded target filings span 29/01/2021 to 13/05/2026. | Recomputed Q3 and nine-month controls, 2,263 outcomes and both peer gaps using exact fractions and each original group. Reconciled frozen v6, v7, persistence and fallback calls. |
| [Cycle 22 protocol](../../research/company-outlook/cycle-22/protocol.md), [US ledger rows](../../research/company-outlook/cycle-22/ledger.csv) and [filing notes](../../research/company-outlook/cycle-22/investigations.csv) | 15/12/2026. US decisions on 12 December of 2020–24, through 2023 for two-year outcomes. Graded target filings span 28/01/2022 to 15/04/2026. | Recomputed 665 warning grades, serious cases, annual and interim timing, 466 decision-date filing links, 506 two-year outcomes and the three magnitude targets. |
| [Cycle 30 method](../../research/company-outlook/cycle-22/loop/campaign/30.md) and [closing review](../../research/company-outlook/cycle-22/loop/campaign/renewal/independent.md) | 17/12/2026. Same exposed US decisions. | Independently reconstructed the prior-gross and fixed-overhead sensitivities from the Q3 amounts and sales changes. Challenged sign, magnitude, missing outcomes and omissions separately. |

The tests preserve the originally exposed definitions. They use supplied group memberships, annual v6 and v7 calls, historical persistence, the cumulative operating-profit control and the cash-proxy labels where the underlying amounts are incomplete. Cross-filing splices cannot recreate every contemporaneous comparative. Cycle 16 retains its known partial-sales issue. The review did not authenticate underlying filings, reconstruct the entire scoring history or establish ownership independence. Prior studies outside the package remain [published evidence](director.md).

## Results by question

All deltas below are candidate minus reference on identical graded cases. Intervals are **dashboard** crossed group-by-origin 95% resampling intervals. The earlier archived studies used their own random draws and methods. The same issuer, period or peer can appear in several panels. Never add those panels to obtain a trial count.

| Target and candidate vs reference | Graded / attempted | Candidate vs reference | Wins / losses | Delta and interval |
| --- | ---: | ---: | ---: | ---: |
| A · Pressure vs Combined | 665 / 781 | 286 vs 295 hits | 11 / 20 | −1.35 pp [−4.59, +1.57] |
| B · Annual plus nine months vs annual | 506 / 619 | 392 vs 387 hits | 27 / 22 | +0.99 pp [−5.09, +6.38] |
| C · Sales, shared movement vs zero | 682 / 781 | 19.33 vs 19.60 MAE | 251 / 152 | −0.27 pp [−1.64, +1.70] |
| C · Net income, shared movement vs zero | 663 / 781 | 64.80 vs 61.58 MAE | 147 / 175 | +3.22 pp [−0.47, +14.06] |
| C · Operating profit, prior gross vs zero | 332 / 781 | 23.97 vs 20.28 MAE | 122 / 210 | +3.69 pp [+1.73, +6.44] |
| D · Year underway, v7 vs nine months | 723 / 850 | 601 vs 600 hits | 33 / 32 | +0.14 pp [−3.60, +4.02] |
| D · Next full year, v7 vs Q3 | 500 / 781 | 255 vs 275 hits | 21 / 41 | −4.00 pp [−9.61, +1.73] |
| D · Second full year, v7 vs Q3 | 296 / 619 | 127 vs 137 hits | 31 / 41 | −3.38 pp [−15.73, +8.04] |
| E · Following Q1, v7 vs Q3 | 744 / 850 | 442 vs 458 hits | 50 / 66 | −2.15 pp [−8.72, +3.84] |

A positive accuracy delta favors the candidate. A negative mean absolute error (MAE) delta favors the candidate. All values in the final column are percentage points. Unchanged cases count in the denominator. Ties account for the remaining pairs.

### A and B · Detection, burden and timing

| Rule | TP | TN | FP | FN | Precision | Recall | Specificity | Balanced accuracy | Macro F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Combined | 204 | 91 | 312 | 58 | 39.53% | 77.86% | 22.58% | 50.22% | 42.71% |
| Pressure | 215 | 71 | 332 | 47 | 39.31% | 82.06% | 17.62% | 49.84% | 40.20% |
| Annual | 56 | 331 | 27 | 92 | 67.47% | 37.84% | 92.46% | 65.15% | 66.62% |
| Annual plus nine months | 83 | 309 | 49 | 65 | 62.88% | 56.08% | 86.31% | 71.20% | 71.86% |

**A.** With operating profit O and positive sales R, a decline requires 200 × (O₁R₀ − O₀R₁) < −R₀R₁. A move from 5% to 4.5% fails the strict threshold. A serious decline also requires O₀ > 0 > O₁. Both rules issued 749 times. Pressure caught 51/53 serious events versus 48, gaining three identities and losing none. Its 11 incremental detections required 20 more false alarms, or 1.82 per extra detection. Total reviews rose from 584 to 618 including ungraded calls. At 215/547, precision sits slightly below the 262/665 event prevalence. Cost preferences could justify investigation. Replacement would require fewer false alarms than **both** rules, retained serious identities, no net detection or lead loss and independent robustness.

The median from decision to annual filing was 441 days under both rules. Of 215 Pressure detections, 204 had an observed interim decline, at a median 148 days. Of those 204, **122** had all three interim readings. Another three complete grids showed no interim decline, giving 125 complete grids among all 215. Missing earlier readings can overstate time to the first clue. These intervals measure reported events, with no proof of actionable lead or avoided losses.

**B.** Both annual reports are required. Nonpositive operating profit in either future full year counts as failure. Annual alone issued 590 calls and both rules were available for 589. Only 506 had grades. The combined screen's 392/506 gives 77.47%, with Wilson lower endpoint 73.63%. The separate cash-after-equipment proxy lost eight hits, from 327 to 319 on 435, despite 22 extra detections. Sustainable cash per original share requires maintenance investment, normalized working capital, debt priority and dilution evidence.

**Missing results.** For n grades, w wins, l losses, u otherwise eligible unknown outcomes and d disagreements within u, the accuracy gap after resolution is bounded by 100 × (w − l ± d)/(n + u). Agreements cancel. For A, the rules disagree on 3 of 84 missing outcomes, leaving −1.60 to −0.80 pp. For B, 12 of 83 leave −1.19 to +2.89 pp. Neither range repairs missing input coverage.

### C · Size and sign

Sales growth is 100 × (R₁ − R₀)/R₀. Each profit change is 100 × (P₁ − P₀)/R₀, in points of prior positive sales. This permits a starting loss. Signed error is forecast minus actual. MAE averages absolute errors, median absolute error takes their median and bias averages signed errors. Sign accuracy treats zero as a separate class.

The prior Q3 gross margin as a fraction multiplies nine-month sales growth in percent. For example 30/100 × 8 gives 2.4 points. On 332, gross sensitivity improved signed bias from −12.41 to −8.88 points but raised median absolute error from 4.02 to 5.92. It got 178 signs right, including 56 with larger errors than zero. Fixed overhead got 184 signs right. A constant positive sign would have matched 204 outcomes. No observation was flat.

The operating sample lost 396 attempts to missing gross inputs, 19 more to missing controls and 34 more to unknown outcomes. The reverse triangle inequality limits each missing outcome's most favorable MAE difference to minus the distance between predictions. Even granting that bound for all 34 leaves gross sensitivity **2.68 points worse** on 366. Omitting any one issuer, sector, industry, linked group or origin also left it worse. This result says little about the 415 missing-input or missing-control cases. Shared movement's sales advantage is uncertain and Q3 got 460 sales signs right despite its larger 31.91 MAE.

### D and E · Peer direction

Calculate each member's revenue growth and net margin on its own currency basis, then subtract the separate frozen peer medians. Require both gaps above +1 and +0.5 points or both below −1 and −0.5. Equality within 10⁻¹⁰ points is neutral. A missing comparison remains ungraded. A neutral miss is distinct from an opposite extreme.

The year underway already has nine months observed. Its apparent 83.13% v7 accuracy cannot test the next full year. On that later year, 300/500 calls reused Q3. Removing them leaves 98/200 for v7 versus 118/200 for Q3. The corresponding nonfallback counts were 363 vs 362 on 435 underway, 78 vs 88 on 201 second full years and 419 vs 435 on 695 following quarters. On all 744 quarters Q3 had 29 opposite errors versus 35 for v7. The 17 disagreements among 106 ungraded quarters leave a possible v7 gap of −3.88 to +0.12 points. Q3 remains a quarterly research control. Original annual v6 remains unchanged pending independent evidence.

## Numerical controls and limits

- The audit reconstructs 45 model summaries and their annual trends. Each class is tested against the rest using set intersections. Precision = TP/(TP+FP), recall = TP/(TP+FN), specificity = TN/(TN+FP) and F1 = 2TP/(2TP+FP+FN). Balanced accuracy and macro F1 average recall and F1 over all expected classes. Undefined denominators stay unavailable. Coverage is matched grades divided by attempts. Exclusion is its complement. Issuance counts known model calls even outside matched support.
- The Wilson oracle solves (k − nx)² = 1.959963984540054² × nx(1 − x) in decimal arithmetic. Only distinct eligible annual v6 results can count. Require n ≥ 30, k/n ≥ 75% and unrounded lower endpoint ≥ 75%. At 27/30 the lower endpoint is 74.378917%, at 28/30 it is 78.676542%. **37/42 fails** at 74.999610% despite displaying 75.00%. A synthetic 28/30 and a perfect shadow on the same records still count only 30. With shared peers and a single origin, they give one linked group and no independent replication.
- For 36 contrasts the oracle aggregates counts and sums before sampling, using 5,000 draws and seed 1102, sorted labels and independent group and year weights. Empty crossed draws are removed. It reconstructs 216 equal-tail intervals and 180 leave-one-cluster-out ranges. All appearances of a given issuer or peer map to one group within a panel. This checks consistency of the links, leaving undisclosed control relationships unresolved. A separate controlled draw verifies pooling equal profiles in large live samples retains every origin's counts and gains and never pools unlike profiles.
- Compute each exploratory two-sided tail as (1 + count of absolute centered draw deviations at least as large as the absolute observed gap)/(1 + valid draws). Use the maximum over issuer, sector, industry, origin, linked group and group × origin. The Holm adjusted value at p is the capped maximum of t × number of hypotheses with raw values ≥ t over thresholds t ≤ p. Retain unavailable tests in family size and withhold their outputs. Treat the 36 historical contrasts and three live or shadow contrasts as separate families. Eight historical adjusted values fell below 5%. **All eight favor the simpler reference.** They concern v6, neutral and prior direction vs Q3 for Q1, v6 vs Q3 for the next full year, and v6, Q3, neutral and prior vs nine months for the year underway. These exploratory tails do not control all earlier selection, overlapping outcomes or repeated monitoring dates.
- Synthetic acceptance checks cover duplicate issuer IDs, a CIK arriving on retry, first-record precedence, altered symbols, the 120-day alignment, timing, revised or missing evidence, currency and reported accounting basis, co-dated amendments and conflicting accessions. The first unambiguous original and verified contemporaneous sales comparison govern. Absent historical metadata cannot demonstrate original completeness. Correcting ambiguous evidence can reduce apparent coverage.

## Decision and independent replication

The [Cycle 10](../../research/company-outlook/cycle-10/protocol.md), [Cycle 12](../../research/company-outlook/cycle-12/forward/protocol.md) and [Cycle 13](../../research/company-outlook/cycle-13/protocol.md) requirements apply separately. Preserve at least 30 clean pairs per applicable horizon, identical issuance, ≥3 pp gains and required positive paired lower bounds against the specified comparator and v6 where applicable, superiority over distinct simple controls, no additional severe reversals, ≤1 pp loss each in balanced accuracy and macro F1 and ≤5 pp loss in each qualifying SIC and origin cell of at least 30. Require both cell types, multiple origins and independent replication. A missing check fails. Keep the original 5,000-draw plans, respective seeds 1102 and 1313, full original primary family and separate two supplemental hypotheses under 5% Holm. The dashboard's exploratory family cannot substitute for these tests.

Preserve the [original order](../../research/company-outlook/cycle-12/history.md) of 409 earlier and 1,702 later calls. The 181 overlapping supplemental issuers add zero trials. The [custody handoff](../../research/company-outlook/cycle-13/handoff.md) requires the FY2026 prerequisite in the inclusive 01/01/2027–30/06/2027 window, with Q1 originals in 01/04/2027–30/06/2027 where applicable. Individual deadlines still govern. No calendar count or aggregate release proves acquisition timing, comparable accounting, clean support or replication.

A weakening origin, an arithmetic pass, a released tally or a shadow lead of at least three points on at least 30 pairs warrants human review only. The tests exercise those triggers. Even a perfect single-origin result leaves the independent requirements unmet. Retain the pause pending materially new, unexposed evidence and a separate authorization. Permanent empirical retirement would need independently replicated harm or two adequately powered, nonoverlapping multi-origin reviews excluding a useful gain under the original safeguards.

## Final financial acceptance · 17/12/2026 UTC

**Pass for the tested local scope.** After the corrections to first-publication dates and quarterly evidence at issuance and evaluation, 127 tests passed, including the 79 financial checks above, 26 [publication cases](../../tests/test_monitor_publication_qa.py) and 22 [lifecycle checks](../../tests/test_monitor_lifecycle.py). The 61 warnings concern deprecated UTC datetime helpers. No financial acceptance objection remains in these checks.

```bash
./.venv/bin/python -m pytest -q tests/test_monitor_financial_audit.py tests/test_monitor_publication_qa.py tests/test_monitor_lifecycle.py --tb=short
```

For **both SEC and generic inputs**, competing annual starts of 01/01/2026 and 02/01/2026 with the same 31/12/2026 end kept the earliest observed publication in both input orders. In the synthetic timeline the original on 15/02/2027 reported sales of 120 against 100 and net income of 24. That implies 20% growth and a 20% margin. With unchanged peers at 0% and 10%, the target's gaps were +20 and +10 points. Changing one of two peers instead gave −10 and −5 points. Both outcomes correctly missed the frozen neutral call. The later 10/03/2027 version stayed separate. With the original absent the grade was withheld until a successful retry.

The SEC parser records the US-GAAP basis for its US-GAAP facts under `sec-periods-v5`. Disclosed changes or loss of a known accounting basis, conflicting same-day evidence, amendments without an original, and sales comparisons dated after the original failed eligibility. A verified comparative in the original outcome filing required the same accession, form and date. A conflict involving an older comparison did not invalidate subsequent clean pairs.

All nine previously failing quarterly cases now withhold the grade. The three explicit markers `form=10-Q`, `period=Q4` and `fp=Q1` were each tested on the target's current amounts, a frozen peer's current amounts and the target's prior sales denominator. Each would otherwise turn equal year-end figures into an apparent neutral hit. Each produced zero eligible observations, zero matches and unavailable accuracy.

Four further HTTP checks injected a 10-Q **only at issuance**, into either the target or a peer and either the latest baseline year or its prior-year denominator. All four retained the original neutral score of 50. Even after clean annual evidence arrived, each had zero eligible observations, zero matches and zero graded shadow pairs. Code inspection confirmed that the frozen target and peer records carry both conflict flags. The gate reserves the first decision before excluding it as unverified, preventing replacement by a later registration for the same case.

In a separate six-origin replay, five graded calls and one pending call remained distinct from the synthetic releases. Three hits gave 60% accuracy and a 23.07% Wilson lower endpoint, with no promotion.

The future dates in these checks belong to invented fixtures. These checks cannot establish live provider completeness, disclosure timing outside the available filing history or independent prospective performance. No new prospective observations were awarded.
