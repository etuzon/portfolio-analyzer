"""Observable overlap in disclosure topics. These are noisy screens, never weights in a forecast."""

import gzip
import html
import re
from concurrent.futures import ProcessPoolExecutor

from checkpoint12 import D, read, sha, write
from legacy12 import BASE
from originals12 import R

TOPICS = {
    "customers": {
        "provider": r"hospitals?|physicians?|healthcare providers?",
        "consumer": r"retail consumers?|end consumers?|retail customers?|households?",
        "government": r"government (?:agenc|customers?|contracts?)|public sector",
        "business": r"enterprise customers?|corporate clients?|business customers?|small businesses",
        "manufacturer": r"original equipment manufacturers?|automotive customers?|industrial customers?",
        "retailer": r"grocery stores?|supermarkets?|retailers?",
        "energy": r"producers? of (?:natural gas|oil)|oil (?:and|&) gas producers?|utilities",
        "wholesale": r"distributors?|wholesalers?",
    },
    "geo": {
        "US": r"United States|domestic (?:revenues?|sales)|U\.S\. (?:operations|customers|market)",
        "Europe": r"European (?:market|operations|customers|union)|Europe|EMEA",
        "Asia": r"Asia Pacific|Asia.Pacific|China|Japan",
        "Americas": r"South America|Latin America|Canada|Mexico",
        "MiddleEast": r"Middle East|Israel|Saudi Arabia",
    },
    "links": {
        "control": r"controlled company|controlling shareholder|ultimate parent|majority.owned by",
        "sub": r"wholly.owned subsidiar|consolidated subsidiaries",
        "related": r"related.party transactions?",
        "depend": r"single.source supplier|sole.source supplier|customer concentration",
        "currency": r"exchange.rate risk|foreign currency risk",
        "rate": r"variable.rate (?:debt|borrowings)|floating.rate debt",
        "commodity": r"commodity price (?:risk|volatility)",
    },
}


def measure(job):
    k, url, digest, path = job
    raw = gzip.decompress(path.read_bytes())
    assert sha(raw) == digest
    s = raw.decode("utf-8", "replace")
    s = re.sub(
        r"<(?:ix:header|script|style)\b[^>]*>.*?</(?:ix:header|script|style)>",
        " ",
        s,
        flags=re.S | re.I,
    )
    s = " ".join(html.unescape(re.sub("<[^>]+>", " ", s)).split()).lower()
    return dict(
        cik=k,
        url=url,
        sha256=digest,
        **{
            field: " ".join(
                key for key, v in terms.items() if re.search(r"\b(?:" + v + r")\b", s, re.I)
            )
            for field, terms in TOPICS.items()
        },
    )


def run():
    jobs = {}
    for r in read(D / "legacy.csv"):
        jobs[r["cik"]] = (r["url"], r["sha256"], BASE / (r["acc"] + ".gz"))
    for r in read(D / "finance/statements.csv"):
        if r["end"] != "2026-09-30":
            continue
        k = r["cik"]
        path = R / "f011-cycle10-recruit/html" / (k + "-q3.gz")
        if not path.exists():
            path = R / "f011-cycle11-forward/statements" / (k + ".gz")
        jobs[k] = (r["url"], r["sha256"], path)
    kept = {r["cik"] for r in read(D / "forward/members.csv")}
    for r in read(D / "forward/documents.csv"):
        if r["cik"] in kept:
            jobs[r["cik"]] = (r["url"], r["sha256"], R / r["path"])
    assert len(jobs) == 784, len(jobs)
    with ProcessPoolExecutor(5) as pool:
        rows = list(pool.map(measure, [(k, *v) for k, v in sorted(jobs.items())], chunksize=4))
    write(D / "exposures.csv", rows)


if __name__ == "__main__":
    run()
