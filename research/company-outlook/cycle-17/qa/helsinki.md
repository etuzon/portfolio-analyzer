# A warning when inventories fell

At Neste, inventories **fell** from €4,189m to €3,839m. Sales in the matching third quarters fell faster, from €6,583m to €5,973m. That raised the inventory-to-sales ratio by 0.64 percentage points. Reported Q3 operating margin improved by 6.81 points while the nine-month margin fell 1.90 points. The full-year margin later fell 7.22 points from 7.34% to 0.12%. The ratio and nine-month warnings both caught that deterioration. A point-in-time stock divided by a quarter's sales cannot distinguish excess physical units from lower prices or ordinary supply planning. At a refiner, commodity prices and inventory valuation can move both sides. Check physical volumes and realized margins before acting.

[Q3 2023, pp. 17–18](https://www.neste.com/files/pdf/wkr0006_8.pdf#page=17) · [Original FY2023, p. 25](https://www.neste.com/files/pdf/C9D4A880ED102744-wkr0006.pdf#page=25) · [FY2024, p. 24](https://www.neste.com/files/pdf/468763C4D88A8C6C-wkr0006.pdf#page=24)

## How much did this help?

A separate reviewer selected the [first 12 equities on page 32](https://www.seligson.fi/suomi/esitteet/Seligson_puolivuosikertomus_20230630.pdf#page=32) of the fund's [30/08/2023 publication](https://www.seligson.fi/sco/omx-helsinki-25-stock-exchange-releases/). The [selection rule](selection.md) and [severe miss rule](severity.md) preceded issuer research. On 15/12/2026 the reviewer froze [all warnings](warning.csv) for 12/12/2023 before requesting the FY2023 or FY2024 outcome reports. The threshold was a strictly greater than 0.5 percentage point fall in reported operating margin. Neither year was complete on the simulated decision date. The benchmark follows the issuer's own Q3 change. The inventory warning is a strict rise in inventories per euro of Q3 sales.

| Same seven companies | Correct | Caught of 3 | False alarms of 4 | Balanced accuracy | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| Q3 | 4 | 2 | 2 | 58.3% | 50.0% | 66.7% |
| Nine months | 6 | 3 | 1 | 87.5% | 75.0% | 100% |
| Inventories per sales | 7 | 3 | 0 | 100% | 100% | 100% |
| Last full year | 4 | 1 | 1 | 54.2% | 50.0% | 33.3% |
| Trailing twelve months | 6 | 3 | 1 | 87.5% | 75.0% | 100% |
| Always warn | 3 | 3 | 4 | 50.0% | 42.9% | 100% |
| Never warn | 4 | 0 | 0 | 50.0% | Undefined | 0% |

Even assuming independence, the inventory result gives a 95% Wilson range of **64.6–100%** for accuracy, 43.9–100% for recall and 0–49.0% for the false-alarm rate. These issuers shared a market and a year. No uncertainty estimate across time is possible. The ratio caught one more decline than Q3 and removed two false alarms. Its advantage over the trailing year is just one false alarm. Seven correct assignments in one alphabetical sample cannot establish a durable edge.

Across all nine gradable issuers Q3 matched 6, with Neste missed and two false alarms. Nine months matched 8. No graded company moved from operating profit into operating loss, leaving severe misses untested. The [Konecranes Q3 statement, p. 17](https://investors.konecranes.com/sites/konecranes/files/pr/202310250020-1.pdf#page=17) showed a fall of 0.67 points but the nine-month figure rose 4.85. [FY2024, p. 18](https://investors.konecranes.com/sites/konecranes/files/Results/2024-Q4/Konecranes_Financial_statement_release-2024.pdf#page=18) rose 1.95. Huhtamaki defeated the Q3, nine-month and trailing warnings. Its annual margin slipped only 0.11 points. See [Q3 inputs](https://www.huhtamaki.com/globalassets/global/investors/reports-and-presentations/en/2023/huhtamaki-interim-report-Q3-2023.pdf#page=2) and [FY2024 results](https://www.huhtamaki.com/globalassets/global/investors/reports-and-presentations/en/2024/huhtamaki_results_2024.pdf#page=2).

## Cases retained outside the comparison

- One of twelve, Kojamo, was excluded in place as investment property. All eleven others had quarterly warnings.
- [Cargotec, pp. 26 and 42](https://cms.hiabgroup.com/globalassets/hiab-group/investor-relations/reports--presentations/interim-reports/2024/cargotec-q4-financial-statements-review-2024-en.pdf#page=42) separated Kalmar and moved MacGregor to discontinued operations. [Nokia, p. 18](https://ml-eu.globenewswire.com/Resource/Download/92017056-b37d-4d13-a218-a7102822d019#page=18) removed Submarine Networks. Their 2024 reports recast prior sales and profit. Within the new scopes the margins rose 0.91 and 2.54 points. Neither is graded. Counting the later scope would have introduced a Nokia inventory false alarm, so exclusion materially affects the perfect-looking result.
- [Fortum, p. 6](https://mb.cision.com/Public/15253/3867891/98c3e83007e7a6a4.pdf#page=6) and [Metso, p. 22](https://www.metso.com/globalassets/investors/reports/2023/metso-interim-report-q3-2023.pdf#page=22) re-presented operating flows by the decision date without corresponding balance sheet recasts. Their Q3 and nine-month warnings were gradable. Inventory, prior-year and trailing measures were withheld because the older statements crossed scopes. [Metso Outotec changed its name on 04/05/2023](https://www.metso.com/corporate/media/news/2023/5/metso-outotecs-name-changes-to-metso/).
- Ordinary acquisitions and disposals remain embedded in group figures. Fortum's [FY2024 publication](https://www.fortum.com/media/2025/02/fortum-financial-statements-bulletin-2024-good-generation-optimisation-warm-wet-and-windy-conditions-2024) describes the recycling and waste disposal. Reported margin is not an organic or recurring margin. Elisa provides IFRS figures with limited interim disclosures. The Q3 balance sheet's second column was December, so September came from its earlier release.

## Audit trail

[Input amounts](input.csv) · [33 input releases](input_sources.csv) · [22 outcome releases](result_sources.csv) · [Annual amounts](results.csv) · [Per-issuer results](grades.csv) · [All rates and intervals](rates.csv)

Each source row gives the original PDF, actual page numbers, retrieval timestamp, release date and SHA-256. Some issuers sign the day before publication. Supplemental links document dates where needed. These are issuer releases or their distributed attachments, including the former Cargotec archive. Input and outcome amounts are hand-transcribed in EUR millions. In column names, q means 01/07–30/09, n means 01/01–30/09, f means 01/01–31/12, stock is 30/09, s denotes sales and p denotes reported operating profit. Suffix years are calendar years. The latest Q3 gives both comparative windows. The earlier Q3 gives n21 and the original n22, prefixed old. The FY2022 report gives f22 and f21. The old annual columns compare those to amounts printed in the Q3 reports, or to the sum of original nine months and reported Q4 in Nokia's case. The first23 columns retain FY2023 as issued and comp23 retains the FY2024 comparison. Blank grades stay unknown.

Run within this folder using Python 3.11 or later.

```sh
sha256sum -c before.sha256
python3 -B grade.py
```

The grading script reruns the original warning calculation in memory and checks it against the frozen file. Input and result documents are linked, with no stored copies. These local hashes are reproducibility evidence only. This historical test is retired. The rest of the printed roster was visible but its reports were not sought in this challenge. No model development, new registration or validation credit follows from the exercise.
