# Peer comparison at the third-quarter 2026 origin

The prospective review covers 13 targets and 45 issuers in seven purposively selected SIC groups. The 86 ordered comparisons use information filed by 12/12/2026. The original forecasts were registered for 13/12/2026. No future result or prior accuracy table entered the selection. The reviewer could see names, original group allocations and current-quarter disclosures. Blinding applies to outcomes. This is a test of sensitivity to economic classification, with predictive performance still unknown.

## What changed

| Two input peers | Calls / 13 | Original comparable slots on same cases | Selected A or B | Selected A | Direct product or customer link | Sets changed | Directions changed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Frozen original | 13 | 14/26 | 14/26 | 5/26 | 11/26 | 0 | 0 |
| Sales distance | 13 | 14/26 | 15/26 | 6/26 | 12/26 | 3 | 2 |
| Sales and asset intensity with fallback | 13 | 14/26 | 15/26 | 7/26 | 12/26 | 5 | 2 |
| Same, complete SIC only | 6 | 6/12 | 7/12 | 3/12 | 5/12 | 4 | 2 |
| Expert | 11 | 14/22 | 22/22 | 11/22 | 18/22 | 9 | 3 |
| Strict A only | 4 | 7/8 | 8/8 | 8/8 | 8/8 | 3 | 1 |
| Hybrid | 11 | 14/22 | 22/22 | 11/22 | 17/22 | 9 | 4 |

The A/B share in the gated sets follows from their eligibility rule. The six fully measured cases exclude entire SIC groups with a missing exposure. No exact distance ties occurred. For k of 1, 2 and 3, respectively, expert coverage was 12, 11 and 9 of 13, with 5, 3 and 3 changed directions. Hybrid coverage matched, with 5, 4 and 2 changed. The strict A-only sets covered 8, 4 and zero. No variant crossed from positive directly to negative or conversely. Unchanged labels can hide very different underlying comparisons.

