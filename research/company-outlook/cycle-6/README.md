# Company Outlook · Cycle 6

12/12/2026 · F-011 · Local research · [Explore the annual results in English or Hebrew](report/index.html) · [Reproduce the study](reproduction.md)

**Keep v6 and the current validation thresholds.** Checking the change in net margin before repeating last year’s direction corrected one forecast and lost four in the final sample. It matched **17 of 38** outcomes. Both repeating last year and always predicting neutral matched 20. Although v6 matched only 14, the measured advantage over v6 was too uncertain to support switching.

**The most promising lead was a more recent quarterly filing.** On a different question, the first quarter’s direction matched 72 of 125 third-quarter results, versus 55 for the previous September. The advantage reversed in 2025. It also shrank substantially when we removed the already reported first quarter from earlier annual results. A new test should preserve this distinction between the full year and the months still to come.

| Evidence | Early | Final | What the evidence supports |
| --- | ---: | ---: | --- |
| [Primary annual results](annual-review.csv) | 72 | 38 | No previously tested outcome filing used in the comparison |
| [Additional annual targets](additional-review.csv) | 110 | 94 | At least one peer’s outcome filing had already been used |
| [Third-quarter directions](interim/README.md) | 165 | 125 | Same historical annual groups, different filings and horizon |
| [Paired sales forecasts](events/README.md) | 19 | 22 | Original guidance issued 01/07/2022–30/06/2026, compared with reported sales |

The study reached **314 new annual target results**, short of the aim of 500. Only 110 met the stricter requirement of entirely new outcome groups. The 290 third quarters and 41 comparable guidance cases answer separate questions. They do not close that annual shortfall. We did not pool accuracy across these sets. All historical outcomes are now known. All [4,410 controlled simulations](simulations.csv) passed, including 180 cases in which the rule changed a direction to neutral. These checks establish arithmetic behavior only.

## When should last year’s direction change?

At each forecast date we compared the company with up to three complete peers in the same four-digit industry, closest in sales. A positive outcome requires next year’s sales growth and net margin to beat the peer medians by more than 1 and 0.5 percentage points respectively. A negative outcome requires both to trail by more than those amounts. Other complete results are neutral. Missing results get no grade.

**Repetition** applies those conditions to the current year and predicts the same category next year. The new rule changes a positive prediction to neutral if the company’s margin change trails the median of the peers’ changes. It changes a negative prediction to neutral if its margin change leads. A leader can lose ground before losing the lead. One-time costs and unusually high starting margins can also trigger this rule. [Worked example](finance/diagnostic.md) · [Frozen protocol and decision limits](protocol.md)

| Method | Early hits | Final hits | Final accuracy | Balanced accuracy | Macro F1 | Reversals |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v6 | 42 / 72 | 14 / 38 | 36.84% | 38.33% | 36.95% | 1 |
| Repeat with margin check | 39 / 72 | 17 / 38 | 44.74% | 39.17% | 40.57% | 0 |
| Repeat prior year | 44 / 72 | 20 / 38 | 52.63% | **52.50%** | **52.50%** | 0 |
| Always neutral | 30 / 72 | 20 / 38 | 52.63% | 33.33% | 22.99% | 0 |

The two simple benchmarks tied for total hits. Repetition recognized nine of the 18 positive and negative results. Always neutral recognized none. Balanced accuracy gives the same weight to recall in each of the three classes. Macro F1 averages the three class-level F1 scores. A reversal means calling positive for a negative result or vice versa.

| Actual class | Cases | Correct, v6 / checked repetition | False positives, v6 / checked repetition | False negatives, v6 / checked repetition |
| --- | ---: | ---: | ---: | ---: |
| Positive | 8 | 4 / 3 | 6 / 2 | 4 / 5 |
| Neutral | 20 | 7 / 12 | 10 / 13 | 13 / 8 |
| Negative | 10 | 3 / 2 | 8 / 6 | 7 / 8 |

The check gained five neutral hits over v6 and lost two directional hits. Against repetition alone, only five forecasts changed. The four correct predictions lost included two positive and two negative calls. [All class errors](final-metrics.csv) · [Forecast changes](finance/diagnosis.csv)

