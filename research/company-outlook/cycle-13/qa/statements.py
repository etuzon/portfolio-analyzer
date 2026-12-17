"""Independent XML scan for the domestic statement ledger and the international peer screen."""

from audit import *
from concurrent.futures import ProcessPoolExecutor
from xml.etree import ElementTree as ET
import re

MAT = "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths"
INT = "InterestExpenseNonoperating"
O, I, F, WITH, FX, WITHOUT, MORE, CONT, DISC = list(rows("finance/cash.csv")[0])[1:10]
financial = {O, I, F, WITH, FX, WITHOUT, MORE, CONT, DISC, MAT, INT}
measures = ["cfo", "capex", "financing", "current_ltd", "noncurrent_ltd"]
labels = {
    "us-gaap": [
        O,
        "PaymentsToAcquirePropertyPlantAndEquipment",
        F,
        "LongTermDebtCurrent",
        "LongTermDebtNoncurrent",
    ],
    "ifrs-full": [
        "CashFlowsFromUsedInOperatingActivities",
        "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",
        "CashFlowsFromUsedInFinancingActivities",
        "CurrentPortionOfNoncurrentBorrowings",
        "NoncurrentBorrowings",
    ],
}
docs = {r["cik"]: r for r in rows("../cycle-12/forward/documents.csv")}
sources = {r["cik"]: r for r in rows("finance/sources.csv")}
peer = {r["cik"]: r for r in rows("peers/screen.csv")}
ledger = defaultdict(list)
for r in rows("finance/ledger.csv"):
    ledger[r["cik"]].append(r)
anchor = defaultdict(list)
for r in rows("peers/anchors.csv"):
    anchor[r["cik"]].append(r)


def get(c):
    e = sources.get(c, peer.get(c))
    if c in docs:
        same(docs[c], url=e["url"], sha256=e["sha256"])
        return archive(docs[c]["path"], e["sha256"])
    candidates = [
        runtime / f"f011-cycle{n}-finance" / (e["accession"] + ".gz")
        for n in ("10", "11")
    ]
    candidates.extend(
        [
            runtime / "f011-cycle10-recruit/html" / (c + "-q3.gz"),
            runtime / "f011-cycle11-forward/statements" / (c + ".gz"),
        ]
    )
    return archive(next(p for p in candidates if p.exists()), e["sha256"])


def decode(c):
    return ET.fromstring(
        re.sub(rb"<(?:no)?script\b.*?</(?:no)?script>", b"", get(c), flags=re.I | re.S)
    )


def text(root):
    for tag in root.iterfind(".//{http://www.xbrl.org/2013/inlineXBRL}header"):
        tag.clear()
    return " ".join(
        " ".join(root.find("{*}body").itertext()).replace("\u200b", "").split()
    )


def document(c):
    doc = decode(c)
    p = peer.get(c, {})
    taxonomy = p.get("taxonomy", "us-gaap")
    unit = p.get("currency", "USD")
    start = p.get("start", "2026-01-01")
    end = p.get("end", "2026-09-30")
    money = {
        x.get("id")
        for x in doc.findall(".//{*}unit")
        if len(x) == 1 and x.findtext("{*}measure") == "iso4217:" + unit
    }
    scope = {}
    for x in doc.findall(".//{*}context"):
        if (
            (x.findtext(".//{*}identifier") or "").zfill(10) != c
            or x.findall(".//{*}segment")
            or x.findall(".//{*}scenario")
        ):
            continue
        t = x.find("{*}period")
        if t.findtext("{*}instant") == end:
            scope[x.get("id")] = "instant"
        if t.findtext("{*}startDate") == start and t.findtext("{*}endDate") == end:
            scope[x.get("id")] = "flow"
    reports = defaultdict(set)
    found = []
    for f in doc.iterfind(".//{*}nonFraction"):
        tax, k = f.get("name").split(":", 1)
        key = f.get("contextRef")
        if tax != taxonomy or k not in financial.union(labels[tax]):
            continue
        period = "instant" if k in [MAT, *labels[tax][-2:]] else "flow"
        if scope.get(key) != period or f.get("unitRef") not in money:
            continue
        if f.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in ["true", "1"]:
            continue
        val = "".join("".join(f.itertext()).split()).replace(",", "")
        fmt = f.get("format", "").split(":")[-1].replace("-", "")
        if fmt in ("fixedzero", "zerodash", "numdash") and val in "‒-—–−‐―":
            val = "0"
        number = prec = None
        if fmt in (
            "",
            "fixedzero",
            "zerodash",
            "numdash",
            "numdotdecimal",
        ) and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", val):
            number = Decimal(val).scaleb(int(f.get("scale", 0))) * (
                -1 if f.get("sign") == "-" else 1
            )
            prec = 99 if f.get("decimals") == "INF" else int(f.get("decimals", 0))
        reports[k].add(number)
        if c in sources and k in financial:
            found.append((k, number, prec, key, f.get("id", "")))
    assert Counter(found) == Counter(
        (
            r["tag"],
            Decimal(r["usd"]) if r["usd"] else None,
            int(r["precision"]) if r["precision"] else None,
            r["ref"],
            r["fact"],
        )
        for r in ledger[c]
    ), c
    if p:
        for field, tag in zip(measures, labels[taxonomy]):
            nums = reports[tag]
            if p[field]:
                assert nums == {Decimal(p[field])}, (c, tag, nums, p[field])
            elif p[field + "_status"] == "conflict":
                assert len(nums) > 1
            else:
                assert len(nums) == 0 or None in nums, (
                    c,
                    tag,
                    nums,
                    p[field + "_status"],
                )
    if anchor[c]:
        body = text(doc)
        for r in anchor[c]:
            i = int(r["start"])
            assert (
                p["url"] == r["url"]
                and digest(body[i : i + int(r["length"])].encode()) == r["span_sha256"]
            ), c
    return len(found), len(anchor[c])


if __name__ == "__main__":
    ids = sorted(set(sources) | set(peer))
    with ProcessPoolExecutor(5) as pool:
        pairs = list(pool.map(document, ids, chunksize=3))
    print(
        "Original XML documents",
        len(ids),
        "finance ledger rows and peer anchors",
        tuple(map(sum, zip(*pairs))),
    )
