"""Compare both registrations and exercise today's reader on synthetic, nonempty filings."""

from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import follow
from contracts import HERE, MAIN, stamp, records, ids

DEADLINE = date(2027, 9, 30)


def registration(panel, size, different):
    file = f"q2-{panel}.csv"
    panel_rows = records(HERE / file)
    assert (HERE / file).read_bytes() == (HERE / "registration" / file).read_bytes()
    assert len(panel_rows) == size and sum(r["nine"] != r["third"] for r in panel_rows) == different
    annual = [r for r in records(HERE / f"shadow-{panel}.csv") if r["nine"] and r["third"]]
    for row, base in zip(panel_rows, annual, strict=True):
        assert row == dict(
            panel=panel,
            baseline=base["accession"],
            status="pending",
            start="01/04/2027",
            end="30/06/2027",
            by="30/09/2027",
            **{
                k: base[k] for k in ("cik", "sic", "name", "as_of", "peers", "interim_accessions", *MAIN)
            },
        )
    return panel_rows


def filings(k, sales, income):
    rows = [
        ["second", "2027-09-02", "10-Q", "", "2027-06-30", "second.htm"],
        ["original", "2027-08-05", "10-Q", "", "2027-06-30", "first.htm"],
        ["amendment", "2027-07-15", "10-Q/A", "", "2027-03-31", "amendment.htm"],
        ["warning", "2027-07-19", "8-K", "2.01", "2027-07-18", "sale.htm"],
    ]
    headers = "accessionNumber filingDate form items reportDate primaryDocument".split()
    index = dict(cik=k, filings=dict(recent=dict(zip(headers, zip(*rows))), files=[]))
    values = {}
    for tag, value in (("Revenues", sales), ("NetIncomeLoss", income)):
        facts = [
            dict(form="10-Q", fp="Q2", accn=acc, filed=d, start=f"{y}-04-01", end=f"{y}-06-30", val=v)
            for acc, d, y, v in (
                ("original", "2027-08-05", 2026, 100),
                ("original", "2027-08-05", 2027, value),
                ("second", "2027-09-02", 2027, 500),
            )
        ]
        values[tag] = dict(units=dict(USD=facts))
    return follow.parse(k, index, dict(cik=k, facts={"us-gaap": values}), DEADLINE)


def exercise(calls):
    members = {k for r in calls for k in ids(r)}
    expected = dict(positive=(130, 30), neutral=(100, 10), negative=(70, -7))
    for label, amounts in expected.items():
        # Pick one disagreement. All its peers have flat sales and a 10% margin.
        single = next(c for c in calls if c["nine"] != c["third"])
        data = {k: filings(k, *(amounts if k == single["cik"] else (100, 10))) for k in ids(single)}
        rows, stats = follow.review([single], data, DEADLINE)
        assert rows[0]["actual"] == label and rows[0]["status"] == "manual_review"
        assert rows[0]["sic"] == single["sic"] and rows[0]["year"] == "2026"
        assert set(rows[0]["events"].split()) == set(ids(single))
        assert not stats["verified"] and stats["requires_manual_review"]
        assert stats["third_minus_nine"]["gain"] == int(single["third"] == label) - int(
            single["nine"] == label
        )
    data = {k: filings(k, 100, 10) for k in members}
    key = ids(single)[1]
    data[key]["facts"].append(["SalesRevenueNet", "2027-04-01", "2027-06-30", 101])
    for day, expected in ((DEADLINE, "pending"), (date(2027, 10, 1), "ungraded")):
        rows, stats = follow.review(calls, data, day)
        eligible = [c for c in calls if key not in ids(c)]
        assert stats["mechanical"] == len(eligible) > 0
        for method in MAIN:
            assert stats["methods"][method]["hits"] == sum(c[method] == "neutral" for c in eligible)
        for row in rows:
            if key in ids(row):
                assert not row["actual"] and row["status"] == expected
            else:
                assert row["actual"] == "neutral" and row["status"] == "manual_review"


if __name__ == "__main__":
    assert stamp(HERE, "final") < stamp(HERE / "registration", "follow") < stamp(HERE, "follow")
    for panel, n, d in (("original", 29, 10), ("screened", 31, 4)):
        exercise(registration(panel, n, d))
        print(panel, n, d, "agreements and differences verified, artificial filings only")
