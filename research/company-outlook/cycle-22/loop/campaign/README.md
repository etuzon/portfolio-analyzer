# Company Outlook research campaign · 17/12/2026

**Paused after Cycle 28. No model change.** Independent QA passed the debt study. The Director retired that approach and ranked the pricing study first. The controller recorded six consecutive cycles without qualifying progress against a limit of three. The earlier authorization covered the Cycle 27 pause. The new [Director decision](../results/cycle-28.zip) expressly requires separate clearance before another study. No checkpoint is running. The saved Cycle 29 question is a conditional recommendation.

| Cycle | Evidence and decision | Matched prediction result |
|---|---|---|
| [28 · Refinancing and available liquidity](28.md) | Two disclosed debt schedules and an intervening credit agreement supported a case audit. Neither firm had a provable funding gap or provable coverage. Retire the additive warning. | Zero direct liquidity grades. Both fallback decisions missed both serious declines, as did Combined and Pressure. No change in alerts or detections. |
| [29 · Pricing power and incremental returns](29.md) | Protocol recorded. The Director requires comparable realized prices, volumes, mix, costs and incremental capital. | Not run under the new pause. No result. |
| [30 · Operating leverage and earnings sensitivity](30.md) | Protocol and [calculation](sensitivity.py) prepared. Arithmetic checked on synthetic records only. | Not run under the new pause. No result. |

The [independent review of all cycles](independent/review.md) assesses the objectives separately. The [first 22 cycles](../comparison-history.md) and [Cycle 27 correction](../results/cycle-27/verification.md) give the earlier comparisons. The original verdicts for Cycles 23–27 remain rejected. Cycle 27's guidance rule exchanged one detection for another on ten exposed decisions. That sample contained no serious transitions. The two selected serious events below cannot be pooled with those ten decisions.

**Limit on the proposed pricing comparison.** Both operating screens are quiet in the [protocol](29.md), and both pre-existing failure labels in the [conditional references](29-data.md) are zero. If those labels stand, both screens already score two out of two. An economic reconciliation could explain how pricing affected returns, but this sample cannot establish a strict gain in correct classifications. No new grade was sought. Any future predictive study would need separate authorization and comparable observations with room to improve.

## What the debt documents changed

The decision was 12 December of each origin year. The test compares principal due through the end of the following year with cash and undrawn commitments accessible to the borrower at each due date. To verify a shortfall, even the upper bound on accessible resources must fall short. A verified absence of a gap requires sufficient minimum resources throughout or no qualifying principal. Otherwise the evidence is unknown and the policy retains Pressure. No live warnings changed.

| Issuer | Evidence at cutoff, USD millions | Annual operating margin change | Added warning |
|---|---|---:|---|
| Beasley Broadcast, 12/12/2021 | [Secured notes](https://www.sec.gov/Archives/edgar/data/1099160/000119312521321590/d164391d10q.htm) of 300 matured in 2026. The annual 25.875 coupon was interest. The first installment on the separate [USD 10 million PPP loan](https://www.sec.gov/Archives/edgar/data/1099160/000119312521071448/d149850dex101.htm) and borrower access to September group cash of 48.142 were unresolved. | [−19.451 pp](https://www.sec.gov/Archives/edgar/data/1099160/000119312523080428/d333750d10k.htm) | None |
| Stoneridge, 12/12/2023 | The [02/11/2023 agreement](https://www.sec.gov/Archives/edgar/data/1043337/000104333723000061/sri-20231102xexx101fiftham.htm) removed the June 2024 revolver maturity. The [Suzhou borrowing](https://www.sec.gov/Archives/edgar/data/1043337/000104333723000056/sri-20230930.htm) of 2.055 remained separate. Holding September drawings and letters fixed gives 275 − 183.918 − 1.586 = 89.496 of nominal space. The evidence did not establish the amount drawable and transferable to Suzhou. | [−1.357 pp](https://www.sec.gov/Archives/edgar/data/1043337/000104333725000012/sri-20241231.htm) | None |

Both operating results crossed from profit to loss. The annual reports appeared 470 and 447 days after the decisions. Neither policy generated an actionable warning, so those intervals measure time to publication only. The last annual trend warned on both, and v7 flagged only Beasley. Selecting two known misses rules out an estimate of false alarms or general effectiveness. An additive rule can never reduce Pressure’s false alarms on identical rows.

QA confirmed a material documentary finding. The controller counted 11 new source fingerprints, including already studied filings. This is a count against the controller's stored source keys. It does not establish 11 independent discoveries. The exhausted hypothesis earns no progress under the controller rule. Executable transfers were unverified, even though some transfers were contractually permitted. QA pinpointed the Stoneridge liquidity contingency on MD&A page 35. Full date-filtered filing inventories were unavailable, leaving a risk of omitted disclosures. The [archive](../results/cycle-28.zip) preserves the complete objections, assumptions, evidence and Director decision.

## Controls and verification

- Research and independent QA ran in separate GPT-6.3 Astra Max sessions with 51 and 43 recorded web actions. The Director used GPT-6.3 Astra High and the supplied record only. A web action alone does not verify a fact.
- The controller updated both backlog entries. The previous five archive exports remained byte-identical. The Cycle 28 archive SHA-256 is `5f20d327744714121f5ae25bc3f0ab57792a18f708b5e1c9725d9874e53ca207`.
- From the loop directory, run `python3 -B campaign/audit.py` to reproduce [the control counts](controls.txt), and `python3 -B -m unittest discover -s tests` for the 42 isolated controller tests. The [synthetic sensitivity checks](check_sensitivity.py) use the repository Python and NumPy. No model code returned by a research session was executed.
- Zero prospective observations. Preserve v6, every original forecast and its ordering, all 2,111 pending cases, the separate supplement and protected evidence. The [custody protocol](../../../cycle-13/handoff.md) starts the FY2026 original-report window on 01/01/2027. No collection, scheduling, registration, grading or settlement was initiated.
