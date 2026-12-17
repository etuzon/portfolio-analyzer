"""Offline custody rehearsal. All windows come from the public planning documents.

Use independent wire encoders, invented cells and throwaway in-memory signers.
Neither the application nor the subprocesses see private key material.
"""
from collections import Counter
from datetime import datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import pytest

from app import outlook_custody as custody


# Public Cycle 12 history, forward README and Cycle 13 handoff only. No
# registration inputs, actual cell sizes, member lists, or protected files.
SCHEDULE = [
    ("c2-annual", 2, "FY2026", 95, None, "2028-03-06"),
    ("c3-annual", 3, "FY2026", 50, None, "2028-03-06"),
    ("c4-guidance", 4, "guidance", 3, None, "2027-04-30"),
    ("c6-guidance", 6, "guidance", 3, None, "2027-04-30"),
    ("c7-q2-1", 7, "Q2 2027", 29, "2027-07-01", "2027-09-30"),
    ("c7-q2-2", 7, "Q2 2027", 31, "2027-07-01", "2027-09-30"),
    ("c8-q1-1", 8, "Q1 2027", 29, "2027-04-01", "2027-06-30"),
    ("c8-q1-2", 8, "Q1 2027", 31, "2027-04-01", "2027-06-30"),
    ("c10-q1-1", 10, "Q1 2027", 11, "2027-04-01", "2027-06-30"),
    ("c10-q1-2", 10, "Q1 2027", 4, "2027-04-01", "2027-06-30"),
    ("c10-q1-3", 10, "Q1 2027", 62, "2027-04-01", "2027-06-30"),
    ("c11-q1-1", 11, "Q1 2027", 27, "2027-04-01", "2027-06-30"),
    ("c11-q1-2", 11, "Q1 2027", 5, "2027-04-01", "2027-06-30"),
    ("c11-q2-1", 11, "Q2 2027", 26, "2027-07-01", "2027-09-30"),
    ("c11-q2-2", 11, "Q2 2027", 3, "2027-07-01", "2027-09-30"),
    ("c12-q4-2026", 12, "Q4 2026", 181, "2027-01-01", "2027-06-30"),
    ("c12-q1-2027", 12, "Q1 2027", 72, "2027-04-01", "2027-06-30"),
    ("c12-q2-2027", 12, "Q2 2027", 146, "2027-07-01", "2027-09-30"),
    ("c12-q3-2027", 12, "Q3 2027", 181, "2027-10-01", "2027-12-31"),
    ("c12-q4-2027", 12, "Q4 2027", 181, "2028-01-01", "2028-06-30"),
    ("c12-q1-2028", 12, "Q1 2028", 181, "2028-04-01", "2028-06-30"),
    ("c12-q2-2028", 12, "Q2 2028", 181, "2028-07-01", "2028-09-30"),
    ("c12-q3-2028", 12, "Q3 2028", 181, "2028-10-01", "2028-12-31"),
    ("c12-us-2026", 12, "FY2026", 175, "2027-01-01", "2027-06-30"),
    ("c12-us-2027", 12, "FY2027", 181, "2028-01-01", "2028-06-30"),
    ("c12-foreign-2026", 12, "foreign FY2026", 21, "2027-01-01", "2027-06-30"),
    ("c12-foreign-2027", 12, "foreign FY2027", 21, "2028-01-01", "2028-06-30"),
    ("c13-2026", 13, "base", 181, "2027-01-01", "2027-06-30"),
    ("c13-q1-1", 13, "Q1 2027", 181, "2027-04-01", "2027-06-30"),
    ("c13-2027", 13, "FY2027", 181, "2028-01-01", "2028-06-30"),
]
WINDOWS = {
    key: dict(key=key, cycle=cycle, horizon=horizon, count=count, open=start, close=end,
              supplement=cycle == 13, announcement="2027-03-31" if cycle in {4, 6} else None)
    for key, cycle, horizon, count, start, end in SCHEDULE
}
RELEASES = {key: w for key, w in WINDOWS.items() if w["horizon"] != "base"}
ROLES = ("selection", "custody", "accounting", "grading")
REASONS = ("unavailable", "unresolved", "incompatible", "late", "missing_peer", "withheld")
FINAL = datetime.fromisoformat("2029-01-01T00:00:00Z")


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def opens_for_release(w):
    return datetime.fromisoformat(w["close"] + "T00:00:00Z") + timedelta(days=1)


