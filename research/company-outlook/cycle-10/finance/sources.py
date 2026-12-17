"""Verify or initially record a fixed list of original SEC financial statements."""

import gzip
import os
import re
import time
from datetime import UTC, datetime
from hashlib import sha256
from urllib.parse import urlsplit

from checks import RUNTIME

LOCAL = RUNTIME / "f011-cycle10-finance"


def collect(rows):
    import httpx

    agent = os.environ.get("SEC_USER_AGENT", "Accounts Manager public financial research")
    LOCAL.mkdir(exist_ok=True)
    with httpx.Client(headers={"User-Agent": agent}, timeout=45) as client:
        for r in rows:
            acc = r["accession"]
            url = urlsplit(r["url"])
            assert re.fullmatch(r"\d{10}-\d{2}-\d{6}", acc)
            assert url.scheme == "https" and url.netloc == "www.sec.gov" and not (url.query or url.fragment)
            assert url.path.startswith(f"/Archives/edgar/data/{int(r['cik'])}/{acc.replace('-', '')}/")
            f = LOCAL / f"{acc}.gz"
            receipt = LOCAL / f"{acc}.receipt"
            if not f.exists():
                time.sleep(1.1)
                response = client.get(r["url"])
                if response.status_code != 200 or b"<html" not in response.content.lower():
                    print(acc, response.status_code, "unavailable")
                    continue
                data = response.content
                stamp = datetime.now(UTC).isoformat()
                with f.open("xb") as out:
                    out.write(gzip.compress(data, mtime=0))
                with receipt.open("x") as out:
                    print(stamp, r["url"], sha256(data).hexdigest(), file=out)
            stamp, uri, checksum = receipt.read_text().split()
            assert uri == r["url"] and checksum == sha256(gzip.decompress(f.read_bytes())).hexdigest()
            print(acc, "ok", stamp)


def index(cik):
    import httpx

    assert re.fullmatch(r"\d{10}", cik)
    name = f"CIK{cik}.json"
    uri = "https://data.sec.gov/submissions/" + name
    path = LOCAL / (name + ".gz")
    if not path.exists():
        time.sleep(1.1)
        x = httpx.get(
            uri,
            headers={
                "User-Agent": os.environ.get("SEC_USER_AGENT", "Accounts Manager public financial research")
            },
            timeout=40,
        )
        x.raise_for_status()
        assert int(x.json()["cik"]) == int(cik)
        with path.open("xb") as h:
            h.write(gzip.compress(x.content, mtime=0))
        with path.with_suffix(".receipt").open("x") as h:
            print(datetime.now(UTC).isoformat(), uri, sha256(x.content).hexdigest(), file=h)
