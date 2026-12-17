# Company Outlook • Cycle 16

15/12/2026 · [Interactive English report](report/index.html) · [דוח אינטראקטיבי בעברית](report/index.html?lang=he) · [Financial review](finance/review.md) · [Independent QA](qa/README.md) · [Replay](reproduction.md)

**Keep v6 for continuity. Reject experimental v7 as a replacement.** No fully future horizon approached reliable 75% accuracy. A year with nine published months reached 83.1%, just **one** more hit than carrying those months forward. This local study adds zero prospective validation observations. There was no production change, commit, deployment, forecast settlement or new enrollment.

## What was actually predicted?

Every 12/12 origin uses its original target and peers. Compare the company's year-over-year sales growth and net margin with the respective medians of those peers. Both above the +1 and +0.5 percentage-point cutoffs give positive. Both below −1 and −0.5 give negative. Everything else, including exact boundaries, is mixed. A company can grow while falling behind peers. Stock returns, valuation and investor suitability have different objectives.

The experiment used [four accounting methods](protocol.md), with no new score weights. They transfer seasonal margin changes to Q1, add a projected residual quarter to the known year, repeat the trailing twelve months for the next year, and use a two-year sales trend with a typical margin for the second year. The annual v6 direction is applied outside its normal horizon in three rows for reference. All methods in a row face identical cases. The 3,100 attempts are repeated views of 401 target issuers, including 2,263 gradable rows. **Do not pool them into an accuracy estimate.**

| Target after the December cutoff | Graded / attempted | v6 | Q3 only | Nine months | v7 | v7 difference from relevant simple control, 95% range in points |
|---|---:|---:|---:|---:|---:|---:|
| Q1, first wholly future quarter | 744/850 | 304 (40.9%) | 458 (61.6%) | 410 (55.1%) | 442 (59.4%) | −2.15 [−8.62, +3.77] vs Q3 |
| Year underway | 723/850 | 333 (46.1%) | 517 (71.5%) | 600 (83.0%) | 601 (83.1%) | +0.14 [−3.53, +4.03] vs nine months |
| Next full year | 500/781 | 195 (39.0%) | 275 (55.0%) | 249 (49.8%) | 255 (51.0%) | −4.00 [−9.38, +1.43] vs Q3 |
| Second full year alone | 296/619 | 125 (42.2%) | 137 (46.3%) | 128 (43.2%) | 127 (42.9%) | −3.38 [−15.58, +8.33] vs Q3 |

[All seven methods and class counts](metrics.csv) · [Paired differences and uncertainty](paired.csv) · [Case explorer data](ledger.csv) · [Issuer versus peer errors](explanations.csv) · [Batches, industries, years and checks](subsets.csv)

The intervals resample transitive groups of related observations and origin years together. There are only four to six years and 39–61 graded connected groups per horizon. Wilson bounds treating observations as independent are included for orientation. Neither quantifies uncertainty from historical exposure, a small number of macro regimes, or undisclosed selection and economic overlap.

**Where the estimate came from.** The first three sets reproduced every previously published label. Second-year outcomes follow the same historical groups into FY+2. Historical information was already accessible. The four respective counts using a fallback among grades were 49, 288, 300 and 95. For the next full year the core method matched **98/200** versus **118/200** for Q3. The remaining 300 grades repeat Q3. Never credit those as fresh insights. For the year underway the core matched 363/435 versus 362/435 for nine months. Many groups lacked matching revenue tags or had different overlapping sales or earnings. The conservative checks reduce support.

**Selection and attrition.** Later membership was never required. For the next full year, 190 attempts lacked usable peers alone, 66 lacked target results alone, and 25 lacked both. Even granting every unknown result an artificial hit gives ceilings of 64.5%, 68.6% and 72.7% for Q1 and the two fully future years on this attempted roster. The current year spans 70.7–85.6% in that stress test. Those are limits for this particular sample. No grades were assigned to missing observations. The original universe itself favored comparable December reporters with unusually complete data. This is not evidence about all listed firms, Israeli companies or future entrants.

**Dependence.** Admit groups chronologically by year then CIK, reserving every member before seeing outcomes. V7 vs Q3 gave 30 vs 36/63 in Q1, 20 vs 23/41 next year, and 14 vs 13/30 in the second year. The latter advantage disappeared with sales corroboration, 11 each of 21. For the current year v7 trailed nine months 55 vs 56/67. This ordering checks sensitivity to dependence. It cannot establish common-control independence.

## Deterioration deserves a separate question

| Target | Actual peer declines | Missed by v6 / Q3 / v7 | False alarms by v6 / Q3 / v7 | Opposite extremes by v6 / Q3 / v7 |
|---|---:|---:|---:|---:|
| Q1 | 209 | 131 / 87 / 96 | 141 / 84 / 86 | 81 / 29 / 35 |
| Year underway | 192 | 104 / 47 / 24 | 122 / 55 / 29 | 69 / 9 / 0 |
| Next full year | 141 | 91 / 64 / 71 | 96 / 55 / 65 | 60 / 22 / 27 |
| Second full year | 84 | 50 / 53 / 58 | 49 / 45 / 47 | 38 / 20 / 22 |

