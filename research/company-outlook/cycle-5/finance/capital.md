# How one peer’s software spending changed two calls

12/12/2026 · Diagnostic using a known [cycle 4 group](../../cycle-4/final-predictions.csv) · Zero new grades

**The accounting definition can change a decision.** In a dry run on earlier inputs I checked an alternative capital spending tag wherever both tags existed. In this group Maxar was the only company with both tags. A change confined to Maxar moved Casa Systems over the negative-to-neutral boundary. Including the other companies’ additional purchases moved Casa back. Cambium Networks’ prediction under the new cash check changed under **both** scenarios. These inputs were selected to explain an observed sensitivity. They cannot establish which definition improves forecast accuracy.

## What the companies reported

I read all four consolidated 10-Ks available on 30/06/2022. Amounts in USD millions. Each sales pair runs from the earlier to the later year. All fiscal years end 31/12/2021 except Viasat’s on 31/03/2022. [Amounts and filing dates](capital-spending.csv) · [Source timestamps and hashes](capital-sources.csv)

| Original statement | Sales | Operating cash | Outlay used by v6 | Additional cash outlay |
|---|---:|---:|---:|---:|
| [Casa Systems](https://www.sec.gov/Archives/edgar/data/1333835/000156459022007157/casa-10k_20211231.htm) | 393.246 → 401.325 | 33.598 | 3.887 | 1.439 software licenses |
| [Cambium Networks](https://www.sec.gov/Archives/edgar/data/1738177/000095017022001957/cmbm-20211231.htm) | 278.459 → 335.854 | 29.960 | 6.259 | 3.907 software |
| [Maxar Technologies](https://www.sec.gov/Archives/edgar/data/1121142/000155837022001597/maxr-20211231x10k.htm) | 1,723 → 1,770 | 281 | 135 | 99 software |
| [Viasat](https://www.sec.gov/Archives/edgar/data/797721/000095017022010881/vsat-20220331.htm) | 2,256.107 → 2,787.635 | 505.641 | 938.280 | 52.030 patents, licenses and other assets |

Maxar’s physical capital expenditure of 135 and software spending of 99 appear as a single 234 cash payment in the statement. v6 takes 135 from the narrower tag. The broader tag already includes 135, so adding both tags would double count it. Cash remaining falls from 281 − 135 = 146 to 281 − 234 = 47. The margin falls from 8.25% to 2.66%. [Maxar’s earnings release on 22/02/2022](https://www.sec.gov/Archives/edgar/data/1121142/000155837022001603/maxr-20220222xex99d1.htm) reports free cash flow of **60**. It uses 294 from continuing operations. The statement reconciles this to 281 after an outflow of 13 for discontinued operations. All three calculations can be reconciled. Only the first is the v6 input.

Debt also differs in scope. Casa’s 278.225 is principal. Deducting issuance costs of 1.076 and 1.032 leaves the balance-sheet amount of 276.117, equal to 1.924 current plus 274.193 noncurrent. Cambium’s 29.454 already deducts 0.546 from 30 in principal. Maxar’s 2,086 consists of 24 current and 2,062 noncurrent. Viasat’s 2,486.127 includes finance leases and deducts 38.234 of discount and issuance costs. A ratio to sales cannot establish ability to refinance.

## Same peers, different cash margins

The two smaller firms each used the other plus Maxar and Viasat. Viasat’s tangible outlay includes satellites and exceeded operating cash. Its cash margin was the lowest under each definition. The middle peer changed from the other small company to Maxar when software was included. Recalculate the median from company margins in every scenario.

| Scope | Casa FCF margin | Casa score and v6 | Cambium FCF margin | Cambium minus peers | Cambium cash-filtered repetition |
|---|---:|---|---:|---:|---|
| Original | 7.40% | 33.6 negative | 7.06% | −0.35 points | Neutral |
| Broader Maxar tag alone | 7.40% | 35.1 neutral | 7.06% | +4.40 points | Positive |
| Include all four additional outlays | 7.04% | 34.9 negative | 5.89% | +3.24 points | Positive |

The last scenario is a sensitivity check. Viasat’s additional line aggregates several types of assets, so even this comparison cannot isolate software consistently. It excludes acquisitions and does not reclassify operating cash. A uniform tag substitution can change only part of the group. Checking the original filing across all members helps identify that asymmetry. The [calculation](capital.py) and [full precision results rounded for display](capital-results.csv) hold the companies, periods, debt and reported earnings fixed. Neither the historical predictions nor the cash definition in the sealed study changed.
