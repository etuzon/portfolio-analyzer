"""Descriptive company facts never become complete numerical exposure inputs."""
from copy import deepcopy
from datetime import date, timedelta

import pytest

from app.risk_input_sources import extract_risk_records, sec_filing_url_identity
from app.company_risk_facts import company_fact_comparison_key, company_fact_is_expense_refinement


def parse(body, *, scope="full_document", observed="2025-12-31", retrieved="2026-11-21T12:00:00Z", company_alias=True):
    url = "https://www.sec.gov/Archives/edgar/data/1234567/000123456726000001/annual.htm"
    candidate = {"symbol": "QACO", "asset_class": "EQUITY", "name": "QA Shipping Holdings Limited",
        "researched_issuer_name": "QA Shipping Holdings Limited", "researched_issuer_id": "sec:1234567",
        "source_evidence": [{"field": "filing_sources", "value": [{"url": url}]}]}
    source = {"url": url, "source_id": "source-qa", "source_scope": scope, "observation_date": observed,
        "published_at": "2026-03-30", "retrieved_at": retrieved,
        "text": "QA Shipping Holdings Limited\n(Exact name of registrant as specified in its charter)\n\n"
            + ('QA Shipping Holdings Limited (the “Company”).\n\n' if company_alias else '') + body}
    rows = extract_risk_records(source, candidate)
    return rows, [fact for row in rows if row["field"] == "company_facts" for fact in row["value"]]


def test_functional_and_all_revenue_currency_are_separate_denominators_and_model_unknown():
    rows, facts = parse("Our functional currency is the U.S. dollar. We generate all our revenues in USD.")
    by_type = {fact["fact_type"]: fact for fact in facts}
    functional = by_type["functional_currency"]
    assert functional["value"]["currencies"] == [{"code": "USD", "fraction": None, "relationship": "functional"}]
    assert functional["as_of"] is None and functional["report_period_end"] == "2025-12-31"
    revenue = by_type["revenue_currency"]
    assert revenue["value"]["denominator"] == "reported_revenue"
    assert revenue["value"]["currencies"][0]["fraction"] == 1
    assert revenue["units"] == "fraction_of_reported_revenue"
    assert revenue["as_of"] is None and revenue["report_period_end"] == "2025-12-31"
    assert not {"currency_exposures", "country_exposures", "country_currency"} & {row["field"] for row in rows}
    assert all(fact["model_eligibility"] == "descriptive_only" for fact in facts)


@pytest.mark.parametrize('heading', ['ITEM 1. Business', 'NOTES TO CONSOLIDATED FINANCIAL STATEMENTS'])
def test_normalized_descriptive_facts_keep_foreign_scope_after_generic_heading(heading):
    prefix = 'Other Registrant Corporation\n\n' + heading + '\n\n'
    body = 'Our functional currency is the Canadian dollar. We generate all our revenues in CAD.'
    _, facts = parse(prefix + body)
    assert not facts
    _, facts = parse(prefix + 'QA Shipping Holdings Limited\n\n' + body)
    assert {fact['fact_type'] for fact in facts} == {'functional_currency', 'revenue_currency'}
    assert all(fact['value']['currencies'][0]['code'] == 'CAD' for fact in facts)


def test_partial_revenue_and_expense_ratios_do_not_get_normalized_or_mixed():
    _, facts = parse("Approximately 58% of our revenues are denominated in Euros, and approximately 37% in U.S. dollars, or dollars. "
        "Approximately 11% of our expenses are incurred in New Israeli Shekels, or NIS, and approximately 74% in Euros or linked to the Euro.")
    by_type = {fact["fact_type"]: fact for fact in facts}
    revenue, expense = by_type["revenue_currency"], by_type["expense_currency"]
    assert [value["fraction"] for value in revenue["value"]["currencies"]] == [.58, .37]
    assert revenue["value"]["coverage"] == expense["value"]["coverage"] == "partial"
    assert revenue["value"]["qualifier"] == "approximately"
    assert expense["value"]["denominator"] == "reported_expenses"
    assert expense["value"]["currencies"] == [{"code": "ILS", "fraction": .11, "relationship": "incurred_in"},
        {"code": "EUR", "fraction": .74, "relationship": "incurred_in_or_linked_to"}]


