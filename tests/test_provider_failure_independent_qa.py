"""Independent bounded-provider failure acceptance; synthetic state only.

No upstream outage is asserted. A real local socket verifies the application's
controlled error contract; fetched-source fixtures verify quotation retention.
"""
from copy import deepcopy
import io
import json
import os
from threading import Thread
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from app import codex_bridge
from app.ai_failures import native_failure, recoverable_provider_failure
from app.llm_assistant import AssistantError, PortfolioAssistant, assistant_settings
from app.research_diagnostics import failure as safe_failure
from app.risk_input_retrieval import CHILD_PREFIX, RiskEvidenceResearch
from app.risk_input_sources import extract_risk_records
from app.risk_input_sources import PublicRiskAPIs, SEC_TICKERS
from app.security_research_tools import ResearchSession, WebRequestBudget
from app.security_enrichment import EnrichmentJobs, PREFIX, RestError
from test_reported_exposure_context import fixture as exposure_fixture
from test_research_tools_qa import CANDIDATE, DeferredWorker, research_app, run_job, tool, worker_http
from test_risk_input_retrieval import environment as risk_environment


PRIVATE = "private-provider-message password=not-a-real-secret"
FX_PASSAGE = (
    "The functional currency of substantially all of the Company consolidated subsidiaries is the U.S. dollar. "
    "Foreign currency income and expenses are translated for reporting purposes. "
    "One of the Company subsidiaries uses the Euro as its functional currency for its operations in Europe."
)


@pytest.mark.parametrize("info,expected,status", [
    ("rateLimitExceeded", "rate_limited", None),
    ("usageLimitExceeded", "usage_limit", None),
    ("modelNotFound", "model_unavailable", None),
    ({"responseStreamDisconnected": {"httpStatusCode": 503, "additionalDetails": PRIVATE}}, "stream_disconnected", 503),
    ({"httpConnectionFailed": {"httpStatusCode": 401, "additionalDetails": PRIVATE}}, "provider_unauthorized", 401),
    ({"httpConnectionFailed": {"httpStatusCode": 429, "additionalDetails": PRIVATE}}, "rate_limited", 429),
    ({"httpConnectionFailed": {"httpStatusCode": True}}, "provider_http_error", None),
    ({"httpConnectionFailed": {"httpStatusCode": 700}}, "provider_http_error", None),
    ({"httpConnectionFailed": {"httpStatusCode": "503"}}, "provider_http_error", None),
    ({"unknown": {"httpStatusCode": 503, "additionalDetails": PRIVATE}}, "turn_failed", None),
    ({"httpConnectionFailed": {"httpStatusCode": 503}, "unknown": {}}, "turn_failed", None),
    (PRIVATE, "turn_failed", None),
])
def test_native_cause_is_derived_from_closed_identifiers_only(info, expected, status):
    value = native_failure({"message": PRIVATE, "codexErrorInfo": info, "additionalDetails": PRIVATE})
    assert value == (expected, status)
    assert PRIVATE not in json.dumps(value)


@pytest.mark.parametrize("status", [400, 402, 404, 422])
def test_nontransient_http_responses_do_not_enable_retention(status):
    reason, code = native_failure({"codexErrorInfo": {"httpConnectionFailed": {"httpStatusCode": status}}})
    assert recoverable_provider_failure("ai_provider_unavailable", reason, code) is False


@pytest.mark.parametrize("reason,status", [("stream_disconnected", 503), ("rate_limited", 429),
    ("process_stopped", None), ("provider_http_error", 408)])
def test_explicit_transient_failures_can_retain_existing_evidence(reason, status):
    assert recoverable_provider_failure("ai_provider_unavailable", reason, status) is True


@pytest.mark.parametrize("reason", [None, PRIVATE, "invalid_decision", "configuration_rejected",
    "model_unavailable", "provider_unauthorized", "turn_interrupted", "client_disconnected"])
def test_unknown_invalid_and_cancelled_causes_cannot_enable_retention(reason):
    assert recoverable_provider_failure("ai_provider_unavailable", reason, None) is False


