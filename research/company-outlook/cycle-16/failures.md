# What was knowable when the forecast failed?

[All case calculations](explanations.csv) · [Error counts](errors.csv) · [Component attribution](attribution.csv) · [Original documents and retrieval hashes](originals.csv) · [Financial challenge](finance/review.md)

**The larger forecasting problem is often sales, including the peer sales forecast.** Among v7's 245 misses in the next full year, the sales growth band alone was wrong 131 times, net margin alone 71 times, and both 43 times. This ordering changes in the partly reported year, where the corresponding counts were 50, 70 and two. A single “good company” judgment cannot resolve these different errors.

## Diagnostic for each row

[The case file](explanations.csv) carries the origin, frozen v6 points and seven raw components in their original order (sales growth, profit growth, net margin, free cash flow margin, debt, liquidity, margin change), Q3, nine months, alternative hits, dated warning flags, unsupported indicators, projected and actual issuer and peer figures, and source links. All gaps are target less the median of the original peers. Growth and margins are percentages. Gap error in points equals the company's forecast error minus its peer median forecast error. Correctness requires the original **joint class**. For a mixed result the two component errors can cancel at the class level.

In each failed v7 call we replaced **only** the target's forecast with its actual numbers, then reset and replaced **only** the peers' forecasts. The four columns below separate errors corrected exclusively by the first substitution, exclusively by the second, by either alone, or by neither alone. They partition wrong predictions. This counterfactual uses future figures only after grading to locate mistakes. It is impossible to trade on this information at the earlier date. Identifying an earlier method that happened to be right also does not tell us when to choose it.

| Target | Wrong v7 | Only target helped | Only peers helped | Either helped | Neither helped | Mixed hits with at least one wrong band | Both bands wrong among mixed hits |
|---|---:|---:|---:|---:|---:|---:|---:|
| Next Q1 | 302 | 122 | 86 | 23 | 71 | 77/209 | 40 |
| Current year | 122 | 58 | 44 | 10 | 10 | 58/288 | 8 |
| Next full year | 245 | 101 | 62 | 22 | 60 | 52/125 | 29 |
| Second full year | 169 | 75 | 40 | 21 | 33 | 33/76 | 20 |

On the actual annual question, v6 made 390 errors. Nine months would have been right on 314, but wrong on 47 calls where v6 was right. The annual score uses a previous year and gives points for more than the two variables that determine the outcome. Having nine months of target-year results confers a substantial information advantage. It does not demonstrate a better annual model as of the earlier filing. The [error ledger](ledger.csv) includes attempts without outcomes. Among 500 graded next full years 77 were missed by **every** displayed method. These cases require new information or a different method. Even an impossible selector that knew which of the seven would be right could match at most 423 of 500 (84.6%).

## Selected cases from original statements

These seven narratives were selected after scoring to test explanations. They are examples of mechanisms. Dollar figures are USD millions unless noted. All dates below are December decision dates. An observation's publication date and accession are in [inputs](inputs.csv) and [outcomes](later.csv). Every example below had prior sales confirmation for every member. That check alone cannot establish economic comparability.

### Etsy · 12/12/2021 → FY2022

**Failure.** V6 was positive at 90.0. Its previous year received all 22 growth points. V7 extrapolated trailing revenue growth of 61.75% and net margin of 21.55%, both well above peers. Q3 was already mixed, with just a 0.61 point growth lead. No displayed simple method warned of an outright relative decline.