def test_functional_currency_of_some_subsidiaries_retains_that_limited_scope():
    _, facts = parse("The currency of the primary economic environment is the U.S. dollar (“dollar” or “$”). "
        "Thus, the functional currency of the Company and certain subsidiaries is the dollar.")
    functional = next(fact for fact in facts if fact["fact_type"] == "functional_currency")
    assert functional["value"]["scope"] == "specified_entities"
    assert "certain subsidiaries" in functional["value"]["scope_text"]
    assert "U.S. dollar" in functional["evidence_quote"]  # Keep the local dollar alias antecedent.


def test_non_usd_expense_qualifier_keeps_exclusion_without_assigning_unrelated_loan_currency():
    _, facts = parse("We generate all our revenues in U.S. dollars, but a substantial portion of our vessels’ operating expenses "
        "are incurred in currencies other than U.S. dollars. Our loan obligations may be denominated in Euros.")
    expense = next(fact for fact in facts if fact["fact_type"] == "expense_currency")
    assert expense["value"]["currencies"] == []
    assert expense["value"]["excluded_currency_codes"] == ["USD"]
    assert expense["value"]["qualifier"] == "substantial"
    assert expense["value"]["coverage"] == "unquantified"


def test_attached_expense_currency_qualifier_retains_both_scopes_without_numeric_weights():
    rows, facts = parse("We generate all of our revenue in U.S. dollars, but a substantial portion of our vessel "
        "operating expenses, primarily crew wages, are in currencies other than U.S. dollars (mainly in Euro), "
        "and exchange gains or losses are included in vessel operating expenses.")
    expense = next(fact for fact in facts if fact["fact_type"] == "expense_currency")
    assert expense["value"]["qualifier"] == "substantial"
    assert expense["value"]["currencies"] == [{"code": "EUR", "fraction": None,
        "relationship": "incurred_in", "qualifier": "primarily"}]
    assert expense["value"]["excluded_currency_codes"] == ["USD"]
    assert expense["value"]["coverage"] == "unquantified"
    assert expense["value"]["denominator"] == "reported_expenses"
    assert expense["model_eligibility"] == "descriptive_only"
    assert not any(row["field"] in {"currency_exposures", "country_exposures"} for row in rows)


@pytest.mark.parametrize("tail", [
    ". Our loan obligations are mainly in Euros.",
    " (primarily crew wages). Our loan obligations are in Euros.",
    " (mainly in Euro and British pounds sterling).",
])
def test_expense_currency_does_not_borrow_unrelated_or_ambiguous_parentheticals(tail):
    _, facts = parse("A substantial portion of our vessel operating expenses, primarily crew wages, "
        "are in currencies other than U.S. dollars" + tail)
    expense = next(fact for fact in facts if fact["fact_type"] == "expense_currency")
    assert expense["value"]["currencies"] == []
    assert expense["value"]["excluded_currency_codes"] == ["USD"]


def test_reparsed_same_expense_quote_refines_saved_fact_without_false_conflict(tmp_path):
    from app.local_portfolio import LocalPortfolioStore
    from app.stress_risk_inputs import StressRiskInputs
    rows, facts = parse("A substantial portion of our vessel operating expenses are incurred in currencies "
        "other than U.S. dollars (mainly in Euro).")
    current = next(row for row in rows if row["field"] == "company_facts")
    previous = deepcopy(current)
    previous["value"][0]["value"]["currencies"] = []
    previous["value"][0]["record_id"] = "company-fact-earlier-parser"
    item = {"security_key": "QACO|NYSE|USD", "symbol": "QACO", "name": "QA Shipping Holdings Limited",
        "stock_market": "NYSE", "currency": "USD", "asset_class": "EQUITY"}
    store = LocalPortfolioStore(tmp_path / "isolated.sqlite")
    inputs = StressRiskInputs(store=lambda: store, inventory=lambda: [item], credit=lambda _: {},
        sovereign=lambda _: {}, countries=lambda _: {})
    inputs.publish_evidence(item, [previous])
    inputs.publish_evidence(item, [current])
    saved = inputs.evidence(item)["fields"]["company_facts"]["value"]
    assert len(saved) == 1
    assert saved[0]["fact_status"] == "verified_fact"
    assert saved[0]["value"]["currencies"] == facts[0]["value"]["currencies"]
    assert saved[0]["as_of"] == facts[0]["as_of"]
    assert saved[0]["retrieved_at"] == facts[0]["retrieved_at"]