@pytest.fixture
def drill(tmp_path, monkeypatch):
    root = tmp_path.resolve() / "handoff"
    (root / "inbox").mkdir(parents=True)
    (root / "archive").mkdir()
    signers = {role: Ed25519PrivateKey.generate() for role in ROLES}
    keys = {role: k.public_key().public_bytes_raw().hex() for role, k in signers.items()}
    panels = {}
    # Synthetic partitions satisfy only the public total of 127. They make
    # no claim about the real sealed cell count of any particular window.
    partitions = iter([11] * 7 + [10] * 5)
    for key, w in RELEASES.items():
        size = next(partitions) if w["cycle"] == 12 else 1
        panels[key] = dict(lock=digest("synthetic-lock/" + key),
                           panels=[w["count"] - size + 1] + [1] * (size - 1))
    trust = encode(dict(keys=keys, windows=panels))
    (root / "trust.json").write_bytes(trust)
    monkeypatch.setenv("OUTLOOK_RELEASE_DIR", str(root))
    monkeypatch.setenv("OUTLOOK_TRUST_SHA256", hashlib.sha256(trust).hexdigest())

    def issue(key, *, unauthorized=None, records=None, certified=None):
        w = RELEASES[key]
        pinned = json.loads((root/"trust.json").read_bytes())["windows"][key]
        message = dict(protocol="outlook-release-v1", window=w, **pinned)
        timestamp = (certified or opens_for_release(w)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for role in ROLES:
            message[role] = dict(at=timestamp, digest=digest(key + "/" + role))
            if records is not None:
                message[role]["digest"] = hashlib.sha256(encode(records[role])).hexdigest()
                if role == "grading":
                    message[role]["cells"] = records[role]
            elif role == "grading":
                cells = []
                for index, count in enumerate(panels[key]["panels"], 1):
                    reasons = dict.fromkeys(REASONS, 0)
                    reasons[REASONS[index % len(REASONS)]] = 1
                    graded = count - 1
                    correct = None if not graded or w["horizon"] == "guidance" else graded // 2
                    cells.append(dict(panel=index, graded=graded, correct=correct, reasons=reasons))
                message[role]["cells"] = cells
            signer = Ed25519PrivateKey.generate() if role == unauthorized else signers[role]
            message[role]["signature"] = signer.sign(encode(message)).hex()
        (root / "inbox" / f"{key}.json").write_bytes(encode({role: message[role] for role in ROLES}))

    return root, issue


@pytest.mark.parametrize("role", ROLES)
def test_unapproved_signer_rejected_even_with_all_later_signatures(drill, role):
    root, issue = drill
    issue("c2-annual", unauthorized=role)
    assert custody.ingest(FINAL) == {"accepted": 0, "rejected": 1}
    assert not list((root / "archive").iterdir())
    assert custody.calendar_today(FINAL)[1] == []


def test_all_public_boundaries_and_eventual_release(drill, monkeypatch):
    root, issue = drill
    for key in RELEASES:
        issue(key)
    for forbidden in ("c13-2026", "unknown", "c2-annual-copy"):
        (root / "inbox" / f"{forbidden}.json").write_bytes(b"must never read")

    # Audit even attempted opens of absent files, including archive receipts.
    read = custody._read
    allowed = set()

    def audit(path):
        if path.name != "trust.json":
            assert path.stem in allowed
        return read(path)

    monkeypatch.setattr(custody, "_read", audit)
    boundaries = {opens_for_release(w) for w in WINDOWS.values()}
    boundaries.update(datetime.fromisoformat(w["open"] + "T00:00:00Z") for w in WINDOWS.values() if w["open"])
    boundaries.add(datetime.fromisoformat("2027-04-01T00:00:00Z"))  # guidance announcement only
    transitions = {t - timedelta(microseconds=1) for t in boundaries} | boundaries
    for now in sorted(transitions):
        previous = allowed
        allowed = {key for key, w in RELEASES.items() if now >= opens_for_release(w)}
        assert custody.ingest(now) == {"accepted": len(allowed - previous), "rejected": 0}
        windows, results = custody.calendar_today(now)
        assert len(windows) == len(WINDOWS) == 30
        assert {w["key"] for w in windows} == set(WINDOWS)
        assert len(results) == len(allowed)
        assert {row["key"] for row in results} == allowed
        for row in windows:
            key = row["key"]
            expected = WINDOWS[key]
            status = "released" if key in allowed else "closed" if now >= opens_for_release(expected) else (
                "upcoming" if expected["open"] and expected["open"] > now.date().isoformat() else "open")
            assert row == dict(expected, status=status)
    assert len(allowed) == 29
    assert len(list((root / "archive").iterdir())) == 58
    totals, cells, reasons = Counter(), Counter(), Counter()
    for row in results:
        w = RELEASES[row["key"]]
        cohort = "supplement" if w["supplement"] else "new" if w["cycle"] == 12 else "earlier"
        totals[cohort] += row["graded"] + row["ungraded"]
        cells[cohort] += len(row["cells"])
        assert row["graded"] + row["ungraded"] == w["count"]
        assert row["ungraded"] == len(row["cells"])
        if w["cycle"] in {4, 6, 12}:
            assert row["correct"] is None
        for i, cell in enumerate(row["cells"], 1):
            assert cell["panel"] == i
            assert cell["graded"] + sum(cell["reasons"].values()) == cell["count"]
            if not cell["graded"] or w["horizon"] == "guidance":
                assert cell["correct"] is None
            reasons.update(cell["reasons"])
    assert totals == {"earlier": 409, "new": 1702, "supplement": 362}
    assert cells == {"earlier": 15, "new": 127, "supplement": 2}
    assert all(reasons[reason] for reason in REASONS)


def test_complete_archive_restart_and_isolated_restore(drill, tmp_path):
    root, issue = drill
    for key in RELEASES:
        issue(key)
    assert custody.ingest(FINAL) == {"accepted": 29, "rejected": 0}
    expected = custody.calendar_today(FINAL)
    backup = tmp_path.resolve() / "backup"
    shutil.copytree(root, backup, ignore=shutil.ignore_patterns("inbox"))
    restored = tmp_path.resolve() / "restored"
    shutil.copytree(backup, restored)
    (restored / "inbox").mkdir()
    for directory in (root, restored):
        # A fresh interpreter, no private signers and no network or store.
        command = """
from datetime import datetime
import json
from app import outlook_custody
now = datetime.fromisoformat("2029-01-01T00:00:00Z")
print(json.dumps([outlook_custody.ingest(now), outlook_custody.calendar_today(now)]))
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", command], cwd=Path(__file__).resolve().parents[1],
            env={"OUTLOOK_RELEASE_DIR": str(directory), "OUTLOOK_TRUST_SHA256": os.environ["OUTLOOK_TRUST_SHA256"]},
            check=True, capture_output=True, timeout=15,
        )
        outcome, observed = json.loads(result.stdout)
        assert outcome == {"accepted": 0, "rejected": 0}
        assert observed == list(expected)


@pytest.mark.parametrize("interrupt_at", ["receipt", "envelope"])
def test_process_exit_after_atomic_link_and_retry(drill, interrupt_at):
    root, issue = drill
    key = "c4-guidance"
    issue(key)
    # Force a genuine process exit after the chosen permanent link. Native
    # cleanup, fsync and exception handlers in that writer cannot run.
    command = """
from datetime import datetime
import os, sys
from app import outlook_custody
link = os.link
def crash_after_link(source, destination):
    link(source, destination)
    if destination.suffix == sys.argv[1]:
        os._exit(92)
os.link = crash_after_link
outlook_custody.ingest(datetime.fromisoformat("2029-01-01T00:00:00Z"))
"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", command, ".sha256" if interrupt_at == "receipt" else ".json"],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=15,
        env={"OUTLOOK_RELEASE_DIR": str(root), "OUTLOOK_TRUST_SHA256": os.environ["OUTLOOK_TRUST_SHA256"]},
    )
    assert result.returncode == 92
    windows, results = custody.calendar_today(FINAL)
    if interrupt_at == "receipt":
        assert not results and next(w for w in windows if w["key"] == key)["verification_error"]
    else:
        assert [r["key"] for r in results] == [key]
    assert custody.ingest(FINAL) == {"accepted": int(interrupt_at == "receipt"), "rejected": 0}
    assert custody.ingest(FINAL) == {"accepted": 0, "rejected": 0}
    assert [r["key"] for r in custody.calendar_today(FINAL)[1]] == [key]


