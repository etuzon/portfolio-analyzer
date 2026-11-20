"""Risk conversations keep scope/history and offer review-only local values."""
from copy import deepcopy
from datetime import date
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import main
from app.assistant_chats import AssistantChats, ChatError
from app.auth import AuthStore
from app.config import AppConfig
from app.llm_assistant import PortfolioAssistant, AssistantError, assistant_settings
from app.risk_chat import validate_context, sanitize_fields, prepare_evidence


def context(**changes):
    return {"kind": "funding", "account_id": "account-a", "security_key": "", "scenario": "",
            "as_of": date.today().isoformat(), "base_currency": "USD", "summary": "Unknown annual borrowing rate",
            "selection": {"threshold_pct": 20, "horizon_days": 365, "loss_definition": "drawdown"}, **changes}


@pytest.mark.parametrize("changes", [
    {"kind": "execute"}, {"base_currency": "usd"}, {"as_of": "20/11/2026"}, {"as_of": "2026-02-30"},
    {"account_id": 5}, {"account_id": ""}, {"security_key": "x" * 501}, {"summary": "x" * 4001},
    {"kind": "company", "security_key": ""}, {"selection": {}},
    {"selection": {"threshold_pct": True, "horizon_days": 365, "loss_definition": "drawdown"}},
    {"selection": {"threshold_pct": float("nan"), "horizon_days": 365, "loss_definition": "drawdown"}},
    {"selection": {"threshold_pct": 20, "horizon_days": 3.5, "loss_definition": "drawdown"}},
    {"selection": {"threshold_pct": 20, "horizon_days": 0, "loss_definition": "drawdown"}},
    {"selection": {"threshold_pct": 20, "horizon_days": 1828, "loss_definition": "drawdown"}},
    {"selection": {"threshold_pct": 20, "horizon_days": 365, "loss_definition": "future_probability"}},
    {"save": True}, {"account_id": "a\x00b"},
])
def test_invalid_scope_cannot_reach_model(changes):
    with pytest.raises((ValueError, TypeError)):
        validate_context(context(**changes))


def test_context_and_review_fields_keep_zero_percent_and_identity_boundaries():
    c = validate_context(context())
    fields = [{"field": "funding.annual_rate", "value": "5"}, {"field": "funding.available_cash", "value": "0"},
              {"field": "funding.account_id", "value": "other"}, {"field": "funding.currency", "value": "EUR"},
              {"field": "company.metrics.cash", "value": "999"}, {"field": "funding.notes", "value": ""}]
    assert sanitize_fields(fields, c) == fields[:2]
    s = context(kind="security", security_key="S|NYSE|USD")
    forbidden = [{"field": "contract." + k, "value": "other"} for k in ["kind", "margin_account_id", "underlying_key", "underlying_currency"]]
    assert sanitize_fields(forbidden, s) == []
    assert sanitize_fields([{"field": "contract.unsettled_pnl", "value": "0"}], s) == [{"field": "contract.unsettled_pnl", "value": "0"}]
    assert sanitize_fields([{"field": "contract.unsettled_pnl", "value": "0"}], {**s, "account_id": ""}) == []
    assert sanitize_fields([{"field": "company.metrics.cash", "value": "100"}], s, {"security": {"company_applicable": False}}) == []
    assert sanitize_fields([{"field": "funding.annual_rate", "value": 5}], c) == []


def test_chat_scope_is_immutable_and_scoped_metadata_survives_reload():
    saved = {}
    chats = AssistantChats(lambda k,d: deepcopy(saved.get(k,d)), lambda k,v: saved.__setitem__(k,deepcopy(v)))
    c = validate_context(context())
    chat = chats.begin("u", None, c)
    fields = [{"field": "funding.annual_rate", "value": "5"}]
    chats.finish("u", chat["id"], "The annual rate is 5%", {"answer": "Review 5%.", "risk_fields": fields})
    chats.end("u")
    restarted = AssistantChats(chats.read, chats.write)
    assert restarted.list("u")["chats"][0]["risk_context"] == c
    assert restarted.get("u",chat["id"])["messages"][-1]["risk_fields"] == fields
    for changed in [context(account_id="other"), context(kind="historical"), context(as_of="2026-01-01")]:
        with pytest.raises(ChatError): restarted.begin("u",chat["id"],validate_context(changed))
    generic = restarted.create("u")["chat"]
    with pytest.raises(ChatError): restarted.begin("u",generic["id"],c)
    with pytest.raises(ChatError): restarted.begin("other",chat["id"],c)
    assert restarted.begin("u",chat["id"])["risk_context"] == c
    restarted.end("u")