**The one correction depended on the filing date.** [Pro-Dex’s original report](https://www.sec.gov/Archives/edgar/data/788920/000155335021000795/pdex_10k.htm) showed 2021 net income of USD 4.450 million. [Note 3 a year later](https://www.sec.gov/Archives/edgar/data/788920/000155335022000745/pdex_10k.htm) revised it to USD 5.821 million. Using the revision would have erased the only correction and moved v6 from 60 to 66, above the positive threshold of 65. We kept the original figure. [Tests of individual filing adjustments](finance/README.md#why-three-changes-in-one-group-matter)

## Why the gain over v6 is uncertain

| Accuracy difference in points | Estimate | By issuer, 95% | By industry, 95% | By year, 95% |
| --- | ---: | ---: | ---: | ---: |
| Margin check vs v6 | +7.89 | −5.56 to +20.51 | −10.81 to +21.05 | −27.78 to +21.43 |
| Margin check vs repetition | −7.89 | −17.50 to 0.00 | −18.92 to 0.00 | −16.67 to −2.38 |

Each interval resamples an entire issuer, industry or year at a time in 5,000 paired draws. There were only 21 issuers, six industries and four years. Linking forecasts whenever they shared any company left six groups and an interval of −8.33 to +21.62 points against v6. No year or industry reached the required 30 cases. The three-point minimum improvement over v6 alone cannot satisfy the decision criteria. [Comparisons](final-contrasts.csv) · [Shared peers](finance/shared-groups.csv) · [Decision](final-limits.csv)

- **Exposure to earlier filings.** No earlier graded company-year or previously tested outcome accession entered the primary results. Some filings served as baseline inputs at another date. In the 32 final cases with no such use in earlier cycles, the check matched 13 and v6 12. The issuer interval was −10.71 to +15.63 points. Removing even this study’s baseline exposures left 11 cases and a 3–3 tie. [Sensitivity](final-sensitivity.csv)
- **Different fiscal calendars.** All 38 final primary results arose from 31 December forecasts in 2021–24. Of these, 34 had year ends between April and August, largely absent from earlier samples. There were no fresh qualifying June groups in the final period. The June 2026 roster excludes many of these companies by design, so absence cannot establish delisting. [Coverage by window](coverage.csv) · [Attrition](attrition.csv)
- **Additional coverage.** Where a new target could qualify only with previously studied peers, we kept it in a separate comparison. Every one of the 204 graded groups reused a peer outcome. Among 94 final results, checked repetition and repetition both matched 44, v6 matched 43 and neutral 49. The gain over v6 was 1.06 points with an issuer interval of −8.60 to +10.53. [Additional forecasts](final-extra-predictions.csv) · [Paired results](final-extra-contrasts.csv)
- **Acquisitions before a forecast.** All three ungraded final primary calls involved Maxim. Its [26/08/2021 merger filing](https://www.sec.gov/Archives/edgar/data/743316/000119312521257603/d203144d8k.htm) shows it already belonged to Analog Devices before 31/12/2021. The mechanical roster uses original annual reports. It can retain businesses that have since changed ownership. A dated acquisition check would have removed all three from the forecast count and changed no grade. We preserved the original records. [Grades and exclusions](final-grades.csv) · [Bounds on unresolved cases](bounds.csv)

## What limits annual coverage?

The [original 7%](../README.md) meant 92 grades from 1,320 attempts. This study began with historical filing rosters, excluded already studied comparisons and imposed strict two-year sales and ownership screens. Its grade rate measures how few fresh groups remain under those rules. It cannot estimate a change in app coverage.

| Stage | Early | Final |
| --- | ---: | ---: |
| New target attempts | 30,322 | 16,128 |
| Supported sales in both years, after screening | 18,463 | 10,347 |
| All seven target measures | 1,770 | 961 |
| Enough new complete peers | 113 | 41 |
| Comparable results for every member | 72 | 38 |

The final sample had 2,313 otherwise complete targets missing earnings growth, 1,955 missing debt relative to sales and 306 missing free cash flow margin. Earlier losses can make percentage earnings growth undefined. A missing debt or capex tag cannot establish zero. After removing exact sales matches and before the two-year sales check, the final roster could support 152 candidate groups. Choosing the closest peers before checking whether all measures were present would have supported only three screened calls. None of these coverage changes is attributable to the margin rule. [Missing measures](missing.csv) · [Attempts](final-attempts.csv)

The [original filing review](finance/filings.md) quantified two risks.

- Of 2,345 otherwise complete debt gaps from cycle 5, **154** had a lease-inclusive total that exactly equaled the corresponding current plus noncurrent amounts. Verified comparability in every case could allow at most 116 more forecasts. We added zero. [IBM’s debt note](https://www.sec.gov/Archives/edgar/data/51143/000005114325000015/ibm-20241231_d2.htm) reconciles USD 49,884 million noncurrent and 5,059 million current to 54,943 million. Adding all short-term debt would overstate the measure by USD 30 million.
- At [Knight-Swift](https://www.sec.gov/Archives/edgar/data/1492691/000149269125000013/knx-20241231.htm), USD 799.063 million of operating cash less 819.150 million of purchases leaves **−20.087 million**. Using a different tag covering only 0.438 million of spending on assets held for sale would produce **+798.625 million**. Check the consolidated statement before substituting any tag.

## Other annual explanations

None of the final primary cases offered more than three complete peers. Ordering the same peers by margin could not test the effect of different membership. In 17 cases one peer was more than ten times the size of the other company by sales. [Financial review](finance/README.md)

The [secondary tests](final-paired.csv) were separate. Confirming v6 with sales, net margin, earnings growth, margin change, cash, leverage or liquidity matched 18, 15, 14, 12, 18, 14 and 17 of 38 respectively. The industry rule matched 18. Checking cash against repetition matched 22 in these 38 cases, but the same rule trailed v6 in [cycle 5](../cycle-5/README.md). Interest coverage was available for only eight and matched two, tying v6. Free cash flow relative to current debt matched seven of 24, also tying v6. A current balance is an imperfect measure of payments due. None of these diagnostics can replace the predeclared test.

When the US policy ceiling reached at least 4% the candidate matched 16 and v6 11 of 35. At lower rates the counts were one and three of just three. All final observations had US unemployment below 5%. In the early high-unemployment subset both matched 25 of 40. The [original releases](conditions.csv) were available at forecast time. Calendar, sector and fiscal timing make a causal conclusion unwarranted. [Subgroups](final-subgroups.csv)

## What to follow prospectively

**Quarterly sales.** Adjusting management’s midpoint for the last four errors reduced mean absolute percentage error from 3.02% to 1.20% on 22 comparable final calls at Amazon, eBay and Meta. All 22 grew and exceeded the midpoint. Independent review identified five early eBay ranges with unclear currency scope, affecting two final estimates. Excluding four previously used annual result filings left 18 wins out of 18. Requiring every input and lagged result also to be unexposed left just one case. A simpler common adjustment tested afterward reached 1.16%. There is little evidence that the company-specific correction would survive a downturn. [Guidance, revisions and news](events/README.md)

Check the [three new holiday-quarter estimates](events/forward/README.md) separately from the [three software estimates](../cycle-4/events/forward/README.md). All six are open. Each adjusted forecast exceeds management’s high end. Compare the first results through 31/03/2027 and original filings through 30/04/2027. The latest three were recorded after guidance, with 19 days left in the quarter.

**Annual forecasts.** The new filter changed 16 of the [original 95](shadow-original.csv) and seven of the [separate 50](shadow-screened.csv) relative to repetition. It disagreed with v6 on 26 and ten respectively. All 145 remain pending until results become available. Keep both ledgers and their original rules separate through 06/03/2028. [Follow-up steps](reproduction.md#when-results-arrive)

The study made no application or history changes. No schedule was started. A model switch requires credible new evidence and user approval. Live validation still requires 30 eligible prospective observations, at least 75% exact matches and a 95% Wilson lower bound of at least 75%. This study contributes zero. The comparisons concern reported finances and cannot establish expected stock returns.

[Independent QA](qa/README.md) · [Financial review](finance/README.md) · [Reproduction and test evidence](reproduction.md) · [Prior study](../cycle-5/README.md)
