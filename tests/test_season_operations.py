"""Offline pressure, control, restore and oversight drills. No site mounts or live I/O."""
from datetime import datetime, timedelta
import json

import pytest

from collector import service
from collector.journal import digest, encode
from collector.vault import LockedBucket
from collector.watchdog import Receiver
from test_season_collection import FIRST, NOW, REF, Rig, FakeS3, FakeTime, FEED, events, rss

BEFORE = "2027-01-04T00:00:00Z"
AFTER = "2027-01-06T00:00:00Z"
EXPIRES = "2099-01-01T00:00:00Z"


def later(seconds):
    return (datetime.fromisoformat(NOW) + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")


def location(root, name):
    folder = root / name
    folder.mkdir(mode=0o700)
    return folder


def test_inventory_rollback_equivocation_and_crash(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "CONTROL", tmp_path)
    rig = Rig(location(tmp_path, "spool"))
    m = rig.open()
    path = tmp_path / "expected.json"
    for value in (b"{}", b"null", b"[]", b'{"as_of":null,"as_of":"x"}',
                  encode(dict(as_of=NOW, items=[[REF, " "]])),
                  encode(dict(as_of=NOW, items=[[REF, "x"]] * 2)),
                  encode(dict(as_of=NOW, items=[], raw="unsupported")),
                  encode(dict(as_of=later(1), items=[])), encode(dict(as_of=BEFORE, items=[]))):
        path.write_bytes(value)
        assert service.inventory(m, 60) == [] and rig.alarms.pop() == "external_inventory_unavailable"
    request = [[REF, "absent"]]
    path.write_bytes(encode(dict(as_of=NOW, items=request)))
    assert service.inventory(m, 60) == request
    m.j.lock.close()  # Lost power before run()
    m = rig.open()
    for delta, alarm in ((-1, "inventory_regressed"), (0, "inventory_conflict")):
        path.write_bytes(encode(dict(as_of=later(delta), items=[])))
        assert service.inventory(m, 60) == [] and rig.alarms.pop() == alarm
    rig.now = later(1)
    raw = encode(dict(as_of=rig.now, items=[]))
    path.write_bytes(raw)
    m.run(service.inventory(m, 60))
    m.j.close()
    assert "missed_publication" in rig.alarms
    assert events(rig.root, "inventory_check")[-1]["inventory_sha256"] == digest(raw)


def test_refusal_requires_fresh_event_specific_grant(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "CONTROL", tmp_path)
    rig = Rig(location(tmp_path, "spool"))
    rig.web[FEED] = (403, {}, b"stop")
    m = rig.open()
    m.run()
    group, response = next(iter(m.refusals.items()))
    grant = dict(schedule=m.schedule, group=group, response=response, valid_from=BEFORE, valid_until=AFTER)
    path = tmp_path / "reauthorize.json"
    for invalid in (dict(schedule="x"), dict(response=True), dict(response=response+1), dict(valid_until=NOW)):
        path.write_bytes(encode(grant | invalid))
        service.reauthorize(m)
        assert rig.alarms.pop() == "reauthorization_invalid" and m.blocks[group] is None
    path.write_bytes(encode(grant))
    service.reauthorize(m)
    assert group not in m.blocks
    m.j.close()
    m = rig.open()
    m.run()
    service.reauthorize(m)
    assert m.blocks[group] is None and m.refusals[group] > response
    assert len(rig.urls) == 2
    m.j.close()


def test_first_unprotected_event_age_survives_restart(tmp_path):
    rig = Rig(tmp_path)
    m = rig.open()
    m.run()
    m.j.close()
    rig.now = later(121)
    m = rig.open()
    m.run()
    assert service.protection_age(m.j, 0, rig.now) == 121
    assert service.protection_age(m.j, 1, rig.now) == 0
    assert service.protection_age(m.j, 2, rig.now) == 0
    m.j.close()


def test_restore_requires_valid_fenced_authority_and_pinned_stamps(tmp_path, monkeypatch):
    root = location(tmp_path, "spool")
    rig = Rig(root)
    m = rig.open()
    m.run()
    m.j.close()
    stores = [LockedBucket(FakeS3(), name, EXPIRES) for name in "ab"]
    tsa = FakeTime()
    pipeline = service.Pipeline(root, tsa, stores, rig.alarms.append)
    for lane in range(5):
        assert pipeline.step(lane)
    cfg = dict(purpose="independent-preservation-v1", valid_from=BEFORE, valid_until=AFTER,
               retain_until=EXPIRES, vaults=["a", "b"])
    checkpoint = dict(sequence=1, head=m.j.head, protected_anchors=pipeline.anchors)
    request = dict(purpose="independent-restore-v1", valid_from=BEFORE, valid_until=AFTER,
                   vault=1, anchor=pipeline.anchors[1],
                   stamps={"1": json.loads((root / "receipts/1-1.time").read_bytes())})
    dest = location(tmp_path, "dest")
    monkeypatch.setattr(service, "ROOT", dest)
    monkeypatch.setattr(service, "CONTROL", tmp_path)
    monkeypatch.setattr(service, "utc", lambda: NOW)
    calls = []
    monkeypatch.setattr(service, "bucket", lambda v, u: calls.append(v) or stores[1])
    with pytest.raises(RuntimeError):
        service.recover_site(cfg, request, checkpoint, tsa)
    (tmp_path / "STOP").touch()
    for invalid in (dict(vault=True), dict(valid_until=NOW), dict(valid_from=AFTER), dict(purpose=""),
                    dict(stamps={"1": {"version": "null", "digest": "0"*64}}),
                    dict(anchor=dict(request["anchor"], sequence=True))):
        with pytest.raises(RuntimeError):
            service.recover_site(cfg, request | invalid, checkpoint, tsa)
    with pytest.raises(RuntimeError):
        service.recover_site(dict(cfg, valid_until=NOW), request, checkpoint, tsa)
    assert not calls and not list(dest.iterdir())
    service.recover_site(cfg, request, checkpoint, tsa)
    assert calls == ["b"] and events(dest, "bundle") == events(root, "bundle")


def test_external_pages_silence_ack_restart_and_recurrence(tmp_path):
    root = location(tmp_path, "watchdog")
    pages, now = [], NOW
    def start():
        return Receiver(root, FIRST, tmp_path, 180, 60, pages.append, lambda: now)
    w = start()
    w.tick()
    assert pages[-1]["route"] == "primary"
    w.j.close()
    now = later(60)
    w = start()
    w.tick()
    assert pages[-1]["route"] == "alternate"
    ticket = pages[-1]["ticket"]
    (tmp_path / (ticket + ".ack")).touch()
    w.tick()
    assert pages[-1]["route"] == "acknowledged"
    (tmp_path / (ticket + ".close")).touch()
    w.tick()
    assert pages[-1]["ticket"] != ticket
    w.receive(encode(dict(signal="missed_publication", at=now)))
    ticket = w.open["missed_publication"]["ticket"]
    (tmp_path / (ticket + ".ack")).touch()
    w.tick()
    w.receive(encode(dict(signal="missed_publication", at=now)))
    (tmp_path / (ticket + ".close")).touch()
    w.tick()
    assert w.open["missed_publication"]["ticket"] != ticket
    w.alarm("transport_lost")
    w.tick()
    assert pages[-1]["route"] == "alternate"
    w.j.close()


def test_watchdog_never_accepts_stale_forged_or_rollback_heartbeat(tmp_path):
    pages, now = [], NOW
    w = Receiver(tmp_path, FIRST, tmp_path, 180, 60, pages.append, lambda: now)
    beat = dict(signal="heartbeat", at=NOW, batches=3, protected=0, pending=1)
    for fields in (dict(at=BEFORE), dict(at=AFTER), dict(protected=True), dict(pending=-1),
                   dict(signal="private_data"), dict(id="private_data"), dict(protected=4)):
        w.receive(encode(beat | fields))
    assert w.beat is None
    w.receive(encode(beat))
    now = later(120)
    w.receive(encode(dict(beat, batches=4, at=now)))
    w.receive(encode(dict(beat, batches=2, at=later(121))))
    w.receive(encode(beat))
    w.tick()
    assert {"protection_overdue", "replay_or_rollback", "stale_signal", "pending_originals",
            "invalid_signal"} <= w.open.keys()
    assert "heartbeat_missing" not in w.open and "private_data" not in str(pages)
    now = later(300)
    w.tick()
    assert "heartbeat_missing" in w.open
    w.j.close()


def test_public_ledger_every_forecast_single_source_minimum_and_shared_roots():
    from collector.plan import assess
    from test_season_collection import CALENDAR, order, plan, SEC, ISSUER
    windows = json.loads(CALENDAR)
    entries, calls, supplements = [], [], []
    for window in windows:
        for _ in range(window["count"]):
            # Synthetic ordinals only, without real assignments, identities or decisions.
            i = len(entries) + 1
            recorded = None if window["open"] else "2026-12-12T12:00:00Z"
            ref = f"{i:032x}"
            entries.append(order(dict(SEC, cik=f"{i:010}"), window["key"], ref, recorded))
            (supplements if window["supplement"] else calls).append(ref)
    assert len(calls) == 2111 and len(supplements) == 543
    schedule = plan(*entries)
    def active(day):
        return [schedule[ref]["window"] for ref in calls if schedule[ref]["start"] <= day < schedule[ref]["end"]]
    from collections import Counter
    assert Counter(active("2026-12-22T00:00:00Z")) == {
        "c4-guidance": 3, "c6-guidance": 3, "c2-annual": 95, "c3-annual": 50}
    assert len(active(NOW)) == 528
    assert len(active("2027-04-01T00:00:00Z")) == 769
    assert len(active("2027-05-01T00:00:00Z")) == 763
    assert len(active("2029-01-01T00:00:00Z")) == 0
    result = assess(CALENDAR, schedule, 9, 60, 180)
    assert result == dict(missing_source_classes=2, peak_distinct_roots=1131,
                          minimum_sweep_seconds=126, poll_too_short=True,
                          gap_at_risk=False, coverage_verified=False)
    supplements = [order(ISSUER, key, f"{i:032x}", "2026-12-12T12:00:00Z")
                   for i, key in enumerate(("c4-guidance", "c6-guidance"), 3000)]
    result = assess(CALENDAR, plan(*entries, *supplements), 4, 60, 180)
    assert result["missing_source_classes"] == 0 and result["peak_distinct_roots"] == 1132
    assert result["gap_at_risk"] and not result["coverage_verified"]


def test_supervised_watch_transmits_only_aggregates_and_replays(tmp_path, monkeypatch):
    from functools import partial
    from collector import monitor
    from test_season_collection import order, plan
    from test_season_sources import FEED, rss

    control = location(tmp_path, "control")
    root = location(tmp_path, "collector")
    alerts = []
    receiver = Receiver(location(tmp_path, "external"), FIRST, tmp_path, 180, 60,
                        alerts.append, lambda: NOW)
    rig = Rig(root, plan(order()))
    rig.web[FEED] = rss()
    (control / "expected.json").write_bytes(encode(dict(as_of=NOW, items=[[REF, "unseen"]])))
    (control / "checkpoint.json").write_bytes(encode(FIRST))
    stores = [LockedBucket(FakeS3(), name, EXPIRES) for name in "ab"]
    monkeypatch.setattr(service, "CONTROL", control)
    monkeypatch.setattr(service, "ROOT", root)
    monkeypatch.setattr(service, "utc", lambda: NOW)
    monkeypatch.setattr(service, "Monitor", partial(monitor.Monitor, now=lambda: NOW, sleep=rig.advance,
                                                   monotonic=lambda: rig.t))
    monkeypatch.setattr(monitor, "download", rig.get)
    handlers, notices = {}, []
    monkeypatch.setattr(service.signal, "signal", lambda sig, fn: handlers.update({sig: fn}))
    # Exercise real watch, shutdown and worker order without a timer or socket.
    workers = []
    monkeypatch.setattr(service.Pipeline, "start", lambda instance: workers.append(instance))
    def observe(code, **counts):
        message = encode(dict(signal=code, at=NOW, **counts))
        notices.append(message)
        receiver.receive(message)
        if code == "heartbeat":
            for lane in range(5):
                while workers[-1].step(lane):
                    pass
            handlers[service.signal.SIGTERM]()
    monkeypatch.setattr(service, "notice", observe)
    config = dict(valid_from=BEFORE, valid_until=AFTER, free_bytes=1, rps=5, poll_seconds=1,
                  gap_seconds=60, protection_seconds=120, contact="Synthetic")
    service.serve(config, rig.orders, FakeTime(), stores)
    receiver.tick()
    receiver.j.close()
    assert "missed_publication" in receiver.open and "invalid_signal" not in receiver.open
    assert all(all(s.encode() not in line for s in (REF, FEED, "unseen", "Synthetic")) for line in notices)
    assert min(workers[0].positions) > 0
    assert events(root, "inventory_check")[0]["items"] == [[REF, "unseen"]]
    m = rig.open()
    assert m.missing[REF] == {"unseen"}
    m.j.close()
