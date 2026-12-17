"""Synthetic future filings. Never contacts the SEC or writes a real outcome."""

import json
from copy import deepcopy
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest

import follow11 as reader
from entries11 import FIELDS, direction


def fixture(cik, panel, day, target=False):
    quarter = panel[:2]
    _, _, start, end = reader.WINDOWS[quarter]
    acc = cik + "-27-123456"
    timestamp = day + "T10:20:30.000Z"
    report = [day, timestamp, acc, "10-Q", "2027-" + end, "document.htm", ""]
    # A later acceptance has an earlier accession. A preceding amendment is ineligible.
    later = [day, day + "T10:22:30.000Z", cik + "-27-100001", "10-Q", "2027-" + end, "substitute.htm", ""]
    amendment = [day, day + "T09:00:00.000Z", cik + "-27-100000", "10-Q/A", "2027-" + end, "amended.htm", ""]
    recent = {
        field: list(values)
        for field, values in zip(FIELDS, zip(later, report, amendment, strict=True), strict=True)
    }
    sub = {"cik": cik, "filings": {"files": [], "recent": recent}}

    def entry(year, value):
        return {
            "form": "10-Q",
            "fp": quarter,
            "filed": day,
            "accn": acc,
            "val": value,
            "start": str(year) + "-" + start,
            "end": str(year) + "-" + end,
        }

    raw = {
        "Revenues": [entry(2027, 110 if target else 108), entry(2026, 100)],
        "NetIncomeLoss": [entry(2027, 11 if target else 9.72)],
    }
    facts = {"cik": cik, "facts": {"us-gaap": {k: {"units": {"USD": v}} for k, v in raw.items()}}}
    return sub, facts


def clock(day):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(day.year, day.month, day.day, 12, 0, 0, tzinfo=UTC)

    return Clock


@pytest.mark.parametrize("panel", list(reader.PANELS))
def test_window(panel):
    start, stop = map(date.fromisoformat, reader.WINDOWS[panel[:2]][:2])
    for when in [start - timedelta(days=1), stop + timedelta(days=1)]:
        with patch.object(reader, "datetime", clock(when)), patch.object(reader.httpx, "Client") as mocked:
            with pytest.raises(ValueError, match="restricted"):
                reader.collect(panel)
            mocked.assert_not_called()
    for when in [start, stop]:
        check = reader.cases(panel)[0]
        k = check["cik"]
        sub, data = fixture(k, panel, when.isoformat())

        def parse(s, d, k=k, when=when):
            return reader.read_member(k, panel, s, d, when)

        result = parse(sub, data)
        assert result["accession"] == k + "-27-123456" and not result["reason"]
        for name in [
            "identity",
            "split",
            "amended",
            "period",
            "late",
            "time",
            "conflict",
            "currency",
            "sales",
            "prior",
            "profit",
            "tax",
            "wrong_acc",
            "form",
            "quarter",
            "start",
            "no_profit",
        ]:
            s, d = deepcopy((sub, data))
            recent = s["filings"]["recent"]
            fa = d["facts"]["us-gaap"]
            sales = fa["Revenues"]["units"]["USD"]
            if name == "identity":
                s["cik"] = "0000000000"
                with pytest.raises(ValueError, match="identity"):
                    parse(s, d)
                continue
            if name == "split":
                s["filings"]["files"] = [{"filingFrom": start.isoformat(), "filingTo": when.isoformat()}]
            if name == "amended":
                recent["form"] = ["10-Q/A"] * 3
            if name == "period":
                recent["reportDate"][1] = "2027-02-28"
            if name == "late":
                recent["filingDate"] = [(stop + timedelta(days=1)).isoformat()] * 3
            if name == "time":
                recent["acceptanceDateTime"][1] = ""
            if name == "conflict":
                sales.append(dict(sales[0], val=103))
            if name == "currency":
                fa["Revenues"]["units"] = {"EUR": sales}
            if name == "sales":
                sales[0]["val"] = True
            if name == "prior":
                sales[1]["val"] = 0
            if name == "profit":
                fa["NetIncomeLoss"]["units"]["USD"][0]["val"] = float("nan")
            if name == "tax":
                fa["RevenueFromContractWithCustomerIncludingAssessedTax"] = {
                    "units": {"USD": [dict(sales[0], val=139)]}
                }
            if name == "wrong_acc":
                sales[0]["accn"] = k + "-27-100001"
            if name == "form":
                sales[0]["form"] = "10-Q/A"
            if name == "quarter":
                sales[0]["fp"] = "FY"
            if name == "start":
                sales[0]["start"] = "2026-12-31"
            if name == "no_profit":
                del fa["NetIncomeLoss"]
            assert parse(s, d)["reason"], name


@pytest.mark.parametrize("panel", list(reader.PANELS))
def test_snapshots(panel):
    calls = reader.cases(panel)
    targets = {c["cik"] for c in calls}
    broken = calls[0]["peers"].split()[1]
    day = date.fromisoformat(reader.WINDOWS[panel[:2]][0])
    visited = []

    def simulate(self, uri):
        k = uri.split("CIK")[-1][:10]
        visited.append(k)
        sub, data = fixture(k, panel, day.isoformat(), k in targets)
        if k == broken:
            data["facts"]["us-gaap"]["Revenues"]["units"]["USD"][1]["val"] = -1
        return reader.httpx.Response(
            200,
            content=json.dumps(sub if "submissions" in uri else data).encode(),
            request=reader.httpx.Request("GET", uri),
        )

    with (
        TemporaryDirectory() as d,
        patch.object(reader, "ROOT", Path(d)),
        patch.object(reader, "datetime", clock(day)),
        patch.object(reader.time, "sleep", lambda _: None),
        patch.object(reader.httpx.Client, "get", simulate),
    ):
        folder = reader.collect(panel)
        results = reader.inspect(panel, folder)
        assert len(visited) == len(calls) * 6 and len(set(visited)) == len(calls) * 3
        assert not set(visited).intersection(c["alternate"] for c in calls)
        assert results[0]["status"] == "incomplete" and not results[0]["mechanical"]
        assert all(
            r["status"] == "manual_review" and r["mechanical"] == "positive" and r["verified"] == 0
            for r in results[1:]
        )
        for result, call in zip(results, calls, strict=True):
            assert result["normalized_strict_match"] is None
            if not call["abstain"] or result["status"] == "incomplete":
                assert result["abstain_match"] is None
        p = folder / "observed.csv"
        p.write_bytes(p.read_bytes() + b"broken")
        with pytest.raises(ValueError, match="snapshot"):
            reader.inspect(panel, folder)


def test_boundaries():
    assert direction(1, 4) == direction(-1, -4) == direction(4, 0.5) == direction(-4, -0.5) == "neutral"
    assert direction(1 + 9e-11, 2) == "neutral"
    assert direction(1 + 2e-10, 2) == "positive"
    assert direction(-1 - 2e-10, -2) == "negative"
