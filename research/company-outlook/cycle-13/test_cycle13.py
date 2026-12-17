"""Public sample and synthetic controls only. No application imports, network or real outcomes."""

import json
from copy import deepcopy
from decimal import Decimal

import pytest

import grade13
from change13 import INDICATORS, calculate, classify
from extract13 import FIELDS, REV, TAGS
from files13 import D, read, sha, verify
from observe13 import WINDOWS, chronology, instant, packet, pair, start
from oracle13 import scenarios

CIK = "0000001800"
NOW = instant("2028-08-05T12:00:00Z")
PLACEHOLDER = "0000000000-27-999999"
EXAMPLE = {
    "sales": 1000000,
    "operating": 120000,
    "net": 55000,
    "cash": 55000,
    "interest": 2000,
    "assets": 220000,
    "liabs": 150000,
}


def test_locks():
    for name in ("protocol", "inputs", "train", "forward", "hindcasts", "known", "controls"):
        verify(name)
    if (D / "handoff.sha256").exists():
        grade13.integrity()


@pytest.mark.parametrize("k", WINDOWS)
def test_locked_at_origin(k):
    with pytest.raises(ValueError, match="not opened"):
        start(k, instant("2026-12-13T21:10:00Z"))
    start(k, instant(WINDOWS[k][2] + "T00:00:00Z"))


@pytest.mark.parametrize(
    "s,want",
    [
        ("1", "flat"),
        ("1.00000000010", "flat"),
        ("1.00000000011", "up"),
        ("-1", "flat"),
        ("-1.00000000011", "down"),
    ],
)
def test_boundary(s, want):
    assert classify(Decimal(s), Decimal(1)) == want


def test_misleading_scale_and_bad_peer():
    # A single plausible tag with the wrong scaling cannot be caught by math.
    _, _, _, rows, _, _ = next(scenarios())
    rows[0]["operating"] = "1"
    assert calculate(rows)["operating"][0] == "down"
    rows[0]["operating"] = str(int(rows[0]["sales"]) * 1000)
    assert calculate(rows)["operating"][0] == "up"
    # Unknown peers or future data cannot affect the own-company arithmetic.
    original = calculate(rows)
    rows[0].update(peers="TEST TEST", industry="wrong", future="down")
    assert calculate(rows) == original


@pytest.mark.parametrize(
    "filed,t",
    [
        ("2027-04-01", "2027-06-25T18:00:00Z"),
        ("2027-05-03", "2027-05-01T11:00:00Z"),
        ("2027-05-03", "2027-04-30T17:00:00-04:00"),
        ("2027-06-18", "2027-06-18T12:00:00Z"),
        ("2027-04-01", "2027-04-01T11:00:00"),
        ("2027-04-01", "2027-04-01T00:00:00Z"),
    ],
)
def test_calendar(filed, t):
    with pytest.raises(ValueError):
        chronology(filed, t, NOW, "2027-04-01")


def test_delayed():
    assert chronology("2027-06-21", "2027-06-17T19:01:01-04:00", NOW, "2027-04-01").startswith(
        "2027-06-17T23:01"
    )
    with pytest.raises(ValueError):
        chronology(
            "2027-06-21", "2027-06-17T19:01:01-04:00", instant("2027-06-21T09:59:59Z"), "2027-04-01"
        )


def synthetic(base, k, accepted=None, alter=None):
    folder = base / k
    folder.mkdir()
    fp, year, _, end = WINDOWS[k]
    suffix = "03-31" if fp == "Q1" else "12-31"
    form = "10-Q" if fp == "Q1" else "10-K"
    filed = "2027-04-30" if k == "q1" else "2027-03-02" if k == "base" else "2028-03-02"
    t = accepted or filed + "T13:00:00Z"
    raw = {
        key: [value]
        for key, value in zip(
            FIELDS, (form, filed, f"{year}-{suffix}", PLACEHOLDER, t, "example.htm"), strict=True
        )
    }
    original = {"cik": CIK, "filings": {"files": [], "recent": raw}}
    tags = {}
    facts = {"cik": int(CIK), "facts": {"us-gaap": tags}}
    prior = (
        EXAMPLE
        if k != "q1"
        else next(
            r
            for r in read("amounts.csv")
            if r["sample"] == "pending"
            and r["period"] == "Q1"
            and r["year"] == "2026"
            and r["cik"] == CIK
        )
    )
    for key, tag in dict(TAGS, sales=REV[-1]).items():
        items = []
        tags[tag] = {"units": {"USD": items}}
        for y, row in ((year, EXAMPLE), (year - 1, prior)):
            item = dict(
                accn=PLACEHOLDER,
                form=form,
                filed=filed,
                fp=fp,
                end=f"{y}-{suffix}",
                val=int(row[key]),
            )
            if key not in ("assets", "liabs"):
                item.update(start=f"{y}-01-01")
            items.append(item)
    if alter:
        alter(raw, tags)
    part = {}
    for name, b in [
        ("facts.json", json.dumps(facts).encode()),
        ("submissions.json", json.dumps(original).encode()),
        (PLACEHOLDER + ".htm", b"<p>SYNTHETIC</p>"),
    ]:
        (folder / name).write_bytes(b)
        part[name] = sha(b)
    receipt = dict(
        cik=CIK,
        custodian="collector",
        window=k,
        received_utc=end + "T23:59:59.999999Z",
        url="https://www.sec.gov/Archives/edgar/data/1800/"
        + PLACEHOLDER.replace("-", "")
        + "/example.htm",
        sha256=part,
    )
    (folder / "receipt.json").write_text(json.dumps(receipt))
    return folder


