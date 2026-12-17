# Do the pending forecasts use comparable capital spending?

12/12/2026 · Annual forecasts were already recorded · All amounts in USD millions

**Use the consolidated cash-flow statement to check the amount.** Either of two standard tags can represent something different. Across the 95 original and 50 separately screened companies, I found four annual baselines with both tags present but different. I checked each 31/12/2025 10-K, including comparative sales, operating cash, spending and debt. [Filing readings](forward-inputs.csv) · [Original documents and retrieval hashes](forward-sources.csv) · [All affected predictions](forward-sensitivity.csv)

| Panel and original filing | Operating cash | Capital spending in v6 | Other tag | On the cash-flow statement |
|---|---:|---:|---:|---:|
| 95 · [Martin Marietta, 19/02/2026](https://www.sec.gov/Archives/edgar/data/916076/000119312526059193/mlm-20251231.htm) | 1,785 | 807 | 150 | 807 |
| 95 · [NewMarket, 12/02/2026](https://www.sec.gov/Archives/edgar/data/1282637/000128263726000005/neu-20251231.htm) | 568.967 | 77.637 | 131.433 | 77.637 |
| 95 · [WEX, 13/02/2026](https://www.sec.gov/Archives/edgar/data/1309108/000130910826000010/wex-20251231.htm) | 454.3 | 140.6 | 58.6 | 140.6 |
| 50 · [Douglas Dynamics, 24/02/2026](https://www.sec.gov/Archives/edgar/data/1287213/000143774926005316/plow20251231_10k.htm) | 74.690 | 10.828 | 11.133 | 11.133 |

- For Martin Marietta, the 150 represents capital expenditures that were already contractual commitments at the previous year end. The 807 includes 89 for discontinued activities. Combining total operating cash and this outlay with sales from continuing operations raises a separate comparability concern.
- For NewMarket, 131.433 is a segment-note total for additions to long-lived assets. The company reports 77.637 of cash capital expenditures. The difference cannot be treated as a cash outflow without further evidence.
- WEX reports 140.6 for equipment, property and capitalized software. The 58.6 was an advance for a portfolio acquisition. Replacing 140.6 with 58.6 raises the proxy for free cash flow from 313.7 to 395.7. Dividing by 2,660.8 of revenue raises the margin by 3.08 points. WEX goes from 2.49 points below peers to 0.59 above. Its original negative cash-filtered call and peer ExlService’s positive call would both turn neutral under that erroneous substitution.
- For Douglas Dynamics, 10.828 is the sum of 6.861 and 3.967 in the segment note. Its cash-flow statement and management’s reconciliation use 11.133. Reported free cash flow is 74.690 − 11.133 = 63.557. Using the segment total gives 63.862. The 0.305 difference reduces the score from 49.8 to 49.6 when using the cash statement. The v6 direction remains neutral and the cash-filtered direction remains positive. The filing does not establish why the two totals differ.

For these four, v6 uses `PaymentsToAcquirePropertyPlantAndEquipment`. The other tag is `PaymentsToAcquireProductiveAssets`. Both match the same annual dates. The first panel has 12 forecasts involving at least one flagged issuer, the second has 3. Substituting only the amounts supported by the cash-flow statement changes one score and **no directions** across both panels. The [calculation](forward.py) keeps peers, sales and every other input fixed. The alternative tag scenario checks sensitivity only. Neither scenario changes the original ledgers.

The other inputs also need context. Martin Marietta’s debt total includes 30 current plus 5,293 long term. NewMarket reports 883.391 as long term. WEX carries 3,532.0 plus 54.7 current. Douglas Dynamics reports a 144.018 term loan after discount. Subtracting 7.416 current and 1.440 deferred financing costs gives 135.162 on the noncurrent line. The separate 5 revolving balance is outside the v6 term-loan amount.

## What remains open

The [recording check](recording.py) independently recalculates the original scores, peer-relative repetition, free cash flow gaps and new directions from each ledger’s own inputs. It preserves the [previously documented](../../cycle-4/finance/filings.md) sales limitation in the first group. The second still requires sales support in the two fiscal years.

| FY2026 ledger | Positive | Neutral | Negative | Changed vs repetition | Changed vs v6 | Results pending |
|---|---:|---:|---:|---:|---:|---:|
| [Original 95](../shadow-original.csv) | 14 | 63 | 18 | 19 | 35 | 95 |
| [Separate 50](../shadow-screened.csv) | 12 | 28 | 10 | 10 | 21 | 50 |

The new rule was [recorded](../shadow.utc) on 12/12/2026 at 20:36:03 UTC. None of these 145 research comparisons has a verified result. Keep the panels separate through 06/03/2028. Do not overwrite the original evidence or count a sensitivity analysis as a new forecast.
