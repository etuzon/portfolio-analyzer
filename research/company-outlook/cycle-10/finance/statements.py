"""Original 10-Q inline USD reconstructions for selected historical and open groups."""

import gzip
import re
import sys
from collections import defaultdict
from decimal import Decimal as D
from hashlib import sha256
from xml.etree import ElementTree as ET

from checks import HERE, RUNTIME, records, save
from sources import LOCAL

INBOX = RUNTIME / "f011-cycle10-recruit"
SALES = (
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "SalesRevenueNet",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
)
PROFIT = (
    "NetIncomeLoss",
    "ProfitLoss",
    "OperatingIncomeLoss",
    "InterestExpenseNonoperating",
    "InterestExpense",
    "NetCashProvidedByUsedInOperatingActivities",
    "IncomeLossFromContinuingOperations",
    "IncomeLossFromDiscontinuedOperationsNetOfTax",
    "NetIncomeLossAttributableToNoncontrollingInterest",
    "IncomeLossFromContinuingOperationsIncludingPortionAttributableToNoncontrollingInterest",
    "PaymentsToAcquireBusinessesNetOfCashAcquired",
    "PaymentsToAcquireBusinessesGross",
    "BusinessCombinationProFormaRevenueOfCombinedEntities",
    "ProceedsFromDivestitureOfBusinesses",
)
BALANCE = ("AssetsCurrent", "LiabilitiesCurrent")
START = {"03-31": "01-01", "06-30": "04-01", "09-30": "07-01"}


def document(r):
    k = r["cik"]
    path = LOCAL / (r["accession"] + ".gz")
    receipt = path.with_suffix(".receipt")
    if r["end"][:4] == "2026" and not path.exists():
        path = INBOX / "html" / (k + "-q" + str(int(r["end"][5:7]) // 3) + ".gz")
        receipt = path.with_suffix(".txt")
    raw = gzip.decompress(path.read_bytes())
    utc, url, h = receipt.read_text().split()
    assert url == r["url"] and sha256(raw).hexdigest() == h
    return raw, dict(**r, retrieved_utc=utc, sha256=h)


def getfacts(doc, row):
    root = ET.fromstring(re.sub(rb"<(script|noscript)\b.*?</\1>", b"", doc, flags=re.DOTALL | re.IGNORECASE))
    year, month = row["end"].split("-", 1)
    ends = [y + "-" + month for y in (year, str(int(year) - 1))]
    beginnings = ("01-01", START[month])
    dates = {(end[:4] + "-" + b, end) for b in beginnings for end in ends}
    contexts = {}
    for c in root.findall(".//{*}context"):
        if c.find(".//{*}segment") is not None or c.find(".//{*}scenario") is not None:
            continue
        span = tuple(c.findtext(".//{*}" + key + "Date") for key in ("start", "end"))
        instant = c.findtext(".//{*}instant")
        if span in dates or instant == row["end"]:
            assert int(c.findtext(".//{*}identifier")) == int(row["cik"])
            contexts[c.get("id")] = ("", instant) if instant else span
    usd = {
        c.get("id")
        for c in root.findall(".//{*}unit")
        if len(c) == 1 and c.findtext("{*}measure") == "iso4217:USD"
    }
    assert usd and contexts
    for f in root.findall(".//{*}nonFraction"):
        name = f.get("name")
        ctx = f.get("contextRef")
        if not name.startswith("us-gaap:") or ctx not in contexts or f.get("unitRef") not in usd:
            continue
        if f.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in ("1", "true"):
            continue
        tag = name[8:]
        start, end = contexts[ctx]
        if tag not in (SALES + PROFIT if start else BALANCE):
            continue
        scale = int(f.get("scale", "0"))
        fmt = (f.get("format") or "").lower().split(":")[-1]
        text = "".join(f.itertext()).strip().replace(",", "")
        if fmt in ("zerodash", "fixed-zero"):
            text = "0"
        else:
            assert fmt in ("numdotdecimal", "num-dot-decimal", ""), (fmt, row["cik"])
        signed = D(f.get("sign", "") + text)
        value = signed.scaleb(scale)
        assert value.is_finite() and value == int(value)
        yield {
            "cik": row["cik"],
            "accession": row["accession"],
            "start": start,
            "end": end,
            "tag": tag,
            "context": ctx,
            "signed": signed,
            "scale": scale,
            "decimals": f.get("decimals"),
            "usd": int(value),
        }


def unique(rows):
    # Accept repeated rounded values only within stated precision.
    values = defaultdict(list)
    for x in rows:
        values[x["accession"], x["start"], x["end"], x["tag"]].append(
            (0 if x["decimals"] == "INF" else int(x["decimals"]), int(x["usd"]))
        )
    for key, entries in values.items():
        _, exact = max(entries)
        if all(2 * abs(v - exact) <= D(10) ** (-d) for d, v in entries):
            yield (*key, exact)
        else:
            print("Conflicting inline values", key, entries)


def aggregate(records, documents):
    by_period = defaultdict(dict)
    for acc, start, end, tag, v in unique(records):
        by_period[acc, start, end][tag] = v
    for row in documents:
        acc = row["accession"]
        year, m = row["end"].split("-", 1)
        p = str(int(year) - 1)
        for start in sorted({"01-01", START[m]}):
            current = by_period[acc, year + "-" + start, row["end"]]
            prior = by_period[acc, p + "-" + start, p + "-" + m]

            def sales(v):
                entries = {v[t] for t in SALES if t in v}
                return entries.pop() if len(entries) == 1 else None

            now, prev = sales(current), sales(prior)
            tags = sorted(set(current) & set(prior) & set(SALES[:-1]))
            assert now and now > 0 and prev and prev > 0 and tags, (row["cik"], acc, now, prev, tags)
            yield dict(
                cik=row["cik"],
                accession=acc,
                start=year + "-" + start,
                end=row["end"],
                sales_usd=now,
                prior_usd=prev,
                tags=" ".join(tags),
                prior_net=prior.get("NetIncomeLoss"),
                **{t: current.get(t) for t in PROFIT},
                **{t: by_period[acc, "", row["end"]].get(t) for t in BALANCE},
            )


def verify(rows, prefix):
    docs, facts = [], []
    for row in rows:
        raw, meta = document(row)
        docs.append(meta)
        facts.extend(getfacts(raw, row))
    result = list(aggregate(facts, docs))
    save(prefix + "-sources.csv", docs)
    save(prefix + "-facts.csv", facts)
    save(prefix + "-amounts.csv", result)
    print("Original filings", len(docs), "months", len(result), "inline facts", len(facts))
    return result


if __name__ == "__main__":
    sources = records(HERE / "open-sources.csv")
    src = [{k: v for k, v in r.items() if k not in {"retrieved_utc", "sha256"}} for r in sources]
    if "--sources" in sys.argv:
        verify(src, "open")
    else:
        save("open-amounts.csv", aggregate(records(HERE / "open-facts.csv"), sources))
