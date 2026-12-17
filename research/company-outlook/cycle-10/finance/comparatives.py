"""Check same-quarter comparative sales versus 2025 originals for v6 panels."""

import sys
from collections import Counter, defaultdict

from checks import HERE, records, save
from open_docs import documents
from statements import SALES, document, getfacts, unique


def record():
    sources = []
    entries = []
    for d in documents(2025, False):
        raw, metadata = document(d)
        sources.append(metadata)
        for a in getfacts(raw, d):
            if a["start"][:4] == "2025" and a["tag"] in (*SALES, "NetIncomeLoss", "ProfitLoss"):
                entries.append(a)
    save("prior-sources.csv", sources)
    save("prior-facts.csv", entries)


def compare():
    index = {(r["cik"], r["end"]): r for r in records(HERE / "prior-sources.csv")}
    current = records(HERE / "open-sources.csv")
    amounts = records(HERE / "open-amounts.csv")
    totals = defaultdict(dict)
    for acc, start, end, tag, value in unique(records(HERE / "prior-facts.csv")):
        totals[acc, start, end][tag] = value
    for r in current:
        if r["panel"] == "extension":
            continue
        date = "2025" + r["end"][4:]
        filing = index.get((r["cik"], date))
        acc = filing["accession"] if filing else ""
        for row in amounts:
            if row["accession"] != r["accession"]:
                continue
            start = "2025" + row["start"][4:]
            data = totals[acc, start, date]
            sales = {v for t, v in data.items() if t in SALES}
            common = sorted(set(row["tags"].split()) & set(data))

            def state(value, expected):
                if not expected or value is None:
                    return "missing"
                return "same" if int(expected) == value else "changed"

            old = next(iter(sales)) if len(sales) == 1 else None
            revenue = state(old, row["prior_usd"])
            if revenue == "same" and not common:
                revenue = "tag_change"
            parent = data.get("NetIncomeLoss")
            yield {
                "panel": r["panel"],
                "name": r["name"],
                "cik": r["cik"],
                "start": start,
                "end": date,
                "original": acc,
                "comparison": r["accession"],
                "tags": " ".join(common),
                "sales_check": revenue,
                "first_sales": old,
                "prior_sales": row["prior_usd"],
                "net_check": state(parent, row["prior_net"]),
                "first_net": parent,
                "prior_net": row["prior_net"],
            }


if __name__ == "__main__":
    if "--sources" in sys.argv:
        record()
    result = list(compare())
    save("comparatives.csv", result)
    print(Counter(r["sales_check"] for r in result), Counter(r["net_check"] for r in result))
