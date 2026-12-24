"""Read-only evidence diagnostics against invented orders, clocks and journal snapshots."""
import json
from pathlib import Path
import sys

import pytest

from collector import continuity
from collector.journal import batch, digest, encode
from test_season_collection import CALENDAR, FEED, REF, Rig, order, plan
from test_season_sources import MAIN, SEC, main, rows

RECORDED = "2026-12-23T23:59:59.999999Z"
START = "2026-12-24T00:00:00Z"
END = "2026-12-24T00:01:00Z"
LATE = "2026-12-24T00:01:00.000001Z"
NOW = "2027-07-02T00:00:00Z"


def setup(root, entries=None):
    if entries is None:
        entries = [order(SEC, w["key"], f"{i:032x}", RECORDED)
                   for i, w in enumerate(json.loads(CALENDAR)[:4])]
        entries += [order(window=k, ref=r * 32, recorded=RECORDED)
                    for k, r in (("c4-guidance", "a"), ("c6-guidance", "b"))]
        entries += [order(SEC, ref="f" * 32)]  # A future window.
    rig = Rig(root, plan(*entries))
    rig.raw = encode(entries)
    rig.web[MAIN] = main({k: [] for k in rows()})
    rig.web[FEED] = b"<rss><channel/></rss>"
    rig.now = START
    return rig


def pin(rig, m, cutoff=END):
    m.j.close()
    return dict(purpose="independent-continuity-v1", orders_sha256=digest(rig.raw),
                sequence=m.j.n, head=m.j.head, as_of=cutoff, gap_seconds=60,
                valid_from=START, valid_until="2029-01-01T00:00:00Z")


def inspect(rig, control):
    return continuity.inspect_snapshot(rig.root, CALENDAR, rig.raw, control, lambda: NOW)


