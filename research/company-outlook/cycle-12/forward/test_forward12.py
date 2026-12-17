"""Synthetic boundary tests plus offline frozen cohort checks. No outcome requests."""

import gzip
import json
from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256
from zipfile import ZipFile

import pytest

from adjudicate12 import CHECKS, checked, grades, worksheet
from collect12 import D, link, rows, save
from observe12 import QUARTERS, extract, inventory, members, replay, window
from predict12 import HORIZONS, METHODS, dates, direction, signal
from register12 import earlier

# selection12 first resolves the frozen Cycle 11 reader.
# isort: off
from entries11 import FIELDS
# isort: on


def raw(horizon, foreign=False):
    term, yr = horizon.split("_")
    y = int(yr)
    k = "0000000911"
    panel = dict(horizon=horizon, **dates(horizon))
    tag = "Revenue" if foreign else "Revenues"
    tax = "ifrs-full" if foreign else "us-gaap"
    currency = "CNY" if foreign else "USD"
    form = "20-F" if foreign else "10-K"
    member = {
        "cik": k,
        "form": form,
        "currency": currency,
        "taxonomy": tax,
        "annual_tags": tag,
        "q2_tags": "",
        "q3_tags": "",
        "nine_tags": "",
    }
    released = datetime.strptime(panel["open"], "%d/%m/%Y").date()
    stamp = datetime.strptime(panel["deadline"], "%d/%m/%Y").replace(tzinfo=UTC, hour=23)
    filings = {f: [] for f in FIELDS}
    data = {"cik": k, "facts": {tax: {}}}

    def add(acc, fp, begin, end, pub, fy=False, scale=1):
        rec = {
            "filingDate": pub,
            "acceptanceDateTime": pub + "T15:45:00Z",
            "accessionNumber": acc,
            "form": form if fy else "10-Q",
            "reportDate": f"{y}-{end}",
            "primaryDocument": "filing.htm",
            "items": "",
        }
        for label in FIELDS:
            filings[label].append(rec[label])
        for concept, x, z in [
            (tag, 110, 100),
            ("ProfitLossAttributableToOwnersOfParent" if foreign else "NetIncomeLoss", 11, 8),
        ]:
            units = data["facts"][tax].setdefault(concept, {"units": {currency: []}})
            for j, n in [(y, x), (y - 1, z)]:
                units["units"][currency].append(
                    {
                        "accn": acc,
                        "fp": fp,
                        "form": rec["form"],
                        "filed": pub,
                        "start": f"{j}-{begin}",
                        "end": f"{j}-{end}",
                        "val": n * scale,
                    }
                )

    if term in QUARTERS:
        add("0000000911-27-000001", term, *QUARTERS[term], released.isoformat())
    else:
        add("0000000911-27-000001", "FY", "01-01", "12-31", released.isoformat(), True, 4)
        if term == "Q4":
            q3 = "0000000911-26-000001"
            add(q3, "Q3", "01-01", "09-30", f"{y}-11-01", False, 3)
            member.update(
                q3=q3,
                q3_url="https://www.sec.gov/Archives/edgar/data/911/000000091126000001/filing.htm",
                q3_filed=f"{y}-11-01",
                nine_sales=330,
                nine_prior_sales=300,
                nine_net_income=33,
            )
    sub = {"cik": k, "filings": {"files": [], "recent": filings}}
    return member, panel, sub, data, stamp


@pytest.mark.parametrize("h", HORIZONS)
def test_exact_period(h):
    job = raw(h)
    item = extract(*job)
    assert not item["reason"] and item["net_income"] == (44 if h.startswith("FY") else 11)
    assert item["sales"] == (440 if h.startswith("FY") else 110)
    if h.startswith("Q4"):
        assert item["prior_net"] == 8 and item["nine_accession"]
    panel = job[1]
    for label in ("open", "deadline"):
        date = datetime.strptime(panel[label], "%d/%m/%Y").date()
        assert date.isoformat() in window(panel, date)
        with pytest.raises(ValueError):
            window(panel, date.fromordinal(date.toordinal() + (1 if label == "deadline" else -1)))


def test_protected_ledger():
    panels = inventory()
    calls = rows(D / "forecasts.csv")
    assert len(calls) == 1702 and len(panels) == 127
    roles, _ = earlier()
    seen = set()
    for p in panels.values():
        for k in members(p):
            assert p["horizon"] not in roles[k]
            assert (k, p["horizon"]) not in seen
            seen.add((k, p["horizon"]))
    assert all(r["status"] == "pending" for r in calls)
    assert Counter(r["primary"] for r in calls) == {"neutral": 880, "positive": 368, "negative": 454}


