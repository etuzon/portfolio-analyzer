"""Offline year-end capacity exercise. All identities, responses and timings are invented."""
from collections import Counter
from datetime import datetime, timedelta

import pytest

from collector.journal import encode
from collector.monitor import Monitor
from collector.plan import assess
from test_season_collection import CALENDAR, FEED, FIRST, order
from test_season_continuity import inspect, pin, setup
from test_season_sources import ISSUER, SEC, SUB, main, rows


def rollover_orders():
    # Start a minute before midnight to isolate the transition, not prior continuity.
    recorded = "2026-12-31T23:58:59.999999Z"
    entries = []

    def add(source, window, prior=False):
        entries.append(order(source, window, f"{len(entries):032x}", recorded if prior else None))

    # Illustrative overlap from validation-24.md. Adjacent orders maximize reuse.
    for member in range(1, 738):
        sec = dict(SEC, cik=f"{member:010}")
        if member <= 6:
            window = "c4-guidance" if member <= 3 else "c6-guidance"
            add(sec, window, True)
            add(dict(ISSUER, feed=f"{FEED}/{member}"), window, True)
        if 5 <= member <= 149:
            add(sec, "c2-annual" if member <= 99 else "c3-annual", True)
        if 131 <= member <= 674:
            add(sec, "c12-q4-2026")
            # Six returning groups (19 members) have earlier annual orders.
            if member >= 150:
                add(sec, "c12-us-2026")
            if member in (131, 135, 138, 141, 144, 147) or (member >= 150 and member % 3 == 0):
                add(sec, "c13-2026")
        elif member > 674:
            add(sec, "c12-foreign-2026")
    return entries


@pytest.mark.parametrize("quota,delay,seconds,gaps", [
    (9, 0, 1480 / 9, 0),
    (8, 0, 185, 1470),
    (9, 0.150, 222, 1470),
])
def test_year_end_sweeps(tmp_path, quota, delay, seconds, gaps):
    rig = setup(tmp_path, rollover_orders())
    assert Counter(o["window"] for o in rig.orders.values()) == {
        "c4-guidance": 6, "c6-guidance": 6, "c2-annual": 95, "c3-annual": 50,
        "c12-q4-2026": 544, "c12-us-2026": 525, "c12-foreign-2026": 63, "c13-2026": 181,
    }
    floor = assess(CALENDAR, rig.orders, quota, 60, 180)
    assert floor["peak_distinct_roots"] == 743
    assert floor["poll_too_short"] and not floor["gap_at_risk"]
    blank = {key: [] for key in rows()}
    for member in range(1, 738):
        cik = f"{member:010}"
        page = f"CIK{cik}-submissions-001.json"
        rig.web[SUB + f"CIK{cik}.json"] = main(blank, files=[dict(name=page, filingCount=0)], cik=cik)
        rig.web[SUB + page] = encode(blank)
    for member in range(1, 7):
        rig.web[f"{FEED}/{member}"] = b"<rss><channel/></rss>"

    start = datetime.fromisoformat("2026-12-31T23:59:00Z")

    def clock():
        return (start + timedelta(seconds=rig.t)).isoformat().replace("+00:00", "Z")

    def request(url, agent):
        rig.advance(delay)
        return rig.get(url, agent)

    monitor = Monitor(tmp_path, FIRST, rig.orders, "Synthetic", quota, 180, rig.alarms.append,
                      now=clock, request=request, sleep=rig.advance, monotonic=lambda: rig.t)
    monitor.run()
    assert len(rig.urls) == 304 and rig.t < 60
    rig.advance(60 - rig.t)
    assert clock() == "2027-01-01T00:00:00Z"
    monitor.run()
    first = rig.t
    assert len(rig.urls) == 304 + 1480
    monitor.run()
    assert len(rig.urls) == 304 + 2 * 1480
    assert rig.t - first == pytest.approx(seconds)
    report = inspect(rig, pin(rig, monitor, clock()) | dict(gap_seconds=180))
    assert report["orders_due"] == 157 + 544 + 525 + 181 + 63
    assert report["missing_source_classes"] == report["incomplete_scans"] == 0
    assert report["orders_without_complete_scan"] == report["unfinished_root_reads"] == 0
    assert report["orders_over_gap"] == gaps
    assert report["coverage_verified"] is False
