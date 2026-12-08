# Visual dependency network recheck

**08/12/2026 · 50 additional cases · Accounts Manager Macro Scenarios**

The 25 portfolio and probability cases now reconcile with their independent calculations. The historical replay exposed a gap in the Fed network. Only three of the 25 meetings had both the decision and direction required by an existing US ten-year yield path. The visual network now shows four sourced historical alternatives alongside its 28 modeled workflows. The alternatives contain eight scored links. Their grades describe the strength of evidence that a flow can occur. Its future probability is unestimated.

## What changed in the dashboard and alerts

| Finding | Result after correction |
| --- | --- |
| A corporate bond secured by Treasuries was counted as Treasury debt. | With a 24% path probability and an assumed 8% price decline, the dashboard and scheduled alert now show a **₪1,440 loss** on ₪75,000 of eligible Treasuries. The previous ₪3,264 included ₪95,000 of corporate collateralized debt. The ₪12,000 inflation-linked holding is also outside this nominal Treasury stress. Eligible exposure fell from 93.41% to 41.21% of the ₪182,000 gross portfolio. |
| A conflicting verified issuer or a mixed Treasury fund could receive the full Treasury shock. | A verified corporate or municipal borrower is excluded. A fund that combines Treasuries with corporate bonds or gilts has an unknown Treasury weight. Its value stays unclassified, the dashboard identifies the confirmed contribution, and the monitor withholds a partial-coverage alert. A plain long-Treasury fund can qualify even when a private company sponsors it. |
| A physical platinum fund suppressed a valid gold alert. | In the separate dollar portfolio with $100,000 each in physical gold and physical platinum, the gold row and alert now show **$2,100** under the supplied scenario assumptions. An unweighted gold-and-silver fund still has uncertain gold exposure. The fund mandates can be checked directly. [Aberdeen platinum factsheet](https://www.aberdeeninvestments.com/docs?editionId=f759aacf-4314-41c1-b8b3-3e02c2967aed) · [Sprott gold and silver trust](https://sprott.com/investment-strategies/exchange-listed-products/physical-bullion-funds/gold-and-silver/) |
| A quiet Fed hold could assign 80% to a rise and 75% to a fall in the same one-year rate and window. | The two entries stay editable. The dashboard blocks freezing either forecast. The monitor reports invalid assumptions and emits no alert for this workflow. A 100% entry implies zero for its opposite, but freezing that opposite requires an explicit zero. A known zero root still has a zero joint probability. |

One of the 25 controlled cases failed on the starting model. Independent QA found the gold and probability defects and the additional Treasury fund and issuer cases by varying the inputs. After repair, **25/25** controlled cases passed. Supplementary tests exercised 120 variations of Treasury eligibility and signed losses and more than 300 rise/fall probability pairs. These checks and repeat runs are outside the 50-case count. [Controlled case ledger](portfolio.json) · [Before the corrections](before-fixes.json) · [TreasuryDirect bond terms](https://www.treasurydirect.gov/marketable-securities/treasury-bonds/)

## Historical Fed replays

We took every second scheduled Fed statement, working backward from the latest in the San Francisco Fed release available at the 07:57 UTC cutoff. The resulting 25 meetings span 05/11/2020 through 28/10/2026 and include 17 holds, six hikes, and two cuts. The target ranges before and after each decision were checked against the New York Fed and the Board of Governors. All 25 replays used the actual scenario calculator with the observed decision and direction of the one-year dollar overnight-indexed swap rate. That rate is a proxy for market pricing of the coming year and includes the current policy action and risk premia. [SF Fed event-study database](https://www.frbsf.org/research-and-insights/data-and-indicators/us-monetary-policy-event-study-database/) · [NY Fed target-range data](https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json?startDate=2020-11-03&endDate=2026-10-30) · [Board target changes](https://www.federalreserve.gov/monetarypolicy/openmarket.htm)

| Window for the ten-year Treasury yield | Same direction as the original statement-window swap move | Opposite | Flat |
| --- | ---: | ---: | ---: |
| Statement, from 10 minutes before release to 20 minutes after | **18/25** | 5 | 2 |
| Press conference, from 10 minutes before it began to 60 minutes after | **9/25** | 15 | 1 |
| Combined statement and press conference | **13/25** | 12 | 0 |

An always-rising ten-year yield matched 15/25 in the statement window. Only three meetings met the network’s existing hike/up or cut/down conditions. All three were hikes. The ten-year yield rose twice and was flat once. Three other hikes saw the one-year rate fall and both cuts saw it rise. The 17 hold dates had no observed Israeli shock classification and the existing hold workflows have no US ten-year yield child. All counts use distinct meetings. [Meeting inputs, observed moves, and model output](historical-results.json)

The selection rule picked **25 meetings without a Summary of Economic Projections**. All 24 intervening meetings included one. Twenty-one of the 25 dates also occurred in the earlier audit, which studied a different market signal. Shared policy cycles, the absence of projection meetings, and the use of contemporaneous prices limit generalization. These observations supply no out-of-sample forecast accuracy or calibrated odds. [Frozen selection rule](protocol.md) · [Earlier historical study](../history-summary.json)

## Scores for the observed alternatives

The dashboard’s evidence scale runs from 0 to 3. Zero means no support found for the exact claim, 1 is indirect support, 2 is a documented mechanism, and 3 is a directly observed episode or an empirical estimate. The score for each alternative is the lower of its two arrow scores. In **Macro Scenarios → Visual dependency network**, the historical alternatives display the supporting sources and scope. The editable paths continue to use their own inputs.

| Historical alternative | First arrow | Second arrow | Scenario evidence |
| --- | --- | --- | ---: |
| US rates fall during a Fed hike | **3/3** · During the 75 bp hike on 02/11/2022, the one-year dollar swap rate fell 6.50 bp. | **3/3** · The ten-year yield fell 3.51 bp in the same statement window, then rose 10.59 bp in the press-conference window. | **3/3** |
| US rates rise during a Fed cut | **3/3** · During the 25 bp cut on 07/11/2024, the one-year swap rate rose 1.30 bp. | **3/3** · The ten-year yield rose 0.59 bp in the same statement window. | **3/3** |
| US yields reprice during a Fed hold | **3/3** · The one-year swap rate fell 0.60 bp on 28/04/2021 and rose 2.16 bp on 31/01/2024. | **3/3** · The ten-year yield fell 0.36 bp and rose 1.13 bp, respectively, in the same statement windows. | **3/3** |
| Investors sell US Treasuries to raise cash | **3/3** · Investors sold Treasury securities to meet acute dollar liquidity needs in March 2020. | **3/3** · Selling exceeded the market’s ability to absorb it. The ten-year yield rose 64 bp from 09/03/2020 to 18/03/2020 while equities fell. | **3/3** |

The Fed grades apply to observed US market moves. Fed research also distinguishes news about the current target from news about the expected future policy path. The dollar-funding example documents a US Treasury selloff. A specific Israeli shock or a Japanese carry-trade unwind would each need its own evidence to establish an occurrence rate or a joint impact. [Fed policy-path research](https://www.federalreserve.gov/econres/feds/do-actions-speak-louder-than-words-the-response-of-asset-prices-to-monetary-policy-actions-and-statements.htm) · [New York Fed account of Treasury selling](https://www.newyorkfed.org/newsevents/speeches/2020/log201023) · [BIS analysis of March 2020](https://www.bis.org/publications/working-paper-966-treasury-market-spring-2020-and-response-federal-reserve)

**Two price assumptions still lack direct calibration.** The Japan carry and global credit scenarios use default price gains of 5% and 6%, respectively, for both matched gold and eligible sovereign bonds. Each exact shared magnitude scores **0/3 for numerical evidence**. For example, at a 26.35% path chance the 6% assumption produces 1,581 per 100,000 for a three-month and a 30-year eligible sovereign zero-coupon bond, each held long. A bond’s sensitivity depends on its own cash flows, yield and maturity. Gold has a different price driver. The amounts are editable stress assumptions. [Kansas City Fed safe-haven study](https://www.kansascityfed.org/research/economic-bulletin/safe-haven-performance-age-of-bitcoin-2020/) · [BIS Treasury market study](https://www.bis.org/publications/working-paper-966-treasury-market-spring-2020-and-response-federal-reserve)

## Reproduce the 50 cases

Run from the repository root. The first two commands compare the current evaluator with the frozen observations and saved controlled results. The optional online check verifies the dated public sources and their recorded fingerprints. Historical inputs are public and all portfolio balances are synthetic.

```sh
./.venv/bin/python research/macro-network/2026-12-08/recheck-50/historical.py
node research/macro-network/2026-12-08/recheck-50/portfolio.cjs | diff research/macro-network/2026-12-08/recheck-50/portfolio.json -
./.venv/bin/python research/macro-network/2026-12-08/recheck-50/historical.py --fetch
```

The supplementary probability and portfolio sensitivity checks can be repeated with `./.venv/bin/python -m pytest -q tests/test_macro_scenarios.py tests/test_macro_exposure.py`.

The full local regression suite finished with 5,858 passing tests. One opt-in local AI acceptance test was skipped. Independent browser QA verified the four historical alternatives in English and Hebrew, using the diagram and list views, and reproduced both 25-case ledgers.
