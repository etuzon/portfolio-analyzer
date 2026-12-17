"""Reconcile exact standalone and cumulative fields and scan ownership disclosures."""

import re
import sys
from concurrent.futures import ProcessPoolExecutor
from html import unescape

from acquire11 import archived
from checkpoint11 import DATA, HERE, PRIOR, read, save
from entries11 import NCI

sys.path.insert(0, str(PRIOR / "cycle-10/finance"))
from statements import aggregate, getfacts

CONTROL = re.compile(
    r"(?:controlling (?:shareholder|stockholder)|controlled company|our (?:sole|controlling|majority) (?:shareholder|stockholder|member)|wholly[- ]owned subsidiary of|majority[- ]owned subsidiary of|ultimate parent|our parent company|controlled by)",
    re.IGNORECASE,
)
DEAL = re.compile(
    r"(?:reverse acquisition|merger agreement|pending merger|take[- ]private|plan of merger|change in control)",
    re.IGNORECASE,
)
SCOPE = re.compile(
    r"\b(?:REITs?|real estate investment trusts?|reverse merger|deconsolidation|discontinued operations|restatement)\b",
    re.IGNORECASE,
)


def text(raw):
    doc = raw.decode("utf-8", errors="replace")
    doc = re.sub(r"<(ix:header|script|style)\b.*?</\1>", " ", doc, flags=re.IGNORECASE | re.DOTALL)
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", doc)).split())


def compact(s):
    return " ".join(re.findall("[A-Z0-9]+", s.upper()))


def scan(job):
    row, words, group, tentative = job
    k = row["cik"]
    source = {"cik": k, "accession": row["q3"], "end": "2026-09-30"}
    raw, info = archived(k, "statements", row["q3_url"])
    facts = list(getfacts(raw, source))
    values = list(aggregate(facts, [source]))
    assert len(values) == 2
    for v in values:
        prefix = "" if v["start"] == "2026-07-01" else "nine_"
        for old, new in [
            ("sales_usd", "sales"),
            ("prior_usd", "prior_sales"),
            ("NetIncomeLoss", "net_income"),
            ("ProfitLoss", "profit_loss"),
            (NCI, "nci"),
        ]:
            assert v[old] == (float(row[prefix + new]) if row[prefix + new] else None), (
                k,
                prefix,
                old,
                v[old],
                row[prefix + new],
            )
    doc = text(raw)
    if tentative:
        (DATA / "notes" / (k + ".txt")).write_text(doc)
    clean = " " + compact(doc) + " "
    hits = sorted(q for q, w in words.items() if q != k and len(w) >= 7 and f" {w} " in clean)
    return dict(
        **info,
        accession=row["q3"],
        target=row["target"],
        panel=row["panel"],
        facts=len(facts),
        controls=len(CONTROL.findall(doc)),
        deals=len(DEAL.findall(doc)),
        scope=len(SCOPE.findall(doc)),
        within_group=" ".join(m for m in hits if m in group),
        other_names=" ".join(m for m in hits if m not in group),
    ), facts


def inspect(tentative):
    if tentative:
        (DATA / "notes").mkdir(exist_ok=True)
    members = read(DATA / "tentative.csv" if tentative else HERE / "members.csv")
    prior = read(PRIOR / "cycle-9/sec.csv")
    for part in ("", "international/", "extension/"):
        prior += read(PRIOR / f"cycle-10/recruit/{part}filings.csv")
    words = {r["cik"]: " ".join(compact(r["name"]).split()[:2]) for r in prior + members}
    assert len(words) == 380 + len(members)
    jobs = [(r, words, {m["cik"] for m in members if m["target"] == r["target"]}, tentative) for r in members]
    originals, raw = [], []
    with ProcessPoolExecutor(4) as pool:
        for info, facts in pool.map(scan, jobs):
            originals.append(info)
            raw.extend(facts)
    save((DATA if tentative else HERE) / "originals.csv", originals)
    if not tentative:
        save(HERE / "facts.csv", raw)
    print(len(originals), "Q3 originals", len(raw), "inline facts")


if __name__ == "__main__":
    assert sys.argv[1:] in ([], ["--preview"])
    inspect(bool(sys.argv[1:]))
