"""Accounting scope tests from reported amounts, archived SEC filings and prior extracts."""

import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from statistics import median
from xml.etree import ElementTree as ET

from oracle import HERE, SEVEN, check, combine, ids, inputs, position, rows, series

# The previous QA readers are located by the oracle import above.
# isort: split
from evidence7 import INCLUDED, Q_TAGS

CACHE = HERE.parents[2] / ".runtime/f012-finance"


def gaps(group):
    rates = [(100 * (sales / old - 1), 100 * net / sales) for sales, old, net in group]
    return tuple(float(a[0] - median(a[1:])) for a in zip(*rates))


def scope():
    sources = series(inputs(SEVEN / "inputs.jsonl.gz"))
    pending = {r["cik"]: r for p in ("original", "screened") for r in rows("q1-" + p)}
    raw = {r["cik"]: r for r in rows("finance/amounts")}
    assert set(raw) == {k for r in pending.values() for k in ids(r)}
    checks = rows("finance/scope")
    assert len(checks) == len(pending) * 4
    for k, r in raw.items():
        latest = sources[2026, k]
        assert latest["accession"] == r["filing"]
        for y, tags, field in (
            (2026, INCLUDED, "sales_usd"),
            (2025, INCLUDED, "prior_usd"),
            (2026, {"NetIncomeLoss"}, "NetIncomeLoss"),
        ):
            assert {
                v
                for t, s, e, v in latest["facts"]
                if t in tags and s == f"{y}-07-01" and e == f"{y}-09-30"
            } == {int(r[field])}
        assert int(r["changed_sales"]) == (r["original_prior_usd"] != r["prior_usd"])
        if r["nci_tag"] and r["ProfitLoss"]:
            assert int(r["ProfitLoss"]) - int(r["nci_tag"]) == int(r["NetIncomeLoss"])
    for r in checks:
        baseline = pending[r["cik"]]
        assert baseline["panel"] == r["panel"] and baseline["peers"] == r["peers"]
        variant = r["variant"]
        amounts, changed = [], []
        for k in ids(r):
            item = raw[k]
            prior, income = item["prior_usd"], item["NetIncomeLoss"]
            if variant == "prior_original":
                prior = item["original_prior_usd"]
            if variant in ("continuing_parent", "ProfitLoss") and item[variant]:
                income = item[variant]
            if (prior, income) != (item["prior_usd"], item["NetIncomeLoss"]):
                changed.append(k)
            amounts.append((Q(item["sales_usd"]), Q(prior), Q(income)))
        g, m = gaps(amounts)
        expected = combine(float(baseline["annual_points"]), g, m)
        check(r, dict(expected, growth_gap=g, margin_gap=m, third=position(g, m)))
        assert changed == r["changed"].split()
        assert int(r["quarter_switched"]) == (position(g, m) != baseline["third"])
        assert int(r["both_switched"]) == (expected["both"] != baseline["both"])
    gpn = raw["0001123360"]
    assert int(gpn["NetIncomeLoss"]) - int(gpn["continuing_parent"]) == 201804000
    print(len(raw), "Q3 reporting companies,", len(checks), "scope checks")


def illustrations():
    calls = series(rows("final-grades"))
    data = {}
    for r in rows("finance/examples"):
        trio = tuple(Q(r[k]) for k in ("reported_usd", "prior_usd", "net_usd"))
        a, b, n = trio
        check(r, {"growth": 100 * (a / b - 1), "margin": 100 * n / a})
        data[r["cik"], r["end"]] = trio
    assert len(data) == 21
    results = rows("finance/example-tests")
    for r in results:
        saved = calls[2025, r["cik"]]
        assert saved["peers"] == r["peers"]
        g, m = gaps([data[k, "2025-09-30"] for k in ids(r)])
        check(r, combine(float(saved["annual_points"]), g, m))
        observed = []
        for k in ids(r):
            s, old, n = data[k, "2026-03-31"]
            if r["variant"] == "old":
                old = data[k, "2025-03-31"][0]
            if r["variant"] == "continuing" and k == "0000837465":
                (n,) = {
                    Q(x["usd"])
                    for x in rows("finance/example-sources")
                    if x["cik"] == k
                    and x["end"] == "2026-03-31"
                    and x["tag"] == "IncomeLossFromContinuingOperations"
                }
            observed.append((s, old, n))
        g, m = gaps(observed)
        check(r, {"q1_growth": g, "q1_margin": m, "q1_label": position(g, m)})
        if r["variant"] == "recorded":
            assert r["q1_label"] == saved["actual"]
    print(len(results), "illustrative variants across", len(data), "filings")


