"""Post-lock retrieval from EDGAR for changed decisions and ownership counterexamples."""

import gzip
import json
import os
import re
from datetime import UTC, datetime
from hashlib import sha256
from time import sleep

from extracts import save
from obtain import CACHE, HERE, rows, verify

B = HERE.parent / "blind"
WAVES = (2018, 2021, 2024)
EXTRA = {
    2018: {"0001207179", "0001415916"},
    2021: {"0001533232", "0001791863"},
    2024: set(),
}


def sample():
    for y in WAVES:
        records = rows(B / f"grades-{y}.csv")
        keys = set()
        for r in records:
            if r["actual"] and r["normalized"] != r["persistence"]:
                keys.update([r["cik"], *r["peers"].split()])
        for grp in ("base", "outcome"):
            docs = json.loads(gzip.decompress((B / f"{grp}-{y}.json.gz").read_bytes()))
            if grp == "base":
                docs = {d["k"]: d for d in docs}
            for k in sorted(keys | (EXTRA[y] if grp == "base" else set())):
                yield docs[k]


def quarterly():
    study = HERE.parent / "quarter"
    for y in [2011, 2019, 2026]:
        outcome = json.loads(
            gzip.decompress((study / f"outcome-{y}.json.gz").read_bytes())
        )
        base = {
            r["k"]: r
            for r in json.loads(
                gzip.decompress((study / f"base-{y}.json.gz").read_bytes())
            )
        }
        keys = set()
        for r in outcome["rows"]:
            if r["actual"] and r["normalized"] != r["persistence"]:
                keys.update([r["cik"], *r["peers"].split()])
        for source in [base, outcome["data"]]:
            for k in sorted(keys):
                yield dict(**source[k], form="10-Q")


def fetch(client, url, filename):
    f = CACHE / (filename + ".gz")
    if not f.exists():
        assert url.startswith(
            (
                "https://data.sec.gov/submissions/CIK",
                "https://www.sec.gov/Archives/edgar/data/",
            )
        )
        for _ in range(3):
            sleep(0.98)
            try:
                x = client.get(url)
            except httpx.HTTPError:
                if _ == 2:
                    raise
                sleep(2)
                continue
            if x.status_code == 200 and (
                x.content[:1] == b"{" or b"<html" in x.content.lower()
            ):
                break
            print(filename, x.status_code)
            sleep(2)
        x.raise_for_status()
        f.write_bytes(gzip.compress(x.content, mtime=0))
        f.with_suffix(".receipt").write_text(
            f"{datetime.now(UTC).isoformat()} {url} {sha256(x.content).hexdigest()}\n"
        )
    return verify(f, url)


def audit(client=None, quarter=False):
    originals = []
    for a in quarterly() if quarter else sample():
        k, acc = a["k"], a["acc"]
        assert re.fullmatch(r"\d{10}", k) and re.fullmatch(r"\d{10}-\d{2}-\d{6}", acc)
        url = "https://data.sec.gov/submissions/CIK" + k + ".json"
        records, t, d = fetch(client, url, "CIK" + k)
        data = json.loads(records)
        assert int(data["cik"]) == int(k)
        s = data["filings"]["recent"]
        if acc not in s["accessionNumber"]:
            for old in data["filings"]["files"]:
                name = old["name"]
                assert re.fullmatch(r"CIK\d{10}-submissions-\d+.json", name)
                if (
                    not old["filingFrom"].replace("-", "")
                    <= a["filed"]
                    <= old["filingTo"].replace("-", "")
                ):
                    continue
                url = "https://data.sec.gov/submissions/" + name
                records, t, d = fetch(client, url, name)
                s = json.loads(records)
                if acc in s["accessionNumber"]:
                    break
        i = s["accessionNumber"].index(acc)
        doc = s["primaryDocument"][i]
        assert re.fullmatch(r"[A-Za-z0-9_.-]+", doc)
        assert a["form"] == s["form"][i] and a["filed"] == s["filingDate"][i].replace(
            "-", ""
        )
        link = f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{acc.replace('-', '')}/{doc}"
        raw, stamp, h = fetch(client, link, acc)
        print(k, acc, doc, len(raw))
        originals.append(
            {
                "cik": k,
                "year": a["y"],
                "form": a["form"],
                "accession": acc,
                "url": link,
                "filed": s["filingDate"][i],
                "accepted": s["acceptanceDateTime"][i],
                "retrieved": stamp,
                "sha256": h,
                "index_url": url,
                "index_utc": t,
                "index_sha256": d,
                "unit": a["unit"],
                "sales": a["sales"],
                "prior": a["prior"],
                "owner": a["ni"],
                "group": a["group"],
            }
        )
    save("quarter-sources.csv" if quarter else "foreign-sources.csv", originals)


if __name__ == "__main__":
    import sys

    if "--collect" in sys.argv:
        import httpx

        with httpx.Client(
            timeout=45,
            headers={
                "User-Agent": os.environ.get(
                    "SEC_USER_AGENT", "Accounts Manager public financial research"
                )
            },
        ) as client:
            audit(client, "--quarter" in sys.argv)
    else:
        audit(None, "--quarter" in sys.argv)
