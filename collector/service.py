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
        require(n > 0 and len(anchors) == 2 and digest(batch(self.root, n).read_bytes()) == checkpoint["head"])
        for i, anchor in enumerate(anchors):
            require(anchor["sequence"] == n and anchor["head"] == checkpoint["head"]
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
    since = None
    try:
        while not pipeline.stop.is_set():
            permission()
            start = time.monotonic()
            if shutil.disk_usage(ROOT).free < config["free_bytes"]:
                notice("low_disk")
            inventory_failed = False
            try:
                observations = read(CONTROL / "expected.json")
                age = (instant(utc()) - instant(observations["as_of"])).total_seconds()
                require(0 <= age <= gap)
                expected = observations["items"]
                require(isinstance(expected, list))
                for item in expected:
                    require(isinstance(item, list) and len(item) == 2 and item[0] in orders
                            and isinstance(item[1], str) and item[1])
            except Exception:
                notice("external_inventory_unavailable")
                inventory_failed = True
                expected = []
            before = monitor.j.n
            if not expected:
                monitor.write("inventory_check", result="unavailable" if inventory_failed else "empty")
            else:
                monitor.write("inventory_check", result="provided", count=len(expected),
                              as_of=observations["as_of"], inventory_sha256=digest(encode(observations)))
            monitor.run(expected)
            if time.monotonic() - start >= gap:
                notice("scan_overrun")
            protected = min(pipeline.positions)
            if protected < before:
                if since is None:
                    since = start
                if time.monotonic() - since >= config["protection_seconds"]:
                    notice("protection_overdue")
            else:
                since = None
            notice("heartbeat", batches=monitor.j.n, protected=protected, pending=len(monitor.pending))
            pipeline.stop.wait(max(0, poll - (time.monotonic() - start)))
    finally:
        pipeline.stop.set()
        monitor.j.close()


def main():
    os.umask(0o077)
    require(sys.argv[1:] in (["watch"], ["restore"]))
    cfg = read(CONTROL / "site.json")
    tsa = Timestamp(cfg["tsa"], CONTROL / "tsa-ca.pem", cfg["policy"])
    if sys.argv[1] == "restore":
        inventory = read(CONTROL / "recovery.json")
        checkpoint = read(CONTROL / "checkpoint.json")
        require(inventory["vault"] in (0, 1)
                and inventory["anchor"]["sequence"] == checkpoint["sequence"]
                and inventory["anchor"]["head"] == checkpoint["head"])
        target = bucket(cfg["vaults"][inventory["vault"]], cfg["retain_until"])
        restore(ROOT, target, inventory["anchor"], inventory["stamps"], tsa)
        notice("restored_fenced")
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