@pytest.mark.parametrize("bad", [0, -1, True, None, float("nan"), float("inf")])
def test_invalid_values(bad):
    job = raw("Q1_2027")
    job[3]["facts"]["us-gaap"]["Revenues"]["units"]["USD"][1]["val"] = bad
    assert extract(*job)["reason"]


def test_reject_unacceptable_results():
    x = raw("Q3_2027")
    files = x[2]["filings"]["recent"]
    files["form"][0] = "10-Q/A"
    assert extract(*x)["reason"] == "no_original"
    files["form"][0] = "10-Q"
    files["reportDate"][0] = "2027-09-29"
    assert extract(*x)["reason"] == "period"
    files["reportDate"][0] = "2027-09-30"
    files["acceptanceDateTime"][0] = "2027-12-31T23:05:00Z"
    assert extract(*x)["reason"] == "acceptance"
    files["acceptanceDateTime"][0] = "2027-11-01T13:00:00Z"
    for key in FIELDS:
        files[key].append(files[key][0])
    files["acceptanceDateTime"][1] = "2027-11-01T12:00:00Z"
    files["accessionNumber"][1] = "0000000911-27-000002"
    assert extract(*x)["reason"] == "sales_missing"
    x[2]["filings"]["files"] = [{"filingFrom": "2026-01-01", "filingTo": "2027-08-04"}]
    assert extract(*x)["reason"] == "incomplete_history"
    x[2]["cik"] = "0000000123"
    with pytest.raises(ValueError):
        extract(*x)


def test_foreign_basis():
    x = raw("FY_2027", True)
    assert extract(*x)["net_income"] == 44
    x[0]["currency"] = "USD"
    assert extract(*x)["reason"] == "basis_change"
    x[0]["currency"] = "CNY"
    x[0]["taxonomy"] = "us-gaap"
    assert extract(*x)["reason"] == "basis_change"
    for series in x[3]["facts"]["ifrs-full"].values():
        series["units"]["USD"] = series["units"]["CNY"]
    assert extract(*x)["reason"] == "multiple_units"


def test_preserve_nine_and_sales_basis():
    x = raw("Q4_2026")
    x[0]["q3"] = "0000000911-26-000002"
    assert extract(*x)["reason"] == "q3_replaced"
    x = raw("Q4_2026")
    x[0]["nine_prior_sales"] = 301
    assert extract(*x)["reason"] == "changed_nine"
    x = raw("Q4_2027")
    x[3]["facts"]["us-gaap"]["NetIncomeLoss"]["units"]["USD"].pop()
    assert extract(*x)["reason"] == "missing_comparative_income"
    x = raw("Q4_2027")
    x[3]["facts"]["us-gaap"]["Revenues"]["units"]["USD"][0]["val"] = 320
    assert extract(*x)["reason"] == "nonpositive_residual"
    x = raw("Q4_2027")
    x[0]["annual_tags"] = "SalesRevenueNet"
    assert extract(*x)["reason"] == "sales_concept_change"


def test_ownership_evidence_and_direction(tmp_path):
    x = raw("Q1_2027")
    obs = [extract(*x)]
    reviews = list(worksheet(obs))
    assert checked(obs, reviews, tmp_path, x[-1]) == {}
    r = reviews[0]
    path = tmp_path / (r["cik"] + ".zip")
    with ZipFile(path, "w") as z:
        z.writestr(r["accession"] + ".htm", "Synthetic evidence only")
    r.update(
        **dict.fromkeys(CHECKS, "yes"),
        reviewer="Independent synthetic",
        note="Synthetic fixture",
        status="verified",
        reviewed_utc=x[-1].isoformat(),
        evidence_sha256=sha256(path.read_bytes()).hexdigest(),
        sales="110",
        prior_sales="100",
        net_income="11",
    )
    valid = checked(obs, reviews, tmp_path, x[-1])
    key = r["cik"]
    call = dict.fromkeys(METHODS, "positive")
    call.update(
        panel="test",
        horizon="Q1_2027",
        cik=key,
        peers="a b",
        primary="positive",
        benchmark="neutral",
        agreement="",
    )
    assert not next(iter(grades([call], valid)))["verified"]
    for i in ("a", "b"):
        valid[i] = {"sales": 108, "prior_sales": 100, "net_income": 9.72, "profit_loss": None}
    result = next(iter(grades([call], valid)))
    assert (
        result["direction"] == "positive"
        and result["primary_hit"] == 1
        and result["benchmark_hit"] == 0
    )
    assert result["agreement_hit"] is None
    for field, value in [
        ("accession", ""),
        ("ownership", "no"),
        ("note", ""),
        ("sales", "111"),
        ("evidence_sha256", "wrong"),
    ]:
        bad = [{**r, field: value}]
        with pytest.raises(ValueError):
            checked(obs, bad, tmp_path, x[-1])
    assert direction(1, 0.6) == direction(-1.2, -0.5) == "neutral"
    assert direction(-1.01, -0.51) == "negative"
    assert signal(list(valid.values()), strict=True)[0] is None


