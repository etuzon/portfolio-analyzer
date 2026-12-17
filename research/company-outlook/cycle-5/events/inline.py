"""Check Company Facts against the original SEC inline reports, including scale and duration."""

from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

from sources import ROOT, TAGS, raw, read, save


def facts(doc, cik):
    # EDGAR can insert browser scripts with non-XML attributes. Keep all inline facts.
    root = ET.fromstring(re.sub(rb"<(script|noscript)\b.*?</\1>", b"", doc, flags=re.I | re.S))
    usd = {
        unit.get("id")
        for unit in root.findall(".//{*}unit")
        if len(unit) == 1 and unit.findtext("{*}measure") == "iso4217:USD"
    }
    assert usd
    periods = {}
    for context in root.findall(".//{*}context"):
        if context.find(".//{*}segment") is not None or context.find(".//{*}scenario") is not None:
            continue
        start = context.findtext(".//{*}startDate")
        if start:
            assert int(context.findtext(".//{*}identifier")) == int(cik)
            periods[context.get("id")] = (start, context.findtext(".//{*}endDate"))
    values = defaultdict(set)
    for f in root.findall(".//{*}nonFraction"):
        context = f.get("contextRef")
        if context not in periods or f.get("unitRef") not in usd:
            continue
        name = f.get("name").removeprefix("us-gaap:")
        if name not in TAGS or f.get("name") != "us-gaap:" + name:
            continue
        number = "".join(f.itertext()).strip().replace(",", "")
        assert not f.get("sign") and f.get("format").lower() in ("ixt:numdotdecimal", "ixt:num-dot-decimal")
        scale = int(f.get("scale", 0))
        amount = Decimal(number) * 10**scale
        assert int(amount) == amount
        values[name, *periods[context]].add((int(amount), scale, context))
    return values


def audit(cache):
    groups = defaultdict(list)
    for r in read(ROOT / "inputs/facts.csv"):
        groups[r["accn"]].append(r)
    checked = []
    for row in read(ROOT / "inputs/periodic.csv"):
        accession = row["accession"]
        doc, _ = raw(cache, accession, row["cover"])
        evidence = facts(doc, row["cik"])
        for r in groups.pop(accession):
            assert row["filed"] == r["filed"] and r["end"] == row["event"] and r["cik"] == row["cik"]
            values = evidence[r["tag"], r["start"], r["end"]]
            assert {item[0] for item in values} == {int(r["val"])}, (accession, r, values)
            amount, scale, context = min(values)
            checked.append(dict(**r, context=context, scale=scale, original_usd=amount))
    assert not groups
    return checked


if __name__ == "__main__":
    verified = audit(Path(sys.argv[1]))
    path = ROOT / "inputs/inline.csv"
    if sys.argv[2:] == ["--collect"] and not path.exists() and not (ROOT / "predictions.sha256").exists():
        save(path, verified)
    assert [{k: str(v) for k, v in r.items()} for r in verified] == read(path)
    print("Original sales facts verified", len(verified))
