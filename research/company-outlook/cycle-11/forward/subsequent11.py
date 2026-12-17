"""Post-screen flag only. Preserve all screened issuers and forecasts."""

import gzip
import os
import re
import sys
import time
from datetime import UTC, datetime
from hashlib import sha256

import httpx

from checkpoint11 import CUT, DATA, HERE, read, save
from entries11 import history, link
from originals11 import text
from selection11 import EXT, filings


def scan(collect):
    folder = DATA / "agreements"
    folder.mkdir(exist_ok=True)
    members = read(DATA / "tentative.csv" if collect else HERE / "members.csv")
    subs = {r["cik"]: r for r in read(EXT / "submissions.csv")}
    observations = []
    for m in members:
        k = m["cik"]
        data, _ = filings(k, subs.get(k))
        for form in history(data, "2026-01-01", CUT):
            if (
                form["form"].removesuffix("/A") != "8-K"
                or "1.01" not in form["items"].split(",")
                or form["filingDate"] <= m["q3_filed"]
            ):
                continue
            url = link(k, form)
            acc = form["accessionNumber"]
            path = folder / (acc + ".gz")
            stamp = path.with_suffix(".txt")
            if collect and not path.exists():
                assert datetime.now(UTC).date().isoformat() == CUT
                assert not (HERE / "registration.sha256").exists()
                time.sleep(1.25)
                r = httpx.get(
                    url,
                    headers={
                        "User-Agent": os.getenv(
                            "SEC_USER_AGENT", "Accounts Manager public financial research"
                        )
                    },
                    timeout=35,
                )
                r.raise_for_status()
                with path.open("xb") as f:
                    f.write(gzip.compress(r.content, mtime=0))
                with stamp.open("x") as f:
                    f.write(f"{datetime.now(UTC).isoformat()} {url} {sha256(r.content).hexdigest()}\n")
            raw = gzip.decompress(path.read_bytes())
            date, source, digest = stamp.read_text().split()
            assert source == url and date[:10] == CUT and sha256(raw).hexdigest() == digest
            doc = text(raw)
            match = re.search(
                r"(?:merger|acquire|acquisition|disposition|transaction agreement)", doc, re.IGNORECASE
            )
            observations.append(
                {
                    "cik": k,
                    "name": m["name"],
                    "target": m["target"],
                    "accession": acc,
                    "filed": form["filingDate"],
                    "items": form["items"],
                    "url": url,
                    "retrieved_utc": date,
                    "sha256": digest,
                    "keyword": match.group() if match else "",
                }
            )
            if match:
                print(k, m["name"], doc[match.start() - 100 : match.end() + 160], flush=True)
    if not collect:
        save(HERE / "agreements.csv", observations)
    print(len(observations), "supplementary disclosures")


if __name__ == "__main__":
    assert sys.argv[1:] in ([], ["--collect"])
    scan(bool(sys.argv[1:]))
