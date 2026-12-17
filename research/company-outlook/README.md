# Company outlook / תחזית לחברה

Review date 12/12/2026 · Annual model `report-outlook-v6` · Recent developments `recent-disclosures-v2`

**Use the score to compare filed financial results. There is no demonstrated forecasting advantage.** On the primary historical panel, the model matched 41 of 92 outcomes. Predicting “neutral” every time matched 45. Only 7% of attempted company-years qualified. This evidence does not justify changing the weights to chase historical performance or using the score to predict share prices.

[Inspect all 110 graded cases](graded-cases.csv) · [Inspect 392 controlled simulations](simulations.csv) · [Read the implemented model](../../.agents/skills/company-outlook-model/SKILL.md)

## What changed

- **Peer quality.** A second listing of the same known issuer cannot add a vote. A conflicting SEC industry code disqualifies a peer even if entered manually. The diagram uses the same peers as the analysis. Exclusion reasons and missing measurements are visible.
- **Timing.** Annual analysis checks fiscal ends, both years’ publication dates, currency and report age. The earliest observed annual filing is retained separately from revisions. A later revision cannot turn a previously disclosed result into a new observation.
- **Evaluation.** Each forecast retains the target, its original peers and the comparison rules. The app checks the next fiscal year for each issuer. Missing, mismatched or late evidence prevents a grade. Validation recomputes direction from the recorded figures and shows the always-neutral benchmark for the same eligible observations. Earlier model history remains separate.
- **News.** The recent view shows filing dates, available event dates, links and warnings. Only the largest qualifying deduction on an original filing applies. Amendments can carry a warning. Incomplete or damaged coverage blocks the affected ranking. Recent developments leave the saved annual score unchanged.

## Historical results

The outcome asks whether the company's next annual revenue growth and net margin both beat their respective peer medians by more than 1 and 0.5 percentage points, or both trail by those margins. Mixed results and exact boundaries are neutral. Persistence applies the same rule to the baseline year. The annual score also uses earnings growth, cash flow, debt, liquidity and margin changes, so the outcome tests only part of the financial assessment.

| Forecast dates | Attempts | Graded | Model matches | Always neutral | Persistence |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2016–2025, primary | 1,320 | 92 | **41 (44.6%)** | 45 (48.9%) | 33 (35.9%) |
| 2011–2015, added earlier period | 660 | 18 | 8 (44.4%) | 3 (16.7%) | 10 (55.6%) |
| All dates, descriptive only | 1,980 | 110 | 49 (44.5%) | 48 (43.6%) | 43 (39.1%) |

The first 58 issuers yielded 61 graded cases and 24 matches. Adding 74 issuers under the same rules yielded another 31 cases and 17 matches. The earlier period was added to reach at least 100 historical evaluations. It contains only six issuers in two industries. Pooling both periods hides the primary shortfall. These retrospective samples contribute **zero** cases to the app's prospective validation.

### Which predictions missed

| Predicted in primary sample | Actual positive | Actual neutral | Actual negative |
| --- | ---: | ---: | ---: |
| Positive | 11 | 9 | 1 |
| Neutral | 10 | 21 | 11 |
| Negative | 5 | 15 | 9 |

Of 29 negative calls, 15 were neutral and five positive. A weak financial comparison therefore often failed to anticipate the following year's relative direction. For example, on 30/06/2016 Amgen scored 33.1. Its next growth rate beat the peer median by 6.40 points while its margin trailed by 4.80 points, a neutral outcome.

### Why most attempts could not be scored

| Primary exclusion | Attempts |
| --- | ---: |
| Missing shared measurements | 477 |
| Fewer than two eligible peers | 359 |
| No comparable starting reports or candidates | 320 |
| Industry needs a different model | 72 |

In the 477 incomplete comparisons, 419 lacked comparable long-term debt and 294 lacked free-cash-flow margin somewhere in the group. Counts overlap. Missing debt is not evidence of zero debt. A loss in the denominator can also make earnings growth undefined.

## Investigation of news

