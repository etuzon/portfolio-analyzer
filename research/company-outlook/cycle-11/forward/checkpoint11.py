"""13 December 2026 read-only filing-history check across eleven older panels."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import httpx

if not __debug__:
    raise RuntimeError("Verification requires assertions enabled.")

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parents[1]
DATA = PRIOR.parents[1] / ".runtime/f011-cycle11-forward"
CHECK = DATA / "histories"
CUT = "2026-12-13"


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save(path, records):
    f = io.StringIO(newline="")
    w = csv.DictWriter(f, list(records[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(records)
    data = f.getvalue().encode()
    if path.exists():
        assert path.read_bytes() == data, path
    else:
        with path.open("xb") as out:
            out.write(data)


def registry():
    old = read(PRIOR / "cycle-9/status.csv")
    records = [(r["horizon"] + "-" + r["panel"], r) for r in old]
    refs = {r["cik"]: r["sha256"] for r in read(PRIOR / "cycle-10/checkpoint.csv")}
    assert len(refs) == 149 and len(records) == 271
    for name, extra in [("forward", ""), ("forwardMix", "international/"), ("forwardExt", "extension/")]:
        calls = read(PRIOR / f"cycle-10/{name}.csv")
        records.extend((name, r) for r in calls)
        ids = {k for r in calls for k in [r["cik"], *r["peers"].split()]}
        assert ids.isdisjoint(refs) and len(ids) == 3 * len(calls)
        for rec in read(PRIOR / f"cycle-10/recruit/{extra}submissions.csv"):
            k = rec["cik"]
            if k in ids and rec["archive"] == f"CIK{k}.json":
                refs[k] = rec["sha256"]
    assert len(refs) == 380 and len(records) == 348
    assert len({name for name, _ in records}) == 11
    assert set(refs) == {k for _, r in records for k in [r["cik"], *r["peers"].split()]}
    assert all(r["status"] == "pending" for _, r in records)
    return records, refs


def load(path, k):
    raw = gzip.decompress(path.read_bytes())
    stamp = path.with_suffix(".utc").read_text()
    obj = json.loads(raw)
    assert str(obj["cik"]).zfill(10) == k
    assert stamp.startswith(CUT)
    return obj, hashlib.sha256(raw).hexdigest(), stamp


def url(k):
    return f"https://data.sec.gov/submissions/CIK{k}.json"


def collect(refs):
    CHECK.mkdir(parents=True, exist_ok=True)
    assert not (HERE / "checkpoint.csv").exists()
    with httpx.Client(
        timeout=35,
        headers={
            "User-Agent": os.environ.get("SEC_USER_AGENT", "Accounts Manager public financial research")
        },
    ) as client:
        for i, k in enumerate(sorted(refs)):
            path = CHECK / (k + ".gz")
            if not path.exists():
                for delay in (0.36, 5, 30):
                    time.sleep(delay)
                    assert datetime.now(UTC).date().isoformat() == CUT
                    try:
                        response = client.get(url(k))
                        response.raise_for_status()
                        assert str(response.json()["cik"]).zfill(10) == k
                        break
                    except httpx.HTTPError:
                        if delay == 30:
                            raise
                with path.open("xb") as f:
                    f.write(gzip.compress(response.content, mtime=0))
                with path.with_suffix(".utc").open("x") as f:
                    f.write(datetime.now(UTC).isoformat())
            load(path, k)
            if i % 40 == 0:
                print(i, flush=True)


def replay(records, refs):
    snapshots = {}
    for k, digest in sorted(refs.items()):
        obj, sha, stamp = load(CHECK / (k + ".gz"), k)
        hist = obj["filings"]["recent"]
        latest = max(
            zip(
                *(hist[key] for key in ("acceptanceDateTime", "filingDate", "accessionNumber", "form")),
                strict=True,
            )
        )
        # A later record of any form triggers separate investigation.
        assert latest[0] < "2026-12-12T18:29:09" and max(hist["filingDate"]) < "2026-12-12", (k, latest)
        assert all(a["filingTo"] < "2026-12-12" for a in obj["filings"]["files"])
        snapshots[k] = {
            "cik": k,
            "url": url(k),
            "retrieved_utc": stamp,
            "sha256": sha,
            "same_digest": int(sha == digest),
            "latest_accepted": latest[0],
            "latest_filed": latest[1],
            "accession": latest[2],
            "form": latest[3],
        }
    observations = []
    for panel, r in records:
        ids = [r["cik"], *r["peers"].split()]
        observations.append(
            {
                "panel": panel,
                "cik": r["cik"],
                "name": r["name"],
                "peers": r["peers"],
                "announce_by": r.get("announce_by", ""),
                "deadline": r["deadline"],
                "status": "pending",
                "last_accepted": max(snapshots[k]["latest_accepted"] for k in ids),
            }
        )
    save(HERE / "checkpoint.csv", list(snapshots.values()))
    save(HERE / "pending.csv", observations)
    print(
        "pending",
        Counter(r["panel"] for r in observations),
        "unchanged byte digests",
        sum(r["same_digest"] for r in snapshots.values()),
        "histories",
        len(snapshots),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--collect", action="store_true")
    records, refs = registry()
    if parser.parse_args().collect:
        collect(refs)
    replay(records, refs)