@pytest.fixture
def risk_api(tmp_path, monkeypatch):
    from app.local_portfolio import LocalPortfolioStore
    store = LocalPortfolioStore(tmp_path / "risk-chat.sqlite3")
    auth = AuthStore(store.path)
    auth.initialize()
    monkeypatch.setattr(main, "local_store", store)
    monkeypatch.setattr(main, "auth_store", auth)
    monkeypatch.setattr(main, "assistant_chats", AssistantChats(store.get_preference, store.set_preference))
    monkeypatch.setattr(main, "config", AppConfig(raw={"llm": {"enabled": True, "provider": "openai", "api_key": "synthetic-only", "model": "fake", "base_url": "https://never-used.invalid/v1"}}, path=tmp_path / "unused"))
    main._login_failures.clear()
    account = store.save_account({"type": "Investment", "currency": "USD", "account_id": "risk-chat-fixture", "initial_cash": -100,
        "persons": [{"name": "Synthetic Owner", "birth_date": "01/01/1990"}]})
    client = TestClient(main.app, base_url="https://localhost:6443")
    login = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    change = client.post("/api/auth/change-password", headers={"X-CSRF-Token": login.json()["csrf_token"]}, json={"current_password": "admin", "new_password": "Synthetic-Only-Password-2026!", "confirm_password": "Synthetic-Only-Password-2026!"})
    assert change.status_code == 200
    client.headers["X-CSRF-Token"] = change.json()["csrf_token"]
    return SimpleNamespace(client=client, account=account, store=store, patch=monkeypatch)


def test_actual_question_reads_scoped_evidence_proposes_without_saving_and_resumes(risk_api):
    env = risk_api
    calls = []
    def model(self, *, messages, tools):
        calls.append(deepcopy(messages))
        assert self.settings["risk_chat"]
        assert self.settings["max_rest_calls"] == 4
        assert env.account["id"] in messages[0]["content"]
        assert '"revision": 0' in messages[0]["content"]
        assert "5% is value '5'" in messages[0]["content"]
        for rule in ["335–395", "550 days", "within 7 days", "within 31 days", "zero denominator", "Negative cash alone", "industrial-company ratios", "not executable depth", "binding_status of unavailable"]:
            assert rule in messages[0]["content"]
        return {"choices": [{"message": {"content": json.dumps({"answer": "Review the annual rate of 5% before saving.", "support_status": "answered", "risk_fields": [{"field": "funding.annual_rate", "value": "5"}, {"field": "funding.account_id", "value": "intruder"}]})}}]}
    env.patch.setattr(PortfolioAssistant, "_call_provider", model)
    before = env.store.change_token()
    scoped = context(account_id=env.account["id"])
    first = env.client.post("/api/assistant/questions", json={"prompt": "My annual borrowing rate is 5%", "risk_context": scoped, "language": "en"})
    assert first.status_code == 200, first.text
    result = first.json()
    assert result["risk_fields"] == [{"field": "funding.annual_rate", "value": "5"}]
    assert result["rest_requests"] == 1
    assert result["tool_calls"][0]["tool"] == "get_financial_risk_funding"
    assert result["chat"]["risk_context"] == scoped
    assert result["chat"]["messages"][-1]["risk_fields"] == result["risk_fields"]
    assert env.client.get('/api/financial-risk/funding',params={"account_id":env.account["id"]}).json()["revision"] == 0
    assert env.store.change_token() == before
    second = env.client.post("/api/assistant/questions",json={"prompt":"What is still unknown?","chat_id":result["chat"]["id"],"language":"en"})
    assert second.status_code == 200
    assert len(calls) == 2 and any(m.get("content")=="My annual borrowing rate is 5%" for m in calls[-1])
    changed = env.client.post("/api/assistant/questions",json={"prompt":"Change scope","chat_id":result["chat"]["id"],"risk_context":{**scoped,"account_id":"other"}})
    assert changed.status_code == 400
    assert len(calls) == 2


def test_invalid_or_provider_failed_risk_chat_does_not_evict_or_save(risk_api):
    env = risk_api
    env.client.put('/api/settings/assistant',json={"max_chats":1})
    existing = env.client.post('/api/assistant/chats').json()["chat"]["id"]
    def failed(*a, **kw): raise AssistantError("Unavailable",code="ai_provider_unavailable")
    env.patch.setattr(PortfolioAssistant,"_call_provider",failed)
    bad = env.client.post('/api/assistant/questions',json={"prompt":"Explain","risk_context":context(account_id=env.account["id"],selection={})})
    assert bad.status_code == 400
    response = env.client.post('/api/assistant/questions',json={"prompt":"Explain","risk_context":context(account_id=env.account["id"])})
    assert response.status_code == 503
    assert env.client.get('/api/assistant/chats').json()["chats"][0]["id"] == existing
    assert env.client.get(f'/api/assistant/chats/{existing}').json()["messages"] == []
    assert env.client.post('/api/assistant/chats').status_code == 200