def test_receipt_changes(tmp_path):
    panel = inventory()["new_Q1_2027"]
    info = []
    stamp = raw("Q1_2027")[-1]
    for k in sorted(members(panel)):
        _, _, sub, data, _ = raw("Q1_2027")
        for mode, doc in [("sub", sub), ("facts", data)]:
            doc["cik"] = k
            rawdoc = json.dumps(doc).encode()
            (tmp_path / f"{k}-{mode}.gz").write_bytes(gzip.compress(rawdoc))
            info.append(
                {
                    "cik": k,
                    "kind": mode,
                    "url": link(k, mode),
                    "utc": stamp.isoformat(),
                    "sha256": sha256(rawdoc).hexdigest(),
                }
            )
    save(tmp_path / "sources.csv", info)
    assert len(replay(tmp_path, panel, stamp.date())) == 129
    (tmp_path / f"{k}-facts.gz").write_bytes(gzip.compress(b"{}"))
    with pytest.raises(ValueError):
        replay(tmp_path, panel, stamp.date())


def test_next_wave_planning_and_reserves():
    from datetime import date

    from recruitment12 import propose, reserves

    assert sum(r["count"] for r in reserves()) == 297
    sample = [
        {
            "cik": str(k).zfill(10),
            "sic": "7372",
            "owner": f"group{k}",
            "taxonomy": "us-gaap",
            "currency": "USD",
            "permission": "cleared",
            "business": "test",
            "market": "test",
            "source": "https://example.com/synthetic",
            "annual_sales": 100 + k,
            "period_end": "2026-12-31",
            "filed": "2027-03-03",
            "outcome_start": "2028-01-01",
        }
        for k in [1, 2, 3]
    ]
    now = date(2027, 12, 1)
    assert next(iter(propose(sample, now, set())))["target"] == "0000000002"
    for field, val in [
        ("filed", "2028-01-01"),
        ("owner", "group2"),
        ("permission", ""),
        ("annual_sales", "nan"),
    ]:
        with pytest.raises(ValueError):
            list(propose([{**sample[0], field: val}, *sample[1:]], now, set()))
    with pytest.raises(ValueError):
        list(propose(sample, now, {"0000000002"}))


def test_first_grades_only(tmp_path):
    from adjudicate12 import first_grades

    path = tmp_path / "sample" / "first" / "grades" / "a"
    path.mkdir(parents=True)
    r = {"panel": "sample", "cik": "0000000010", "verified": 1, "direction": "neutral"}
    file = path / "grades.csv"
    save(file, [r])
    (path / "receipt.sha256").write_text(sha256(file.read_bytes()).hexdigest() + "  grades.csv\n")
    assert list(first_grades("sample", [r], tmp_path)) == []
    with pytest.raises(ValueError):
        list(first_grades("sample", [{**r, "direction": "positive"}], tmp_path))
    file.write_text("altered")
    with pytest.raises(ValueError):
        list(first_grades("sample", [r], tmp_path))


@pytest.mark.parametrize(
    "horizon,index,stamp",
    [
        ("Q1_2027", 0, "2027-01-01T01:02:03Z"),
        ("Q2_2027", 0, "2027-06-30T20:22:11Z"),
        ("FY_2026", 0, "2026-12-31T23:59:59Z"),
        ("Q4_2026", 1, "2028-01-01T01:02:03Z"),
        ("Q4_2026", 1, "2026-12-13T20:24:35.275414Z"),
        ("Q4_2026", 1, "2026-12-13T22:24:36+02:00"),
        ("Q4_2026", 1, "2026-11-01T12:00:00"),
        ("Q4_2026", 1, "2026-09-29T21:00:00Z"),
        ("Q4_2027", 1, "2027-06-30T23:59:59Z"),
    ],
)
def test_observation_time(horizon, index, stamp):
    x = raw(horizon)
    x[2]["filings"]["recent"]["acceptanceDateTime"][index] = stamp
    assert extract(*x)["reason"] == ("q3_acceptance" if index else "acceptance")
