# What predicts relative growth and profitability?

[Decision](README.md) · [Known-data plan](protocol.md) · [Isolated experiments](validation.md) · [Prior studies](history.md) · [Independent financial analysis](finance/README.md) · [Statistical tables](metrics.csv)

## The question and the clock

For a given company and specified original peers, will sales growth and net margin both lead the peer median, both trail it, or give a mixed or close result? This question differs from investment return, creditworthiness, earnings per share or an absolute profit forecast. A company losing money can be ahead of a more deeply unprofitable industry. A neutral grade can reflect conflicting extremes.

Use only dated, eligible input filings for the 12 December origin. Original accessions, issuer identities, fiscal dates, amounts and hashes are in [inputs](inputs.csv). The annual inputs are the preceding fiscal year and its comparison. The standalone quarter is July–September, compared with those months a year earlier. Nine months runs from January through September. The annual outcome is the year **then ending**. The Q1 outcome is the following January–March. Mixing them would favor signals that already form part of the answer. The isolated studies use the same direction thresholds with different dates and eligibility rules as recorded in their own [annual](blind/design.md) and [quarterly](quarter/design.md) plans.

The historical US population requires complete annual and interim records by design. It omits many startups, loss-making firms, financial institutions, noncalendar issuers and firms with incomplete disclosures. We retained all 1,680 groups from the earlier studies, including missing outcomes. Of these, 850 form the previously evaluated later sample for each horizon. Earlier origins support confidence estimation only. Inputs from the 77 open groups never supply a historical grade. The [SEC filing indexes](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets) and [SEC company data](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) support dated extraction. A 2026 archive filtered to an old accession cannot guarantee that its metadata was exactly the same at release.

## Scoring and normalization

For sales S, comparison B and earnings E, growth is 100 × (S / B − 1) and margin is 100 × E / S. Require positive S and B. Subtract peer medians separately. For both the outcome and standalone repetition, positive requires growth gap above +1 percentage point **and** margin gap above +0.5 points. Negative requires gaps below −1 and −0.5. Other supported combinations are neutral, including equality within 0.0000000001 point. Missing or incompatible evidence supplies no class. The peer set for **grading** is always the one attached to the original forecast.

Annual v6 uses each target-minus-median gap x and earns weight × (1 + x / scale) / 2, capped to the interval from zero to the weight and rounded to tenths. The seven weights are 12, 10, 10, 5, 2, 1 and 5 for sales growth, earnings growth, net margin, free cash flow margin, negative long-term debt to sales, current ratio and net margin change. Scales in order are 20, 30, 20, 15, 30, 0.8 and 5. All inputs except current ratio use percent or point units. Earnings growth requires a positive earlier profit. Free cash flow subtracts absolute capital spending from operating cash. Normalize the one-decimal sum by 45, multiply by 100 and round to one decimal. Below 35 is negative, at least 65 positive and the remainder neutral. This score has no probability interpretation. All [1,695 supported annual scores](scores.csv) and 1,757 original Q3 calls reproduced. See the [maintained formula](../../../.agents/skills/company-outlook-model/SKILL.md) and [prior additions](../cycle-8/protocol.md).

Group profit can describe the operations producing consolidated revenue better than profit after allocating minority interests. The shareholder claim may instead be the question of interest. The partial test substitutes explicit group income only from the same report and, for annual calculations, only when both years are present. Otherwise it retains the original owner proxy. A nonpositive new earnings denominator prevents an annual call. Strict requires the explicit amounts for everyone. Neither approach repairs a sign error, preferred distribution, change in the consolidation perimeter or mislabeled sales line.

| Single change | Annual hits vs v6 on common grades | Following Q1 hits vs Q3 on common grades |
|---|---:|---:|
| Group income where supported | 325 vs 328 / 715 | 456 vs 458 / 744 |
| Group income required throughout | 65 vs 66 / 135 | 48 vs 48 / 75 |
| Current and noncurrent long-term debt components where available | 333 vs 333 / 723 | Inapplicable |
| Explicit continuing income including minority interests where available | Inapplicable | 453 vs 458 / 744 |

