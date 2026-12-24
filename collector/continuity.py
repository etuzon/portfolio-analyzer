"""Offline, aggregate timing diagnostics for independent custody. Never opens a writer."""
from dataclasses import dataclass
from datetime import datetime, timedelta
import json
from pathlib import Path
import re
import sys

from .journal import ZERO, batch, digest, encode, require, unpack, utc
from .monitor import MAX_BYTES, instant, load_orders, midnight
from .sources import DATA, _object


@dataclass
class Cadence:
    start: datetime
    end: datetime
    observed: datetime | None = None
    completed: datetime | None = None
    longest: timedelta = timedelta()

    def add(self, observed, completed):
        require(self.start <= observed <= completed and observed >= (self.observed or self.start))
        if completed >= self.end:
            return  # A post-close reconciliation cannot fill a pre-close gap.
        self.longest = max(self.longest, observed - (self.observed or self.start),
                           completed - (self.completed or self.start), completed - observed)
        self.observed, self.completed = observed, completed

    def gap(self, cutoff, budget):
        until = min(cutoff, self.end)
        return max(self.longest, until - (self.observed or self.start),
                   until - (self.completed or self.start)) > budget


def events(root, pin, schedule, cutoff, permission):
    """Stream a quiescent, independently pinned batch snapshot. Never replay the writer queue."""
    n = pin["sequence"]
    require(type(n) is int and n > 0 and root.is_dir() and root.resolve() == root
            and not root.stat().st_mode & 0o077)
    folder = root / "batches"
    require(folder.resolve() == folder and sum(1 for _ in folder.iterdir()) == n)
    head, last, previous = ZERO, 0, None
    for i in range(1, n + 1):
        permission()
        path = batch(root, i)
        require(path.is_file() and not path.is_symlink())
        raw = path.read_bytes()
        rows = unpack(raw, i, head)
        head = digest(raw)
        for row in rows:
            last += 1
            at = instant(row["at"])
            require(type(row["id"]) is int and row["id"] == last and at <= cutoff
                    and (previous is None or previous <= at))
            previous = at
            kind = row["kind"]
            require((kind == "plan") == (last == 1))
            if kind in ("plan", "start"):
                require(row["schedule"] == schedule)
            yield row, at
    require(head == pin["head"])


def check_response(event, attempt):
    size, headers = event["bytes"], event["headers"]
    require(type(event["attempt"]) is int and attempt == (
        event["attempt"], event["ref"], event["url"], event["key"]))
    require(type(event["status"]) is int and type(size) is int and size >= 0
            and re.fullmatch("[0-9a-f]{64}", event["sha256"]) and type(headers) is dict)
    valid = (event["status"] == 200 and 0 < size <= MAX_BYTES
             and headers.get("Content-Length") in (None, str(size))
             and headers.get("Content-Encoding") in (None, "identity"))
    require(event["valid"] is valid)


def inspect_snapshot(root, calendar, raw, control, now=utc):
    require(set(control) == {"purpose", "valid_from", "valid_until", "as_of", "orders_sha256",
                             "sequence", "head", "gap_seconds"}
            and control["purpose"] == "independent-continuity-v1"
            and type(control["gap_seconds"]) is int and control["gap_seconds"] > 0)
    cutoff = instant(control["as_of"])
    budget = timedelta(seconds=control["gap_seconds"])

    def permission():
        current = instant(now())
        require(instant(control["valid_from"]) <= current < instant(control["valid_until"])
                and cutoff <= current)

    permission()
    orders = load_orders(calendar, raw() if callable(raw) else raw, control["orders_sha256"])
    schedule = digest(encode(list(orders.values())))
    due = {ref: Cadence(instant(o["start"]), instant(o["end"])) for ref, o in orders.items()
           if instant(o["start"]) <= cutoff}
    windows = [w for w in json.loads(calendar) if not w["open"] or instant(midnight(w["open"])) <= cutoff]
    required = {(w["key"], "sec") for w in windows}
    required.update((w["key"], "issuer") for w in windows if w["announcement"])
    present = {(orders[r]["window"], orders[r]["source"]) for r in due}
    roots = {r: (o["feed"] if o["source"] == "issuer" else f'{DATA}/submissions/CIK{o["cik"]}.json')
             for r, o in orders.items()}
    # Keep one most recent successful response per root. A shared read retains
    # the original receipt time, even when another order uses it much later.
    assigned = set(roots.values())
    attempt = None
    cache, pending = {}, {}
    incomplete = alarms = late = announcements = interrupted = 0
    for e, at in events(root, control, schedule, cutoff, permission):
        kind = e["kind"]
        if kind == "start":
            attempt = None
            interrupted += len(pending)
            cache.clear()
            pending.clear()
        if kind == "alarm":
            alarms += 1
        if kind not in ("attempt", "response", "reuse", "scan"):
            continue
        ref = e["ref"]
        cadence = due[ref]
        if kind != "scan":
            url = e["url"]
            if url not in assigned:
                continue
            own_root = e["key"] is None and url == roots[ref]
            if kind == "attempt":
                require(attempt is None)
                attempt = (e["id"], ref, url, e["key"])
                cache.pop(url, None)
                if own_root:
                    pending[ref] = None
                continue
            if kind == "response":
                check_response(e, attempt)
                attempt = None
                if not e["valid"]:
                    continue
                # One order's attachment or next page can be another's root.
                cache[url] = (e["id"], at, e["sha256"], e["bytes"])
            else:
                require(type(e["response"]) is int and type(e["bytes"]) is int
                        and cache[url] == (e["response"], instant(e["observed"]), e["sha256"], e["bytes"]))
            if own_root:
                pending[ref] = cache[url][1]
            continue
        observed = pending.pop(ref, None)
        require(type(e["complete"]) is bool)
        if not e["complete"]:
            incomplete += 1
            continue
        began = instant(e["began"])
        require(observed is not None and cadence.start <= began <= at)
        announcement = orders[ref]["announce"]
        if announcement and min(began, observed) < instant(announcement) <= at:
            announcements += 1
        if began < cadence.end <= at:
            late += 1
        cadence.add(observed, at)

    permission()
    return dict(as_of=control["as_of"], coverage_verified=False, orders_due=len(due),
                missing_source_classes=len(required - present),
                orders_without_complete_scan=sum(c.completed is None for c in due.values()),
                orders_over_gap=sum(c.gap(cutoff, budget) for c in due.values()),
                incomplete_scans=incomplete, unfinished_root_reads=interrupted + len(pending),
                scans_crossing_announcement=announcements,
                scans_crossing_close=late, alarms=alarms)


def control_file(name):
    path = Path("/control") / name
    require(path.resolve() == path and path.is_file())
    return path.read_bytes()


def main(now=utc):
    try:
        require(len(sys.argv) == 1)
        control = json.loads(control_file("continuity.json"), object_pairs_hook=_object)
        result = inspect_snapshot(Path("/snapshot"), Path(__file__).with_name("calendar.json").read_bytes(),
                                  lambda: control_file("orders.json"), control, now)
    except Exception:
        print('{"coverage_verified":false,"signal":"continuity_review_required"}')
        return 2
    print(encode(result).decode())
    return 2 if not result["orders_due"] or any(v for k, v in result.items()
                                               if k not in ("orders_due", "as_of", "coverage_verified")) else 0


if __name__ == "__main__":
    sys.exit(main())