def test_real_socket_bridge_to_assistant_retains_safe_cause_without_provider_details(tmp_path, monkeypatch):
    def fail(*_args, **_kwargs):
        raise codex_bridge.CodexBridgeError("Controlled provider failure.",
            reason_code="stream_disconnected", http_status=503)

    monkeypatch.setattr(codex_bridge, "codex_completion", fail)
    path = tmp_path / "failure.sock"
    server = codex_bridge._Server(str(path), codex_bridge._Handler)
    worker = Thread(target=lambda: server.serve_forever(poll_interval=.01), daemon=True)
    worker.start()
    try:
        settings = assistant_settings({"llm": {"enabled": True, "provider": "local_codex", "codex_socket": str(path)}})
        assistant = PortfolioAssistant(settings, {})
        with pytest.raises(AssistantError) as error:
            assistant._call_provider(messages=[], tools=[])
        assert error.value.code == "ai_provider_unavailable"
        assert error.value.reason_code == "stream_disconnected"
        assert error.value.http_status == 503
        assert "Controlled provider failure" not in str(error.value)
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=2)


@pytest.mark.parametrize("scenario,reason,status", [
    ("terminal-error", "provider_retry_exhausted", 503),
    ("notification-then-failure", "rate_limited", None),
    ("notification-then-success", None, None),
    ("interrupted", "turn_interrupted", None),
])
def test_protocol_replay_handles_terminal_and_retry_notifications_without_raw_details(
        monkeypatch, scenario, reason, status):
    """Replay installed CLI 0.170.0 Error/TurnCompletedNotification contracts.

    Keep _Rpc, native_failure and decision_response real. Only the CLI process
    is replaced with a bounded pipe transcript; no upstream requests occur.
    """
    events = [{"id": 1, "result": {}}, {"id": 2, "result": {"thread": {"id": "synthetic-thread"}}},
        {"id": 3, "result": {}}]
    native_error = {"message": PRIVATE, "additionalDetails": PRIVATE,
        "codexErrorInfo": "rateLimitExceeded"}
    if scenario != "terminal-error":
        events.append({"method": "error", "params": {"threadId": "synthetic-thread", "turnId": "synthetic-turn",
            "error": native_error, "willRetry": True}})
    if scenario == "notification-then-success":
        decision = {"action": "answer", "answer": "Synthetic answer", "tool": "", "arguments": "{}", "support_status": "answered"}
        events.append({"method": "item/completed", "params": {"threadId": "synthetic-thread", "turnId": "synthetic-turn",
            "item": {"id": "synthetic-item", "type": "agentMessage", "text": json.dumps(decision)}}})
        turn = {"id": "synthetic-turn", "items": [], "status": "completed", "error": None}
    else:
        terminal_error = {"message": PRIVATE, "additionalDetails": PRIVATE,
            "codexErrorInfo": {"responseTooManyFailedAttempts": {"httpStatusCode": 503}}}
        turn = {"id": "synthetic-turn", "items": [], "status": "interrupted" if scenario == "interrupted" else "failed",
            "error": terminal_error if scenario == "terminal-error" else None}
    events.append({"method": "turn/completed", "params": {"threadId": "synthetic-thread", "turn": turn}})
    read_fd, write_fd = os.pipe()
    os.write(write_fd, b"".join(json.dumps(row).encode() + b"\n" for row in events))
    os.close(write_fd)
    stdout = os.fdopen(read_fd, "rb")
    process = SimpleNamespace(stdin=io.BytesIO(), stdout=stdout, pid=12345, wait=lambda **_: 0)
    spawned, terminated = [], []
    monkeypatch.setattr(codex_bridge.shutil, "which", lambda _: "/synthetic/codex")
    monkeypatch.setattr(codex_bridge, "planner_config", lambda: {})
    monkeypatch.setattr(codex_bridge.subprocess, "Popen", lambda *args, **kwargs: spawned.append((args, kwargs)) or process)
    monkeypatch.setattr(codex_bridge.os, "killpg", lambda *args: terminated.append(args))
    try:
        if reason is None:
            answer = codex_bridge.codex_completion([], [], model="synthetic-model")
            assert answer["choices"][0]["message"]["content"] == "Synthetic answer"
        else:
            with pytest.raises(codex_bridge.CodexBridgeError) as error:
                codex_bridge.codex_completion([], [], model="synthetic-model")
            assert (error.value.reason_code, error.value.http_status) == (reason, status)
            assert PRIVATE not in str(error.value)
        sent = [json.loads(line) for line in process.stdin.getvalue().splitlines()]
        assert sum(row.get("method") == "turn/start" for row in sent) == 1
        assert len(spawned) == len(terminated) == 1, "Notifications must not create application retries"
    finally:
        stdout.close()


