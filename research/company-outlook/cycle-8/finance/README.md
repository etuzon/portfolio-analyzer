# Why did adding both measures help less than repeating Q3?

F-012 · Independent financial review · 13/12/2026 · [Plan](plan.md) · [Research protocol](../protocol.md) · [Decision](../README.md)

**Keep annual v6.** On 744 final Q1 comparisons the combined rule gained 42 matches over v6. It got **48 more neutral results right and six fewer directional results right**. Its 34 severe reversals were far fewer than v6’s 81. Q3 alone did better on all three classes and had 29 reversals. These statements describe the next Q1 against frozen peers. Annual validation and stock returns are different questions.

| Method | Positive hits | Neutral hits | Negative hits | All hits | Neutral calls | Severe reversals |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Annual v6 | 87 | 139 | 78 | 304 | 308 | 81 |
| Add Q3 sales growth | 88 | 178 | 73 | 339 | 386 | 46 |
| Add Q3 net margin | 92 | 157 | 81 | 330 | 341 | 58 |
| Add both | 84 | 187 | 75 | 346 | 409 | 34 |
| Add both weights at median values | 50 | 205 | 54 | 309 | 471 | 45 |
| Q3 alone | 127 | 209 | 122 | 458 | 346 | 29 |

[Class and subgroup counts](breakdown.csv) · [Uncertainty](../final-contrasts.csv)

The extra quarter helped beyond simply moving scores toward the middle. With both gaps artificially set to zero, the same weights gained only five hits over v6. Actual quarterly information added another 37. The early period gave a weaker result, with just three extra hits over this control in 637 cases. On the final sample the combined rule beat adding sales alone by seven hits and adding margin alone by 16. Both issuer intervals for those differences include zero. Its deficit to Q3 alone was 15.05 percentage points, with an issuer interval of −19.22 to −10.76.

When annual v6 and Q3 pointed in opposite directions, adding both measures gave a neutral call **61 times in 66**. This avoided large mistakes but missed changes. It matched 21 results against 34 for Q3 alone. On 298 cases at or beyond the 20-point cap on either quarterly gap, the combined rule had 141 hits against 198 for Q3 alone. Within those caps the counts were 205 and 260. Capping cannot by itself explain the gap. These are descriptive comparisons chosen after grading.

## How much was genuinely hidden?

Only three early and 281 final grades had no explicit Q1 sales or net income for any group member in the older extracts. That excludes records of individual quarter amounts, yet other dates can reveal them. For instance, nine months less Q3 and Q2 leaves Q1. I tested the arithmetic **after grading**, using one issuer and one accounting concept at a time. For each calendar year I joined period endpoints, adding amounts going forward and subtracting them going backward. I excluded any direct Q1 value from this arithmetic and any interval with contradictory amounts. Only paths agreeing on one result qualified.

| Grades without explicit amounts | Early | Final |
| --- | ---: | ---: |
| All such grades | 3 | 281 |
| At least one member's sales or income recovered exactly | 3 | 189 |
| Both amounts recovered for every member | 0 | 26 |
| No such arithmetic path for any member | 0 | 92 |

The 26 are a subset of 189. These are current-quarter dollars. A matching number need not identify the same business or supply the year-ago denominator. In the 92 remaining final cases, Q3 alone got 56 right, both 44 and v6 36. These 92 still draw on previously collected sources. Reconstructability shows prior exposure, without establishing that these amounts entered a prediction. The 60 open Q1 calls are the genuinely forward comparison. [Arithmetic paths and dollar matches](derived.csv) · [Group audit](exposure.csv)

## Two examples chosen after grading

All amounts below are USD millions. The examples are part of the historical test. [Original statements](example-sources.csv) · [Recomputed rates](examples.csv) · [Peer calculations](example-tests.csv)

