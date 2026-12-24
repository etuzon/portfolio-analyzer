"""Reproduce the 24/12/2026 public schedule and capacity checks, offline.

Only the calendar and the blank duty sheet are inputs. The independent terms
below are transcribed from the public summaries linked in validation-24.md.
"""
from collections import Counter
import csv
from datetime import date, timedelta
import json
from math import ceil
from pathlib import Path


HERE = Path(__file__).resolve().parent
DAY = timedelta(days=1)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "duplicate calendar field")
    return result


def terms():
    expected = {}

    def group(start, close, horizon, keys):
        for key, count in keys:
            cycle = int(key.split("-")[0][1:])
            check(key not in expected, "duplicate reference key")
            expected[key] = dict(
                key=key, cycle=cycle, horizon=horizon, count=count, open=start, close=close,
                supplement=cycle == 13, announcement="2027-03-31" if horizon == "guidance" else None,
                earliest_certification=None if key == "c13-2026" else
                (date.fromisoformat(close) + DAY).isoformat(),
            )

    # Cycle 12 history, earlier annual terms and the Cycle 12 horizon table.
    group(None, "2027-04-30", "guidance", [("c4-guidance", 3), ("c6-guidance", 3)])
    annual_close = (date(2026, 12, 12) + 450 * DAY).isoformat()
    group(None, annual_close, "FY2026", [("c2-annual", 95), ("c3-annual", 50)])
    group("2027-01-01", "2027-06-30", "Q4 2026", [("c12-q4-2026", 181)])
    group("2027-01-01", "2027-06-30", "FY2026", [("c12-us-2026", 175)])
    group("2027-01-01", "2027-06-30", "foreign FY2026", [("c12-foreign-2026", 21)])
    group("2027-04-01", "2027-06-30", "Q1 2027", [
        ("c8-q1-1", 29), ("c8-q1-2", 31), ("c10-q1-1", 11), ("c10-q1-2", 4),
        ("c10-q1-3", 62), ("c11-q1-1", 27), ("c11-q1-2", 5), ("c12-q1-2027", 72),
    ])
    group("2027-07-01", "2027-09-30", "Q2 2027", [
        ("c7-q2-1", 29), ("c7-q2-2", 31), ("c11-q2-1", 26), ("c11-q2-2", 3),
        ("c12-q2-2027", 146),
    ])
    group("2027-10-01", "2027-12-31", "Q3 2027", [("c12-q3-2027", 181)])
    group("2028-01-01", "2028-06-30", "Q4 2027", [("c12-q4-2027", 181)])
    group("2028-01-01", "2028-06-30", "FY2027", [("c12-us-2027", 181)])
    group("2028-01-01", "2028-06-30", "foreign FY2027", [("c12-foreign-2027", 21)])
    group("2028-04-01", "2028-06-30", "Q1 2028", [("c12-q1-2028", 181)])
    group("2028-07-01", "2028-09-30", "Q2 2028", [("c12-q2-2028", 181)])
    group("2028-10-01", "2028-12-31", "Q3 2028", [("c12-q3-2028", 181)])
    # Cycle 13 handoff. Only the latter two have descriptive releases.
    group("2027-01-01", "2027-06-30", "base", [("c13-2026", 181)])
    group("2027-04-01", "2027-06-30", "Q1 2027", [("c13-q1-1", 181)])
    group("2028-01-01", "2028-06-30", "FY2027", [("c13-2027", 181)])
    return expected