@pytest.mark.parametrize("malformed", [PRIVATE, "new_unreviewed_reason", [], {}, 3, True])
def test_untrusted_cause_is_removed_at_exception_and_nested_receipt_boundaries(malformed):
    error = AssistantError(PRIVATE, code="ai_provider_unavailable", reason_code=malformed, http_status=True)
    assert error.reason_code is None and error.http_status is None
    diagnostic = safe_failure({"code": error.code, "reason_code": malformed, "http_status": True,
        "message": PRIVATE, "child_failure": {"code": error.code, "reason_code": malformed,
            "http_status": "503", "message": PRIVATE}})
    assert diagnostic == {"code": "ai_provider_unavailable", "child_failure": {"code": "ai_provider_unavailable"}}


def test_transient_failure_after_read_is_counted_finalized_once_and_stays_failed(research_app):
    env = research_app
    env.manager._persist_research_trace = False
    events = []
    env.manager._event_writer = lambda name, **fields: events.append({"event": name, **fields})
    source_id = env.session._add("QAEXAMPLE|NASDAQ|USD", "https://example.org/qa-security", "Existing hint")
    env.state.responses = [tool("read_security_source", source_id=source_id),
        AssistantError(PRIVATE, code="ai_provider_unavailable", reason_code="stream_disconnected", http_status=503)]
    result = run_job(env)
    assert result["status"] == "failed" and result["code"] == "ai_provider_unavailable"
    assert result["failure"]["reason_code"] == "stream_disconnected"
    assert result["failure"]["http_status"] == 503
    assert len(env.state.saved) == 1
    assert env.state.saved[0]["context_recovery_reason"] == "planner_unavailable"
    assert env.state.saved[0]["evidence_by_key"], "Only the already fetched evidence may be retained"
    assert result["counts"]["model_requests"] == len(env.state.model) == 2
    assert result["counts"]["rest_requests"] == len(worker_http(env.state)) == 3
    assert len([entry for entry in worker_http(env.state) if entry[1].endswith("/finalize")]) == 1
    diagnostic = env.manager.diagnostics(result["request_id"], "qa-owner")
    assert diagnostic["failure"]["reason_code"] == "stream_disconnected"
    assert PRIVATE not in json.dumps([events, diagnostic])


@pytest.mark.parametrize("proposal,reason,expected", [
    (None, "planner_unavailable", True),
    (None, "planner_timeout", True),
    (None, "request_limit", True),
    (None, None, False),
    (None, "cancelled", False),
    ("not JSON", "planner_unavailable", False),
    ({"records": [], "exposure_contexts": []}, "planner_unavailable", False),
])
def test_risk_recovery_preserves_qualified_quotation_but_never_invents_fx_allocation(
        risk_environment, monkeypatch, proposal, reason, expected):
    _store, inventory, inputs = risk_environment
    full, window, candidate, _proposal = exposure_fixture(FX_PASSAGE)
    candidate.update(has_open_position=True, stock_market="YAHOO", currency="USD",
        issuer_identity_verified=True, missing_fields=["fx"], requested_fields=["fx"])
    inventory[:] = [deepcopy(candidate)]
    candidate["identity_token"] = inputs.identity(candidate)
    candidate["expected_revision"] = inputs.read(candidate)["revision"]
    research = RiskEvidenceResearch(inputs, lambda: {})
    monkeypatch.setattr(research, "_context", lambda selected, identifier: selected)
    # The unchanged quotation validator receives the independent immutable
    # source/window fixture; no source interpretation is mocked.
    source_records = extract_risk_records(full, candidate)
    monkeypatch.setattr(research, "_parsed_source", lambda *_args: (full, source_records, []))
    result = research.finalize([], "synthetic-owner", "synthetic-request", proposal=proposal,
        candidates={candidate["security_key"]: candidate}, evidence_by_key={candidate["security_key"]: [window]},
        context_recovery_reason=reason)
    readback = inputs.read(candidate)
    facts = [fact for fact in readback.get("company_facts", []) if fact.get("fact_type") == "reported_exposure_context"]
    assert bool(facts) is expected
    assert readback.get("currency_exposures") is None
    assert readback.get("country", {}).get("country_code") is None
    if expected:
        fact, = facts
        assert fact["evidence_quote"] == FX_PASSAGE
        assert fact["verification_scope"] == "quotation_only"
        assert fact["model_eligibility"] == "descriptive_only"
        assert fact["report_period_end"] == "2025-12-31"
        assert result[0]["field_states"]["fx"]["reason_code"] == "descriptive_facts_not_model_allocation"


