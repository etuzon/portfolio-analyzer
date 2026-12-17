# What the isolated experiments can establish

[Study and recommendations](README.md) · [Foreign protocol](blind/design.md) · [Before extraction](blind/clarifications.md) · [Separate quarterly protocol](quarter/design.md) · [Controls](controls.csv)

## What was isolated

The original sample cannot be restored to blindness. Cycle 11 used an issuer exclusion list, a data preparation process and a separate offline forecast worker. The [exclusion inventory](excluded.txt) conservatively includes ten-digit strings from earlier research files, compressed evidence and public archive filenames. It has 9,940 entries including possible false positives. These are **not** 9,940 verified issuers. The earlier and new 10-K/10-Q recruitment populations are excluded from the foreign pilot. For the additional quarterly check exclude all prior identifiers and the entire foreign population, including rejected cases. This is deliberately restrictive. Excluding early firms that appear later in prior work can disproportionately leave failures or unusual issuers.

The SEC company response contains multiple dates. The custodian retrieves it intact, checks identity and a digest, and selects only the signed accession, original form, filing date, fiscal label, unit, permitted tags and exact date combinations. The offline worker runs once per origin with a read-only Python installation and method file in an empty filesystem and a fresh network namespace. It receives only those inputs on standard input. A probe checks that no repository, raw archive, other wave, process filesystem or external network interface is present. The worker has no model fitting or connection to application state. The outcome reader requires the design, code and forecast digests before extracting result values. Each earlier foreign wave was sealed before recording the next. Both forecast runs were repeated before grading.

This separation controls the local program. The custodian must be trusted. The archive itself contains future facts, retrieved in 2026, and the local operator can access it. There is no independent external time stamp, information barrier across every human or guarantee of the original historical SEC indexing vintage. Roster availability counts were inspected. No future financial values or eligibility based on eventual outcomes were provided to the forecaster. Three-year separation and limiting each foreign input to the current year and its comparative leave the previously predicted calendar year outside later inputs. The quarterly worker receives only Q2 and its comparative plus prior December balances. It cannot recover Q3 by subtracting cumulative statements. An issuer name change, previously unidentified affiliate or external public knowledge can still link apparently new companies.

| Record on 13/12/2026, UTC | Design | Forecasts | Grading |
|---|---|---|---|
| Foreign annual | [19:31:29](blind/design.utc) | [19:36:02](blind/forecasts.utc) | [19:36:53](blind/2018.utc) · [19:36:55](blind/2021.utc) · [19:36:57](blind/2024.utc) |
| Separate Q2 to Q3 | [19:39:18](quarter/design.utc) | [19:40:10](quarter/forecasts.utc) | [19:40:12](quarter/2011.utc) · [19:40:13](quarter/2019.utc) · [19:40:25](quarter/2026.utc) |

## Historical, provisional and dependent

| Base and target | Screened records | Issued | Graded mechanically | Unique unordered sets graded | Connected groups | Reference hits | Partial group profit hits |
|---|---:|---:|---:|---:|---:|---:|---:|
| FY2018 to FY2019 | 399 | 100 | 58 | 29 | 17 | 30 | 30 |
| FY2021 to FY2022 | 573 | 158 | 84 | 42 | 20 | 44 | 44 |
| FY2024 to FY2025 | 607 | 171 | 68 | 36 | 19 | 34 | 33 |
| Q2 to Q3 2011 | 100 | 34 | 8 | 4 | 2 | 5 | 6 |
| Q2 to Q3 2019 | 3 | 0 | 0 | 0 | 0 | — | — |
| Q2 to Q3 2026 | 50 | 13 | 12 | 6 | 3 | 10 | 10 |

[Foreign roster and exclusions](blind/population.csv) · [Sources](blind/sources.csv) · [Quarterly roster](quarter/population.csv) · [Sources](quarter/sources.csv) · [Paired comparisons](metrics.csv) · [Overlap](overlap.csv)

The pre-screened foreign sample contained 1,579 company-years from 816 CIKs, one without a usable response. Of those records, 747 lacked adequate unique financial evidence, one supported multiple units and 402 lacked two eligible peers. The remaining 429 yielded only 210 mechanical grades. Each member had to report usable comparison sales on the original basis. The 2018, 2021 and 2024 waves respectively had 10, 10 and six member-level sales recasts. Some may be rounding. Losing a peer invalidates all dependent grades. Missing filings, comparatives and taxonomy changes can be associated with poor performance. No imputation or inverse-probability adjustment was used.

The three financial years supplied 50 IFRS and 160 US GAAP grades. Currencies were USD, CNY, EUR and TWD. Annual repetition uses two original owner-income peer margins and revenue growth in the same taxonomy and reporting currency. Matching on prior PP&E relative to assets gave 31 vs 29 hits on 55 common early grades, 27 vs 39 on 77 in the middle wave and 26 vs 31 on 59 in the final wave. This alternative lost coverage as well as accuracy. The 2024 primary missed its three-point improvement and earlier gain checks. Its three different calls represent the same shipping trio in different target roles. The effective information is considerably smaller than 68 independent decisions. A linked-group bootstrap also cannot capture every price or freight shock. [Issuer-level evidence](finance/foreign-checks.csv) and [original reports](finance/foreign-sources.csv).

