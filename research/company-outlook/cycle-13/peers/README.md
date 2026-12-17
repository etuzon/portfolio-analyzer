# Where the original industry and size matches hold up

**Three of the 12 reviewed groups have two economically usable peers.**
Rail, water and mining each require at least one qualification. None has two
close peers. Keep the original outcomes and peer baskets. Withhold an
economic interpretation based on two peers for the other nine groups.
The pending forecasts remain exactly as issued.

The [protocol](protocol.md) and [sample](sample.csv) were fixed before
opening the filings. These are 12 deliberately varied strata draws across
11 SICs, with different selection probabilities. They cannot estimate
acceptance across the 64 groups or any forecast's chance of success.
The [SEC describes SIC](https://www.sec.gov/search-filings/standard-industrial-classification-sic-code-list)
as a business classifier also used to assign filing reviews. Two companies
in one code need not compete or face the same earnings cycle.

| Original comparisons | Close A | Conditional B | Exclude X | Unresolved U |
| --- | ---: | ---: | ---: | ---: |
| US-form, six groups | 1 | 3 | 8 | 0 |
| Foreign-form, six groups | 0 | 5 | 7 | 0 |

The [bilingual decisions](pairs.csv) cover all 24 comparisons. Three
groups support just one A/B peer. The closer FY2025 sales match is usable
in one of those three, Euroseas. The farther one is usable for Global Ship
Lease and Jinxin. Neither is usable in six groups. For example, annual
sales of USD 184.420m at [Stoke](https://www.sec.gov/Archives/edgar/data/1623526/000119312526445326/stok-20260930.htm)
and USD 185.743m at Maravai differ by a factor of 1.007174. A developer’s
large license payment and a laboratory supplier's product sales arise from
different activities. The ratios in the file use the original roster,
shown to six decimals. Use the two annual links for sales, the two dated
statement links for operations. No annual claims for 2026.

## Second reading

The [challenge](challenge.md) was set before inspection.
[Independent grades](../finance/second.csv) and [first grades](pairs.csv)
were locked separately. Agreement was 5/6 both on exact classification
and on A/B eligibility. Both accepted two peers only for CSX among the
three shared groups. The disagreement matters. For
[Euroseas](https://www.sec.gov/Archives/edgar/data/1341170/000117184326002807/esea20251231_20f.htm)
and [Diana](https://www.sec.gov/Archives/edgar/data/1318885/000156276226000030/dsx-20251231.htm)
I allowed B for leasing cargo capacity under time charters, with similar
renewal and vessel cost exposure. The second reviewer judged the difference
between container and bulk demand, commission treatment and financing
sufficient for X. Under joint acceptance only eight pairs pass and neither
of the two groups with a single agreed peer favors the nearer one. Six
correlated judgments are too few to establish reviewer reliability.

## Cross-company exposure

The [name check](links.csv) retains all 12 directed matches in seven
groups. Four groups have direct investment, royalty, separation or
shared operating links worth further examination. These are reasons to
check dependence at settlement. They do not establish common parentage.

* [Danaos](https://www.sec.gov/Archives/edgar/data/1369241/000110465926021574/dac-20251231x20f.htm) recorded
  6,256,181 Star Bulk shares worth USD 120.2m on 31/12/2025, still
  reporting that count at the report date. It denies control and records
  fair value changes in earnings. [Star Bulk](https://www.sec.gov/Archives/edgar/data/1386716/000095015726000397/sblk-20251231.htm)
  Item 7 lists 6,130,613 or 5.50% on 25/02/2026 citing a 09/05/2025
  disclosure. The difference of 125,568 shares is unresolved. Preserve
  both vintages. Neither gives a verified current stake.
* [PTC](https://www.sec.gov/Archives/edgar/data/1070081/000110465926120223/tmb-20260930x10q.htm) Note 10 reports
  USD 2.1bn funded by [Royalty Pharma](https://www.sec.gov/Archives/edgar/data/1802768/000180276826000028/rprx-20260930.htm)
  for specified royalties including Evrysdi. Shared exposure can affect
  cash claims and financing even with different product sales.
* GE and GE Vernova separated on 02/04/2024. Transition agreements had
  ended by 30/09/2026. Restricted funds and legacy obligations warrant
  review. Do not classify the two as one current owner on this evidence.
* [Norfolk Southern](https://www.sec.gov/Archives/edgar/data/702165/000162828026066836/nsc-20260930.htm)
  Note 9 identifies equal Conrail votes with CSX and its own 58% economic
  interest. It also holds 19.78% in TTX. Union Pacific's railroad reports
  37.03% there. The acquisition agreement between the peers was pending,
  with regulatory approval required. Recheck operating continuity later.

The remaining groups supplied a competitor, prior employment or generic
product terms. The screen checks each filer's two group companions by
normalized name without common corporate suffixes. It can miss aliases,
cross-group links and indirect owners. Phrase hits in 105/192 filings
for related parties and 100/192 for control include repeats, legal
definitions and denials. They are neither counts of relationships nor
proof that an unflagged group is independent.

## Statement limits

[Screen](screen.csv) covers 129 original September 2026 10-Qs and 63
FY2025 20-Fs or 40-F financial exhibits. Use raw signed USD or CNY.
Operating cash and net financing are flows for nine months or a year,
respectively by filing cohort. The narrow purchases field uses the
standard property, plant and equipment tag with its filed sign. The
last two fields seek the current and noncurrent portions of long-term
debt separately at period end. Neither provides total debt. Concept
names and phrase patterns are in [evidence.py](evidence.py).
[SEC tagging guidance](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
describes the use of standard and extended taxonomies. The original
statements and notes remain essential.

| Exact tag screen | Reported | Other cases retained |
| --- | ---: | ---: |
| Operating cash | 181 | 11 |
| Purchases | 142 | 50 |
| Financing | 182 | 10 |
| Current debt portion | 56 | 136 |
| Noncurrent portion | 67 | 125 |

The script requires full-issuer undimensioned contexts for the CIK,
date and native currency. It uses decimal scaling, signed amounts and
strict equality across duplicates. Three differing operating cash pairs
include rounded text, e.g. USD 85,000 versus 0.1m for Mannatech. The
strict conflict flag alone cannot establish an error. Preserve absent,
nil, unsuitable, missing-context, unsupported and conflicting readings.
The four missing-context filings may contain visible statement values,
as at Fortuna. A tag that passes can still describe a different scope.

* Where Food Comes From includes software development in USD 185k of
  purchases. AudioEye separates USD 32k of equipment from USD 1.265m of
  software. A common equipment tag would distort free cash comparisons.
* SFL's USD 605.943m current line includes short-term debt. Diana reports
  finance liabilities separately. Read the labels before comparing debt.
* ATA’s FY2025 financing components in CNY sum to
  37,063,829 − 21,031,929 + 366,694 − 57,580 = **+16,341,014**.
  Beamr’s USD cash entries sum to 20,000 − 290,000 = **−270,000**.
  Each narrative uses language suggesting the opposite direction. Keep
  the signed statement evidence and the unresolved wording visible.

## Offline verification

Run here with Python 3, standard library only. Selection and decision
hashes are local ordering evidence. Only the last three commands need
the archived SEC documents from the paths in the locked original ledger.
The [230 anchors](anchors.csv) index the issuer and zero-based normalized
text offset. Each digest covers a window from 80 characters before the
offset through the next 320, clipped at the ends. Use the original link
for the filing. Context and unit references for numeric tags are in the
screen. No new retrieval, scheduling or application writes.

```sh
sha256sum -c selection.sha256
sha256sum -c challenge.sha256
sha256sum -c review.sha256
python3 -B select_groups.py | cmp - sample.csv
python3 -B test_peers.py
python3 -B review.py
python3 -B review.py --archive
python3 -B inspect_text.py 0000702165 24607 1 320 80
python3 -B -c "from evidence import screen; from review import read; assert [{k:str(v) for k,v in x.items()} for x in screen()] == read('screen.csv')"
```
