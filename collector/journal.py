"""Crash-safe local spool. Only the separately administered vaults provide WORM."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from datetime import datetime, UTC

ZERO = "0" * 64


def require(ok):
    if not ok:
        raise RuntimeError("custody integrity check failed")


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def utc():
    return datetime.now(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


def sync(path):
    fd = os.open(path, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def put(path, raw):
    """Atomic create-only, including replay after fsync/link interruption."""
    require(not path.is_symlink())
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
            tmp.write(raw)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.fchmod(tmp.fileno(), 0o400)
            os.link(tmp.name, path)
    sync(path.parent)
    require(path.read_bytes() == raw)


def object_path(root, key):
    require(re.fullmatch("[0-9a-f]{64}", key))
    return root / "objects" / key


def blob(root, key):
    path = object_path(root, key)
    require(not path.is_symlink())
    raw = path.read_bytes()
    require(digest(raw) == key)
    return raw


def batch(root, n):
    return root / "batches" / f"{n:012}.json"


def unpack(raw, n, prior):
    record = json.loads(raw)
    require(raw == encode(record) and type(record["sequence"]) is int and record["sequence"] == n
            and record["previous"] == prior and type(record["events"]) is list and record["events"]
            and type(record["format"]) is int and record["format"] == 1)
    return record["events"]


def references(events):
    return {e["sha256"]: e["bytes"] for e in events if "sha256" in e}


class Journal:
    """One fenced writer. Unbatched files are a durable queue, never overwrite originals."""

    def __init__(self, root: Path, checkpoint, replay, now=utc):
        self.root, self.now = root, now
        require(root.resolve() == root and root.is_dir() and root.stat().st_mode & 0o077 == 0)
        self.lock = open(root / ".lock", "a")
        fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for name in ("objects", "batches", "queue", "proofs", "receipts"):
            child = root / name
            child.mkdir(mode=0o700, exist_ok=True)
            require(child.resolve() == child)
        sync(root)
        self.heads = {}
        self.n, self.head, self.pending = 0, ZERO, []
        last = 0
        pin = checkpoint["sequence"]
        require(type(pin) is int and pin >= 0)
        if pin == 0:
            require(checkpoint["head"] == ZERO)
        last_batch = {}
        checked = {}
        for path in sorted((root / "batches").glob("*.json")):
            self.n += 1
            require(path == batch(root, self.n) and not path.is_symlink())
            raw = path.read_bytes()
            events = unpack(raw, self.n, self.head)
            self.head = self.heads[self.n] = digest(raw)
            if self.n == pin:
                require(self.head == checkpoint["head"])
            last_batch = {}
            for event in events:
                last += 1
                require(event["id"] == last)
                if "sha256" in event:
                    key = event["sha256"]
                    if key not in checked:
                        checked[key] = len(blob(root, key))
                    require(checked[key] == event["bytes"])
                last_batch[last] = event
                replay(event)
        require(self.n >= pin)
        self.last = last
        for path in sorted((root / "queue").glob("*.json")):
            event = json.loads(path.read_bytes())
            require(path == self.path(event["id"]) and not path.is_symlink())
            if event["id"] <= last:
                require(event == last_batch[event["id"]])
                path.unlink()
                continue
            self.last += 1
            require(self.last == event["id"])
            if "sha256" in event:
                require(len(blob(root, event["sha256"])) == event["bytes"])
            replay(event)
            self.pending.append(event)
        self.flush()

    def path(self, idx):
        return self.root / "queue" / f"{idx:015}.json"

    def record(self, kind, raw=None, **fields):
        try:
            event = dict(fields, kind=kind, id=self.last + 1, at=self.now())
            if raw is not None:
                key = digest(raw)
                event.update(sha256=key, bytes=len(raw))
                put(object_path(self.root, key), raw)
            put(self.path(event["id"]), encode(event))
            self.last += 1
            self.pending.append(event)
            if len(self.pending) >= 250:
                self.flush()
            return event
        except OSError as exc:
            raise RuntimeError("spool unavailable") from exc

    def flush(self):
        if not self.pending:
            return
        raw = encode(dict(format=1, sequence=self.n + 1, previous=self.head, events=self.pending))
        put(batch(self.root, self.n + 1), raw)
        self.n += 1
        self.head = self.heads[self.n] = digest(raw)
        committed, self.pending = self.pending, []
        for e in committed:
            self.path(e["id"]).unlink()
        sync(self.root / "queue")

    def close(self):
        try:
            self.flush()
        finally:
            self.lock.close()
