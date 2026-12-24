"""Standalone custody service. All runtime inputs belong on independent restricted mounts."""
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sys
from threading import Event, Thread, Lock
import time

from .journal import batch, digest, encode, require, utc
from .monitor import load_orders, Monitor, instant
from .sources import _object
from .plan import assess
from .vault import LockedBucket, Timestamp, archive, archive_stamp, restore, stamp

ROOT = Path("/spool")
CONTROL = Path("/control")


def notice(code, **numbers):
    # Only fixed signal codes, aggregate counts and UTC leave the custody boundary.
    print(encode(dict(signal=code, at=utc(), **numbers)).decode(), flush=True)


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=_object)


class Pipeline:
    """Independent retry cursors. Neither target nor the TSA can block acquisition."""
    def __init__(self, root, tsa, vaults, alert, heads=None):
        require(len(vaults) == 2 and vaults[0] is not vaults[1])
        self.root, self.tsa, self.vaults, self.alert = root, tsa, vaults, alert
        self.anchors = [None, None]
        self.versions = [{}, {}]
        self.positions = [0] * 5
        self.stop = Event()
        self.heads = heads
        self.seen, self.verified = {}, {}
        self.guard = Lock()

    def resume(self, checkpoint):
        """Optional externally witnessed prefix covering BOTH stores and all time proofs."""
        if "protected_anchors" not in checkpoint:
            return
        n = checkpoint["sequence"]
        anchors = checkpoint["protected_anchors"]
        require(type(n) is int and n > 0 and len(anchors) == 2 and digest(batch(self.root, n).read_bytes()) == checkpoint["head"])
        for i, anchor in enumerate(anchors):
            require(type(anchor["sequence"]) is int and anchor["sequence"] == n and anchor["head"] == checkpoint["head"]
                    and type(anchor["version"]) is str and anchor["version"].strip()
                    and anchor["version"] != "null" and re.fullmatch("[0-9a-f]{64}", anchor["digest"]))
            tip = self.vaults[i].get(f"receipts/{n}", anchor["version"])
            require(digest(tip) == anchor["digest"] and json.loads(tip)["head"] == checkpoint["head"])
        self.anchors = anchors.copy()
        self.positions = [n] * 5

    def step(self, lane):
        n = self.positions[lane] + 1
        if not batch(self.root, n).exists():
            return False
        with self.guard:
            if self.heads is not None:
                if n not in self.heads:
                    return False
                head = self.heads[n]
            else:
                head = self.seen.setdefault(n, digest(batch(self.root, n).read_bytes()))
        if lane == 0:
            self.verified[n] = stamp(self.root, n, self.tsa, head)
        elif lane <= 2:
            i = lane - 1
            self.anchors[i] = archive(self.root, n, self.vaults[i], i,
                                      self.anchors[i], self.versions[i], head)
        else:
            i = lane - 3
            if self.positions[0] < n:
                return False
            archive_stamp(self.root, n, self.vaults[i], i, self.verified[n])
        self.positions[lane] = n
        return True

    def worker(self, lane):
        wait = 1
        while not self.stop.is_set():
            try:
                if not self.step(lane):
                    self.stop.wait(1)
                wait = 1
            except Exception:
                self.alert(("timestamp_failed", "primary_failed", "replica_failed",
                            "primary_proof_failed", "replica_proof_failed")[lane])
                self.stop.wait(wait)
                wait = min(60, wait * 2)

    def start(self):
        for lane in range(len(self.positions)):
            Thread(target=self.worker, args=(lane,), daemon=True).start()


