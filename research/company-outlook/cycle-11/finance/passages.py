"""Review passage boundaries independently. Results are reliability diagnostics only."""

import gzip
import hashlib
import html
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from extracts import HERE, INBOX, rows, save
from obtain import R

H = HERE.parent
begin = r"\bitem 1 (?:description of (?:our )?)?business\b"
end = r"\bitem 1 ?a risk factors\b|\bitem 1 ?b unresolved|\bitem 2 properties\b"
crossref = r"\bitem (?:6 selected financial|7 management s discussion|7 ?a quantitative|8 financial statements|9 ?a controls and procedures|15 exhibits)\b"


def scan(r):
    path = (
        INBOX / "html" / (r["cik"] + "-annual.gz")
        if r["status"] == "archived"
        else R / "f011-cycle11/annual" / (r["acc"] + ".gz")
    )
    summary = {
        "year": r["year"],
        "cik": r["cik"],
        "accession": r["acc"],
        "url": r["url"],
        "eligible_sections": 0,
        "picked": None,
        "other_item": None,
        "other_context": None,
        "opening": None,
        "tokens": 0,
    }
    if not r["sha256"]:
        return summary
    raw = gzip.decompress(path.read_bytes())
    assert hashlib.sha256(raw).hexdigest() == r["sha256"]
    text = re.sub(
        r"<(?:ix:header|script|style)\b[^>]*>.*?</(?:ix:header|script|style)>",
        " ",
        raw.decode("utf8", "replace").lower(),
        flags=re.DOTALL,
    )
    text = " ".join(html.unescape(re.sub("<[^>]*>", " ", text)).split())
    text = re.sub("[^a-z0-9]+", " ", text)
    stops = list(re.finditer(end, text))
    sections = []
    for pos in re.finditer(begin, text):
        marker = next((z.start() for z in stops if z.start() >= pos.end()), None)
        if marker and marker - pos.end() > 1300:
            sections.append(text[pos.end() : marker])
    if sections:
        chosen = max(sections, key=len)
        summary["eligible_sections"] = len(sections)
        body = chosen[:160000]
        count = len(re.findall(r"\b[a-z]{4,25}\b", body))
        if count < 200:
            return summary
        outside = re.search(crossref, body)
        summary.update(
            picked=sections.index(chosen) + 1,
            other_item=outside.group() if outside else None,
            other_context=body[max(0, outside.start() - 60) : outside.end() + 50]
            if outside
            else None,
            opening=" ".join(body.split()[:16]),
            tokens=count,
        )
    return summary


if __name__ == "__main__":
    known = {r["accession"]: r for r in rows(H / "passages.csv")}
    docs = [d for f in ["documents", "extra"] for d in rows(H / (f + ".csv"))]
    with ProcessPoolExecutor(4) as workers:
        all_rows = list(workers.map(scan, docs, chunksize=8))
    for t in all_rows:
        r = known.pop(t["accession"])
        assert (t["opening"] or "") == r["excerpt"] and int(r["tokens"]) == t["tokens"]
    assert not known
    print(
        Counter(
            "empty" if not r["tokens"] else "later" if r["picked"] > 1 else "first"
            for r in all_rows
        )
    )
    save("passage-checks.csv", all_rows)
