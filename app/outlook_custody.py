"""Public planning calendar and read-only handoff from independent research graders.

Never traverse the studies, registrations, source reports, or observation archives.
Only inspect an explicitly configured, identity-free tally after its UTC deadline.
See docs/outlook-custody.md for the signatures and the external trust boundary.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
import re
import stat
import tempfile

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


logger = logging.getLogger(__name__)
_ROLES = ("selection", "custody", "accounting", "grading")
_REASONS = ("unavailable", "unresolved", "incompatible", "late", "missing_peer", "withheld")
_MAX_BYTES = 128 * 1024
_FAILURES = (OSError, ValueError, RecursionError, InvalidSignature)


def _schedule():
    """Only counts/dates in the public Cycle 12 history, forward README and Cycle 13 handoff."""
    def window(key, cycle, horizon, count, start, end):
        return dict(key=key, cycle=cycle, horizon=horizon, count=count, open=start, close=end,
                    supplement=cycle == 13, announcement="2027-03-31" if horizon == "guidance" else None)

    # These four contracts open strictly after each original recording instant.
    for cycle in (4, 6):
        yield window(f"c{cycle}-guidance", cycle, "guidance", 3, None, "2027-04-30")
    for cycle, count in ((2, 95), (3, 50)):
        yield window(f"c{cycle}-annual", cycle, "FY2026", count, None, "2028-03-06")
    for year in (2027, 2028):
        fy = year - 1
        start, end = f"{year}-01-01", f"{year}-06-30"
        yield window(f"c12-q4-{fy}", 12, f"Q4 {fy}", 181, start, end)
        yield window(f"c12-us-{fy}", 12, f"FY{fy}", 175 if fy == 2026 else 181, start, end)
        yield window(f"c12-foreign-{fy}", 12, f"foreign FY{fy}", 21, start, end)
        yield window(f"c13-{fy}", 13, "base" if fy == 2026 else "FY2027", 181, start, end)
        for q, first, last in ((1, "04-01", "06-30"), (2, "07-01", "09-30"), (3, "10-01", "12-31")):
            horizon = f"Q{q} {year}"
            start, end = f"{year}-{first}", f"{year}-{last}"
            if year == 2027:
                cohorts = {1: [(8, (29, 31)), (10, (11, 4, 62)), (11, (27, 5)), (13, (181,))],
                           2: [(7, (29, 31)), (11, (26, 3))]}
                for cycle, sizes in cohorts.get(q, []):
                    for index, size in enumerate(sizes, 1):
                        yield window(f"c{cycle}-q{q}-{index}", cycle, horizon, size, start, end)
            count = (72, 146, 181)[q - 1] if year == 2027 else 181
            yield window(f"c12-q{q}-{year}", 12, horizon, count, start, end)


_WINDOWS = tuple(sorted(_schedule(), key=lambda w: (w["open"] or "", w["close"])))
# No separate grade or descriptive tally for the supplemental FY2026 prerequisite.
_RELEASABLE = {w["key"]: w for w in _WINDOWS if w["horizon"] != "base"}


def _require(ok):
    if not ok:
        raise ValueError("Invalid research handoff")


def _fields(value, fields):
    _require(isinstance(value, dict) and value.keys() == set(fields))


def _hex(value, size=32):
    _require(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{%d}" % (size * 2), value))
    return bytes.fromhex(value)


def _unique(pairs):
    obj = dict(pairs)
    _require(len(obj) == len(pairs))
    return obj


def _read(path):
    # The root and its ancestors are operator-controlled. Do not follow inbox
    # links, open FIFOs or accept hard links to other files as input.
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        _require(stat.S_ISREG(info.st_mode) and info.st_size <= _MAX_BYTES)
        if path.parent.name == "inbox" or path.name == "trust.json":
            _require(info.st_nlink == 1)
        else:
            _require(not info.st_mode & 0o222)
        raw = stream.read(_MAX_BYTES + 1)
        _require(len(raw) <= _MAX_BYTES)
        return raw


def _decode(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)


def _trust(root):
    return verify_manifest(root, os.getenv("OUTLOOK_TRUST_SHA256"))


def verify_manifest(root: Path, expected_pin: str | None):
    """Verify only the public manifest, including before the first release."""
    pin = _hex(expected_pin)
    _require(root.is_absolute() and root == root.resolve(strict=True))
    raw = _read(root / "trust.json")
    _require(hashlib.sha256(raw).digest() == pin)
    trust = _decode(raw)
    _fields(trust, ("keys", "windows"))
    _fields(trust["keys"], _ROLES)
    keys = {role: Ed25519PublicKey.from_public_bytes(_hex(value)) for role, value in trust["keys"].items()}
    _require(len(set(trust["keys"].values())) == len(_ROLES))
    _fields(trust["windows"], _RELEASABLE)
    locks = set()
    c12_panels = 0
    for key, info in trust["windows"].items():
        window = _RELEASABLE[key]
        _fields(info, ("lock", "panels"))
        locks.add(_hex(info["lock"]))
        sizes = info["panels"]
        _require(isinstance(sizes, list) and all(type(s) is int and s > 0 for s in sizes))
        _require(sum(sizes) == window["count"])
        if window["cycle"] == 12:
            c12_panels += len(sizes)
        else:
            _require(len(sizes) == 1)
    _require(len(locks) == len(_RELEASABLE) and c12_panels == 127)
    return keys, trust["windows"]


def _instant(value):
    _require(isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d{1,6})?Z", value))
    return datetime.fromisoformat(value)


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _verify(raw, window, keys, pinned, now):
    package = _decode(raw)
    _fields(package, _ROLES)
    # Sign the *expected* window, lock and panel sizes, never a scope supplied
    # by a submitter. Each role sees only the preceding proofs and its own.
    chain = {"protocol": "outlook-release-v1", "window": window, **pinned}
    previous = None
    for role in _ROLES:
        stage = package[role]
        _fields(stage, ["at", "digest", "signature"] + (["cells"] if role == "grading" else []))
        instant = _instant(stage["at"])
        _require(window["close"] < instant.date().isoformat() and instant <= now)
        _require(previous is None or previous <= instant)
        previous = instant
        _hex(stage["digest"])
        chain[role] = {k: v for k, v in stage.items() if k != "signature"}
        keys[role].verify(_hex(stage["signature"], 64), _canonical(chain))
        chain[role] = stage

    cells = package["grading"]["cells"]
    _require(isinstance(cells, list) and len(cells) == len(pinned["panels"]))
    reviewed = []
    for index, (cell, expected) in enumerate(zip(cells, pinned["panels"]), 1):
        _fields(cell, ("panel", "graded", "correct", "reasons"))
        _require(type(cell["panel"]) is int and cell["panel"] == index)
        _fields(cell["reasons"], _REASONS)
        _require(all(type(n) is int and n >= 0 for n in cell["reasons"].values()))
        graded, correct = cell["graded"], cell["correct"]
        ungraded = sum(cell["reasons"].values())
        _require(type(graded) is int and graded >= 0 and graded + ungraded == expected)
        if not graded or window["horizon"] == "guidance":
            _require(correct is None)
        else:
            _require(type(correct) is int and 0 <= correct <= graded)
        reviewed.append({**cell, "count": expected, "ungraded": ungraded})
    graded = sum(c["graded"] for c in reviewed)
    return dict(key=window["key"], graded=graded, ungraded=window["count"] - graded, cells=reviewed,
                correct=reviewed[0]["correct"] if len(reviewed) == 1 else None,
                released_at=package["grading"]["at"])


def _sync_parent(path):
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def _link_once(path, data):
    # The permanent name never points at partial data.
    with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fchmod(tmp.fileno(), 0o400)
        os.fsync(tmp.fileno())
        try:
            os.link(tmp.name, path)
            created = True
        except FileExistsError:
            _require(_read(path) == data)
            created = False
    _sync_parent(path)
    return created


def _receipt(data):
    return (hashlib.sha256(data).hexdigest() + "\n").encode("ascii")


def _publish(path, data):
    # Reserve the first verified envelope before exposing it. A missing
    # envelope can only be completed by that exact retry. Never manufacture
    # a missing receipt for an already present (possibly restored) envelope.
    receipt = path.with_suffix(".sha256")
    try:
        path.lstat()
    except FileNotFoundError:
        _link_once(receipt, _receipt(data))
        return _link_once(path, data)
    _require(_read(receipt) == _receipt(data) and _read(path) == data)
    # A duplicate needs no new staging writes. Finish the directory sync
    # in case the first worker died immediately after link().
    _sync_parent(path)
    return False


def _archived(path):
    receipt = path.with_suffix(".sha256")
    try:
        raw = _read(path)
    except FileNotFoundError:
        # Missing both is indistinguishable from never issued. A partial
        # restore or an interrupted publication must be visible as an error.
        try:
            receipt.lstat()
        except FileNotFoundError:
            return None
        raise ValueError("Incomplete research archive") from None
    _require(_read(receipt) == _receipt(raw))
    # Only inbox JSON may vary in formatting. A restore must preserve the
    # canonical bytes reserved by the writer and checked by the inventory.
    _require(raw == _canonical(_decode(raw)))
    return raw


def _scan(now, *, publish):
    _require(now.tzinfo is not None and now.utcoffset() is not None)
    now = now.astimezone(timezone.utc)
    today = now.date().isoformat()
    windows, releases = [], []
    result = {"accepted": 0, "rejected": 0}
    eligible = []
    for w in _WINDOWS:
        state = "upcoming" if w["open"] and today < w["open"] else "closed" if today > w["close"] else "open"
        display = dict(w, status=state)
        windows.append(display)
        if state == "closed" and w["key"] in _RELEASABLE:
            eligible.append((w, display))
    root = os.getenv("OUTLOOK_RELEASE_DIR")
    if not eligible or (not root and not os.getenv("OUTLOOK_TRUST_SHA256")):
        return windows, releases, result
    try:
        _require(root)
        root = Path(root)
        keys, pins = _trust(root)
        directory = root / ("inbox" if publish else "archive")
        _require(directory.is_dir() and not directory.is_symlink())
        if publish:
            _require((root / "archive").is_dir() and not (root / "archive").is_symlink())
    except _FAILURES:
        logger.warning("Research release verification unavailable")
        for _, display in eligible:
            display["verification_error"] = True
        result["rejected"] += 1
        return windows, releases, result

    for w, display in eligible:
        name = w["key"] + ".json"
        try:
            if publish:
                try:
                    raw = _read(directory / name)
                except FileNotFoundError:
                    continue
            else:
                raw = _archived(directory / name)
                if raw is None:
                    continue
            released = _verify(raw, w, keys, pins[w["key"]], now)
            if publish:
                result["accepted"] += _publish(root / "archive" / name, _canonical(_decode(raw)))
            else:
                releases.append(released)
                display["status"] = "released"
        except _FAILURES:
            result["rejected"] += 1
            display["verification_error"] = True
            logger.warning("Unverified or conflicting research release for %s", w["key"])
    return windows, releases, result


def calendar_today(now: datetime) -> tuple[list[dict], list[dict]]:
    """Display verified immutable archive tallies only. Never touch the inbox."""
    windows, releases, _ = _scan(now, publish=False)
    return windows, releases


def ingest(now: datetime) -> dict:
    """Periodic handoff of closed, independently released aggregates only."""
    return _scan(now, publish=True)[2]
