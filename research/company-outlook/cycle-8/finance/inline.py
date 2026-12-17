"""Reconstruct whole-issuer Q3 facts from the filed iXBRL. No application state."""

import re
import sys
from collections import defaultdict
from decimal import Decimal as D
from xml.etree import ElementTree as ET

from archive import HERE, documents, forecasts, inventory, output, read, verify

SALES = {
    "Revenues",
    "SalesRevenueNet",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
}
PROFITS = {
    "ProfitLoss",
    "NetIncomeLoss",
    "NetIncomeLossAttributableToNoncontrollingInterest",
}
CONSOLIDATED = "IncomeLossFromContinuingOperationsIncludingPortionAttributableToNoncontrollingInterest"
OPERATIONS = {
    "IncomeLossFromContinuingOperations",
    CONSOLIDATED,
    "IncomeLossFromContinuingOperationsAttributableToNoncontrollingEntity",
    "IncomeLossFromDiscontinuedOperationsNetOfTax",
    "IncomeLossFromDiscontinuedOperationsNetOfTaxAttributableToReportingEntity",
    "DiscontinuedOperationIncomeLossFromDiscontinuedOperationDuringPhaseOutPeriodNetOfTax",
}
OMIT = "{http://www.w3.org/2001/XMLSchema-instance}nil"


def extract(doc, r, history=False):
    root = ET.fromstring(
        re.sub(
            rb"<(script|noscript)\b.*?</\1>", b"", doc, flags=re.IGNORECASE | re.DOTALL
        )
    )
    usd = {
        u.get("id")
        for u in root.findall(".//{*}unit")
        if len(u) == 1 and u.findtext("{*}measure") == "iso4217:USD"
    }
    assert usd
    spans = {}
    for c in root.findall(".//{*}context"):
        if c.find(".//{*}segment") is not None or c.find(".//{*}scenario") is not None:
            continue
        start, end = [c.findtext(".//{*}" + k + "Date") for k in ("start", "end")]
        months = {"-07-01": "-09-30"}
        if history:
            months["-01-01"] = "-03-31"
        if (
            start
            and start >= ("2024-01-01" if history else "2025-07-01")
            and start[4:] in months
            and end == start[:4] + months[start[4:]]
        ):
            assert int(c.findtext(".//{*}identifier")) == int(r["cik"])
            spans[c.get("id")] = (start, end)
    for f in root.findall(".//{*}nonFraction"):
        ctx = f.get("contextRef")
        if (
            ctx not in spans
            or f.get("unitRef") not in usd
            or f.get(OMIT) in ("true", "1")
        ):
            continue
        tag = f.get("name").removeprefix("us-gaap:")
        if tag not in SALES | PROFITS | OPERATIONS or f.get("name") != "us-gaap:" + tag:
            continue
        value = "".join(f.itertext()).strip().replace(",", "")
        fmt = (f.get("format") or "").lower().split(":")[-1]
        if fmt in ("zerodash", "fixed-zero"):
            value = "0"
        else:
            assert fmt in ("numdotdecimal", "num-dot-decimal", ""), (fmt, r["cik"])
        assert f.get("sign", "") in ("", "-")
        signed = D(f.get("sign", "") + value)
        scale = int(f.get("scale", 0))
        units = signed * 10**scale
        assert units == int(units)
        yield {
            "cik": r["cik"],
            "accession": r["accession"],
            "start": spans[ctx][0],
            "end": spans[ctx][1],
            "tag": tag,
            "context": ctx,
            "reported_signed": signed,
            "decimals": f.get("decimals"),
            "scale": scale,
            "usd": int(units),
        }


def original():
    for r in inventory():
        doc = documents.content(r["url"])
        facts = list(extract(doc, r))
        assert facts, r
        yield from facts


def review():
    facts = defaultdict(list)
    for row in read(HERE / "inline.csv"):
        facts[row["accession"], row["start"][:4], row["tag"]].append(
            (int(row["usd"]), int(row["decimals"]))
        )
    data = defaultdict(lambda: defaultdict(set))
    for (acc, year, tag), entries in facts.items():
        # Original financial statements can use thousands and the commentary
        # rounded millions for the same context. Require all values to agree
        # within the declared precision and a single most precise fact.
        precision = max(d for _, d in entries)
        (exact,) = {v for v, d in entries if d == precision}
        for x, places in entries:
            assert abs(x - exact) * 2 <= D(10) ** (-places), (
                acc,
                tag,
                x,
                exact,
                places,
            )
        data[acc, year][tag].add(exact)
    source = {(i["cik"], i["year"]): i for i in read(HERE / "sources.csv")}
    for cik, ref in sorted(forecasts().items()):
        acc = ref["accession"]
        earlier = source[cik, "2025"]["accession"]
        now, past, first = data[acc, "2026"], data[acc, "2025"], data[earlier, "2025"]
        for y, span in [("2026", now), ("2025", past)]:
            check = {
                (t, v)
                for t, s, e, v in ref["facts"]
                if (s, e) == (y + "-07-01", y + "-09-30")
                and t in SALES | {"NetIncomeLoss"}
            }
            reported = {(t, v) for t in SALES | {"NetIncomeLoss"} for v in span[t]}
            assert reported == check, (cik, y, reported, check)

        def revenues(q):
            return sorted({v for tag in SALES for v in q[tag]})

        def amount(tag, now=now):
            assert len(now[tag]) <= 1
            return next(iter(now[tag]), None)

        (curr,), (prior,) = revenues(now), revenues(past)
        net, consolidated, nci = map(
            amount,
            (
                "NetIncomeLoss",
                "ProfitLoss",
                "NetIncomeLossAttributableToNoncontrollingInterest",
            ),
        )
        diff = (consolidated - net) if consolidated is not None else None
        if nci is not None and diff is not None:
            assert nci == diff, (cik, nci, diff)
        first_sales = revenues(first)
        owner = amount("IncomeLossFromContinuingOperations")
        continuing = amount(CONSOLIDATED)
        share = amount(
            "IncomeLossFromContinuingOperationsAttributableToNoncontrollingEntity"
        )
        if share is not None and continuing is not None:
            assert owner in (None, continuing - share)
            owner = continuing - share
        yield {
            "cik": cik,
            "name": source[cik, "2026"]["issuer"],
            "filing": acc,
            "earlier": earlier,
            "sales_usd": curr,
            "prior_usd": prior,
            "original_prior_usd": " ".join(map(str, first_sales)),
            "changed_sales": int(first_sales != [prior]),
            "NetIncomeLoss": net,
            "ProfitLoss": consolidated,
            "nci_tag": nci,
            "delta": diff,
            "continuing_parent": owner,
            "continuing_group": continuing,
            "growth_pct": 100 * (curr - prior) / prior,
            "margin_pct": 100 * net / curr,
            "delta_margin_pp": 100 * diff / curr if diff is not None else None,
        }


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if sys.argv[1:] == ["--sources"]:
        verify(False)
        output("inline", original())
    output("amounts", review())
    print("Checked Q3 amounts for every prospective target and peer")
