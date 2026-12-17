"""Tie the example's annual cash and capital figures to individual statement cells."""

import csv
import re
import sys
from decimal import Decimal as D
from xml.etree import ElementTree as ET

from archive import HERE, PREV, documents, output, read

FILING = "https://www.sec.gov/Archives/edgar/data/1123360/000112336026000008/gpn-20251231.htm"
CELLS = {
    "sales": ("56", "RevenueFromContractWithCustomerExcludingAssessedTax"),
    "operating": ("300", "NetCashProvidedByUsedInOperatingActivities"),
    "investment": ("306", "PaymentsToAcquireProductiveAssets"),
    "discontinued": ("798", "CapitalExpenditureDiscontinuedOperations"),
    "lease": ("1072", "FinanceLeaseLiability"),
    "carrying": (
        "1181",
        "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities",
    ),
    "current": ("1183", "LongTermDebtAndCapitalLeaseObligationsCurrent"),
    "noncurrent": ("1185", "LongTermDebtAndCapitalLeaseObligations"),
    "principal": ("1203", "LongTermDebt"),
}


def extract():
    doc = documents.content(FILING)
    root = ET.fromstring(
        re.sub(
            rb"<(script|noscript)\b.*?</\1>", b"", doc, flags=re.IGNORECASE | re.DOTALL
        )
    )
    index = {f.get("id"): f for f in root.findall(".//{*}nonFraction")}
    usd = {
        u.get("id")
        for u in root.findall(".//{*}unit")
        if len(u) == 1 and u.findtext("{*}measure") == "iso4217:USD"
    }
    contexts = {c.get("id"): c for c in root.findall(".//{*}context")}
    with documents.INDEX.open() as fh:
        ((t, h),) = [(t, h) for _, t, u, h in csv.reader(fh) if u == FILING]
    for purpose, (number, tag) in CELLS.items():
        node = index["f-" + number]
        assert node.get("name") == "us-gaap:" + tag and node.get("unitRef") in usd
        assert node.get("scale") == "3" and not node.get("sign")
        context = contexts[node.get("contextRef")]
        assert int(context.findtext(".//{*}identifier")) == 1123360
        if purpose in ("sales", "operating", "investment", "discontinued"):
            assert context.findtext(".//{*}startDate") == "2025-01-01"
            assert context.findtext(".//{*}endDate") == "2025-12-31"
        else:
            assert context.findtext(".//{*}instant") == "2025-12-31"
        yield {
            "item": purpose,
            "tag": tag,
            "node": node.get("id"),
            "context": node.get("contextRef"),
            "usd": 1000 * int("".join(node.itertext()).replace(",", "")),
            "end": "2025-12-31",
            "filed": "2026-02-20",
            "url": FILING,
            "retrieved_utc": t,
            "sha256": h,
        }


def check():
    original = next(
        r for r in read(PREV / "finance/debt.csv") if r["cik"] == "0001123360"
    )
    values = {r["item"]: D(r["usd"]) / 1000000 for r in read(HERE / "annual.csv")}
    assert values["operating"] - values["investment"] == D(original["fcf"])
    assert all(
        values[k] == D(original[k]) for k in ("operating", "sales", "investment")
    )
    assert values["carrying"] == values["current"] + values["noncurrent"]
    assert values["principal"] == D(original["baseline"])
    assert values["principal"] - values["carrying"] == D("88.897")
    assert values["investment"] - values["discontinued"] == D("452.476")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if sys.argv[1:] == ["--sources"]:
        output("annual", extract())
    check()
    print("Verified annual cash, capital spending and debt definitions")
