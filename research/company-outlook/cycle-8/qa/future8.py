"""Synthetic Q1 filings only. Exercise the local reader, mock collection and replay."""

import json
import sys
from contextlib import contextmanager
from copy import deepcopy
from datetime import UTC, date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
WORK = HERE.parents[2] / ".runtime/f012-qa"
sys.path.insert(0, str(HERE))
import follow8 as reader
from model8 import score
from quarter8 import value

OPEN = date(2027, 4, 1)
DUE = date(2027, 6, 30)
LATE = date(2027, 7, 1)
EARLY = date(2027, 3, 31)


@contextmanager
def rejected(error):
    try:
        yield
    except error:
        return
    raise AssertionError("Unexpected acceptance")


def archives(k, sales=100, income=10, filed="2027-05-15", end="2027-03-31"):
    entries = [
        ("replacement", "2027-06-30", "10-Q", "", "2027-03-31", "again.htm"),
        ("other", filed, "10-Q", "", "2027-03-31", "other.htm"),
        ("amend", "2027-04-01", "10-Q/A", "", "2027-03-31", "amend.htm"),
        ("first", filed, "10-Q", "", end, "first.htm"),
        ("before", "2027-03-31", "10-Q", "", "2027-03-31", "early.htm"),
        ("event", "2027-04-01", "8-K/A", "2.01, 5.01", "", "event.htm"),
        ("notice", "2027-06-30", "25-NSE/A", "", "", "notice.htm"),
        ("later", "2027-07-01", "15-12G", "", "", "late.htm"),
        ("old", "2026-12-12", "8-K", "1.03", "", "old.htm"),
    ]
    labels = ("accessionNumber", "filingDate", "form", "items", "reportDate", "primaryDocument")
    index = {"cik": k, "filings": {"files": [], "recent": dict(zip(labels, zip(*entries)))}}
    gaap = {}
    for tag, y0, y1 in (("Revenues", 100, sales), ("NetIncomeLoss", 0, income)):
        vals = []
        for acc, d, n, y in [
            ("first", filed, y0, 2026),
            ("first", filed, y1, 2027),
            ("replacement", "2027-06-30", 999, 2027),
            ("other", filed, 999, 2027),
        ]:
            vals.append(
                {
                    "form": "10-Q",
                    "fp": "Q1",
                    "accn": acc,
                    "filed": d,
                    "start": f"{y}-01-01",
                    "end": f"{y}-03-31",
                    "val": n,
                }
            )
        gaap[tag] = {"units": {"USD": vals, "EUR": [dict(vals[1], val=888)]}}
    return index, {"cik": k, "facts": {"us-gaap": gaap}}


def inspect_sources(k):
    index, facts = archives(k)
    with rejected(ValueError):
        reader.parse(k, index, facts, EARLY)
    with rejected(AssertionError):
        reader.parse(k, index, dict(facts, cik="0000000001"), DUE)
    partial = deepcopy(index)
    partial["filings"]["files"] = [{"filingTo": "2026-12-13"}]
    with rejected(ValueError):
        reader.parse(k, partial, facts, DUE)
    for day in (OPEN, DUE):
        q = reader.parse(k, *archives(k, filed=day.isoformat()), day)
        assert q["accession"] == "first" and q["document"] == "first.htm"
        assert value(q)["current"] == 100
    assert value(reader.parse(k, index, facts, OPEN)) == "no_original"
    assert value(reader.parse(k, *archives(k, end="2027-03-30"), DUE)) == "report_date"
    assert value(reader.parse(k, *archives(k, income=0), DUE))["profit"] == 0
    for invalid in (
        {"form": "10-Q/A"},
        {"fp": "Q2"},
        {"accn": "other"},
        {"filed": "2027-06-01"},
        {"start": "2027-01-02"},
        {"end": "2027-03-30"},
        {"val": 0},
        {"val": -1},
        {"val": None},
        {"val": True},
        {"val": float("nan")},
        {"val": float("inf")},
    ):
        bad = deepcopy(facts)
        bad["facts"]["us-gaap"]["Revenues"]["units"]["USD"][1].update(invalid)
        assert isinstance(value(reader.parse(k, index, bad, LATE)), str)
    for tag in ("SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax"):
        bad = deepcopy(facts)
        amounts = bad["facts"]["us-gaap"]
        raw = amounts["Revenues"]["units"]["USD"]
        amounts[tag] = {"units": {"USD": [dict(raw[1], val=101)]}}
        assert value(reader.parse(k, index, bad, DUE)) == "missing_or_conflicting_sales"
        amounts[tag]["units"]["USD"] = [raw.pop(1)]
        assert value(reader.parse(k, index, bad, DUE)) == "sales_basis"
    for v in (None, True, float("nan"), float("inf")):
        assert score(v, 0, 0) is score(22.5, v, 0) is score(22.5, 0, v) is None
    assert score(0, -20, -20)["both_score"] == 0
    assert score(45, 20, 20)["both_score"] == 100


