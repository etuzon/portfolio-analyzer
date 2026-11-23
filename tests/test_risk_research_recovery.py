"""Research failures preserve evidence, prerequisites and model boundaries."""
from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace

import httpx
import pytest

from app.local_portfolio import LocalPortfolioStore
from app.risk_input_retrieval import RiskEvidenceResearch
from app.security_research_tools import ResearchSession, WebRequestBudget, fetch_research_document, search_query_matches_identity
from app.stress_risk_inputs import StressRiskInputs
from app.country_currency_reference import SIX_CURRENCY_URL
from app.llm_assistant import _tool_content


ANNUAL = "https://www.sec.gov/Archives/edgar/data/123/000000012326000001/annual.htm"
COVER = "https://www.sec.gov/Archives/edgar/data/123/000000012326000002/cover.htm"
EXHIBIT = COVER.rsplit("/", 1)[0] + "/exhibit.htm"
TODAY = datetime.now(timezone.utc).date().isoformat()


@pytest.fixture
def env(tmp_path):
    store = LocalPortfolioStore(tmp_path / "isolated.sqlite")
    item = {"security_key": "EXM|YAHOO|USD", "symbol": "EXM", "name": "Example Corporation", "stock_market": "YAHOO",
        "currency": "USD", "asset_class": "EQUITY", "has_open_position": True}
    inputs = StressRiskInputs(store=lambda: store, inventory=lambda: [item], credit=lambda _: {}, sovereign=lambda _: {}, countries=lambda _: {})
    def rec(field, value):
        return {"field": field, "value": value, "basis": "reported", "verification_status": "verified",
            "source_url": "https://data.sec.gov/submissions/CIK0000000123.json", "retrieved_at": "2026-11-01T10:00:00Z"}
    inputs.publish_evidence(item, [rec("issuer_id", "sec:123"), rec("issuer_name", "Example Corporation"),
        rec("filing_sources", [{"url": ANNUAL, "as_of": TODAY, "published_at": TODAY, "form": "10-K"},
            {"url": COVER, "as_of": None, "report_date": TODAY, "published_at": TODAY, "form": "6-K"}])])
    research = RiskEvidenceResearch(inputs, lambda: {})
    candidate = {**research.candidates()["items"][0], "_request_id": "test-request"}
    return inputs, item, research, candidate


def session(research, fetch):
    value = ResearchSession({}, WebRequestBudget(8), fetch=fetch,
        resolver=lambda *_a, **_k: [(2, 1, 6, "", ("93.184.216.34", 443))])
    research._sessions["test-request"] = value
    return value


def test_canonical_researched_name_can_be_used_in_discovery_without_substring_match():
    item = {"symbol": "CMDB", "name": "Costamare Bulkers", "researched_issuer_name": "Costamare Bulkers Holdings Ltd"}
    assert search_query_matches_identity("Costamare Bulkers Holdings Ltd annual report", item)
    assert not search_query_matches_identity("Costamare Holdings report", item)
    assert not search_query_matches_identity("XCMDBX report", item)


def test_exhibit_binding_requires_a_real_link_with_exact_issuer_accession(env):
    _, _, research, candidate = env
    bodies = {COVER: {"text": "Example Corporation. Report furnished today.", "links": [{"url": EXHIBIT, "title": "Financial results"}]},
        EXHIBIT: {"text": f"Example Corporation.\nAs of {TODAY}\nAll our investments are located in Israel."}}
    active = session(research, lambda url, _: {"url": url, **bodies[url]})
    cover_id = active._add(candidate["security_key"], COVER)
    cover = research.research_tool(candidate, "read", {"source_id": cover_id})["evidence"][0]
    result = research.research_tool(candidate, "follow", {"source_id": cover_id, "link_id": cover["links"][0]["link_id"]})
    assert result["source_status"] == "evidence_found"
    assert any(r["field"] == "country_code" and r["value"] == "IL" for r in result["evidence"][0]["context_records"])
    context = research._context(candidate)
    child = next(f for r in context["source_evidence"] if r["field"] == "filing_sources" for f in r["value"] if f["url"] == EXHIBIT)
    assert child["parent_url"] == COVER and "as_of" not in child
    assert "observation_date" not in research._dated_source({"url": EXHIBIT}, context)
    other = EXHIBIT.replace("000000012326000002", "000000012326000003")
    research._bind_exhibit({"url": other, "source_parents": [{"url": COVER}]}, context)
    assert not any(f["url"] == other for r in context["source_evidence"] if r["field"] == "filing_sources" for f in r["value"])


def test_country_discovered_in_request_enables_reference_hint_before_publication(env):
    _, _, research, candidate = env
    active = session(research, lambda url, _: {"url": url, "text": f"Example Corporation.\nAs of {TODAY}\nAll our investments are located in Israel."})
    source_id = active._add(candidate["security_key"], ANNUAL)
    result = research.research_tool(candidate, "read", {"source_id": source_id})
    assert result["evidence"]
    assert research._context(candidate)["country_code"] == "IL"
    hints = research.research_tool(candidate, "discover", {})["sources"]
    assert any("ISO4217" in row["title"] and "Israel" in row["title"] for row in hints)


