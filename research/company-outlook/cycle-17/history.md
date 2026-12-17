# Why Cycle 17 changed the question

15/12/2026 · [Research report](README.md) · [Original objectives](request.md) · [Cumulative review through 15](../cycle-16/history.md) · [Original validation contracts and order](../cycle-12/history.md)

The archive contains overlapping issuers, dates and control groups. These are separate comparisons. They cannot be added together as trials. The older findings below are as published. New source corrections are isolated in [the filing review](forensics.md).

| Cycle | What failed or survived | Consequence for this study |
|---|---|---|
| [1](../README.md) | Annual v6 got 41/92, behind the 45 neutral calls. Coverage was about 7%. | Retain attempts and unknowns. No projection to all listed businesses. |
| [2](../cycle-2/README.md) | Margin confirmation reached 179 vs 171/337. The advantage was smaller than three points and uncertain. | Compare against simple company trends and keep guidance separate. |
| [3](../cycle-3/README.md) | Cash confirmation 211/414 beat v6 at 197 but lost to repetition at 218. Six groups had sales issues. | Check revenue scope against the face of the statements. Test cash as an outcome itself. |
| [4](../cycle-4/README.md) | Profitability-matched peers got 144 vs 149/347 for sales matching. Related companies distort independence. | Keep peer identities fixed. Link common issuers before resampling. |
| [5](../cycle-5/README.md) | A cash veto fixed 17 calls and spoiled 16. | Count both directions of each switch, including the severe ones. |
| [6](../cycle-6/README.md) | Another margin veto fell to 17 vs 20/38. Changes in ownership prevented clean comparisons. | Check sale disclosures, missing results and the limits of fresh quarterly signals. |
| [7](../cycle-7/README.md) | Q3 beat nine months 383 to 347/676 for the next Q2. The ranking changed within the current year. | Separate a residual quarter from the whole year. |
| [8](../cycle-8/README.md) | Adding quarterly growth and margin to v6 reached 346/744. Q3 alone got 458. A mixed result often concealed a wrong component. | Test a single operating event. |
| [9](../cycle-9/README.md) | Within-day filing order mattered in 23 histories. The earlier Q1 tests had only seven and nine independent groups by the linkage rule. | Preserve timestamp order and inspect group dependence. |
| [10](../cycle-10/README.md) | Acceleration lost 702 to 716/1,293 against Q3. Published comparatives can reveal outcomes. | Use exposed records for discovery only and segregate external evidence. |
| [11](../cycle-11/README.md) | Of 429 foreign calls just 210 could be mechanically scored. There were at most 46 disjoint groups. Profit definitions varied. | Keep foreign statement studies separate, in original units. |
| [12](../cycle-12/README.md) | Original statements changed 13 inputs without changing 14 directions. Requiring another roster cut the future-year panel to 133. | Keep first reports, record slips and follow companies that disappear. |
| [13](../cycle-13/README.md) | For the company's operating change, quarterly repetition got 195/509 against the annual 215 on that earlier classification. Debt definitions differed. | Retain an annual control and separate credit stress from margin pressure. |
| [14](../cycle-14/README.md) | Q3 still led on full future peer years. Three-year net margin smoothing got 99/225 vs 133 for Q3. Expense adjustments could worsen EPS. | Keep signed earnings, cash and margin targets distinct. Avoid blanket add-backs. |
| [15](../cycle-15/README.md) | Removing recurring costs changed 2/15 directions. None of 32 contract disclosures tied the goods quantitatively to Q1. Archive exclusions left one consecutive 10-K issuer. | Test real backlog amounts and timing. Do not infer conversion from balances. |
| [16](../cycle-16/README.md) | v7 gave up accuracy across every wholly future period. Inventory deserved investigation, with little independent evidence. | Freeze a separate absolute warning. Try to disprove the most appealing results. |

## Cycle 16 in its own units

The established three-way question compared revenue growth and net margin with named peers. A positive or negative result required both components beyond the respective one-point and half-point bands, otherwise the result was mixed. [The exact rules and experimental v7](../cycle-16/protocol.md) and [the model](../cycle-16/model.py) remain unchanged.

| Peer comparison | Same grades | v6 correct | Q3 | Nine months | v7 |
|---|---:|---:|---:|---:|---:|
| Next wholly future Q1 | 744 | 304 | 458 | 410 | 442 |
| Year in progress | 723 | 333 | 517 | 600 | 601 |
| First full year | 500 | 195 | 275 | 249 | 255 |
| Second year alone | 296 | 125 | 137 | 128 | 127 |

The most consequential finding came from [putting both labels on the same 479 records](../cycle-16/finance/replay.csv). Of 190 operating declines beyond half a point, 109 lacked a negative peer outcome. Of 138 negative peer outcomes, 57 lacked that operating decline. A perfect peer classifier could still miss more than half the operating declines. This motivated the new target. Historical v6 and v7 negative calls can be scored as alarms for it, but the resulting accuracies cannot replace this table.

Cycle 16 also showed that inventory relative to sales saved 22 net misses with one extra false alarm in 324 exposures. On 32 disjoint decisions it saved just one. Replaying these same 324 rows in Cycle 17 contributes zero new independent tests. The new work is in stage-specific and alternative indicators, original statement checks, cross-company failures and an independently run geographic challenge. The latter is public history and has now been seen.

The [prior prospective criteria](../cycle-14/prospective.md), [custody restrictions](../cycle-13/handoff.md) and [live validation contract](../../../.agents/skills/company-outlook-model/SKILL.md#prospective-validation) remain in force. No result was checked on a pending registration. No protected observations were accessed.
