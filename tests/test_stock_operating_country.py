"""Operating-country evidence retains scope, observation dates and review text."""
from copy import deepcopy
from datetime import date, timedelta

import pytest
import httpx

from app.risk_input_sources import PublicRiskAPIs, SEC_TICKERS, extract_proposed_risk_records, extract_risk_records, no_registration_fields
from app.stress_risk_inputs import StressRiskInputs


def subject():
    return {"security_key": "QASTOCK|NYSE|USD", "symbol": "QASTOCK", "stock_market": "NYSE",
        "currency": "USD", "asset_class": "EQUITY", "name": "Example Resources, L.P.",
        "verified_issuer_domains": ["issuer.example"]}


def document(body):
    return {"url": "https://issuer.example/report", "source_id": "source-1",
        "retrieved_at": "2026-11-21T10:00:00Z", "observation_date": "2026-09-30",
        "published_at": "2026-11-03", "text": 'Example Resources, L.P. ("the Partnership") owns mineral interests.\n\n' + body}


PROPERTY_BUSINESS = ("The Partnership generates revenue from its oil and natural gas properties. "
    "These properties are all located within the continental U.S., including all of the major onshore producing basins.")


def test_proposed_operating_country_requires_the_complete_local_antecedent():
    source = document(PROPERTY_BUSINESS)
    rows = extract_risk_records(source, subject())
    country = next(row for row in rows if row["field"] == "country_code")
    assert country["value"] == "US"
    assert country["basis"] == "reported_operating_country"
    assert country["evidence_quote"] == PROPERTY_BUSINESS
    claim = {"security_key": subject()["security_key"], "source_id": source["source_id"],
        "field": "country_code", "value": "US", "units": "identity_or_classification",
        "as_of": "2026-09-30", "evidence_quote": PROPERTY_BUSINESS}
    assert extract_proposed_risk_records(source, subject(), claim) == [country]
    assert not extract_proposed_risk_records(source, subject(),
        {**claim, "evidence_quote": PROPERTY_BUSINESS.split(". ", 1)[1]})
    assert not any(row["field"] in {"currency_exposures", "country_exposures"} for row in rows)


@pytest.mark.parametrize("body,code", [
    ("We conduct all our operations in Canada.", "CA"),
    ("All our business operations are carried out in Israel.", "IL"),
    ("Our operations are all based in the United Kingdom.", "GB"),
    ("The Partnership conducts all its operations in Australia.", "AU"),
    ("As of September 30, 2026, all our operations were located in Canada.", "CA"),
])
def test_whole_business_grammar_is_not_specific_to_a_company_or_country(body, code):
    rows = extract_risk_records(document(body), subject())
    assert {row["value"] for row in rows if row["field"] == "country_code"} == {code}


def test_unrelated_cover_date_does_not_date_the_business_paragraph():
    source = document("As of November 1, 2026, we had 100 units outstanding.\n\n" + PROPERTY_BUSINESS)
    rows = extract_risk_records(source, subject())
    assert any(row["field"] == "country_code" and row["as_of"] == "2026-09-30" for row in rows)


def test_business_segment_is_not_a_conflicting_geographic_location():
    source = document("We operate in a single business segment. " + PROPERTY_BUSINESS)
    rows = extract_risk_records(source, subject())
    assert any(row["field"] == "country_code" and row["value"] == "US" for row in rows)


def test_top_level_bound_sec_business_section_returns_to_the_registrant():
    source = document("Other Party Company\n\nAll our operations are conducted in Canada.\n\n"
        "ITEM 2.MANAGEMENT’S DISCUSSION AND ANALYSIS OF FINANCIAL CONDITION AND RESULTS OF OPERATIONS\n\n"
        + PROPERTY_BUSINESS)
    candidate = subject()
    # The same heading on an ordinary web page cannot rebind another issuer.
    assert not any(row["field"] == "country_code" for row in extract_risk_records(source, candidate))
    source["url"] = "https://www.sec.gov/Archives/edgar/data/123/000000000026000001/report.htm"
    candidate.update(researched_issuer_id="sec:123", source_evidence=[{"field": "filing_sources",
        "value": [{"url": source["url"], "as_of": "2026-09-30"}]}])
    rows = extract_risk_records(source, candidate)
    assert {row["value"] for row in rows if row["field"] == "country_code"} == {"US"}


