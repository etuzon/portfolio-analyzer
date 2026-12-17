# Financial questions set before grading

12/12/2026 · F-011 cycle 5 · Historical research

## Can the proposed filter change enough calls to matter?

[Counting earlier calls](opportunity.csv) measures how often two rules disagree. It does not measure which was correct. The [script](opportunity.py) reads only the sealed prediction tables from cycles 2–4, including cases with missing follow-up. Their published aggregate results were already known.

| Earlier forecasts | Total | v6 directly opposed repetition | Free cash flow margin opposed repetition |
|---|---:|---:|---:|
| Early | 1,976 | 3 | 311 |
| Final | 1,355 | 2 | 169 |
| Total | 3,331 | 5 | 480 |

Repetition, or persistence, uses today's sales growth and net margin relative to fixed same-industry peers to predict next year's direction. A current lead greater than 1 percentage point in sales growth **and** 0.5 points in margin gives positive. Both trailing by more than those amounts gives negative. All other eligible cases are neutral. A direct disagreement means positive versus negative. v6 already assigns 22 of 45 weight units to these two inputs. Opposing signals are possible but scarce. Even if always right where the calls differ, a filter based on the opposite v6 direction could add at most 5 hits relative to repetition on those 3,331 calls if all were graded. This is a bound on historical opportunities, not a bound on a new population.

Free cash flow (FCF) margin uses 100 × (operating cash − absolute capital spending) ÷ positive sales. A conflicting cash signal means this margin trails the peer median for a positive repetition, or exceeds it for a negative repetition. Differences within 1e−10 percentage points count as ties. This could detect profit that depends on working capital timing. It could also penalize investment in expansion, or reward companies postponing needed investment. The sign alone cannot distinguish these explanations.

For example, two peers each grow sales from 100 to 105 and earnings from 7.2 to 8.4. The target grows sales from 100 to 110 while earnings fall from 30 to 11. All amounts are synthetic USD millions. Growth leads by 5 points and net margin leads by 2, so repetition gives positive. If operating cash and capital spending are 5 and 5 for the target versus 25 and 4 per peer, the FCF margin gap is −20 points. Long-term debt of 66 versus 10.5, and current ratios of 1 versus 2, give v6 component points of 7.5 for growth, 5.5 for net margin and zero on the five others. The score is 28.9 out of 100, below 35. Either veto changes repetition to neutral. An absent capital spending amount would prevent scoring.

## Independent diagnosis

The main study's protocol fixes the decision. These financial checks leave every prediction and grade intact.

1. Reconstruct the seven components and direction from the dated annual records. Check for overlapping reporting groups using identical sales and operating cash at the same fiscal end under different identifiers. Investigate flagged entities in filings when possible. Equal figures cannot by themselves establish common control.
2. Break down direct conflicts with persistence on the same cases. Count those that improve an exact match by changing to neutral, those losing a match, those where neither matches and those with no grade. Preserve the symmetric split by positive and negative repetition and the comparison with v6.
3. For each cash conflict, test whether **operating cash margin alone** has the same conflict before subtracting capital spending for the target and each peer. Recompute medians from issuer margins. A conflict present only after investment identifies sensitivity to the deduction. It does not identify the cause or quality of investment. Report exact matches and opposite-direction mistakes with no reclassification of missing evidence.
4. Check statement totals, debt definitions and cash outlays against selected original filings. If both capital expenditure tags or both paths to debt are available, quantify sensitivity to substituting the second cash outlay or the matched current and noncurrent debt pair separately, at fixed peers. No imputation. Show how these definitions can affect the score or the cash conflict.

[Fama and French, April 2000, abstract](https://ideas.repec.org/a/ucp/jnlbus/v73y2000i2p161-75.html) document variation in how quickly profitability returns toward a longer-run level. [CFA Institute on reporting quality](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/evaluating-quality-financial-reports) explains why accruals and one-time gains merit checking against cash. [SEC staff guidance, question 102.07](https://www.sec.gov/rules-regulations/staff-guidance/corporation-finance-interpretations/non-gaap-financial-measures) cautions that FCF definitions vary and mandatory uses of cash can remain. [SEC Company Facts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) contains standard entity-wide facts and can omit custom concepts. I reviewed these sources on 12/12/2026. None establishes these models' weights or predictive performance.
