"""Read post-grading illustrations from the original reports of two peer groups."""

import csv
import gzip
import json
import sys
from decimal import Decimal as D

from archive import HERE, PREV, SEC, documents, members, output, read
from inline import SALES, extract
from scope import JOINT, SPREAD, models

BASE = HERE.parent


def records():
    assert (BASE / "final.utc").exists()
    selection = [
        r
        for r in read(BASE / "final-grades.csv")
        if r["year"] == "2025"
        and r["cik"]
        in {
            "0000033488",
            "0000837465",
            "0001672013",
            "0001023024",
            "0001401667",
            "0001802665",
        }
    ]
    ids = {k for r in selection for k in members(r)}
    docs = []
    for f in [PREV / "inputs.jsonl.gz", BASE / "final-first.jsonl.gz"]:
        with gzip.open(f) as fh:
            docs.extend(
                r for r in map(json.loads, fh) if r["year"] == 2025 and r["cik"] in ids
            )
    assert len(ids) == 7 and len(docs) == 14
    for k in sorted(ids):
        l = json.loads(gzip.decompress((SEC / f"CIK{k}.json.gz").read_bytes()))[
            "filings"
        ]["recent"]
        d, i = min(
            (d, i)
            for i, d in enumerate(l["filingDate"])
            if l["form"][i] == "10-Q" and "2025-03-31" < d <= "2025-06-30"
        )
        docs.append(
            {
                "cik": k,
                "year": 2024,
                "fiscal_year": 2025,
                "accession": l["accessionNumber"][i],
                "filed": d,
                "report_date": l["reportDate"][i],
                "document": l["primaryDocument"][i],
            }
        )
    return selection, docs


def originals(fetch):
    _, docs = records()
    for r in docs:
        url = (
            documents.SEC
            + str(int(r["cik"]))
            + "/"
            + r["accession"].replace("-", "")
            + "/"
            + r["document"]
        )
        doc = documents.content(url, fetch)
        with documents.INDEX.open() as fh:
            receipts = [(t, h) for _, t, u, h in csv.reader(fh) if u == url]
        ((t, digest),) = receipts
        for row in extract(doc, r, history=True):
            if row["end"][-5:] != r["report_date"][-5:]:
                continue
            yield dict(**row, filed=r["filed"], url=url, retrieved_utc=t, sha256=digest)


def transactions(fetch=False):
    refs = [
        ("2025-11-18", "0001193125-25-286175", "d55238d8k.htm"),
        ("2026-01-07", "0000837465-26-000003", "modg-20260101.htm"),
    ]
    recent = json.loads(gzip.decompress((SEC / "CIK0000837465.json.gz").read_bytes()))[
        "filings"
    ]["recent"]
    for d, acc, doc in refs:
        i = recent["accessionNumber"].index(acc)
        assert [recent[k][i] for k in ("filingDate", "form", "primaryDocument")] == [
            d,
            "8-K",
            doc,
        ]
        url = documents.SEC + "837465/" + acc.replace("-", "") + "/" + doc
        raw = documents.content(url, fetch)
        assert b"Topgolf" in raw and b"60%" in raw
        with documents.INDEX.open() as fh:
            ((t, h),) = [(t, h) for _, t, u, h in csv.reader(fh) if u == url]
        yield {
            "filed": d,
            "accession": acc,
            "url": url,
            "retrieved_utc": t,
            "sha256": h,
        }


def read_examples():
    rows, docs = records()
    inline = read(HERE / "example-sources.csv")
    inputs, tests = {}, []
    for r in docs:
        k, end = r["cik"], r["report_date"]
        prev = str(int(end[:4]) - 1) + end[4:]
        facts = [x for x in inline if x["accession"] == r["accession"]]

        def amount(tags, period, facts=facts, r=r):
            amounts = [
                (int(x["decimals"]), D(x["usd"]))
                for x in facts
                if x["tag"] in tags and x["end"] == period
            ]
            exact = max(amounts)[1]
            assert all(abs(exact - v) * 2 <= D(10) ** (-d) for d, v in amounts)
            if "facts" in r:
                assert {
                    v
                    for t, s, e, v in r["facts"]
                    if t in tags
                    and e == period
                    and s[5:] in (("07-01",) if e[5:] == "09-30" else ("01-01",))
                } == {exact}
            return exact

        a, b, n = (
            amount(SALES, end),
            amount(SALES, prev),
            amount({"NetIncomeLoss"}, end),
        )
        inputs[k, end] = {
            "cik": k,
            "end": end,
            "reported_usd": a,
            "prior_usd": b,
            "net_usd": n,
            "growth": 100 * (a - b) / b,
            "margin": 100 * n / a,
            "url": facts[0]["url"],
        }
    for r in rows:
        group = members(r)

        def gap(end, field, extra="", group=group):
            data = []
            for k in group:
                x = inputs[k, end]
                v = x[field]
                if extra == "old" and field == "growth":
                    v = 100 * (
                        x["reported_usd"] / inputs[k, "2025-03-31"]["reported_usd"] - 1
                    )
                if extra == "continuing" and field == "margin" and k == "0000837465":
                    n = {
                        D(f["usd"])
                        for f in inline
                        if f["cik"] == k
                        and f["end"] == end
                        and f["tag"] == "IncomeLossFromContinuingOperations"
                    }
                    assert n == {D(74900000)}
                    v = 100 * n.pop() / x["reported_usd"]
                data.append({"value": v})
            return SPREAD(data)["value"]

        q = {
            k: gap("2025-09-30", field)
            for k, field in [("sales", "growth"), ("margin", "margin")]
        }
        base = models(D(r["annual_points"]), q)
        for key in ("v6", "third", "both", "growth", "margin"):
            assert r[key] == base[key]
        for variant in ("recorded", "old", "continuing"):
            result = {
                k: gap("2026-03-31", field, variant)
                for k, field in [("sales", "growth"), ("margin", "margin")]
            }
            if variant == "recorded":
                assert JOINT(result) == r["actual"]
                for col, key in [("growth", "sales"), ("margin", "margin")]:
                    assert abs(D(r["actual_" + col]) - result[key]) < D("1e-8")
            tests.append(
                dict(
                    cik=r["cik"],
                    name=r["name"],
                    peers=r["peers"],
                    variant=variant,
                    **base,
                    q1_growth=result["sales"],
                    q1_margin=result["margin"],
                    q1_label=JOINT(result),
                )
            )
    output("examples", inputs.values())
    output("example-tests", tests)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if sys.argv[1:] in (["--sources"], ["--fetch"]):
        fetch = "--fetch" in sys.argv
        output("example-sources", originals(fetch))
        output("transactions", transactions(fetch))
    read_examples()
    print("Two illustrative groups checked against 21 original reports")
