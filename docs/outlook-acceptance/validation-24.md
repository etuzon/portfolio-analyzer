# Company Outlook validation on 24/12/2026 UTC

**The public schedule reconciles. 🛑 Blocked for live acceptance.** Independent oversight still needs dated evidence of cover since each recording for **151 active calls**. Escalate gaps now and arrange authorized alternate cover. The [public preflight](preflight-24.json) leaves the site, original registrations and custody unverified. Development owns containment and renewed acceptance after independent [incident clearance](incident.md). This review used public planning records and invented cases only. No live collection, grading, deployment or new research took place.

## First deadlines

| Inclusive UTC date | What independent teams need to verify |
| --- | --- |
| Now | For 3 software and 3 holiday sales calls plus 95 original and 50 screened annual calls, reconcile each member, peer, source, attempted acquisition and externally dated receipt back to the recording. The [duty template](daily-checklist.csv) starts on 17/12/2026. It cannot establish earlier or continuous coverage. |
| By 31/12/2026 | Check both original nine-month columns for all 181 Q4 groups, including acceptance by the [registration instant on 13/12/2026](../../research/company-outlook/cycle-12/forward/reproduction.md#follow-up-reader-correction-on-13122026). Reconcile sealed Q1 2026 support, 181 supplemental annual base orders, role separation, alternates, holiday cover, timing and recovery. |
| 01/01/2027–30/06/2027 | Add 175 US-form and 21 foreign-form annual calls plus 181 implied Q4 calls. Keep a separate FY2026 base for all 181 supplemental issuers, including the six outside the 175. The base never receives a tally. The active workload becomes 528 originals plus 181 base obligations. |
| 31/03/2027 and 30/04/2027 | Preserve first sales announcements by March close and first periodic confirmations by April close. [Software](../../research/company-outlook/cycle-4/events/forward/README.md#manual-outcome-check) allows 10-Q or 10-K. [Holiday](../../research/company-outlook/cycle-6/events/forward/README.md#when-results-arrive) requires 10-K. A later confirmation cannot cure a missed announcement. Earliest certification is 01/05/2027. |
| 01/04/2027–30/06/2027 | Add eight separate Q1 series of 29, 31, 11, 4, 62, 27, 5 and 72. April has 769 originals plus 362 supplemental obligations. May and June have 763 plus 362. At June close reconcile 377 + 241 = 618 originals across 11 keys and both supplemental sets separately. |

Review first originals as they arrive. For each Q4, subtract matching nine months from annual sales and earnings separately in each year. Reconcile dates, currency, units, ownership, perimeter, positive residual sales and any standalone amounts. A missing peer or source stays pending while open and ungraded at close. The [longer window through 06/03/2028](../../research/company-outlook/cycle-9/scope.md) belongs only to the earlier 95 and 50 annual calls.

The [earlier terms](../../research/company-outlook/cycle-12/history.md#the-original-settlement-order) and [Cycle 12 table](../../research/company-outlook/cycle-12/forward/README.md#what-will-be-measured) dated 12–13/12/2026 give **409 + 1,702 = 2,111 originals** in 15 + 127 cells under 27 keys. The 127 is a published count. The actual ordered cell sizes remain unverified. The [supplement](../../research/company-outlook/cycle-13/handoff.md) adds three sets of 181 obligations on overlapping issuers, giving 2,654 planning units and 2,660 deadline checks including six announcements. Only two supplemental keys allow descriptive releases. Require timely filing, acceptance and completed receipt in each applicable window. Joint supplemental review starts no earlier than 01/07/2028 with the FY2026 bases preserved. The [full calendar](calendar.md) ends with potential certification on 01/01/2029.

## Capacity including peers

The [published groups](../../research/company-outlook/cycle-12/forward/README.md#which-issuers-entered) imply **544 domestic-form member checks** for 181 Q4 groups. One inherited group has three peers, so 181 × 3 + 1 = 544. The other 63 members use 57 original 20-F and six 40-F filings. These 607 distinct identifiers already exceed a 60-second sweep at nine requests per second, even with one request each.

For a broader sizing example, assume every scheduled member stays active, one submissions URL per identifier, perfect reuse within a sweep and all nine requests per second available. Start with the [149 earlier issuers](../../research/company-outlook/cycle-9/README.md#what-was-available). January adds 42 continuing and 29 stress [Cycle 10 triplets](../../research/company-outlook/cycle-10/recruit/README.md), all 61 [Cycle 11 triplets](../../research/company-outlook/cycle-11/forward/README.md) and 192 new Cycle 12 members. The six inherited Cycle 8 groups are already represented. April adds the other six Cycle 10 triplets. The [supplemental targets](../../research/company-outlook/cycle-13/protocol.md) overlap. Actual orders and active source counts require independent reconciliation.

| Example | Distinct SEC submissions URLs | Minimum whole seconds for those URLs | Seconds with one history page each |
| --- | ---: | ---: | ---: |
| January | 149 + 213 + 183 + 192 = 737 | 82 | 163.78 |
| April | 737 + 18 = 755 | 84 | 167.78 |

These estimates exclude network delay, issuer feeds, exhibits, retries, competing users and outstanding work. A [synthetic two-sweep check](../../tests/test_season_continuity.py) with just the 607 Cycle 12 members, one history page each and 150 ms per response took 182.1 simulated seconds on the second sweep. All 607 exceeded the example 180-second gap despite complete scans. Measure full sweeps under the actual shared quota and require independently authorized fallback where needed.

## Reproduction and limits

Run from the repository root. The [independent checker](validate_schedule.py) compares all nine fields of every [calendar entry](calendar.json) with separately transcribed terms. It matched all 30 entries and 196 duty dates, rejected six synthetic discrepancies and reproduced the capacity table.

```bash
python3 -I -B -S docs/outlook-acceptance/validate_schedule.py
./.venv/bin/python -B -m pytest -q tests/test_season_continuity.py
```

The [offline continuity checker](../../collector/continuity.py) passed 35 synthetic tests in an isolated copy (SHA-256 prefixes `d1aa29093368` for the checker and `747677a5a48e` for its tests). It distinguishes interrupted reads, scans crossing the announcement or periodic close, and gaps that persist after restart. In one fixture two URLs and six invented orders satisfied all six required source classes. The checker still returned `coverage_verified=false`. A clean timing result cannot prove the correct roster, all first publications, attachment completeness, independent custody or accounting comparability. Reconcile these externally before relying on any result. Keep Cycle 30 paused and the [native annual gate](../../.agents/skills/company-outlook-model/SKILL.md#prospective-validation) unchanged. This work adds zero prospective observations.
