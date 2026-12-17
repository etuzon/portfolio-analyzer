"""Inspect original SEC statements for frozen calls, error explanations and parent basis."""

import re
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal
from statistics import median
from xml.etree import ElementTree

from archives import CACHE, NEW, RECRUIT, members, rows, verified
from financial import equal, label


def inspect(job):
    doc, fields = job
    k = doc["cik"]
    acc = doc["accession"]
    path = CACHE / "f011-cycle10-finance" / (acc + ".gz")
    if not path.exists():
        path = RECRUIT / "html" / (k + "-q" + str(int(doc["end"][5:7]) // 3) + ".gz")
    raw = verified(path, doc["sha256"])
    assert doc["url"].startswith(f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{acc.replace('-', '')}/")
    if not fields:
        return 0
    root = ElementTree.fromstring(
        re.sub(rb"<(?:no)?script\b.*?</(?:no)?script>", b"", raw, flags=re.DOTALL | re.IGNORECASE)
    )
    spans = {}
    for node in root.iterfind(".//{*}context"):
        if node.find(".//{*}segment") is not None or node.find(".//{*}scenario") is not None:
            continue
        if int(node.findtext(".//{*}identifier")) != int(k):
            continue
        spans[node.get("id")] = (
            node.findtext(".//{*}startDate") or "",
            node.findtext(".//{*}endDate") or node.findtext(".//{*}instant"),
        )
    dollars = {
        u.get("id")
        for u in root.iterfind(".//{*}unit")
        if u.findtext("{*}measure") == "iso4217:USD" and len(u) == 1
    }
    keys = {(x["context"], "us-gaap:" + x["tag"]) for x in fields}
    values = defaultdict(set)
    for item in root.iterfind(".//{*}nonFraction"):
        key = item.get("contextRef"), item.get("name")
        if key not in keys or item.get("unitRef") not in dollars:
            continue
        bits = "".join(item.itertext()).strip().replace(",", "")
        if not bits:
            continue
        if (item.get("format") or "").split(":")[-1] in ("zerodash", "fixed-zero"):
            bits = "0"
        signed = Decimal((item.get("sign") or "") + bits)
        values[key].add(signed * Decimal(10) ** int(item.get("scale", 0)))
    for x in fields:
        assert spans[x["context"]] == (x["start"], x["end"])
        assert Decimal(x["usd"]) in values[x["context"], "us-gaap:" + x["tag"]], (k, acc, x["tag"])
    return len(fields)


def examine():
    jobs = []
    for section in ["open", "prior", "errors", "screen-errors"]:
        evidence = defaultdict(list)
        for r in rows("finance/" + section + "-facts.csv"):
            evidence[r["accession"]].append(r)
        for item in rows("finance/" + section + "-sources.csv"):
            jobs.append((item, evidence.pop(item["accession"], [])))
        assert not evidence
    with ProcessPoolExecutor(4) as workers:
        count = sum(workers.map(inspect, jobs, chunksize=8))
    print("SEC originals", len(jobs), "signed, currency-scaled inline facts", count, flush=True)
    forward = rows("finance/open-amounts.csv")
    for s in NEW:
        view = {(r["cik"], r["start"], r["end"]): r for r in forward}
        for call in rows(s + ".csv"):
            for q, start, end in [
                ("2", "2026-04-01", "2026-06-30"),
                ("3", "2026-07-01", "2026-09-30"),
                ("n", "2026-01-01", "2026-09-30"),
            ]:
                issued = [view[k, start, end] for k in members(call)]
                growth = [100 * (int(r["sales_usd"]) / int(r["prior_usd"]) - 1) for r in issued]
                margins = [100 * int(r["NetIncomeLoss"]) / int(r["sales_usd"]) for r in issued]
                equal(call, "input_g" + q, growth[0] - median(growth[1:]))
                equal(call, "input_m" + q, margins[0] - median(margins[1:]))
    andersen = view["0002065708", "2026-07-01", "2026-09-30"]
    assert (
        int(andersen["ProfitLoss"]) - int(andersen["NetIncomeLossAttributableToNoncontrollingInterest"])
        == int(andersen["NetIncomeLoss"])
        == -8981000
    )
    final = {r["cik"]: r for r in rows("final-grades.csv") if r["sample"] == "final" and r["year"] == "2025"}
    for prefix in ["errors", "screen-errors"]:
        amounts = {(r["cik"], r["start"]): r for r in rows("finance/" + prefix + "-amounts.csv")}
        n = 0
        for check in rows("finance/" + prefix + "-check.csv"):
            call = final[check["cik"]]
            assert call["peers"] == check["peers"] and call["accel"] != call["actual"]
            start = {"first": "2026-01-01", "second": "2025-04-01", "third": "2025-07-01"}[check["period"]]
            group = [amounts[k, start] for k in members(call)]
            g = [100 * (int(x["sales_usd"]) / int(x["prior_usd"]) - 1) for x in group]
            m = [100 * int(x["NetIncomeLoss"]) / int(x["sales_usd"]) for x in group]
            gx, mx = g[0] - median(g[1:]), m[0] - median(m[1:])
            equal(check, "growth_gap", gx)
            equal(check, "margin_gap", mx)
            equal(check, "signal", label(gx, mx))
            if check["period"] == "third":
                gx += (gx - float(call["input_g2"])) / 2
                equal(call, "accel", label(gx, mx))
                n += 1
            if check["period"] == "first":
                equal(call, "actual", label(gx, mx))
        print(prefix, n, "complete historical error groups")


if __name__ == "__main__":
    examine()