def test_country_and_dependent_reference_publish_together_without_old_country_snapshot(env):
    inputs, item, research, candidate = env
    def fetch(url, _):
        text = (f'<ISO_4217 Pblshd="{TODAY}"><CcyTbl><CcyNtry><CtryNm>ISRAEL</CtryNm><CcyNm>New Israeli Sheqel</CcyNm>'
            '<Ccy>ILS</Ccy><CcyNbr>376</CcyNbr><CcyMnrUnts>2</CcyMnrUnts></CcyNtry></CcyTbl></ISO_4217>' if url == SIX_CURRENCY_URL
            else f"Example Corporation.\nAs of {TODAY}\nAll our investments are located in Israel.")
        return {"url": url, "text": text}
    active = session(research, fetch)
    source_id = active._add(candidate["security_key"], ANNUAL)
    first = research.research_tool(candidate, "read", {"source_id": source_id})["evidence"][0]
    hints = research.research_tool(candidate, "discover", {})["sources"]
    reference_id = next(row["source_id"] for row in hints if row["url"] == SIX_CURRENCY_URL)
    second = research.research_tool(candidate, "read", {"source_id": reference_id, "query": "ISRAEL"})["evidence"][0]
    proposal = {"records": [{"security_key": item["security_key"], "source_id": source["source_id"], "record_id": row["record_id"]}
        for source in (first, second) for row in source["context_records"] if row["field"] in {"country_code", "country_basis", "country_currency"}]}
    result = research.finalize([], "operator", "test-request", proposal=proposal,
        evidence_by_key={item["security_key"]: [first, second]}, candidates={item["security_key"]: candidate})
    assert result[0]["code"] == "data_found"
    assert inputs.read(item)["parameters"]["country_currency"] == "ILS"
    assert inputs.read(item)["country"]["country_code"] == "IL"


def test_controlled_failure_guidance_and_field_state_survive_finalize(env):
    _, _, research, candidate = env
    active = session(research, lambda *_: pytest.fail("Rejected query must not read"))
    result = research.research_tool(candidate, "search", {"query": "unrelated company"})
    assert result["source_status"] == "invalid_request" and "identifier" in result["recovery_hint"]
    assert active.budget.used == 0
    rows = research.finalize([], "operator", "test-request", proposal={}, evidence_by_key={}, candidates={candidate["security_key"]: candidate})
    assert rows[0]["code"] == "invalid_request"
    assert rows[0]["field_states"]["fx"] == {"state": "not_checked", "reason_code": "invalid_request"}


def test_cached_windows_reuse_parser_and_only_publish_quotes_actually_returned(env,monkeypatch):
    inputs,item,research,candidate=env
    text="Example Corporation.\nOur functional currency is USD.\n\n"+"Unrelated prose.\n"*3000+"\nWe generate all our revenues in USD."
    active=session(research,lambda url,_:{"url":url,"text":text})
    import app.risk_input_retrieval as module
    original=module.extract_risk_records
    parsed=[]
    def extract(*args):
        parsed.append(1)
        return original(*args)
    monkeypatch.setattr(module,"extract_risk_records",extract)
    source_id=active._add(candidate["security_key"],ANNUAL)
    first=research.research_tool(candidate,"read",{"source_id":source_id})["evidence"][0]
    assert first["section_hints"]
    assert not any(f["fact_type"]=="revenue_currency" for row in first["context_records"] if row["field"]=="company_facts" for f in row["value"])
    research.finalize([],"operator","test-request",proposal={},evidence_by_key={item["security_key"]:[first]},candidates={item["security_key"]:candidate})
    assert {f["fact_type"] for f in inputs.read(item)["company_facts"]}=={"functional_currency"}
    second=research.research_tool(candidate,"read",{"source_id":source_id,"query":"We generate"})["evidence"][0]
    research.finalize([],"operator","test-request",proposal={},evidence_by_key={item["security_key"]:[first,second]},candidates={item["security_key"]:candidate})
    assert {f["fact_type"] for f in inputs.read(item)["company_facts"]}=={"functional_currency","revenue_currency"}
    assert len(parsed)==1 and active.budget.used==2


def test_network_time_hint_does_not_extend_deadline_or_allow_hidden_fetch(env, monkeypatch):
    _, _, research, candidate = env
    now, fetched = [1000.0], []
    monkeypatch.setattr('app.security_research_tools.time.monotonic', lambda: now[0])

    def fetch(url, _):
        fetched.append(url)
        return {'url': url, 'text': 'Example Corporation. Our functional currency is the U.S. dollar.'}

    active = session(research, fetch)
    active.budget.timeout_seconds = 90
    source_id = active._add(candidate['security_key'], ANNUAL)
    first = research.research_tool(candidate, 'read', {'source_id': source_id})
    assert first['public_network_seconds_remaining'] == 90
    now[0] += 91
    expired = research.research_tool(candidate, 'read', {'source_id': source_id})
    assert expired['source_status'] == 'timeout'
    assert expired['public_network_seconds_remaining'] == 0
    cached = research.research_tool(candidate, 'read', {'source_id': source_id, 'offset': 0})
    assert cached['source_status'] == 'evidence_found'
    assert cached['public_network_seconds_remaining'] == 0
    assert cached['evidence'][0]['cached_document'] is True
    assert cached['evidence'][0]['document_id'] == first['evidence'][0]['document_id']
    assert active.budget.used == 2 and fetched == [ANNUAL]


