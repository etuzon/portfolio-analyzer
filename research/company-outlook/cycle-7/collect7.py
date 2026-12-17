"""Collect dated SEC submission indices only, plus any newly needed FY facts archives."""

from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import UTC, datetime
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from threading import Lock
import time
import httpx

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = ROOT / ".runtime/f011-cycle7/sec"
PANELS = {
    "original": "../cycle-2/forward-predictions.csv",
    "screened": "../cycle-3/prospective-predictions.csv",
}


def forward():
    for group, path in PANELS.items():
        with (HERE / path).open() as f:
            for r in csv.DictReader(f):
                yield group, r


def load(name):
    file = CACHE / (name + ".gz")
    raw = gzip.decompress(file.read_bytes())
    stamp, url, digest = (CACHE / (name + ".receipt")).read_text().split()
    assert sha256(raw).hexdigest() == digest
    data = json.loads(raw)
    if "-submissions-" not in name:
        assert str(data["cik"]).zfill(10) == name[:13][-10:]
    return data, dict(archive=name, retrieved_utc=stamp, url=url, sha256=digest)


last = 0
lock = Lock()


def fetch(client, name):
    global last
    assert re.fullmatch(r"CIK\d{10}(?:-submissions-\d+|-facts)?\.json", name)
    if (CACHE / (name + ".receipt")).exists():
        return load(name)[0]
    if (HERE / "forecasts.utc").exists():
        raise ValueError("Collection closed")
    url = "https://data.sec.gov/" + (
        "api/xbrl/companyfacts/" + name[:13] + ".json"
        if name.endswith("-facts.json")
        else "submissions/" + name
    )
    for delay in (0, 3, 9):
        time.sleep(delay)
        with lock:
            time.sleep(max(0, last + 0.275 - time.monotonic()))
            last = time.monotonic()
        try:
            r = client.get(url)
            r.raise_for_status()
            data = r.json()
            if "-submissions-" not in name and str(data.get("cik")).zfill(10) != name[3:13]:
                raise ValueError("Missing or wrong identifier")
            body = r.content
            digest = sha256(body).hexdigest()
            (CACHE / (name + ".gz")).write_bytes(gzip.compress(body, compresslevel=2, mtime=0))
            (CACHE / (name + ".receipt")).write_text(f"{datetime.now(UTC).isoformat()} {url} {digest}\n")
            return data
        except (httpx.HTTPError, ValueError) as e:
            print(name, type(e).__name__, flush=True)
    return None


def collect(keys, facts=False):
    CACHE.mkdir(parents=True, exist_ok=True)

    def job(item):
        k, first = item
        data = fetch(client, f"CIK{k}-facts.json" if facts else f"CIK{k}.json")
        if data is None or facts:
            return data is not None
        ok = True
        for index in data["filings"]["files"]:
            if index["filingTo"] >= first and index["filingFrom"] <= "2026-12-12":
                ok &= fetch(client, index["name"]) is not None
        return ok

    print("Archive requests", len(keys), flush=True)
    ua = os.environ.get("SEC_USER_AGENT", "Accounts Manager public financial research")
    with httpx.Client(headers={"User-Agent": ua}, timeout=35) as client, ThreadPoolExecutor(4) as pool:
        print("Acquired", sum(pool.map(job, sorted(keys.items()))), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "pending":
        collect({r["cik"]: "2026-01-01" for _, r in forward()})
    if sys.argv[1] == "history":
        with (CACHE.parent / "candidates.csv").open() as f:
            collect(dict(csv.reader(f)))
    if sys.argv[1] == "facts":
        with (CACHE.parent / "missing.txt").open() as f:
            collect({k.strip(): "" for k in f}, True)