def test_operator_calendar_lists_each_original_once_with_correct_deadlines():
    guide = Path(__file__).resolve().parents[1] / "docs" / "outlook-custody.md"
    table = guide.read_text().split("## Release calendar", 1)[1].split("## Operational boundary", 1)[0]
    published = []

    def display(value):
        return datetime.fromisoformat(value).strftime("%d/%m/%Y")

    for row in table.splitlines():
        if not row.startswith("| `c"):
            continue
        keys, counts, window, first = (col.strip() for col in row.strip("|").split("|"))
        for key, count in zip(keys.replace("`", "").split(", "), counts.split(", "), strict=True):
            w = RELEASES[key]
            assert not w["supplement"] and w["count"] == int(count)
            for date in (w["open"], w["announcement"], w["close"]):
                if date:
                    assert display(date) in window
            assert opens_for_release(w).strftime("%d/%m/%Y") == first
            published.append(key)
    assert sorted(published) == sorted(key for key, w in WINDOWS.items() if not w["supplement"])


def test_quarterly_registration_to_signed_tally(drill):
    """Stand-in independent desks. No real reader, forecast, ledger or outcome."""
    from fractions import Fraction
    root, issue = drill
    key = "c8-q1-1"
    # Separate immutable ordered membership and prediction before synthetic publication.
    members = tuple((f"SIM{i}", f"FIRST{i}", f"SECOND{i}") for i in range(29))
    issued = tuple((group, (1, -1, 0)[i % 3]) for i, group in enumerate(members))
    registration = encode(issued)
    manifest = json.loads((root/"trust.json").read_bytes())
    manifest["windows"][key]["lock"] = hashlib.sha256(registration).hexdigest()
    # Pin the simulated pre-outcome commitment before any reports exist.
    raw = encode(manifest)
    (root/"trust.json").write_bytes(raw)
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("OUTLOOK_TRUST_SHA256", hashlib.sha256(raw).hexdigest())
        # Acquisition sees membership only. Fifteen, ten and six are
        # reported profit amounts per 100 of prior-period sales.
        evidence = {}
        for i, group in enumerate(members):
            for j, name in enumerate(group):
                if (i,j) == (0,2):
                    continue
                current, income = (100,10) if j else ((120,15),(80,6),(100,10),(100,10))[i%4]
                if i == 1:
                    continue
                evidence[name] = [("10-Q", "2027-05-07", 100, current, income),
                                  ("10-Q/A", "2027-05-10", 100, 130, 24)]
        # Seal the timely snapshot first. No late amount can enter it.
        closed = encode(evidence)
        assert all(name not in evidence for name in members[1])
        assert not custody.ingest(datetime.fromisoformat("2027-06-30T23:59:59Z"))["accepted"]
        assert not custody.ingest(opens_for_release(RELEASES[key]))["accepted"]
        late = {name: "2027-07-01T09:00:00Z" for name in members[1]}
        certified = datetime.fromisoformat("2027-07-01T12:00:00Z")
        assert all(opens_for_release(RELEASES[key]) <= datetime.fromisoformat(t) < certified
                   for t in late.values())
        assert all(original[1] < amendment[1] <= "2027-06-30" for original, amendment in evidence.values())
        # Reconciliation desk uses the first original with matching periods.
        def measures(name):
            form, day, sales0, sales, profit = evidence[name][0]
            assert form == "10-Q" and "2027-04-01" <= day <= "2027-06-30"
            return Fraction(100*(sales-sales0), sales0), Fraction(100*profit, sales)
        reconciled = []
        for group in members:
            if any(name in late for name in group):
                reconciled.append("late")
            elif any(name not in evidence for name in group):
                reconciled.append("missing_peer")
            else:
                target, a, b = map(measures, group)
                growth, margin = [x-(y+z)/2 for x,y,z in zip(target,a,b)]
                reconciled.append(1 if growth>1 and margin>Fraction(1,2) else
                                  -1 if growth< -1 and margin< -Fraction(1,2) else 0)
        assert reconciled[2:] == [(1,-1,0,0)[i%4] for i in range(2,29)]
        assert hashlib.sha256(encode(issued)).hexdigest() == manifest["windows"][key]["lock"]
        reasons = {r:reconciled.count(r) for r in REASONS}
        hits = sum(result == predicted for (_,predicted),result in zip(issued,reconciled,strict=True))
        cells = [dict(panel=1, graded=27, correct=hits, reasons=reasons)]
        assert encode(evidence) == closed
        issue(key, certified=certified, records=dict(selection=issued, custody=dict(timely=evidence, late=late),
                                                   accounting=reconciled, grading=cells))
        assert custody.ingest(certified - timedelta(microseconds=1)) == dict(accepted=0, rejected=1)
        assert custody.ingest(certified) == dict(accepted=1, rejected=0)
        release, = custody.calendar_today(certified)[1]
        assert release["graded"] == 27 and release["ungraded"] == 2
        assert release["correct"] == sum((i%3)==min(i%4,2) for i in range(2,29))
        assert release["cells"][0]["reasons"] == dict.fromkeys(REASONS,0) | {"missing_peer":1,"late":1}
        assert "SIM" not in str(release)
