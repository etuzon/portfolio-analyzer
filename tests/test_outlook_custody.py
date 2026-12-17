"""Synthetic post-close handoffs. Never open the registration or an actual release."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import hashlib
import json

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import pytest

from app import outlook_custody as custody


AFTER = datetime.fromisoformat("2028-07-01T00:00:01Z")
KEY = "c12-q1-2027"


def encode(item):
    return json.dumps(item, separators=(",", ":"), sort_keys=True).encode("utf-8")


def digest(value):
    return hashlib.sha256(value).hexdigest()


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.delenv("OUTLOOK_RELEASE_DIR", raising=False)
    monkeypatch.delenv("OUTLOOK_TRUST_SHA256", raising=False)


def test_public_totals_windows_and_utc_boundaries(monkeypatch):
    monkeypatch.setenv("OUTLOOK_RELEASE_DIR", "/disabled")
    monkeypatch.setattr(custody, "_read", lambda _: pytest.fail("No window has closed"))
    windows, results = custody.calendar_today(datetime.fromisoformat("2027-05-01T00:45:00+01:00"))
    assert not results
    assert sum(w["count"] for w in windows if w["cycle"] <= 11) == 409
    assert len([w for w in windows if w["cycle"] <= 11]) == 15
    assert sum(w["count"] for w in windows if w["cycle"] == 12) == 1702
    assert sum(w["count"] for w in windows if not w["supplement"]) == 2111
    assert all(w["count"] == 181 for w in windows if w["supplement"])
    assert sum(w["count"] for w in windows if w["horizon"] == "Q1 2027" and not w["supplement"]) == 241
    assert all(w["status"] == "open" for w in windows if w["horizon"] == "guidance")
    assert all(w["announcement"] == "2027-03-31" for w in windows if w["horizon"] == "guidance")
    assert all(w["status"] == "upcoming" for w in windows if w["horizon"] == "Q2 2027")
    assert all(w["close"] == "2028-03-06" for w in windows if w["cycle"] in (2, 3))
    with pytest.raises(ValueError):
        custody.ingest(datetime(2027, 12, 1))


def test_no_configuration_does_no_io(monkeypatch):
    monkeypatch.setattr(custody, "_read", lambda _: pytest.fail("No configured handoff"))
    assert custody.ingest(AFTER) == {"accepted": 0, "rejected": 0}
    assert custody.calendar_today(AFTER)[1] == []


@pytest.fixture
def authority(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    (root / "archive").mkdir()
    (root / "inbox").mkdir()
    monkeypatch.setenv("OUTLOOK_RELEASE_DIR", str(root))
    roles = ("selection", "custody", "accounting", "grading")
    private = {role: Ed25519PrivateKey.generate() for role in roles}
    trust = {"keys": {r: k.public_key().public_bytes_raw().hex() for r, k in private.items()}, "windows": {}}
    # Made-up cell sizes satisfying public planning counts only, never actual panel membership.
    extra = 7
    for key, window in custody._RELEASABLE.items():
        n = 1
        if window["cycle"] == 12:
            n = 10 + int(extra > 0)
            extra -= 1
        trust["windows"][key] = {"lock": digest(key.encode()), "panels": [window["count"] - n + 1] + [1] * (n - 1)}

    def pin():
        raw = encode(trust)
        (root / "trust.json").write_bytes(raw)
        monkeypatch.setenv("OUTLOOK_TRUST_SHA256", digest(raw))

    pin()

    def issue(key=KEY, at="2027-07-01T00:00:00Z", modify=lambda x: None):
        window = custody._RELEASABLE[key]
        scope = trust["windows"][key]
        proof = {r: {"at": at, "digest": digest(r.encode())} for r in roles}
        cells = []
        for i, count in enumerate(scope["panels"], 1):
            reasons = dict(unavailable=0, unresolved=0, incompatible=0, late=0, missing_peer=0, withheld=0)
            reasons["unavailable"] = int(i == 1)
            graded = count - reasons["unavailable"]
            correct = None if window["horizon"] == "guidance" or not graded else 0
            cells.append(dict(panel=i, graded=graded, correct=correct, reasons=reasons))
        proof["grading"]["cells"] = cells
        modify(proof)
        chain = {"protocol": "outlook-release-v1", "window": window, **scope}
        for role in roles:
            chain[role] = proof[role]
            sig = private[role].sign(encode(chain)).hex()
            proof[role]["signature"] = sig
        path = root / "inbox" / (key + ".json")
        path.write_bytes(encode(proof))
        return path

    return root, issue, trust, pin


def test_no_reads_during_protected_window_in_either_workflow(authority, monkeypatch):
    root, issue, *_ = authority
    issue()
    read = custody._read
    opened = []

    def audit(path):
        opened.append(path.name)
        return read(path)

    monkeypatch.setattr(custody, "_read", audit)
    last = datetime.fromisoformat("2027-07-01T02:59:59.999999+03:00")
    assert custody.ingest(last)["accepted"] == 0
    assert custody.calendar_today(last)[1] == []
    assert set(opened) == {"trust.json", "c4-guidance.json", "c6-guidance.json"}
    assert list((root / "archive").iterdir()) == []
    assert custody.ingest(datetime.fromisoformat("2027-07-01T00:00:00Z"))["accepted"] == 1


def test_concurrent_publish_replay_and_changed_grade(authority):
    root, issue, *_ = authority
    path = issue()
    assert custody.calendar_today(AFTER)[1] == []
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(custody.ingest, [AFTER] * 12))
    assert sum(row["accepted"] for row in results) == 1
    assert not any(row["rejected"] for row in results)
    archive = root / "archive" / path.name
    original = archive.read_bytes()
    assert original == path.read_bytes()
    windows, releases = custody.calendar_today(AFTER)
    assert next(w for w in windows if w["key"] == KEY)["status"] == "released"
    assert len(releases) == 1
    released = releases[0]
    assert released["graded"] == 71 and released["ungraded"] == 1
    assert released["correct"] is None and released["cells"][0]["correct"] == 0
    assert "signature" not in str(released) and "digest" not in str(released)
    issue(modify=lambda p: p["grading"]["cells"][0].update(correct=1))
    assert custody.ingest(AFTER)["rejected"] == 1
    assert archive.read_bytes() == original
    assert custody.calendar_today(AFTER)[1] == releases


@pytest.mark.parametrize("modify", [
    lambda p: p["grading"]["cells"].pop(),
    lambda p: p["grading"]["cells"][0].update(panel=2),
    lambda p: p["grading"]["cells"][0].update(graded=True),
    lambda p: p["grading"]["cells"][0].update(correct=999),
    lambda p: p["grading"]["cells"][0].update(correct=-1),
    lambda p: p["grading"]["cells"][0].update(symbol="TEST"),
    lambda p: p["grading"]["cells"][0]["reasons"].update(late=-1, missing_peer=1),
    lambda p: p["grading"]["cells"][0]["reasons"].update(unresolved=1),
    lambda p: p["selection"].update(at="2027-06-30T23:59:59Z"),
    lambda p: p["grading"].update(at="2028-07-01T00:00:02Z"),
    lambda p: p["accounting"].update(at="2027-07-02T00:00:00Z"),
    lambda p: p["grading"].update(at="2027-07-01"),
    lambda p: p["grading"].update(promote=True),
])
def test_invalid_even_if_signed(authority, modify):
    root, issue, *_ = authority
    issue(modify=modify)
    assert custody.ingest(AFTER) == {"rejected": 1, "accepted": 0}
    assert not list((root / "archive").iterdir())


@pytest.mark.parametrize("change", ["signature", "role", "scope", "duplicate", "oversize", "symlink"])
def test_rejects_forgery_and_unsafe_files(authority, change):
    root, issue, *_ = authority
    path = issue()
    packet = json.loads(path.read_bytes())
    if change == "signature":
        packet["grading"]["cells"][0].update(correct=1)
        path.write_bytes(encode(packet))
    elif change == "role":
        packet["accounting"] = packet["custody"]
        path.write_bytes(encode(packet))
    elif change == "scope":
        path.rename(root / "inbox" / "c12-q2-2027.json")
    elif change == "duplicate":
        path.write_bytes(b'{"selection":{},' + path.read_bytes()[1:])
    elif change == "oversize":
        path.write_bytes(path.read_bytes() + b" " * 131072)
    else:
        dest = root / "elsewhere"
        path.rename(dest)
        path.symlink_to(dest)
    assert custody.ingest(AFTER) == {"rejected": 1, "accepted": 0}


@pytest.mark.parametrize("change", ["pin", "same_role", "missing_panel", "count", "duplicate_lock"])
def test_trust_must_be_pinned_complete_and_separated(authority, change):
    root, issue, trust, pin = authority
    issue()
    if change == "pin":
        (root / "trust.json").write_bytes(encode(trust) + b" ")
    else:
        if change == "same_role":
            trust["keys"]["selection"] = trust["keys"]["grading"]
        elif change == "missing_panel":
            trust["windows"][KEY]["panels"] = [72]
        elif change == "count":
            trust["windows"][KEY]["panels"][0] -= 1
        else:
            trust["windows"][KEY]["lock"] = trust["windows"]["c12-q2-2027"]["lock"]
        pin()
    assert custody.ingest(AFTER)["rejected"] == 1
    windows, releases = custody.calendar_today(AFTER)
    assert not releases
    assert next(w for w in windows if w["key"] == KEY)["verification_error"]


def test_recovery_and_reverification(authority, monkeypatch):
    root, issue, *_ = authority
    path = issue()
    with monkeypatch.context() as patch:
        patch.setattr(custody.os, "link", lambda *a: (_ for _ in ()).throw(OSError("interrupted")))
        assert custody.ingest(AFTER)["rejected"] == 1
        assert custody.calendar_today(AFTER)[1] == []
    assert custody.ingest(AFTER)["accepted"] == 1
    archived = root / "archive" / path.name
    assert archived.stat().st_mode & 0o222 == 0
    archived.chmod(0o600)  # external administrator corruption
    archived.write_bytes(b"{}")
    assert custody.calendar_today(AFTER)[1] == []
    assert custody.ingest(AFTER)["rejected"] == 1


def test_noncanonical_inbox_is_normalized_but_archive_must_remain_exact(authority):
    root, issue, *_ = authority
    source = issue("c4-guidance")
    canonical = source.read_bytes()
    source.write_bytes(canonical + b" ")
    assert custody.ingest(AFTER) == {"accepted": 1, "rejected": 0}
    archive = root / "archive" / source.name
    assert archive.read_bytes() == canonical
    assert len(custody.calendar_today(AFTER)[1]) == 1

    # The same signed object with altered bytes and a matching local receipt.
    altered = source.read_bytes()
    for path, data in [(archive, altered), (archive.with_suffix(".sha256"), (digest(altered) + "\n").encode())]:
        path.chmod(0o600)
        path.write_bytes(data)
        path.chmod(0o400)
    windows, releases = custody.calendar_today(AFTER)
    assert not releases
    assert next(w for w in windows if w["key"] == "c4-guidance")["verification_error"]
    assert custody.ingest(AFTER) == {"accepted": 0, "rejected": 1}
    assert archive.read_bytes() == altered


def test_non_directional_guidance_and_supplement_are_separate(authority):
    _, issue, *_ = authority
    issue("c4-guidance")
    issue("c6-guidance", modify=lambda p: p["grading"]["cells"][0].update(correct=0))
    issue("c13-q1-1")
    issue("c13-2027", at="2028-07-01T00:00:00Z")
    assert custody.ingest(AFTER) == {"accepted": 3, "rejected": 1}
    windows, releases = custody.calendar_today(AFTER)
    assert next(w for w in windows if w["horizon"] == "base")["status"] == "closed"
    assert {r["key"]: r["correct"] for r in releases} == {"c4-guidance": None, "c13-q1-1": 0, "c13-2027": 0}


def test_first_signed_release_survives_partial_restore(authority):
    root, issue, *_ = authority
    source = issue()
    original = source.read_bytes()
    path = root / "archive" / source.name
    assert custody.ingest(AFTER)["accepted"] == 1
    path.unlink()
    issue(modify=lambda proof: proof["grading"]["cells"][0].update(correct=1))
    assert custody.ingest(AFTER) == {"rejected": 1, "accepted": 0}
    assert not path.exists()
    windows, releases = custody.calendar_today(AFTER)
    assert not releases and next(w for w in windows if w["key"] == KEY)["verification_error"]
    source.write_bytes(original)
    assert custody.ingest(AFTER)["accepted"] == 1
    assert path.read_bytes() == original


def test_alternative_fully_signed_archive_cannot_replace_receipted_tally(authority):
    root, issue, *_ = authority
    source = issue()
    assert custody.ingest(AFTER)["accepted"] == 1
    path = root / "archive" / source.name
    path.unlink()
    issue(modify=lambda proof: proof["grading"]["cells"][0].update(correct=1))
    path.write_bytes(source.read_bytes())
    path.chmod(0o400)
    assert custody.calendar_today(AFTER)[1] == []
    assert custody.ingest(AFTER) == {"rejected": 1, "accepted": 0}


@pytest.mark.parametrize("damage", ["missing", "corrupt", "writable", "symlink"])
def test_missing_or_invalid_receipt_requires_independent_recovery(authority, damage):
    root, issue, *_ = authority
    path = issue()
    assert custody.ingest(AFTER)["accepted"] == 1
    receipt = (root / "archive" / path.name).with_suffix(".sha256")
    original = receipt.read_bytes()
    assert original == (digest(path.read_bytes()) + "\n").encode()
    receipt.unlink()
    if damage == "corrupt":
        receipt.write_bytes(b"0" * 64 + b"\n")
        receipt.chmod(0o400)
    elif damage == "writable":
        receipt.write_bytes(original)
        receipt.chmod(0o600)
    elif damage == "symlink":
        copy = root / "copy"
        copy.write_bytes(original)
        copy.chmod(0o400)
        receipt.symlink_to(copy)
    assert custody.ingest(AFTER) == {"accepted": 0, "rejected": 1}
    windows, results = custody.calendar_today(AFTER)
    assert results == [] and next(w for w in windows if w["key"] == KEY)["verification_error"]
    receipt.unlink(missing_ok=True)
    receipt.write_bytes(original)
    receipt.chmod(0o400)
    assert custody.ingest(AFTER) == {"accepted": 0, "rejected": 0}
    assert len(custody.calendar_today(AFTER)[1]) == 1


@pytest.mark.parametrize("missing", ["OUTLOOK_RELEASE_DIR", "OUTLOOK_TRUST_SHA256"])
def test_partial_configuration_never_reads_unpinned_files(authority, monkeypatch, missing):
    monkeypatch.delenv(missing)
    monkeypatch.setattr(custody, "_read", lambda _: pytest.fail("Incomplete release configuration"))
    assert custody.ingest(AFTER) == {"accepted": 0, "rejected": 1}
    windows, results = custody.calendar_today(AFTER)
    assert results == [] and next(w for w in windows if w["key"] == KEY)["verification_error"]


@pytest.mark.parametrize("attack", ["hardlink", "fifo", "nested_duplicate", "directory_link", "aliased_trust"])
def test_unsafe_inputs_are_quarantined(authority, attack):
    root, issue, *_ = authority
    path = issue()
    if attack == "hardlink":
        (root / "alias").hardlink_to(path)
    elif attack == "fifo":
        path.unlink()
        custody.os.mkfifo(path)
    elif attack == "nested_duplicate":
        path.write_bytes(path.read_bytes().replace(b'"panel":1,', b'"panel":1,"panel":1,', 1))
    elif attack == "directory_link":
        path.parent.rename(root / "elsewhere")
        path.parent.symlink_to(root / "elsewhere")
    elif attack == "aliased_trust":
        (root / "alias").hardlink_to(root / "trust.json")
    assert custody.ingest(AFTER) == {"accepted": 0, "rejected": 1}
    assert not list((root / "archive").iterdir())


def test_simultaneous_conflicting_valid_envelopes_reserve_one_tally(authority, monkeypatch):
    from threading import Barrier

    root, issue, *_ = authority
    path = issue()
    candidate_a = path.read_bytes()
    issue(modify=lambda proof: proof["grading"]["cells"][0].update(correct=1))
    candidate_b = path.read_bytes()
    # Simulate an atomic inbox change after one worker took its own snapshot.
    read = custody._read
    overlap = Barrier(2, timeout=5)

    def concurrent_read(file):
        if file == path:
            return (candidate_a, candidate_b)[overlap.wait()]
        return read(file)

    with monkeypatch.context() as patch:
        patch.setattr(custody, "_read", concurrent_read)
        with ThreadPoolExecutor(max_workers=2) as workers:
            outcomes = list(workers.map(custody.ingest, [AFTER, AFTER]))
    assert sorted((r["accepted"], r["rejected"]) for r in outcomes) == [(0, 1), (1, 0)]
    winner = (root / "archive" / path.name).read_bytes()
    assert winner in (candidate_a, candidate_b)
    assert len(custody.calendar_today(AFTER)[1]) == 1
    path.write_bytes(winner)
    assert custody.ingest(AFTER) == {"accepted": 0, "rejected": 0}


def test_manifest_scope_repin_cannot_replay_an_old_signature(authority):
    root, issue, trust, pin = authority
    issue()
    assert custody.ingest(AFTER)["accepted"] == 1
    sizes = trust["windows"][KEY]["panels"]
    sizes.reverse()  # identical number of cells and total, different ordinals
    pin()
    assert custody.ingest(AFTER) == {"accepted": 0, "rejected": 1}
    assert not custody.calendar_today(AFTER)[1]
    sizes.reverse()
    pin()
    assert len(custody.calendar_today(AFTER)[1]) == 1


def test_post_link_sync_failure_retries_without_rewriting(authority, monkeypatch):
    root, issue, *_ = authority
    source = issue()
    archive = root / "archive" / source.name
    sync_parent = custody._sync_parent
    synced = []

    def fail_first_envelope_sync(path):
        synced.append(path)
        if path == archive and synced.count(path) == 1:
            raise OSError("directory sync failed")
        sync_parent(path)

    monkeypatch.setattr(custody, "_sync_parent", fail_first_envelope_sync)
    assert custody.ingest(AFTER) == {"accepted": 0, "rejected": 1}
    assert archive.read_bytes() == source.read_bytes()
    monkeypatch.setattr(custody, "_link_once", lambda *_: pytest.fail("duplicate staging write"))
    assert custody.ingest(AFTER) == {"accepted": 0, "rejected": 0}
    assert synced == [archive.with_suffix(".sha256"), archive, archive]
    assert len(custody.calendar_today(AFTER)[1]) == 1
