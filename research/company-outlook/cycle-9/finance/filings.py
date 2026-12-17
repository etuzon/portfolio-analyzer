"""Recheck 3 known historical Q1 reversals and Q2 from SEC inline statements.

Default offline review. --sources also obtains the same SEC reports. Writes only
missing study tables, never updates inputs, saved tables or prior observations.
"""
import csv
import gzip
import hashlib
import json
import os
import re
import sys
import time
from datetime import UTC, datetime
from decimal import Decimal as D
from pathlib import Path
from statistics import median
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGETS = {(2021, "0001396009"), (2023, "0000915913"), (2025, "0000837465")}
SALES = ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet")
INCOME = "NetIncomeLoss"
MONTHS = {"-09-30": "-07-01", "-03-31": "-01-01", "-06-30": "-04-01"}


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def verify(path, records):
    if path.exists():
        old = read(path)
        assert len(old) == len(records)
        for r, prev in zip(records, old):
            for k, v in r.items():
                if k != "retrieved_utc":
                    assert str(v) == prev[k], (k, v, prev[k])
    else:
        with path.open("x") as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)


def filings(q2=False):
    study = "cycle-7" if q2 else "cycle-8"
    rows = [r for r in read(ROOT / study / "final-grades.csv") if (int(r["year"]), r["cik"]) in TARGETS]
    assert len(rows) == 3
    reports = {}
    for r in rows:
        columns = ("next_filings",) if q2 else ("interim_accessions", "q1_accessions")
        for column in columns:
            for cik, accession in zip([r["cik"], *r["peers"].split()], r[column].split(), strict=True):
                reports[accession] = cik
    docs = []
    paths = ("cycle-7/final-next.jsonl.gz",) if q2 else ("cycle-7/inputs.jsonl.gz", "cycle-8/final-first.jsonl.gz")
    for path in paths:
        with gzip.open(ROOT / path) as f:
            for r in map(json.loads, f):
                if r.get("accession") in reports:
                    assert reports[r["accession"]] == r["cik"]
                    docs.append(r)
    assert len(docs) == len({r["accession"] for r in docs}) == len(reports) == (11 if q2 else 22)
    if q2:
        return rows, docs
    docs.append(dict(cik="0000837465", accession="0000837465-25-000049", filed="2025-05-12",
                     report_date="2025-03-31", document="modg-20250331.htm"))
    return rows, docs


def extract(doc, row):
    root = ET.fromstring(re.sub(rb"<(script|noscript)\b.*?</\1>", b"", doc, flags=re.I | re.S))
    end = row["report_date"]
    start = end[:4] + MONTHS[end[4:]]
    prev = (str(int(start[:4]) - 1) + start[4:], str(int(end[:4]) - 1) + end[4:])
    periods = {(start, end), prev}
    contexts = {}
    for c in root.findall(".//{*}context"):
        if c.find(".//{*}segment") is not None or c.find(".//{*}scenario") is not None:
            continue
        pair = tuple(c.findtext(".//{*}" + k + "Date") for k in ["start", "end"])
        if pair in periods:
            assert int(c.findtext(".//{*}identifier")) == int(row["cik"])
            contexts[c.get("id")] = pair
    units = {u.get("id") for u in root.findall(".//{*}unit")
             if len(u) == 1 and u.findtext("{*}measure") == "iso4217:USD"}
    facts = {}
    for fact in root.findall(".//{*}nonFraction"):
        if fact.get("unitRef") not in units or fact.get("contextRef") not in contexts:
            continue
        if fact.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in ("true", "1"):
            continue
        tag = fact.get("name")
        if tag not in {"us-gaap:" + tag for tag in (*SALES, INCOME)}:
            continue
        start_date, end_date = contexts[fact.get("contextRef")]
        kind = "net" if tag == "us-gaap:" + INCOME else "sales"
        if end_date != end and kind == "net":
            continue
        signed = D(fact.get("sign","") + "".join(fact.itertext()).strip().replace(",", ""))
        usd = signed.scaleb(int(fact.get("scale", "0")))
        assert usd.is_finite() and usd == int(usd)
        key = ("prior" if end_date != end else kind)
        facts.setdefault(key, []).append((int(fact.get("decimals")), int(usd), tag[8:]))
    result = {}
    for key in ["prior", "sales", "net"]:
        precision, value, tag = max(facts[key])
        assert all(abs(v - value) * 2 <= D(10) ** -d for d, v, _ in facts[key])
        result.update({key + "_usd": value, key + "_tag": tag})
    return result


def collect(docs):
    import httpx
    headers = {"User-Agent": os.environ.get("SEC_USER_AGENT", "Accounts Manager public financial research")}
    with httpx.Client(headers=headers, timeout=45) as client:
        for r in docs:
            url = ("https://www.sec.gov/Archives/edgar/data/" + str(int(r["cik"])) + "/"
                   + r["accession"].replace("-", "") + "/" + r["document"])
            time.sleep(.6)
            response = client.get(url)
            response.raise_for_status()
            raw = response.content
            stamp = datetime.now(UTC).isoformat()
            amounts = extract(raw, r)
            yield dict(cik=r["cik"], accession=r["accession"], filed=r["filed"], quarter_end=r["report_date"],
                       **amounts, url=url, retrieved_utc=stamp, sha256=hashlib.sha256(raw).hexdigest())


