"""Annual eligibility, publication dates and the frozen relative outcome."""
from datetime import date
from types import SimpleNamespace

import pytest

from isolated_runtime import require_pytest_runtime

require_pytest_runtime()

from app import main
from app.outlook_scoring import OUTLOOK_MODEL_VERSION, evaluation_contract
from test_outlook_scoring_v5 import raw_reports, report_payload, research
from test_sec_financial_periods import fact, facts, parse


@pytest.mark.parametrize("kind", ["target-alias", "peer-alias", "different-sic"])
def test_exclude_duplicate_issuers_and_conflicting_industries_even_with_manual_label(research, kind):
    analyze, payloads, store = research
    payloads["T"]["profile"].update(profile_source="https://data.sec.gov/submissions/CIK0001652044.json", sic="7372")
    payloads["P0"]["profile"].update(cik=123, sic="7372")
    payloads["P1"]["profile"].update({
        "target-alias": {"cik": 1652044, "sic": "7372"},
        "peer-alias": {"cik": "0000000123", "sic": "7372"},
        "different-sic": {"cik": 321, "sic": "3571"},
    }[kind])
    result = analyze(save_prediction=True)
    assert result["coverage"]["usable_peer_count"] == 1
    assert [n["label"] for n in result["graph"]["nodes"] if n["type"] == "peer"] == ["P0"]
    assert '["P1<br/>' not in result["mermaid"]
    assert result["companies"][-1]["exclusion_reason"] == ("different_industry" if kind == "different-sic" else "duplicate_issuer")
    assert result["score"] is result["rank"] is result["prediction_record"] is None
    assert not store.list_company_report_predictions()


def test_stale_target_cannot_retain_a_comparison_rank_or_company_score(research):
    analyze, payloads, _ = research
    # One stale issuer within the fiscal alignment window of two current peers.
    payloads["T"]["latest"]["fiscal_date"] = "2024-09-27"
    for peer in ("P0", "P1"):
        payloads[peer]["latest"]["fiscal_date"] = "2024-12-31"
    result = analyze()
    assert result["coverage"]["reason"] == "stale_reports"
    assert result["score"] is result["rank"] is result["score_range"] is None
    assert not result["rank_tied"] and not result["peer_ranking"]
    assert all(company["score"] is company["comparison_score"] is None for company in result["companies"])


def test_current_undated_input_visible_but_cannot_produce_a_forecast(research):
    analyze, payloads, _ = research
    rows = raw_reports()
    del rows[-2]["filingDate"]
    payloads["T"] = report_payload("T", rows)
    result = analyze(as_of_date="", save_prediction=True)
    assert result["companies"][0]["revenue"] == 100
    assert result["coverage"]["reason"] == "unverified_filings"
    assert result["score"] is result["rank"] is result["prediction_record"] is None


@pytest.mark.parametrize("dates", [
    {"calendarYear": "2024", "filingDate": "2025-03-01"},
    {"fillingDate": "2025-03-01"},
    {"fiscalDateEnding": "2024-12-31", "filingDate": "2024-11-30"},
    {"fiscalDateEnding": "2024-12-31", "filingDate": "2025"},
])
def test_historical_rows_need_actual_fiscal_and_publication_dates(dates):
    raw = {"income_statement": [{"totalRevenue": 1, **dates}]}
    assert not main._annual_report_rows(raw, 6, date(2026, 1, 1))


def test_prior_year_repetition_and_revisions_do_not_redate_initial_publication():
    raw = facts(
        SalesRevenueNet=[fact(100, filed="2025-02-01")],
        Revenues=[fact(105, filed="2026-02-01", accn="second-year")],
    )
    first = parse(raw, date(2025, 12, 31))[0]
    latest = parse(raw, date(2026, 3, 1))[0]
    assert first["totalRevenue"] == 100 and latest["totalRevenue"] == 105
    assert first["firstFilingDate"] == latest["firstFilingDate"] == first["filingDate"] == "2025-02-01"
    assert latest["filingDate"] == "2026-02-01"
    assert latest["reportedCurrency"] == "USD"


def annual_outcome(monkeypatch, *, mutation="", model=OUTLOOK_MODEL_VERSION):
    saved = {"symbol": "T", "id": "example", "model_version": model, "direction": "neutral",
             "horizon_date": "2026-06-30", "baseline": {"evaluation_contract": evaluation_contract()}}
    inputs = {}
    for index, symbol in enumerate(("T", "P0", "P1"), start=1):
        member = {"symbol": symbol, "fiscal_date": "2024-12-31", "currency": "USD", "cik": str(index)}
        if index == 1:
            saved["baseline"]["target"] = member
        else:
            saved["baseline"].setdefault("peers", []).append(member)
        revenue, profit = (1083000, 89889) if index == 1 else (1073000, 83694)
        rows = raw_reports()[1:]
        rows[0].update(totalRevenue=1_000_000, reportedCurrency="USD")
        rows[1].update(totalRevenue=revenue, netIncome=profit, reportedCurrency="USD")
        inputs[symbol] = report_payload(symbol, rows)
        inputs[symbol]["profile"]["cik"] = str(index).zfill(10)
    if mutation == "issuer":
        inputs["P1"]["profile"]["cik"] = 44
    elif mutation == "period":
        inputs["T"]["latest"]["comparison_fiscal_date"] = "2024-11-30"
    elif mutation == "currency":
        inputs["P0"]["latest"]["currency"] = "CAD"
    elif mutation == "missing":
        inputs["P0"]["reports"] = []
    monkeypatch.setattr(main, "_finance_report_payload", lambda symbol, *_: inputs[symbol])
    monkeypatch.setattr(main, "local_store", SimpleNamespace(
        evaluate_company_report_prediction=lambda _, actual, label, grade, message: (actual, label, grade)))
    return main._evaluate_prediction(saved)


def test_exact_annual_tolerances_from_unrounded_statements_are_neutral(monkeypatch):
    # 8.3% vs 7.3% growth and 8.3% vs 7.8% margin. Both differences are exact boundaries.
    actual, label, grade = annual_outcome(monkeypatch)
    assert (label, grade) == ("neutral", 100)
    assert [peer["symbol"] for peer in actual["peers"]] == ["P0", "P1"]
    assert all(peer["first_filing_date"] == "2026-03-01" for peer in actual["peers"])


@pytest.mark.parametrize("mutation", ["issuer", "period", "currency", "missing"])
def test_inconsistent_outcome_is_retryable_and_ungraded(monkeypatch, mutation):
    actual, label, grade = annual_outcome(monkeypatch, mutation=mutation)
    assert actual["retryable"] and label == "inconclusive" and grade is None


def test_saved_v5_contract_still_requires_every_peer(monkeypatch):
    actual, label, grade = annual_outcome(monkeypatch, mutation="missing", model="report-outlook-v5")
    assert actual["retryable"] and label == "inconclusive" and grade is None