The app reads the filing categories in [SEC EDGAR submissions](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). The [official Form 8-K](https://www.sec.gov/files/form8-k.pdf) defines those categories. The point deductions are application rules. They have no established predictive size. A category alone cannot determine whether guidance improved, the magnitude of a transaction or the exact periods affected by an accounting warning.

Across 1,188 issuer windows, 785 contained at least one disclosure and there were 1,250 filings. There were 568 ranked comparisons. In 18 windows the disclosure check was unavailable. The other 1,170 had zero deductions. **This sample cannot measure the predictive effect of a deduction.** Four separately selected filings tested the actual rules against the originals.

| Issuer and original filing | What the filing says | Verified effect on recent developments |
| --- | --- | --- |
| [NewtekOne, 18/11/2026](https://www.sec.gov/Archives/edgar/data/1587987/000162828026074823/newt-20261117.htm) | The company sold another $5 million of 8.125% senior notes on 17/11/2026. | Items 2.03 and 8.01 give context. Zero deduction. |
| [ESS Tech, 13/11/2026](https://www.sec.gov/Archives/edgar/data/1819438/000181943826000091/wk-20261113.htm) | The company ceased operations and filed under Chapter 7. Some obligations could accelerate. | Items 1.03 and 2.04 are both visible. Only 15 points are deducted on 12/12/2026, the last inclusive day. No standalone rank. |
| [Spirit Airlines, 29/11/2024](https://www.sec.gov/Archives/edgar/data/1498710/000095010324016957/dp221360_8k.htm) | The bankruptcy triggered default and accelerated specified obligations. | Item 2.04 deducts 10 points on 18/12/2024. The preceding bankruptcy filing fell outside that window. |
| [OZ Vision, 16/11/2026](https://www.sec.gov/Archives/edgar/data/1751707/000149315226051950/form8-k.htm) | The board warned against relying on prior financial statements. The [second amendment](https://www.sec.gov/Archives/edgar/data/1751707/000149315226053295/form8-ka.htm) includes the auditor's response. | One 5-point deduction for 4.02 on 12/12/2026. The amendments of 18/11 and 19/11 add no further deduction. |

For [NewtekOne's quarter ending 30/09/2026](https://www.sec.gov/Archives/edgar/data/1587987/000162828026071589/newt-20260930.htm), bank revenue is net interest income plus noninterest income. It fell from $74.937 million to $71.785 million, or 4.21%. Net income fell from $17.901 million to $10.704 million. Dividing each by the same quarter's bank revenue gives a margin change of −8.98 percentage points. With automatic peers the signed-in app showed 15.8/100, seventh of seven on 12/12/2026. A different peer set can change that ranking.

## Method and limits

- The annual replay used a convenience sample of 132 issuers and each 30 June as the cutoff. It selected up to three same-industry candidates within predefined groups by closest fiscal end, then ticker. It required at least two qualifying peers and all 45 weight units. The code used a 450-day deadline, equivalent to 15 model months through the API. It did not optimize weights or thresholds.
- The replay used public SEC Company Facts and Submissions retrieved on 12/12/2026. It restricted filings to those available at each cutoff. Current issuer membership, industry classification, revisions and incomplete archived evidence create selection and survivorship risks. First observed annual filings can follow earlier announcements. Across both periods there are 29 distinct issuers with grades. Repeated issuers, peers and years are dependent.
- Quarterly checks used 31/05, 31/08 and 30/11 of 2024–2026, up to six same-industry peers in ticker order and 30 calendar dates ending at each cutoff. Support depends on US filings. General press, social media, guidance extraction and the text of amendments are outside the automatic comparison.
- Independent review reconstructed the 110 scores and grades from hashed SEC data and checked all 1,188 recent windows. The controlled grid combines seven revenue levels, seven margins and eight news conditions. Another 645 independent checks covered disclosures, annual calculations, peer selection and validation. Passing these tests establishes implementation consistency only.

## Priorities for further evidence

1. Audit missing debt and capital spending against issuer notes and additional standardized tags. Reconcile lease inclusion and current maturities before broadening coverage. Measure changes on a separately frozen sample.
2. Collect prospective results from the current model and compare with both simple baselines by industry and year. Keep the established validation rule and display sample size. Do not tune it against this sample.
3. Test the news rules on a wider set of dated adverse events and matched peers. Check subsequent restatements against affected periods. Severe warnings can remain relevant beyond 30 days. Read the underlying filing before relying on affected figures.

## Reproduction

Run `./.venv/bin/python -m pytest tests/test_outlook_simulations.py tests/test_outlook_evidence_v6.py tests/test_outlook_validation.py` in the repository. The CSV files include dates in day/month/year order and percentage-point spreads before classification. Blank synthetic results represent unverifiable disclosures.

The local evidence directory `.runtime/company-outlook-review-20261212/` holds the frozen inputs, hashes, complete attempts and verification scripts. With those files present, run the following from the repository root. These commands read the saved public responses and use temporary application data.

```bash
review=.runtime/company-outlook-review-20261212
./.venv/bin/python "$review/simulate.py"
./.venv/bin/python "$review/replay.py"
./.venv/bin/python "$review/replay.py" --early
./.venv/bin/python "$review/qa/annual.py"
./.venv/bin/python "$review/qa/quarter.py"
./.venv/bin/python "$review/news.py"
./.venv/bin/python "$review/summary.py"
```
