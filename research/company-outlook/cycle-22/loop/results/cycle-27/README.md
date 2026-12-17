# Cycle 27 · Should an improved sales outlook clear a warning?

**17/12/2026 · Retire this rule.** Guidance caught one operating decline that Pressure Reminder missed, but it also removed one correct warning. It saved no false alarms. The original [controller archive](../cycle-27.zip) records a rejected draft and a mandatory QA stop. The [separate correction](correction.md) passed [independent static review](verification.md) of the written calculation. The figures below reproduce the archived hand grades. They do not depend on running the draft model.

## Results on the same ten decisions

The two [historical groups](controls.csv) cover US aggregates and powertrain issuers at 12/12/2020 and 12/12/2024. Each decision concerns a fall of more than 0.5 percentage points in next year's operating margin against the year underway. Both Garrett decisions lack comparable operating results and incumbent grades. Five of the ten remaining decisions were declines. None was a serious profit-to-loss transition, so serious-case protection remains untested.

| Method | Declines caught | False alarms | Misses | Correct quiet decisions | Reviews |
|---|---:|---:|---:|---:|---:|
| Combined | 2 | 3 | 3 | 2 | 5 |
| Pressure Reminder | 4 | 4 | 1 | 1 | 8 |
| Guidance revision with Pressure fallback | 4 | 4 | 1 | 1 | 8 |

The [protocol](protocol.md) treats a verified current-year consolidated sales midpoint cut or withdrawal as adverse. A complete series with a net raise and no adverse step hypothetically clears the alert. It preserves Pressure when guidance is unavailable. Only seven of ten decisions had a decisive input. On those seven, the guidance rule generated three false alarms, already as many as Combined on all ten. There is no evidence here for using a sales raise to withdraw a real warning.

* **American Axle, 2024.** The [November release](https://www.sec.gov/Archives/edgar/data/1062231/000106223124000092/axl-q3_2024xex991xir.htm) lowered the midpoint from USD 6,200 million to 6,125 million. Both incumbents were quiet. [Operating margin](https://www.sec.gov/Archives/edgar/data/1062231/000106223126000020/dch-20251231.htm) then fell about 2.02 percentage points. The cut arrived on the Q3 filing date, with no demonstrated calendar-day advantage over that filing.
* **Allison, 2024.** The [July](https://www.sec.gov/Archives/edgar/data/1411207/000119312524184838/d872932dex991.htm) and [October](https://www.sec.gov/Archives/edgar/data/1411207/000119312524246521/d757438dex991.htm) sales outlooks raised the midpoint to USD 3,130 million and 3,175 million. Clearing the Pressure alert missed a [subsequent operating-margin fall](https://www.sec.gov/Archives/edgar/data/1411207/000119312526065627/alsn-20251231.htm) of about 1.52 percentage points.

The two observations offered 428 and 439 days respectively from the decision to the target filing. They concern different issuers. Removing either issuer reverses which method has more detections. The small, previously examined sample, related issuers and two origins cannot establish predictive gains. Business quality and earnings magnitude have no new matched tests. Retain annual plus nine-month operating signs and the no-change magnitude benchmark. Zero prospective observations and no production changes.

## Director priorities

The Director chose a documentation correction and ranked future tests separately. QA stopped this session. The archived verdict, accumulated five cycles without verified progress and the one-cycle scope remain in effect.

1. **Refinancing and drawable liquidity.** Compare contractual obligations with unrestricted cash and demonstrably available credit, including amendments and covenant limits. Check whether this identifies serious deterioration earlier on the same cases. A binding refinancing before the decision or sufficient verified resources would disprove a claimed shortfall.
2. **Pricing power and incremental operating returns.** Compare realized prices against costs and reinvestment on a consistent business perimeter. Check for sustained operating strength over two years.
3. **Backlog conversion and capacity costs.** Defer until matched evidence connects enforceable orders, delivery timing and avoidable costs.

## Reproduction

Run `sha256sum -c protocol.sha256` and `python3 -B check.py` in this folder. The [check](check.py) reconstructs operating events and candidate decisions from the [hand-grade transcription](signals.csv) and historical inputs, including fallback and omission checks. Compare with [saved counts](counts.txt). It checks the paired arithmetic only. See evidence.json, research.json, qa.json and director.json inside the archive for original source links, the rejected draft, objections and ranked alternatives. The historical inputs were exposed before the protocol was recorded.
