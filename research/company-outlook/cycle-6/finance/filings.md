# How much of the debt gap can a different disclosure resolve?

12/12/2026 · Independent filing audit · Earlier cycle 5 attempts only · Amounts in USD millions

**Review the debt note before accepting a second set of tags.** There is material evidence to investigate. In the [previous final sample](../../cycle-5/finance/coverage.csv), 2,345 otherwise complete annual records lacked the debt measure. In 154 of those records a broader definition reconciled exactly across three disclosures. If every one proved comparable, at most **116 more forecasts** could have cleared the original completeness, industry and timing screens. Fifty-five were missing debt themselves and 61 needed another eligible peer. This is a conditional count. We added zero forecasts or grades.

## Available evidence and mechanical eligibility

Using the original accession, filing date, US GAAP, USD, balance date and annual cash-flow period, I checked all 2,345 cases plus 369 otherwise complete records missing only free cash flow. The same extraction covers the earlier years. The SEC’s [Company Facts coverage](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) is limited to standard concepts covering the whole filer. Filings can use concepts outside the live parser’s supported set. [Raw additional amounts](tags.csv) · [Concept names and eligibility calculation](gaps.py) · [All counts](tag-counts.csv)

| Additional debt disclosure, 2020–25 origins | Records | Distinct issuers | Potential new forecasts, assessed separately |
| --- | ---: | ---: | ---: |
| Lease-inclusive total agrees with both components combined | 154 | 53 | 116 |
| Total conflicts with components | 54 | 16 | 46 |
| Total without a complete pair | 40 | 16 | 38 |
| Pair without a total | 198 | 75 | 176 |
| Current and noncurrent from different families | 40 | 12 | 41 |
| Remaining debt gaps | 1,859 | 734 | 1,881 |

Only the last column relaxes a single gap category in isolation to count how many groups could exist with at least two peers within 120 days. No numerical value is imputed. These counts cannot be summed. Peers may need resolution in more than one category, and a target may qualify under more than one scenario. The 154 records use `LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities` equal to `LongTermDebtAndCapitalLeaseObligationsCurrent` plus `LongTermDebtAndCapitalLeaseObligations`. Each amount must be unique and nonnegative. Exact agreement does not prove the right scope.

I read the [ten original filings](filings.csv), checked the two sales figures and compared alternative definitions on the same denominator. These cases were purposefully selected for size, available peers and conflicting definitions. The findings have no statistical sampling interpretation. [Calculations](definitions.csv) · [Reconciliation script](prior.py) · [Source receipts](sources.csv)

## A third firm could let two others qualify