def verify_calendar(rows):
    expected = terms()
    check(len(rows) == len({r["key"] for r in rows}) == len(expected) == 30, "key population")
    for row in rows:
        ref = expected.get(row["key"])
        check(row == ref and all(type(row[k]) is type(ref[k]) for k in row), "calendar row mismatch")
    original = [r for r in rows if not r["supplement"]]
    counts = Counter()
    for r in original:
        counts[r["close"]] += r["count"]
    check([counts[day] for day in sorted(counts)] == [6, 618, 235, 181, 145, 564, 181, 181],
          "original close totals")
    check(sum(r["count"] for r in original if r["cycle"] < 12) == 409, "earlier panels")
    check(sum(r["count"] for r in original if r["cycle"] == 12) == 1702, "Cycle 12")
    obligations = sum(r["count"] for r in rows)
    deadlines = obligations + sum(r["count"] for r in rows if r["announcement"])
    print(f"{len(rows)} entries, {len(original)} original keys, {sum(counts.values())} originals, "
          f"{obligations} planning units, {deadlines} source deadlines")


def exercise_controls(rows):
    # Keep the grand total fixed where possible. A count-only check misses these.
    keys = {r["key"]: i for i, r in enumerate(rows)}
    changes = [
        {"c8-q1-1": {"count": 31}, "c8-q1-2": {"count": 29}},
        {"c4-guidance": {"announcement": "2027-04-30"}},
        {"c12-us-2026": {"close": "2028-03-06"}},
        {"c13-2026": {"earliest_certification": "2027-07-01"}},
        {"c13-2027": {"supplement": 1}},
        {"c12-q3-2028": {"earliest_certification": "2028-12-31"}},
    ]
    for change in changes:
        example = rows.copy()
        for key, fields in change.items():
            i = keys[key]
            example[i] = rows[i] | fields
        try:
            verify_calendar(example)
        except ValueError:
            continue
        raise AssertionError(f"missed synthetic calendar change in {list(change)}")
    print(f"{len(changes)} synthetic discrepancies detected")


def verify_duties(rows, sheet):
    days = Counter()
    start = date(2026, 12, 17)
    for offset, item in enumerate(sheet):
        day = start + offset * DAY
        label = day.strftime("%d/%m/%Y")
        weekday = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[day.weekday()]
        check((item["utc_date"], item["weekday"]) == (label, weekday), f"duty date {label}")
        active = [r for r in rows if (r["open"] or "") <= day.isoformat() <= r["close"]]
        for extra, field in [(False, "active_original_keys"), (True, "supplemental_obligations")]:
            check(sorted(item[field].split()) == sorted(r["key"] for r in active if r["supplement"] == extra),
                  f"{field} on {label}")
        count = sum(r["count"] for r in active if not r["supplement"])
        check(item["original_calls"] == str(count), f"original count on {label}")
        days[count, sum(r["count"] for r in active if r["supplement"])] += 1
    check(days == {(151, 0): 15, (528, 181): 90, (769, 362): 30, (763, 362): 61}, "duty intervals")
    print(f"{sum(days.values())} duty dates matched")


def capacity_example():
    # Public group sizes, including the single inherited three-peer group.
    domestic = (43 + 3 + 42 + 61 + 32) * 3 + 1
    foreign = 57 + 6
    check((domestic, foreign) == (607 - 63, 21 * 3), "member cross-check")
    jan = 149 + (42 + 29) * 3 + 61 * 3 + (43 + 21) * 3
    apr = jan + (77 - 42 - 29) * 3
    check(jan == 607 + 149 - (6 * 3 + 1) and apr == 149 + 231 + 183 + 192, "issuer overlap")
    print(f"{domestic} domestic-form and {foreign} foreign-form members in Cycle 12")
    for month, roots in (("January", jan), ("April", apr)):
        print(f"{month} example, {roots} roots, {ceil(roots / 9)} s for roots rounded up, "
              f"{2 * roots / 9:.2f} s with one older page each at 9 requests/s")


if __name__ == "__main__":
    public = json.loads((HERE / "calendar.json").read_text(encoding="utf-8"), object_pairs_hook=unique)
    verify_calendar(public)
    exercise_controls(public)
    with (HERE / "daily-checklist.csv").open(encoding="utf-8", newline="") as handle:
        verify_duties(public, csv.DictReader(handle))
    capacity_example()
    print("Public planning only. Live coverage and independent custody remain unverified.")
