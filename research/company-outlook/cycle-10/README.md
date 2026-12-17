# Company Outlook · Cycle 10

13/12/2026 · F-011 and F-012 · Local research

[Open the interactive report in English](report/index.html) · [דוח מחקר בעברית](report/index.html?lang=he) · [Using the report](report/README.md) · [Independent finance review](finance/README.md) · [Independent QA](qa/README.md)

**Retain annual v6 unchanged. Keep the latest standalone quarter as the benchmark for a separate quarterly study. Prioritize financial statement comparability before introducing another model.** Repeating Q3 classified 716 of 1,293 historical Q1 outcomes correctly. Extrapolating a change in growth classified 702 correctly. Even resolving every missing disagreement in favor of extrapolation would leave the advantage below the required three points on this sample.

The strongest conclusion concerns the proposed change to Q3. There is still little evidence about future performance. The companies in the primary experiment lack inputs for annual v6. The results do not establish that a quarterly model outperforms v6 on its annual task. The outcome measures sales growth and net margin relative to peers. It says nothing about the probability of a share-price gain.

## What is pending

Another [check of 149 SEC histories](checkpoint.csv) on 13/12/2026 returned the same 149 response hashes as Cycle 9. The latest acceptance was at 01:32:03 UTC on 12/12/2026, before the first forecast was recorded. The existing [271 forecasts](../cycle-9/status.csv) retain their formulas, peers, deadlines and order of review. **No new prospective outcome was eligible.** The 77 new forecasts bring the inventory to **348 pending**, with zero additional live validation credit. Keep all panels separate.

| Question | Separate panels | Original evidence required |
|---|---|---|
| FY2026 direction | 95 and 50 | First qualifying original 10-K after 12/12/2026 through 06/03/2028 |
| Management sales ranges | 3 and 3 | First announcement after recording through 31/03/2027, original periodic filing by 30/04/2027 |
| Following Q1, previous studies | 29 and 31 | Original January–March 10-Q filed 01/04/2027–30/06/2027 |
| Following Q2 | 29 and 31 | Original April–June 10-Q filed 01/07/2027–30/09/2027 |
| Following Q1, Cycle 10 | [11 US](forward.csv), [4 mixed](forwardMix.csv), [62 quarterly only](forwardExt.csv) | Same Q1 window, separate [registration](registration.sha256), financial verification required |

The [earlier contracts](../cycle-9/scope.md) govern every original panel, including which checks precede secondary comparisons. The application still requires at least 30 distinct eligible live observations, at least 75% accuracy and a 95% Wilson lower limit of at least 75%. No changes to production scoring, application history, prior records or monitoring.

### What the expansion buys

Each new target has two fixed peers. The 231 SEC identifiers are distinct across the three new panels, with no reuse of any of the previous 149. They cover 64 four-digit SIC industries, 55 new to Q1 and 47 new relative to the annual panels. Prior studies have seen 107 of the 231 companies in some role. The [selection audit](recruit/README.md) documents shared sponsors, economic ties, proposed combinations, extreme size differences and the limits of business addresses as geographic indicators. The US and mixed-address panels contain full annual inputs. The quarterly-only panel keeps annual v6 and its additions unavailable.

Q3 and acceleration differ on **1 of 11, 1 of 4 and 6 of 62** calls respectively. In the largest panel even one of the six remaining unresolved or both wrong leaves at most five informative pairs. Under independent fair signs even five wins out of five give two-sided p = 0.0625. This [information check](feasibility.csv) changes no threshold. One reporting season cannot establish stability across years. Avoid choosing future companies because the models disagree. Use consecutive eligible groups across additional periods, segregate outcome access from all screening work and retain the full denominator.

## What was frozen

The [nine preceding studies](prior.md) informed the hypotheses. All prior grades are known. The [protocol](protocol.md) fixed the screens, forecasts, examples, timing and decision rule before extracting the new outcomes. [Local receipts and replay details](reproduction.md) establish the recorded sequence. The registered arithmetic checks passed on **2,187 controlled simulations**. They contribute zero forecast observations.

At each historical 12 December cutoff, subtract the peer median from each company's year-over-year sales growth and net margin. Call positive only when both gaps exceed +1 and +0.5 percentage points respectively. Call negative only below −1 and −0.5. All other complete cases are neutral. With two peers their median is the average, so one extreme peer can dominate. The primary rule extends **half the Q2-to-Q3 change in the relative growth gap**, leaving Q3 net margin intact. Each secondary rule changes one component. We did no coefficient search.

The [SEC statement rosters](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets) date each eligible filing. Original accession and exact USD contexts in [SEC Company Facts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) control the numerical extracts. The original filing and notes remain essential. Require all members, the first original 10-Q, exact standalone periods and like-period prior sales. Preserve failed attempts, missing fields and conflicts. Exclude future amendments and replacement peers. Modern bulk archives can contain later information. The date restrictions and the separate exposure audit address different risks.