def derivations():
    historical = [r for p in ("early", "final") for r in rows(p + "-grades")]
    current = {(int(r["year"]) + 1, r["cik"]): r for r in historical}
    q1 = {
        (r["fiscal_year"], r["cik"]): r
        for p in ("early", "final")
        for r in inputs(HERE / (p + "-first.jsonl.gz"))
    }
    prior = set()
    for path in HERE.parent.glob("cycle-[2-7]/**/*.jsonl.gz"):
        with gzip.open(path) as source:
            for r in map(json.loads, source):
                for t, a, b, x in r.get("facts", ()):
                    if a and t in Q_TAGS and (int(a[:4]), r["cik"]) in q1:
                        prior.add((r["cik"], t, a, b, r["accession"], Q(str(x))))
    flags = defaultdict(set)
    evidence = rows("finance/derived")
    from datetime import date, timedelta

    for r in evidence:
        year, k, t = int(r["year"]), r["cik"], r["tag"]
        evidence_ = q1[year, k]
        legs = list(map(Q, r["signed_usd"].split()))
        edges = list(map(date.fromisoformat, r["boundaries"].split()))
        assert edges[0] == date(year, 1, 1) and edges[-1] == date(year, 4, 1)
        assert len(legs) >= 2 and sum(legs) == Q(r["value"])
        for acc, a, b, amount in zip(
            r["old_accessions"].split(), edges[:-1], edges[1:], legs, strict=True
        ):
            if b < a:
                a, b, amount = b, a, -amount
            end = (b - timedelta(days=1)).isoformat()
            assert (k, t, a.isoformat(), end, acc, amount) in prior
        own = {
            Q(str(v))
            for name, a, b, v in evidence_["facts"]
            if t == name and (a, b) == (f"{year}-01-01", f"{year}-03-31")
        }
        assert own == set(map(Q, r["own_value"].split()))
        assert int(r["matches"]) == (own == {sum(legs)})
        flags[year, k].add("path")
        if int(r["matches"]):
            flags[year, k].add("income" if t == "NetIncomeLoss" else "sales")
    groups = series(rows("finance/exposure"))
    assert current.keys() == groups.keys()
    for (y, k), r in groups.items():
        origin = current[y, k]
        assert origin["clear"] == r["clear"] and origin["peers"] == r["peers"]
        items = [flags[y, x] for x in ids(r)]
        assert int(r["graded"]) == bool(origin["actual"])
        assert int(r["any_route"]) == any(items)
        assert int(r["any_match"]) == any(len(v) >= 2 for v in items)
        assert int(r["complete_pair_all"]) == all(len(v) == 3 for v in items)
    selected = [
        r for r in groups.values() if r["phase"] == "final" and r["graded"] == r["clear"] == "1"
    ]
    print(
        len(evidence),
        "subtractions audited.",
        sum(int(r["any_match"]) for r in selected),
        "of",
        len(selected),
        "final groups recover at least one reported amount",
    )


def originals():
    sources = {}
    for name in ("sources", "example-sources", "annual", "transactions"):
        for r in rows("finance/" + name):
            url = r["url"]
            assert url.startswith("https://www.sec.gov/Archives/edgar/data/")
            if "accession" in r:
                assert r["accession"].replace("-", "") == url.split("/")[-2]
            assert sources.setdefault(url, r["sha256"]) == r["sha256"]
    examples = rows("finance/example-sources")
    index = {r["accession"]: r["url"] for r in rows("finance/sources") + examples}
    cells = defaultdict(Counter)
    for item in rows("finance/inline") + examples:
        val = Q(item["reported_signed"]) * Q(10) ** int(item["scale"])
        assert val == Q(item["usd"])
        cells[index[item["accession"]]][
            item["context"], item["tag"], item["start"], item["end"], val
        ] += 1
    annual = {r["node"]: r for r in rows("finance/annual")}
    total = 0
    for url, digest in sources.items():
        path = CACHE / ("_".join(url.split("/")[-2:]) + ".gz")
        blob = gzip.decompress(path.read_bytes())
        assert sha256(blob).hexdigest() == digest
        if url not in cells and not url.endswith("gpn-20251231.htm"):
            assert b"Topgolf" in blob
            continue
        root = ET.fromstring(
            re.sub(rb"<(script|noscript)\b.*?</\1>", b"", blob, flags=re.IGNORECASE | re.DOTALL)
        )
        ctx = {c.get("id"): c for c in root.iter() if c.tag.endswith("}context")}
        usd = {
            c.get("id")
            for c in root.iter()
            if c.tag.endswith("}unit") and len(c) == 1 and c[0].text == "iso4217:USD"
        }
        expected = cells[url]
        observed = Counter()
        for node in root.iter():
            if not node.tag.endswith("}nonFraction") or node.get("unitRef") not in usd:
                continue
            context = node.get("contextRef")
            tag = node.get("name", "").removeprefix("us-gaap:")
            row = ctx[context]
            y0, y1 = [row.findtext(".//{*}" + f + "Date") for f in ("start", "end")]
            annual_node = annual.get(node.get("id")) if url.endswith("gpn-20251231.htm") else None
            if not annual_node and not any(v[:4] == (context, tag, y0, y1) for v in expected):
                continue
            if node.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in ("1", "true"):
                continue
            assert int(row.findtext(".//{*}identifier")) == int(url.split("/")[-3])
            text = "".join(node.itertext()).replace(",", "").strip()
            if node.get("format", "").split(":")[-1].lower() in {"zerodash", "fixed-zero"}:
                text = "0"
            value = Q(node.get("sign", "") + text) * Q(10) ** int(node.get("scale", 0))
            if annual_node:
                assert annual_node["context"] == context and annual_node["tag"] == tag
                assert value == Q(annual_node["usd"])
                annual.pop(node.get("id"))
            else:
                assert row.find(".//{*}segment") is None and row.find(".//{*}scenario") is None
                observed[context, tag, y0, y1, value] += 1
        assert observed == expected
        total += expected.total()
    assert not annual
    print(len(sources), "archived documents verified and", total, "interim cells checked")


if __name__ == "__main__":
    scope()
    illustrations()
    derivations()
    if sys.argv[1:] == ["--archives"]:
        originals()