At the 30/06/2025 cutoff, [IBM’s incorporated financial statements](https://www.sec.gov/Archives/edgar/data/51143/000005114325000015/ibm-20241231_d2.htm) reported 62,753 in sales, after 61,860. The original parser had 49,884 of noncurrent debt. The debt note gives 5,059 current maturities, so 54,943 includes finance leases. The 5,089 short-term balance includes another 30. Principal due the following year was 5,047. Neither substitute gives the correct carrying amount. IBM also invested 637 in software in addition to 1,048 in plant and equipment. Deducting both from 13,445 operating cash would reduce its measured free cash flow margin from 19.76% to 18.74%.

The two complete computer-sector peers each lacked a second peer. If all three had comparable definitions they could support three forecasts. The original filings document why that condition matters.

- [HP](https://www.sec.gov/Archives/edgar/data/47217/000004721724000080/hpq-20241031.htm) reported sales of 53,559 after 53,718. Its direct debt figure of 9,748 describes face maturities. The current portion of 1,358 plus 8,263 long term gives 9,621. The difference of 127 equals issuance costs of 47, discounts of 11, a hedge adjustment of 21 and separate short-term notes and other items of 48. The cash statement reports a **net** plant and equipment outlay of 592.
- [Hewlett Packard Enterprise](https://www.sec.gov/Archives/edgar/data/1645590/000164559024000139/hpe-20241031.htm) reported sales of 30,127 after 29,135. Its 17,660 face maturities exceed 3,969 current plus 13,504 long term by 187, reconciling to adjustments of 58, 53 and 76. Its 2,367 investment includes software. The company documents separation from HP as of 01/11/2015. Historical affiliation alone does not prove duplicate 2024 operations.

## Four distinct debt treatments

- [Cummins](https://www.sec.gov/Archives/edgar/data/26172/000002617225000007/cmi-20241231.htm) shows 660 current maturities plus 4,784 long term, or 5,444 including 125 of finance leases. Total debt of 7,059 also includes 356 loans payable and 1,259 commercial paper. Matching differently named concepts requires checking this reconciliation.
- [PayPal](https://www.sec.gov/Archives/edgar/data/1633917/000163391725000019/pypl-20241231.htm) reports 10,574 principal less 78 net discounts and issuance costs and less 1,191 current. This leaves 9,305, plus 574 drawn under the Paidy facility, or 9,879 noncurrent. Adding back the current portion once gives 11,070. A maturity amount happens to coincide with the current balance here.
- [Baker Hughes](https://www.sec.gov/Archives/edgar/data/1701605/000170160525000035/bkr-20241231.htm) reports 5,970 noncurrent and 53 in a combined short-term and current line. A maturity schedule also shows 53. The debt note describes it as other debt and does not establish the split. Keep this long-term total unavailable.
- [Tenet Healthcare](https://www.sec.gov/Archives/edgar/data/70318/000007031825000009/thc-20241231.htm) shows 13,267 in contractual maturities including finance leases. Issue costs and discounts of 94 reconcile that figure to 13,173, or 92 current and 13,081 noncurrent. Using the face figure would move debt relative to sales from 63.75% to 64.20%.

## Why one more cash outlay tag is unsafe

**The same concept can reverse the sign of free cash flow.** Among 369 final records missing only free cash flow, I found 30 with operating cash and `PaymentsToAcquireOtherProductiveAssets`. Five also had `PaymentsToAcquireMachineryAndEquipment`, all from one issuer. Nineteen had only the machinery concept of the two alternatives. [Additional concepts](machinery.csv) · [Counts](additional-outlays.csv) · [Script](outlays.py)

- [Knight-Swift](https://www.sec.gov/Archives/edgar/data/1492691/000149269125000013/knx-20241231.htm) reports in thousands. In millions, operating cash of 799.063 less 819.150 of property and equipment purchases gives **−20.087**, or −0.27% of sales. The first concept covers just 0.438 spent on assets held for sale. Taking that alone would give **+798.625**, or +10.78%. The machinery tag carries the actual purchases line. The company adds 253.923 disposal proceeds to get 233.836 on its own definition. This case had only one eligible peer even if the outlay were resolved.
- [Novelis](https://www.sec.gov/Archives/edgar/data/1304280/000130428025000023/nvl-20250331.htm) uses the first concept for its full 1,689 capital spending. Against 951 operating cash this gives **−738** or −4.30% of sales. Its reported debt of 5,790 excludes the 15 of finance lease obligations and other debt included in the 5,805 current-plus-noncurrent calculation.
- [BorgWarner](https://www.sec.gov/Archives/edgar/data/908255/000090825525000007/bwa-20241231.htm) has continuing operating cash of 1,382 and a discontinued outflow of 30. Subtracting 671 of capital spending gives 711 on continuing operations, or 681 including the discontinued outflow. Ensure the chosen sales, earnings and cash-flow scopes agree before accepting either. Ninety-five final records had separate continuing and discontinued operating flows and supported capital spending.

The [SEC staff’s question 102.07](https://www.sec.gov/rules-regulations/staff-guidance/corporation-finance-interpretations/non-gaap-financial-measures) addresses the differing definitions and remaining obligations. Compare actual cash spending, current maturities and financing terms before changing the model. Investigate all peers at the same time. None of these examples authorizes filling missing evidence or revising an earlier case.
