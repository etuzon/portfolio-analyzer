# F-011 and F-012 reporting season · financial review

**22/12/2026 · 🛑 Blocked for live acceptance.** The [17/12/2026 handoff](activation.md) records installed v5 (2.17.1), local v6 and an inactive local collector. The public schedule reconciles. Actual staffing, uninterrupted capture, original locks and eligible results remain unverified. **Independent oversight should verify coverage of 151 calls immediately.** Require dated proof since each recording, activate an authorized alternate for gaps and retain every exception. Development owns containment and repeat acceptance after independent incident clearance. Keep research paused after Cycle 30.

The [12–13/12/2026 terms](../../research/company-outlook/cycle-12/history.md#the-original-settlement-order) cover 409 calls in 15 panels. [Cycle 12](../../research/company-outlook/cycle-12/forward/README.md#what-will-be-measured) adds 1,702 in 127 cells. Preserve **2,111 pending calls under 27 keys**. Shared issuers, peers, reporting periods and origins limit independence. The [daily sheet](daily-checklist.csv) matches all 196 scheduled days. Original workload rises from 151 to 528 on 01/01/2027 and 769 on 01/04/2027, then falls to 763 on 01/05/2027. Source orders must also cover peers and separate supplemental obligations.

## First decisions

Evidence dates are inclusive UTC. Review originals on arrival. The [calendar](calendar.md) gives the earliest post-close certification dates, conditional on independent verification.

| Scheduled calls | Required first originals | Earliest certification |
| --- | --- | --- |
| 3 software + 3 holiday, strictly after recording | First sales announcement by 31/03/2027, periodic confirmation by 30/04/2027. Software accepts 10-Q or 10-K. Holiday requires 10-K. Keep the original USD million midpoint and compare absolute percentage errors on positive reported sales. | 01/05/2027 |
| 95 original + 50 screened FY2026, strictly after recording | USD 10-K through 06/03/2028. Preserve each sales rule. Only these calls have the longer window. | 07/03/2028 |
| 377 FY2026 and implied Q4 | 01/01/2027–30/06/2027. 175 US annual 10-K, 21 foreign annual 20-F or 40-F, 181 Q4 residuals. | 01/07/2027 |
| 241 Q1 2027 | 01/04/2027–30/06/2027. Original 10-Q with standalone January–March and prior-year comparison. Keep 29, 31, 11, 4, 62, 27, 5 and 72 separate. | 01/07/2027 |

**Before 01/01/2027** verify both nine-month columns and [acceptance by the registration instant on 13/12/2026](../../research/company-outlook/cycle-12/forward/reproduction.md#follow-up-reader-correction-on-13122026). For Q4 subtract nine months from annual sales and earnings separately for each year. Reconcile concepts, ownership, currency, scope, positive residual sales and any standalone figures. An annual grade cannot establish the residual.

June closes **618 originals across 11 keys**. Separately preserve [all 181 overlapping issuers](../../research/company-outlook/cycle-13/handoff.md) in both windows. Their FY2026 10-K base has no release. Q1 uses sealed Q1 2026 evidence. Each supplement needs timely filing, acceptance and completed receipt. FY2027 needs its own 01/01/2028–30/06/2028 original plus the timely base. Joint operating-margin review starts no earlier than 01/07/2028. These add zero independent trials.

Keep missing, late, conflicting or incompatible evidence pending while open and ungraded at close. No replacement peer, amendment, later comparative or imputed zero can repair a missing original. Retain [one primary reason per exclusion](calendar.md#close-exceptions-and-release). Guidance and zero-grade cells have no correct count.

Compare on identical verified cases under [each frozen test](calendar.md#what-the-independent-grader-must-establish). For the original 29 and 31, adding Q3 sales growth and net margin to v6 must beat both v6 and standalone Q3 in each panel, with positive paired issuer and linked-group lower bounds and no extra severe reversals. A single origin cannot establish stability. Peer direction, warning, business quality and forecast size require separate evidence. Research adds zero [native v6 observations](../../.agents/skills/company-outlook-model/SKILL.md#prospective-validation). That gate requires at least 30 eligible first outcomes, at least 75% exact hits and an unrounded two-sided 95% Wilson lower bound of at least 75%.

<details>
<summary>Reproduce the public arithmetic from the repository root</summary>

The check returned 15 days at 151, 90 at 528, 30 at 769 and 61 at 763. No live data or protected records were used.

```bash
python3 -I -B -S - <<'PY'
from collections import Counter
import csv, datetime as dt, json, pathlib
base = pathlib.Path("docs/outlook-acceptance")
rows = json.loads((base / "calendar.json").read_text())
day = dt.timedelta(days=1)
assert len({r['key'] for r in rows}) == len(rows) == 30
original = [r for r in rows if not r["supplement"]]
assert len(original) == 27
assert [sum(r["count"] for r in original if (r["cycle"] == 12) == flag)
        for flag in (False, True)] == [409, 1702]
assert {r["key"]: r["count"] for r in rows if r["supplement"]} == {
    "c13-2026": 181, "c13-q1-1": 181, "c13-2027": 181}
for r in rows:
    first = (dt.date.fromisoformat(r["close"]) + day).isoformat()
    assert r["earliest_certification"] == (None if r["key"] == "c13-2026" else first)
q1 = {r["key"]: r["count"] for r in original if r["horizon"] == "Q1 2027"}
assert q1 == {"c8-q1-1": 29, "c8-q1-2": 31, "c10-q1-1": 11, "c10-q1-2": 4,
              "c10-q1-3": 62, "c11-q1-1": 27, "c11-q1-2": 5, "c12-q1-2027": 72}
june = [r["count"] for r in original if r["close"] == "2027-06-30"]
assert (len(june), sum(june), sum(q1.values())) == (11, 618, 241)
duty = list(csv.DictReader((base / "daily-checklist.csv").read_text().splitlines()))
assert len(duty) == 196
for i, item in enumerate(duty):
    d = dt.date(2026,12,17) + i * day
    assert d.strftime("%d/%m/%Y") == item["utc_date"]
    active = [r for r in rows if (r["open"] or "") <= d.isoformat() <= r["close"]]
    assert int(item["original_calls"]) == sum(r["count"] for r in active if not r["supplement"])
    for extra, field in enumerate(("active_original_keys", "supplemental_obligations")):
        assert sorted(item[field].split()) == sorted(r["key"] for r in active if r["supplement"] == extra)
print(Counter(int(t["original_calls"]) for t in duty))
PY
```

</details>
