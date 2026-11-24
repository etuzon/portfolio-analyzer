"""Independent source-derived acceptance for the bounded sovereign repair.

The quoted opening is from Moody's public US action page, fetched independently
on 24/11/2026. These are source parsing/persistence checks, not live AI acceptance.
"""
from copy import deepcopy

import pytest

from app.sovereign_ratings import country_descriptor, extract_rating_records, normalize_observation
from app.sovereign_rating_service import SovereignRatingService
from test_research_tools_qa import research_app


PUBLIC_URL = "https://www.moodys.com/web/en/us/about-us/usrating.html"
PUBLIC_OPENING = (
    "New York, May 16, 2025 -- Moody's Ratings (Moody's) has downgraded the Government of United States "
    "of America's (US) long-term issuer and senior unsecured ratings to Aa1 from Aaa and changed the "
    "outlook to stable from negative."
)


def source(text=PUBLIC_OPENING, **changes):
    return {"source_id": "independent-us-page", "url": PUBLIC_URL,
        "title": "2025 United States Sovereign Rating Action", "text": text,
        "retrieved_at": "2026-11-24T11:00:00+00:00", **changes}


def test_public_us_opening_preserves_exact_grade_action_date_and_unknown_currency_basis():
    country = country_descriptor("US")
    rows = extract_rating_records(source(), country)
    assert len(rows) == 1
    row, = rows
    assert {key: row[key] for key in ("rating", "rating_date", "outlook", "outlook_date", "currency_basis")} == {
        "rating": "Aa1", "rating_date": "2025-05-16", "outlook": "stable", "outlook_date": "2025-05-16", "currency_basis": "unknown"}
    assert (row["scope"], row["scale"], row["term"], row["rating_type"]) == ("sovereign", "global", "long_term", "sovereign_issuer")
    assert row["evidence_quote"] in source()["text"]
    normalized = normalize_observation(row, country, source=source())
    assert normalized["fetched_at"] == "2026-11-24T11:00:00+00:00"
    assert normalized["sources"][0]["url"] == PUBLIC_URL
    assert normalized["sources"][0]["source_kind"] == "agency_public"


@pytest.mark.parametrize("old,new", [
    ("Government of United States of America's (US)", "Government Holdings of United States of America's (US)"),
    ("Government of United States of America's (US)", "Bank of United States of America's (US)"),
    ("Government of United States of America's (US)", "Government of United States of America's (IL)"),
    ("long-term issuer and senior unsecured ratings", "short-term issuer and senior unsecured ratings"),
    ("long-term issuer and senior unsecured ratings", "long-term country ceilings"),
    ("long-term issuer and senior unsecured ratings", "long-term subordinated debt issue ratings"),
    ("has downgraded", "would downgrade"),
    ("to Aa1 from Aaa", "to Aa1 (hyb) from Aaa"),
])
def test_similar_words_do_not_authorize_another_entity_or_rating_axis(old, new):
    assert extract_rating_records(source(PUBLIC_OPENING.replace(old, new)), country_descriptor("US")) == []


def test_public_sovereign_source_never_transfers_between_countries_or_from_search_snippets():
    assert extract_rating_records(source(), country_descriptor("IL")) == []
    assert extract_rating_records(source(discovery_only=True), country_descriptor("US")) == []
    assert extract_rating_records(source(url="https://example.org/rating-copy"), country_descriptor("US")) == []


def test_unannounced_forward_signal_stays_unknown_and_retrieval_never_dates_action():
    text = PUBLIC_OPENING.split(" and changed the outlook", 1)[0] + "."
    row, = extract_rating_records(source(text), country_descriptor("US"))
    assert row["outlook"] == "unknown" and row["outlook_date"] is None
    assert row["rating_date"] == "2025-05-16"
    undated = text.split(" -- ", 1)[1]
    row, = extract_rating_records(source(undated), country_descriptor("US"))
    assert row["rating_date"] is None and row["observed_at"] is None


class Cache:
    def __init__(self):
        self.values = {}
    def get_security_snapshot(self, *key):
        return deepcopy(self.values.get(key))
    def set_security_snapshot(self, *args):
        *key, value = args
        self.values[tuple(key)] = deepcopy(value)


@pytest.mark.parametrize("tamper", [None, "record_id", "source_id", "quote", "cutoff"])
def test_finalizer_revalidates_the_real_source_record_and_keeps_basis_separate(tamper):
    candidate = country_descriptor("US")
    if tamper == "cutoff":
        candidate["as_of_date"] = "2025-05-15"
    cache = Cache()
    service = SovereignRatingService(cache=lambda: cache, settings=lambda: {},
        inventory=lambda: [deepcopy(candidate)], research_settings=lambda: {})
    page = source()
    record, = extract_rating_records(page, candidate)
    choice = {"security_key": candidate["security_key"], "source_id": page["source_id"], "record_id": record["record_id"]}
    if tamper in {"record_id", "source_id"}:
        choice[tamper] += "-invented"
    if tamper == "quote":
        page["text"] = page["text"].replace("Aa1", "Aa2")
    service.finalize([], "synthetic-operator", "independent-us-job", proposal={"records": [choice]},
        candidates={candidate["security_key"]: candidate}, evidence_by_key={candidate["security_key"]: [page]})
    readback = service.read(candidate)
    known = [row for row in readback["ratings"] if row["status"] == "rated"]
    if tamper:
        assert known == []
    else:
        row, = known
        assert row["rating"] == "Aa1" and row["currency_basis"] == "unknown"
        assert row["rating_date"] == "2025-05-16" and row["outlook"] == "stable"
        assert readback["status"] == "partial"
        assert {r["currency_basis"] for r in readback["ratings"] if r["agency"] == "moodys" and r["status"] == "unavailable"} == {"local_currency", "foreign_currency"}