def classify(calls):
    example = next(c for c in calls if c["third"] != c["both"])
    target, *peers = reader.ids(example)
    inspect_sources(target)
    for expected, revenue, net in (
        ("positive", 115, 24),
        ("neutral", 101, 22),
        ("negative", 80, -1),
        ("neutral", 95, 95 * 0.095),
        ("neutral", 110, 110 * 0.105),
        ("neutral", 101 + 5e-11, 20),
        ("positive", 101 + 2e-10, 20),
    ):
        values = {k: reader.parse(k, *archives(k), DUE) for k in peers}
        values[target] = reader.parse(target, *archives(target, revenue, net), LATE)
        for item in values.values():
            assert [e["accession"] for e in item["events"]] == ["event", "notice"]
        results, stats = reader.review([example], values, LATE)
        (r,) = results
        assert r["status"] == "manual_review" and r["actual"] == expected
        assert set(r["flagged_members"].split()) == set(values)
        assert stats["requires_manual_review"] and not stats["verified"] and stats["mechanical"] == 1
        for m, v in stats["methods"].items():
            assert v["hits"] == int(example[m] == expected)
            assert v["reversals"] == int({example[m], expected} == {"positive", "negative"})
        for pair in stats["paired"]:
            assert pair["gain"] == (
                int(example[pair["model"]] == expected) - int(example[pair["reference"]] == expected)
            )
            assert pair["linked"] == 1 and pair["linked_low"] is None
    with rejected(ValueError):
        reader.review([example], values, EARLY)
    with rejected(AssertionError):
        reader.review([example], values, OPEN)
    with rejected(AssertionError):
        reader.review([example], {target: values[target]}, DUE)
    all_ids = {k for c in calls for k in reader.ids(c)}
    observed = {k: reader.parse(k, *archives(k), DUE) for k in all_ids}
    observed[peers[0]]["facts"].append(["NetIncomeLoss", "2027-01-01", "2027-03-31", 9])
    for day, status in ((DUE, "pending"), (LATE, "ungraded")):
        graded, stats = reader.review(calls, observed, day)
        eligible = [c for c in calls if peers[0] not in reader.ids(c)]
        assert stats["mechanical"] == len(eligible)
        for m, s in stats["methods"].items():
            assert s["hits"] == sum(c[m] == "neutral" for c in eligible)
        for c, r in zip(calls, graded, strict=True):
            if peers[0] in reader.ids(c):
                assert r["status"] == status and not r["actual"]
            else:
                assert r["status"] == "manual_review" and r["actual"] == "neutral"


def snapshot(panel, n):
    # Use a test double for the SEC endpoints. Deliberately corrupt a temporary
    # artifact to ensure inspection fails when evidence no longer matches.
    class Client:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def get(self, url):
            k = url.removesuffix(".json")[-10:]
            data = archives(k)[int("companyfacts" in url)]
            return reader.httpx.Response(200, json=data, request=reader.httpx.Request("GET", url))

    class Day(datetime):
        instant = EARLY

        @classmethod
        def now(cls, tz):
            return datetime.combine(cls.instant, datetime.min.time(), tzinfo=UTC)

    with (
        TemporaryDirectory(dir=WORK) as tmp,
        patch.object(reader, "CACHE", Path(tmp)),
        patch.object(reader.httpx, "Client", Client),
        patch.object(reader.time, "sleep", lambda _: None),
        patch.object(reader, "datetime", Day),
    ):
        with rejected(ValueError):
            reader.collect(panel)
        assert not list(Path(tmp).iterdir())
        Day.instant = DUE
        reader.collect(panel)
        (folder,) = (Path(tmp) / panel).iterdir()
        result = reader.inspect_quarter(panel, "q1", folder, DUE)
        assert result == json.loads((folder / "comparison.json").read_text())
        assert result["mechanical"] == n and result["requires_manual_review"] and not result["verified"]
        (folder / "comparison.json").write_text("{}")
        with rejected((AssertionError, ValueError, RuntimeError)):
            reader.inspect_quarter(panel, "q1", folder, DUE)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    for panel, n in (("original", 29), ("screened", 31)):
        calls = reader.ledger(panel, "q1")
        assert len(calls) == n
        classify(calls)
        snapshot(panel, n)
        print(panel, "synthetic evidence, deadlines, statuses, and local snapshot replay passed")
