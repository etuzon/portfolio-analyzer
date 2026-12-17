"""Independent of the application and its stores. Run from this directory."""

import csv
from collections import Counter
from decimal import Decimal as D
from xml.etree.ElementTree import fromstring

import pytest

from assess import attribution, call, debt, direction, free, revenue
from verify import (
    ALLOCS,
    GROUP,
    NCI,
    PARENT,
    SALES,
    collapse,
    decode,
    div,
    number,
    parse,
)


def observations(name):
    with open(name + ".csv", newline="") as f:
        return list(csv.DictReader(f))


def test_scaling_and_sign():
    xml = '<fact format="ixt:num-dot-decimal" scale="3" decimals="-3" sign="-">1,023</fact>'
    assert decode(fromstring(xml)) == (D(-1023000), -3)
    assert decode(
        fromstring('<fact format="ixt:fixed-zero" decimals="0">—</fact>')
    ) == (D(0), 0)
    assert (
        decode(fromstring('<fact format="ixt:fixed-zero" decimals="0">no</fact>'))
        is None
    )
    assert (
        decode(
            fromstring('<fact format="ixt:num-comma-decimal" decimals="0">9,2</fact>')
        )
        is None
    )


@pytest.mark.parametrize(
    "fields,v",
    [
        ("", "-1"),
        ("", "1,1"),
        ("", "nan"),
        ("", "(123)"),
        ('sign="+"', "200"),
        ('scale="29"', "20"),
    ],
)
def test_reject_ambiguous(fields, v):
    with pytest.raises(ValueError):
        decode(fromstring(f'<fact {fields} decimals="0">{v}</fact>'))


def test_duplicates():
    assert collapse([(1000, -3), (1500, 0)]) == 1500
    for values in ([(200, 0), (201, 0)], [(1000, -3), (1501, 0)]):
        with pytest.raises(ValueError):
            collapse(values)


def document():
    return b"""<root xmlns:ix="http://www.xbrl.org/2013/inlineXBRL" xmlns="http://www.xbrl.org/2003/instance">
      <unit id="u"><measure>iso4217:USD</measure></unit>
      <context id="c"><entity><identifier>0000000002</identifier></entity>
      <period><startDate>2026-07-01</startDate><endDate>2026-09-30</endDate></period></context>
      <ix:nonFraction name="us-gaap:Revenues" contextRef="c" unitRef="u" decimals="0">18</ix:nonFraction>
      <ix:nonFraction name="us-gaap:NetIncomeLoss" contextRef="c" unitRef="u" decimals="0" sign="-">1</ix:nonFraction>
      </root>"""


@pytest.mark.parametrize(
    "old,new",
    [
        (b"USD", b"JPY"),
        (b"0000000002", b"3"),
        (b"07-01", b"04-01"),
        (b"09-30", b"09-29"),
        (b"</entity>", b"<segment/></entity>"),
        (b"</context>", b"<scenario/></context>"),
        (b'unitRef="u"', b'unitRef="v"'),
    ],
)
def test_boundaries(old, new):
    with pytest.raises(ValueError):
        parse(document().replace(old, new), 2, "2026-09-30")


def test_mixed_context_and_conflict():
    added = b'<ix:nonFraction name="us-gaap:Revenues" contextRef="c" unitRef="u" decimals="0">19</ix:nonFraction>'
    raw = document().replace(b"</root>", added + b"</root>")
    amounts, unsupported, conflicts, n, _ = parse(raw, 2, "2026-09-30")
    q = ("2026-07-01", "2026-09-30")
    assert n == 3 and not unsupported and conflicts == {(*q, "Revenues")}
    assert amounts[q] == {PARENT: -1}
    with pytest.raises(ValueError):
        revenue(amounts[q])


@pytest.mark.parametrize("x", [0, -1, None])
def test_guard_sales(x):
    assert div(1, x) is None
    with pytest.raises(ValueError):
        revenue({SALES[0]: x})


def test_conditions():
    for v in [False, float("nan"), 1.0, "Infinity"]:
        with pytest.raises(ValueError):
            number(v)
    assert direction(None, 1) is None
    assert direction("1.0000000001", 9) == "neutral"
    assert direction(-2, "-0.5000000001") == "neutral"
    assert direction(-2, -1) == "negative"
    assert direction(2, 1) == "positive"
    with pytest.raises(ValueError):
        call([{"cik": "1"}] * 3)
    with pytest.raises(ValueError):
        revenue({SALES[0]: 1, SALES[1]: 2})
    assert free(-7430657, 343731) == -7774388
    assert free(-7430657, -343731) is None
    assert free(100, None) is None
    assert free(100, 0) == 100
    for t, c, n, expect in [
        (10, 0, 10, (10, "explicit")),
        (None, 0, 10, (10, "split")),
        (None, None, 10, (None, "missing")),
        (9, None, 10, (None, "conflict")),
        (9, 1, 9, (None, "conflict")),
        (9, -1, 10, (None, "invalid")),
    ]:
        assert debt(t, c, n) == expect


def test_claims():
    assert attribution(
        2024218,
        "0002024218-26-000096",
        {GROUP: 15861000, PARENT: 8232000, NCI: 5745000, ALLOCS[2]: 1884000},
    )[:3] == (5745000, 1884000, 0)
    assert attribution(1282224, "x", {GROUP: 230278, PARENT: 230277}) == (
        None,
        None,
        1,
        "unexplained",
    )
    assert attribution(1, "x", {PARENT: 230277})[-1] == "missing"


def test_complete_evidence():
    statements = observations("statements")
    checks = observations("cases")
    assert len(statements) == len({r["accession"] for r in statements}) == 1132
    assert len({r["group"] for r in checks if r["type"] == "comparative"}) == 18
    assert len(checks) == 33
    for r in checks:
        assert (
            r["note_en"]
            and r["note_he"]
            and r["current_url"].startswith("https://www.sec.gov/Archives/edgar/data/")
        )
        if r["type"] == "comparative" and r["old_sales"]:
            for k in ("sales", "income"):
                assert int(r["old_" + k]) + sum(
                    map(int, r[k + "_bridge"].split())
                ) == int(r["comparative_" + k])
    assert len(observations("debt")) == 23
    groups = observations("groups")
    assert len(groups) == 138
    assert sum(bool(r["strict_group"]) for r in groups) == 5
    assert all(r["strict_group"] in ("", r["third"]) for r in groups)
    firms = observations("companies")
    assert len({r["cik"] for r in firms}) == 443
    assert Counter(r["status"] for r in firms) == {
        "limited": 392,
        "exceptional": 13,
        "accounting": 33,
        "insufficient": 5,
    }
    for r in firms:
        assert number(r["fcf"]) == free(r["ocf"], r["capex"])
        if r["debt_status"] == "conflict":
            assert not r["debt"] and r["debt_reason"]
