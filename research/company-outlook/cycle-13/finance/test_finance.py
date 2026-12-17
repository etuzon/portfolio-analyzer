"""Offline financial acceptance checks. No app, live feeds or unseen outcomes."""

from collections import Counter
from decimal import Decimal as D
from fractions import Fraction as R
from hashlib import sha256
from xml.etree.ElementTree import fromstring

import pytest

from archive import HERE, MAT, O, I, F, WITH, WITHOUT, FX, CONT, DISC, decode, records
from challenge import change, classify
from controls import amount, bridge, combine, tolerance
from scope_check import extra


def test_locks_and_taxonomy():
    for name in ("plan", "second", "controls"):
        for line in (HERE / (name + ".sha256")).read_text().splitlines():
            digest, filename = line.split("  ", 1)
            assert sha256((HERE / filename).read_bytes()).hexdigest() == digest
    labels = [r for r in records(HERE / "definitions.csv") if r["concept"] == MAT]
    assert {r["year"]: r["doc_sha256"] for r in labels} == {
        "2025": "27f1d4ba06b0dcb0c91225db2ac746d5adefc167518fa3948abbdfb944dab019",
        "2026": "320b4eb074533a8f939d3db104153e9870c24a20e89fb32037ac30b44d07abb2",
    }
    # Same full UTF-8 documentation label in both, extracted without markup.
    assert {r["definition_sha256"] for r in labels} == {
        "60b1ced8bffe67557b107650e13783bd83d5258600ab5936d548df7f6ed6592f"
    }


def test_numerals():
    assert decode(fromstring('<f sign="-" scale="3" decimals="-3">1,234.5</f>')) == (-1234500, -3)
    assert decode(fromstring('<f format="ixt:fixed-zero" decimals="INF">—</f>')) == (0, 99)
    assert tolerance(99) == 0
    for v in ("-1", "NULL", "12,34", "0.1.0", "NaN", "1e4", "$4"):
        with pytest.raises(ValueError):
            decode(fromstring(f'<f decimals="0">{v}</f>'))
    for v in (True, False, 0.1, "NaN", "Infinity"):
        with pytest.raises(ValueError):
            amount(v)
    assert amount("0") == 0 and amount("") is None


def test_duplicate_rounding_and_conflict():
    one = dict(issue="", usd="1000", precision="-3")
    two = dict(issue="", usd="1500", precision="0")
    assert combine([one, two]) == (1500, D("0.5"))
    assert combine([one, dict(two, usd="1501")]) == (None, None)
    assert combine([two, dict(two, usd="1499")]) == (None, None)
    assert combine([two, dict(two, issue="parse")]) == (None, None)
    assert combine([]) == (None, None)


def test_cash_fx_and_split():
    vals = {k: (D(v), D("0.5")) for k, v in [(O, 50), (I, -20), (F, 0), (WITH, 30)]}
    assert bridge(vals)["basis"] == "insufficient"
    vals[WITHOUT] = D(28), D("0.5")
    assert bridge(vals)["basis"] == "excluding_fx" and not bridge(vals)["issue"]
    vals[FX] = D(3), D("0.5")
    assert bridge(vals)["basis"] == "including_fx" and bridge(vals)["issue"]
    vals[FX] = D(0), D("0.5")
    vals[CONT], vals[DISC] = (42, 0), (10, 0)
    assert bridge(vals)["issue"] and bridge(vals)["split"] == "2"
    vals[DISC] = 8, 0
    assert not bridge(vals)["issue"]


def test_nine_month_checks():
    rows = records(HERE / "cash.csv")
    assert len(rows) == 572
    assert len([r for r in rows if r["residual"]]) == 255
    assert len([r for r in rows if r["residual"] == "0"]) == 253
    assert len([r for r in rows if r["split"] == "0"]) == 14
    assert [r["cik"] for r in rows if r["issue"] == "True"] == ["0001556739"]
    for r in rows:
        if not r[O]:
            a, = [v for v in records(HERE / "review.csv") if v["control"] == "cash" and v["cik"] == r["cik"]]
            assert int(r[CONT]) + int(r[DISC]) == int(a["alternative"])
    out = extra()
    assert {r["cik"]: r["alternative_operating"] for r in out if r["alternative_operating"]} == {
        "0000087802": "-2242800"}
    assert {r["cik"]: r["residual"] for r in out if D(r["residual"])} == {
        "0000087802": "-232200", "0001856485": "-6000000"}