@pytest.mark.parametrize("reverse", [False, True])
def test_recovery_cap_does_not_drop_already_read_monetary_table_behind_earlier_prose(
        risk_environment, monkeypatch, reverse):
    _store, inventory, inputs = risk_environment
    prose = "\n\n".join(
        "Our investment assets are denominated mainly in U.S. dollars, but some investments and currency hedges use Euros. "
        "Foreign currency gains and losses affect our operations. Disclosure " + str(index) + ". "
        + "Additional operating detail. " * 70 for index in range(6))
    table = (
        "The following table sets forth our consolidated balance sheet exposure with respect to change in foreign "
        "currency exchange rates as of December 31, 2025.\n"
        "Currency Current Monetary Assets (Liabilities)-Net\n(dollars in thousands)\n"
        "NIS 310\nEURO 1,815\nRomanian RON 110\nOther non-dollar currencies 13\n2,248")
    full, first, candidate, _proposal = exposure_fixture(prose + "\n\n" + table)
    split = full["text"].index(table)
    first.update(text=full["text"][:split], document_window={"start": 0, "end": split}, evidence_id="early-prose")
    second = {**full, "text": full["text"][split:], "document_window": {"start": split, "end": len(full["text"])},
        "evidence_id": "late-table"}
    candidate.update(has_open_position=True, stock_market="YAHOO", currency="USD", issuer_identity_verified=True,
        missing_fields=["fx"], requested_fields=["fx"])
    inventory[:] = [deepcopy(candidate)]
    candidate["identity_token"] = inputs.identity(candidate)
    candidate["expected_revision"] = inputs.read(candidate)["revision"]
    research = RiskEvidenceResearch(inputs, lambda: {})
    monkeypatch.setattr(research, "_context", lambda selected, identifier: selected)
    source_records = extract_risk_records(full, candidate)
    monkeypatch.setattr(research, "_parsed_source", lambda *_args: (full, source_records, []))
    windows = [second, first] if reverse else [first, second]
    research.finalize([], "synthetic-owner", "synthetic-request", proposal=None,
        candidates={candidate["security_key"]: candidate}, evidence_by_key={candidate["security_key"]: windows},
        context_recovery_reason="planner_unavailable")
    readback = inputs.read(candidate)
    facts = [fact for fact in readback["company_facts"] if fact.get("fact_type") == "reported_exposure_context"]
    ids = [fact["record_id"] for fact in facts]
    assert len(ids) == len(set(ids)) <= 6
    retained = [fact for fact in facts if all(value in fact["evidence_quote"] for value in ("310", "1,815", "110", "13"))]
    assert retained, "The cap must rank already-read evidence across windows rather than discard the later monetary table"
    for fact in retained:
        assert "December 31, 2025" in fact["evidence_quote"] and "dollars in thousands" in fact["evidence_quote"]
        assert fact["verification_scope"] == "quotation_only" and fact["model_eligibility"] == "descriptive_only"
        assert fact["report_period_end"] == "2025-12-31"
    assert readback["currency_exposures"] is None