Annual partial corrected nine and spoiled twelve, with seven other changed errors. Quarterly partial corrected two and spoiled four, with three other changed errors. Severe errors rose from 69 to 70 and 29 to 32. Automatic replacement lacks support. The [finance study](finance/README.md) also explains why owner continuing income, reported versus acquired sales, currency, noncash charges and comparative revisions need separate reconciliations. [CFA Institute](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/financial-reporting-quality) distinguishes reporting quality from performance. [Richardson and colleagues](https://www.sciencedirect.com/science/article/pii/S0165410105000406) motivate examining accrual reliability. A cash gap does not by itself identify a nonrecurring accrual.

## Benchmarks before selecting peers

All methods in this table issued 850 calls per outcome. There were 127 unresolved annual and 106 unresolved Q1 results. Each cell reports **hits / severe reversals**. The three quarterly additions keep the earlier contribution formula and divide by 57, 55 or 67 respectively. A quarterly signal can improve an outdated annual measure while remaining weaker than the quarter alone.

| Method | Annual · 723 grades | Following Q1 · 744 grades |
|---|---:|---:|
| Annual v6 | 333 / 69 | 304 / 81 |
| Standalone Q3 | 517 / 9 | 458 / 29 |
| First nine months | 600 / 1 | 410 / 43 |
| Annual v6 plus Q3 growth | 401 / 25 | 339 / 46 |
| Annual v6 plus Q3 margin | 351 / 41 | 330 / 58 |
| Annual v6 plus both | 416 / 11 | 346 / 34 |
| Repeat prior year | 369 / 37 | 314 / 61 |
| Always neutral | 351 / 0 | 329 / 0 |

On following Q1, the [Cycle 10 rules](../cycle-10/protocol.md) for acceleration, net margin trend, operating margin trend, cash confirmation, interest cover, liquidity and industry context respectively matched 399 vs 415/676, 405 vs 415/676, 334 vs 347/578, 356 vs 443/719, 12 vs 14/20, 396 vs 458/744 and 378 vs 458/744 against the quarter alone. The 20 interest comparisons are particularly selective. This annual-complete sample differs from Cycle 10's 1,293 quarterly-only observations.

## Can alternative peers help?

Demand, pricing power, scale, cyclicality, earnings quality and financing can move differently within one four-digit SIC. Compare **one mechanism at a time** in each origin's eligible industry pool. Keep the original count except in explicit count tests. For equal distances prefer the smaller absolute log sales ratio, then lower SEC identifier. Never rank on the grade, present signal gap or eventual survival. A proposal cannot modify its own benchmark. This measures prediction of the original target, leaving open whether an entirely different benchmark would be more useful.

[Hoberg and Phillips](https://www.nber.org/papers/w15991) motivate using product language. Our [simplified extraction](words11.py) takes an eligible business section of the dated annual report, restricts words to those shared by at least two documents and weights counts with 1 + log frequency times 1 + log((1 + documents)/(1 + documents containing the term)). Rank by cosine similarity. Separate vocabularies use log(1 + prefix count). They capture topics, with no interpretation as segment percentages, prices, contract duration or actual foreign exposure. The 1,559 documents cover later historical origins and the open pool. No earlier uncollected text is backfilled.

Each number below is the **change in hits / number of paired grades** for that method. An unsupported proposal stays blank in the company ledger. [Rankings](selection.csv) · [Pair similarities](similarity.csv) · [Full comparison](metrics.csv)

| Ranking within industry | Why it could matter and what it misses | Annual | Following Q1 |
|---|---|---:|---:|
| Original log sales | Similar scale can imply similar fixed cost absorption | 0 / 723 | 0 / 744 |
| Broad product and market language | Similar offerings, with legal boilerplate contamination | −16 / 581 | −25 / 619 |
| Business model and revenue source | Manufacturing and licensing have different cost structures | −15 / 581 | −20 / 619 |
| Customer and end market | Shared demand can transmit shocks but client mix varies | −14 / 580 | −29 / 618 |
| Geography and economic terms | Currency, interest and commodity sensitivity require actual weights | −23 / 575 | −21 / 610 |
| Recurring and transaction vocabulary | Repeat business may smooth sales, unlike project completion | −15 / 566 | −28 / 601 |
| Earlier annual sales | Limits matching on a recent deal or growth burst | +1 / 723 | −6 / 744 |
| Earlier retained earnings / assets | Maturity proxy sensitive to distributions and write-downs | −6 / 643 | −13 / 670 |
| Earlier net plant / assets | Fixed costs differ from asset-light operations and leased capacity | −9 / 522 | −11 / 534 |
| Earlier liabilities / assets | Financing pressure, with trade credit mixed into liabilities | −16 / 460 | −18 / 461 |
| Earlier net margin | Similar profit structure can also select temporary peaks | −16 / 723 | −30 / 744 |
| Earlier sales growth | Life-cycle proxy sensitive to deals and fiscal weeks | −14 / 547 | −14 / 560 |
| Exclude duplicate sales and shared address, phone or tax ID | Detect some overlapping operations, miss indirect control | 0 / 720 | 0 / 744 |

The apparent one-hit annual gain from lagged size came with two more severe errors. No ranking here reliably improves both outcomes. Product descriptions were available for 1,393 filings, with 193 starts at later eligible headings. A [post-result extraction check](structural11.py) improved support to 1,482 but still lost 15/654 annual and 17/681 Q1 hits. It repaired the Integra call and removed the N-able gain. These tests reject these proxies for automatic selection. They cannot rule out the value of expert industry knowledge. [Independent peer review](finance/peers.md)

On the same 307 annual and 315 Q1 grades, choosing two, three or five size peers yielded 145, 153 or 141 annual hits and 168, 183 or 182 Q1 hits. Three reproduced the benchmark on this restricted set. Requiring five restricted calls to 358 of 850 attempts. More legal entities need not mean more independent evidence. For 294 comparable consecutive annual pairs the original sets changed 221 times against 239 with text, while directions changed 182 vs 171. For 309 following-Q1 comparisons the respective figures were 236 vs 253 and 161 vs 166. More peer turnover provided no consistent stability benefit. [Common populations](common.csv) · [Turnover](stability.csv)

Among the 77 still open, the research pool also includes 478 previously screened alternatives. Of 63 supported text groups, 48 change members and 25 change direction. Some of those alternatives are now in the additional prospective panels. These are input diagnostics only. A separate [within-231 review](finance/alternatives.csv) tested 847 alternatives. For 56 of 77 targets there was no third eligible peer in the within-231 pool. Even for a given target the product and geographic tests can disagree. Preserve every original comparison.

## Evidence, confidence and abstention

The **evidence count** awards one point per group-wide check. Require annual and Q3 sales bases and current sales of at least USD 1 million, a usable first-half plus standalone Q3 sales bridge to nine months in both years, explicit consolidated profit for the relevant periods, and a dated operating cash flow and income pair for the annual or nine-month horizon. Each test must hold for all original members. The floor is a stress assumption. A count of four says nothing about whether a disclosed amount is correct, cash generation is strong, or a transaction distorted performance. Critical contradictions need individual treatment regardless of the count.

**Agreement** counts how many of nine-month and prior-year repetition give the same class as the reference, from zero to two. Both reuse the same businesses and partly overlapping information. To avoid late grades, estimate rates from 2012–18 only, omit 2019 from calibration and compare the fixed estimates with the exposed 2020–25 outcomes. Use the overall earlier hit rate as a constant comparator. The Brier loss averages squared differences between predicted correctness and the binary hit. Lower is better. The calibration gap weights each tier's absolute rate error by later count. These diagnostics draw on [calibration research](https://proceedings.mlr.press/v70/guo17a.html) and the [risk and coverage trade-off](https://papers.nips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html). The papers do not establish the reliability of this financial application.

| Agreement | Annual early rate → later hits | Q1 early rate → later hits |
|---|---:|---:|
| Neither | 5.6% → 22/169 (13.0%) | 41.7% → 70/128 (54.7%) |
| One | 29.5% → 91/298 (30.5%) | 55.9% → 197/320 (61.6%) |
| Both | 87.3% → 220/256 (85.9%) | 54.1% → 191/296 (64.5%) |

For the year then ending, the Brier loss fell from 0.2494 to 0.1581 and the gap was 2.65 points. Nine months of that outcome are already observed. For following Q1, loss changed from 0.24616 to 0.24407. The linked-group 95% interval for that difference was −0.00653 to +0.00195. The gap was 8.82 points. The later Q1 high-minus-low advantage was 9.84 points (0.99 to 20.24), but the three tiers ordered correctly in only three of six origins. With no member from a graded early group, just 315 later observations remained and the gap in accuracy shrank to 2.65 points (−14.73 to +21.71). The narrower sample is also exposed. The alternative single-peer agreement test in the additional Q2 experiment gave four hits among six high-agreement cases in 2026, against five of five with one agreement. That ranking is unstable.

Q1 evidence counts of one through four gave 7/10, 64/99, 341/568 and 46/67, respectively. There were no zero-count grades. Brier loss increased to 0.24987, a deterioration of 0.00371 (linked interval +0.00103 to +0.00669). The weighted calibration gap was 11.17 points. Show the specific missing or disputed fact first. Do not use the count as a forecast confidence label. [Tiers](bands.csv) · [Year and class checks](calibration-checks.csv) · [Repeated and disjoint firms](calibration.csv)

### Costs of withholding a Q1 forecast

Each filter below is applied separately to the same Q3 reference. Issuance includes unresolved outcomes. The next column conditions on issuance **and** an available result. Withheld successes and avoided reversals can only be counted where the original outcome exists. Neutral is a substantive prediction. Abstention receives no hit.

| Keep forecasts when… | Issued / 850 | Hits / graded | Accuracy | Correct withheld (directional) | Severe avoided / 29 |
|---|---:|---:|---:|---:|---:|
| All original inputs supported | 850 | 458 / 744 | 61.6% | 0 (0) | 0 |
| Sales floor met | 844 | 454 / 738 | 61.5% | 4 (4) | 0 |
| Bridge intact and no detected attribution conflict | 172 | 111 / 161 | 68.9% | 347 (192) | 23 |
| No flagged deal or discontinued activity | 408 | 229 / 352 | 65.1% | 229 (119) | 15 |
| At most 10× annual sales spread and no contact or duplicate flag | 539 | 296 / 478 | 61.9% | 162 (81) | 10 |
| Every single-peer deletion preserves direction | 424 | 242 / 362 | 66.9% | 216 (110) | 15 |
| Both supporting indicators agree | 346 | 191 / 296 | 64.5% | 267 (160) | 24 |
| Four evidence checks plus attribution, event and peer screens | 0 | 0 / 0 | Undefined | 458 (249) | 29 |

The [event rule](../cycle-10/model10.py) flags reported acquisition or disposal flows exceeding 5% of nine-month sales in absolute value or a nonzero discontinued amount. Missing tags may conceal events. The bridge screen cannot prove unchanged comparatives. A single remaining peer in a quarterly deletion test checks sensitivity only. Annual v6 still needs at least two peers. For the annual agreement filter, only 303 of 850 were issued and 256 graded. All 69 reversals were avoided, at the cost of 113 correct predictions, including 59 directional ones.

The Q1 agreement filter prevented 24 reversals at a cost of over 11 correct predictions per avoided reversal, including nearly seven directional successes. Other mistakes and the cost of no opinion may also matter. The data do not specify how a user values these outcomes. Treat the following as proposed research states, preserving every earlier contract.

| Available evidence | Treatment to test in a new study |
|---|---|
| Complete, comparable, independently supported statements and peers | Issue the class given by the fixed score or gap rule for that horizon. |
| Missing original filing, period, minimum fields or valid denominator | Report insufficient evidence and record the blocking member, field and date. |
| Unresolved signs, scope, gross versus net presentation, revisions or currency | Withhold for accounting review. Require a source-backed reconciliation before eligibility. |
| Too few independent, economically suitable peers under the registered rubric | Withhold for lack of peers. Never reduce the count to rescue a missing result. |
| Merger, disposal, split or other event changes the business boundary | Withhold when continuity cannot be established. A deal mention alone warrants review. |
| All core inputs supported but current and supporting signals conflict | Retain the registered prediction and disclose disagreement. Test a lower-confidence label separately. |

## What went wrong

The [12 detailed cases](examples.psv) were selected after observing errors or changed calls. The [102 documents](case-sources.csv) cover original target and peer inputs and outcomes. These examples explain plausible mechanisms. They cannot identify the fraction of all errors caused by each mechanism. The interactive report preserves the direction, amounts and proposed peers for each available comparison.

* **Accounting and perimeter.** The sale of Topgolf closed in January. The [first-quarter filing](https://www.sec.gov/Archives/edgar/data/837465/000083746526000017/modg-20260331.htm) reports USD 74.9m continuing income and USD 18.2m discontinued. Dividing total income by continuing revenue mismatches the operations. [Liberty Media](https://www.sec.gov/Archives/edgar/data/1560385/000155837025001830/lmca-20241231x10k.htm) also illustrates a changed business after a split-off. A group numerator turned a neutral miss into an opposite-direction error. The [Tuya and Kodiak investigations](finance/foreign.md) establish specific tagging defects. All original grades stand.
* **Peer selection.** [Integra](https://www.sec.gov/Archives/edgar/data/917520/000091752025000017/iart-20241231.htm) reported 4.5% sales growth but a decline excluding the Acclarent acquisition and currency effects. Selecting a much smaller syringe company contributed to an incorrect switch from negative to positive. In contrast, [N-able](finance/peers.md) benefited from the change. [Par Pacific](https://www.sec.gov/Archives/edgar/data/821483/000082148326000005/parr-20251231.htm) faces refinery spreads while its gas-producing peers face different prices. No substitution within that thin pool could repair the mismatch.
* **Model extrapolation.** [Tyler](https://www.sec.gov/Archives/edgar/data/860731/000086073125000027/tyl-20250331.htm) grew subscription revenue by 20% during a shift to hosted software. Q3 and the alternative peers both indicated negative, while the company led on both Q1 measures. [ZoomInfo](https://www.sec.gov/Archives/edgar/data/1794515/000179451525000045/zi-20241231.htm) points to write-offs following operating changes. Replacing three peers did not restore the signal. Neither example requires a corrupted input to explain the miss.
* **Changes in market conditions.** [Hallador](https://www.sec.gov/Archives/edgar/data/788965/000110465926056375/hnrg-20260331x10q.htm) disclosed USD 22.6m lower delivered energy sales and 0.5m fewer MWh generated. [Albemarle](https://www.sec.gov/Archives/edgar/data/915913/000091591324000100/alb-20240331.htm) faced falling lithium prices. Such shocks can dominate persistence. A filing after the outcome cannot establish that an event was genuinely unforeseeable. That label requires contemporaneous public information and announcement timing. None of these errors was excused as an unavoidable surprise.

## Statistical interpretation

Use the same original outcome and the intersection of supported calls for every paired contrast. Report issuance over attempts, paired grades and unresolved observations separately. Accuracy is the fraction of exact matches. Balanced accuracy is the mean of three recalls. Macro F1 averages 2TP / (2TP + FP + FN) across the three classes. Missing denominators leave the affected aggregate undefined. Severe means opposite signs. In [metrics](metrics.csv), columns beginning with n, m and p before fp or fn describe negative, neutral and positive respectively. The nine matrix columns are actual class followed by forecast. A wrong sign can generate both a false positive for one class and a missed case for another.

| Reference | Balanced accuracy | Macro F1 | Positive false calls / misses | Negative false calls / misses |
|---|---:|---:|---:|---:|
| Annual v6, year then ending | 45.58% | 44.96% | 131 / 102 | 122 / 104 |
| Standalone Q3, following Q1 | 61.18% | 61.51% | 65 / 79 | 84 / 87 |

A win means only the candidate was right. A loss means only the reference was right. Pairwise gains are (wins − losses) / graded pairs. In an outcome gap, two identical predictions cannot separate methods. Bounding each differently predicted unresolved case at ±1 gives a range of possible changes across all issued pairs. The text-only deficit of 16 annual hits exceeds all 13 unresolved differences. The Q1 deficit of 25 exceeds 15. These bounds exclude calls never issued and do not repair selection bias.

The planned 95% paired percentile intervals use 5,000 whole-cluster resamples with seed 1102 by target, industry, origin and connected members separately. Link any groups sharing a target or an original or proposed peer, including transitive links. There are 365 distinct annual and 359 Q1 targets, collapsing to 61 and 58 connected groups respectively. Text comparisons have just 47 each. Of 276,396 Q1 baseline row pairs, 5,982 share a peer, 6,934 share any member, 9,628 share an industry and 48,977 share an origin. These categories overlap. [Dependence counts](overlap.csv) · [Year and industry contrasts](subgroups.csv)

The additional [crossed sensitivity](crossed.csv) independently resamples origin-year and component counts, multiplying their weights as in [Owen's crossed bootstrap](https://projecteuclid.org/journals/annals-of-applied-statistics/volume-1/issue-2/The-pigeonhole-bootstrap/10.1214/07-AOAS122.pdf). Repeat with industry instead of component. It illustrates residual common shocks. Neither six years nor the few components in the isolated studies justify precise tail estimates. Text-only linked intervals were −5.39 to 0.00 points annually and −6.50 to −0.84 for Q1. Allowing for year as well widened them to −7.55 to +1.43 and −8.32 to +0.59. This weakens any claim of a stable loss. It supplies no evidence of improvement. The many explored methods and slices have no multiplicity-adjusted discovery claim. We did not select a winner, refit cutoffs, fill missing outcomes, or tune against observed errors.

## How many pairs?

The relevant disagreement is **one correct and the other wrong**, with rate p. Two different wrong classes do not contribute. Following the [original approximation](../cycle-10/protocol.md) for two-sided 5% size and 80% power, the number of independent complete pairs for absolute difference d is the ceiling of

    (1.959964 × √p + 0.841621 × √(p − d²))² / d²

Use this approximation only for p ≥ d. It assumes stable discordance, independent pairs and a single prespecified contrast. The [paired-proportion reference](https://www.stata.com/manuals/pss-2powerpairedproportions.pdf) explains the dependence on discordant pairs. At these observed rates a three-point effect is arithmetically impossible for the partial earnings substitution, even with every discordance favoring it. The rates themselves may differ in future samples.

| Contrast at d = 0.03 | Correctness discordance | Independent completed pairs | Illustrative attempts with clustering and observed availability |
|---|---:|---:|---:|
| Cycle 10 acceleration, other population | 136 / 1,293 | 915 | Separate design |
| Annual group income where explicit | 21 / 715 | Unattainable at this rate | — |
| Q1 group income where explicit | 6 / 744 | Unattainable at this rate | — |
| Annual text peers | 66 / 581 | 989 | 1,881 |
| Q1 text peers | 81 / 619 | 1,139 | 2,034 |
| Annual combined | 75 / 574 | 1,138 | 2,191 |
| Q1 combined | 85 / 619 | 1,196 | 2,136 |

The last column assumes clusters of four and within-cluster correlation of 0.10 in paired correctness differences, giving a multiplier of 1 + 3 × 0.10 = 1.30. Divide again by observed paired grades / attempts, rounding up once. These assumptions are illustrative. The [225 planning scenarios](power.csv) include 1, 3 and 5 points and stronger clustering. Real ownership, shared peers and reporting years cross one another. Recruit multiple independent periods, check effect heterogeneity, reserve a separate primary comparison and repeat planning before registration. Five hundred is an acquisition target, with no guarantee of power, favorable direction or adequate independence.
