"""Check pinned submissions, reports, exhibits and corporate events from EDGAR."""

import csv
import gzip
import json
import os
import time
from datetime import UTC, datetime
from hashlib import sha256
from html.parser import HTMLParser

from opportunity import HERE, save

CACHE = HERE.parents[3] / ".runtime/f011-cycle6-finance"
SEC = "https://www.sec.gov/Archives/edgar/data/"
SUB = "https://data.sec.gov/submissions/"
SOURCE = HERE.parents[1] / "cycle-5"
INDEX = CACHE / "sources.csv"


class Prose(HTMLParser):
    def __init__(self):
        super().__init__()
        self.txt = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "ix:header"}:
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "ix:header"}:
            self.skip -= 1
        if not self.skip and tag in {"tr", "div", "p", "h1", "h2"}:
            self.txt.append("\n")

    def handle_data(self, text):
        if not self.skip:
            self.txt.append(text)

    def lines(self):
        return [
            " ".join(s.split()) for s in " ".join(self.txt).splitlines() if s.strip()
        ]


def content(url, fetch=False):
    assert url.startswith((SEC, SUB))
    key = url.split("/")[-1] if url.startswith(SUB) else "_".join(url.split("/")[-2:])
    filename = CACHE / (key + ".gz")
    if not filename.exists() and fetch:
        import httpx

        CACHE.mkdir(parents=True, exist_ok=True)
        time.sleep(1.1)
        ua = os.environ.get(
            "SEC_USER_AGENT", "Accounts Manager public financial research"
        )
        resp = httpx.get(url, headers={"User-Agent": ua}, timeout=45)
        resp.raise_for_status()
        data = resp.content
        assert (url.startswith(SUB) and data.startswith(b"{")) or b"<html" in data[
            :10000
        ].lower()
        filename.write_bytes(gzip.compress(data, mtime=0))
        with INDEX.open("a") as f:
            csv.writer(f).writerow(
                [key, datetime.now(UTC).isoformat(), url, sha256(data).hexdigest()]
            )
    data = gzip.decompress(filename.read_bytes())
    with INDEX.open() as f:
        assert [row[2:] for row in csv.reader(f) if row[0] == key] == [
            [url, sha256(data).hexdigest()]
        ]
    if url.startswith(SEC) and not (CACHE / (key + ".txt")).exists():
        parser = Prose()
        parser.feed(data.decode("utf-8"))
        (CACHE / (key + ".txt")).write_text("\n".join(parser.lines()))
    return data


def link(cik, accession, fetch=False, form="10-K"):
    info = json.loads(content(f"{SUB}CIK{cik}.json", fetch))
    assert int(info["cik"]) == int(cik)
    filings = info["filings"]["recent"]
    if accession not in filings["accessionNumber"]:
        for part in info["filings"]["files"]:
            filings = json.loads(content(SUB + part["name"], fetch))
            if accession in filings["accessionNumber"]:
                break
    n = filings["accessionNumber"].index(accession)
    assert filings["form"][n] == form
    path = SEC + str(int(cik)) + "/" + accession.replace("-", "") + "/"
    url = path + filings["primaryDocument"][n]
    content(url, fetch)
    return filings["filingDate"][n], filings["reportDate"][n], url


def verify():
    with INDEX.open() as handle:
        listed = [
            dict(zip(("file", "retrieved_utc", "url", "sha256_raw"), row))
            for row in csv.reader(handle)
        ]
    for item in listed:
        content(item["url"])
    save("sources.csv", listed)
    print("Verified", len(listed), "raw files.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions.")
    verify()
