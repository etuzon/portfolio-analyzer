"""Manual, date-locked source acquisition for the registered prospective cohorts."""

import gzip
import hashlib
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Lock

import httpx

from checkpoint11 import CUT, DATA, HERE, PRIOR, read, url

EXT = PRIOR / "cycle-10/recruit/extension"
REGISTRY = {"unpaired", "incomplete", "incomplete_sparse"}
RECRUIT = DATA.parent / "f011-cycle10-recruit"


def universe():
    records = {r["cik"]: r for r in read(EXT / "attempts.csv") if r["reason"] in REGISTRY}
    assert len(records) == 692 and all(r["gaps"] for r in records.values())
    return records


def archived(k, item, link):
    path = DATA / item / k
    raw = gzip.decompress(path.with_suffix(".gz").read_bytes())
    stamp, source, digest = path.with_suffix(".txt").read_text().split()
    assert source == link and hashlib.sha256(raw).hexdigest() == digest and stamp[:10] == CUT
    return raw, {"cik": k, "source": item, "url": link, "sha256": digest, "retrieved_utc": stamp}


def acquire(items):
    assert not (HERE / "registration.sha256").exists()
    assert datetime.now(UTC).date().isoformat() == CUT
    assert len({(k, i) for k, i, _ in items}) == len(items)
    ua = os.environ.get("SEC_USER_AGENT", "Accounts Manager public financial research")
    lock = Lock()
    last = 0
    with httpx.Client(timeout=45, headers={"User-Agent": ua}) as client:

        def fetch(job):
            nonlocal last
            k, item, link = job
            assert re.fullmatch(r"[0-9]{10}", k)
            if item == "submissions":
                assert link == url(k)
            elif item == "statements":
                assert re.fullmatch(
                    rf"https://www\.sec\.gov/Archives/edgar/data/{int(k)}/[0-9]{{18}}/[a-zA-Z0-9._-]+\.html?",
                    link,
                )
            else:
                raise ValueError(item)
            path = DATA / item / k
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.with_suffix(".txt").exists():
                archived(*job)
                return
            for delay in [0, 4, 12]:
                time.sleep(delay)
                with lock:
                    time.sleep(max(0, last + 0.36 - time.monotonic()))
                    last = time.monotonic()
                try:
                    response = client.get(link)
                    response.raise_for_status()
                    raw = response.content
                    if item == "submissions":
                        assert str(response.json()["cik"]).zfill(10) == k
                    else:
                        assert b"<html" in raw[:12000].lower() and str(int(k)).encode() in raw
                    break
                except (httpx.HTTPError, AssertionError) as exc:
                    print(k, type(exc).__name__, flush=True)
                    if delay == 12:
                        raise
            stamp = datetime.now(UTC).isoformat()
            assert stamp.startswith(CUT)
            with path.with_suffix(".gz").open("xb") as f:
                f.write(gzip.compress(raw, compresslevel=3, mtime=0))
            with path.with_suffix(".txt").open("x") as f:
                f.write(f"{stamp} {link} {hashlib.sha256(raw).hexdigest()}\n")
            archived(*job)

        with ThreadPoolExecutor(3) as executor:
            list(executor.map(fetch, items))
    print("retrieved", len(items))


if __name__ == "__main__":
    if sys.argv[1:] == ["--submissions"]:
        acquire(
            [
                (k, "submissions", url(k))
                for k, r in sorted(universe().items())
                if r["country"] and r["reason"] != "unpaired"
            ]
        )
    elif sys.argv[1:] == ["--statements"]:
        acquire([(r["cik"], "statements", r["q3_url"]) for r in read(DATA / "tentative.csv")])
    else:
        raise SystemExit("Acquisition belongs to the original registration only.")