def reviews(rows, sources, h):
    decisions = {}
    for key in INDICATORS:
        values = {
            k: rows[int(k.startswith("prior."))][k.removeprefix("prior.")]
            for k in grade13.fields(key)
        }
        decisions[key] = dict(
            note="Synthetic test of independent review",
            status="verified",
            amounts=values,
            checks=dict.fromkeys(grade13.CHECKS, True),
        )
    return dict(
        cik=CIK,
        horizon=h,
        reviewer="analyst",
        reviewed_utc="2028-08-05T11:00:00Z",
        receipts=[s["receipt_sha256"] for s in sources],
        decisions=decisions,
    )


@pytest.mark.parametrize("k", WINDOWS)
def test_intake(tmp_path, k):
    folder = synthetic(tmp_path, k)
    a, b = packet(folder, CIK, k, NOW)
    assert a["sales"] == "1000000" and b["custodian"] == "collector"
    (folder / (PLACEHOLDER + ".htm")).write_bytes(b"Changed")
    with pytest.raises(ValueError, match="Changed"):
        packet(folder, CIK, k, NOW)


def test_mixed_zones(tmp_path):
    def alter(rec, tags):
        for v in rec.values():
            v.append(v[0])
        rec["accessionNumber"][1] = "0000000000-27-777777"
        rec["acceptanceDateTime"][1] = "2027-04-30T09:59:59-04:00"

    folder = synthetic(tmp_path, "q1", alter=alter)
    a, _ = packet(folder, CIK, "q1", NOW)
    assert a["acc"] == PLACEHOLDER


def test_later(tmp_path):
    def alter(rec, tags):
        for v in rec.values():
            v.append(v[0])
        rec["accessionNumber"][1] = "0000000000-27-777777"
        rec["acceptanceDateTime"][1] = "2027-04-30T08:59:59-04:00"

    folder = synthetic(tmp_path, "q1", alter=alter)
    with pytest.raises(ValueError, match="First original"):
        packet(folder, CIK, "q1", NOW)


@pytest.mark.parametrize(
    "field,value",
    [
        ("accn", "bad"),
        ("form", "10-Q/A"),
        ("fp", "Q3"),
        ("start", "2027-01-02"),
        ("end", "2027-04-01"),
        ("filed", "2027-05-01"),
    ],
)
def test_missing_tag(tmp_path, field, value):
    def alter(rec, tags):
        tags[TAGS["operating"]]["units"]["USD"][0][field] = value

    folder = synthetic(tmp_path, "q1", alter=alter)
    a, _ = packet(folder, CIK, "q1", NOW)
    assert not a["operating"]


def test_units(tmp_path):
    def alter(rec, tags):
        units = tags[TAGS["net"]]["units"]
        units["EUR"] = units.pop("USD")
        v = tags[TAGS["interest"]]["units"]["USD"]
        v.append(dict(v[0], val=123))

    a, _ = packet(synthetic(tmp_path, "q1", alter=alter), CIK, "q1", NOW)
    assert not a["net"] and a["interest"] == "conflict"


@pytest.mark.parametrize("h", ["q1", "fy"])
def test_two_signatures(tmp_path, h):
    synthetic(tmp_path, h)
    if h == "fy":
        synthetic(tmp_path, "base")
    rows, sources = pair(tmp_path, CIK, h, NOW)
    review = reviews(rows, sources, h)

    def case(r, g="grader"):
        return grade13.adjudicate(CIK, h, rows, sources, json.dumps(r), g, NOW)

    result = case(review)
    assert len(result) == 7
    for key, value in [
        ("reviewer", "collector"),
        ("receipts", []),
        ("reviewed_utc", "2027-01-03T00:00:00Z"),
        ("reviewed_utc", "2028-11-29T00:00:00Z"),
    ]:
        with pytest.raises(ValueError):
            case(dict(review, **{key: value}))
    with pytest.raises(ValueError):
        case(review, "AnAlyst")
    bad = deepcopy(review)
    bad["decisions"]["operating"]["amounts"]["operating"] = "1"
    with pytest.raises(ValueError):
        case(bad)
    review["decisions"]["cash"]["status"] = "incompatible"
    with pytest.raises(ValueError):
        case(review)
    review["decisions"]["deterioration"]["status"] = "unresolved"
    assert len(case(review)) == 5


def test_append(tmp_path):
    def example(k="a", value="1", doc="first"):
        return dict(horizon="q1", cik=CIK, sources=[doc], values=[value], rows=[{"indicator": k}])

    grade13.append_event(tmp_path, example())
    for record in [example(), example("b", "2"), example("b", doc="second")]:
        with pytest.raises(ValueError):
            grade13.append_event(tmp_path, record)
    grade13.append_event(tmp_path, example("b"))
    assert len(list(tmp_path.iterdir())) == 2
    next(tmp_path.iterdir()).write_text("{}")
    with pytest.raises(ValueError):
        grade13.append_event(tmp_path, example("c"))