@pytest.mark.parametrize("scenario", ["late_weaker", "fresh_richer_revalidation", "preserve_richer_conflict"])
def test_expense_refinement_recovers_replays_without_refreshing_dates_or_clearing_genuine_warnings(tmp_path, scenario):
    from app.local_portfolio import LocalPortfolioStore
    from app.stress_risk_inputs import StressRiskInputs
    rows, _ = parse("A substantial portion of our vessel operating expenses are incurred in currencies "
        "other than U.S. dollars (mainly in Euro).")
    richer = next(row for row in rows if row["field"] == "company_facts")
    weaker = deepcopy(richer)
    weaker["value"][0]["value"]["currencies"] = []
    weaker["value"][0]["record_id"] = "company-fact-earlier-parser"
    expected = deepcopy(richer["value"][0])
    if scenario == "late_weaker":
        weaker["value"][0]["retrieved_at"] = "2026-11-20T12:00:00Z"
        sequence = [richer, weaker]
    elif scenario == "fresh_richer_revalidation":
        old_bank = deepcopy(richer)
        old_bank["value"] += deepcopy(weaker["value"])
        for fact in old_bank["value"]:
            fact["fact_status"] = "conflicting"
        sequence = [old_bank, richer]
    else:
        richer["value"][0]["fact_status"] = "conflicting"
        expected["fact_status"] = "conflicting"
        weaker["value"][0]["retrieved_at"] = "2026-11-22T12:00:00Z"
        sequence = [richer, weaker]
    item = {"security_key": "QACO|NYSE|USD", "symbol": "QACO", "name": "QA Shipping Holdings Limited",
        "stock_market": "NYSE", "currency": "USD", "asset_class": "EQUITY"}
    store = LocalPortfolioStore(tmp_path / "isolated.sqlite")
    inputs = StressRiskInputs(store=lambda: store, inventory=lambda: [item], credit=lambda _: {},
        sovereign=lambda _: {}, countries=lambda _: {})
    for record in sequence:
        inputs.publish_evidence(item, [record])
    assert inputs.evidence(item)["fields"]["company_facts"]["value"] == [expected]


@pytest.mark.parametrize("change", [
    {"source_url": "https://www.sec.gov/Archives/edgar/data/1234567/000123456726000002/annual.htm"},
    {"evidence_quote": "A substantial portion of our expenses are incurred in other currencies."},
    {"as_of": "2024-12-31"},
    {"report_period_end": "2024-12-31"},
    {"published_at": "2025-03-30"},
    {"source_scope": "narrative_without_tables"},
    {"fact_status": "stale"},
    {"value": {"currencies": [{"code": "EUR", "fraction": .7,
        "relationship": "incurred_in", "qualifier": "primarily"}]}},
    {"value": {"currencies": [{"code": "EUR", "fraction": None,
        "relationship": "incurred_in", "qualifier": "all"}]}},
    {"value": {"excluded_currency_codes": ["USD", "EUR"]}},
    {"value": {"denominator": "reported_revenue"}},
])
def test_expense_refinement_preserves_distinct_or_changed_assertions(change):
    _, facts = parse("A substantial portion of our vessel operating expenses are incurred in currencies "
        "other than U.S. dollars (mainly in Euro).")
    current = deepcopy(facts[0])
    previous = deepcopy(current)
    previous["value"]["currencies"] = []
    for key, value in change.items():
        if key == "value":
            current[key].update(value)
        else:
            current[key] = value
    assert not company_fact_is_expense_refinement(previous, current)


def test_expense_refinement_does_not_erase_a_distinct_conflicting_assertion(tmp_path):
    from app.local_portfolio import LocalPortfolioStore
    from app.stress_risk_inputs import StressRiskInputs
    rows, _ = parse("A substantial portion of our vessel operating expenses are incurred in currencies "
        "other than U.S. dollars (mainly in Euro).")
    current = next(row for row in rows if row["field"] == "company_facts")
    previous = deepcopy(current)
    previous["value"][0]["value"]["currencies"] = []
    previous["value"][0]["record_id"] = "company-fact-earlier-parser"
    other = deepcopy(current)
    other["value"][0]["record_id"] = "company-fact-distinct-assertion"
    other["value"][0]["evidence_quote"] += " Expenses primarily use British pounds sterling."
    other["value"][0]["value"]["currencies"][0]["code"] = "GBP"
    item = {"security_key": "QACO|NYSE|USD", "symbol": "QACO", "name": "QA Shipping Holdings Limited",
        "stock_market": "NYSE", "currency": "USD", "asset_class": "EQUITY"}
    store = LocalPortfolioStore(tmp_path / "isolated.sqlite")
    inputs = StressRiskInputs(store=lambda: store, inventory=lambda: [item], credit=lambda _: {},
        sovereign=lambda _: {}, countries=lambda _: {})
    inputs.publish_evidence(item, [previous])
    inputs.publish_evidence(item, [current, other])
    saved = inputs.evidence(item)["fields"]["company_facts"]["value"]
    assert len(saved) == 2
    assert {fact["fact_status"] for fact in saved} == {"conflicting"}
    assert {fact["value"]["currencies"][0]["code"] for fact in saved} == {"EUR", "GBP"}


