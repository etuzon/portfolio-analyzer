"""Retrieve dated public reports into a local cache. No account data."""

from pathlib import Path
import json, gzip, os, time, hashlib, datetime
import httpx

D = Path(__file__).resolve().parent
OLD = D.parents[3] / ".runtime" / "f011-cycle10-recruit"
CACHE = D.parents[3] / ".runtime" / "f011-cycle14-earnings"
CACHE.mkdir(exist_ok=True)
SYMS = {"KO": "0000021344", "PEP": "0000077476", "KDP": "0001418135"}


def utc():
    return datetime.datetime.now(datetime.UTC).isoformat()


from threading import Lock

gate = Lock()
last = 0


def get(path, url):
    global last
    dst = CACHE / (path + ".gz")
    log = CACHE / (path + ".json")
    if dst.exists():
        raw = gzip.decompress(dst.read_bytes())
        meta = json.loads(log.read_text())
        assert url == meta["url"] and hashlib.sha256(raw).hexdigest() == meta["sha256"]
        return raw
    with gate:
        time.sleep(max(0, 1.25 + last - time.monotonic()))
        last = time.monotonic()
    r = httpx.get(
        url,
        headers={
            "User-Agent": os.getenv(
                "SEC_USER_AGENT", "Accounts Manager public statement research"
            )
        },
        timeout=30,
        follow_redirects=True,
    )
    r.raise_for_status()
    raw = r.content
    log.write_text(
        json.dumps(
            dict(
                url=url,
                utc=utc(),
                sha256=hashlib.sha256(raw).hexdigest(),
                final=str(r.url),
            )
        )
        + "\n"
    )
    dst.write_bytes(gzip.compress(raw, mtime=0))
    return raw


def releases():
    for sym, c in SYMS.items():
        name = "CIK" + c + ".json"
        d = json.loads(get(name, "https://data.sec.gov/submissions/" + name))
        assert str(d["cik"]).zfill(10) == c
        chunks = [d["filings"]["recent"]]
        for f in d["filings"]["files"]:
            if f["filingTo"] >= "2013-01-01":
                chunks.append(
                    json.loads(
                        get(f["name"], "https://data.sec.gov/submissions/" + f["name"])
                    )
                )
        for chunk in chunks:
            for rec in map(lambda a: dict(zip(chunk.keys(), a)), zip(*chunk.values())):
                d = rec["filingDate"]
                if (
                    rec["form"] == "8-K"
                    and "2.02" in rec["items"]
                    and "2013" <= d[:4] <= "2026"
                    and d[5:7] <= "03"
                ):
                    url = (
                        "https://www.sec.gov/Archives/edgar/data/"
                        + str(int(c))
                        + "/"
                        + rec["accessionNumber"].replace("-", "")
                        + "/"
                        + rec["primaryDocument"]
                    )
                    yield (
                        sym,
                        int(d[:4]) - 1,
                        d,
                        rec["acceptanceDateTime"],
                        rec["reportDate"],
                        url,
                    )


if __name__ == "__main__":
    for row in releases():
        print(*row, flush=True)
