# How much of the year is already in the forecast?

F-011 · Seventh review · 12/12/2026 · Financial plan before looking at new results

**Test two different questions.** A large first-nine-month sales base dampens the effect of fourth-quarter surprises. Repeating the relative direction of January–September may therefore estimate the same calendar year well. An isolated third quarter can pick up a turning point more quickly but also highlights one-time charges and volatile orders. The next April–June period tests persistence after a longer gap with **none** of those months in the level being predicted. The year-ago denominator for that quarter still falls inside the original nine months. Large growth this year can make the next comparison harder. Better full-year estimates alone would not demonstrate skill on future business.

[Hess and Wolf, April 2023, EFMA paper](https://www.efmaefm.org/0efmameetings/efma%20annual%20meetings/2023-uk/papers/efma%202023_stage-4455_question-full%20paper_id-214.pdf) study interim changes in earnings as inputs to annual forecasts. [CFA Institute](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/company-analysis-forecasting) discusses matching the forecast horizon to cyclicality and firm circumstances. These sources motivate comparing horizons. Neither validates this rule. [Regulation S-X 10-01(c)(2)–(3)](https://www.law.cornell.edu/cfr/text/17/210.10-01) distinguishes quarter and cumulative income statements from year-to-date cash flows. [SEC Company Facts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) covers standard whole-entity concepts. Custom amounts, scope changes and facts on other calendars can require review of the original document. Sources consulted 12/12/2026.

## Financial contract

- Use dated annual groups with all 45 v6 units and the same two or three independent, same-industry peers throughout. For this interim comparison use calendar-year statements. Freeze each identity and exact original accession. Report uncertainty from shared issuer and peer sets. Document changes in control and repeated amounts, as a distinct CIK cannot establish economic independence.
- At the forecast date require an original public Q3 10-Q. For the first nine months and the third quarter use exact periods starting on 1 January and 1 July respectively, both through 30 September. Use the following year's 1 April through 30 June in an original Q2 10-Q, without the January–March component. Require matching prior-year sales from the same accession for each interval. Compare only complete groups, retaining the original peers regardless of missing outcomes. No direction for missing amounts or conflicting sales. No replacement with subsequent corrections, investment income, adjusted earnings or currency conversions.
- Use USD amounts, unique strictly positive sales in both periods with a common supported definition and finite current NetIncomeLoss over the same dates. Losses count. Within each company compute 100 × (current sales / prior sales − 1) and 100 × net income / current sales. Subtract the median of peer growth and the median of peer margins respectively. Require both spreads above 1 and 0.5 percentage points for positive or below −1 and −0.5 for negative. All other complete cases are neutral, including boundaries within 1e−10 point. Annual v6 and annual repetition are references across horizons in the Q2 test. The application makes no such Q2 prediction.
- Keep known annual outcomes apart from new evidence. First-nine-month information can already include a prior test quarter. Count shared observations and report where an outcome period is embedded in another input. Confirm the gain against standalone Q3, annual repetition, v6 and neutral on the same groups. For each period resample connected sets sharing any target or peer, including links across years, with replacement 5,000 times using NumPy seed 1102. Inspect groups with greater than tenfold annual sales differences separately. Reconcile selected original statements, consolidated cash outlays and debt against their notes.
- No prospective validation, scoring change or investment conclusion. Keep the 95 and 50 open annual ledgers under their original terms, with separate research comparisons where all interim evidence qualifies. A favorable result on a familiar full year cannot promote a replacement model.

## Synthetic example

Each cell gives year-ago sales → current sales and current net income in USD millions. Q3 is already included in the first nine months.

| Period | Company | First peer | Second peer | Growth gap | Margin gap | Direction |
| --- | --- | --- | --- | ---: | ---: | --- |
| January–September | 300 → 330, 33 | 300 → 315, 25.2 | 300 → 321, 28.89 | +4 | +1.5 | Positive |
| July–September | 100 → 102, 7.14 | 100 → 105, 9.45 | 100 → 105, 9.45 | −3 | −2 | Negative |
| October–December | 100 → 99, 6.93 | 100 → 105, 9.45 | 100 → 105, 9.45 | −6 | −2 | Negative |
| Full year | 400 → 429, 39.93 | 400 → 420, 34.65 | 400 → 426, 38.34 | +1.5 | +0.683 | Positive |
| Following April–June | 120 → 120, 8.4 | 110 → 115.5, 10.395 | 100 → 105, 9.45 | −5 | −2 | Negative |

The company's annual margin is 100 × 39.93 / 429, or 9.308%. The peer median is (8.25% + 9%)/2 = 8.625%. The first nine months correctly anticipate the year while missing both subsequent periods. Use aggregate dollars to calculate margins. Adding rates or averaging quarters would change the financial question.
