"""Independent source-scope oracle for ordinary-company exposure research.

Synthetic issuer documents preserve the structure of public operating-country
statements. These checks do not inspect any portfolio or application database.
"""
from copy import deepcopy

import pytest

from app.risk_input_sources import extract_risk_records


CANDIDATE = {
    "security_key": "QACO|NYSE|USD", "symbol": "QACO", "stock_market": "NYSE",
    "currency": "USD", "asset_class": "EQUITY", "asset_sub_class": "STOCK",
    "name": "Independent Energy Company", "issuer_name": "Independent Energy Company",
    "researched_issuer_name": "Independent Energy Company", "researched_issuer_id": "issuer:qa",
    "verified_issuer_domains": ["issuer.example"],
}


def parse(body, *, candidate=None, observed="2026-09-30"):
    source = {
        "url": "https://issuer.example/investors/quarterly-report",
        "source_id": "independent-source", "document_id": "independent-document",
        "published_at": "2026-11-03", "retrieved_at": "2026-11-21T10:00:00Z",
        "observation_date": observed,
        "text": "Independent Energy Company\n" + body,
    }
    return extract_risk_records(source, deepcopy(candidate or CANDIDATE))


def economic_countries(rows):
    return [row for row in rows if row["field"] == "country_code"
            and row.get("basis") != "issuer_domicile_proxy"]


@pytest.mark.parametrize("body,code", [
    ("All of our operations are conducted in the United States.", "US"),
    ("All of our operations are conducted in Canada.", "CA"),
    ("Independent Energy Company (the “Partnership”). "
     "The Partnership generates revenue from its oil and natural gas properties. "
     "These properties are all located within the continental U.S., including all of the major onshore producing basins.", "US"),
    ("As of September 30, 2026, our portfolio consisted of 48 consolidated operating hotel properties "
     "and one additional consolidated operating hotel property held through an investment. "
     "Currently, all of our hotel properties are located in the United States.", "US"),
])
def test_whole_issuer_operating_country_is_generic_and_preserves_fx_unknown(body, code):
    rows = parse(body)
    countries = economic_countries(rows)
    assert {row["value"] for row in countries} == {code}
    assert all(row["as_of"] == "2026-09-30" for row in countries)
    assert all(row["source_url"].startswith("https://issuer.example/") for row in countries)
    assert all(row.get("evidence_quote") for row in countries)
    assert any(row["field"] == "country_basis" and row["value"] == "economic_exposure" for row in rows)
    assert not any(row["field"] in {"currency_exposures", "country_exposures"} for row in rows)


@pytest.mark.parametrize("body", [
    "Our headquarters and registered office are in the United States.",
    "Substantially all of our operations are conducted in the United States.",
    "Most of our operations are conducted in the United States.",
    "All of our U.S. operations are conducted in the United States.",
    "All of our manufacturing operations are conducted in the United States.",
    "All of our subsidiary's operations are conducted in the United States.",
    "Our customers report that all of their operations are conducted in the United States.",
    "All of our counterparties' properties are located in the United States.",
    "All of our offices are located in the United States.",
    "All of our long-lived assets are located in the United States.",
    "All of our properties are located in the United States.",
    "The Partnership generates revenue from its oil and natural gas properties. "
    "These properties are all located within the continental U.S., including all of the major onshore producing basins.",
    "Previously, all of our operations were conducted in the United States.",
    "As of September 30, 2025, all of our operations were conducted in the United States.",
    "We expect all of our operations to be conducted in the United States.",
    "All of our operations are conducted in the United States, except for operations in Canada.",
    "Not all of our operations are conducted in the United States.",
    "All of our operations are conducted in the United States. This statement is withdrawn.",
    "All of our operations are conducted in the United States. We also conduct material operations in Canada.",
    "All of our operations are conducted in the United States. All of our operations are conducted in Canada.",
    "All of our operations are conducted in the United States. Our material international operations include Canada.",
    "All of our operations are conducted in the United States. We have operations in Canada.",
    "All of our operations are conducted in the United States. We have material operations in Canada.",
    "All of our operations are conducted in the United States. Our Canadian operations are a material part of our business.",
    "All of our operations are conducted in the United States. Our operations in Canada are a material part of our business.",
    "All of our operations are conducted in the United States. Our international operations are material.",
    "We generate revenue from our manufacturing properties. These properties are all located in the United States. We sell our products worldwide.",
    "Third Party Company\nAll of our operations are conducted in the United States.",
    "Third Party Company.\nAll of our operations are conducted in the United States.",
    "Third Party Company\n\nAll of our operations are conducted in the United States.",
])
def test_partial_historical_foreign_and_unbound_operating_claims_remain_unknown(body):
    assert economic_countries(parse(body)) == []


@pytest.mark.parametrize("asset", ["ETF", "FUND", "MUTUALFUND"])
def test_fund_manager_operations_do_not_become_fund_lookthrough(asset):
    candidate = {**CANDIDATE, "asset_class": asset, "asset_sub_class": asset}
    assert economic_countries(parse("All of our operations are conducted in the United States.", candidate=candidate)) == []


def test_reporting_and_listing_currencies_do_not_become_economic_currency_allocation():
    rows = parse("Our shares trade in U.S. dollars. Our reporting currency is USD. "
                 "All of our operations are conducted in Canada.")
    assert not any(row["field"] == "currency_exposures" for row in rows)


def test_missing_observation_date_cannot_publish_operating_country():
    assert economic_countries(parse("All of our operations are conducted in the United States.", observed=None)) == []