| Historical comparison | Forecast origins | Issued groups | Outcomes available | Q3 hits, all grades | Q3 vs acceleration hits on common grades |
|---|---|---:|---:|---:|---:|
| New coverage, Q1 early | 2012–19 | 2,073 | 1,402 | 765 | 765 vs 744 / 1,402 |
| **New coverage, Q1 final** | **2020–25** | **1,753** | **1,293** | **716** | **716 vs 702 / 1,293** |
| Existing groups, following Q3 early | 2012–19 | 752 | 448 | 197 | 159 vs 167 / 372 |
| Existing groups, following Q3 final | 2020–24 | 705 | 533 | 274 | 248 vs 249 / 480 |
| Known Cycle 8 Q1 replay | Both periods | 1,680 | 1,381 | 794 | 697 vs 668 / 1,214 |

The new Q1 study starts with 41,605 dated annual attempts. From the 21,030 lacking full annual coverage, [quarterly eligibility](attempts.csv) and log sales distance within industry select non-overlapping triples within each year. The middle company by sales is the target. This excludes extremes and favors comparable fiscal periods. It does not require current listing or a later filing. Full annual inputs remain mandatory for any v6 comparison. The separate following-Q3 study holds the Cycle 8 peers fixed and excludes earlier graded targets. The final and early periods, horizons and known replay must stay distinct.

## How much evidence was genuinely new?

There were 2,695 first historical Q1 grades and 981 first historical Q3 grades. First-time grading alone cannot establish that the answer was unknown. In particular, subtracting Q2 and Q3 sales or earnings from nine months can disclose Q1. A later forecast or an unsuccessful recruitment check can reveal the same amounts. No such values were used to fit coefficients. The following [nested audit](sensitivity.csv) addresses what could have been seen by any of the researchers.

| Final Q1 restriction, each includes the previous one | Graded | Q3 hits | Acceleration hits |
|---|---:|---:|---:|
| Full registered population with results | 1,293 | 716 | 702 |
| No earlier explicit quarter amount in the registered extracts | 1,010 | 561 | 554 |
| Also inspect financial supporting files, including a Jazz comparative | 1,009 | 560 | 554 |
| Also exclude exact reconstructions from earlier extracts | 981 | 546 | 538 |
| Also exclude exact reconstructions from retained current extracts | 157 | 92 | 89 |
| Also exclude overlapping aggregates and accessions | 154 | 91 | 89 |
| Also exclude every issuer checked during quarterly recruitment | **7** | **5** | **5** |

The [finance reconstruction](finance/screens.csv) recovered at least one matching value for 146 of those 154 groups from recruitment work, including both figures for every member of 56 groups. The last screen conservatively excludes **all** 1,184 checked issuers, including discarded applicants. Seven of 12 remaining groups had outcomes. The models agreed on all seven. The following-Q3 comparison had no final group clear of all retained exposures. The stricter audit came after grading and conditions on a later search. That can introduce selection bias. It cannot certify a blind holdout. **The goal of 500 demonstrably unseen historical evaluations remains unmet.** Treat every historical outcome here as known from now on.

## Main comparison

Coverage was 1,293/1,753 (73.76%) for each primary method. For 98 groups the target accession was unavailable, for another 208 a peer accession was missing, and 154 had incompatible or insufficient evidence. Cases absent from the 2026 roster were graded less often (266/429) than those present (1,027/1,324). Conditioning on survival would hide this difference. Among 149 changed predictions, acceleration corrected 61, lost 75 and left 13 wrong. The 59 missing disagreements bound the full-sample difference between −4.16 and +2.57 percentage points.

| Final Q1 method | Correct | Accuracy | Balanced accuracy | Macro F1 | Severe reversals |
|---|---:|---:|---:|---:|---:|
| Q3 alone | 716 | 55.38% | 55.60% | 55.28% | 76 |
| Acceleration | 702 | 54.29% | 54.25% | 54.05% | 77 |
| First nine months | 669 | 51.74% | 50.77% | 50.98% | 86 |
| Prior-year persistence | 538 | 41.61% | 38.22% | 38.30% | 126 |
| Always neutral | 589 | 45.55% | 33.33% | 20.86% | 0 |

False positives / false negatives in positive, neutral and negative order were **189/163, 245/269, 157/159** for acceleration and **191/164, 233/268, 153/145** for Q3. A severe reversal swaps positive and negative. The primary rule also lost two hits among 33 in SIC 3674, exceeding the five-point subgroup allowance. The [registered decision](limits.csv) failed.

To compare the annual methods on a quarterly outcome, use the **480** paired final following-Q3 grades. Acceleration had 249 hits, Q3 alone 248, nine months 245, v6 191, v6 plus growth 206, plus margin 209, plus both 209, persistence 210 and neutral 214. The one-hit edge over the same-quarter benchmark supplies little reason to extrapolate. The [full metrics](metrics.csv), [matched comparisons](contrasts.csv), [subgroups](subgroups.csv) and bilingual report compare every calculable candidate to every available benchmark, always using common observations within a pair. Empty cells indicate insufficient support.

## What the other tests show

The [financial rationale and original definitions](protocol.md) distinguish recurring demand, cost pressure, earnings quality and reporting scope. The tests below are exploratory. Each row compares against Q3 on exactly the same available final Q1 grades.