def measures(docs, source):
    data = {}
    records = read(source)
    assert len(records) == len(docs)
    for r, f in zip(docs, records, strict=True):
        key = r["accession"]
        assert (f["cik"], f["accession"], f["filed"], f["quarter_end"]) == (
            r["cik"], key, r["filed"], r["report_date"])
        sales, prior, net = (D(f[k + "_usd"]) for k in ("sales", "prior", "net"))
        assert min(sales, prior) > 0 and key not in data
        if "facts" in r:
            for field, value in (("sales", sales), ("prior", prior), ("net", net)):
                end = r["report_date"]
                if field == "prior":
                    end = str(int(end[:4]) - 1) + end[4:]
                start = end[:4] + MONTHS[end[4:]]
                assert {D(v) for t, s, e, v in r["facts"] if (s,e,t) == (start,end,f[field + "_tag"])} == {value}
        data[key] = (sales, prior, net)
    return data


def tariff_context(amounts):
    # USD millions before tax. All three in the original Callaway comparison.
    # Sources: Callaway Note 12, Acushnet Note 15 and Escalade Note L.
    notes = [
        ("Callaway", "0000837465-26-000022", D("10.8")),
        ("Acushnet", "0001672013-26-000158", D("44.5") + D(".6") + D("1.5")),
        ("Escalade", "0001437749-26-024943", D("9.9") + D(".3")),
    ]
    for name, accession, gross in notes:
        sales, _, net = amounts[accession]
        yield dict(name=name, accession=accession, sales_usd=sales, net_usd=net,
                   tariff_benefit_pretax_m=gross, pct_of_sales=100 * gross * 1_000_000 / sales,
                   reported_margin_pct=100 * net / sales)


def direction(g, m):
    epsilon = D("1e-10")
    if g > 1 + epsilon and m > D(".5") + epsilon:
        return "positive"
    if g < -1 - epsilon and m < D("-.5") - epsilon:
        return "negative"
    return "neutral"


def ratios(values):
    rates = [((s - p) * 100 / p, 100 * n / s) for s,p,n in values]
    g, m = rates[0]
    gp, mp = map(median, zip(*rates[1:]))
    return dict(growth_pct=g, margin_pct=m, peers_growth_pct=gp, peers_margin_pct=mp,
                growth_pp=g - gp, margin_pp=m - mp, direction=direction(g - gp, m - mp))


def inspect(cases, amounts, q2=False):
    for r in cases:
        labels = (("next", "next_filings"),) if q2 else (("third", "interim_accessions"), ("actual", "q1_accessions"))
        for label, col in labels:
            values = [amounts[k] for k in r[col].split()]
            reported = ratios(values)
            assert reported["direction"] == r[label]
            for name in ("growth","margin"):
                assert abs(D(r[label + "_" + name]) - reported[name + "_pp"]) < D("1e-8")
            if not q2:
                assert {r["third"],r["actual"]} == {"positive","negative"}
            base = dict(cik=r["cik"], name=r["name"], origin=r["as_of"], peers=r["peers"], observed=label)
            yield dict(**base, basis="reported", **reported)
            if label != "actual":
                continue
            sales, prior, net = values[0]
            if r["cik"] == "0001396009":
                # Unaudited US Concrete pro forma comparative in Note 16, Q1 2022.
                yield dict(**base, basis="pro_forma_prior", **ratios([(sales, D(1345500000), net), *values[1:]]))
            if r["cik"] == "0000837465":
                orig = amounts["0000837465-25-000049"][0]
                assert orig == D(1092300000)
                # Deliberately mismatched basis to demonstrate why the original comparative cannot substitute.
                yield dict(**base, basis="incompatible_original_prior", **ratios([(sales, orig, net), *values[1:]]))
                # Q1 2026 Note 3 gives USD 18.2m of net income from discontinued activities.
                yield dict(**base, basis="continuing_income", **ratios([(sales, prior, net - D(18200000)), *values[1:]]))
            if r["cik"] == "0000915913":
                assert sales - prior == D(-1219516000)
                # MD&A, Energy Storage, Q1 2024.
                print("Energy Storage share of net sales decline, %", 100 * D(1943682000 - 800898000) / (prior-sales))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    for q2, prefix in ((False, ""), (True, "q2-")):
        cases, docs = filings(q2)
        source = HERE / (prefix + "statements.csv")
        if sys.argv[1:] == ["--sources"]:
            verify(source, list(collect(docs)))
        amounts = measures(docs, source)
        verify(HERE / (prefix + "cases.csv"), list(inspect(cases, amounts, q2)))
        if q2:
            verify(HERE / "tariffs.csv", list(tariff_context(amounts)))
    print("34 historical 10-Q extracts, three known Q1 reversals and their Q2 outcomes verified.")
