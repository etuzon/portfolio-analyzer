# Cycle 30 · Independent numerical QA · 17/12/2026

**Ready for the historical arithmetic review. Reject a forecast gain.** The proposed sensitivity increased mean and median absolute error against no change. Its absolute bias improved, but all five years and all 264 individual omissions still favored no change on mean absolute error. Preserve the no-change benchmark for C. This is exposed historical discovery with zero prospective observations. A and B were untested.

## Independent reconstruction

I checked [the protocol](../30.md), [decision](30-gate.json), [frozen support](30-support.txt) and [charter](../../charter.md) against the supplied [ledger](../../../ledger.csv). I reported eligibility to the coordinator before scoring and fixed the independent results before opening [the archive](30-results.json). The coordinator supplied the frozen random draw order. The [QA program](paired_qa.py) neither imports the study code nor reads the archive in its default mode.

- Ledger SHA-256 `35ba5e44b279fef97aeeed047bb00d4932bdb92794c061cfd72a1f7999bf6dba`.
- Matched key SHA-256 `883e5ab71da19b488b3d257556b19e5757dbb7a671466c17e52497044f42c41a` on sorted `year,10-digit CIK` lines joined with LF and no trailing LF.
- Archive SHA-256 `68362a571d54787b15fa2577124a84805b83e849b4d5cb9922df12025c305723`. All 344 text and integer fields matched exactly. Across 480 numerical fields the largest absolute difference was 5.69 × 10⁻¹⁴ or less. The comparison rejects differences of 10⁻¹⁰ or more. Judging signs and wins uses no tolerance. In-memory changes of one unit to the candidate hit count, win count and MAE each failed the check.

Run from the repository root with Python 3.14.4 and NumPy 2.5.4 as tested.

```bash
qa=research/company-outlook/cycle-22/loop/campaign/renewal/paired_qa.py
./.venv/bin/python -B "$qa" --coverage-only
./.venv/bin/python -B "$qa"
./.venv/bin/python -B "$qa" --compare-archive
```

## Eligibility and dated evidence

The ledger contains 781 distinct US issuer-origins for 12 December 2020–24. Of these, 396 lacked both gross profits. Of the remaining 385, 19 lacked core benchmarks and 34 further rows lacked outcomes, leaving 332 matched observations (42.51% of attempts), 163 issuers, 47 linked groups and 49 sectors. Fourteen of the 19 also lacked outcomes. Thus 48 of 385 gross-covered rows had unknown outcomes before the benchmark filter. The 34 with otherwise complete inputs comprise 30 sales-basis gaps and four sales conflicts.

All matched Q1, Q2, Q3, nine-month and prior annual filings have dated CIK links before the decision. Q3 and nine months share the same filing. All supplied peer dates precede cutoff. No dated input fell on the decision date. All matched annual targets have CIK links and publication dates in Y+2 by 30 June. Raw signed results reproduce every `out_profit` as 100 × (O1 − O0) / R0, with positive annual and quarterly sales. Quarterly and annual profit-change inputs reconcile with operating-margin changes plus current margin times growth. The three-quarter median and all 17 product forecasts tie to their components, including 39 dated product-peer Q3 links. The original shared-movement control was retained unchanged. It is distinct from an industry profit forecast.

This review checks ledger dates, links and internal amounts. First-original status, units and fiscal spans beyond those fields require filing evidence. Nine-month sales growth is supplied as a rate without the two underlying revenue amounts. The ledger supports no general claim about contribution, capacity utilization or variable costs. Public-source review of the two preselected illustrations is separate. No additional evidence or outcomes were sought.

## Paired error results

The candidate is nine-month sales growth in percent times comparative prior Q3 gross profit divided by prior Q3 sales. Four prior and eight current negative gross profits were retained. The target is operating-profit change in percentage points of prior sales. Bias is prediction less actual. W/L/T counts smaller, larger and tied **candidate** absolute errors on the same rows as each comparator. Signs credit exact positive, zero or negative matches. There were 204 positive outcomes, 128 negative and none unchanged.