def test_full_source_mix_shared_roots_and_tail(tmp_path):
    rig = setup(tmp_path)
    m = rig.open()
    m.run()
    control = pin(rig, m)
    assert len(rig.urls) == 2
    def files():
        return {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    before = files()
    result = inspect(rig, control)
    assert result == dict(coverage_verified=False, as_of=END, orders_due=6,
                          orders_without_complete_scan=0, missing_source_classes=0, alarms=0,
                          incomplete_scans=0, orders_over_gap=0, scans_crossing_close=0,
                          unfinished_root_reads=0, scans_crossing_announcement=0)
    assert inspect(rig, control | dict(as_of=LATE))["orders_over_gap"] == 6
    assert before == files()


def test_one_failed_root_and_internal_gap_across_restart(tmp_path):
    rig = setup(tmp_path)
    m = rig.open()
    rig.web[FEED] = b"bad"
    m.run()
    partial = inspect(rig, pin(rig, m))
    assert partial["orders_without_complete_scan"] == partial["incomplete_scans"] == 2
    assert partial["alarms"] >= 2
    rig.now = END
    rig.web[FEED] = b"<rss><channel/></rss>"
    m = rig.open()
    m.run()
    rig.now = "2026-12-24T00:02:01Z"
    m.run()
    report = inspect(rig, pin(rig, m, rig.now))
    assert report["orders_over_gap"] == 6 and report["orders_without_complete_scan"] == 0
    assert report["incomplete_scans"] == 2


def test_cache_does_not_move_observation_to_later_scan(tmp_path):
    rig = setup(tmp_path, [order(window="c4-guidance", recorded=RECORDED, ref=r * 32) for r in "ab"])
    m = rig.open()
    original = m.boundaries
    def delay(o):
        if o["id"].startswith("b"):
            rig.now = "2026-12-24T00:00:50Z"
        original(o)
    m.boundaries = delay
    m.run()
    result = inspect(rig, pin(rig, m, LATE))
    assert len(rig.urls) == 1 and result["orders_over_gap"] == 2
    assert result["missing_source_classes"] == 5


def test_post_close_reconciliation_never_fills_absent_scans(tmp_path):
    rig = setup(tmp_path, [order()])
    rig.now = "2027-06-30T23:59:59Z"
    m = rig.open()
    fetch = m.request
    def delay(*args):
        rig.now = "2027-07-01T00:00:00Z"
        return fetch(*args)
    m.request = delay
    m.run()
    m.run()
    result = inspect(rig, pin(rig, m, rig.now))
    assert result["orders_over_gap"] == result["orders_without_complete_scan"] == result["scans_crossing_close"] == 1


@pytest.mark.parametrize("change", [dict(sequence=True), dict(head="1"*64), dict(orders_sha256="bad"),
                                     dict(gap_seconds=True), dict(gap_seconds=0), dict(purpose="watch"),
                                     dict(valid_until=NOW), dict(as_of=RECORDED), dict(as_of="2030-01-01T00:00:00Z"),
                                     dict(unknown=True)])
def test_bad_authority_or_snapshot_never_returns_counts(tmp_path, change):
    rig = setup(tmp_path)
    m = rig.open()
    m.run()
    with pytest.raises((RuntimeError, KeyError)):
        inspect(rig, pin(rig, m) | change)


@pytest.mark.parametrize("defect", ["tamper", "missing", "extra", "link", "regression", "different_plan"])
def test_corrupt_or_mismatched_batches(tmp_path, defect):
    rig = setup(tmp_path)
    m = rig.open()
    m.run()
    rig.now = RECORDED if defect == "regression" else END
    m.write("start", schedule=m.schedule)
    m.run()
    control = pin(rig, m)
    p = batch(tmp_path, 1)
    if defect == "tamper":
        p.chmod(0o600)
        p.write_bytes(p.read_bytes().replace(b'"count":0', b'"count":1'))
    if defect == "missing":
        p.unlink()
    if defect == "extra":
        (p.parent / "unknown").touch()
    if defect == "link":
        p.rename(tmp_path / "other")
        p.symlink_to(tmp_path / "other")
    if defect == "different_plan":
        rig.raw = encode(json.loads(rig.raw)[1:])
        control["orders_sha256"] = digest(rig.raw)
    with pytest.raises(RuntimeError):
        inspect(rig, control)


def test_cli_redacts_and_returns_review_status(tmp_path, monkeypatch, capsys):
    (tmp_path / "snapshot").mkdir()
    rig = setup(tmp_path / "snapshot")
    m = rig.open()
    m.run()
    control = pin(rig, m)
    directory = tmp_path / "control"
    directory.mkdir()
    (directory / "orders.json").write_bytes(rig.raw)
    (tmp_path / "calendar.json").write_bytes(CALENDAR)
    monkeypatch.setattr(continuity, "Path", lambda p: tmp_path / Path(p).name)
    monkeypatch.setattr(sys, "argv", ["continuity"])
    for change, status in [({}, 0), (dict(as_of=LATE), 2), (dict(head=FEED), 2)]:
        (directory / "continuity.json").write_bytes(encode(control | change))
        assert continuity.main(lambda: NOW) == status
        output = capsys.readouterr()
        assert not output.err and all(v not in output.out for v in (REF, FEED, MAIN, control["head"]))
        assert json.loads(output.out)["coverage_verified"] is False


def test_incomplete_root_retained_after_restart(tmp_path):
    rig = setup(tmp_path)
    m = rig.open()
    m.cache = {}
    m.fetch(rig.orders[REF], FEED, None)
    m.j.close()
    m = rig.open()
    assert inspect(rig, pin(rig, m))["unfinished_root_reads"] == 1


def test_announcement_crossing_is_separate_from_periodic_close(tmp_path):
    rig = setup(tmp_path, [order(window="c4-guidance", recorded=RECORDED)])
    rig.now = "2027-03-31T23:59:59Z"
    m = rig.open()
    fetch = m.request
    def delay(*args):
        rig.now = "2027-04-01T00:00:00Z"
        return fetch(*args)
    m.request = delay
    m.run()
    result = inspect(rig, pin(rig, m, rig.now))
    assert result["scans_crossing_announcement"] == 1
    assert result["scans_crossing_close"] == 0


def test_authority_checked_before_orders_and_each_batch(tmp_path):
    rig = setup(tmp_path)
    m = rig.open()
    m.run()
    m.run()
    control = pin(rig, m)
    reads = []
    def read_orders():
        reads.append(True)
        return rig.raw
    for expiry in (0, 1, 2, 3):
        clock = iter([NOW] * expiry + [control["valid_until"]])
        with pytest.raises(RuntimeError):
            continuity.inspect_snapshot(tmp_path, CALENDAR, read_orders, control, lambda: next(clock))
        assert len(reads) == expiry


def test_public_january_member_load_with_overlap(tmp_path):
    """One invented SEC root per member. No live I/O, network latency or other users."""
    from datetime import datetime, timedelta
    from collector.monitor import Monitor
    from collector.plan import assess
    from test_season_collection import FIRST
    from test_season_sources import SUB

    entries = []
    for window, members in (("c12-us-2026", range(1, 526)), ("c12-q4-2026", range(1, 545)),
                            ("c12-foreign-2026", range(545, 608))):
        for member in members:
            entries.append(order(dict(SEC, cik=f"{member:010}"), window, f"{len(entries):032x}"))
    rig = setup(tmp_path, entries)
    estimate = assess(CALENDAR, rig.orders, 9, 60, 180)
    assert estimate["peak_distinct_roots"] == 607 and estimate["minimum_sweep_seconds"] == 68
    assert estimate["poll_too_short"] and not estimate["gap_at_risk"]
    for n in range(1, 608):
        cik = f"{n:010}"
        rig.web[f"{SUB}CIK{cik}.json"] = main({k: [] for k in rows()}, cik=cik)
    def clock():
        instant = datetime.fromisoformat("2027-01-01T00:00:00Z") + timedelta(seconds=rig.t)
        return instant.isoformat().replace("+00:00", "Z")
    m = Monitor(tmp_path, FIRST, rig.orders, "Synthetic", 9, 180, rig.alarms.append,
                now=clock, request=rig.get, sleep=rig.advance, monotonic=lambda: rig.t)
    m.run()
    assert len(rig.urls) == 607 and rig.t == pytest.approx(607 / 9)
    report = inspect(rig, pin(rig, m, clock()) | dict(gap_seconds=180))
    assert report["orders_due"] == len(entries) and report["orders_over_gap"] == 0
    assert report["missing_source_classes"] > 0 and not report["coverage_verified"]


def test_two_sweeps_with_history_and_synthetic_response_delay(tmp_path):
    """Timing stress only. One history page and 150 ms per request, including the first."""
    from datetime import datetime, timedelta
    from collector.monitor import Monitor
    from test_season_collection import FIRST
    from test_season_sources import SUB

    entries = [order(dict(SEC, cik=f"{i:010}"),
                     "c12-q4-2026" if i <= 544 else "c12-foreign-2026", f"{i:032x}")
               for i in range(1, 608)]
    rig = setup(tmp_path, entries)
    blank = {k: [] for k in rows()}
    def request(url, agent):
        rig.advance(0.15)
        cik = url.removeprefix(SUB)[3:13]
        page = f"CIK{cik}-submissions-001.json"
        if url == SUB + page:
            return 200, {}, encode(blank)
        assert url == SUB + f"CIK{cik}.json"
        return 200, {}, main(blank, files=[dict(name=page, filingCount=0)], cik=cik)
    def clock():
        instant = datetime.fromisoformat("2027-01-01T00:00:00Z") + timedelta(seconds=rig.t)
        return instant.isoformat().replace("+00:00", "Z")
    m = Monitor(tmp_path, FIRST, rig.orders, "Synthetic", 9, 180, rig.alarms.append,
                now=clock, request=request, sleep=rig.advance, monotonic=lambda: rig.t)
    m.run()
    first = rig.t
    m.run()
    assert rig.t - first == pytest.approx(182.1)
    report = inspect(rig, pin(rig, m, clock()) | dict(gap_seconds=180))
    assert report["orders_over_gap"] == 607 and report["orders_without_complete_scan"] == 0
    assert not report["incomplete_scans"] and not report["coverage_verified"]


def test_page_becomes_another_orders_root(tmp_path):
    second = FEED + "/more"
    rig = setup(tmp_path, [order(window="c4-guidance", recorded=RECORDED),
                           dict(order(window="c6-guidance", recorded=RECORDED, ref="b"*32), feed=second)])
    rig.web[FEED] = (b'<rss xmlns:a="http://www.w3.org/2005/Atom"><channel>'
                     b'<a:link rel="next" href="/news/more"/></channel></rss>')
    rig.web[second] = b"<rss><channel/></rss>"
    m = rig.open()
    m.run()
    result = inspect(rig, pin(rig, m))
    assert len(rig.urls) == 2 and result["orders_without_complete_scan"] == result["incomplete_scans"] == 0


@pytest.mark.parametrize("kind,change", [
    ("batch", dict(sequence=True)), ("batch", dict(format=True)), ("response", dict(status=403)),
    ("response", dict(bytes=0)), ("response", dict(sha256="invalid")), ("response", dict(attempt=999)),
    ("response", dict(headers={"Content-Length": "0"})), ("reuse", dict(bytes=0)),
])
def test_inconsistent_metadata_even_when_pinned(tmp_path, kind, change):
    rig = setup(tmp_path)
    m = rig.open()
    m.run()
    control = pin(rig, m)
    path = batch(tmp_path, 1)
    data = json.loads(path.read_bytes())
    target = data if kind == "batch" else next(e for e in data["events"] if e["kind"] == kind)
    target.update(change)
    path.chmod(0o600)
    path.write_bytes(encode(data))
    with pytest.raises(RuntimeError):
        inspect(rig, control | dict(head=digest(encode(data))))
