# Company Outlook · First prospective check

F-011 and F-012 · 13/12/2026 · Local research

[Explore the English and Hebrew report](report/index.html) · [Frozen calls and status](status.csv) · [SEC source register](sec.csv) · [Financial review](finance/README.md) · [Independent QA](qa/README.md) · [Reproduction and next checks](reproduction.md)

**Keep annual v6 unchanged. Continue testing Q3 alone as a separate quarterly candidate.** No new original report qualified for a grade. No prospective evidence supports switching models. The first nine months remain useful for estimating the partly reported year. Keep management’s original midpoint as the sales benchmark.

## What was available

The [SEC check](sec.csv) covered all 149 distinct issuers, including every peer, with 95 additional Company Facts responses for the original annual panel. The latest filing date was 11/12/2026. The last acceptance was at 01:32:03 UTC on 12/12/2026, before the first forecast was recorded at 18:29 UTC that day. The check fell on Sunday, outside [normal EDGAR submission hours](https://www.sec.gov/submit-filings). A [second independent retrieval](finance/sec-confirmation.csv) matched all 149 responses.

| Target | Separate panels | Verified grades | Next evidence |
|---|---|---|---|
| Sales guidance | Software and holiday | 0/3 and 0/3 | Check first announcements in February–March through 31/03/2027. Confirm original filings by 30/04/2027. |
| FY2026 | Original and screened | 0/95 and 0/50 | Original 10-Ks as filed through 06/03/2028. The permitted fiscal gap already allows some December ends. |
| Q1 2027 | Original and screened | 0/29 and 0/31 | First original 10-Q in 01/04/2027–30/06/2027. |
| Q2 2027 | Original and screened | 0/29 and 0/31 | First original 10-Q in 01/07/2027–30/09/2027. |

These are 271 pending records across eight panels. The Q1 and Q2 issuers recur, their annual comparisons are subsets of the 145 and Amazon and Meta also have sales forecasts. The 271 records cannot be treated as independent observations. **Prospective accuracy, errors, severe reversals, false positives and negatives, sales errors and confidence intervals are unavailable.** No result entered live validation. No monitoring was scheduled.

## How much can these panels tell us?

**Q1.** Every one of the eight main methods has 29 original and 31 screened predictions. The two groups contain just seven and nine connected sets of companies once shared peers are counted. The combined forecast differs from v6 only six times in each panel. It differs from Q3 alone 15 and 12 times. All 29 original calls are identical for growth alone added to v6 and for both additions. That panel cannot establish whether adding margin to growth improves classification.

**Q2.** Q3 alone and nine months differ on ten original calls and only four screened calls. The four are Astec, Kirby, Meta and Addus. On a fully observed screened panel Q3 would need to win all four to clear both existing confidence checks. Three wins with both methods wrong once leave the lower bounds at zero.

**Why that matters.** We kept every call fixed and checked the possible differences in hits. At each disagreement one method can be right or both can be wrong. With complete Q1 coverage, the combined rule needs at least four wins and no losses against v6 in each panel. Even then, just 12 of the 15 possible ways to win four and tie twice clear both lower bounds. Concentrating wins in companies with shared peers can leave little independent evidence. The [interval calculations](interval-design.csv) and [independent reversal checks](finance/README.md#what-a-full-panel-would-require) are hypothetical. The patterns have no assigned probability. A missing result is never a tie. Apply all original tests to the verified cases when they exist.

**FY2026.** The interim methods cover only 29/95 and 31/50. Preserve the remaining annual calls. The [method counts](distribution.csv) include the previous margin, cash, persistence and other benchmarks on their own available sets. Control or reporting flags affect 15 original and 12 screened annual comparisons. Five involve [a reverse acquisition](https://www.sec.gov/Archives/edgar/data/866829/000086682926000034/hos-20260930.htm) under Helix’s original SEC identifier. Even in the interim subsets, a member’s prior Q3 sales differed across filings in 8 and 16 groups respectively. Rounding can explain some differences. Review the original consolidated statements and notes before interpreting any grade.

[Matched predictions](calls.csv) · [All pairwise disagreements](disagreements.csv) · [Shared issuers](finance/overlap.csv) · [Hypothetical patterns](hypothetical-patterns.csv) · [Methods and registration links](scope.md)

## What the known historical errors tell us

These are rechecks of cycles 7 and 8, with forecast origins in 2020–25. Each cell shows matches, accuracy and severe reversals. The last column estimates a year largely reported by the forecast date. Annual v6 has a different intended horizon from the quarterly tests. No historical result is fresh evidence.

| Method | Following Q1, 744 grades | Following Q2, 676 grades | Same full year, 723 grades |
|---|---:|---:|---:|
| Annual v6 | 304 · 40.86% · 81 | 287 · 42.46% · 74 | 333 · 46.06% · 69 |
| v6 + quarterly sales growth | 339 · 45.56% · 46 | 315 · 46.60% · 50 | 401 · 55.46% · 25 |
| v6 + quarterly net margin | 330 · 44.35% · 58 | 307 · 45.41% · 59 | 351 · 48.55% · 41 |
| v6 + both | 346 · 46.51% · 34 | 326 · 48.22% · 35 | 416 · 57.54% · 11 |
| Q3 alone | **458 · 61.56% · 29** | **383 · 56.66% · 31** | 517 · 71.51% · 9 |
| First nine months | 410 · 55.11% · 43 | 347 · 51.33% · 41 | **600 · 82.99% · 1** |
| Repeat prior year | 314 · 42.20% · 61 | 297 · 43.93% · 47 | 369 · 51.04% · 37 |
| Always neutral | 329 · 44.22% · 0 | 321 · 47.49% · 0 | 351 · 48.55% · 0 |

Each horizon began with 850 final calls. The complete three-horizon subset of 611 gives the same ordering at the top. Earlier extracts could expose parts of these outcomes. Only 281 final Q1 groups and 382 final Q2 groups lacked explicit amounts for all members in earlier extracts. The Q1 combined rule gained 48 neutral hits and lost six directional hits against v6. Q3 alone made 65 false positive calls and missed 79 positive results, compared with 82 and 122 for both additions and 130 and 119 for v6. Always neutral misses every directional result.

[Full class errors, balanced accuracy and macro F1](historical.csv) · [Paired gains, missing-result bounds and 95% intervals](historical-paired.csv)

| Q3 alone minus nine months | Gain in points | 95% interval by issuer | 95% interval by shared companies | Extreme bounds including unresolved calls |
|---|---:|---:|---:|---:|
| Following Q1 | +6.45 | +3.17 to +9.70 | +2.56 to +10.40 | +3.41 to +7.88 |
| Following Q2 | +5.33 | +1.72 to +8.81 | +1.65 to +8.95 | −0.12 to +8.59 |
| Same full year | −11.48 | −15.27 to −7.76 | −16.01 to −7.36 | −12.00 to −7.53 |

The intervals use 5,000 paired draws of the specified groups. The last column assigns every unresolved disagreement to either method in turn to bound the difference, without assigning grades. Missing outcomes could erase Q3’s observed lead over nine months in Q2. Repeated issuers, selection and six origin years limit generalization.

**Did large errors persist?** Among the [668 forecasts with both quarterly results](historical-transitions.csv), Q3 alone reversed direction against Q1 in 22. The same call was again opposite in Q2 in seven cases, neutral in outcome in 12 and correct in three. Across these 668 cases, v6 had 41 reversals that persisted across both quarters and the combination had 15. This diagnostic includes cases without a full-year result.

- [Vulcan Materials](https://www.sec.gov/Archives/edgar/data/1396009/000139600922000017/vmc-20220331x10q.htm) reported 44.22% sales growth after buying U.S. Concrete. Using its pro forma prior-year comparison gives 14.51% and would move the Q1 outcome from positive to neutral. The original result stands.
- [Albemarle](https://www.sec.gov/Archives/edgar/data/915913/000091591324000100/alb-20240331.htm) reported lower lithium prices and an adverse product mix that outweighed volume growth. Its negative relative result persisted through Q2.
- [Callaway](https://www.sec.gov/Archives/edgar/data/837465/000083746526000017/modg-20260331.htm) reclassified two divested businesses. Sales grew 9.20% on its comparable base. Using the old business scope would misleadingly imply a 37.06% decline. In Q2 the original negative call matched as peers outgrew it and reported different tariff benefits.

The [financial review](finance/README.md) reconstructs all three examples from 34 original 10-Qs, including each peer. These examples were chosen after grading. Across the [historical economic groups](historical-conditions.csv), Q3 had 16 severe Q2 reversals in 204 cases when May US unemployment was at least 5% and 15 in 472 below it. The higher-unemployment group contains only 2020 and 2021 origins. The [original releases](../cycle-7/conditions.csv) describe conditions at annual selection. Sector mix, selection and common shocks can explain differences. They do not identify causes.

**Decision.** Investigate accounting continuity, one-time gains and exposure to changing prices before considering new weights. Keep the original statements, forecasts, peer lists, formulas and thresholds intact. The quarterly candidate needs genuinely new results and the predeclared comparisons. Nothing here demonstrates stock-return predictability. Any production switch still requires user approval.
