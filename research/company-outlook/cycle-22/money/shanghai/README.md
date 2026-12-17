# Shanghai shareholder consequences

The 87 Pressure alerts on 100 tradable, classified cases avoided 30 losses totaling CNY 4.23 and missed 57 gains totaling CNY 25.13, one independent yuan per case. **Cash on alerts cost 20.90 percentage points versus buying every stock.** Removing any single issuer leaves a shortfall of 19.04–21.82 points. The stock median was +9.17%, well below the +25.67% mean. Five of the 87 alerts lacked a financial grade. Even the 32 correct alerts preceded a mean stock gain of 12.48% versus 20.38% for the ETF. For 50 false alarms these means were 33.22% and 18.90%. These retrospective conditional groups cannot select trades in advance.

## Matched decisions

All percentages describe mean independent CNY opportunities. Cash and ETF columns replace alerted purchases only. Charge 10 basis points at entry and exit, stress 50 on each side. Dividends stay in cash. All rows below cover the same 100 decisions across 82 issuers. New research methods carry an asterisk.

| December method | Alerts | Cash | ETF | Cash at 50 | ETF at 50 |
|---|---:|---:|---:|---:|---:|
| Buy every share | 0 | 25.67 | 25.67 | 24.68 | 24.68 |
| Avoid every share | 100 | 0 | 18.90 | 0 | 17.95 |
| Combined 19 | 81 | 5.70 | 20.09 | 5.50 | 19.14 |
| Pressure 21 | 87 | 4.77 | 20.83 | 4.63 | 19.87 |
| Gross profit reminder* | 85 | 5.84 | 21.21 | 5.68 | 20.25 |
| Cash receipts reminder* | 86 | 5.69 | 21.40 | 5.54 | 20.44 |
| Product peers* | 89 | 1.47 | 17.80 | 1.37 | 16.87 |

[All 37 initial comparisons](methods.csv) use the intersection of that method and Pressure for each row, with [identifiers](../../labels.py). The fields buy and fund are unconditional stock and ETF, avoid and rotate replace purchase on warnings with zero-yield cash or ETF. Gains and losses sum CNY outcomes per CNY 1 opportunity, vs_pressure is the cash-policy difference in percentage points. The false and true panels condition on graded Pressure alerts. Models with no Shanghai inputs, including production v6 and experimental v7, have no comparison.

- From 14/12/2015 to 30/12/2016, 38 of 73 priced. Stock +3.87%, ETF −6.51%, Pressure cash −0.75%, rotation −6.57%.
- From 13/12/2019 to 31/12/2020, 62 of 78 priced. Stock +39.04%, ETF +34.47%, Pressure cash +8.16%, rotation +37.62%.

For the [later diagnostic](later.csv), cash held until the first open strictly after each Q1 filing preceded +32.71% for buying every share and +25.47% for buying the ETF. Rotating on Pressure returned +26.52%, almost exactly the return after removing apparent Q1 recoveries*. Waiting changed the market exposure. No evidence supports automatically cancelling an alert. [Delayed entries](delayed.csv) use their own prices and distributions after entry, on the same 100 names. The [supplement](q1-protocol.md) followed the December analysis.

## Nine changed decisions

| Code | Origin | Change versus Pressure | Net stock % | Implication for cash strategy |
|---|---|---|---:|---|
| 600562 | 2015 | Receipts* warns | −3.41 | Loss avoided, financial outcome unknown |
| 600258 | 2015 | Gross profit* clears | — | No entry print, 14 missing sessions |
| 600559 | 2015 | Receipts* clears | +5.72 | Regains upside |
| 600573 | 2015 | Product peers* warns | +0.51 | Correct financial warning still missed small gain |
| 600006 | 2019 | Gross profit* and Receipts* clear | +105.36 | One issuer accounts for most of either improvement |
| 600744 | 2019 | Receipts* warns | +24.25 | Misses gain |
| 600886 | 2019 | Gross profit* and Receipts* clear | +1.58 | Small gain, below ETF |
| 600702 | 2019 | Product peers* warns | — | Missing 21/09/2020 |
| 600809 | 2019 | Product peers* warns | +330.20 | Single large missed winner |

## Price and action audit

[Protocol](protocol.md) preceded return calculations. Of [182 attempts](windows.csv), 57 lacked complete ETF session coverage, including two rejected identities. One other case traded at a single endpoint price. Of 124 complete price cases, 100 had matched decisions. This restriction is retrospective and can select against distress. It avoids pretending gaps were flat days or known exits. No extrapolation to the other 51 classified decisions. Just two common market periods preclude reliable inference. No model, validation or portfolio credit.

Use [raw daily bars](bars.csv), [retrieval URLs and hashes](sources.csv) and [dated action terms](actions.csv). Start with one share. For every qualifying action add cash per old share times shares held, then apply any share bonus or capital conversion. Return equals (exit shares × close × (1 − fee) + distributions) / (opening price × (1 + fee)) − 1. No additive adjusted-price division. For 600559, (2.5 × 23.35 × 0.999 + 0.30) / (55.39 × 1.001) − 1 gives +5.72%. For [Fenjiu](https://static.cninfo.com.cn/finalpage/2020-06-12/1207919068.PDF#page=1), 87.27 to 375.29 plus 0.90 gives +330.20%.

The [510300 ETF](benchmark.csv) opened at 3.639 and closed at 3.358 in the first window. Tencent omitted the [0.051 distribution](https://static.cninfo.com.cn/finalpage/2016-01-14/1201911082.PDF) ex 20/01/2016, explicitly restored. The [distribution history](https://fundf10.eastmoney.com/fhsp_510300.html) places the later ex-date before the 2019 entry. The second window ran from 3.924 to 5.287. Independent QA reviewed annual and interim payouts for complete histories and verified both fee settings. The Eastmoney raw price cross-check did not return usable bars, leaving single-feed price risk. A daily change above 11% after action correction flags a review, with none found. This cannot detect all omissions.

Fees are sensitivities. Actual spread, taxes, lot constraints, limit queues, foreign access, rights economics, unseen transfers, dilution attribution and terminal proceeds in missing histories remain unresolved. Share issuance may affect observed prices. No extra synthetic dilution deduction. No FX conversion or compounded multi-year account.

Run `python report.py`, `python delayed.py` and `python check.py` here for offline calculations. Optional `python fetch.py` then `python report.py --raw` refreshes vendor records into the local working cache and regenerates the source extracts. Provider history can change.