@pytest.mark.parametrize("length,valid", [(0, False), (1, True), (200, True), (201, False), (500, False)])
def test_literal_section_query_boundary_is_enforced_before_fixed_rest(length, valid):
    from app.assistant_rest import validate_arguments
    from app.llm_assistant import AssistantError
    from app.security_enrichment import WEB_CATALOG
    args = {"security_key": "COUNTRY:US", "source_id": "known-source", "query": "x" * length}
    if valid:
        assert validate_arguments(args, WEB_CATALOG["read_security_source"]["parameters"]) == args
    else:
        with pytest.raises(AssistantError, match="1 and 200 characters"):
            validate_arguments(args, WEB_CATALOG["read_security_source"]["parameters"])


def test_rejected_query_can_be_corrected_with_the_same_counted_request(research_app):
    # Controlled planner is intentional here: this verifies recovery and budgets,
    # while separate opt-in bridge acceptance verifies actual AI Internet use.
    from test_research_tools_qa import KEY, SOURCE, final, run_job, tool, worker_http
    env = research_app
    source_id = env.session._add(KEY, SOURCE, "Known exact identity source")
    env.state.responses = [tool("read_security_source", source_id=source_id, query="x" * 201),
        tool("read_security_source", source_id=source_id, query="Synthetic"), final()]
    result = run_job(env)
    error = next(message["content"] for message in reversed(env.state.model[1]["messages"]) if message["role"] == "tool")
    assert "1 and 200 characters" in error
    assert result["status"] == "completed"
    assert result["counts"]["model_requests"] == 3
    assert result["counts"]["rest_requests"] == len(worker_http(env.state)) == 3
    assert env.session.budget.used == 1 and env.state.reads == [SOURCE]
    assert len([row for row in env.state.http if "/web/read" in row[1]]) == 1


def test_sovereign_native_search_callback_reaches_the_same_bounded_research_session():
    from app.security_research_tools import ResearchSession, WebRequestBudget
    candidate = {**country_descriptor("US"), "_request_id": "independent-native-bridge"}
    cache = Cache()
    service = SovereignRatingService(cache=lambda: cache, settings=lambda: {},
        inventory=lambda: [candidate], research_settings=lambda: {})
    session = ResearchSession({}, WebRequestBudget(8),
        resolver=lambda *_args, **_kwargs: [(2, 1, 6, "", ("93.184.216.34", 443))])
    service._sessions[candidate["_request_id"]] = session
    calls = []
    def permitted_native_search(query, *, timeout):
        calls.append((query, timeout))
        return {"search_executed": True, "sources": [{"url": PUBLIC_URL, "title": "Official US action"}],
            "native_model_requests": 1, "native_web_requests": 1}
    result = service.research_tool(candidate, "search", {"query": "United States sovereign rating",
        "provider": "ai", "_native_search": permitted_native_search})
    assert result["source_status"] == "search_results"
    assert result["search_provider"] == "ai" and result["search_executed"] is True
    assert len(calls) == 1 and calls[0][0] == "United States sovereign rating"
    assert result["evidence"] == [] and result["sources"][0]["url"] == PUBLIC_URL
    assert result["web_requests"] == 1 and session.diagnostics["search_requests"] == 1


def test_bounded_hints_include_an_observed_currency_balance_table_among_accounting_prose():
    from app.reported_exposure_context import context_section_hints
    prose = []
    for number in range(9):
        prose.append(f"Business note {number}. Our reporting currency is the U.S. dollar. Our assets and liabilities are denominated in U.S. dollars. We conduct business worldwide and operate across several markets. " + "Background context. " * 320)
    text = "Example Corporation\n\n" + "\n\n".join(prose)
    table_start = len(text) + 2
    text += ("\n\nThe following table sets forth our consolidated balance sheet exposure with respect to changes in foreign currency exchange rates as of December 31, 2025.\n\n"
        "Currency | Current Monetary Assets (Liabilities)-Net\n"
        "(dollars in thousands)\nNIS | 310\nEURO | 1,815\nRomanian RON | 110\nOther non-dollar currencies | 13\nTotal | 2,248")
    hints = context_section_hints(text)
    assert len(hints) <= 8
    assert any(hint["topic"] == "currency_exposure" and table_start-600 <= hint["offset"] <= len(text) for hint in hints)
    assert all(set(hint) == {"offset", "topic", "fields"} for hint in hints), "Discovery locations never certify amounts or allocations"
