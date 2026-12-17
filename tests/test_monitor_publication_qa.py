"""Independent HTTP acceptance using invented statements and disposable accounts."""
from datetime import date, timedelta

import pytest

from isolated_runtime import require_pytest_runtime

require_pytest_runtime()

from app import main
from test_monitor_lifecycle import MONITOR, timeline
from test_monitor_release_drill import RELEASES, drill
from test_scheduling import schedule_environment
from test_sec_financial_periods import fact, facts, parse


def annual_series(symbol, changed, source, cutoff, reverse, missing):
    # An original annual filing with 20% growth and 20% margin, followed by
    # a later version that changes the start by one day and erases both gaps.
    # All other reports have zero growth and a 10% margin.
    periods = [
        ("2025-01-01", "2025-12-31", "2026-02-15", 100, 10),
        ("2026-01-01", "2026-12-31", "2027-02-15",
         120 if symbol == changed else 100, 24 if symbol == changed else 10),
    ]
    if symbol == changed:
        periods.append(("2026-01-02", "2026-12-31", "2027-03-10", 100, 10))
        if missing and cutoff == "2027-02-15":
            periods.pop(1)
    if reverse:
        periods.reverse()
    if source == "generic":
        return [dict(periodStart=start, fiscalDateEnding=end, filingDate=filed,
                     totalRevenue=sales, netIncome=income, reportedCurrency="USD",
                     accountingStandard="US-GAAP")
                for start, end, filed, sales, income in periods]

    def rows(column):
        return [fact(p[column], start=p[0], end=p[1], filed=p[2], accn="example-" + p[2])
                for p in periods]

    return parse(facts(Revenues=rows(3), NetIncomeLoss=rows(4)), date.fromisoformat(cutoff))


@pytest.mark.parametrize("source", ["generic", "sec_company_facts"])
@pytest.mark.parametrize("changed", ["FAC", "FOO"])
@pytest.mark.parametrize("reverse,missing", [(True, False), (False, False), (False, True)])
def test_first_annual_publication_survives_changed_period_start(
        timeline, monkeypatch, source, changed, reverse, missing):
    client, _, issue, check = timeline
    key = issue(2026)  # Equal, complete cohort. Original v6 prediction is neutral.
    lookups = []

    def provider(symbol, limit, cutoff):
        lookups.append((symbol, cutoff))
        cik = {"FAC": 901, "FOO": 902, "BAR": 903}[symbol]
        raw = annual_series(symbol, changed, source, cutoff, reverse, missing)
        reports = main._annual_report_rows({"income_statement": raw}, limit, date.fromisoformat(cutoff))
        return dict(profile=dict(cik=cik, name=symbol, industry="Components"),
                    reports=reports, latest=reports[0], provider_status={source: "ok"})

    monkeypatch.setattr(main, "_finance_report_payload", provider)
    if missing:
        # The first-date lookup fails. A later neutral release cannot earn a hit.
        withheld = check(key, "").json()
        assert withheld["accuracy_score"] is None and withheld["actual"]["retryable"]
        assert client.get(MONITOR).json()["gate"]["eligible_count"] == 0
        missing = False

    result = check(key, "").json()
    assert (changed, "2027-02-15") in lookups
    assert result["accuracy_score"] == 0
    assert result["actual_direction"] == ("positive" if changed == "FAC" else "negative")
    snapshot = client.get(MONITOR).json()
    assert snapshot["gate"]["eligible_count"] == 1
    assert snapshot["gate"]["matched_count"] == 0
    live, shadow = snapshot["studies"][:2]
    assert live["stats"]["v6"]["accuracy"] == 0
    assert shadow["comparisons"]["prior"]["n"] == 1
    assert snapshot["director"]["campaign"] == "review_stop"
    assert not snapshot["director"]["promotion"]
    row = live["rows"][0]
    # A changed peer moves only half the median with two peers.
    expected = dict(growth=20, margin=10) if changed == "FAC" else dict(growth=-10, margin=-5)
    assert row["gaps"] == pytest.approx(expected)
    evidence = {(r["type"], r["date"], r.get("revenue"), r.get("income"))
                for r in row["sources"] if r["symbol"] == changed}
    assert ("revision", "2027-03-10", 100, 10) in evidence
    assert ("outcome" if changed == "FAC" else "peer", "2027-02-15", 120, 24) in evidence


