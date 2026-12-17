"""Acquire only SEC first originals for this disclosed historical pair."""

from pathlib import Path
import time, gzip, json, hashlib, os, datetime
from threading import Lock
from concurrent.futures import ThreadPoolExecutor
import httpx

D = Path(__file__).resolve().parent
CACHE = D.parents[3] / ".runtime" / "f011-cycle14-links"
CODES = {"AXL": "0001062231", "GM": "0001467858"}
gate = Lock()
last = 0


def fetch(f, url):
    global last
    dest = CACHE / (f + ".gz")
    rec = CACHE / (f + ".json")
    if not dest.exists():
        with gate:
            time.sleep(max(0, last + 1.12 - time.monotonic()))
            last = time.monotonic()
        r = httpx.get(
            url,
            headers={
                "User-Agent": os.getenv(
                    "SEC_USER_AGENT", "Accounts Manager public statement research"
                )
            },
            follow_redirects=True,
            timeout=40,
        )
        r.raise_for_status()
        raw = r.content
        stamp = datetime.datetime.now(datetime.UTC).isoformat()
        rec.write_text(
            json.dumps(
                dict(url=url, received=stamp, sha256=hashlib.sha256(raw).hexdigest())
            )
            + "\n"
        )
        dest.write_bytes(gzip.compress(raw, mtime=0))
    d = gzip.decompress(dest.read_bytes())
    meta = json.loads(rec.read_text())
    assert meta["url"] == url and hashlib.sha256(d).hexdigest() == meta["sha256"]
    return d


def dates(s):
    c = CODES[s]
    name = "CIK" + c + ".json"
    history = json.loads(fetch(name, "https://data.sec.gov/submissions/" + name))
    assert str(history["cik"]).zfill(10) == c
    parts = [history["filings"]["recent"]]
    for f in history["filings"]["files"]:
        if f["filingTo"] >= "2017-04-01":
            parts.append(
                json.loads(
                    fetch(f["name"], "https://data.sec.gov/submissions/" + f["name"])
                )
            )
    packets = []
    for part in parts:
        for rec in map(
            lambda z: dict(zip(part.keys(), z)), zip(*part.values(), strict=True)
        ):
            end = rec["reportDate"]
            if not end:
                continue
            y = int(end[:4])
            p = {"03-31": "Q1", "09-30": "Q3", "12-31": "FY"}.get(end[-5:])
            if (
                p == "FY"
                and rec["form"] == "10-K"
                and s == "AXL"
                and 2017 <= y <= 2023
                or p == "Q1"
                and rec["form"] == "10-Q"
                and 2017 <= y <= 2025
                or p == "Q3"
                and rec["form"] == "10-Q"
                and 2017 <= y <= 2024
            ):
                url = f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{rec['accessionNumber'].replace('-', '')}/{rec['primaryDocument']}"
                packets.append(
                    (s + str(y) + p, rec["filingDate"], rec["acceptanceDateTime"], url)
                )
    years = {}
    for t in sorted(packets):
        years.setdefault(t[0], t)
    assert len(years) == (24 if s == "AXL" else 17), list(years)
    return list(years.values())


def pull(args):
    ident, day, stamp, url = args
    try:
        blob = fetch(ident, url)
        print(ident, day, len(blob), flush=True)
    except Exception as exc:
        print(ident, type(exc).__name__, flush=True)


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    for attempt in range(4):
        try:
            with ThreadPoolExecutor(8) as pool:
                axl, gm = pool.map(dates, ["AXL", "GM"])
                jobs = sorted(axl + gm, key=lambda t: t[1], reverse=True)
                list(pool.map(pull, jobs))
                if all((CACHE / (t[0] + ".gz")).exists() for t in jobs):
                    break
        except httpx.HTTPError as e:
            print(type(e).__name__, flush=True)