def cold_discovery(risk_environment, monkeypatch, *, limit=8, conflict=False, market="NASDAQ"):
    _store, inventory, inputs = risk_environment
    inventory[0]["stock_market"] = market
    inventory[0]["security_key"] = "FDUS|" + market + "|USD"
    requests = []

    def public(request):
        requests.append(str(request.url))
        assert "authorization" not in request.headers
        if str(request.url) == SEC_TICKERS:
            return httpx.Response(200, json={"fields": ["cik", "name", "ticker", "exchange"],
                "data": [[1513363, "Fidus Investment Corp", "FDUS", "Nasdaq"]]})
        assert str(request.url) == "https://data.sec.gov/submissions/CIK0001513363.json"
        return httpx.Response(200, json={"cik": 1513363, "name": "Fidus Investment Corp", "tickers": ["FDUS"],
            "exchanges": ["Nasdaq"], "addresses": {"business": {"stateOrCountry": "IL"}},
            "sic": "6799", "sicDescription": "Investors, nec", "filings": {"recent": {
                "accessionNumber": ["0001513363-26-000001"], "form": ["10-K"],
                "primaryDocument": ["annual.htm"], "reportDate": ["2025-12-31"], "filingDate": ["2026-03-01"]}}})

    research = RiskEvidenceResearch(inputs, lambda: {}, api_sources=PublicRiskAPIs(transport=httpx.MockTransport(public)))
    selected = research.candidates()["items"][0]
    selected["_request_id"] = "synthetic-cold-discovery"
    if conflict:
        selected["researched_issuer_id"] = "sec:9999999"
    session = ResearchSession({}, WebRequestBudget(limit=limit))
    research._sessions[selected["_request_id"]] = session
    monkeypatch.setattr(inputs, "publish_evidence", lambda *_args, **_kwargs: pytest.fail("Discovery must not publish any facts"))
    return inputs, research, selected, session, requests


def test_initial_hints_are_network_free_and_explicit_discovery_is_counted_once_without_publication(
        risk_environment, monkeypatch):
    inputs, research, selected, session, requests = cold_discovery(risk_environment, monkeypatch)
    hints = research.research_tool(selected, "discover", {})
    assert requests == [] and session.budget.used == hints["web_requests"] == 0
    assert not research._context(selected).get("_sec_prerequisites_checked")
    result = research.research_tool(selected, "discover", {"_resolve_prerequisites": True})
    assert len(requests) == result["web_requests"] == session.budget.used == 2
    assert result["issuer_identity"] == {"issuer_id": "sec:1513363", "issuer_name": "Fidus Investment Corp"}
    context = research._context(selected)
    assert {record["field"] for record in context["source_evidence"]} == {"issuer_id", "issuer_name", "filing_sources"}
    assert inputs.evidence(selected) == {}
    assert any(row["url"].endswith("/000151336326000001/annual.htm") for row in result["sources"])
    research.research_tool(selected, "discover", {"_resolve_prerequisites": True})
    assert len(requests) == session.budget.used == 2


def test_prerequisite_reads_stop_at_existing_public_budget_without_partial_identity(
        risk_environment, monkeypatch):
    inputs, research, selected, session, requests = cold_discovery(risk_environment, monkeypatch, limit=1)
    result = research.research_tool(selected, "discover", {"_resolve_prerequisites": True})
    assert result["source_status"] == "request_limit"
    assert len(requests) == session.budget.used == result["web_requests"] == 1
    assert not research._context(selected).get("researched_issuer_id")
    assert not research._context(selected).get("source_evidence")
    assert inputs.evidence(selected) == {}


def test_new_sec_identity_cannot_replace_an_existing_different_request_identity(
        risk_environment, monkeypatch):
    _inputs, research, selected, session, requests = cold_discovery(risk_environment, monkeypatch, conflict=True)
    result = research.research_tool(selected, "discover", {"_resolve_prerequisites": True})
    assert result["source_status"] == "source_identity_unavailable"
    assert research._context(selected)["researched_issuer_id"] == "sec:9999999"
    assert not research._context(selected).get("source_evidence")
    assert len(requests) == session.budget.used == 2


@pytest.mark.parametrize("market", ["TASE", "MANUAL"])
def test_sec_bootstrap_never_extends_to_unapproved_security_markets(risk_environment, monkeypatch, market):
    _inputs, research, selected, session, requests = cold_discovery(risk_environment, monkeypatch, market=market)
    research.research_tool(selected, "discover", {"_resolve_prerequisites": True})
    assert requests == [] and session.budget.used == 0


