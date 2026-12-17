# Independent financial review

12/12/2026 · F-011 cycle 3 · [Method](../protocol.md) · [Original filing audit](filing-audit.md)

**Keep v6 as the comparison model. Do not promote cash confirmation.** On the 414 final comparisons, requiring free cash flow (FCF) margin to agree with the direction added 14 hits against v6. Repeating last year’s relative sales growth and profit margin direction still did better by seven hits. No four-digit industry supplied the 30 cases needed to rule out a material regression. The largest had 29. A revenue measurement problem also makes the apparent advantage over v6 less secure.

## What the financial checks found

| Original paired results | Early | Final |
| --- | ---: | ---: |
| Attempts / forecasts / grades | 7,941 / 723 / 545 | 3,329 / 492 / 414 |
| Correct v6 / cash | 254 / 263 | 197 / 211 |
| Correct always neutral / persistence | 245 / 282 | 192 / 218 |
| Cash gain over v6 in percentage points | +1.65 | +3.38 |
| Paired 95% interval from resampling issuers | −1.74 to +5.12 | +0.23 to +6.77 |

The final gain clears the prespecified three-point test and its issuer lower bound clears zero on the **original** sample. Separate industry and year resampling yielded +0.28 to +6.53 points and +1.48 to +5.33. The four years share economic conditions and the same peers recur in multiple comparisons. Resampling one dimension at a time leaves these dependencies.

Cash changed 63 directional forecasts to neutral. It picked up 33 neutral hits while losing 10 positive and nine negative hits. The remaining 11 changes avoided an opposite-direction prediction but still missed. Balanced accuracy barely moved, from 48.92% to 48.94%. Macro F1 went from 47.68% to 49.50%. Opposite directions fell from 31 to 20. Persistence made only 17. [Final class counts](../final-metrics.csv)

**Coverage is separate from forecasting skill.** Choosing complete peers before comparing company size gave 492 final calls against 92 when checking the nearest companies first. Of 414 grades, 342 came from the extra groups, with 165 cash hits to 158 for v6. The other 72 had 46 to 39. Only 38 of 65 final calls on companies absent from the 2026 sample could be graded, compared with 376 of 427 still in it. Absence can reflect sampling or changes in status as well as delisting. Among 78 ungraded calls, 16 involved disagreements. Across all 492 the possible paired gain ranges from −0.41 to +6.10 points. No missing record has been assigned a grade. [Coverage](../coverage.csv)

## Did cash pick useful calls to change?

The [prespecified diagnostic](diagnostic.md) asks how many hits to expect if the same number of positives and negatives were made neutral at random within each year. The second calculation also preserves the count within each four-digit industry. Each comparison keeps the original mix of predicted classes under the cash rule.

| Sample and grouping | Expected hits from random changes | Actual cash hits | Difference in accuracy | Changes in groups allowing a choice |
| --- | ---: | ---: | ---: | ---: |
| Early, year and direction | 251.11 | 263 | +2.18 points | 95 / 95 |
| Early, also matching industry | 257.43 | 263 | +1.02 points | 38 / 95 |
| Final, year and direction | 195.11 | 211 | +3.84 points | 63 / 63 |
| Final, also matching industry | 203.67 | 211 | +1.77 points | 28 / 63 |

Cash beat the expected result of changing the same number at random. Matching industry narrows the difference. In 35 of 63 final changes the industry, year and original direction already determined that every eligible call in that group would be changed. These groups provide no evidence about the choice between companies. The calculation is descriptive and supplies no significance test. [Exact expected counts](selection.csv)

## Investment income used as sales

The v6 annual extractor can fall through to `InvestmentIncomeNet` when it finds none of its three standard sales tags. The [SEC facts service](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) had the needed figures under other concepts in these filings. This problem affects both the score and the economic result used to judge it.