def test_company_fact_bank_preserves_multiple_scopes_dates_and_model_gaps(env):
    inputs, item, _, _ = env
    def fact(token, kind, observed):
        return {"record_id": token, "fact_type": kind, "value": {"scope": "issuer", "currencies": [{"code": "USD", "fraction": None}]},
            "as_of": observed, "retrieved_at": "2026-11-01T10:00:00Z", "verification_status": "verified", "model_eligibility": "descriptive_only"}
    def record(f):
        return {"field": "company_facts", "value": [f], "as_of": f["as_of"], "basis": "reported_company_facts", "source_url": ANNUAL}
    original = inputs.read(item)
    inputs.publish_evidence(item, [record(fact("one", "revenue_currency", "2026-09-30"))])
    inputs.publish_evidence(item, [record(fact("two", "functional_currency", "2025-12-31"))])
    result = inputs.read(item)
    assert {f["record_id"] for f in result["company_facts"]} == {"one", "two"}
    assert result["parameters"] == original["parameters"] and result["currency_exposures"] is None
    assert result["local_parameters"] == original["local_parameters"]


def test_persisted_fact_conflicts_compare_equivalent_subjects_and_separate_periods(env):
    inputs, item, _, _ = env
    def publish(token, subject, currency, period):
        fact={"record_id":token,"issuer_id":"sec:123","fact_type":"functional_currency","as_of":None,
            "report_period_end":period,"source_url":ANNUAL,"retrieved_at":"2026-11-01T10:00:00Z",
            "model_eligibility":"descriptive_only","verification_status":"verified","fact_status":"verified_fact",
            "value":{"scope":"issuer","scope_text":subject,"qualifier":"unspecified","currencies":[{"code":currency,"fraction":None,"relationship":"functional"}],"denominator":None,"coverage":"unquantified"}}
        inputs.publish_evidence(item,[{"field":"company_facts","value":[fact],"basis":"reported_company_facts","as_of":None}])
    publish("original", "Our functional currency", "USD", "2025-12-31")
    publish("new-period", "the Company", "EUR", "2026-09-30")
    assert all(f["fact_status"] == "verified_fact" for f in inputs.read(item)["company_facts"])
    publish("conflict", "the Company", "EUR", "2025-12-31")
    facts={fact["record_id"]:fact for fact in inputs.read(item)["company_facts"]}
    assert facts["original"]["fact_status"] == facts["conflict"]["fact_status"] == "conflicting"
    assert facts["new-period"]["fact_status"] == "verified_fact"


def test_narrative_reader_is_explicit_and_carries_partial_source_scope(monkeypatch):
    calls = []
    def fetch(request):
        calls.append(request)
        return httpx.Response(200, json={"code": 200, "data": {"url": ANNUAL, "content": "Example Corporation public prose"}})
    factory = httpx.Client
    monkeypatch.setattr("app.security_research_tools.httpx.Client", lambda **kwargs: factory(**kwargs, transport=httpx.MockTransport(fetch)))
    document = fetch_research_document(ANNUAL, {"reader": "narrative"})
    assert len(calls) == 1 and calls[0].headers["X-Remove-Selector"].startswith("table,")
    assert document["source_scope"] == "narrative_without_tables"
    active = ResearchSession({}, WebRequestBudget(8), fetch=lambda *_: document,
        resolver=lambda *_a, **_k: [(2, 1, 6, "", ("93.184.216.34", 443))])
    item = {"security_key": "EXM"}
    result = active.read(item, active._add("EXM", ANNUAL), reader="narrative")
    assert active.validation_source(item, result["source_id"], result["document_id"])["source_scope"] == "narrative_without_tables"


def test_duplicate_source_metadata_cannot_hide_the_text_behind_model_response_limit():
    text="Actual contiguous source wording. " * 1200
    source={"text": text, "source_id": "source-real", "document_id": "document-real",
        "links": [{"url": "https://www.sec.gov/" + "x" * 800, "title": "public linked exhibit " * 15} for _ in range(100)],
        "context_records": [{"field": "company_facts", "record_id": "verified-1", "evidence_quote": "wording " * 1800,
            "value": [{"fact_type": "revenue_currency", "value": {"currencies": [{"code": "USD", "fraction": 1}]},
                "model_eligibility": "descriptive_only", "evidence_quote": "wording " * 1800}]}]}
    import json
    raw=_tool_content({"evidence": [source]})
    assert json.loads(raw).get("truncated") is True
    compact=RiskEvidenceResearch._model_source(deepcopy(source))
    visible=json.loads(_tool_content({"evidence": [compact]}))
    assert visible["evidence"][0]["text"] == text
    assert visible["evidence"][0]["context_records"][0]["record_id"] == "verified-1"
    assert compact["links_truncated"] is True
