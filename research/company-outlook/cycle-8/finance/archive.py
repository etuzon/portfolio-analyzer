"""Pin original Q3 documents and submissions metadata from the inherited calendar groups."""

import csv
import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parents[1]
PREV = STUDIES / "cycle-7"
SEC = HERE.parents[3] / ".runtime/f011-cycle7/sec"
CACHE = HERE.parents[3] / ".runtime/f012-finance"
sys.path.append(str(STUDIES / "cycle-6/finance"))
import documents

documents.CACHE = CACHE
documents.INDEX = CACHE / "sources.csv"


def read(f):
    with f.open() as fh:
        return list(csv.DictReader(fh))


def output(name, rows):
    from io import StringIO

    rows = list(rows)
    strings = StringIO()
    writer = csv.DictWriter(strings, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    f = HERE / (name + ".csv")
    if f.exists():
        assert f.read_text() == strings.getvalue(), name
    else:
        f.write_text(strings.getvalue())


def targets():
    return [
        r for p in ("original", "screened") for r in read(PREV / ("q2-" + p + ".csv"))
    ]


def members(r):
    return [r["cik"], *r["peers"].split()]


def forecasts():
    ciks = {k for r in targets() for k in members(r)}
    with gzip.open(PREV / "inputs.jsonl.gz") as fh:
        inputs = {
            r["cik"]: r
            for r in map(json.loads, fh)
            if r["year"] == 2026 and r["cik"] in ciks
        }
    assert set(inputs) == ciks
    for row in targets():
        assert [inputs[k]["accession"] for k in members(row)] == row[
            "interim_accessions"
        ].split()
    return inputs


def inventory():
    manifests = {r["archive"]: r for r in read(PREV / "submissions.csv")}
    for cik, row in sorted(forecasts().items()):
        archive = "CIK" + cik + ".json"
        data = gzip.decompress((SEC / (archive + ".gz")).read_bytes())
        assert sha256(data).hexdigest() == manifests[archive]["sha256"]
        details = json.loads(data)
        assert int(details["cik"]) == int(cik)
        recent = details["filings"]["recent"]
        for year in ("2026", "2025"):
            dates = sorted(
                (d, i)
                for i, d in enumerate(recent["filingDate"])
                if year + "-09-30" < d <= year + "-12-12"
                and recent["form"][i] == "10-Q"
            )
            if not dates and year == "2025":
                continue
            day, n = dates[0]
            acc = recent["accessionNumber"][n]
            doc = recent["primaryDocument"][n]
            if year == "2026":
                assert (acc, day, doc) == (
                    row["accession"],
                    row["filed"],
                    row["document"],
                )
            yield {
                "cik": cik,
                "issuer": details["name"],
                "year": year,
                "accession": acc,
                "filed": day,
                "accepted": recent["acceptanceDateTime"][n],
                "indexed": recent["reportDate"][n],
                "url": documents.SEC
                + str(int(cik))
                + "/"
                + acc.replace("-", "")
                + "/"
                + doc,
            }


def verify(fetch):
    reports = list(inventory())
    for row in reports:
        documents.content(row["url"], fetch)
    with documents.INDEX.open() as fh:
        index = {u: (t, h) for k, t, u, h in csv.reader(fh)}
    for row in reports:
        row["retrieved_utc"], row["sha256"] = index[row["url"]]
    output("sources", reports)
    print("Verified", len(reports), "third-quarter filings")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    verify(sys.argv[1:] == ["--fetch"])
