"""Offline custody simulations. No site files, dashboard, real issuers or network."""
from datetime import datetime, timedelta
from io import BytesIO
import json
from pathlib import Path
import subprocess

import pytest

from collector.journal import ZERO, Journal, batch, digest, encode, object_path
from collector.monitor import Monitor, load_orders
from collector.service import Pipeline
from collector.vault import LockedBucket, Timestamp, openssl, restore
from test_season_sources import FEED, MAIN, SEC, ISSUER, rss, main, bundle, rows, ARCHIVE

CALENDAR = (Path(__file__).resolve().parents[1] / "docs/outlook-acceptance/calendar.json").read_bytes()
FIRST = dict(sequence=0, head=ZERO)
NOW = "2027-01-05T00:00:00Z"
REF = "a" * 32
RELEASE = "https://issuer.invalid/first"


def order(source=ISSUER, window="c12-us-2026", ref=REF, recorded=None):
    return dict({k: v for k, v in source.items() if k not in ("start", "end")},
                id=ref, window=window, recorded=recorded)


def plan(*entries):
    raw = encode(entries or [order()])
    return load_orders(CALENDAR, raw, digest(raw))


def events(root, kind):
    return [e for path in sorted((root / "batches").glob("*.json"))
            for e in json.loads(path.read_bytes())["events"] if e["kind"] == kind]


class Rig:
    def __init__(self, root, orders=None):
        self.root = root
        self.root.chmod(0o700)
        self.orders = orders or plan()
        self.now, self.t = NOW, 0
        self.urls, self.alarms = [], []
        self.web = {FEED: rss(), RELEASE: b"original"}

    def open(self, pin=FIRST):
        return Monitor(self.root, pin, self.orders, "Synthetic", 4, 60, self.alarms.append,
                       now=lambda: self.now, request=self.get, sleep=self.advance, monotonic=lambda: self.t)

    def advance(self, duration):
        self.t += duration

    def get(self, url, agent):
        self.urls.append((url, self.t))
        data = self.web[url]
        if isinstance(data, list):
            data = data.pop(0)
        if isinstance(data, Exception):
            raise data
        return data if isinstance(data, tuple) else (200, {}, data)


def test_strict_schedule_and_blinding():
    for field in ("grade", "direction", "price", "start", "end", "ordinal", "score", "prediction"):
        with pytest.raises(RuntimeError):
            plan(dict(order(), **{field: 0}))
    with pytest.raises(RuntimeError):
        plan(order(), order())
    with pytest.raises(RuntimeError):
        load_orders(CALENDAR + b" ", b"[]", digest(b"[]"))
    with pytest.raises(RuntimeError):
        load_orders(CALENDAR, encode([order()]), ZERO)


@pytest.mark.parametrize("window", json.loads(CALENDAR), ids=lambda w: w["key"])
def test_all_original_windows_and_first_late_receipt(window, tmp_path):
    record = None if window["open"] else "2026-12-12T12:30:59.999999Z"
    rig = Rig(tmp_path, plan(order(window=window["key"], recorded=record)))
    start = datetime.fromisoformat(rig.orders[REF]["start"])
    end = datetime.fromisoformat(rig.orders[REF]["end"])
    assert start == (datetime.fromisoformat(window["open"] + "T00:00:00Z") if window["open"]
                     else datetime.fromisoformat(record) + timedelta(microseconds=1))
    assert end.date().isoformat() == (datetime.fromisoformat(window["close"]) + timedelta(days=1)).date().isoformat()
    rig.now = (start - timedelta(microseconds=1)).isoformat().replace("+00:00", "Z")
    m = rig.open()
    m.run()
    assert not rig.urls
    rig.now = rig.orders[REF]["start"]
    rig.web[FEED] = rss(date=rig.now)
    m.run()
    # Issuer feed evidence alone can never meet the supplemental filing requirement.
    assert events(tmp_path, "bundle")[0]["exceptions"] == (["filed", "eastern"] if window["supplement"] else [])
    rig.now = (end - timedelta(microseconds=1)).isoformat().replace("+00:00", "Z")
    m.run()
    rig.now = rig.orders[REF]["end"]
    m.run()
    assert "late_receipt" in events(tmp_path, "bundle")[-1]["exceptions"]
    assert len(events(tmp_path, "deadline")) == (2 if window["announcement"] else 1)
    rig.alarms.clear()
    rig.now = "2030-01-01T00:00:00Z"
    m.run()
    assert not rig.alarms
    m.j.close()