def test_six_origin_years_and_replayed_reviews_keep_their_own_denominators(timeline, drill):
    client, state, issue, check = timeline
    _, sign = drill
    for key in RELEASES:
        sign(key)
    # All six predictions and shadows are neutral. Three outcomes are neutral,
    # two positive and one unknown. All observations belong to the same issuer.
    for year, case, score in [
        (2026, "", 100), (2027, "", 100), (2028, "miss", 0),
        (2029, "", 100), (2030, "miss", 0), (2031, "delayed", None),
    ]:
        result = check(issue(year), case).json()
        assert result["accuracy_score"] == score
        main._review_outlook()

    for offset in range(93):
        state["day"] = (date(2032, 4, 2) + timedelta(days=offset)).isoformat()
        main._review_outlook()
        main._review_outlook()
    data = client.get(MONITOR).json()
    assert len(data["reviews"]) == len({r["day"] for r in data["reviews"]}) == 90
    assert data["reviews"][0]["day"] == "2032-04-05"
    assert data["reviews"][-1]["day"] == state["day"]

    live, shadow = data["studies"][:2]
    gate = data["gate"]
    assert list(gate["by_horizon"]) == ["12"]
    for group in (gate, gate["by_horizon"]["12"]):
        assert group["eligible_count"] == 5 and group["matched_count"] == 3
        assert group["always_neutral_matches"] == 3
        assert group["validation_accuracy_percent"] == 60
        assert not group["passed"]
    assert gate["by_horizon"]["12"]["pending_count"] == 1
    director = data["director"]
    assert director["campaign"] == "review_stop" and director["stagnation"] == 8
    assert not director["independently_replicated"] and not director["promotion"]
    assert director["status"] == "review_decline" and director["decline"] is True
    assert director["delta"] == director["shadow_delta"] == 0
    assert director["accuracy"] == 60 and director["shadow_pairs"] == director["n"] == 5
    assert director["releases"] == len(data["releases"]) == 29
    assert director["adjusted_p"] is None
    assert [r["year"] for r in director["trend"]] == list(range(2026, 2031))
    assert [r["accuracy"] for r in director["trend"]] == [100, 100, 0, 100, 0]
    for study in (live, shadow):
        for stats in study["stats"].values():
            assert stats["n"] == 5 and stats["correct"] == 3 and stats["incorrect"] == 2
            assert stats["opposite"] == 0 and stats["attempts"] == stats["issued"] == 6
            assert stats["accuracy"] == 60 and stats["coverage"] == pytest.approx(500 / 6)
            assert stats["exclusion_rate"] == pytest.approx(100 / 6)
            assert stats["issuers"] == stats["groups"] == 1 and stats["origins"] == 5
            # Roots of (3 - 5p)^2 = 1.959963984540054^2 * 5p(1-p), in percent.
            assert stats["lower"] == pytest.approx(23.0724, abs=0.0001)
            assert stats["upper"] == pytest.approx(88.2379, abs=0.0001)
            assert stats["balanced"] is stats["macro_f1"] is None
            assert stats["classes"]["0"] == dict(tp=3, tn=0, fn=0, fp=2, precision=60, recall=100,
                                                  specificity=0, f1=75)
            assert stats["classes"]["1"] == dict(tp=0, tn=3, fn=2, fp=0, precision=None, recall=0,
                                                  specificity=100, f1=0)
            assert stats["classes"]["-1"] == dict(tp=0, tn=5, fn=0, fp=0, precision=None, recall=None,
                                                   specificity=100, f1=None)
            assert stats["trend"] == director["trend"] and stats["decline"] is True
        for pair in study["comparisons"].values():
            assert pair["n"] == 5 and pair["wins"] == pair["losses"] == pair["delta"] == 0
            assert pair["missing"] == 1 and pair["unknown_switches"] == 0 and pair["bounds"] == [0, 0]
            assert pair["intervals"] == {"year": [0, 0]} and pair["omissions"] == {"year": [0, 0]}
            assert pair["low"] is pair["high"] is pair["adjusted_p"] is None
    # The invented release has one withheld case in each original panel.
    assert sum(r["graded"] for r in data["releases"] if not r["key"].startswith("c13-")) == 2111 - 142


