"""Map selected prospective members to the exact SEC accessions available at the cutoff."""

import gzip
import json
import sys
from hashlib import sha256

from checks import HERE, STUDY, records
from sources import collect
from statements import INBOX, LOCAL, verify


def selected(extension=True):
    names = ["core", "international"] + (["extension"] if extension else [])
    for name in names:
        folder = STUDY / "recruit" / ("" if name == "core" else name)
        for r in records(folder / "filings.csv"):
            yield name, r


def documents(year, extension=True):
    for panel, firm in selected(extension):
        cik = firm["cik"]
        name = f"CIK{cik}.json"
        path = INBOX / (name + ".gz")
        data = gzip.decompress(path.read_bytes())
        assert sha256(data).hexdigest() == (INBOX / (name + ".receipt")).read_text().split()[2]
        obj = json.loads(data)
        assert int(obj["cik"]) == int(cik)
        sub = obj["filings"]["recent"]
        for q, month, cutoff in [(2, "06-30", "09-30"), (3, "09-30", "12-13")]:
            end = f"{year}-{month}"
            candidates = sorted(
                (filed, sub["accessionNumber"][i], i)
                for i, filed in enumerate(sub["filingDate"])
                if end < filed <= f"{year}-{cutoff}" and sub["form"][i] == "10-Q"
            )
            if not candidates:
                assert year < 2026
                continue
            stamp, acc, i = candidates[0]
            if sub["reportDate"][i] != end and year < 2026:
                continue
            url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/{sub['primaryDocument'][i]}"
            if year == 2026:
                assert firm[f"q{q}"] == acc and firm[f"q{q}_url"] == url and firm[f"q{q}_filed"] == stamp
            yield {
                "panel": panel,
                "cik": cik,
                "name": firm["name"],
                "target": firm["target"],
                "accession": acc,
                "filed": stamp,
                "accepted": sub["acceptanceDateTime"][i],
                "end": end,
                "indexed": sub["reportDate"][i],
                "url": url,
            }


def missing(rows):
    for r in rows:
        if not (LOCAL / (r["accession"] + ".gz")).exists() and not (
            r["end"][:4] == "2026"
            and (INBOX / "html" / (r["cik"] + "-q" + str(int(r["end"][5:7]) // 3) + ".gz")).exists()
        ):
            yield r


if __name__ == "__main__":
    if sys.argv[1:] == ["--collect-second"]:
        collect(missing(r for r in documents(2026) if r["end"] == "2026-06-30"))
    elif sys.argv[1:] == ["--collect-prior"]:
        collect(missing(documents(2025, False)))
    elif sys.argv[1:] == ["--record"]:
        verify(documents(2026), "open")
    else:
        assert not sys.argv[1:]
        sources = records(HERE / "open-sources.csv")
        assert list(documents(2026)) == [
            {k: v for k, v in r.items() if k not in {"retrieved_utc", "sha256"}} for r in sources
        ]
        print(len(sources), "original current 10-Qs")