def test_scope_identity_failure_is_not_saved_and_csrf_still_applies(risk_api):
    env = risk_api
    env.patch.setattr(PortfolioAssistant,"_call_provider",lambda *a,**k: pytest.fail("Invalid identity must not reach model"))
    response=env.client.post('/api/assistant/questions',json={"prompt":"Explain","risk_context":context(account_id="not-an-account")})
    assert response.status_code == 502
    assert env.client.get('/api/assistant/chats').json()["chats"] == []
    env.client.headers.pop('X-CSRF-Token')
    assert env.client.post('/api/assistant/questions',json={"prompt":"Explain","risk_context":context(account_id=env.account["id"])}).status_code == 403


def test_bridge_risk_schema_is_separate_from_generic_and_research():
    from app.codex_bridge import decision_schema,decision_response,CodexBridgeError
    generic = decision_schema([])
    assert "risk_fields" not in generic["properties"]
    assert "risk_fields" not in decision_schema([],research=True)["properties"]
    scoped = decision_schema([],risk_chat=True)
    assert "risk_fields" in scoped["required"]
    reply={"action":"answer","answer":"Review inputs","support_status":"answered","risk_fields":[{"field":"funding.annual_rate","value":"5"}]}
    assert decision_response(reply,[],risk_chat=True)["choices"][0]["message"]["risk_fields"] == reply["risk_fields"]
    with pytest.raises(CodexBridgeError): decision_response({**reply,"risk_fields":[{"field":"x","value":5}]},[],risk_chat=True)


def test_exact_security_and_account_membership_is_checked_through_authenticated_routes(risk_api):
    env = risk_api
    candidate = {"security_key":"QA|MANUAL|USD","symbol":"QA","stock_market":"MANUAL","currency":"USD","asset_class":"EQUITY"}
    env.patch.setattr(main.financial_risk_inputs,"_inventory",lambda:[candidate])
    env.patch.setattr(main.financial_risk_inputs,"_annual_rows",lambda *a,**k:[])
    current = {"items":[{"holding":{"account_id":env.account["id"],"symbol":"QA"},"financial_risk":{"security_key":candidate["security_key"]}}],"transactions":[]}
    env.patch.setattr(main,"_risk_history_inputs",lambda *a,**k:deepcopy(current))
    requests = []
    def model(self,**kwargs):
        requests.append(kwargs)
        assert self.settings['max_rest_calls'] == 2
        return {"choices":[{"message":{"content":json.dumps({"answer":"Current registered security context is available.","support_status":"answered","risk_fields":[]})}}]}
    env.patch.setattr(PortfolioAssistant,"_call_provider",model)
    c = context(kind="security",security_key=candidate["security_key"],account_id=env.account["id"])
    response = env.client.post('/api/assistant/questions',json={"prompt":"What is unknown?","risk_context":c})
    assert response.status_code == 200,response.text
    assert response.json()['rest_requests'] == 3
    assert len(requests)==1
    current['items'][0]['holding']['account_id']='other-account'
    wrong = env.client.post('/api/assistant/questions',json={"prompt":"What is unknown?","risk_context":c})
    assert wrong.status_code == 502
    assert len(requests)==1
    assert len(env.client.get('/api/assistant/chats').json()['chats'])==1


def test_low_rest_budget_fails_safely_before_model_without_escalation(risk_api):
    env=risk_api
    candidate={"security_key":"QA|MANUAL|USD","symbol":"QA","stock_market":"MANUAL","currency":"USD","asset_class":"EQUITY"}
    env.patch.setattr(main.financial_risk_inputs,"_inventory",lambda:[candidate])
    env.patch.setattr(main.financial_risk_inputs,"_annual_rows",lambda *a,**k:[])
    env.patch.setattr(main,"config",AppConfig(raw={"llm":{"enabled":True,"provider":"openai","api_key":"synthetic","model":"fake","base_url":"https://never.invalid","max_rest_calls":1}},path=env.store.path.parent/'unused'))
    env.patch.setattr(PortfolioAssistant,"_call_provider",lambda *a,**k:pytest.fail('No model call after exhausted identity budget'))
    response=env.client.post('/api/assistant/questions',json={"prompt":"What is unknown?","risk_context":context(kind="security",security_key=candidate["security_key"],account_id=env.account["id"])})
    assert response.status_code==400
    assert response.json()['detail']['code']=='assistant_limit'
    assert env.client.get('/api/assistant/chats').json()['chats']==[]