def test_coverage_and_judgment():
    rows = records(HERE / "review.csv")
    assert len(rows) == len({(r["control"], r["cik"]) for r in rows}) == 232
    assert len({r["cik"] for r in rows}) == 195
    assert Counter(r["control"] for r in rows) == {"maturity": 88, "interest": 105, "cash": 39}
    assert [r for r in rows if r["note_en"] and r["note_he"]] == records(HERE / "notes.csv")
    assert len(records(HERE / "notes.csv")) == 33
    assert Counter(r["decision"] for r in rows if r["control"] == "interest") == {
        "mismatch": 26, "unresolved": 19, "supported": 60}
    assert [r["cik"] for r in rows if r["control"] == "interest" and r["selection"] == "clear"
            and r["decision"] == "mismatch"] == ["0001590895"]


def test_maturity_coverage():
    rows = records(HERE / "schedules.csv")
    assert Counter(r["window"] for r in rows) == {"rolling": 2, "2027": 83, "2026": 3}
    assert Counter(r["amount_check"] for r in rows) == {
        "same": 17, "different": 5, "unknown": 65, "unresolved": 1}
    assert Counter(r["bound_check"] for r in rows if r["tag_exceeds"] == "1") == {
        "above": 4, "indeterminate": 5}
    assert [r["cik"] for r in rows if r["tag_exceeds"] == "0" and r["bound_check"] == "above"] == ["0001460329"]
    for r in rows:
        if r["window"] != "rolling" and r["lower"]:
            assert int(r["lower"]) == int(r["remainder_2026"])
            assert int(r["upper"]) == int(r["lower"]) + int(r["year_2027"])


def test_interpretation():
    now = dict(problem="", sales="132", prev_sales="110", ytd="132", prev_ytd="110",
               sales_tags="S", prev_sales_tags="S", ytd_tags="S", prev_ytd_tags="S",
               operating="9.9", prev_operating="11", interest="1.65", prev_interest="1.1")
    old = dict(problem="", sales="110", prev_sales="100", ytd="110", sales_tags="S",
               prev_sales_tags="S", ytd_tags="S", operating="11", interest="1.1")
    assert change(now, old, "acceleration") == (10, True)
    assert change(now, old, "operating") == (R(-5, 2), True)
    assert change(now, old, "interest") == (R(-1, 4), True)
    assert classify(R(-1, 4), "interest") == "flat"
    assert classify(R("-0.25000000011"), "interest") == "down"
    assert change(now, dict(old, operating="12"), "operating") == (None, False)
    assert change(now, dict(old, operating=""), "operating") == (R(-5, 2), False)
    assert change(dict(now, interest="-1"), old, "interest") == (None, False)
    assert change(dict(now, sales="0"), old, "operating") == (None, False)
    assert change(now, dict(old, sales_tags="X"), "acceleration") == (None, False)


def test_interest_reconciliation():
    rows = [r for r in records(HERE / "forward_review.csv") if r["call"]]
    assert Counter(r["reviewed"] for r in rows) == {
        "supported": 20, "mismatch": 9, "unresolved": 5, "": 57}
    assert sum(r["reviewed"] == "mismatch" and r["corroborated"] == "1" for r in rows) == 8
    tests = records(HERE / "interest_sensitivity.csv")
    assert [r["cik"] for r in tests if r["frozen"] != r["alternative"]] == ["0001637880"]
    tri, = [r for r in tests if r["cik"] == "0001637880"]
    change_pp = 100 * (R(144278 - 16951, 1223633) - R(138045 - 5227, 1247650))
    assert abs(change_pp - R(tri["adjusted_change_pp"])) < R(1, 10**20)
    assert tri["frozen"] == "up" and classify(change_pp, "interest") == tri["alternative"] == "flat"
