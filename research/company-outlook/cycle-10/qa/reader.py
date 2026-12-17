"""Boundary and recovery checks of the live-code reader on local, synthetic in-memory fixtures."""

import os
import sys
from datetime import UTC, date, datetime
from unittest.mock import patch

from archives import BASE, CACHE, NEW, members

os.environ.update(
    CONFIG_PATH=str(BASE.parents[2] / "config.example.yaml"), TMPDIR=str(CACHE / "f011-cycle10-qa")
)
sys.path.insert(0, str(BASE))
from follow10 import reader


def original(cik, sales, profit, stamp="2027-04-01"):
    items = [
        ("0000000100-27-000002", "2027-06-30", "10-Q", "2027-03-31"),
        ("0000000100-27-000000", "2027-04-01", "10-Q/A", "2027-03-31"),
        ("0000000100-27-000001", stamp, "10-Q", "2027-03-31"),
    ]
    sec = {
        "cik": cik,
        "filings": {
            "files": [],
            "recent": {
                k: [r[i] for r in items]
                for i, k in enumerate(["accessionNumber", "filingDate", "form", "reportDate"])
            },
        },
    }
    sec["filings"]["recent"].update(items=[""] * 3, primaryDocument=["q1.htm"] * 3)
    gaap = {}
    for t, y, val in [("Revenues", 2026, 100), ("Revenues", 2027, sales), ("NetIncomeLoss", 2027, profit)]:
        dest = gaap.setdefault(t, {"units": {"USD": []}})["units"]["USD"]
        for i, (acc, day, kind, _) in enumerate(items):
            dest.append(
                {
                    "val": val if i == 2 else val + 100,
                    "accn": acc,
                    "filed": day,
                    "form": kind,
                    "fp": "Q1",
                    "start": f"{y}-01-01",
                    "end": f"{y}-03-31",
                }
            )
    return sec, {"cik": cik, "facts": {"us-gaap": gaap}}


def check():
    class Early(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2027, 3, 31, 23, 59, tzinfo=UTC)

    with (
        reader() as api,
        patch.object(api.httpx, "Client", side_effect=AssertionError("network prohibited")),
        patch.object(api, "CACHE", CACHE / "f011-cycle10-qa"),
    ):
        for sample in NEW:
            with patch.object(api, "datetime", Early):
                try:
                    api.collect(sample)
                except ValueError:
                    pass
                else:
                    raise AssertionError("premature collection")
            calls = api.ledger(sample, "q1")
            dates = [date(2027, 4, 1), date(2027, 6, 30), date(2027, 7, 1)]
            values = [(110, 11), (100, 4), (80, -8), (101, 11)]
            for day in dates:
                obs = {}
                for i, r in enumerate(calls):
                    for j, cik in enumerate(members(r)):
                        s, p = values[i % 4] if not j else (100, 5)
                        src, raw = original(cik, s, p, "2027-06-30" if j == 2 else "2027-04-01")
                        obs[cik] = api.parse(cik, src, raw, day)
                result, metrics = api.review(calls, obs, day)
                assert not metrics["verified"] and metrics["requires_manual_review"]
                for i, r in enumerate(result):
                    if day == dates[0]:
                        assert not r["actual"] and r["status"] == "pending"
                    else:
                        assert (
                            r["status"] == "manual_review"
                            and r["actual"] == ["positive", "neutral", "negative", "neutral"][i % 4]
                        )
            k = members(calls[0])[-1]
            for invalid in [
                "scope",
                "boolean",
                "currency",
                "wrong_fp",
                "period",
                "zero",
                "start",
                "tax",
                "nonfinite",
                "late",
            ]:
                src, raw = original(k, 100, 5)
                source = raw["facts"]["us-gaap"]
                sales = source["Revenues"]["units"]["USD"]
                if invalid == "scope":
                    sales[2]["accn"] = "different"
                if invalid == "boolean":
                    sales[2]["val"] = True
                if invalid == "currency":
                    source["Revenues"]["units"] = {"EUR": sales}
                if invalid == "wrong_fp":
                    sales[2]["fp"] = "Q3"
                if invalid == "period":
                    src["filings"]["recent"]["reportDate"][-1] = "2027-03-30"
                if invalid == "zero":
                    sales[2]["val"] = 0
                if invalid == "start":
                    sales[2]["start"] = "2026-01-02"
                if invalid == "tax":
                    source["RevenueFromContractWithCustomerIncludingAssessedTax"] = {
                        "units": {"USD": [dict(sales[2], val=123)]}
                    }
                if invalid == "nonfinite":
                    source["NetIncomeLoss"]["units"]["USD"][2]["val"] = float("inf")
                if invalid == "late":
                    src["filings"]["recent"]["filingDate"][0] = "2027-07-02"
                    src["filings"]["recent"]["filingDate"][2] = "2027-07-01"
                obs[k] = api.parse(k, src, raw, dates[2])
                result, metrics = api.review(calls, obs, dates[2])
                assert (
                    result[0]["status"] == "ungraded"
                    and not result[0]["actual"]
                    and metrics["mechanical"] == len(calls) - 1
                ), invalid
            print(
                sample,
                len(calls),
                "calendar edges, first eligible original, synthetic directions, 10 invalid inputs",
            )


if __name__ == "__main__":
    check()