| Single change | Graded | Correct vs Q3 | Interpretation |
|---|---:|---:|---|
| Extend net margin trend | 1,293 | 692 vs 716 | One-time gains and impairments can reverse |
| Extend operating margin trend | 1,139 | 614 vs 629 | A change in operating costs need not reach the bottom line |
| Require cash backing | 1,234 | 588 vs 683 | 47 fewer severe reversals cost 95 hits. Working capital and noncash charges affect the gap |
| Require interest coverage | 29 | 20 vs 17 | Just 36 calls in two graded years. Missing expense cannot imply no debt |
| Require current liquidity | 1,230 | 623 vs 680 | A balance-sheet ratio misses maturities, cash restrictions and refinancing |
| Require peer demand in the same direction | 1,293 | 618 vs 716 | A company can take share during an industry downturn |
| Withhold on reporting or transaction flags | 879 | 476 vs 476 | Withheld 414 graded calls, including 240 hits and 26 reversals |
| Withhold unless Q3 and nine months agree | 926 | 536 vs 536 | Withheld 367, including 180 hits and 27 reversals |

[Abstention accounting](abstentions.csv) separates withheld calls from neutral predictions. Agreement reaches 57.88% on a selected subset with unchanged decisions. Keep withholding when evidence is missing, ambiguous or economically incompatible. No new numerical abstention policy qualified.

* **Guidance.** No comparable panel supplied same-horizon consolidated sales and profit guidance with four settled errors for every member. [Separately checking 192 known sales episodes](finance/guidance.md) gave 94 final comparisons and 91 with usable histories from other firms. Other-company corrections had lower error than own-company adjustments in three of four panels. Keep the original guidance midpoint. These sales questions supply no quarterly direction grade.
* **Economic conditions.** In the [first September G.17 releases](g17.csv), US-address manufacturing targets gained four hits with acceleration in declining output years (276 grades) and lost ten in the other years (323). Each side has 13 unresolved differences that could reverse the result. US industrial volume is only a rough proxy for global dollar sales. The [sector analysis](finance/economy.csv) is descriptive.
* **Financial comparability.** The [462 standalone comparisons](recruit/comparatives.csv) flag 22 of 77 groups for changed or unresolved sales or income. Finance matched 5,352 relevant inputs to original statements. In 46 groups at least one issuer disclosed different group and parent profit. These flag sets overlap. [Andersen](https://www.sec.gov/Archives/edgar/data/2065708/000206570826000009/andg-20260930.htm) reported USD 67.968 million of group profit and USD 76.949 million attributable to other interests, leaving a parent loss of USD 8.981 million. An alternative attribution changes a call in a diagnostic. The original is frozen. Reconcile ownership and period basis before accepting any verified grade.
* **Misses.** [Lennox](https://www.sec.gov/Archives/edgar/data/1069202/000106920226000054/lii-20260331.htm) gained from acquisitions and a shift in business mix. [Data Storage](https://www.sec.gov/Archives/edgar/data/1419951/000173112226000732/e7622_10-q.htm) and its peers changed scope so sharply that their margins and growth rates offered poor comparisons. Both methods missed both. The transaction screen withheld them. The [five case reviews](finance/statements.md) also document an Amplify disposal, an Aclaris peer's milestone revenue and the Supernus acquisition. Abbott's issuer-specific organic bridge shows why cash acquisition outlays cannot estimate organic growth.

## Confidence and next decision

The accuracy difference of **−1.08 points** had paired 95% intervals of −2.82 to +0.61 by target, −2.62 to +0.34 by connected group, −2.78 to +0.44 by industry and −2.16 to 0.00 by year, using 5,000 draws per grouping. Among [1,293 cases](profile.csv), 3,421 of 835,278 pairs shared at least one member, all across different origins. The 884 targets belong to 120 connected groups, the largest with 219 cases. There are 125 industries and only six origin years. Supplementary [joint resampling](crossed.csv) gave −3.70 to +1.39 for connected groups and years, −3.55 to +1.41 for industries and years. Every [leave-one-group-out](leave-out.csv) point estimate stayed negative. These estimates have few independent periods and do not establish a causal effect.

For [matched-pair planning](https://www.stata.com/manuals/pss-2powerpairedproportions.pdf), 136/1,293 pairs had exactly one method correct. At that historical rate, two-sided 5% significance and 80% power, detecting three points requires about **915 independent graded pairs**, or 328 for five points. With hypothetical groups of four, within-group correlation 0.10 and 75% ascertainment, plan for about 1,588 issued comparisons for three points. [Scenarios](sample-plan.csv) illustrate sensitivity to the assumptions. They do not relax the original decision rules or guarantee that those rules can be met.

The next decision depends on separately verified future results. First [check the original panels](../cycle-9/reproduction.md), then [inspect each new Q1 panel on demand](reproduction.md). Require issuer continuity, comparable peers, periods, ownership, accounting basis and original evidence for every member. Preserve unresolved calls and report missing coverage. Any later model change requires a new decision and approval.
