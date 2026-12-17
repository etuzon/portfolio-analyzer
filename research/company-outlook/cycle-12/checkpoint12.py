"""On-demand SEC filing metadata for the 15 original registrations. Never assigns a grade."""

import csv
import gzip
import hashlib
import io
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import httpx

D = Path(__file__).resolve().parent
OLD = D.parent / "cycle-11/forward"
ARCH = D.parents[2] / ".runtime/f011-cycle12-check"


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, rows):
    b = io.StringIO(newline="")
    w = csv.DictWriter(b, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    if p.exists():
        if p.read_text() != b.getvalue():
            raise ValueError(p)
    else:
        with p.open("x") as f:
            f.write(b.getvalue())


def sha(x):
    return hashlib.sha256(x).hexdigest()


def old():
    a = []
    for v in read(OLD / "ledger.csv") + [dict(source="cycle-11/forward/forecasts.csv", calls=61)]:
        p = D.parent / v["source"]
        assert "sha256" not in v or v["sha256"] == sha(p.read_bytes())
        rr = read(p)
        assert len(rr) == int(v["calls"])
        for j, r in enumerate(rr):
            panel = v.get("panel", r.get("panel"))
            assert r.get("status", "pending") == "pending"
            a.append(
                dict(
                    panel=panel,
                    cik=r["cik"],
                    name=r.get("name", r.get("symbol")),
                    sic=r.get("sic", ""),
                    peers=r.get("peers", ""),
                    alternate=r.get("alternate", ""),
                    deadline=v.get("deadline", r.get("deadline")),
                    announcement="31/03/2027" if "guidance" in panel else "",
                    source=v["source"],
                    row=j + 2,
                    sha256=sha(p.read_bytes()),
                    v6=r.get("v6", ""),
                    third=r.get("third", ""),
                    midpoint_m=r.get("raw_m", ""),
                )
            )
    assert len(a) == 409 and len({r["panel"] for r in a}) == 15
    return a


def members(r):
    return [r["cik"], *r["peers"].split(), *r["alternate"].split()]


def url(k):
    return f"https://data.sec.gov/submissions/CIK{k}.json"


def collect(keys):
    assert datetime.now(UTC).date().isoformat() == "2026-12-13"
    ARCH.mkdir(exist_ok=True)
    lock = threading.Lock()
    last = 0
    with httpx.Client(
        timeout=40,
        headers={
            "User-Agent": os.getenv("SEC_USER_AGENT", "Accounts Manager public financial research")
        },
    ) as client:

        def fetch(k):
            nonlocal last
            p = ARCH / (k + ".gz")
            if p.exists():
                return
            for delay in [0, 4, 20]:
                time.sleep(delay)
                with lock:
                    time.sleep(max(0, last + 0.41 - time.monotonic()))
                    last = time.monotonic()
                try:
                    response = client.get(url(k))
                    response.raise_for_status()
                    assert int(response.json()["cik"]) == int(k)
                    with p.open("xb") as f:
                        f.write(gzip.compress(response.content, mtime=0))
                    with p.with_suffix(".utc").open("x") as f:
                        f.write(datetime.now(UTC).isoformat())
                    break
                except httpx.HTTPError as e:
                    print(k, type(e).__name__, flush=True)

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(fetch, keys))


def run():
    a = old()
    keys = sorted({k for r in a for k in members(r)})
    assert len(keys) == 592
    if sys.argv[1:] == ["--collect"]:
        collect(keys)
    ck = {}
    for k in keys:
        p = ARCH / (k + ".gz")
        raw = gzip.decompress(p.read_bytes())
        obj = json.loads(raw)
        stamp = p.with_suffix(".utc").read_text()
        assert stamp.startswith("2026-12-13") and str(obj["cik"]).zfill(10) == k
        hist = obj["filings"]["recent"]
        stamp0, filing, acc, form = max(
            zip(
                *(hist[t] for t in ["acceptanceDateTime", "filingDate", "accessionNumber", "form"]),
                strict=True,
            )
        )
        assert (
            stamp0 < "2026-12-12T18:29:09"
            and max(hist["filingDate"]) < "2026-12-12"
            and all(f["filingTo"] < "2026-12-12" for f in obj["filings"]["files"])
        ), ("Review original filing before continuing", k, stamp0)
        ck[k] = dict(
            cik=k,
            name=obj["name"],
            sic=obj["sic"],
            country=(obj.get("addresses", {}).get("business") or {}).get("countryCode"),
            url=url(k),
            retrieved=stamp,
            sha256=sha(raw),
            latest=stamp0,
            form=form,
            accession=acc,
            filed=filing,
        )
    for r in a:
        r.update(latest=max(ck[k]["latest"] for k in members(r)), status="pending")
    write(D / "checkpoint.csv", list(ck.values()))
    write(D / "prior_calls.csv", a)
    print(len(a), len(keys), max(r["latest"] for r in a))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    run()
