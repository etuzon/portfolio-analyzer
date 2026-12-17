# Does an earlier drop mean the worst is over?

**No. Keep the original warning.** Of 163 Pressure alerts where the comparison year later proved to have lost more than half a margin point against the September trailing year, another 73 deteriorated again. They included 19 serious transitions. A rule that erased this whole group would lose those 19 and leave just 32 of 53 serious US cases detected. This is a falsification using future information. It is impossible to use that completed year as a December input. Nothing was erased.

[Scope](scope.md) · [Interactive table](timing.html) · [Diodes case](diodes.md) · [Playtika case](playtika.md) · [Decision records](timing.csv) · [All 53 serious cases](serious.csv) · [Reminder additions](reminder.csv) · [Grouped results](panels.csv) · [Investment sensitivity](returns.csv)

## Timing and missing evidence

The initial decision is 12 December of Y. The comparison is the original year Y+1 operating margin versus Y, both subsequently observed. A loss greater than 0.5 percentage points is an event. A serious event additionally crosses from positive to negative operating income. We reused the exposed US evidence from 2020–2024 solely for diagnosis.

| Comparison-year margin vs September trailing | True warning | False alarm | Missed | Correct quiet | Serious detected / present |
|---|---:|---:|---:|---:|---:|
| Fell by more than 0.5 points | 73 | 90 | 11 | 8 | 19 / 20 |
| Other reconciled cases | 91 | 150 | 26 | 46 | 21 / 22 |
| Could not reconcile | 51 | 92 | 10 | 17 | 11 / 11 |
| All graded decisions | 215 | 332 | 47 | 71 | 51 / 53 |

The 163 alerts were 130 issuers in 45 linked groups. The 73 repeat declines spanned 65 issuers. Their group of 163 had a median wait of 77 days to the annual filing and a range of 56–113 days. Earnings releases can precede filings. This delay is neither a lead-time gain nor an estimate of the first public sign. Of 781 US attempts, 665 had paired grades. Of 618 total Pressure reviews, 547 were graded. The 71 ungraded alerts also required attention.

The 495 valid reconstructions require matching filings, positive sales, consistent revenue concepts and no unresolved changes to the overlapping periods. Of the 170 others, 50 had different revenue concepts, 41 September recasts, 34 comparison-year recasts, 21 earlier annual recasts, 19 missing amounts and five missing reports. Their 11 serious detections stay in the full count. Among 240 reconciled false alarms, only 36 ended more than half a point below trailing profitability. In 33 of those 36, year Y had already breached that barrier. That helps explain a subset. It cannot explain the other 204 or validate an early clearance.

## Test the contrary evidence

| Decision year | Affected warnings | Declined again | Serious |
|---|---:|---:|---:|
| 2020 | 25 | 9 | 2 |
| 2021 | 26 | 13 | 3 |
| 2022 | 42 | 15 | 4 |
| 2023 | 40 | 21 | 8 |
| 2024 | 30 | 15 | 2 |

Count only the earliest graded decision per issuer, selected before checking bridge availability. Of 317 issuers, 219 had a usable first bridge. In the affected warning group, 32 of 74 declined again, including nine serious cases. Alternatively, keeping the first usable bridge per issuer gives 41 of 91, including 11 serious. Selecting the first graded row per linked group, breaking same-year ties by ascending CIK, leaves just 15 affected alerts and eight further declines, four serious. The small group count and overlapping windows limit precision.

Four of the 163 were incremental Pressure alerts beyond Combined. IPG Photonics and Panhandle Eastern were false alarms. Computer Programs and Systems and Playtika went from operating profit to loss. The other 159 were already warned by Combined. The timing observation cannot be attributed to the reminder alone.

## What changed in the accounts

Compute trailing sales and operating income separately as prior FY plus current nine months less the comparable prior nine months. Let T denote their ratio. Let A and B denote the previous and new Q4 sales, u and v the respective operating margins and R the new annual sales. Then the change from T to year Y in points equals

```
100 × (B − A) × (u − T) / R   +   100 × B × (v − u) / R
```

The identity reconciles exactly on 495 rows. The second component was negative in 161 of the 163 affected alerts. That can reflect plant utilization, a charge, a disposal gain leaving the calculation or accounting adjustments. Neither component isolates physical output or unit economics. [Diodes](diodes.md) shows how a gain leaving the calculation in one period and underused factories in another produced similar headline declines. Neither interpretation alone is a reason to remove a warning.

## Investment consequences

Use the original security and SPY windows from the next regular open after the December decision to the last trading close of the next calendar year. Each is an independent USD 1 observation, before tax. Distributions and splits enter the price adjustment once. Zero nominal cash and passive SPY are alternatives. Trading costs apply to stock and index at each side. The subgroups use future results and cannot be purchased as portfolios.

| Later accounting outcome | Original priced / alerts | Mean stock | Mean SPY | Median stock | Stock beat SPY |
|---|---:|---:|---:|---:|---:|
| Another decline | 62 / 73 | −9.49% | +14.46% | −18.47% | 14 |
| No further defined decline | 76 / 90 | +11.91% | +16.10% | +1.28% | 26 |
| All affected | 138 / 163 | +2.29% | +15.36% | −7.36% | 40 |

At ten basis points per side, moving every one of these 138 observations to zero-return cash would have avoided $21.79 across 83 losses and missed $24.96 across 55 gains. Among the 76 priced false alarms, 37 shares still lost money. Among 62 true alerts, 16 made money. The mean of 15 priced serious detections was −1.83%, against a median of −25.97%. One +242.21% observation materially affected the mean. Keep it.

The stock minus SPY mean was −13.07 points. Resampling 37 linked groups and five decision years independently with replacement, multiplying their counts over 5,000 draws with seed 2212, gives a descriptive 95% range of −27.91 to +3.00 points. The sign is uncertain. At 50 bp per side the stock and passive means were +1.48% and +14.44%. No prices were restored in this subset. The 25 missing windows would need an average +72.14 points versus SPY to offset the observed gap, or −12.66 points versus cash to reverse the stock advantage. Missing cases need not resemble priced ones.

## Independent checks

A separate financial analyst independently reproduced the cell counts, timing, shareholder returns and first-issuer sensitivities directly from the two exposed inputs. Independent QA checked all 665 joins, 495 reconstructions and 216 panel rows, and verified the Diodes case against its cited disclosures. QA also reproduced every return comparison and the 5,000-draw uncertainty calculation. In the serious subgroup, 12 draws had no matched observation and 4,988 contributed. The stock calculations rely on the preserved Cycle 22 price records. No new price feed or independent evaluation panel was introduced.

## Reproduction

From the repository root use the existing environment. Source fingerprints cover the original diagnostic scope and two input tables. All arithmetic is descriptive. No issue, grade, forecast or production file is updated.

```sh
./.venv/bin/python -B research/company-outlook/cycle-22/loop/results/cycle-23/timing.py
./.venv/bin/python -B research/company-outlook/cycle-22/loop/results/cycle-23/returns.py
```