def test_sec_shared_rate_original_and_exhibits(tmp_path):
    rig = Rig(tmp_path, plan(order(SEC), order(SEC, "c13-2026", "b" * 32)))
    rig.web = {MAIN: main(rows(form="10-K")), **bundle(form="10-K")}
    m = rig.open()
    m.run()
    assert events(tmp_path, "bundle")[1]["exceptions"] == ["business_date_review"]
    assert len(rig.urls) == len(rig.web)
    assert all(b[1] - a[1] >= .25 for a, b in zip(rig.urls, rig.urls[1:]))
    assert len(events(tmp_path, "bundle")) == 2
    assert events(tmp_path, "candidate")[0]["event"]["eastern"] == "2027-01-03"
    assert all(ARCHIVE + "sales-ex99.htm" in b["files"] for b in events(tmp_path, "bundle"))
    m.run()
    assert len(rig.urls) == len(rig.web) + 1
    m.j.close()


@pytest.mark.parametrize("code", [403, 429])
def test_crash_immediately_after_refusal_keeps_shared_hold(tmp_path, code):
    rig = Rig(tmp_path)
    rig.web[FEED] = (code, {"Retry-After": "900"}, b"limit")
    m = rig.open()
    write = m.write

    def interrupt(kind, **fields):
        event = write(kind, **fields)
        if kind == "response":
            raise KeyboardInterrupt
        return event

    m.write = interrupt
    with pytest.raises(KeyboardInterrupt):
        m.run()
    m.j.lock.close()
    m = rig.open()
    m.run()
    assert len(rig.urls) == 1
    rig.now = "2027-01-05T00:15:00Z"
    rig.web[FEED] = rss()
    m.run()
    assert len(rig.urls) == (1 if code == 403 else 3)
    m.j.close()


def test_shutdown_and_missing_feed_do_not_erase_incomplete_original(tmp_path):
    rig = Rig(tmp_path, plan(order(window="c4-guidance", recorded="2026-12-12T12:00:00Z")))
    rig.web[RELEASE] = OSError()
    m = rig.open()
    m.run()
    assert len(rig.urls) == 4 and m.pending and not m.last
    assert rig.urls[-1][1] - rig.urls[1][1] >= 3
    pin = dict(sequence=m.j.n, head=m.j.head)
    m.j.close()
    rig.now = "2027-05-01T00:00:00Z"
    rig.web = {FEED: b"<rss><channel/></rss>", RELEASE: b"recovered"}
    m = rig.open(pin)
    m.run([(REF, "other")])
    assert not m.pending
    assert {"missed_publication", "coverage_gap", "source_item_absent",
            "reconcile_close", "timing_review"} <= set(rig.alarms)
    assert events(tmp_path, "bundle")[-1]["exceptions"] == ["late_receipt", "late_announcement_receipt"]
    assert len(events(tmp_path, "deadline")) == 2
    m.j.close()


def test_new_publication_after_guidance_cutoff_and_changed_bytes(tmp_path):
    rig = Rig(tmp_path, plan(order(window="c6-guidance", recorded="2026-12-12T01:00:00Z")))
    rig.now = "2027-04-01T00:00:00Z"
    rig.web[FEED] = rss(date=rig.now)
    m = rig.open()
    m.run()
    rig.web[RELEASE] = b"revision"
    m.run()
    assert "changed_document" in rig.alarms
    assert all(e["exceptions"] == ["late_announcement_receipt", "announcement_cutoff"] for e in events(tmp_path, "bundle"))
    for content in (b"revision", b"original"):
        assert object_path(tmp_path, digest(content)).read_bytes() == content
    m.j.close()


@pytest.mark.parametrize("delete", [False, True])
def test_tamper_crash_and_rollback(tmp_path, delete):
    rig = Rig(tmp_path)
    m = rig.open()
    m.run()
    pin = dict(sequence=m.j.n, head=m.j.head)
    with pytest.raises(BlockingIOError):
        rig.open()
    m.j.close()
    with pytest.raises(RuntimeError):
        rig.open(dict(sequence=pin["sequence"] + 1, head=pin["head"]))
    path = object_path(tmp_path, digest(b"original"))
    path.unlink()
    if not delete:
        path.write_bytes(b"modified")
    with pytest.raises((RuntimeError, FileNotFoundError)):
        rig.open(pin)


class FakeS3:
    def __init__(self):
        self.data = {}
        self.down = False

    def put_object(self, **req):
        if self.down:
            raise OSError
        assert req["IfNoneMatch"] == "*" and req["ObjectLockMode"] == "COMPLIANCE"
        key = req["Key"]
        if key in self.data:
            error = RuntimeError()
            error.response = dict(ResponseMetadata=dict(HTTPStatusCode=412))
            raise error
        self.data[key] = dict(req, VersionId=str(len(self.data) + 1))
        return self.data[key]

    def head_object(self, Bucket, Key):
        return self.data[Key]

    def get_object(self, Bucket, Key, VersionId):
        obj = self.data[Key]
        assert obj["VersionId"] == VersionId
        return dict(obj, Body=BytesIO(obj["Body"]))