| Original annual report | Revenue used by v6, USD millions | Sales or net operating revenue, USD millions |
| --- | ---: | ---: |
| [Johnson Outdoors, 30/09/2022](https://www.sec.gov/Archives/edgar/data/788329/000114036122045097/jout-20220930.htm) | 0.807 interest | 743.355 |
| [AMETEK, 31/12/2022](https://www.sec.gov/Archives/edgar/data/1037868/000103786823000012/ame-20221231.htm) | 1.000 interest and investment income | 6,150.530 |
| [Gencor, 30/09/2024](https://www.sec.gov/Archives/edgar/data/64472/000119312525150836/d877455d10k.htm) | 3.435 net interest and dividend income | 113.166 |
| [Community Health Systems, 31/12/2016](https://www.sec.gov/Archives/edgar/data/1108109/000119312517050460/d309772d10k.htm) | 7 investment income | 18,438 |

**Johnson Outdoors illustrates the effect.** The 30/06/2023 call used 0.807 versus 0.366 interest income as if they were sales, implying 120.49% growth. Net income of 44.491 divided by 0.807 produced 5,513% net margin. Its original 10-K shows a decline of 1.10% from 751.651 to 743.355 in sales and net margin of 5.99%. Operating cash of −62.144 less 31.690 capital spending gave −93.834 FCF. Relative to sales that is −12.62%, compared with −11,627.51% on the erroneous denominator. The company cited inventory and other working capital changes among the reasons for lower operating cash.

Holding Escalade, Clarus and Solo Brands fixed, replacing only the two revenue values in that accession would take v6 from **77.3 positive to 47.3 neutral**. Cash predicted neutral either way. [Johnson’s next report](https://www.sec.gov/Archives/edgar/data/788329/000114036123056923/jout-20230929.htm) gave sales of 663.844 and income of 19.534. Growth trailed the frozen peer median by 1.42 points while margin beat it by 6.49. The outcome was neutral. This apparent cash win disappears when both methods use sales. A changed comparison amount alone cannot establish an issuer restatement.

### How much the defect matters

I traced current and comparative revenue for every target and frozen peer at prediction and for every graded result. Across 16 distinct original filings, the selected amount came from investment income in both periods. The affected groups include **12 early and six final grades** through the three non-healthcare issuers, plus three ungraded early forecasts involving Community Health Systems. No other non-sales fallback appeared in these checks. [Concept counts](revenue-concepts.csv) · [Same-accession USD evidence](revenue-facts.csv) · [Affected groups](revenue-groups.csv)

The following sensitivities were run **after** discovering the defect. All frozen predictions, labels and eligibility decisions remain unchanged.

| Final sample | Cases | v6 hits | Cash hits | Persistence hits | Gain vs v6 | 95% issuer interval in points |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| As frozen | 414 | 197 | 211 | 218 | +3.38 | +0.23 to +6.77 |
| Omit each whole affected group | 408 | 193 | 206 | 215 | +3.19 | −0.24 to +6.51 |
| Omit every implicated industry and year combination | 382 | 178 | 189 | 200 | +2.88 | −0.53 to +6.33 |
| Use alternate sales, keep original groups | 414 | 198 | 211 | 219 | +3.14 | 0.00 to +6.52 |
| Omit affected groups and groups with conflicting sales amounts | 342 | 165 | 176 | 184 | +3.22 | −0.29 to +6.67 |

For the substitution I used `RevenueFromContractWithCustomerIncludingAssessedTax` in the three affected industrial companies. The hospital tag is net of patient service revenue provisions. Each alternative comes from the same annual accession, start, end, filing date and currency. I changed both comparison years and recomputed the financial ratios, scores and result as applicable. Keeping peers fixed isolates the input effect. Sales also determine which peers get selected, so the separate industry and year exclusion tests a broader exposure. Figures reported under different sales concepts can both be correct for different scopes. These checks do not validate a blanket tag substitution or certify all other denominators. [Both periods](revenue-sensitivity.csv)

## Other candidates and the next comparison

Operating margin confirmation scored 201 of 374 final results against 181 for v6 and 200 for persistence. Removing the six directly affected groups leaves a **197 / 368 tie** with persistence. Its early result trailed persistence by four. The industry rule matched persistence with 211 of 403 final cases. Treat these as exploratory. [Matched cases](../final-paired.csv) · [Screened cases](revenue-alternatives.csv)

With positive reported interest expense and operating income data for every member, the interest comparison had just 24 final grades and 11 hits versus nine for v6 and 13 for persistence. The target-only 1× interest rule changed none of 81 covered calls. The FCF to current debt test changed 12 positives and added three hits, giving 125 of 253 against 122 for v6 and 139 for persistence. The [five-filing review](filing-audit.md) shows why interest coverage and cash relative to current debt can disagree. Neither is a measure of default probability or a complete schedule of payments.

**Keep the two pending ledgers separate.** The original 95 calls used no investment-income fallback in either baseline period. Ten issuers had differing sales amounts across concepts, affecting 30 groups. Flag those differences for interpretation without replacing or removing evidence. The [new panel](../prospective.md) requires one unambiguous sales value in each period, including at outcome time. I reproduced its 50 calls from 534 attempts in 14 industries, with no issuer from the first two reviews. Cash changed 10 calls and net margin changed two. Missing operating income for Frontdoor left the operating margin rule unavailable for all three members of its group. It changed five calls in 47 covered cases.

The new panel excluded [GM](https://www.sec.gov/Archives/edgar/data/1467858/000146785826000013/gm-20251231.htm), whose 185,019 of consolidated revenue includes 167,971 automotive and 17,048 financial. It also excluded [Verra Mobility](https://www.sec.gov/Archives/edgar/data/1682745/000119312526067293/vrrm-20251231.htm), where 132.969 in international sales appears under the generic revenue tag versus 979.079 total. [Interparfums](https://www.sec.gov/Archives/edgar/data/822663/000175392626000464/R4.htm) reported 1,488.509 net sales and 3.877 interest and investment income. Without support from an accepted sales concept, the comparison remains unavailable. All amounts are USD millions for 31/12/2025.

**Financial sign-off covers the decision to retain v6 and continue testing.** The revenue fallback needs separate correction and validation before reliance on affected scores. Preserve historical records and check missing sales, differing scopes, bank-specific conventions and changes to peer selection in any future normalization work. These accounting comparisons establish no advantage in predicting share returns. No application threshold, version or saved history changed. A model switch needs credible evidence on new outcomes and user approval.

## Reproduction and limits

Run from the repository root with the archived evidence. I used the [prior independent Decimal calculations](../../cycle-2/finance_check.py) without importing the application or study calculators. The review verifies 1,215 original calls, 959 graded outcomes, aggregate metrics, decision checks, paired intervals and the new forward calls. It checks dates, identities and fiscal alignment of included reports and reconciles coverage to the attempt and grade ledgers. I checked original filings online on 12/12/2026 and used [frozen SEC source timestamps and hashes](../sources.csv). This review does not inspect every source document or independently reconstruct every excluded attempt.

```bash
finance=research/company-outlook/cycle-3/finance
./.venv/bin/python -B "$finance/filings.py"
./.venv/bin/python -B "$finance/review.py"
./.venv/bin/python -B "$finance/revenue.py"
```

Add `--sources` to the last command to reproduce the alternate-tag fixture from the four original public Company Facts responses in the local research archive. The default run uses the portable fixture.
