# Cycle 27 · Handling a missing sales outlook

17/12/2026 · Documentation correction for independent review. The original [cycle archive](../cycle-27.zip) remains rejected. This note addresses the two objections in its qa.json. It preserves the [test design](protocol.md), [original hand grades](signals.csv), exclusions, and negative recommendation. No new search, refitting, change to warnings or forecast credit.

## Reading the evidence in order

For each issuer and 12 December cutoff, consider only the same year's consolidated nominal sales guidance in USD, in a common scale. Review original releases, intervening updates, dates and changes of perimeter first. A lower number qualifies only against the immediately preceding comparable public forecast. The human reviewer must document each comparison. The calculation cannot infer continuity from silence.

| Tag | Required evidence and effect |
|---|---|
| initial | First verified eligible range. If prior coverage was incomplete it only establishes a baseline. |
| notice | An interim communication leaves the prior range untouched without reaffirming it. It cannot fill a required quarterly slot. |
| omitted | A required publication was checked and contains no eligible sales outlook. A clean raise is permanently ineligible. Retain the last reference only for an independently linked comparison. |
| unresolved | A source or intervening revision is unverified, the basis cannot be matched, or contradictory figures lack a reliable reference. Clear the reference. A later verified range starts a new series. |
| reset | A verified new range on a different basis. Never compare across the break. The new range can anchor a subsequent comparison. |
| range | Verified comparable numerical successor, with no missing step. After an omission, a range without proof linking it to the saved reference only establishes a new baseline. |
| linked | A numerical successor affirmatively connected to the immediately preceding verified reference on the same basis, including across a documented omission. No intervening superseding outlook. |
| same | Express reaffirmation of that exact eligible range. After an omission require the same evidence of linkage as for linked. |
| withdraw | Express suspension or withdrawal tied to a verified eligible predecessor, with affirmative linkage after an omission. A generic withdrawal of an unrelated metric is ineligible. |

## Review-only calculation

This text replaces the draft's ambiguous gap handling. Do not execute it. Supply chronological triples with nonnegative integer endpoints in the same exact unit, a point repeated twice, and None for both endpoints on nonnumeric steps. The covered flag requires the full initial and quarterly chain, including all interim updates. A documented adverse step survives later uncertainty, a reset or restoration. Compare twice the midpoint to avoid rounding. Unknown G falls back to Pressure only when both original controls exist.

```python
def guidance_revision_v1_documented(base, pressure, steps, covered):
    first = last = None
    omitted = adverse = raised = False
    clean = covered is True
    for kind, lo, hi in steps:
        if kind == "notice":
            continue
        if kind == "omitted":
            clean, omitted = False, True
            continue
        if kind == "same" and last is not None:
            omitted = False
            continue
        if kind == "withdraw" and last is not None:
            adverse = True
        if (kind not in ("initial", "reset", "range", "linked")
                or type(lo) is not int or type(hi) is not int or not 0 <= lo <= hi):
            clean, last, omitted = False, None, False
            continue
        value = lo + hi
        if kind == "initial" and first is None:
            first = value
        elif last is not None and (kind == "linked" or (kind == "range" and not omitted)):
            adverse = adverse or value < last
            raised = raised or value > last
        else:
            clean = False
        last, omitted = value, False
    g = 1 if adverse else (0 if clean and raised and last > first else None)
    valid = type(base) is int and base in (0, 1) and type(pressure) is int and pressure in (0, 1)
    return g, (None if not valid else (pressure if g is None else g))
```

## Static checks

Point forecasts in the same units. The first four examples use two quiet controls and incomplete coverage.

| Sequence | G | Simulated warning | Reason |
|---|---:|---:|---|
| initial 100, omitted, linked 90 | 1 | 1 | The doubled midpoint falls from 200 to 180. |
| initial 100, omitted, range 90 without linkage | unknown | 0 | No proven link across the omission. |
| initial 100, unresolved, linked 90 | unknown | 0 | No valid predecessor remains. |
| initial 100, reset 90 | unknown | 0 | Different basis. |
| initial 100, omitted, linked 110, Pressure 1 and Combined 0 | unknown | 1 | The omission prevents a clean raise even if coverage was marked complete. |
| initial 100, range 90, unresolved, reset 120, both controls quiet | 1 | 1 | The earlier verified cut persists. |
| initial 100, withdraw, either control missing | 1 | unknown | A guidance observation alone cannot reconstruct a benchmark. |

## Mapping to the archived disclosures

The following numbers are one-based evidence positions in the original evidence.json. Dates use day/month/year. All midpoints are USD millions.

* **BorgWarner 2020, 1–7.** The conflicting January highs are unresolved. The 13/02/2020 release establishes a verified baseline at 9,912.5. The 24/03/2020 reassessment is a notice. It promised an update without changing or withdrawing the range. The 06/05/2020 comparable range at 7,625 is the first cut. June transaction projections are outside the chain. The August raise and October Delphi reset leave the May warning intact.
* **Martin Marietta 2020, 8–11.** Initial range, May withdrawal, then omitted eligible ranges at Q2 and Q3. The withdrawal stands.
* **Vulcan 2020, 12–15, and 2024, 37–40.** Each required outlook omitted an eligible consolidated sales range. The 2020 general withdrawal has no eligible predecessor. Shipment, pricing and EBITDA guidance cannot replace it.
* **Allison 2020, 16–20.** Initial range, 27/03/2020 withdrawal, Q1 confirmation without a new range, omitted Q2 outlook, Q3 restored baseline. The withdrawal remains effective.
* **Garrett 2020, 21–25.** The initial constant-currency guidance and its withdrawal are outside scope. No eligible range at Q1 or Q2. The Q3 outlook is unresolved. Both Garrett years lack comparable annual operating grades and incumbent decisions.
* **Other 2024 cases, 26–36 and 41–60.** Martin Marietta resets at the BWI inclusion before the August cut. American Axle explicitly compares November with the prior range. Allison's complete series ends above its initial midpoint. Garrett cuts in July but remains excluded. Knife River lacks comparable acquisition scope and cannot qualify as a clean raise. PHINIA's low-end commentary leaves the July range in place before October's cut.

These corrections address the reproducibility of the written rule only. Nothing in the existing record demonstrates a change to any hand grade. The historical counts come from the archived classifications. The calculation above has not been run.