The separate quarterly search found 153 candidates under the [dated restrictions](quarter/design.md). It yielded 20 grades, including groups with misleading revenue concepts. No grade had explicit group profit throughout. The only arithmetic gain from partial income substitution is challenged by the [original reports](finance/quarter-sources.csv) for Petrocorp and Toreador. The 2019 wave produced no forecast, so it supplies no stability evidence. Neither short horizon nor company population replicates the known Q3 to next-Q1 test. Do not pool these studies.

**500 demonstrably unseen independent evaluations were not established.** The count of mechanically graded rows is an upper bound even before common control, data defects, time dependence and possible prior public exposure. There are no verified future outcomes. Next use externally separated intake and outcome custodians, immutable as-filed extracts and independent control-family IDs before issuance. Reserve later calendar years, not more permutations of the same triple. Preserve the failed screens. A future custodian should return accession receipts and exact allowed inputs without providing full histories to researchers, then release outcomes only after a signed manifest. Do not refresh these historical cohorts by selecting later survivors.

## Extreme controls

[Independent integer oracle](controls11.py) · [Inputs and expected calls](controls.csv) · [Actual decisions](controls-results.csv) · [Verifier](control_check.py)

The 3,528 scenarios cross three revenue bases, seven sales changes from −99% to +10,000%, seven margins from −500% to +150%, four attribution states including missing and opposed signs, three transaction sizes and two leverage levels. The peers have flat sales and 5% profitability. Exact fractions and cross-products establish the expected sign before the floating-point comparison. The 5% transaction threshold is strict. Extreme debt should hit the floor, parity should receive one of two points. Controls also reject nonpositive or invalid denominators, missing peers and conflicting facts. The initial comparison helper compared numeric one as text against one with a decimal point. Numeric equality repaired the check before the method lock, without changing expectations. The controls exercise arithmetic, missingness and saturation. They supply no information on observed accuracy, statistical independence or economic likelihood.

## Remaining roster capacity

After grading, a [metadata-only count](capacity11.py) checked whether expanding the search within the same 61 archived SEC filing indexes could plausibly reach 500. It excludes all prior identifiers plus every identifier in both Cycle 11 rosters, including failed, sparse and excluded candidates. Restrict to single registrants in the same nonfinancial SIC ranges, at least three companies sharing a period end, fiscal period code, form family and industry. Allow all year ends through 13/06/2025 for 10-K and pooled 20-F/40-F, and Q1 or Q2 ends through 30/06/2026 for 10-Q. No future filing, outcome tag, survival or performance was required. The complete [counts](capacity.csv) retain the form-family populations.

Of 999 additional identifiers, only 170 occur in any sufficiently large cell. Dividing by three and rounding down yields at most **56 further issuer-disjoint triples** even if every member were compatible and all the cells could be packed perfectly. A triple with distinct registrants can still share control. A [tighter calculation](independence.csv) enforcing cell membership reduces this limit to 50. The bound is specific to these archives, exclusions and date rules. It does not cover other registries or periods and it does not measure the effective sample size of a correlated panel. No new outcome was requested in this check. These issuers remain available for a separately registered design.

## How many comparisons can avoid reusing a company?

After grading, [integer optimization](independence11.py) assigned one binary variable to each distinct unordered group. Maximize the count subject to at most one use of each SEC identifier, regardless of target, peer or year. The calculation consumes membership and availability only. It never selects a subset for retrospective grading. For the remaining index search, admit every triple within each of the 99 cells. Of 1,209 such combinations, 805 are distinct and a maximum of 50 can be chosen together. The maximum still ignores control, common customers, financial quality, outcome availability and economic shocks.

| Original groups | Rows | Distinct sets across years | Distinct issuers | Connected components | Largest possible count without any repeated issuer |
|---|---:|---:|---:|---:|---:|
| Known annual v6 | 723 | 240 | 365 | 61 | 78 |
| Known Q3 to Q1 | 744 | 244 | 359 | 58 | 76 |
| Foreign, three origins together | 210 | 97 | 165 | 29 | 46 |
| Separate Q2 to Q3, two productive origins together | 20 | 10 | 21 | 5 | 6 |
| Pending, including alternate input peers | 409 | 198 | 592 | 174 | 178 |

The [full table](independence.csv) separates forecast horizons and reports sensitivity to proposed input peers. There are 107 distinct combinations of foreign origin year and unordered issuer set, but ten of those repeat a set seen in another year. Components link groups transitively. One connected chain can contain more than one disjoint group. The counts describe overlap, without measuring effective sample size or proving common control. Guidance forecasts use one issuer each. The pending row quantifies reuse across panels only. No outcomes or adoption decisions are pooled.