def test_narrative_fallback_can_keep_facts_but_no_country_fx_or_bond_model_records():
    rows, facts = parse("Our functional currency is USD. We generate all our revenues in USD. "
        "All of our operations are conducted in Canada. All our investments are denominated in USD. "
        "Economic country: Canada", scope="narrative_without_tables")
    assert facts
    assert {row["field"] for row in rows} <= {"issuer_id", "issuer_name", "company_facts"}
    assert all(fact["source_scope"] == "narrative_without_tables" for fact in facts)
    assert any(fact["fact_type"] == "operating_geography" and fact["value"]["allocation"] is None for fact in facts)


@pytest.mark.parametrize("body", [
    "We generate all our revenues in U.S. dollars, except our European operations generate revenue in Euros.",
    "We generate all our revenues in U.S. dollars, excluding the European segment.",
    "We expect to generate all our revenues in USD.",
    "We do not generate all our revenues in USD.",
    "We generate all our revenues in USD. This is no longer true.",
    "We generate all our revenues in USD.\n\nThe preceding statement is retracted and must not be used.",
    "We generate all our revenues in U.S. dollars. Except our European subsidiary earns revenues in Euros.",
    "We generate all our revenues in USD. Not all of our revenues are denominated in USD.",
    "Other Shipping Corporation\n\nOur functional currency is USD. We generate all our revenues in USD.",
    "According to Other Corporation, our functional currency is USD.",
])
def test_negation_exception_retraction_and_other_entity_are_not_verified_current_facts(body):
    _, facts = parse(body)
    assert not [fact for fact in facts if fact["fact_type"] in {"revenue_currency", "functional_currency"}]


def test_future_fact_date_is_rejected_instead_of_downgraded_to_undated():
    future = (date.today()+timedelta(days=400)).isoformat()
    _, facts = parse(f"Our functional currency is USD as of {future}.")
    assert facts == []


def test_conflicting_revenue_facts_survive_with_conflict_status_and_no_model_promotion():
    rows, facts = parse("We generate all our revenue in USD. We generate all of our revenues in Euros.")
    revenue = [fact for fact in facts if fact["fact_type"] == "revenue_currency"]
    assert len(revenue) == 2 and all(fact["fact_status"] == "conflicting" for fact in revenue)
    assert not any(row["field"] == "currency_exposures" for row in rows)


def test_functional_scope_wording_does_not_hide_same_issuer_period_conflict():
    _, facts = parse("Our functional currency is the U.S. dollar. The functional currency of the Company is the Euro.")
    functional = [fact for fact in facts if fact["fact_type"] == "functional_currency"]
    assert len(functional) == 2 and all(fact["fact_status"] == "conflicting" for fact in functional)
    assert len({company_fact_comparison_key(fact) for fact in functional}) == 1
    other_period = {**functional[0], "report_period_end": "2024-12-31"}
    assert company_fact_comparison_key(other_period) != company_fact_comparison_key(functional[0])


@pytest.mark.parametrize("body", [
    "We provide loans to United States companies with worldwide operations.",
    "We operate only in the United States, while our competitors operate worldwide.",
])
def test_customer_and_competitor_worldwide_activity_does_not_describe_issuer(body):
    _, facts = parse(body)
    assert not any(fact["fact_type"] == "operating_geography" and fact["value"]["extent"] == "worldwide" for fact in facts)


def test_functional_currency_does_not_drop_mixed_entity_tail_or_qualifier():
    _, facts = parse("Our functional currency is the U.S. dollar for the parent and the euro for our subsidiary.")
    assert not [fact for fact in facts if fact["fact_type"] == "functional_currency"]
    _, facts = parse("Our functional currency is primarily the U.S. dollar.")
    fact = next(fact for fact in facts if fact["fact_type"] == "functional_currency")
    assert fact["value"]["qualifier"] == "primarily" and fact["value"]["coverage"] == "unquantified"


def test_generic_company_requires_source_defined_issuer_alias():
    _, facts = parse("The functional currency of the Company is USD.", company_alias=False)
    assert not [fact for fact in facts if fact["fact_type"] == "functional_currency"]


