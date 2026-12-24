"""Independent RFC 3161 and S3 Object Lock adapters. No application integration."""
from base64 import b64encode, b64decode
from datetime import UTC, datetime, timedelta
import re
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
import http.client

from .journal import (ZERO, batch, blob, digest, encode, object_path, put, references,
                      require, unpack, utc)


def openssl(*args, data=None):
    return subprocess.run(["openssl", "ts", *args], input=data, capture_output=True,
                          check=True, timeout=30).stdout


class Timestamp:
    def __init__(self, url, ca, policy, skew=2):
        require(type(skew) is int and 0 <= skew <= 60)
        self.skew = timedelta(seconds=skew)
        self.url, self.ca, self.policy = urlsplit(url), ca, policy
        require(self.url.scheme == "https" and self.url.netloc == self.url.hostname
                and not self.url.query and not self.url.fragment and policy)

    def request(self, query):
        conn = http.client.HTTPSConnection(self.url.hostname, timeout=20)
        try:
            conn.request("POST", self.url.path, query, {"Content-Type": "application/timestamp-query"})
            r = conn.getresponse()
            require(r.status == 200 and r.headers.get_content_type() == "application/timestamp-reply")
            data = r.read(1048577)
            require(0 < len(data) <= 1048576)
            return data
        finally:
            conn.close()

    def issue(self, raw):
        q = openssl("-query", "-sha256", "-cert", "-tspolicy", self.policy, data=raw)
        reply = self.request(q)
        proof = encode({"query": b64encode(q).decode(), "reply": b64encode(reply).decode(),
                        "received": utc()})
        self.verify(raw, proof)
        return proof

    def verify(self, raw, proof):
        pair = json.loads(proof)
        with TemporaryDirectory() as tmp:
            q, r = Path(tmp) / "request", Path(tmp) / "reply"
            q.write_bytes(b64decode(pair["query"], validate=True))
            r.write_bytes(b64decode(pair["reply"], validate=True))
            args = ["-verify", "-in", str(r), "-CAfile", str(self.ca)]
            openssl(*args, "-queryfile", str(q))
            openssl(*args, "-digest", digest(raw))
            signed = openssl("-reply", "-in", str(r), "-text").decode()
            match = re.search(r"^Time stamp: (.+?) GMT$", signed, re.M)
            require(match)
            value = match[1]
            pattern = "%b %d %H:%M:%S" + (".%f" if "." in value else "") + " %Y"
            generation = datetime.strptime(value, pattern).replace(tzinfo=UTC)
            received = datetime.fromisoformat(pair["received"])
            require(generation <= received + self.skew and received <= datetime.now(UTC) + self.skew)
            for event in json.loads(raw)["events"]:
                require(datetime.fromisoformat(event["at"]) <= generation + self.skew)
            text = openssl("-query", "-in", str(q), "-text").decode()
            require("Nonce: 0x" in text and f"Policy OID: {self.policy}\n" in text
                    and "Hash Algorithm: sha256" in text)


class LockedBucket:
    """Use an independently provisioned restricted role. Always pin and reread a version."""

    def __init__(self, client, bucket, until):
        self.client, self.bucket = client, bucket
        self.until = datetime.fromisoformat(until)
        require(self.until > datetime.now(UTC))

    def get(self, key, version):
        require(type(version) is str and version.strip() and version != "null")
        r = self.client.get_object(Bucket=self.bucket, Key=key, VersionId=version)
        with r["Body"] as body:
            require(r["VersionId"] == version and r["ObjectLockMode"] == "COMPLIANCE"
                    and r["ObjectLockRetainUntilDate"] >= self.until)
            return body.read()

    def store(self, key, raw):
        args = dict(Bucket=self.bucket, Key=key)
        try:
            r = self.client.put_object(**args, Body=raw, IfNoneMatch="*",
                                       ChecksumSHA256=b64encode(bytes.fromhex(digest(raw))).decode(),
                                       ObjectLockMode="COMPLIANCE", ObjectLockRetainUntilDate=self.until)
        except Exception as exc:
            if getattr(exc, "response", {}).get("ResponseMetadata", {}).get("HTTPStatusCode") != 412:
                raise
            r = self.client.head_object(**args)
        version = r["VersionId"]
        require(self.get(key, version) == raw)
        return version


def proof_path(root, n):
    return root / "proofs" / f"{n:012}.json"


def stamp(root, n, tsa, head):
    raw = batch(root, n).read_bytes()
    require(digest(raw) == head)
    path = proof_path(root, n)
    if not path.exists():
        proof = tsa.issue(raw)
        put(path, proof)
    else:
        proof = path.read_bytes()
        tsa.verify(raw, proof)
    return digest(proof)


def archive(root, n, vault, label, previous, versions, head):
    """Replicate raw evidence even while timestamping is down."""
    raw = batch(root, n).read_bytes()
    require(digest(raw) == head)
    prior = previous["head"] if previous else ZERO
    events = unpack(raw, n, prior)
    objects = {}
    for key, size in references(events).items():
        if key not in versions:
            data = blob(root, key)
            require(len(data) == size)
            versions[key] = vault.store("objects/" + key, data)
        objects[key] = versions[key]
    version = vault.store(f"batches/{n}", raw)
    receipt = encode(dict(head=digest(raw), version=version, objects=objects, previous=previous))
    anchor = dict(sequence=n, head=digest(raw), digest=digest(receipt),
                  version=vault.store(f"receipts/{n}", receipt))
    # Only the immediately preceding anchor, never a nested in-memory history.
    put(root / "receipts" / f"{label}-{n}.json", encode(anchor))
    return anchor


def archive_stamp(root, n, vault, label, expected):
    proof = proof_path(root, n).read_bytes()
    require(digest(proof) == expected)
    a = {"version": vault.store(f"proofs/{n}", proof), "digest": digest(proof)}
    put(root / "receipts" / f"{label}-{n}.time", encode(a))


def restore(root, vault, anchor, stamps, tsa, *, permission=lambda: None):
    """Fenced recovery from ONE vault and independently authenticated inventory."""
    def get(key, version):
        permission()
        return vault.get(key, version)

    permission()
    require(root.is_dir() and not any(root.iterdir()) and root.resolve() == root
            and root.stat().st_mode & 0o077 == 0)
    for name in ("objects", "batches", "proofs"):
        (root / name).mkdir(mode=0o700)
    n = anchor["sequence"]
    require(type(n) is int and n > 0 and len(stamps) == n)
    while n:
        require(type(anchor["sequence"]) is int and anchor["sequence"] == n)
        receipt = get(f"receipts/{n}", anchor["version"])
        require(digest(receipt) == anchor["digest"])
        info = json.loads(receipt)
        raw = get(f"batches/{n}", info["version"])
        require(digest(raw) == info["head"] == anchor["head"])
        previous = info["previous"]
        events = unpack(raw, n, previous["head"] if previous else ZERO)
        ref = stamps[str(n)]
        proof = get(f"proofs/{n}", ref["version"])
        require(digest(proof) == ref["digest"])
        tsa.verify(raw, proof)
        refs = references(events)
        require(set(refs) == set(info["objects"]))
        for key, size in refs.items():
            path = object_path(root, key)
            data = blob(root, key) if path.exists() else get("objects/" + key, info["objects"][key])
            require(digest(data) == key and len(data) == size)
            put(path, data)
        put(batch(root, n), raw)
        put(proof_path(root, n), proof)
        anchor = previous
        n -= 1
    require(anchor is None)