* Of 479 following years with both labels, 190 had a decline in the company's own operating margin beyond 0.5 points. **109 of the 190 did not fall behind peers on both measures.** Conversely, 57 of 138 relative declines lacked that own-margin drop. Even perfect prediction of the existing label would miss most of these operating declines. [Finance reconciliation](finance/replay.csv)
* Applying v7's peer warning to 665 available own-margin outcomes missed 190 of 262 operating declines and generated 105 false alarms. Repeating the company's own Q3 operating warning missed 140 and produced 197 false alarms. The 50 fewer misses came with 92 extra alarms. The 665 require an own-margin control and outcome. They do not require all future peers. The 479 above require both realized labels. [Matched warning tests](downside.csv)
* Rising inventory relative to sales missed 50 of 139 following-year operating declines versus 72 for the Q3 operating warning. False alarms were 89 versus 88. The paired change in the miss rate was −15.83 points [−33.33, +2.48]. Of 178 warnings, 37 came without a stock increase. With issuer-disjoint groups the benefit fell to one saved miss in 32, and Q1 disjoint results worsened. In manufacturing the ratio got 116 vs 95/189 on this binary task. Outside it both matched 69/135. [Challenges](warning_checks.csv) · [Independent follow-up](finance/inventory.csv)
* Falling current contract liabilities per sales dollar saved 17 misses with one additional false alarm in 292 following years. The miss-rate range also crossed zero. An absolute decline in the liability alone had fewer false alarms but missed 61 versus 45. Prepayments can disappear through delivery, cancellation or changed terms. Direct conversion evidence remains missing.

## Failed methods and alternatives

1. [Fifteen isolated warnings](standalone.csv) were tested at four horizons. A separate test changed a mixed Q3 to negative only when one component was already weak and **one** warning fired. Of 60 [matched comparisons](factors.csv), 58 lost hits, one tied and one gained one hit. The lone gain, refinancing pressure in FY+2, was +0.53 points [−4.40, +6.67]. A rule designed to save missed declines can produce more false alarms and severe errors. No warning entered v7. These are correlated diagnostics, with no multiplicity-adjusted discovery.
2. [Changing only the growth estimate](leg_contrasts.csv) in the current year matched 612/723 versus 600 for nine months. It saved five misses with one fewer false alarm, but the advantage was +1.66 points [−0.33, +4.02]. Changing margin alone lost 13 hits. The joint estimate gained one. For the implied Q4 still underway, the forecast was available on 465 of 850 attempts and matched 197/331 graded cases against Q3 at 208. A strong yearly estimate offers limited evidence about the remaining period. [Implied Q4](implied.csv)
3. [Early conditional frequencies](modes.csv) learned from 2012–17 only gave 381, 517, 263 and 122 hits. Some cells lacked support and reverted to Q3. The method reduced opposite errors in some periods by avoiding directional predictions. It did not beat each horizon's simple reference.
4. [Seven original-report cases](failures.md) separate earlier warnings from hindsight. On 62 of the 245 full-year v7 mistakes only replacing the peers with their actual outcomes fixed the call. On 52 of 125 correct mixed calls a component was wrong. Diagnosing a numerical error does not identify a preventive rule.
5. [Investment principles and issuer tests](investing.md) cover owner earnings, investment returns, control, guidance, pricing, organic growth and Israeli conditions. [Financial analyst's evidence](finance/README.md) includes 20 original releases, contrary cases and Israeli disclosures. Testable proxies are narrow. Actual maintenance needs, management quality, pricing elasticity, organic acquisition contributions, timing-qualified backlog and geopolitical effects could not be isolated systematically for the entire roster.

## Next cycle

Keep the validation gate at **30 or more distinct qualifying prospective outcomes, at least 75% correct and a 95% Wilson lower bound of at least 75%**. Retain every study-specific rule, including minimum improvements, paired lower bounds, severe-error safeguards, subgroup limits, multiple testing controls and independent replication. The [15-cycle review](history.md) explains why the experiment supplies no new validation credit.

1. Preserve the first eligible originals using the [original sequence](../cycle-12/history.md) and [supplemental custody plan](../cycle-13/handoff.md). Preserve FY2026 originals from 01/01/2027 and the first Q1 2027 originals from 01/04/2027 under their separate windows. All 2,111 forecasts and overlapping comparisons remain unmodified. No automatic checks are enabled by this work.
2. If an independent study becomes feasible, test the own-margin warning separately from rank. Fix one horizon and the cost of missed deterioration versus an extra review before enrollment. First verify title, inventory stage, commitments and expected shipment windows. Include exits, independent custody, disjoint economic groups, several origins, fixed review dates and a replicated sample with adequate power. The historical manufacturing split is a challenge to replicate, not a new enrollment rule.
3. Keep Q3 as the future reference and nine months as the current-year control. Preserve sales-only estimation as a nowcast research question. Stop adding score weights based on exposed errors. An investor can already ask for a dated downside case and the next observable reason to change it, without any application connection. [Direct AI workflow](../../../.agents/skills/buffett-davidi-analysis/references/early-warnings.md)