class FakeTime:
    def issue(self, raw):
        return b"invented" + digest(raw).encode()

    def verify(self, raw, proof):
        if proof != self.issue(raw):
            raise ValueError


def test_secondary_restore_during_primary_loss_and_stale_rollback(tmp_path):
    rig = Rig(tmp_path)
    m = rig.open()
    m.run()
    rig.web[RELEASE] = b"later"
    m.run()
    m.j.close()
    clients = [FakeS3(), FakeS3()]
    vaults = [LockedBucket(c, "synthetic", "2099-01-01T00:00:00Z") for c in clients]
    pipeline = Pipeline(tmp_path, FakeTime(), vaults, rig.alarms.append)
    clients[0].down = True
    with pytest.raises(OSError):
        pipeline.step(1)
    for i in (0, 2, 4):
        while pipeline.step(i):
            pass
    assert pipeline.positions == [2, 0, 2, 0, 2]
    clients[0].down = False
    for i in (1, 3):
        while pipeline.step(i):
            pass
    assert min(pipeline.positions) == 2
    with pytest.raises(RuntimeError):
        vaults[1].store("batches/1", b"replacement")
    stamps = {str(i): json.loads((tmp_path / "receipts" / f"1-{i}.time").read_text()) for i in [1, 2]}
    dest = tmp_path / "restore"
    dest.mkdir(mode=0o700)
    anchor = pipeline.anchors[1]
    restore(dest, vaults[1], anchor, stamps, FakeTime())
    assert all(batch(dest, i).read_bytes() == batch(tmp_path, i).read_bytes() for i in [1, 2])
    Journal(dest, anchor, lambda e: None).close()
    batch(dest, 2).unlink()
    with pytest.raises(RuntimeError):
        Journal(dest, anchor, lambda e: None)
    clients[1].data["batches/1"]["ObjectLockMode"] = "GOVERNANCE"
    with pytest.raises(RuntimeError):
        vaults[1].get("batches/1", clients[1].data["batches/1"]["VersionId"])


def test_real_rfc3161_synthetic_signer_and_nonce(tmp_path):
    def run(*args):
        subprocess.run(["openssl", *args], cwd=tmp_path, check=True, capture_output=True)
    run("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=Test root",
        "-keyout", "root.key", "-out", "root.pem", "-addext", "basicConstraints=critical,CA:TRUE")
    run("req", "-new", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=Test timestamp",
        "-keyout", "key", "-out", "req")
    (tmp_path / "extensions").write_text("extendedKeyUsage=critical,timeStamping\nkeyUsage=critical,digitalSignature\n")
    run("x509", "-req", "-in", "req", "-CA", "root.pem", "-CAkey", "root.key",
        "-days", "1", "-extfile", "extensions", "-out", "tsa.pem")
    (tmp_path / "serial").write_text("01\n")
    (tmp_path / "conf").write_text(f"""[tsa]
default_tsa = local
[local]
serial = {tmp_path}/serial
signer_cert = {tmp_path}/tsa.pem
certs = {tmp_path}/root.pem
signer_key = {tmp_path}/key
signer_digest = sha256
default_policy = 1.2.3.4
digests = sha256
ess_cert_id_chain = no
""")
    tsa = Timestamp("https://clock.invalid/sign", tmp_path / "root.pem", "1.2.3.4")

    def sign(query):
        (tmp_path / "query").write_bytes(query)
        return openssl("-reply", "-config", str(tmp_path / "conf"), "-queryfile", str(tmp_path / "query"))

    tsa.request = sign
    first = encode(dict(events=[dict(at="2020-01-01T00:00:00Z")]))
    proof = tsa.issue(first)
    with pytest.raises(RuntimeError):
        tsa.verify(first, encode(dict(json.loads(proof), received="2000-01-01T00:00:00Z")))
    with pytest.raises(RuntimeError):
        tsa.issue(encode(dict(events=[dict(at="2099-01-01T00:00:00Z")])))
    with pytest.raises(subprocess.CalledProcessError):
        tsa.verify(b"other", proof)
    mixed = dict(json.loads(proof), query=json.loads(tsa.issue(first))["query"])
    with pytest.raises(subprocess.CalledProcessError):
        tsa.verify(first, encode(mixed))


