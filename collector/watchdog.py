"""Independent receiver for authenticated collector JSON lines. No network or custody inputs."""
from collections import deque
import json
import os
from pathlib import Path
import secrets
import select
import sys
import time

from .journal import Journal, encode, require, utc
from .monitor import instant
from .sources import _object

SIGNALS = frozenset("""
access_stopped bundle_incomplete changed_document clock_regressed coverage_gap
deadline_near external_inventory_unavailable identity_conflict incomplete_replay
interrupted_scan low_disk missed_publication primary_failed primary_proof_failed
protection_overdue quota_pause reconcile_close replica_failed replica_proof_failed
scan_incomplete scan_overrun source_item_absent stopped_review_required
timestamp_failed timing_review unverified_protected_prefix reauthorization_invalid
inventory_regressed inventory_conflict
""".split())


class Receiver:
    """The receiver clock governs escalation. An authenticated operator closes each case."""

    def __init__(self, root, checkpoint, controls, silence, escalate, emit, now=utc, *, protection=120):
        require(all(type(v) is int and v > 0 for v in (silence, escalate, protection)))
        self.controls, self.silence, self.escalate = controls, silence, escalate
        self.emit, self.now = emit, now
        self.open, self.beat, self.high, self.last = {}, None, (0, 0), None
        self.lag, self.protection = deque(), protection
        self.j = Journal(root, checkpoint, self.apply, now)

    def apply(self, event):
        self.last = max(instant(event["at"]), self.last or instant(event["at"]))
        kind = event["kind"]
        if kind == "heartbeat":
            self.beat = instant(event["observed"])
            self.high = event["batches"], event["protected"]
            while self.lag and self.lag[0][0] <= event["protected"]:
                self.lag.popleft()
            if event["protected"] < event["batches"] and (not self.lag or self.lag[-1][0] < event["batches"]):
                self.lag.append((event["batches"], self.beat))
        elif kind == "open":
            self.open[event["reason"]] = dict(event, acknowledged=False, escalated=False)
        else:
            case = self.open[event["reason"]]
            require(case["ticket"] == event["ticket"])
            if kind == "repeated":
                case["repeated"] = True
            elif kind == "closed":
                del self.open[event["reason"]]
            else:
                require(kind in ("acknowledged", "escalated"))
                case[kind] = True

    def record(self, kind, **fields):
        event = self.j.record(kind, **fields)
        self.j.flush()
        self.apply(event)

    def alarm(self, reason):
        if reason not in self.open:
            self.record("open", reason=reason, ticket=secrets.token_hex(16))
        elif self.open[reason]["acknowledged"] and not self.open[reason].get("repeated"):
            self.record("repeated", reason=reason, ticket=self.open[reason]["ticket"])

    def receive(self, raw):
        try:
            row = json.loads(raw, object_pairs_hook=_object)
            code = row["signal"]
            observed = instant(row["at"])
            if code == "heartbeat":
                require(set(row) == {"at", "signal", "batches", "protected", "pending"})
                require(all(type(row[k]) is int and row[k] >= 0 for k in ("batches", "protected", "pending")))
                require(row["protected"] <= row["batches"])
            else:
                require(code in SIGNALS and set(row) == {"at", "signal"})
        except (ValueError, TypeError, KeyError, RuntimeError, RecursionError):
            self.alarm("invalid_signal")
            return
        if code != "heartbeat":
            self.alarm(code)
            return
        if not 0 <= (instant(self.now()) - observed).total_seconds() < self.silence:
            self.alarm("stale_signal")
        elif ((self.beat and observed <= self.beat) or row["batches"] < self.high[0]
              or row["protected"] < self.high[1]):
            self.alarm("replay_or_rollback")
        else:
            if self.beat and (observed - self.beat).total_seconds() >= self.silence:
                self.alarm("heartbeat_gap")
            self.record("heartbeat", observed=row["at"], batches=row["batches"],
                        protected=row["protected"], pending=row["pending"])
            if row["pending"]:
                self.alarm("pending_originals")

    def tick(self):
        now = instant(self.now())
        if self.last and now < self.last:
            self.alarm("receiver_clock")
        for reason, case in list(self.open.items()):
            ticket = case["ticket"]
            if not case["acknowledged"] and (self.controls / (ticket + ".ack")).is_file():
                self.record("acknowledged", reason=reason, ticket=ticket)
            if case["acknowledged"] and (self.controls / (ticket + ".close")).is_file():
                if case.get("repeated"):
                    self.record("open", reason=reason, ticket=secrets.token_hex(16))
                else:
                    self.record("closed", reason=reason, ticket=ticket)
        if not self.beat or (now - self.beat).total_seconds() >= self.silence:
            self.alarm("heartbeat_missing")
        if self.lag and (now - self.lag[0][1]).total_seconds() >= self.protection:
            self.alarm("protection_overdue")
        for reason, case in self.open.items():
            age = (now - instant(case["at"])).total_seconds()
            if not case["acknowledged"] and not case["escalated"] and (
                    age >= self.escalate or age < 0 or reason in ("deadline_near", "reconcile_close", "transport_lost")):
                self.record("escalated", reason=reason, ticket=case["ticket"])
            self.emit(dict(reason=reason, ticket=case["ticket"], since=case["at"],
                           route="acknowledged" if case["acknowledged"] else
                           "alternate" if case["escalated"] else "primary"))


def main():
    os.umask(0o077)
    control = Path("/control")
    cfg = json.loads((control / "watchdog.json").read_bytes(), object_pairs_hook=_object)
    receiver = Receiver(Path("/spool"), cfg["checkpoint"], control, cfg["silence_seconds"],
                        cfg["escalate_seconds"], lambda e: print(encode(e).decode(), flush=True),
                        protection=cfg["protection_seconds"])
    # Bounded nonblocking framing. Silence and partial lines cannot suspend the timer.
    fd = sys.stdin.fileno()
    buf, discarding, next_tick = b"", False, 0
    while True:
        if select.select([fd], [], [], max(0, next_tick - time.monotonic()))[0]:
            chunk = os.read(fd, 65536)
            if not chunk:
                receiver.alarm("transport_lost")
                receiver.tick()
                return 2
            lines = (buf + chunk).split(b"\n")
            buf = lines.pop()
            for line in lines:
                if not discarding:
                    if len(line) > 1024:
                        receiver.alarm("invalid_signal")
                    else:
                        receiver.receive(line)
                discarding = False
            if len(buf) > 1024:
                buf, discarding = b"", True
                receiver.alarm("invalid_signal")
        if time.monotonic() >= next_tick:
            receiver.tick()
            next_tick = time.monotonic() + 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        print('{"reason":"receiver_failed","route":"alternate"}', flush=True)
        sys.exit(2)
