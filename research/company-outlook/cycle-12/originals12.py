"""Collect only known, pre-origin Q3 originals. Annual files were captured in Cycle 11."""

import gzip
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import httpx

from checkpoint12 import D, read, sha, write

R = D.parents[2] / ".runtime"
CACHE = R / "f011-cycle12-known"


def roster():
    need = {
        r["q"]: r for r in read(D.parent / "cycle-11/inputs.csv") if "2020" <= r["year"] <= "2025"
    }
    seen = {}
    for src in read(D.parent / "cycle-7/submissions.csv"):
        raw = gzip.decompress((R / "f011-cycle7/sec" / (src["archive"] + ".gz")).read_bytes())
        assert sha(raw) == src["sha256"]
        obj = json.loads(raw)
        h = obj.get("filings", {}).get("recent", obj)
        for i, a in enumerate(h["accessionNumber"]):
            if a not in need:
                continue
            r = need[a]
            assert (
                r["cik"] == src["cik"]
                and h["form"][i] == "10-Q"
                and h["reportDate"][i] == r["year"] + "-09-30"
            )
            assert h["filingDate"][i] == r["qfiled"] <= r["year"] + "-12-12"
            doc = h["primaryDocument"][i]
            assert re.fullmatch(r"[a-zA-Z0-9_.-]+", doc)
            seen[a] = (
                f"https://www.sec.gov/Archives/edgar/data/{int(r['cik'])}/{a.replace('-', '')}/{doc}"
            )
    return [
        dict(year=r["year"], cik=r["cik"], acc=a, url=seen.get(a, ""), filed=r["qfiled"])
        for a, r in need.items()
    ]


def fetch(rows):
    CACHE.mkdir(exist_ok=True)
    lock = threading.Lock()
    last = 0
    with httpx.Client(
        timeout=42,
        headers={
            "User-Agent": os.getenv("SEC_USER_AGENT", "Accounts Manager public financial research")
        },
    ) as client:

        def one(r):
            nonlocal last
            p = CACHE / (r["acc"] + ".gz")
            recv = p.with_suffix(".json")
            if recv.exists():
                return
            record = dict(**r, status="no_link", sha256="", time="")
            if r["url"]:
                for delay in [0, 5, 13]:
                    time.sleep(delay)
                    with lock:
                        time.sleep(max(0, last + 0.64 - time.monotonic()))
                        last = time.monotonic()
                    try:
                        resp = client.get(r["url"])
                        resp.raise_for_status()
                        raw = resp.content
                        assert b"10-q" in raw.lower() and len(raw) > 10000
                        p.write_bytes(gzip.compress(raw, compresslevel=2, mtime=0))
                        record.update(
                            status="ok", time=datetime.now(UTC).isoformat(), sha256=sha(raw)
                        )
                        break
                    except (httpx.HTTPError, AssertionError) as exc:
                        record.update(status=type(exc).__name__)
            recv.write_text(json.dumps(record))

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(one, rows))


if __name__ == "__main__":
    assert __debug__
    rows = roster()
    print("pre-origin", len(rows), sum(bool(r["url"]) for r in rows), flush=True)
    if sys.argv[1:] == ["--collect"]:
        fetch(rows)
    out = []
    for r in rows:
        p = CACHE / (r["acc"] + ".gz")
        receipt = json.loads(p.with_suffix(".json").read_text())
        assert r.items() <= receipt.items()
        if receipt["status"] == "ok":
            assert sha(gzip.decompress(p.read_bytes())) == receipt["sha256"]
        out.append(receipt)
    write(D / "q3_sources.csv", out)