def test_only_authenticated_discovery_adds_private_trigger_and_keeps_the_live_tool_contract(
        risk_environment, monkeypatch):
    _inputs, research, selected, session, requests = cold_discovery(risk_environment, monkeypatch)
    research.research_tool(selected, "discover", {})
    assert requests == [] and session.budget.used == 0
    app = FastAPI()

    @app.middleware("http")
    async def authenticate(request, call_next):
        if request.headers.get("Authorization") != "Bearer synthetic-owner":
            return JSONResponse({"detail": "authentication_required"}, 401)
        request.state.auth_user = {"id": "synthetic-owner", "role": "Operator"}
        return await call_next(request)

    settings = assistant_settings({"llm": {"enabled": True, "provider": "openai",
        "base_url": "https://unused.invalid", "api_key": "synthetic", "model": "synthetic"}})
    manager = research.manager(app, lambda: settings)
    manager._worker_factory = DeferredWorker
    app.include_router(manager.router())
    started = manager.start("synthetic-owner", {}, "en")
    identifier = started["request_id"]
    job = manager._jobs[identifier]
    job.update(status="running", _candidates={selected["security_key"]: deepcopy(selected)})
    research._sessions[identifier] = session
    public_arguments = {"request_id": identifier, "security_key": selected["security_key"]}
    path = CHILD_PREFIX + "/web/discover"
    assert TestClient(app).get(path, params=public_arguments).status_code == 401
    assert requests == []
    result = manager._request(identifier, {"Authorization": "Bearer synthetic-owner"}, "GET", path, params=public_arguments)
    assert result["issuer_identity"]["issuer_id"] == "sec:1513363"
    assert result["web_requests"] == session.budget.used == job["counts"]["web_requests"] == 2
    assert job["counts"]["rest_requests"] == 1 and len(requests) == 2
    schema = manager._web_catalog["discover_security_sources"]["parameters"]
    assert set(schema["properties"]) == {"security_key"}
    from app.assistant_rest import validate_arguments
    with pytest.raises(AssistantError):
        validate_arguments({"security_key": selected["security_key"], "_resolve_prerequisites": True}, schema)


def test_discovery_route_enforces_owner_role_active_selection_and_existing_rest_budget():
    app = FastAPI()
    users = {"owner": {"id": "owner", "role": "Operator"}, "other": {"id": "other", "role": "Operator"},
        "viewer": {"id": "owner", "role": "Viewer"}}

    @app.middleware("http")
    async def authenticate(request, call_next):
        owner = users.get(request.headers.get("Authorization", "").removeprefix("Bearer "))
        if owner is None:
            return JSONResponse({"detail": "authentication_required"}, 401)
        request.state.auth_user = owner
        return await call_next(request)

    calls = []
    def discover(candidate, action, arguments):
        calls.append((candidate["security_key"], action, arguments))
        return {"sources": [], "evidence": [], "source_status": "sources_found", "web_requests": 2}

    settings = assistant_settings({"llm": {"enabled": True, "provider": "openai",
        "base_url": "https://unused.invalid", "api_key": "synthetic", "model": "synthetic"}})
    manager = EnrichmentJobs(app, lambda: settings, candidate_reader=lambda: {"items": [deepcopy(CANDIDATE)]},
        security_fetcher=lambda *_: {}, outcome_reader=lambda: [], outcome_writer=lambda rows, *_args, **_kwargs: rows,
        research_tool_fetcher=discover, discovery_tool=True, worker_factory=DeferredWorker)
    app.include_router(manager.router())
    started = manager.start("owner", {}, "en")
    job = manager._jobs[started["request_id"]]
    job.update(status="running", _candidates={CANDIDATE["security_key"]: deepcopy(CANDIDATE)})
    params = {"request_id": started["request_id"], "security_key": CANDIDATE["security_key"]}
    client = TestClient(app)
    path = PREFIX + "/web/discover"
    assert client.get(path, params=params).status_code == 401
    assert client.get(path, params=params, headers={"Authorization": "Bearer other"}).status_code == 404
    assert client.get(path, params=params, headers={"Authorization": "Bearer viewer"}).status_code == 403
    headers = {"Authorization": "Bearer owner"}
    assert client.get(path, params={**params, "security_key": "UNSELECTED|NASDAQ|USD"}, headers=headers).status_code == 422
    assert calls == []
    assert client.get(path, params=params, headers=headers).status_code == 200
    assert client.get(path, params=params, headers=headers).status_code == 200
    assert len(calls) == 1 and calls[0][1:] == ("discover", {"_resolve_prerequisites": True})
    job["counts"]["rest_requests"] = job["counts"]["max_rest_requests"]
    with pytest.raises(RestError) as error:
        manager._request(started["request_id"], headers, "GET", path, params=params)
    assert error.value.code == "request_limit" and len(calls) == 1
    job["status"] = "completed"
    assert client.get(path, params=params, headers=headers).status_code == 422
    assert len(calls) == 1
