"""Only pre-forecast 10-Ks for known and still pending US groups."""

import concurrent.futures
import csv
import datetime
import gzip
import hashlib
import json
import os
import threading
import time
from pathlib import Path

import httpx

R = Path(__file__).resolve().parents[3] / ".runtime"
CACHE = R / "f011-cycle11/annual"


def read(p):
    with open(p) as f:
        return list(csv.DictReader(f))


def history(r):
    need = {}
    for c in read("../cycle-10/known-predictions.csv"):
        if int(c["year"]) < 2020:
            continue
        for k, a in zip(
            [c["cik"], *c["peers"].split()], c["annual_accessions"].split(), strict=True
        ):
            need[k, a] = int(c["year"])
    seen = set()
    for s in read("../cycle-7/submissions.csv"):
        k = s["cik"]
        raw = gzip.decompress(
            (R / "f011-cycle7/sec" / (s["archive"] + ".gz")).read_bytes()
        )
        assert hashlib.sha256(raw).hexdigest() == s["sha256"]
        h = json.loads(raw)
        h = h["filings"]["recent"] if "filings" in h else h
        for i, a in enumerate(h["accessionNumber"]):
            if (k, a) not in need or (k, a) in seen:
                continue
            year = need[k, a]
            assert h["filingDate"][i] <= f"{year}-12-12" and h["form"][i] == "10-K"
            url = f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{a.replace('-', '')}/{h['primaryDocument'][i]}"
            r.append(dict(year=year, cik=k, acc=a, url=url))
            seen.add((k, a))
    for k, a in set(need) - seen:
        r.append(dict(year=need[k, a], cik=k, acc=a, url=""))
    return r


def sources():
    paths = [
        Path("../cycle-10/recruit") / f / "filings.csv"
        for f in ["", "international", "extension"]
    ]
    fixed = [
        dict(year=2026, cik=d["cik"], acc=d["annual"], url=d["annual_url"])
        for p in paths
        for d in read(p)
    ]
    assert len(fixed) == 231
    return sorted(history(fixed), key=lambda x: (-x["year"], x["cik"]))


def fetch(r):
    k = r["cik"]
    path = CACHE / (r["acc"] + ".gz")
    receipt = path.with_suffix(".receipt")
    if receipt.exists():
        return json.loads(receipt.read_text())
    v = dict(r, time="", sha256="", status="missing")
    saved = R / "f011-cycle10-recruit/html" / (k + "-annual.gz")
    if r["year"] == 2026 and saved.exists():
        tm, url, sha = saved.with_suffix(".txt").read_text().split()
        assert (
            url == r["url"]
            and sha == hashlib.sha256(gzip.decompress(saved.read_bytes())).hexdigest()
        )
        v.update(time=tm, sha256=sha, status="archived")
    elif r["url"]:
        for i in range(2):
            with lock:
                time.sleep(0.525)
            try:
                result = client.get(r["url"])
                result.raise_for_status()
                raw = result.content
                assert b"10-k" in raw.lower() and len(raw) > 25000
                path.write_bytes(gzip.compress(raw, compresslevel=1, mtime=0))
                v.update(
                    time=datetime.datetime.now(datetime.UTC).isoformat(),
                    sha256=hashlib.sha256(raw).hexdigest(),
                    status="ok",
                )
                break
            except Exception as e:
                v["status"] = type(e).__name__
                time.sleep(2)
    receipt.write_text(json.dumps(v))
    return v


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    calls = sources()
    print(len(calls), sum(not r["url"] for r in calls), flush=True)
    lock = threading.Lock()
    with (
        httpx.Client(
            headers={
                "User-Agent": os.environ.get(
                    "SEC_USER_AGENT", "Accounts Manager public financial research"
                )
            },
            timeout=35,
        ) as client,
        concurrent.futures.ThreadPoolExecutor(6) as pool,
    ):
        with open("documents.csv", "w") as f:
            w = csv.DictWriter(
                f, ["year", "cik", "acc", "url", "time", "sha256", "status"]
            )
            w.writeheader()
            for i, r in enumerate(pool.map(fetch, calls)):
                w.writerow(r)
                f.flush()
                if i % 100 == 0:
                    print(i, flush=True)