def test_reporting_currency_preserves_qualifier_and_rejects_mixed_entity_tail():
    _, facts = parse("Our financial statements are presented in U.S. dollars for the parent and euros for our subsidiary.")
    assert not [fact for fact in facts if fact["fact_type"] == "reporting_currency"]
    _, facts = parse("Our reporting currency is primarily the U.S. dollar.")
    reporting = next(fact for fact in facts if fact["fact_type"] == "reporting_currency")
    assert reporting["value"]["qualifier"] == "primarily"
    assert reporting["value"]["currencies"][0]["fraction"] is None


def test_previous_accounting_policy_is_not_published_as_an_undated_current_fact():
    _, facts = parse("In our previous accounting policy, our functional currency is the Canadian dollar.")
    assert not [fact for fact in facts if fact["fact_type"] == "functional_currency"]


def test_standalone_and_consolidated_presentation_scopes_remain_distinct():
    _, facts = parse("Our financial statements are presented in USD. Our consolidated financial statements are presented in EUR.")
    reporting = [fact for fact in facts if fact["fact_type"] == "reporting_currency"]
    assert len(reporting) == 2
    assert len({company_fact_comparison_key(fact) for fact in reporting}) == 2
    assert all(fact["fact_status"] == "verified_fact" for fact in reporting)


def test_compatible_currency_qualifications_do_not_become_false_conflicts():
    _, facts = parse("Our functional currency is the U.S. dollar. Our functional currency is primarily the U.S. dollar.")
    functional = [fact for fact in facts if fact["fact_type"] == "functional_currency"]
    assert len(functional) == 2
    assert {fact["value"]["qualifier"] for fact in functional} == {"unspecified", "primarily"}
    assert all(fact["fact_status"] == "verified_fact" for fact in functional)


def test_financial_note_context_can_bind_accounting_currency_to_report_period():
    _, facts = parse("NOTES TO CONSOLIDATED FINANCIAL STATEMENTS\n\nNOTE 2 — ACCOUNTING POLICIES\n\nOur functional currency is USD.")
    fact = next(fact for fact in facts if fact["fact_type"] == "functional_currency")
    assert fact["as_of"] == "2025-12-31"


def test_rereading_does_not_change_fact_observation_or_immutable_identity():
    body = "Our functional currency is USD. We generate all our revenues in USD."
    _, first = parse(body)
    _, second = parse(body, retrieved="2026-11-22T12:00:00Z")
    assert [fact["record_id"] for fact in first] == [fact["record_id"] for fact in second]
    assert [fact["as_of"] for fact in first] == [fact["as_of"] for fact in second]


def test_foreign_item_and_subheading_spacing_does_not_turn_issuer_into_another_company():
    _, facts = parse("ITEM 4.INFORMATION ON THE COMPANY\n\nA.History and Development of the Company\n\n"
        "B.Business Overview\n\nWe are an international operator providing worldwide transportation services.")
    geo = next(fact for fact in facts if fact["fact_type"] == "operating_geography")
    assert geo["value"]["extent"] == "worldwide" and geo["value"]["country_codes"] == []
    assert geo["as_of"] is None


def test_bound_consolidated_heading_restores_company_scope_after_third_party_notes():
    rows, facts = parse("QA Shipping Holdings Limited (the “Company”).\n\nOther Corporation\n\n"
        "All of our operations are conducted in Germany.\n\nQA Shipping Holdings Limited AND SUBSIDIARIES\n\n"
        "All of our operations are conducted in Canada.")
    assert any(row["field"] == "country_code" and row["value"] == "CA" for row in rows)
    assert any(fact["fact_type"] == "operating_geography" and fact["value"]["country_codes"] == ["CA"] for fact in facts)


@pytest.mark.parametrize("url", [
    "https://www.sec.gov/Archives/edgar/data/123/000123456726000001/../other.htm",
    "https://www.sec.gov/Archives/edgar/data/123/000123456726000001/report.htm?extra=1",
    "https://sec.gov.evil.example/Archives/edgar/data/123/000123456726000001/report.htm",
    "https://user@sec.gov/Archives/edgar/data/123/000123456726000001/report.htm",
])
def test_exhibit_identity_helper_grants_no_trust_to_non_exact_archive_urls(url):
    assert sec_filing_url_identity(url) is None


def test_exhibit_identity_helper_returns_exact_issuer_and_accession_only():
    assert sec_filing_url_identity("https://www.sec.gov/Archives/edgar/data/123/000123456726000001/exh_99.htm") == (
        "sec:123", "000123456726000001")
