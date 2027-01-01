# F-011 and F-012 at the January opening

**31/12/2026 UTC · 🛑 Blocked for live operation.** Nothing closes at midnight. The workload increases from 151 to **528 original calls plus 181 separate base obligations**. The [public preflight](preflight-31.json) checked three local properties. It received none of the seven site settings, left six live checks unverified and reserved six decisions for human review. This gives no evidence of actual coverage or of a missed filing.

## Handover before 01/01/2027 00:00 UTC

1. **Independent oversight** must reconcile all six guidance and 145 annual calls with their frozen peers from each recording. Require dated duty and alternate assignments, attempted reads, first receipts, time proofs, gaps and two independent copies. The [blank shift sheet](daily-checklist.csv) starts on 17/12/2026 and cannot establish earlier coverage. Assign authorized independent cover immediately where proof is missing. Preserve earlier gaps.
2. **Custody and accounting** must verify the sealed support below against the original order and independent receipts. Keep identities, evidence, exceptions and signed acknowledgments in the restricted duty record. Never enter them in this repository or chat.
3. **Infrastructure** must demonstrate complete sweeps within the agreed gap under shared load, including pages, exhibits, retries, unresolved work and other users. Witness holiday failover and recovery. If that cannot be shown, oversight must arrange alternate coverage. Preserve deadlines, rate limits and the single authorized writer. Follow the [operating procedure](season-operations.md) and [independent continuity check](continuity.md).

| Workstream | Evidence to verify | Why it matters |
| --- | --- | --- |
| [181 implied Q4 groups](../../research/company-outlook/cycle-12/forward/protocol.md) | For all 544 domestic members, check the first 30/09/2026 10-Q, filed October–December. Acceptance must follow period end, precede or coincide with receipt and be no later than [13/12/2026 20:24:35.275413 UTC](../../research/company-outlook/cycle-12/forward/reproduction.md). Verify January–September sales and NetIncomeLoss for both 2026 and 2025. | Subtract the matching nine months from each annual column separately. Reconcile sales concepts, ownership, currency, units, scope, positive residual sales and any reported standalone figures. An annual result alone cannot establish Q4. |
| [Supplemental Q1 support](../../research/company-outlook/cycle-13/protocol.md) | For the 181 targets verify the sealed first 31/03/2026 10-Q filed April–June 2026. For acceleration retain January–March 2025 and 2026 sales. Require an exact match on 2026 sales and a common concept with the future 2027 filing. For liquidity retain 31/03/2026 current assets and current liabilities. | The supplemental warning needs all three changes in sales growth, operating margin and cash margin, with at least two adverse. Missing liquidity affects its own diagnostic. Apply each measure’s rules separately. |
| [FY2026 base orders](../../research/company-outlook/cycle-13/handoff.md) | Confirm all 181, including the six outside the 175 new US annual calls. Preserve the first 31/12/2026 10-K in the January–June 2027 window, including FY2025 sales comparatives and 31/12/2026 balances for the later tests. | This supports FY2027 comparisons. It has no separate tally and adds no independent trial. |

## What opens next

- **01/01/2027 through 30/06/2027 UTC** adds 175 US annual, 21 foreign annual and 181 implied Q4 calls. Keep the 181 base orders separate. Retain the six guidance announcement and confirmation deadlines of 31/03/2027 and 30/04/2027. Only the earlier 145 annual calls run through 06/03/2028.
- **01/04/2027 through 30/06/2027 UTC** adds 241 originals in eight panels of 29, 31, 11, 4, 62, 27, 5 and 72. Preserve the [original Q1 comparisons](../../research/company-outlook/cycle-8/prospective.md) for every member under each panel’s terms. Check standalone January–March 2027 and 2026 sales and current earnings in the first 2027 10-Q. Keep the 181 supplemental Q1 obligations separate. The first broad review of 618 originals is conditional from 01/07/2027.

Check publication, acceptance and dated receipt against each [original window](calendar.md). A missing original or peer stays pending while open and ungraded at close. No later filing, amendment or replacement peer can repair the gap.

## What the simulated changeover showed

The [offline test](../../tests/benchmark_outlook_rollover.py) starts one minute before midnight with invented sources. It models the [737-issuer planning example](validation-24.md#capacity-including-peers), six issuer feeds and one empty history page per SEC source. Orders are grouped by issuer for maximum reuse. The simulated clock includes only request spacing and the stated response delay. It excludes disk and processing time, attachments, retries and other users. The collector applies one request budget across these sources.

| Requests per second available | Delay per response | Second January sweep | Orders exceeding 180 seconds |
| --- | --- | --- | --- |
| 9 | 0 ms | 164.44 s | 0 of 1,470 |
| 8 | 0 ms | 185.00 s | 1,470 of 1,470 |
| 9 | 150 ms | 222.00 s | 1,470 of 1,470 |

The gap count covers the full rehearsal through the second January sweep. All scans completed. Each January sweep used 1,480 requests for 743 distinct roots. The assumed overlap gives 157 earlier source orders (145 annual, six guidance and six feeds) plus 544 Q4, 525 US annual, 63 foreign annual and 181 supplemental orders. Source orders count feeds, members and repeated obligations. The actual roster and gap agreement remain unverified. Even with zero delay, dropping from nine to eight requests per second used the 15.56-second margin and put the sweep five seconds over budget. A successful sweep or a clean diagnostic alone cannot establish coverage.

Run from the repository root with invented inputs only.

```bash
python3 -I -B -S docs/outlook-acceptance/validate_schedule.py
./.venv/bin/python -B -m pytest -q tests/benchmark_outlook_rollover.py tests/test_season_continuity.py
./.venv/bin/python -B -m scripts.outlook_preflight
```

The public calendar matched all 30 windows and 196 duty dates. Independent QA caught four extra annual orders in the first synthetic fixture. After correcting the overlap and adding per-window assertions, QA reproduced all three scenarios. The [24/12/2026 focused suite](continuity.md#local-verification-on-24122026) plus the rollover file passed 527 tests with 70 datetime deprecation warnings.

The no-input preflight exited 2 as expected. Keep [incident review](incident.md), independent custody and [witnessed site acceptance](activation.md#7-deployment-acceptance-checklist) open. Development owns containment and repeat acceptance after independent clearance. No live collection, deployment or grading occurred.

## Research decision

The [archived decision](../../research/company-outlook/cycle-22/loop/campaign/renewal/decision.json) stands. Both campaign slots are spent. Eight cycles without verified gains exceed the limit of three. No unfinished checkpoint exists.

- **Warnings** — On 665 historical decisions Pressure caught 11 more declines than Combined, including three serious cases, at the cost of 20 more false alarms. Cycle 28 left both selected serious misses unchanged with unknown funding gaps.
- **Quality** — Adding nine months to annual operating signs gained 27 detections and 22 false alarms on 506, with a 73.63% Wilson lower bound for accuracy. Cycle 29 lacked comparable pricing and capital inputs and yielded zero matched challenger grades.
- **Forecast size** — Cycle 30 had 332 of 781 matched cases. Sensitivity reduced signed bias in absolute terms but raised mean absolute error against no change by 3.69 points of prior sales (paired 95% interval +1.75 to +6.35). It won 122 and lost 210.
- **Following Q1 direction** — Q3 remains the historical benchmark, with 458 hits against v7’s 442 on 744 cases. The paired interval for the advantage spans −3.77 to +8.62 percentage points.

Keep all 2,111 original calls and the existing validation rules. Zero new prospective observations. Reopening requires separate authorization, a materially different question, adequate inputs available at the cutoff and a distinct unexposed matched sample with independently verified advance commitments.
