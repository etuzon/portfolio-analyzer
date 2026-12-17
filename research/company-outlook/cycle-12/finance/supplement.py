"""Collect only predeclared public supplements when explicitly requested."""

import csv
import gzip
import json
import os
import re
import sys
import time
from datetime import UTC, datetime
from hashlib import sha256
from io import StringIO
from pathlib import Path

D = Path(__file__).resolve().parent
R = D.parents[3] / ".runtime"
C = R / "f011-cycle12-finance"
F = D.parents[1] / "cycle-11/finance"
B = F.parent / "forward"
OBS = "2026-12-13"
EXTRA = {
    2065708: "424B4",
    1811935: "424B4",
    1337634: "424B4",
    1881487: "10-K",
    788965: "10-K",
    1772720: "10-K",
    1962481: "10-K",
    948320: "10-K",
    1816708: "10-K",
    1282224: "10-K",
}


def require(value, msg):
    if not value:
        raise ValueError(msg)


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(name, records):
    records = list(records)
    stream = StringIO(newline="")
    w = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(records)
    raw = stream.getvalue().encode()
    p = D / name
    if p.exists():
        require(p.read_bytes() == raw, f"changed {name}")
    else:
        with p.open("xb") as out:
            out.write(raw)
    print(name, len(records), sha256(raw).hexdigest())


def extras(collect):
    if collect:
        import httpx

        C.mkdir(exist_ok=True)
    for k, form in EXTRA.items():
        cik = f"{k:010d}"
        p = R / "f011-cycle10-recruit" / f"CIK{cik}.json.gz"
        sub = gzip.decompress(p.read_bytes())
        require(
            sha256(sub).hexdigest()
            == p.with_suffix(".receipt").read_text().split()[-1],
            "history",
        )
        history = json.loads(sub)
        require(int(history["cik"]) == k, "identity")
        a = history["filings"]["recent"]
        idx = [
            i
            for i, f in enumerate(a["form"])
            if f == form
            and (
                a["reportDate"][i] == "2025-12-31"
                if form == "10-K"
                else a["filingDate"][i].startswith("2025-")
            )
        ]
        require(len(idx) == 1, cik)
        i = idx[0]
        accession = a["accessionNumber"][i]
        doc = a["primaryDocument"][i]
        require(
            re.fullmatch(r"\d{10}-\d\d-\d{6}", accession)
            and re.fullmatch(r"[\w.-]+", doc),
            "path",
        )
        url = f"https://www.sec.gov/Archives/edgar/data/{k}/{accession.replace('-', '')}/{doc}"
        filed, accepted = a["filingDate"][i], a["acceptanceDateTime"][i]
        require(filed <= OBS and accepted[:10] <= OBS, "outside cutoff")
        body = C / (accession + ".gz")
        receipt = C / (accession + ".receipt")
        if collect and not body.exists():
            time.sleep(4)
            response = httpx.get(
                url,
                headers={
                    "User-Agent": os.environ.get(
                        "SEC_USER_AGENT", "Accounts Manager financial research"
                    )
                },
                timeout=40,
            )
            if response.status_code != 200 or b"<html" not in response.content.lower():
                print(cik, response.status_code, flush=True)
                continue
            with body.open("xb") as out:
                out.write(gzip.compress(response.content, mtime=0))
            with receipt.open("x") as out:
                print(
                    datetime.now(UTC).isoformat(),
                    url,
                    sha256(response.content).hexdigest(),
                    file=out,
                )
        retrieved_utc, u, h = receipt.read_text().split()
        require(
            u == url and sha256(gzip.decompress(body.read_bytes())).hexdigest() == h,
            "body",
        )
        print(cik, form, accession, flush=True)
        yield {
            "cik": cik,
            "form": form,
            "accession": accession,
            "filed": filed,
            "accepted": accepted,
            "url": url,
            "retrieved_utc": retrieved_utc,
            "sha256": h,
        }


if __name__ == "__main__":
    data = list(extras("--collect" in sys.argv))
    require(len(data) == len(EXTRA), "missing supplement")
    write("sources.csv", data)