@pytest.mark.parametrize("marker", [{"period": "Q4"}, {"form": "10-Q"}, {"fp": "Q1"}])
@pytest.mark.parametrize("member,operand", [("FAC", "current"), ("BAR", "current"), ("FAC", "prior")])
def test_quarterly_amount_cannot_earn_annual_credit(timeline, monkeypatch, marker, member, operand):
    client, _, issue, check = timeline
    key = issue(2026)

    def provider(symbol, limit, cutoff):
        cik = {"FAC": 901, "FOO": 902, "BAR": 903}[symbol]
        prior = dict(fiscalDateEnding="2025-12-31", filingDate="2026-02-15",
                     totalRevenue=100, netIncome=10, reportedCurrency="USD", accountingStandard="US-GAAP")
        current = dict(prior, fiscalDateEnding="2026-12-31", filingDate="2027-02-15")
        if symbol == member:
            (current if operand == "current" else prior).update(marker)
        # Even when a provider requested annual data, explicitly quarterly
        # evidence cannot supply the current amounts or the growth denominator.
        rows = main._annual_report_rows({"income_statement": {"annualReports": [prior, current]}},
                                        limit, date.fromisoformat(cutoff))
        return dict(profile=dict(cik=cik, name=symbol, industry="Components"),
                    reports=rows, latest=rows[0] if rows else {}, provider_status={"fixture": "ok"})

    monkeypatch.setattr(main, "_finance_report_payload", provider)
    result = check(key, "")
    assert result.status_code == 200 and result.json()["accuracy_score"] is None
    data = client.get(MONITOR).json()
    assert data["gate"]["eligible_count"] == data["gate"]["matched_count"] == 0
    assert data["studies"][0]["stats"]["v6"]["accuracy"] is None


@pytest.mark.parametrize("member", ["FAC", "FOO"])
@pytest.mark.parametrize("quarterly_year", [2024, 2025])
def test_later_annual_data_cannot_validate_a_quarterly_input_at_issuance(
        timeline, monkeypatch, member, quarterly_year):
    from test_outlook_scoring_v5 import raw_reports

    client, _, issue, check = timeline
    standard = main._finance_report_payload

    def provider(symbol, limit, cutoff):
        payload = standard(symbol, limit, cutoff)
        if symbol != member or cutoff:
            return payload
        # Only the issuance feed misclassifies a quarter. A clean annual
        # comparison supplied later cannot repair a contaminated forecast.
        raw = [dict(raw_reports()[0], fiscalDateEnding=f"{year}-12-31", filingDate=f"{year+1}-02-15",
                    reportedCurrency="USD", accountingStandard="US-GAAP",
                    form="10-Q" if year == quarterly_year else "10-K") for year in (2024, 2025)]
        rows = main._annual_report_rows({"income_statement": raw}, limit, date(2026, 6, 1))
        return dict(payload, reports=rows, latest=rows[0])

    monkeypatch.setattr(main, "_finance_report_payload", provider)
    key = issue(2026)
    assert check(key, "").status_code == 200
    data = client.get(MONITOR).json()
    assert data["gate"]["eligible_count"] == data["gate"]["matched_count"] == 0
    assert data["studies"][0]["stats"]["v6"]["n"] == 0
    assert data["director"]["shadow_pairs"] == 0