@pytest.mark.parametrize("body", [
    "The Partnership generates revenue from some of its properties. These properties are all located in Canada.",
    "The Partnership generates revenue from its properties.\n\nThese properties are all located in Canada.",
    "Our subsidiary generates revenue from its properties. These properties are all located in Canada.",
    "As of September 30, 2025, our portfolio consisted of 20 operating hotel properties and 500 rooms. Currently, all of our hotel properties are located in Canada.",
    "All our operations were conducted in Canada.",
    "All our operations are conducted in Canada, including the United States.",
])
def test_partial_ambiguous_or_differently_dated_property_business_remains_unknown(body):
    assert not any(row["field"] == "country_code" for row in extract_risk_records(document(body), subject()))


@pytest.mark.parametrize("age,eligible", [(0, True), (550, True), (551, False), (-1, False)])
def test_operating_country_has_the_same_current_evidence_horizon(monkeypatch, age, eligible):
    candidate = subject()
    observed = (date.today() - timedelta(days=age)).isoformat()
    rows = extract_risk_records(document("All our operations are conducted in Canada."), candidate)
    fields = {row["field"]: {**row, "as_of": observed} for row in rows}
    inputs = StressRiskInputs(store=lambda: pytest.fail("No database access"), inventory=lambda: [candidate],
        credit=lambda _: {}, sovereign=lambda _: {}, countries=lambda _: {})
    monkeypatch.setattr(inputs, "_saved", lambda _: {})
    monkeypatch.setattr(inputs, "evidence", lambda _: {"fields": deepcopy(fields)})
    result = inputs.read(candidate)
    assert (result["country"].get("country_code") == "CA") is eligible
    assert result["source_evidence"]  # Retained evidence does not mean current evidence.


def test_stock_alias_uses_the_same_sec_identity_adapter():
    assert no_registration_fields({**subject(), "asset_class": "STOCK"}) == ["issuer_identity", "issuer_domicile"]


def test_sec_classification_is_retained_without_an_invented_filing_observation():
    import json

    payload = {"cik": 123, "name": subject()["name"], "tickers": ["QASTOCK"], "exchanges": ["NYSE"],
        "sic": "1311", "sicDescription": "CRUDE PETROLEUM & NATURAL GAS", "filings": {"recent": {}}}
    calls = []

    def fetch(request):
        calls.append(str(request.url))
        if str(request.url) == SEC_TICKERS:
            return httpx.Response(200, json={"fields": ["cik", "name", "ticker", "exchange"],
                "data": [[123, subject()["name"], "QASTOCK", "NYSE"]]})
        return httpx.Response(200, json=payload)

    result = PublicRiskAPIs(transport=httpx.MockTransport(fetch)).fetch(subject())
    row = next(row for row in result["records"] if row["field"] == "industry_classification")
    assert row["value"] == {"scheme": "SEC_SIC", "code": "1311", "description": payload["sicDescription"]}
    assert row["source_url"] == "https://data.sec.gov/submissions/CIK0000000123.json"
    assert row["as_of"] is None
    assert row["retrieved_at"]
    assert row["basis"] == "sec_company_classification"
    assert len(calls) == result["requests"] == 2
    # An actual AI read of the same registry document retains the same metadata.
    source = {"url": row["source_url"], "source_id": "sec-json", "retrieved_at": row["retrieved_at"], "text": json.dumps(payload)}
    assert any(record["field"] == "industry_classification" and record["value"] == row["value"]
        and record["as_of"] is None for record in extract_risk_records(source, subject()))
    assert not any(record["field"] in {"currency_exposures", "country_exposures"} for record in result["records"])
    payload["tickers"] = ["UNRELATED"]
    assert not PublicRiskAPIs(transport=httpx.MockTransport(fetch)).fetch(subject())["records"]


@pytest.mark.parametrize("code,description", [(True, "Industry"), ("13", "Industry"), ("1311", ""), ("1311", None)])
def test_invalid_sec_classification_is_not_verified(code, description):
    import json
    payload = {"cik": 123, "name": subject()["name"], "tickers": ["QASTOCK"], "exchanges": ["NYSE"],
        "sic": code, "sicDescription": description}
    source = {"url": "https://data.sec.gov/submissions/CIK0000000123.json", "source_id": "sec-json",
        "retrieved_at": "2026-11-21T12:00:00Z", "text": json.dumps(payload)}
    assert not any(row["field"] == "industry_classification" for row in extract_risk_records(source, subject()))