- **MaxLinear.** [The filing](https://www.sec.gov/Archives/edgar/data/1288469/000128846926000061/mxl-20260930.htm) identifies outsourced chip production. On sales of $218.057m versus $126.459m and net income of $28.902m, growth was 72.43% and margin 13.25%. [AAOI](https://www.sec.gov/Archives/edgar/data/1158114/000143774926035282/aaoi20260930_10q.htm) and [solar-equipment firm Shoals](https://www.sec.gov/Archives/edgar/data/1831651/000183165126000123/shls-20260930.htm) gave gaps of −13.22 and +7.51 points. Replacing Shoals with [data-centre connectivity supplier Astera](https://www.sec.gov/Archives/edgar/data/1736297/000173629726000045/alab-20260930.htm) yielded −68.15 and −3.55, changing neutral to negative. The scorecard still judges MaxLinear against AAOI and Shoals.
- **Twilio.** [Carrier fees pass through at cost](https://www.sec.gov/Archives/edgar/data/1447669/000144766926000110/twlo-20260930.htm). [Bandwidth](https://www.sec.gov/Archives/edgar/data/1514416/000151441626000082/band-20260930.htm) discloses a matching mechanism, though at smaller scale. The review found only one qualifying analogue. The original Roblox and CoreWeave comparison was neutral. Automated selection with two produced negative, while the economic filters abstained. [Choice Hotels](https://www.sec.gov/Archives/edgar/data/1046311/000104631126000033/chh-20260930.htm) also lacked two analogues because hotel ownership and timeshare credit differ from fee income.
- **Workiva.** The expert set gave −0.94 and +15.57 points with [Vertex](https://www.sec.gov/Archives/edgar/data/1806837/000110465926123357/verx-20260930x10q.htm) and [Appian](https://www.sec.gov/Archives/edgar/data/1441683/000144168326000061/appn-20260930.htm). Hybrid used [Rapid7](https://www.sec.gov/Archives/edgar/data/1560327/000156032726000050/rp-20260930.htm) and [Freshworks](https://www.sec.gov/Archives/edgar/data/1544522/000154452226000172/frsh-20260930.htm) for +11.54 and +2.71. None of the four counted as a primary match. A positive hybrid call is fragile.
- **Natera.** [RadNet](https://www.sec.gov/Archives/edgar/data/790526/000162828026072345/rdnt-20260930.htm) and [Fortrea](https://www.sec.gov/Archives/edgar/data/1965040/000162828026068248/ftre-20260930.htm) gave +23.74 and −7.91 points. [BillionToOne](https://www.sec.gov/Archives/edgar/data/2070849/000207084926000082/blln-20260930.htm) and [Guardant](https://www.sec.gov/Archives/edgar/data/1576280/000157628026000044/gh-20260930.htm) gave −7.60 and +2.61. Both labels were neutral. [Natera](https://www.sec.gov/Archives/edgar/data/1604821/000162828026071145/ntra-20260930.htm) and Guardant describe competitive litigation. [CLEAR](https://www.sec.gov/Archives/edgar/data/1856314/000185631426000055/you-20260930.htm) identifies Delta and Alaska as distribution partners. Reused targets, shared peers and commercial links preclude independent-trial interpretations.

## Evidence and interpretation

Read [the decision rubric](rubric.md) and [implementation plan](design.md) first. The corresponding UTC and SHA-256 files record local order only. The profiles and ordered decisions were locked before computing alternative calls. A reviewer can disagree about the boundary between an adjacent enterprise subscription and a true peer. Regional demand, contractual revenue mix, acquisition effects, cyclicality, loan pricing, supplier contracts and common control are incompletely measured. No shared consolidated operation was established here. These disclosures cannot rule out undisclosed relationships. Profile judgments about capital or demand transmission are inferences.

- [review.json](review.json) has issuer, pair, case, call and summary records. CIKs are string keys and codes are local aliases. Revenue, net income, assets, PP&E and liabilities are in USD. FY sales are the original 2025 selection amounts with filing links. Current income and comparative revenue refer to the three months ending 30/09/2026 and 30/09/2025, respectively. Balance sheet positions are at 30/09/2026. Gaps are percentage points. Missing data is null. An abstention has no label, unlike neutral. Original outcome CIKs and horizon are retained on every row. Original deadlines apply, with no scheduled action.
- [evidence.json](evidence.json) retains local SEC receipt URL, filing and retrieval dates, digest and iXBRL facts, contexts, dimensions and USD amounts. The linked originals supply narrative detail via the search anchors in [profiles.psv](profiles.psv). One material revenue measure is identified for 43/45 firms. It may represent segment, product, payer, sales channel or geography. These measures overlap conceptually and cannot be added across firms. Equator and CLEAR describe predominant products without precise weights. Short filings can omit recognition and customer detail. No missing policy is assumed ratable. Jones reports $471,000 on the income statement and a lower-precision $0.5m elsewhere. The original statement amount is preserved.
- Net PP&E is available for 40/45 including the combined finance-lease field where necessary. Missing standard coverage for Equator, Xenia, NVR, Pulte and Fortrea does not imply asset-light operations. Inventory, owned land, operating leases, investment real estate and capitalized software complicate interpretation. Liabilities / assets is a broad claim on assets including unearned revenue. It is available directly for 41/45, excluding Southwest, Delta, JetBlue and Alaska. Debt, lease and liquidity tags in the evidence may overlap or differ by presentation and precision. They are never summed or substituted for total liabilities. Credit capacity and ownership are not exhaustively established.
- [decisions.psv](decisions.psv) orders accepted names within each target. [checks.json](checks.json) retains common-case denominators, cross-company disclosures and coverage. Narrative evidence includes operating stage, costs, gross versus net recognition, concentrated ownership, funding and supply risks when disclosed. Numerical stability measures are descriptive, conditional on this small convenience sample and the original prediction method.

## Offline verification

In this directory run the two commands below. The first compares all 45 quarter inputs against the original archived inputs and separately checks all 13 original labels and both gaps. The second rechecks 247 method rows, including abstentions, using decimal arithmetic and verifies candidate universes and outcomes. Add `--originals` to both for a byte-hash check, fresh iXBRL extraction and narrative anchor verification against the previously saved SEC 10-Q originals. The default requires only the research archives. No network or application access is performed.

```sh
python3 -B reproduce.py
python3 -B verify.py
```

The supplementary FY 2023 grouping is a separate exercise described in [historical-design.md](historical-design.md). It cannot revise the locked prospective decisions.

## Historical supplement H1

Only the coordinator’s sanitized FY 2023 business disclosures from four SICs were reviewed. [Historical sources](historical-sources.csv) contains the 29 filing URLs, dates, original and passage digests. The reviewer verified the 29 supplied passage digests against this manifest. The complete historical filings and retrieval receipts belong to the coordinator’s collection. [Decision notes](historical-notes.psv) include locator phrases and bilingual reasons. [Eligibility](historical.csv) is the compact output for the separate historical calculation. The dates and hashes are local records. There is no historical prediction or performance field here.

| Economic subgroup | Issuers | Other eligible issuers per member |
| --- | ---: | ---: |
| Well completion | 4 | 3 |
| Vehicle powertrain | 4 | 3 |
| Payment processing | 4 | 3 |
| Oilfield water | 2 | 1 |
| Full truckloads | 2 | 1 |
| Less-than-truckload | 2 | 1 |
| Asset auctions | 2 | 1 |
| Excluded | 9 | 0 |

At most 12 of the 29 firms can have two eligible peers inside this frame. Target status, valid original data, registered candidate eligibility and fixed outcome availability can lower actual coverage. Membership in the same group does not imply identical margins. For instance, Allison has stronger commercial vehicle exposure than the light vehicle component firms. The two freight subgroups remain separate because contract truck utilization and the density of a terminal network react differently to the same demand shock.

Run `python3 -B historical_check.py` to reconstruct the compact table and verify its identity. Supplying the path to the coordinator’s sanitized directory as the sole argument also checks every passage digest and its search terms. No later observation is needed.