def restricted_inputs(config):
    raw = (CONTROL / "orders.json").read_bytes()
    calendar = Path(__file__).with_name("calendar.json").read_bytes()
    orders = load_orders(calendar, raw, config["orders_sha256"])
    require(config["purpose"] == "independent-preservation-v1")
    require(instant(config["valid_from"]) <= instant(utc()) < instant(config["valid_until"]))
    require(instant(config["retain_until"]) > max(instant(o["end"]) for o in orders.values()))
    require(instant(config["retain_until"]) > instant(config["valid_until"]))
    for field in ("poll_seconds", "gap_seconds", "free_bytes", "protection_seconds"):
        require(type(config[field]) is int and config[field] > 0)
    require(config["gap_seconds"] > config["poll_seconds"])
    agent = config["contact"]
    require(agent.isascii() and agent.isprintable() and len(agent) <= 256 and agent == agent.strip())
    org, _, mail = agent.rpartition(" ")
    require(org.strip() and "@" not in org and re.fullmatch(
        r"[\w+-]+(?:\.[\w+-]+)*@(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}", mail))
    require(not re.search(r"(?:@|\.)(?:example\.(?:com|org|net)|invalid|example|local|test)$", mail.lower()))
    targets = config["vaults"]
    require(len(targets) == 2 and targets[0]["bucket"] != targets[1]["bucket"]
            and targets[0]["profile"] != targets[1]["profile"])
    return orders


def bucket(settings, until):
    import boto3
    from botocore.config import Config
    client = boto3.Session(profile_name=settings["profile"]).client(
        "s3", region_name=settings["region"],
        config=Config(connect_timeout=10, read_timeout=30, retries={"total_max_attempts": 2}))
    return LockedBucket(client, settings["bucket"], until)


def inventory(monitor, gap):
    """An older or equivocal list must never erase a known missing publication."""
    try:
        observation = read(CONTROL / "expected.json")
        require(set(observation) == {"as_of", "items"})
        as_of = instant(observation["as_of"])
        require(0 <= (instant(monitor.now()) - as_of).total_seconds() <= gap)
        expected = observation["items"]
        require(type(expected) is list)
        for item in expected:
            require(type(item) is list and len(item) == 2 and item[0] in monitor.orders
                    and isinstance(item[1], str) and item[1].strip() == item[1] and item[1])
        require(len(set(map(tuple, expected))) == len(expected))
        fingerprint = digest(encode(observation))
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, RecursionError):
        monitor.warn("external_inventory_unavailable")
        monitor.write("inventory_check", result="unavailable")
        return []
    if monitor.inventory:
        prior, pin = monitor.inventory
        if as_of < prior or (as_of == prior and pin != fingerprint):
            monitor.warn("inventory_regressed" if as_of < prior else "inventory_conflict")
            monitor.write("inventory_check", result="rejected", inventory_sha256=fingerprint)
            return []
    monitor.write("inventory_check", result="provided" if expected else "empty", count=len(expected),
                  items=expected, as_of=observation["as_of"], inventory_sha256=fingerprint)
    return expected


def reauthorize(monitor):
    """Optional authenticated, one-refusal clearance. Never clear Retry-After."""
    path = CONTROL / "reauthorize.json"
    if not path.exists():
        return
    try:
        grant = read(path)
        require(set(grant) == {"schedule", "group", "response", "valid_from", "valid_until"})
        group, response = grant["group"], grant["response"]
        require(grant["schedule"] == monitor.schedule and type(response) is int
                and monitor.refusals.get(group) == response and response > 0
                and instant(grant["valid_from"]) <= instant(monitor.now()) < instant(grant["valid_until"]))
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, RecursionError):
        monitor.warn("reauthorization_invalid")
        return
    monitor.write("access_reauthorized", group=group, response=response, grant_sha256=digest(encode(grant)))
    monitor.j.flush()


def protection_age(journal, protected, at):
    if protected == journal.n:
        return 0
    raw = batch(journal.root, protected + 1).read_bytes()
    require(digest(raw) == journal.heads[protected + 1])
    return (instant(at) - instant(json.loads(raw)["events"][0]["at"])).total_seconds()