**Available then.** In the [04/11/2021 filing](https://www.sec.gov/Archives/edgar/data/1370637/000137063721000070/etsy-20210930.htm), Q3 gross merchandise sales from new buyers fell 8%, even as existing buyers' rose 23%. The company discussed reopening and tougher comparisons. Reported Q3 revenue rose 17.93%. The acquisition note's illustrative combined growth was 12.53%. Depop and Elo7 changed the perimeter despite the absence of a warning from the narrow transaction item test. Compare the underlying demand cohorts and the acquired economics before rolling pandemic growth forward. The disclosure challenged the upside call. Deep impairment and peer results were uncertain.

**Later evidence.** [FY2022](https://www.sec.gov/Archives/edgar/data/1370637/000137063723000017/etsy-20221231.htm) sales grew 10.18%, below a 22.36% median for CoStar, Ritchie Bros and EXL. Net margin was −27.06%. Even reversing the entire 1,045.022 goodwill charge at fixed taxes gives (−694.288 + 1,045.022) / 2,566.111 = 13.67%, below peers' 16.93%. The call would still be wrong. Different business models in the same SIC class further limit the investment interpretation.

### First Solar · 12/12/2022 → FY2023

**Failure.** V6 at 19.6, Q3, nine months and v7 all expected underperformance. V7 projected shrinking sales and a 3.75% margin. [28/10/2022 filing](https://www.sec.gov/Archives/edgar/data/1274494/000127449422000040/fslr-20220930.htm) disclosed expected qualification for Section 45X production credits on eligible US output. Contracts for 50.0 GW and 14 billion dollars extended through 2027. A tax-and-capacity scenario was warranted. Neither the exact credit amount nor a straight-line revenue conversion could be inferred. The policy exposure also differed from Diodes, IPG Photonics and Enphase, the frozen competitors by industry code.

[The 2023 report](https://www.sec.gov/Archives/edgar/data/1274494/000127449424000004/fslr-20231231.htm) showed sales up 26.70% while median peer growth was −9.94%. The credit lowered cost of sales by 659.7. Holding taxes and other amounts fixed, margin would be (830.777 − 659.7) / 3,318.602 = 5.16%, compared with 25.03% reported and peers at 17.00%. Without that benefit the sensitivity is mixed, not the original negative call. Freight, volumes and peers also changed. Do not subtract tax or transfer effects twice.

### Helix Energy Solutions · 12/12/2021 → FY2022

**The simple alternative worked.** V6 at 87.8 and v7 were positive. V7 actually projected a 10.54% sales contraction and a −4.72% net margin. It thought peers would be worse still. Both Q3 and nine months were negative. [22/10/2021 filing](https://www.sec.gov/Archives/edgar/data/866829/000086682921000022/hlx-20210930x10q.htm) identified lower rates and utilization in the Gulf of Mexico and Brazil, after long contracts for Q5000 and Siem Helix 1 ended. Higher use elsewhere was an offset. Demand and operating-margin warnings were already visible. Check replacement day rates, vessel idle time and competitors' contract repricing before assuming a recovery.

[FY2022](https://www.sec.gov/Archives/edgar/data/866829/000086682923000010/hlx-20221231x10k.htm) revenue rose 29.40%, helped by the new Shallow Water Abandonment segment. Peer growth reached 46.33%. Margin was −10.05% against +2.48%. Replacing only issuer numbers in v7 gives mixed. Replacing only peer forecasts gives the correct negative. A stronger target forecast alone could not rescue this relative call.

### Retractable Technologies · 12/12/2022 → FY2024

**A long-term estimate preserved an expired demand surge.** V6 scored 86.7 and v7 projected 28.34% sales growth and 25.50% net margin. [14/11/2022 filing](https://www.sec.gov/Archives/edgar/data/946563/000155837022017736/tmb-20220930x10q.htm) already disclosed a 73% domestic revenue decline in Q3, the absence of recent US government orders, reduced production, additional capacity and high finished goods. International sales partly offset the fall. The correct challenge was to remove special orders from the base, trace replacement demand and estimate utilization after expansion. The exact size and duration of customer overstock were unknown.

[FY2024 sales](https://www.sec.gov/Archives/edgar/data/946563/000155837025003976/tmb-20241231x10k.htm) fell to 33.050 from 43.597. Management reported customers still had syringes from vaccination campaigns. Sales growth and margin lagged peers by 42.58 and 14.64 points. Both Q3 and nine months would have prevented an extreme reversal by remaining mixed.

### Asure Software · 12/12/2023 → Q1 2024

**V6 was right.** A score of 32.9 reflected zero profit-growth, margin and margin-change points. The v7 seasonal shift turned a mixed Q3 into a positive, even though the Q3 margin gap was −15.30 points. The [13/11/2023 filing](https://www.sec.gov/Archives/edgar/data/884144/000088414423000054/asur-20230930.htm) attributed most of the 3.557 rise in services, hardware and other sales to nonrecurring employee retention tax credit work. The IRS had paused processing new claims. Isolate expiring work and stress collections. The entire line was not temporary revenue.

[Q1 2024](https://www.sec.gov/Archives/edgar/data/884144/000088414424000039/asur-20240331.htm) recurring revenue gained 2.317 while that other line fell 3.729, explaining the 1.412 consolidated drop. The forecast sales-growth lead of 19.63 points became a 23.20 point deficit. No assumption about the future IRS timetable was needed to challenge the extrapolation.

### Westlake · 12/12/2023 → Q1 2024

**V7 caught deterioration.** V6 was mixed at 64.9. Q3 was mixed despite a −17.11 point sales-growth gap because the margin gap was +0.48. [02/11/2023 filing](https://www.sec.gov/Archives/edgar/data/1262823/000126282323000042/wlk-20230930.htm) attributed the sales decline to a 20% price effect and 1% volume effect. Cheaper feedstock could cushion pressure. V7 projected relative weakness on both dimensions. [Q1 2024](https://www.sec.gov/Archives/edgar/data/1262823/000126282324000025/wlk-20240331.htm) pricing fell 19% as volume recovered 8%. Sales growth and margin lagged by 10.49 and 2.19 points. V7 got direction right but exaggerated the margin shortfall by 8.53 points. A price move in a cyclical commodity does not by itself establish a lasting loss of competitive power.

### Enphase · 12/12/2024 → Q1 2025

**The opposing case.** [22/10/2024 filing](https://www.sec.gov/Archives/edgar/data/1463101/000146310124000141/enph-20240930.htm) disclosed weaker installations under higher rates and changed California policy. It also reported channel corrections and a 36% increase in battery MWh shipped over nine months. Compare product lines, distributor stock and the unusually weak comparison base. V7's negative was more extreme than the mixed Q3 and v6 controls. Multiple warning flags could have amplified a wrong call.

[Q1 2025](https://www.sec.gov/Archives/edgar/data/1463101/000146310125000056/enph-20250331.htm) revenue increased 35.22%, with 170.1 MWh of batteries shipped against 75.5 MWh. US shipments included 54.3 under a December agreement. Its exact timing and disclosure by 12/12/2024 have not been established here. Exclude it from the historical decision. The prior inventory correction was a risk to straight-line extrapolation, not a known positive outcome.
