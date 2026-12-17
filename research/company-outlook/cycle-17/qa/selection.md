# Finland · Historical challenge protocol

The separate QA reviewer fixed these rules on 15/12/2026 before retrieving the challenge issuers' information or reading the development results. The 12/12/2023 close in Helsinki is the simulated decision date. The target period begins on 01/01/2024, after the decision. These financial results have long been public. Local file hashes document order, without external custody, historical blindness or prospective validation.

## Population chosen in advance

Use the first twelve equities in printed order on page 32 of [Seligson's half-year report, 30/06/2023](https://www.seligson.fi/suomi/esitteet/Seligson_puolivuosikertomus_20230630.pdf#page=32), [published 30/08/2023](https://www.seligson.fi/sco/omx-helsinki-25-stock-exchange-releases/). The correction dated 01/09/2023 concerns a chart on page 31. This is an alphabetical convenience sample of liquid Helsinki shares in a dated fund, unweighted by position size. No condition on current listing, subsequent index membership or filing availability. Retain skipped and failed rows, without substitutions.

| Row | Helsinki issuer as printed | Scope |
|---|---|---|
| 1 | Cargotec Oyj | Review |
| 2 | Elisa Oyj | Review |
| 3 | Fortum Oyj | Review |
| 4 | Huhtamaki Oyj | Review |
| 5 | Kesko Oyj | Review |
| 6 | Kojamo Oyj | Exclude investment property business from industrial and commercial operating margin comparison |
| 7 | Kone Oyj | Review |
| 8 | Konecranes Oyj | Review |
| 9 | Metsa Board Oyj | Review |
| 10 | Metso Outotec Oyj | Review, confirm legal continuity |
| 11 | Neste Oyj | Review |
| 12 | Nokia Oyj | Review |

A case-insensitive check on distinctive name stems (including accents, Metso and Outotec separately) found no hits in the top-level historical summary, Cycle 2–16 READMEs, Cycle 13 population, Cycle 15 Israeli case notes and Cycle 16 exposed historical ledger. This limited public-record check cannot certify absence from all prior knowledge. No access to protected or pending records. The source sheet exposes the constituents, including the remainder. Leave rows 13–25 unresearched. A future independent reviewer should screen those for exposure and eligibility before any use. This designation creates no registrations and does not guarantee independence.

## What is being tested

1. Use the group's reported consolidated January–December financial statements on the IFRS basis. At input, take both current and comparative sales and operating profit as disclosed in the Q3 2023 release. Use its Q3 stand-alone, January–September and end-September balance sheet where available. At every step record original dated issuer evidence, presentation units and scope. Use operating profit or the corresponding statutory EBIT line, never an adjusted, comparable, segment or EBITDA number. Allow negative profits. Sales must be positive, inventories nonnegative and every numeric input finite. Do not fill missing fields or infer inventories from changes in cash flow.
2. Test three distinct warnings. Compute percentage-point change as 100 × (operating profit / sales in 2023 − operating profit / sales in 2022). A change strictly below −0.5 warns, evaluated independently for Q3 and nine months. The inventory warning is a strict increase in end-September total inventories divided by that quarter's sales, with both years in the same units. Use amounts before rounding the calculated change. Check controls on the exact same cases, including always warn and never warn.
3. Try the prior completed year, FY2022 relative to FY2021, with the same threshold. If sufficient dated original information is available, add a separate trailing year warning. For sales and profit separately compute FY2022 − 9M2022 + 9M2023 and FY2021 − 9M2021 + 9M2022. Require the FY2022 statement and Q3 2022, Q3 2023 releases to align for both overlapping measures and perimeter. Reject the splice for changes in scope or inconsistent overlapping amounts. Preserve missing data and record limitations. No fresh sources supplying post-origin figures for any predictor.
4. Freeze inputs and warnings before looking up FY2024 results. Take the FY2024 first full-year results release's reported margin versus its own FY2023 comparison. Apply the same strict −0.5 pp threshold. Check FY2023 as originally published for comparison where available. Withhold grades on changes in operating perimeter from a disclosed demerger or re-presentation of discontinued operations across the decision and outcome. Show informative later comparisons outside the scored set. Retain ordinary acquisition effects in the reported metric and flag distortions. Retire this challenge from further independent tests or model tuning after use.
5. Count eligible, predicted and scored issuer rows separately. Show hits, misses, false alarms, correct non-warnings, accuracy, balanced accuracy, precision and recall. Compare on common support. Show extra warnings and missed declines against Q3 with no cost ratio. Use 95% Wilson intervals as an independence illustration and identify shared origin risk. One year does not support time-cluster inference, parameter selection, sector conclusions, severity probabilities, a 75% validation claim or claims about investment returns. No peer grades or pooled combination of factors.