def test_interrupted_scan_recovers_evicted_candidate_and_current_feed(tmp_path):
    rig = Rig(tmp_path)
    m = rig.open()
    write = m.write

    def interrupt(kind, **fields):
        event = write(kind, **fields)
        if kind == "response":
            raise KeyboardInterrupt
        return event

    m.write = interrupt
    with pytest.raises(KeyboardInterrupt):
        m.run()
    m.j.lock.close()
    rig.web[FEED] = rss(link="/second").replace(b"abc", b"second")
    rig.web["https://issuer.invalid/second"] = b"current"
    m = rig.open()
    m.run()
    assert len(events(tmp_path, "bundle")) == 2
    assert {"interrupted_scan", "source_item_absent"} <= set(rig.alarms)
    m.j.close()


def test_order_replacement_and_distinct_late_publication(tmp_path):
    a, b = order(), order(ref="b" * 32)
    rig = Rig(tmp_path, plan(a, b))
    rig.now = "2027-07-01T00:00:00Z"
    rig.web[FEED] = rss(date=rig.now)
    m = rig.open()
    m.run()
    assert events(tmp_path, "bundle")[0]["exceptions"] == ["late_publication", "late_receipt"]
    m.j.close()
    with pytest.raises(RuntimeError):
        Rig(tmp_path, plan(b, a)).open()


def test_boundary_blocks_preopening_cache_and_identity_changes_alarm(tmp_path):
    rig = Rig(tmp_path, plan(order(window="c4-guidance", recorded="2026-12-12T00:00:00Z"),
                             order(window="c8-q1-1", ref="b" * 32)))
    rig.now = "2027-03-31T23:59:59Z"
    m = rig.open()
    rig.web[FEED] = [rss(), rss(date="2027-04-01T00:00:01Z", link="/new")]
    rig.web["https://issuer.invalid/new"] = b"new"
    get = rig.get

    def cross(url, agent):
        if url == RELEASE:
            rig.now = "2027-04-01T00:00:03Z"
        return get(url, agent)

    m.request = cross
    m.run()
    assert [u for u, t in rig.urls].count(FEED) == 2
    assert len(events(tmp_path, "candidate")) == 2
    assert events(tmp_path, "bundle")[0]["exceptions"] == ["late_announcement_receipt"]
    rig.web[FEED] = rss(date="2027-04-01T00:00:01Z", link="/new")
    m.run()
    assert "identity_conflict" in rig.alarms
    m.j.close()


def test_clock_regression_inside_request_persists_on_replay(tmp_path):
    rig = Rig(tmp_path)
    m = rig.open()

    def backwards(url, agent):
        rig.now = "2027-01-04T23:59:57Z"
        return rig.get(url, agent)

    m.request = backwards
    m.run()
    assert "clock_regressed" in rig.alarms
    assert "clock_review" in events(tmp_path, "bundle")[0]["exceptions"]
    m.j.close()
    rig.now = "2027-01-06T00:00:00Z"
    rig.alarms.clear()
    m = rig.open()
    assert "clock_regressed" in rig.alarms
    m.j.close()


def test_power_loss_after_durable_batch(tmp_path, monkeypatch):
    j = Journal(tmp_path, FIRST, lambda e: None)
    j.record("a")
    j.record("b")
    original = Path.unlink

    def crash(path, *a, **kw):
        if path == j.path(2):
            raise OSError
        return original(path, *a, **kw)

    with monkeypatch.context() as mock:
        mock.setattr(Path, "unlink", crash)
        with pytest.raises(OSError):
            j.close()
    replay = []
    current = Journal(tmp_path, FIRST, replay.append)
    assert [e["id"] for e in replay] == [1, 2] and current.n == 1
    current.close()


def test_proof_tampering_prior_to_replication_and_resume(tmp_path):
    rig = Rig(tmp_path)
    m = rig.open()
    m.run()
    m.j.close()
    targets = [LockedBucket(FakeS3(), name, "2099-01-01T00:00:00Z") for name in "ab"]
    pipeline = Pipeline(tmp_path, FakeTime(), targets, rig.alarms.append, m.j.heads)
    for i in range(3):
        assert pipeline.step(i)
    proof = tmp_path / "proofs" / "000000000001.json"
    correct = proof.read_bytes()
    proof.unlink()
    proof.write_bytes(b"incorrect")
    for i in (3, 4):
        with pytest.raises(RuntimeError):
            pipeline.step(i)
    assert min(pipeline.positions) == 0
    proof.write_bytes(correct)
    assert pipeline.step(3) and pipeline.step(4)
    again = Pipeline(tmp_path, FakeTime(), targets, rig.alarms.append)
    pin = dict(sequence=1, head=m.j.head, protected_anchors=pipeline.anchors)
    for value in (True, "null", ""):
        with pytest.raises(RuntimeError):
            again.resume(dict(pin, protected_anchors=[dict(pipeline.anchors[0], version=value), pipeline.anchors[1]]))
    assert max(again.positions) == 0
    again.resume(pin)
    assert min(again.positions) == 1
