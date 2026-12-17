"""Offline public-metadata checks. No configuration discovery, network, signing or ingestion."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import re
import stat
import tempfile

from app import outlook_custody as protocol

ROOT = Path(__file__).resolve().parents[1]
HISTORY = "4118a8a1b3486a449c7f4ceeabb2562d7c2fcb5922d1586b6f57c6eb4c5a05f4"
PASS, FAIL, ABSENT = "PASS", "FAIL", "NOT CONFIGURED"
HUMAN, UNKNOWN = "REQUIRES HUMAN VERIFICATION", "NOT VERIFIED"
ERRORS = (*protocol._FAILURES, RuntimeError, metadata.PackageNotFoundError)
MOUNT = "/run/outlook-releases"


def require(ok):
    if not ok:
        raise ValueError("Prerequisite failed")


def public_contact(value):
    require(value.isascii() and value.isprintable() and len(value) <= 256)
    organization, _, address = value.rpartition(" ")
    require(organization.strip() and "@" not in organization and value == value.strip())
    local, _, domain = address.partition("@")
    require(len(local) <= 64 and re.fullmatch(r"[\w+-]+(?:\.[\w+-]+)*", local))
    domain = domain.lower()
    require(re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", domain))
    require(not any(domain == suffix or domain.endswith("." + suffix)
                    for suffix in ("example.com", "example.org", "example.net", "local", "invalid", "test", "example")))


def separate(left, right):
    a, b = left.resolve(), right.resolve()
    require(not a.is_relative_to(b) and not b.is_relative_to(a))


def canonical_dir(root):
    require(root.is_absolute() and root.resolve(strict=True) == root and root.is_dir())
    require(root != Path("/") and not root.is_relative_to(ROOT) and not ROOT.is_relative_to(root))


def handoff(root, pin):
    """Administrator-controlled, quiescent, public-only export outside this checkout."""
    canonical_dir(root)
    require({p.name for p in root.iterdir()} == {"trust.json", "archive", "inbox"})
    for directory in (root / "archive", root / "inbox"):
        canonical_dir(directory)
    require(not (root / "trust.json").lstat().st_mode & 0o222)
    return protocol.verify_manifest(root, pin)


def check_archive(root, trust, pin, inventory, inventory_pin, now):
    """Reconcile to an independently authenticated complete inventory. No inbox reads."""
    require(inventory.name == "inventory.json")
    canonical_dir(inventory.parent)
    require(not inventory.is_relative_to(root))
    info = inventory.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not info.st_mode & 0o222)
    raw = protocol._read(inventory)
    require(hashlib.sha256(raw).digest() == protocol._hex(inventory_pin))
    record = protocol._decode(raw)
    protocol._fields(record, ("manifest_sha256", "as_of", "releases"))
    as_of = protocol._instant(record["as_of"])
    require(as_of <= now and record["manifest_sha256"] == pin)
    releases = record["releases"]
    require(isinstance(releases, dict))
    eligible = {k for k, w in protocol._RELEASABLE.items() if w["close"] < now.date().isoformat()}
    require(releases.keys() <= eligible)
    archive = root / "archive"
    require({p.name for p in archive.iterdir()} ==
            {key + suffix for key in releases for suffix in (".json", ".sha256")})
    keys, windows = trust
    for key, receipt in releases.items():
        protocol._fields(receipt, ("sha256", "released_at"))
        path = archive / (key + ".json")
        for member in (path, path.with_suffix(".sha256")):
            require(member.lstat().st_nlink == 1)
        envelope = protocol._archived(path)
        require(envelope is not None)  # _archived checks canonical bytes and the receipt.
        require(hashlib.sha256(envelope).digest() == protocol._hex(receipt["sha256"]))
        verified = protocol._verify(envelope, protocol._RELEASABLE[key], keys, windows[key], as_of)
        require(verified["released_at"] == receipt["released_at"])
    return len(releases)


def probe(scratch, minimum, root, inventory):
    """Explicit staging scratch only. All writes are confined to a new private directory."""
    canonical_dir(scratch)
    require(scratch.name == "outlook-preflight-scratch")
    if root is not None:
        separate(scratch, root)
    if inventory is not None:
        separate(scratch, inventory.parent)
    require(minimum > 0)
    space = os.statvfs(scratch)
    require(space.f_bavail * space.f_frsize >= minimum)
    with tempfile.TemporaryDirectory(dir=scratch) as directory:
        path = Path(directory) / "probe.json"
        require(protocol._publish(path, b"{}"))
        require(not protocol._publish(path, b"{}"))
        require(protocol._archived(path) == b"{}")


def check_runtime():
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        name, version = line.split("==")
        require(metadata.version(name.split("[")[0]) == version)


def check_calendar():
    windows = protocol._WINDOWS
    require(len(windows) == len({w["key"] for w in windows}) == 30)
    require(len(protocol._RELEASABLE) == 29 and "c13-2026" not in protocol._RELEASABLE)
    require(sum(w["count"] for w in windows if w["cycle"] < 12) == 409)
    require(sum(w["count"] for w in windows if w["cycle"] == 12) == 1702)
    require([w["count"] for w in windows if w["supplement"]] == [181] * 3)


def check_history():
    path = ROOT / "reference-data/outlook-history.json.gz"
    require(path.resolve(strict=True) == path and stat.S_ISREG(path.lstat().st_mode))
    require(hashlib.sha256(path.read_bytes()).hexdigest() == HISTORY)


def report(args, now):
    checks = {}
    result = {"at_utc": now.isoformat(), "checks": checks, "deployment_authorized": False}

    def run(name, check, *params):
        try:
            value = check(*params)
        except ERRORS:
            checks[name] = FAIL
            return None
        checks[name] = PASS
        return value

    run("runtime_distribution_versions", check_runtime)
    run("public_history_digest", check_history)
    run("calendar_counts", check_calendar)
    trust = None
    for name, arg, test in (
        ("sec_contact_format", args.contact, public_contact),
        ("declared_shared_sec_requests_per_second", args.sec_rate, lambda n: require(0 < n <= 10)),
        ("declared_scheduler_instances", args.schedulers, lambda n: require(n == 1)),
        ("declared_memory_meets_site_budget_mib", (args.memory_mib, args.required_mib),
         lambda pair: require(pair[0] >= pair[1] > 0)),
        ("scratch_space_link_sync_replay", (args.scratch, args.free_bytes), lambda pair: probe(*pair, args.root, args.inventory)),
        ("manifest_pin_scope_and_layout", (args.root, args.pin), lambda pair: handoff(*pair)),
    ):
        supplied = arg if isinstance(arg, tuple) else (arg,)
        checks[name] = ABSENT
        if any(item is not None for item in supplied):
            if None in supplied:
                checks[name] = FAIL
            else:
                value = run(name, test, arg)
                if name == "manifest_pin_scope_and_layout" and value:
                    trust = value

    name = "archive_matches_supplied_inventory"
    if args.inventory is None and args.inventory_pin is None:
        checks[name] = ABSENT
    elif not args.inventory or not args.inventory_pin or not args.root or not args.pin:
        checks[name] = FAIL
    elif trust is None:
        checks[name] = UNKNOWN
    else:
        count = run(name, check_archive, args.root, trust, args.pin, args.inventory, args.inventory_pin, now)
        if count is not None:
            result["verified_release_pairs"] = count
            if not count:
                checks["signed_pair_verification"] = UNKNOWN

    for name in ("live_provider_access_and_throttling", "effective_mounts_and_durability",
                 "scheduler_heartbeat_and_authorization", "clock_tls_and_alert_delivery",
                 "target_peak_memory_latency_growth", "offsite_restore_and_rollback"):
        checks[name] = UNKNOWN
    for name in ("incident_clearance", "independent_roles_and_key_possession",
                 "registration_receipts_and_cell_order", "inventory_freshness_and_completeness",
                 "first_publication_coverage", "financial_and_release_authority"):
        checks[name] = HUMAN
    return result


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, '{"checks":{"arguments":"FAIL"},"deployment_authorized":false}\n')


def parser():
    cli = SafeParser(description=__doc__, allow_abbrev=False)
    for field in ("root", "inventory", "scratch"):
        cli.add_argument("--" + field, type=Path)
    for field in ("pin", "inventory-pin", "contact"):
        cli.add_argument("--" + field)
    for field in ("schedulers", "memory-mib", "required-mib", "free-bytes", "sec-rate"):
        cli.add_argument("--" + field, type=int)
    return cli


if __name__ == "__main__":
    result = report(parser().parse_args(), datetime.now(timezone.utc))
    print(json.dumps(result, indent=2))
    raise SystemExit(1 if FAIL in result["checks"].values() else 2)
