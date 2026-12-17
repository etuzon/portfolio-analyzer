"""Local file controls. No imports from the application."""

from collections import Counter
from decimal import Decimal as Q

from ledger import D, members, rows
from screen import amounts, data


def test_rows_and_provenance():
    m = members()
    entries = rows(D / "sources.csv")
    assert set(m) == {r["cik"] for r in entries}
    assert sum(int(r["shared_contexts"]) for r in entries) == 4
    assert Counter(r["issue"] for r in rows(D / "ledger.csv")) == {
        "": 30100,
        "unsupported": 375,
    }
    facts = data()
    claims = rows(D / "claims.csv")
    assert len(claims) == 321
    for r in claims:
        k, p = r["cik"], r["period"]
        assert m[k]["currency"] == r["currency"]
        test = amounts(k, m[k], p, facts)
        assert test["margin"] == Q(r["margin"])
        assert not test["residual"]
        if r["face_minority"] and r["alternate_group"]:
            assert Q(r["alternate_group"]) - Q(r["face_minority"]) + Q(
                r["redemption_addback"] or 0
            ) == Q(r["alternate_owner"])


def test_challenge():
    firms = {int(r["cik"]): r for r in rows(D / "companies.csv")}
    assert len(firms) == 192
    assert {k for k, v in firms.items() if v["owner_changed"] == "1"} == {
        1841209,
        1815566,
        1527702,
    }
    assert int(firms[1815566]["alternate_owner"]) == -57203388 + 17455
    assert int(firms[1841209]["alternate_owner"]) == -50173603 - 2540154
    assert int(firms[1527702]["alternate_owner"]) == -1336468 - 222451
    assert int(firms[1666134]["parent"]) == 11196000 - 918000 + 344000
    assert int(firms[1308648]["fcf"]) == 526010000 - 62096000
    assert int(firms[918608]["fcf"]) == 742509000 - 354000 - 866362000
    assert not firms[1341335]["fcf"]
    assert sum(r["debt_status"] == "conflict" for r in firms.values()) == 10
    for r in firms.values():
        assert Q(r["balance_residual"]) == 0
        if r["debt_status"] == "conflict":
            assert not r["debt"] and r["debt_alternative"]
        if r["fcf"]:
            assert Q(r["fcf"]) == Q(r["ocf"]) - Q(r["capex"])
    entries = rows(D / "groups.csv")
    assert len(entries) == 107 and len({r["target"] for r in entries}) == 64
    assert sum(bool(r["impacted"]) for r in entries) == 4
    assert all(r["call"] == r["other"] for r in entries)
