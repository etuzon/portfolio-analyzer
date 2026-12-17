# Independent financial review · 13/12/2026

**Retain annual v6. Keep Q3 alone in a separate quarterly research comparison.** No prospective result can distinguish the rules today. The stronger historical quarterly results for Q3 deserve a test on genuinely new statements. They do not establish a forecasting edge for an annual or investment decision. All eight earlier studies are known. There is no basis here for changing weights, peers, forecasts, accounting inputs or acceptance limits.

## What could have settled?

A [second retrieval](sec-confirmation.csv) of all 149 SEC submissions histories matched the [study digests](../sec.csv). It found no post-freeze filing as of the recorded UTC retrieval times. The first day after the 12/12/2026 information cutoff was a Sunday. [EDGAR normally accepts filings on weekdays](https://www.sec.gov/submit-filings). The check used the actual histories, including prior filing dates and annual period ends.

- **Annual.** Each of the 95 original and 50 separately screened forecasts starts at 31/12/2025. The permitted 335–395 day gap can admit fiscal ends as early as 01/12/2026 or as late as 30/01/2027. No qualifying original 10-K appeared. Require original comparable reported USD periods and all peers through 06/03/2028. Only the screened panel adds the two-year sales verification. [Annual instructions](../../cycle-3/prospective.md)
- **Guidance.** Every target period is still open. The three [software](../../cycle-4/events/forward/README.md) and three [holiday](../../cycle-6/events/forward/README.md) calls must remain separate. Verify the first reported sales announcements by 31/03/2027 against original periodic filings by 30/04/2027. Use full precision in USD millions. The adjustment divides the midpoint by the median of four earlier settled midpoint-to-actual ratios. For Amazon, 243,500 ÷ 0.9802776952 gives 248,399.00. Above 245,949.50, the adjusted estimate has smaller absolute percentage error, subject to rounding for display. All six adjustments exceed the top of guidance. Adding [Adobe’s extra week](https://www.sec.gov/Archives/edgar/data/796343/000079634326000177/adbeex991q426.htm) or [eBay’s Depop acquisition](https://www.sec.gov/Archives/edgar/data/1065088/000106508826000209/exhibit991erebayq32026.htm) again would double count effects already in the ranges.
- **Quarterly.** Q1 and Q2 2027 have yet to start. Their respective filing windows are 01/04–30/06/2027 and 01/07–30/09/2027. Compare standalone reported quarterly amounts, never cumulative substitutes. Keep both panels of 29 and 31 distinct at each horizon. Their FY2026 counterparts are subsets of the 145 annual calls. The cycle 8 Q2 and annual additions are diagnostic. [Q1 protocol](../../cycle-8/prospective.md) · [Q2 protocol](../../cycle-7/prospective.md)

I verified the 271 target, peer and horizon records in the [status ledger](../status.csv). The graded share is zero. Accuracy, errors including reversals, paired gains and confidence intervals have no observable denominator. Even a fully graded panel would represent a single forecast year. These records provide no live validation credit.

## How much can the frozen comparisons tell us?

The [independent replay](ledgers.py) checked all 145 v6 annual baselines from the frozen USD extracts with the [cycle 2 financial calculator](../../cycle-2/finance_check.py), both later persistence rules and each available quarterly method from the original Q3 and nine-month figures. It separately reproduced the six sales midpoints, adjustments and repeated growth benchmarks using 24 earlier results. [Overlap counts](overlap.csv)

- The 29 original targets plus MSCI and CoStar as peer-only issuers form seven connected groups. The 31 screened targets form nine groups. A shared target or peer connects comparisons transitively. Even separate groups can share economic shocks. Amazon also appears in three original groups and Meta in two screened groups across annual and quarterly tests. Their sales calls cannot be counted as independent confirmations.
- Control or reporting flags from the [prior review](../../cycle-7/finance/identity.md) affect 15 original and 12 screened annual groups. Eight in each involve a completed buyout. These counts overlap. [Hornbeck’s filing](https://www.sec.gov/Archives/edgar/data/866829/000086682926000034/hos-20260930.htm) uses Helix’s CIK but Legacy Hornbeck’s accounting history. None of the paired quarterly groups carries that control or reporting flag. Scope risk remains. For example [Global Payments](https://www.sec.gov/Archives/edgar/data/1123360/000112336026000093/gpn-20260930.htm) attributes 201.804 of its 280.888 million Q3 2026 parent income to a discontinued-operations tax benefit. Reconcile comparative sales, control, discontinued earnings and ownership in every member's original report before interpreting a grade.

### What a full panel would require

These are algebraic tests of how informative the fixed comparisons could be **if all their results are verified**. Each disagreement gives one extra match for the candidate, one for the reference or neither if both miss. An agreement adds no difference. I independently rebuilt the transitive groups, used the registered 5,000 draws with seed 1102, and checked the two 95% paired lower endpoints against the [study calculations](../interval-design.csv). I also checked the original pairwise severe reversal limit. A reversal swaps positive and negative. These counts describe hypothetical patterns. They imply no probability, no joint feasibility across peers, no actual grade and no overall acceptance decision.

| Candidate over reference | Panel | Disagreements | Patterns checked | Both lower ends positive | Also no extra reversals |
|---|---|---:|---:|---:|---:|
| Q1 both over v6 | Original | 6 | 729 | 19 | 18 |
| Q1 both over v6 | Screened | 6 | 729 | 19 | 16 |
| Q1 both over Q3 | Original | 15 | 31 selected | 31 | 28 |
| Q1 both over Q3 | Screened | 12 | 25 selected | 25 | 18 |
| Q2 Q3 over nine months | Original | 10 | 59,049 | 1,198 | 80 |
| Q2 Q3 over nine months | Screened | 4 | 81 | 1 | 1 |

For both Q1 panels versus v6, four or more wins with **no loss** are necessary. Only 12 of the 15 [four-win patterns](four-wins.csv) pass both interval tests in each panel. Where those wins occur matters. With no losses, a draw omitting all winning groups gives exactly zero gain. Among screened patterns with three winning groups, some have 124 such draws out of 5,000 while others have 128 or 131. This is close to the 2.5% tail. Keep the original seed and interpret borderline signs cautiously. All six five-win patterns and the all-win pattern clear both interval tests. The two Q1 comparisons against Q3 above include only all wins, one tie or one loss with all other differences won. Their counts do not describe all possible results.

On the [31 screened Q2 calls](../../cycle-7/q2-screened.csv) the only Q3 versus nine-month disagreements are Astec, Kirby, Meta and Addus. All four must favor Q3 to clear both interval tests on a complete panel. Then the hypothetical gain is 12.90 points and the two lower endpoints are 3.23 by issuer and 3.45 by connected group. Three wins and a tie produce zero lower endpoints. A missing observation is never a tie. Recheck on the verified subset and preserve the rest of the registered conditions. [All 81 patterns](q2-hypothetical.csv) use +1 for Q3, −1 for nine months and 0 for both wrong.

## Three known Q1 errors and what followed in Q2

These historical examples were selected **after grading**. I fetched 34 original 10-Qs covering every target and peer in the three groups, including one earlier Callaway comparator. The [Q3 and Q1](statements.csv) and [Q2](q2-statements.csv) records contain exact USD amounts, filing dates, accessions, links, SHA-256 digests and retrieval times. Each comparison uses positive current and year-ago sales in one report, current NetIncomeLoss, and two or three unchanged peers. Sales growth is 100 × (sales ÷ prior sales − 1). Net margin is 100 × income ÷ sales. Subtract the corresponding peer medians. Relative gaps in percentage points must jointly exceed +1 and +0.5, or both fall below −1 and −0.5. Exact thresholds and gaps within 1e−10 point of them count as neutral.

| Origin | v6 / Q3 / both | Q1 growth and margin gaps | Q1 grade direction | Q2 growth and margin gaps | Q2 grade direction |
|---|---|---|---|---|---|
| Vulcan, 12/12/2021 | Negative / negative / neutral | +22.06 / +3.72 | Positive | +22.71 / −7.34 | Neutral |
| Albemarle, 12/12/2023 | Positive / positive / positive | −44.38 / −5.78 | Negative | −42.14 / −17.11 | Negative |
| Callaway, 12/12/2025 | Negative / negative / negative | +5.39 / +4.21 | Positive | −8.04 / −3.50 | Negative |

[Q1 calculations and sensitivities](cases.csv) · [Q2 calculations](q2-cases.csv) · [Frozen Q1 results](../../cycle-8/final-grades.csv) · [Frozen Q2 results](../../cycle-7/final-grades.csv)

**Vulcan grew by acquisition.** The [Q3 filing](https://www.sec.gov/Archives/edgar/data/1396009/000139600921000050/vmc-20210930x10q.htm) already disclosed that Vulcan had bought U.S. Concrete on 26/08/2021. Q3 included only part of the combined business. [Q1 2022](https://www.sec.gov/Archives/edgar/data/1396009/000139600922000017/vmc-20220331x10q.htm) revenue of USD 1,540.7 million versus 1,068.3 million gave 44.22% growth. Note 16’s unaudited pro forma comparator of 1,345.5 million would imply 14.51%, below the peer median of 22.16%, and neutral with the reported margin. This is a sensitivity only. In [Q2](https://www.sec.gov/Archives/edgar/data/1396009/000139600922000036/vmc-20220630x10q.htm) Vulcan still outgrew its peers. Its margin lagged despite stronger concrete gross profit. Management reported an extra USD 40.3 million in diesel costs and a shutdown in Mexico. Those pressures alone cannot explain the entire relative gap.

**Albemarle faced a falling price even as volume grew.** Its [Q3 filing](https://www.sec.gov/Archives/edgar/data/915913/000091591323000180/alb-20230930.htm) warned of increased exposure to variable and index pricing. The [Q1 report](https://www.sec.gov/Archives/edgar/data/915913/000091591324000100/alb-20240331.htm) showed sales down from USD 2,580.252 million to 1,360.736 million. Energy Storage accounted for 93.71% of the decline. Management attributed roughly USD 1.7 billion of segment headwinds to price and mix, partly offset by USD 598.8 million from volume. The [IEA market review](https://www.iea.org/reports/global-critical-minerals-outlook-2024/market-review), [published 17/05/2024](https://www.iea.org/news/sharp-declines-in-critical-mineral-prices-mask-risks-of-future-supply-strains-as-energy-transitions-advance), estimated 2023 lithium demand growth of 30% alongside a roughly 75% spot price fall. This later review is explanatory context. Contract prices differ from spot. [Q2](https://www.sec.gov/Archives/edgar/data/915913/000091591324000139/alb-20240630.htm) brought another reported pricing drag and a USD 188.198 million net loss.

**Callaway’s business and the peer medians changed.** The [Topgolf sale agreement](https://www.sec.gov/Archives/edgar/data/837465/000119312525286175/d55238d8k.htm) preceded the forecast. [Q1 2026](https://www.sec.gov/Archives/edgar/data/837465/000083746526000017/modg-20260331.htm) presented Topgolf and Jack Wolfskin as discontinued and retained 40% of Topgolf under equity accounting. Comparing USD 687.5 million with the reclassified 629.6 million gives +9.20%. Using [original sales](https://www.sec.gov/Archives/edgar/data/837465/000083746525000049/modg-20250331.htm) of 1,092.3 million across incompatible businesses would give −37.06%. Removing USD 18.2 million in discontinued income alone would leave the Q1 direction positive.

By Q2 Callaway grew 1.97% and earned a 12.28% margin. Its peers achieved median values of 10.00% and 15.78%. The same trade policy affected each differently. Gross pre-tax tariff benefits equaled 1.76% of sales for [Callaway](https://www.sec.gov/Archives/edgar/data/837465/000083746526000022/caly-20260630.htm), 5.68% for [Acushnet](https://www.sec.gov/Archives/edgar/data/1672013/000167201326000158/golf-20260630.htm) and 17.68% for [Escalade](https://www.sec.gov/Archives/edgar/data/33488/000143774926024943/esca20260630_10q.htm). Acushnet identified about USD 7 million of additional incentive compensation against the 46.6 million gross benefit. Escalade recognized 10.2 million with 9.0 million collected after quarter end. Callaway deferred 6.7 million to Q3. [These amounts](tariffs.csv) describe scale before tax. They cannot be subtracted directly from net profit. No grade changes.

The same initial Q3 miss preceded three different Q2 patterns. Investigate timing of consolidation, one-off items, product pricing and peer exposure on future results. Keep reported figures, any explanatory sensitivities and the forecast as originally recorded separately identifiable.

## Closing financial review

I checked the [scope](../scope.md), [report builder](../report/build.py), [English and Hebrew explanations](../report/render.js) and the [assembled report](../report/index.html). Both versions distinguish the ungraded forecasts from the earlier evidence, apply the registered decision criteria and describe the examples as selected after grading. The amounts, directions, sources and paired uncertainty agree with the underlying records. Each report comparison subtracts the reference’s accuracy from the selected method’s accuracy. An increase of one percentage point equals 0.01 in the historical CSVs.

The [independent calculation](history_review.py) joins 850 final calls by forecast year and CIK in cycles 7 and 8. It reproduces the 48 historical summaries, including every class error and reversal, 126 paired comparisons with 504 gain intervals, 96 summaries by economic conditions, 136 Q1 cases reversed by at least one method and 24 rows of transitions between quarters. It checks the embedded report data directly. This reuses earlier grades. Only the three selected examples above have a fresh statement-level reconstruction here.

| Earlier outcome | Q3 hits | Nine-month hits | Q3 gain in points | Linked 95% interval in points |
|---|---:|---:|---:|---:|
| Following Q1 | 458 / 744 | 410 / 744 | +6.45 | +2.56 to +10.40 |
| Following Q2 | 383 / 676 | 347 / 676 | +5.33 | +1.65 to +8.95 |
| Same year | 517 / 723 | 600 / 723 | −11.48 | −16.01 to −7.36 |

These historical intervals describe variation among the observed cases. For Q2 there were also 37 disagreements without grades. If all 37 favored nine months, the 36-hit lead for Q3 would become a one-hit deficit across all 850 calls, or −0.12 points. This bounds the potential effect of missing evidence. Among 668 cases with both quarterly grades, Q3 pointed opposite to Q1 in 22. In Q2 seven stayed opposite, twelve became neutral and three matched. Six origin years and shared companies limit how far these results generalize. The Q2 comparison was chosen after seeing prior results. Keep nine months as the benchmark for the year already in progress, management’s midpoint for sales and Q3 alone under separate quarterly study. Revisit the decision when the frozen calls have verified results.

## Replay

Run from the repository root with the project environment. No application or database imports are needed.

```bash
review=research/company-outlook/cycle-9/finance
for check in ledgers cutoff q2 constraints filings history_review
do
  ./.venv/bin/python -B "$review/$check.py" || exit 1
done
```

The default replay checks retained tables. For online re-verification of the historical statement amounts and hashes add `--sources` to [filings.py](filings.py). SEC submissions change. The independent rerun of [cutoff.py](cutoff.py) with `--sources` was restricted to 13/12/2026. [Q2](q2.py) enumerates each screened-case permutation. [Constraints](constraints.py) checks all six comparisons with direct interpolation at the registered percentile. All arithmetic follows frozen contracts. The diagnostics do not create new outcomes or financial scores.