def recover_site(cfg, inventory, checkpoint, tsa):
    """Never touch a vault on the strength of a preservation schedule alone."""
    def permission():
        now = instant(utc())
        require((CONTROL / "STOP").is_file() and cfg["purpose"] == "independent-preservation-v1"
                and instant(cfg["valid_from"]) <= now < instant(cfg["valid_until"]) < instant(cfg["retain_until"])
                and inventory["purpose"] == "independent-restore-v1"
                and instant(inventory["valid_from"]) <= now < instant(inventory["valid_until"]))

    permission()
    require(set(inventory) == {"purpose", "valid_from", "valid_until", "vault", "anchor", "stamps"})
    index, anchor, stamps = inventory["vault"], inventory["anchor"], inventory["stamps"]
    require(type(index) is int and index in (0, 1))
    n = checkpoint["sequence"]
    require(type(n) is int and n > 0 and type(anchor["sequence"]) is int and anchor["sequence"] == n
            and anchor["head"] == checkpoint["head"] and re.fullmatch("[a-f0-9]{64}", anchor["head"])
            and set(anchor) == {"sequence", "head", "digest", "version"}
            and type(stamps) is dict and len(stamps) == n)
    if "protected_anchors" in checkpoint:
        require(len(checkpoint["protected_anchors"]) == 2 and checkpoint["protected_anchors"][index] == anchor)
    def reference(ref):
        require(type(ref["version"]) is str and ref["version"].strip() == ref["version"]
                and ref["version"] not in ("", "null") and re.fullmatch("[a-f0-9]{64}", ref["digest"]))
    reference(anchor)
    for i in range(1, n + 1):
        ref = stamps[str(i)]
        require(set(ref) == {"digest", "version"})
        reference(ref)
    target = bucket(cfg["vaults"][index], cfg["retain_until"])
    restore(ROOT, target, anchor, stamps, tsa, permission=permission)
    permission()
    notice("restored_fenced")


def serve(config, orders, tsa, targets):
    poll, gap = config["poll_seconds"], config["gap_seconds"]
    authorized = instant(config["valid_until"])

    pipeline = Pipeline(ROOT, tsa, targets, notice)

    def permission():
        require(not pipeline.stop.is_set() and instant(config["valid_from"]) <= instant(utc()) < authorized
                and not (CONTROL / "STOP").exists())

    from .monitor import download

    def request(url, agent):
        permission()
        return download(url, agent)

    permission()
    checkpoint = read(CONTROL / "checkpoint.json")
    monitor = Monitor(ROOT, checkpoint, orders, config["contact"],
                      config["rps"], gap, notice, request=request)
    pipeline.heads = monitor.j.heads
    try:
        pipeline.resume(checkpoint)
    except Exception:
        notice("unverified_protected_prefix")
        # Reverify from genesis. A target outage cannot disable acquisition.
    permission()
    pipeline.start()
    signal.signal(signal.SIGTERM, lambda *_: pipeline.stop.set())
    try:
        while not pipeline.stop.is_set():
            permission()
            start = time.monotonic()
            if shutil.disk_usage(ROOT).free < config["free_bytes"]:
                notice("low_disk")
            reauthorize(monitor)
            expected = inventory(monitor, gap)
            monitor.run(expected)
            if time.monotonic() - start >= gap:
                monitor.warn("scan_overrun")
            protected = min(pipeline.positions)
            age = protection_age(monitor.j, protected, utc())
            if age < 0 or age >= config["protection_seconds"]:
                notice("protection_overdue")
            notice("heartbeat", batches=monitor.j.n, protected=protected, pending=len(monitor.pending))
            pipeline.stop.wait(max(0, poll - (time.monotonic() - start)))
    finally:
        pipeline.stop.set()
        monitor.j.close()


def main():
    os.umask(0o077)
    require(sys.argv[1:] in (["watch"], ["restore"], ["plan"]))
    cfg = read(CONTROL / "site.json")
    if sys.argv[1] == "plan":
        orders = restricted_inputs(cfg)
        estimate = assess(Path(__file__).with_name("calendar.json").read_bytes(), orders,
                          cfg["rps"], cfg["poll_seconds"], cfg["gap_seconds"])
        print(encode(estimate).decode(), flush=True)
        if estimate["missing_source_classes"] or estimate["poll_too_short"] or estimate["gap_at_risk"]:
            sys.exit(2)
        return
    tsa = Timestamp(cfg["tsa"], CONTROL / "tsa-ca.pem", cfg["policy"])
    if sys.argv[1] == "restore":
        recover_site(cfg, read(CONTROL / "recovery.json"), read(CONTROL / "checkpoint.json"), tsa)
        return
    orders = restricted_inputs(cfg)
    targets = [bucket(v, cfg["retain_until"]) for v in cfg["vaults"]]
    serve(cfg, orders, tsa, targets)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        notice("stopped_review_required")
        sys.exit(2)
