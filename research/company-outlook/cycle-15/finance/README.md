# Financial feasibility review

15/12/2026 · [Design](design.md) · [Earnings evidence](#can-the-rule-warn-of-a-decline) · [Inventory and orders](inventories.md) · [Investor and simulation checks](recheck.md) · [Replay](#replay)

**Keep v6 and all 2,111 forecasts intact.** The two proposed measures answer different questions. The earnings rule could change a dollar estimate without warning of a decline. The inventory measure often moves with sales, and the reviewed disclosures did not tie contractual revenue to the delivery of particular goods. Both require independent new evidence. Neither justifies a change to the annual peer model.

| What could be checked before seeing another outcome | Finding | Consequence |
|---|---|---|
| Does restoring repeated costs change the direction of earnings versus carrying adjusted EPS? | It changed the amount on all 15 beverage inputs. Direction changed twice, with just one additional warning. | Require enough actual declines and test missed declines separately from average error. |
| Can tagged contractual revenue identify stock meant for the following Q1? | [32 overlaps across 16 issuers](contracts.csv). None of those notes quantified how much September finished stock was already committed for the following Q1 or the full following year. | Leave the link unknown. Review order terms and production evidence before drawing a conclusion about unsold stock. |
| Could a real user assign the new signals the meaning of v6? | The targets are single-company diluted EPS and operating margin. v6 compares sales growth and net margin with other companies. | No substitute grades, automatic override or pooling. |

All examples were already accessible in prior research. The finance review is independent of development. It provides no independent outcome sample, time authority, primary custody or statistical validation. No data from the live application was used.

## Can the rule warn of a decline?

The [original earnings protocol](../../cycle-14/earnings/protocol.md) uses the first public annual earnings reconciliation. Its next fiscal year has already begun. Express amounts as signed US cents per consolidated diluted share. Set G to reported GAAP earnings and A to adjusted earnings at origin. Take the signed sum of the disclosed restructuring and productivity lines, including the specified mixed lines, net within the family. Use the current sum R only if both adjacent originals show a nonzero sum with the same sign. Otherwise use R = 0 when both bridges are complete. The narrow estimate U equals A − R. A positive add-back reduces the estimate and a negative exclusion restores a gain. Keep the signed all-family comparison separate. These are mechanical carries of past earnings, distinct from company guidance.

A missing comparable bridge makes U unavailable. Reconcile per-share endpoints within a half-cent per printed amount including both endpoints. Leave rounding differences unallocated. Zero rounded cents or verified absence in a complete bridge means no observed exclusion. Verify periods, splits, claimant, currencies, discontinued operations, tax basis, diluted denominator and business continuity before accepting either input or output. Use the same basis through time. No simple annualization of a 53-week year, substituting a later comparative column or inferring the original share base from a restatement. In a loss year, check whether dilution differs between reported and adjusted earnings. An incompatible basis remains ungraded.

### What the inputs alone tell us

For an up-to-down change, R must exceed A − G when A > G. Equality leaves the result flat. More generally an additional warning is possible precisely when U < G ≤ A. The opposite condition A < G ≤ U removes a warning. An eventual reported Y below G is a missed decline if U ≥ G. A strictly positive direction on a decline is a severe reversal. A forecast below G when Y ≥ G is a false warning. Track these counts for U, A and G on identical cases, preserve ties, and show withheld attempts separately.

| [FY2020–24 annual inputs](bridges.csv) | Usable | Amount changed | Direction changed | New downside warnings | Largest possible mean error improvement |
|---|---:|---:|---:|---:|---:|
| Coca-Cola | 5 | 5 | 1 | 0 | 4.8¢ |
| PepsiCo | 5 | 5 | 0 | 0 | 24.4¢ |
| Keurig Dr Pepper | 5 | 5 | 1 | 1 | 17.6¢ |
| All three | 15 | 15 | 2 | 1 | 15.6¢ |

Only [Keurig Dr Pepper FY2021](https://www.sec.gov/Archives/edgar/data/1418135/000141813522000004/ex991-keurigdrpepperreport.htm) crossed below reported earnings, from 160¢ to 140¢ versus G of 150¢. [Coca-Cola FY2021](https://www.sec.gov/Archives/edgar/data/21344/000002134422000004/a2021q4earningsreleaseex-9.htm) moved from 232¢ to 225¢, exactly G. No other origin crossed. This explains a structural limit in the [earlier history](../../cycle-14/earnings/README.md). Given five actual declines and only one downward estimate, four or more misses were inevitable. Even a smaller average error would leave that limit in place. No new outcomes were checked.

In the separate [FY2013–19 stress history](limits.csv), 15 of 21 inputs support the calculation. Six lack a comparable pair of reconciliations. Of those 15, 11 change the estimate and just one adds a warning. Three estimates indicate a decline including warnings already present in A. These are input counts. The older study had 14 usable outcomes, because an outcome can remain missing even after an input qualified. The three surviving issuers and predecessor history cannot identify a population distribution.

### An exact bound for missing pairs

With both estimates fixed, the absolute-error benefit B = |A − Y| − |U − Y| satisfies −|A − U| ≤ B ≤ |A − U| for any finite Y. This follows by applying the triangle inequality in both directions. Individual absolute errors may grow without bound, but their difference is bounded for a fixed pair. Sum the observed benefits and add or subtract the sum of |A − U| for the unresolved pairs, then divide by the total number of pairs. This is the full range compatible with those missing outcomes, assuming each would be economically comparable in the same share units. Outcomes unknowable because the underlying business changed remain excluded from the graded analysis. The bound is a sensitivity, never an imputation. It cannot be applied where a comparable pair of estimates was never possible. The same calculation can compare U against G using |G − U|.

The [15 known adjustments](limits.csv) sum to 234¢ in absolute value. A [5¢ average target](scale.csv) would use about 32% of the theoretical maximum across all 15. It is impossible for Coca-Cola alone on those inputs. Even a large sample cannot overcome a ceiling below the target. A single stock split could alter a pooled cents metric without changing economics. Freeze each case in its original diluted share units, adjust the later observation to that basis only when verified, and show a secondary scaled sensitivity for positive G. Keep near-zero and loss cases in the cents analysis and show their count. Do not divide by zero.

Use 1¢, 2¢ and 5¢ only as design sensitivities. Before selecting a target, determine the smallest change that would materially alter the intended user decision, compare it with rounding and a blinded multi-industry distribution of the available adjustment size, and define tolerable missed and false declines separately. A blinded reviewer can report pooled adjustment ceilings, the fraction of inputs that change direction and the variance of paired errors under an agreed mask, without disclosing a performance ranking. These three issuers supply no defensible universal threshold or estimate of future volatility. If the adjustment is absent and both values are available, the tied case stays in the denominator. Do not recruit solely where a warning can change.

## Tax, timing and share checks

The [six first annual releases](shares.csv) each reconcile the reported, adjusted and family cents to the disclosed diluted denominator within half a cent using the published million-dollar amounts. This checks rounding consistency. Confirm share eligibility, split bases and any allocation to participating securities independently at each future origin. Values below are USD millions except shares in millions and EPS in cents.

| Filing pair | Recurring family after tax and other claims, FY2023 | Diluted shares | Family cents FY2022 → FY2023 | G and A in FY2023 | U less G |
|---|---:|---:|---:|---:|---:|
| Coca-Cola [2022](https://www.sec.gov/Archives/edgar/data/21344/000002134423000005/a2022q4earningsreleaseex-9.htm) · [2023](https://www.sec.gov/Archives/edgar/data/21344/000002134424000004/a2023q4earningsreleaseex-9.htm) | 191 − 48 = 143 | 4,339 | 2 → 3 | 247 and 269 | +19¢ |
| PepsiCo [2022](https://www.sec.gov/Archives/edgar/data/77476/000007747623000009/q420228-kxexhibit991.htm) · [2023](https://www.sec.gov/Archives/edgar/data/77476/000007747624000010/q420238-kxexhibit991.htm) | 446 − 1 − 96 − 1 = 348 | 1,383 | 24 → 25 | 656 and 762 | +81¢ |
| Keurig Dr Pepper [2022](https://www.sec.gov/Archives/edgar/data/1418135/000141813523000002/ex991-keurigdrpepperreport.htm) · [2023](https://www.sec.gov/Archives/edgar/data/1418135/000141813524000006/ex991-keurigdrpepperreport.htm) | (35 − 9) + (259 − 63) = 222 | 1,408.4 | 21 → 16 | 155 and 179 | +8¢ |

* **Coca-Cola.** The FY2023 reconciliation labels 164 of productivity costs and 27 of severance as restructuring. Under a separate line, other items also include 50 of US manufacturing restructuring, after 36 a year earlier. A line-only rule misses part of the economic category. The company gives no separate after-tax EPS for that component in this table. Leave it unallocated. Define how to handle such incomplete separations before any future test.
* **PepsiCo.** The 2019 program had already been extended through 2028 at the FY2023 release. The operating adjustment included 446, offset by 1 in pension income. Deduct tax of 96 and 1 attributable to outside interests to reach the parent share. Cash paid for restructuring was 434. A charge, the after-tax income effect and cash paid in a period measure different things. The earlier 53-week year and the mixed impairment line complicate comparisons.
* **Keurig Dr Pepper.** FY2022 includes 9¢ of combined restructuring and integration and 12¢ of productivity. FY2023 combines 2¢ for a CEO transition and related changes with 14¢ of productivity. Keep the two lines in one category under the frozen rule but flag the different events. Projecting an identical cash requirement from this match would be unjustified.

[SEC staff interpretations 100.01–100.03 and 102.11](https://www.sec.gov/rules-regulations/staff-guidance/corporation-finance-interpretations/non-gaap-financial-measures) support checking recurring cash costs, consistent treatment of gains and losses, and tax effects. [Laurion (2020)](https://ideas.repec.org/a/eee/jaecon/v70y2020i1s0165410120300355.html) reports persistence in special items among companies using non-GAAP reporting. [Dechow, Loh and Wang, appendix §20](https://business.columbia.edu/sites/default/files-efs/imce-uploads/ADP/Dechow%20Loh%20Wang%2007.10.2023.pdf#page=65) describe weak persistence and the finite nature of some programs. These findings can coexist. An issuer may repeatedly undertake new projects while the dollar amount remains unpredictable. Neither study validates the full-dollar two-year rule here. Issuers choose their own adjusted definitions and can have incentives to emphasize them. Keep GAAP alongside each reconciliation.

## Replay

From the repository root run these read-only checks against the saved tables. They recreate missing derived files inside this folder only. Existing files must match byte for byte. No web access, application, runtime databases or settings are used.

```bash
./.venv/bin/python -B research/company-outlook/cycle-15/finance/audit.py
./.venv/bin/python -B research/company-outlook/cycle-15/finance/cases.py
./.venv/bin/python -B research/company-outlook/cycle-15/finance/ratios.py
```

To re-extract the single obligations tag, append `--archives` to the first command on the original research host. This checks the hashes and issuer IDs of the 378 prior public Company Facts archives listed in [Cycle 13 receipts](../../cycle-13/receipts.csv) for the already exposed selection. It checks the exact original filing and both September dates. The ordinary replay starts at [the extracted field](rpo.csv). The [source observations](tax.csv) and [manual judgments](notes.csv) have to be independently reviewed against the cited originals for a fresh verification. The scripts test the arithmetic and joins.

The first filing metadata come from [Cycle 14 input facts](../../cycle-14/facts.csv) and [annual exhibits](../../cycle-14/earnings/annual.csv), with [family codes](../../cycle-14/earnings/items.csv). Only the corresponding input years through FY2024 enter the checks. Historical files contain subsequent years as well, so the analysis cannot provide blind validation. Times in source CSVs use ISO and UTC. This review read original SEC texts and the linked literature on 15/12/2026 during the UTC morning. The review does not establish the first dissemination time on every newswire. Current web text was inspected directly. No new archive of those HTML files was created. Machine-readable hashes for the exposed SEC data and annual exhibits are the prior captures, distinct from this reading.
