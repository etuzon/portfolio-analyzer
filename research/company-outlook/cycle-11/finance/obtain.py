"""Collect original SEC documents on demand. Read existing local evidence first."""

import csv
import gzip
import hashlib
import os
import re
import time
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = HERE.parents[1] / "cycle-10"
R = HERE.parents[3] / ".runtime"
CACHE = R / "f011-cycle11-finance"
INBOX = R / "f011-cycle10-recruit"
ORIG = R / "f011-cycle10-finance"


def rows(p):
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def source(acc):
    for d in (ORIG, CACHE):
        if (d / (acc + ".gz")).exists():
            return d / (acc + ".gz")
    return CACHE / (acc + ".gz")


def verify(path, url):
    utc, actual, h = (
        path.with_suffix(".txt" if path.parent.name == "html" else ".receipt")
        .read_text()
        .split()
    )
    raw = gzip.decompress(path.read_bytes())
    assert actual == url and hashlib.sha256(raw).hexdigest() == h, url
    return raw, utc, h


def flagged():
    return [
        r
        for r in rows(P / "recruit/comparatives.csv")
        if r["sales_check"] != "equal" or r["income_check"] != "equal"
    ]


def collect(full=False):
    import httpx

    CACHE.mkdir(exist_ok=True)
    with httpx.Client(
        headers={
            "User-Agent": os.environ.get(
                "SEC_USER_AGENT", "Accounts Manager financial research"
            )
        },
        timeout=35,
    ) as c:
        for r in (
            sorted(
                actual(),
                key=lambda a: (
                    a["income_check"] == "equal",
                    a["sales_check"] == "equal",
                ),
            )
            if full
            else flagged()
        ):
            if not r["original"]:
                continue
            acc = r["original"]
            url = r["original_link"]
            assert re.fullmatch(r"\d{10}-\d{2}-\d{6}", acc)
            assert url.startswith(
                f"https://www.sec.gov/Archives/edgar/data/{int(r['cik'])}/{acc.replace('-', '')}/"
            )
            assert re.fullmatch("[a-zA-Z0-9._-]+", url.split("/")[-1])
            f = source(acc)
            if not f.exists():
                time.sleep(1.2)
                try:
                    x = c.get(url)
                except httpx.HTTPError:
                    print(acc, "no response")
                    continue
                if x.status_code != 200 or b"<html" not in x.content.lower():
                    print(acc, x.status_code)
                    continue
                stamp = datetime.now(UTC).isoformat()
                with f.open("xb") as h:
                    h.write(gzip.compress(x.content, mtime=0))
                with f.with_suffix(".receipt").open("x") as h:
                    print(stamp, url, hashlib.sha256(x.content).hexdigest(), file=h)
            _, utc, _ = verify(f, url)
            print(acc, utc)


def actual():
    import json

    for r in rows(P / "recruit/comparatives.csv"):
        k = r["cik"]
        raw, _, _ = verify(
            INBOX / f"CIK{k}.json.gz", f"https://data.sec.gov/submissions/CIK{k}.json"
        )
        obj = json.loads(raw)
        assert int(obj["cik"]) == int(k)
        b = obj["filings"]["recent"]
        periods = [
            (b["acceptanceDateTime"][i], i)
            for i, v in enumerate(b["filingDate"])
            if r["period_end"] < v <= "2026-12-13"
            and b["form"][i] == "10-Q"
            and b["reportDate"][i] == r["period_end"]
        ]
        if periods:
            accepted, i = min(periods)
            acc = b["accessionNumber"][i]
            yield dict(
                r,
                original=acc,
                original_link=f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{acc.replace('-', '')}/{b['primaryDocument'][i]}",
                filed=b["filingDate"][i],
                accepted=accepted,
            )


if __name__ == "__main__":
    import sys

    collect("--all" in sys.argv)
