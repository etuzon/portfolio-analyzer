# Additional statement checks • 13/12/2026

This [post-registration review](scope.md) keeps all original records intact. It supplements the lighter screens of 129 new Q3 issuers and 63 annual foreign filers. The amounts come from the already archived SEC originals. There was no later result acquisition. Nothing here can regrade a forecast or qualify a new evaluation as independent.

## The most consequential finding

A perfect numerical match to the filed concept can still assign profit to the wrong claimant. I found three such issuers. Independent QA confirmed the face and equity evidence. [Bilingual case notes](notes.csv) link directly to all 19 selected disclosures. The original owner, group and minority columns in [claims](claims.csv) retain the structured input. Alternate figures are separate. The following comparisons deliberately leave the original peer set and sales basis fixed.

| Original filing | Original owner input | Supported owner amount | Original and alternative target margin gaps, percentage points |
|---|---:|---:|---|
| [Infobird](https://www.sec.gov/Archives/edgar/data/1815566/000173112226000522/e7504_20f.htm) FY25 | −57,203,388 USD | −57,185,933 USD | Hitek +428.54 to +428.44 |
| [MicroCloud Hologram](https://www.sec.gov/Archives/edgar/data/1841209/000182912626002773/microcloud_20f.htm) FY25 | −50,173,603 CNY | −52,713,757 CNY | MicroCloud −12.95 to −13.58 |
| [iQSTEL](https://www.sec.gov/Archives/edgar/data/1527702/000166357726000346/iqst10q3_093026.htm) Q3 | −1,336,468 USD | −1,558,919 USD | Shenandoah +5.27 to +5.38 |
| Same iQSTEL filing, nine months | −5,128,025 USD | −5,540,370 USD | Shenandoah −2.28 to −2.21 |

Infobird switches the group and owner concepts. Its group result less the minority loss of $17,455 matches the EPS and equity amounts. At MicroCloud and iQSTEL both concepts repeat the group amount. Deduct minority profits of 2,540,154 yuan, $222,451 and $412,345 respectively. Further deductions of $171,976 and $11,472 explain iQSTEL's Q3 common result. Four input comparisons affect three groups with 14 pending comparisons. Thirteen primary inputs are affected because the FY2027 Shenandoah primary uses the previous full year. No class changes in [the sensitivity](groups.csv). Had any changed, the original direction would still stand.

A claim bridge also requires reading the statement. For example, the $344,000 redemption adjustment at BlackLine offsets part of its $918,000 quarterly minority allocation. Groupon's EPS note and the GDS equity roll-forward support allocations where the automatic extraction is incomplete. A residual of zero verifies arithmetic. An empty residual means insufficient explicit components.

## Coverage and counterexamples

[Company rows](companies.csv) contain original and alternate profit, margins, tagged borrowing and separate debt alternatives, date-specific balances, cash proxies, interest coverage and specific warning indicators. Q3 profit margins use standalone inputs. Cash and interest are cumulative through September for that cohort. The annual cohort uses FY2025 for both. Ratios never translate amounts across currencies.

| Test | New US-form group, 129 | Annual foreign group, 63 |
|---|---:|---:|
| Explicit consolidated result | 41 | 37 |
| Operating margin | 124 | 62 |
| Gross margin | 83 | 39 |
| Operating cash supported, negative | 128, 35 | 61, 13 |
| Operating cash less equipment, negative | 103, 33 | 41, 13 |
| Group income and cash opposite signs | 15 of 58 | 8 of 35 |
| Current ratio below one | 21 of 129 | 11 of 63 |
| Operating income below positive nonoperating interest | 29 of 56 | 8 of 14 |
| Long-term borrowing supported, conflicting, unavailable | 44, 4, 81 | 16, 6, 41 |

All 192 balance identities tie. For gross-profit arithmetic, [Criteo](https://www.sec.gov/Archives/edgar/data/1576427/000157642726000107/crto-20260930.htm) has $416.469m sales less $176.108m traffic costs and $32.696m other costs, giving $207.665m. A one-line cost reader misses the second deduction. [Louisiana-Pacific](https://www.sec.gov/Archives/edgar/data/60519/000006051926000042/lpx-20260930.htm) and [GE Vernova](https://www.sec.gov/Archives/edgar/data/1996810/000199681026000163/gev-20260930.htm) each differ by $1m in opposite directions, consistent with rounding. All ten debt conflicts have separate bridges. Keep gross principal, current maturities and book amounts distinct. IFRS finance costs and borrowings remain separate. The interest screen excludes them.

Three US GAAP operating cash totals remain blank under the single-tag convention. [DuPont](https://www.sec.gov/Archives/edgar/data/1666700/000166670026000060/dd-20260930.htm) continuing $1,042m less $210m discontinued gives $832m. [Heidmar](https://www.sec.gov/Archives/edgar/data/2029471/000119312526197112/hmr-20251231.htm) $13,205,620 less $883,550 gives $12,322,070. [Golar](https://www.sec.gov/Archives/edgar/data/1207179/000162828026021198/glng-20251231.htm) reports $470.929m in its cash discussion. These are separate manual observations. The three specifically reviewed IFRS miners include two explicit continuing plus discontinued sums. First Majestic's separate $148.561m mine expenditure shows why cash less equipment alone can overstate remaining funds. Neither payment timing nor unrestricted liquidity follows from this proxy.

## Reproduction

[Sources](sources.csv) identify acceptance, retrieval, accession, original hyperlink and digest. Six 40-F filings require linked exhibits and four use cover contexts. [Ledger](ledger.csv) contains 30,100 supported amounts and 375 withheld combinations. It covers selected monetary standard concepts, unsegmented contexts and exact dates. It inherits the signed parent reader's bounded scale, sign and precision logic. No arbitrary custom taxonomy mapping or missing-to-zero fallback. Text hits and thresholds are diagnostic. Manual review prioritized exceptions. Lack of a flag cannot establish a clean filing or a good peer.

Run from the repository root. The last command alone requires the local filing archive. Existing outputs are byte-compared.

```bash
set -e
P="$PWD/.venv/bin/python"
cd research/company-outlook/cycle-12/finance/extension
sha256sum -c scope.sha256 files.sha256
"$P" -B screen.py
"$P" -B -m pytest -p no:cacheprovider -q test_extension.py
"$P" -B ledger.py
```