| Forecast on 332 rows | MAE | Median absolute error | Bias | Sign hits | W/L/T | Candidate less control MAE | Paired 95% range |
| --- | ---: | ---: | ---: | ---: | --- | ---: | --- |
| Prior gross sensitivity v1* | 23.974 | 5.924 | −8.876 | 178 | — | — | — |
| No change | 20.284 | 4.025 | −12.410 | 0 | 122/210/0 | +3.691 | +1.752 to +6.349 |
| Q3 | 31.154 | 6.187 | −9.854 | 182 | 177/155/0 | −7.180 | −25.396 to +1.689 |
| Nine months | 31.839 | 6.588 | −18.826 | 159 | 190/142/0 | −7.865 | −40.266 to +0.960 |
| Prior annual | 26.869 | 6.022 | −15.891 | 177 | 160/172/0 | −2.895 | −10.404 to +1.997 |
| Quarterly median | 47.070 | 6.293 | −35.866 | 166 | 181/151/0 | −23.096 | −136.215 to +1.618 |
| Shared movement | 21.975 | 4.090 | −13.972 | 93 | 124/208/0 | +1.999 | −3.017 to +5.585 |
| Cycle 19 profit implication | 23.160 | 5.388 | −9.200 | 184 | 154/178/0 | +0.814 | −0.644 to +2.311 |
| Cycle 22 quarterly mean | 44.349 | 6.589 | −29.137 | 161 | 196/136/0 | −20.375 | −108.747 to +0.375 |
| Q3 growth × prior margin | 24.099 | 5.625 | −9.479 | 184 | 167/165/0 | −0.124 | −1.865 to +1.622 |
| Nine-month growth × current margin | 23.414 | 5.870 | −9.117 | 180 | 154/177/1 | +0.561 | +0.030 to +1.273 |

Each of 10,000 draws resampled 47 linked groups then five years independently with replacement using NumPy default_rng(301217) and sorted string keys. I repeated each paired row according to the product of its multiplicities and took ordinary means and medians. All draws were nonempty. The 2.5th and 97.5th percentiles of candidate less no change were +0.094 to +4.506 for median absolute error, +0.556 to +7.342 for signed bias and +44.304 to +62.535 percentage points for sign accuracy. The code reports all four paired intervals against each comparator. Resampling cannot create independent years. Five overlapping origins, clustered issuers, multiple comparisons and exposed labels limit inference.

| Origin | Pairs | Candidate MAE | No-change MAE | Difference | W/L/T |
| --- | ---: | ---: | ---: | ---: | --- |
| 2020 | 51 | 11.183 | 6.743 | +4.440 | 16/35/0 |
| 2021 | 63 | 18.873 | 11.199 | +7.674 | 14/49/0 |
| 2022 | 66 | 69.599 | 67.453 | +2.146 | 29/37/0 |
| 2023 | 87 | 10.902 | 8.670 | +2.232 | 36/51/0 |
| 2024 | 65 | 10.124 | 7.361 | +2.763 | 27/38/0 |

The 2022 median improved by 0.075 points even as its mean worsened. Candidate less no-change MAE after dropping one year ranged from +2.758 to +4.209. Omitting individual linked groups or sectors yielded +3.495 to +3.977 for each sweep. Issuer omissions gave +3.463 to +3.813.

On the smaller 17-row product subset, 12 issuers span five groups and five sectors. The candidate won nine and lost eight against product peers. Candidate, product peers and no change had MAEs of 22.200, 21.988 and 18.938, median errors of 7.190, 8.133 and 4.007, biases of +14.319, +14.114 and +10.427, and 7, 7 and 0 sign hits respectively. The candidate won four and lost 13 against no change. The subset does not establish a general product-peer advantage. No comparable dated guidance or industry profit forecast was supplied.

## Missingness and illustrations

For any candidate call f and unknown outcome y, the error gap |f − y| − |y| lies in [−|f|, +|f|]. Across the 332 measured pairs the summed gap was +1,225.287. The 34 ungraded rows with otherwise complete support have summed |f| of 244.726. Even allowing every possible outcome on these rows, the combined 366-row mean gap must lie between **+2.679 and +4.016** points. No missing outcome was filled. This bound does not cover the 396 missing gross inputs or 19 missing controls and leaves generalizability unresolved.

By year then CIK, the first case was Diodes (2020). Its forecast was −7.292191 × 122,046,000 / 323,674,000 = −2.750 against an actual +11.524. The last was Atlas Energy Solutions (2024). Its forecast was +65.943844 × 79,625,000 / 157,616,000 = +33.314 against an actual −11.817. Both missed direction. Neither illustration alone identifies why the mechanical cost assumption failed.

**Numerical QA complete.** The arithmetic supports rejection of a forecast gain. No changes to the application, model, comparison panel, journal or deployment are part of this review.