**One correct change and one lost hit in the same group.** [ANI](https://www.sec.gov/Archives/edgar/data/1023024/000102302425000108/anip-20250930.htm) had 53.58% Q3 growth but only an 11.68% margin. Its peers were Harmony, Puma and Jazz. Gap contributions of 12 and 2.6 lifted its annual 29.3 to 41.5. That neutral forecast matched [Q1 2026](https://www.sec.gov/Archives/edgar/data/1023024/000102302426000050/anip-20260331.htm). Sales rose from 197.122 to 237.462, growth 3.87 points ahead of peers. Net income of 29.492 gave a margin 2.66 points behind. Adding the two weights at peer medians would also have reached neutral at 36.1.

[Harmony](https://www.sec.gov/Archives/edgar/data/1802665/000110465925105962/hrmy-20250930x10q.htm) had Q3 growth and margin gaps of +21.97 and +5.01 points. Adding both lifted 59.6 to 67.3 and spoiled a correct neutral forecast. [Q1 sales](https://www.sec.gov/Archives/edgar/data/1802665/000110465926056720/hrmy-20260331x10q.htm) grew 16.59% from 184.733 to 215.387. Growth still lagged its peer median by 2.46 points. Income of 32.488 put the margin 2.66 points above the median. The same group also included Puma, where only the standalone Q3 method among these three methods correctly forecast a negative outcome.

**A sale changed the company under the same CIK.** [Topgolf Callaway announced](https://www.sec.gov/Archives/edgar/data/837465/000119312525286175/d55238d8k.htm) its agreement to sell 60% of Topgolf on 18/11/2025, before the 12/12/2025 cutoff. The filing used Item 1.01. The [closing disclosure](https://www.sec.gov/Archives/edgar/data/837465/000083746526000003/modg-20260101.htm) reported completion effective 01/01/2026. A screen for completed transactions alone misses the earlier warning.

In the [Q1 2026 report](https://www.sec.gov/Archives/edgar/data/837465/000083746526000017/modg-20260331.htm), Callaway sales of 687.5 grew 9.20% against comparable sales of 629.6. [Original Q1 2025 sales](https://www.sec.gov/Archives/edgar/data/837465/000083746525000049/modg-20250331.htm) had been 1,092.3. The new report treats Topgolf and Jack Wolfskin as discontinued. Q3, v6 and the combined rule all called negative. Growth and margin were 5.39 and 4.21 points above the median of Escalade and Acushnet, a severe reversal. Net income of 93.1 included 18.2 from discontinued operations. Even using 74.9 from continuing operations keeps the Callaway result positive. It also lifts Acushnet's relative margin from +0.115 to +1.439 points and changes its result from neutral to positive. Retain the registered grades and flag the change of scope. [Event evidence](transactions.csv)

## Check the 2027 panels for the same problems

For the 29 original and 31 screened forecasts, 62 distinct companies supply Q3 amounts, including CoStar and MSCI as peers only. I checked both original third-quarter filings for all 62. All 60 calls reproduce using the statement amounts. Repeated rounded facts in the commentary at Global Payments and Solaris agree with the more precise income statements within their reported precision. [124 source receipts](sources.csv) · [Inline amounts](inline.csv) · [Issuer comparisons](amounts.csv) · [Score sensitivities](scope.csv)

- **Changes in sales scope.** Nine 2025 comparatives differed from the original filings. CoStar, Primoris, MSCI and Shift4 differences fit rounding. [IFF](https://www.sec.gov/Archives/edgar/data/51253/000005125326000041/iff-20260930.htm), [S&P Global](https://www.sec.gov/Archives/edgar/data/64040/000006404026000058/spgi-20260930.htm), [Tripadvisor](https://www.sec.gov/Archives/edgar/data/1526520/000119312526448566/trip-20260930.htm) and [AdaptHealth](https://www.sec.gov/Archives/edgar/data/1725255/000162828026069570/ahco-20260930.htm) show discontinued activities. AdaptHealth moved Diabetes Health sales of 147.947 out of prior sales, leaving 672.367 from the original 820.314. Substituting the older number incorrectly flips the Q3 call for all three members of its group and moves peer Option Care from 61.5 neutral to 66.0 positive under the combined rule.
- **Acquisitions and tax.** [Global Payments](https://www.sec.gov/Archives/edgar/data/1123360/000112336026000093/gpn-20260930.htm) grew sales from 2,019.509 to 3,306.284. Worldpay, acquired 09/01/2026, contributed roughly 1,400. [Original prior sales](https://www.sec.gov/Archives/edgar/data/1123360/000112336025000077/gpn-20250930.htm) were 2,007.637. The [annual filing, Note 1](https://www.sec.gov/Archives/edgar/data/1123360/000112336026000008/gpn-20251231.htm) reports some operations moved back to continuing status in Q4 2025. I could not establish a dollar bridge for the entire 11.872 difference. Q3 2026 income attributable to Global Payments was 280.888, including a 201.804 tax benefit in discontinued operations. Using only 79.084 of continuing profit moves its margin gap from +0.722 to −5.381 points. Q3 alone changes from positive to neutral and the combined score falls from **66.7 positive to 64.5 neutral**. This also changes Uber’s Q3 call from negative to neutral via the peer median. Both recorded calls stand.
- **Noncontrolling interests.** In 28 of the 34 filings with a separate ProfitLoss amount, it differed from NetIncomeLoss. For instance [Solaris](https://www.sec.gov/Archives/edgar/data/1697500/000162828026071604/sei-20260930.htm) had 39.284 of total income, 4.684 belonging to noncontrolling owners and 34.600 going to the parent. Using ProfitLoss where available changes the Q3 call for Enterprise Products from positive to neutral. No combined direction changed. Using continuing parent income where separately identifiable changed the two Q3 calls and one combined call described above. These limited substitutions quantify sensitivity. They do not resolve every difference in accounting scope.

The [Global Payments annual reconciliation](annual.csv) illustrates a similar issue with cash. Operating cash of 2,656.592 less investment of 617.769 gives 2,038.823. The investment figure includes 165.293 from discontinued operations. Removing it alone would mismatch cash flows. Note 9 reports 21,551.201 in maturities excluding finance leases, the figure used by v6. Carrying values of 1,920.792 current and 19,541.512 noncurrent total 21,462.304, include 21.267 of leases and reflect issuance costs and discounts. Preserve the original definition for this test. Do not combine these totals.

**Before interpreting future grades**, check the original statements, agreement and closing dates for every member. Retain the same-filing comparison, reconcile unusual sales changes, noncontrolling interests and discontinued earnings. Flag uncertainty separately from the mechanical grade. The 148 filing checks used here cover selected cases plus every prospective Q3 member. The remaining historical groups use dated structured extracts and cannot establish complete accounting continuity.

## Replay

Run from the repository root. The default checks use the retained extracts. Add `--sources` to `inline.py`, `basis.py` and `examples.py` to verify the original SEC archives under `.runtime/f012-finance` and the cycle 7 submissions. All rates use unscaled USD in the input files. The original XML scale and precision are retained. The Python checks compare new results with the saved tables.

```bash
folder=research/company-outlook/cycle-8/finance
for part in inline basis scope examples exposure review
do
  ./.venv/bin/python -B "$folder/$part.py" || exit 1
done
```

[Review code](review.py) uses decimal arithmetic and the earlier independent [annual ratio checks](../../cycle-2/finance_check.py). It selects the sales-aligned dates for two duplicate income facts with identical amounts and adjacent starts. It reproduced 1,680 historical calls, 1,381 grades and all 60 pending predictions. [Scope](scope.py) keeps all other inputs fixed for the accounting alternatives. [Examples](examples.py) verify two historical groups separately. [Exposure](exposure.py) uses prior study amounts only after grading. No study observation enters live validation.
