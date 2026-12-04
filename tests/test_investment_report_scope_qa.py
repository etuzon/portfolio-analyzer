"""Authenticated report scope with disposable accounts and real PDF output."""
import asyncio
import json
from io import BytesIO

import pytest
from fastapi import FastAPI
from pypdf import PdfReader

from app import main
from app.mcp_server import create_portfolio_mcp_server
from test_account_cash_update_qa import browser_wait, cash_browser_document, enter
from test_auth import _auth_environment, _change_password, _client, _login
from test_mcp_server import _mcp_client
from test_native_account_history_qa import chromium


PERIOD = {"date_from": "2026-10-01", "date_to": "2026-10-02"}
ACCOUNT_LABELS = ("Fixture Broker", "Fixture Bank", "Fixture Savings", "Fixture Equity Plan")
TYPES = ("Investment", "Bank", "Long-Term Savings", "ESOP")
PASSWORD = "Scope-QA-Fixture-Password"


def payload(response):
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def report_accounts(tmp_path, monkeypatch):
    auth = _auth_environment(tmp_path, monkeypatch)
    monkeypatch.setattr(main, "portfolio_payload", lambda **_options: {"items": []})
    monkeypatch.setattr(main, "_cached_period_closes", lambda *_args: {})
    client = _client()
    session = _change_password(client, _login(client), "admin", PASSWORD)
    client.headers["X-CSRF-Token"] = session["csrf_token"]

    owner = payload(client.post("/api/local/family-members", json={
        "first_name": "Scope", "last_name": "Tester", "birth_date": "01/01/1990",
    }))
    accounts = {}
    for index, (account_type, label) in enumerate(zip(TYPES, ACCOUNT_LABELS), start=1):
        balance = index * 1000
        account = payload(client.post("/api/local/accounts", json={
            "type": account_type, "location": "USA", "currency": "USD",
            "username": label, "initial_cash": balance, "persons": [owner],
        }))
        accounts[account_type] = account["id"]
        payload(client.post("/api/local/account-snapshots", json={
            "account_id": account["id"], "snapshot_date": PERIOD["date_to"],
            "cash": balance, "value": balance,
        }))
    for account_type, symbol in [("Investment", "QAIBROKER"), ("Bank", "QAIBANK")]:
        payload(client.post("/api/local/securities", json={
            "account_db_id": accounts[account_type], "action": "BUY", "symbol": symbol,
            "stock_market": "NYSE", "asset_class": "EQUITY", "currency": "USD",
            "quantity": 2, "price_input": 25, "trade_date": "2026-09-29", "allow_manual": True,
        }))
        payload(client.post("/api/local/prices", json={
            "symbol": symbol, "stock_market": "NYSE", "asset_class": "EQUITY",
            "location": "USA", "currency": "USD", "price_input": 50, "price_date": "2026-10-02",
        }))
    payload(client.post("/api/local/funds", json={
        "account_id": accounts["Long-Term Savings"], "fund_name": "Fixture Pension Fund",
        "pension_id": "PENSION-QA", "amount": 7000,
    }))
    return client, accounts, auth


def assert_investment_report(report, investment_id):
    assert [account["id"] for account in report["account_details"]] == [investment_id]
    assert report["scope"]["account_type"] == "Investment"
    assert (report["accounts"], report["holdings"], report["cash"], report["securities_value"], report["value"]) == (1, 1, 950, 100, 1050)
    assert report["by_type"] == {"Investment": 1050}
    assert report["funds"]["count"] == 0
    assert [holding["symbol"] for holding in report["account_details"][0]["holdings"]] == ["QAIBROKER"]


def pdf_text(response):
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    return "\n".join(page.extract_text() for page in PdfReader(BytesIO(response.content)).pages)


def test_authenticated_legacy_report_scope_cannot_add_noninvestment_accounts(report_accounts):
    client, accounts, _ = report_accounts
    investment_id = accounts["Investment"]
    for account_type in ("", "Bank", "Long-Term Savings", "ESOP", "dashboard_accounts"):
        filters = {**PERIOD, "account_type": account_type}
        assert_investment_report(payload(client.get("/api/local/reports", params=filters)), investment_id)
        view = payload(client.get("/api/local/report-view", params=filters))
        assert_investment_report(view["report"], investment_id)
        assert [item["account_id"] for item in view["report"]["performance"]["accounts"]] == [investment_id]
        assert [item["account"]["id"] for item in view["trend"]["accounts"]] == [investment_id]
        assert [item["account_db_id"] for item in view["snapshots"]["items"]] == [investment_id]
        pdf = pdf_text(client.get("/api/local/reports.pdf", params=filters))
        assert all(value in pdf for value in (ACCOUNT_LABELS[0], "QAIBROKER", "01/10/2026", "02/10/2026"))
        assert all(value not in pdf for value in (*ACCOUNT_LABELS[1:], "QAIBANK", "Fixture Pension Fund"))

    for account_type in TYPES[1:]:
        account_id = accounts[account_type]
        filters = {**PERIOD, "account_type": account_type, "account_id": account_id}
        assert payload(client.get("/api/local/reports", params=filters))["accounts"] == 0
        view = payload(client.get("/api/local/report-view", params=filters))
        assert view["report"]["account_details"] == view["report"]["performance"]["accounts"] == []
        assert view["trend"]["accounts"] == view["snapshots"]["items"] == []
        pdf = pdf_text(client.get("/api/local/reports.pdf", params=filters))
        assert "No accounts match the selected report filters." in pdf
        assert account_id not in pdf
        assert all(label not in pdf for label in ACCOUNT_LABELS)

    general_accounts = payload(client.get("/api/local/accounts"))
    assert {account["id"] for account in general_accounts["items"]} == set(accounts.values())
    bank_trend = payload(client.get("/api/local/account-trends", params={**PERIOD, "account_type": "Bank"}))
    assert [item["account"]["id"] for item in bank_trend["accounts"]] == [accounts["Bank"]]


def test_report_history_capture_only_writes_investment_accounts(report_accounts):
    client, accounts, _ = report_accounts
    capture_date = "2026-10-03"
    capture = payload(client.post("/api/local/account-snapshots/capture", json={
        "snapshot_date": capture_date, "investment_only": True,
    }))
    assert capture["snapshots"] == 1
    same_day = {"date_from": capture_date, "date_to": capture_date}
    snapshots = payload(client.get("/api/local/account-snapshots", params=same_day))
    assert [item["account_db_id"] for item in snapshots["items"]] == [accounts["Investment"]]


def test_authenticated_mcp_portfolio_report_preserves_separate_account_tools(report_accounts, monkeypatch):
    client, accounts, auth = report_accounts
    payload(client.put("/api/settings/mcp-access", json={"mode": "read_only"}))
    token = payload(client.post("/api/auth/token", json={
        "username": "admin", "password": PASSWORD, "service": "mcp",
    }))["access_token"]

    server = create_portfolio_mcp_server(lambda: auth, lambda: main.local_store, lambda: None, main._with_local_valuation)
    app = FastAPI()
    app.mount("/mcp", server.streamable_http_app(streamable_http_path="/", json_response=True, stateless_http=True))
    monkeypatch.setattr(main, "app", app)

    async def scenario():
        async with server.session_manager.run():
            async with _mcp_client(token) as mcp:
                result = await mcp.call_tool("get_portfolio_report", {})
                assert not result.is_error, result.content
                assert_investment_report(result.structured_content, accounts["Investment"])
                stale = await mcp.call_tool("get_portfolio_report", {"account_type": "Bank"})
                if not stale.is_error:
                    assert_investment_report(stale.structured_content, accounts["Investment"])
                empty = await mcp.call_tool("get_portfolio_report", {"account_id": accounts["Bank"]})
                assert not empty.is_error and empty.structured_content["accounts"] == 0
                bank = await mcp.call_tool("list_portfolio_accounts", {"account_type": "Bank"})
                assert not bank.is_error
                assert [account["id"] for account in bank.structured_content["items"]] == [accounts["Bank"]]

    asyncio.run(scenario())


@pytest.mark.parametrize("width,language", [(390, "he"), (1440, "en")])
def test_sidebar_report_in_chromium(report_accounts, tmp_path, chromium, width, language):
    client, accounts, _ = report_accounts
    evidence = {
        "accounts": payload(client.get("/api/local/accounts")),
        "report": payload(client.get("/api/local/report-view", params=PERIOD)),
        "empty": payload(client.get("/api/local/report-view", params={**PERIOD, "location": "Missing location"})),
    }
    command, evaluate = chromium
    fixture = cash_browser_document(tmp_path, language)
    script = tmp_path / "cash-app.js"
    script.write_text(script.read_text().replace("loadReports=async()=>{};", "").replace(
        "loadLocalAccounts=async()=>{qa.refreshes++;};", "",
    ))
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 850, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": fixture.as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate("qa.evidence=" + json.dumps(evidence))
    evaluate("""
      api=async path=>{
        const {pathname,searchParams}=new URL(path,'https://localhost');
        if(pathname==='/api/local/accounts') return qa.evidence.accounts;
        if(pathname==='/api/local/report-view') {
          qa.reportQuery=Object.fromEntries(searchParams);
          return qa.reportQuery.location ? qa.evidence.empty : qa.evidence.report;
        }
        return {items:[]};
      };
      setDateField('reportFrom','2026-10-01');setDateField('reportTo','2026-10-02');
      const menuToggle=$('navigationToggle');if(menuToggle.getClientRects().length) menuToggle.click();
      const reportLink=document.querySelector('[data-modal="reportsModal"]');
      const group=reportLink.closest('details');if(group) group.open=true;
      reportLink.focus();
    """)
    enter(command)
    browser_wait(evaluate, "!$('reportsModal').hidden && $('reportsDetails').innerText.includes('QAIBROKER')")
    investment_id = accounts["Investment"]
    for selector in ("reportAccount", "historyAccount"):
        assert evaluate(f"[...$('{selector}').options].map(option=>option.value)") == ["", investment_id]
    assert evaluate("$('reportAccountType')===null")
    assert evaluate("qa.reportQuery.date_from") == PERIOD["date_from"]
    assert evaluate("qa.reportQuery.date_to") == PERIOD["date_to"]
    report_text = evaluate("$('reportsModal').textContent")
    assert all(label not in report_text for label in (*ACCOUNT_LABELS[1:], "QAIBANK", "Fixture Pension Fund"))
    assert evaluate("""[...document.querySelectorAll('.report-controls>*, .report-history-controls>*')].every(node=>{
      const r=node.getBoundingClientRect();return r.width>0&&r.left>=-1&&r.right<=innerWidth+1;
    })""")
    evaluate("$('reportLocation').value='Missing location';$('loadReports').focus()")
    enter(command)
    browser_wait(evaluate, "!!$('reportsDetails').querySelector('.report-empty-state')")
    assert "All account categories" not in evaluate("$('reportsDetails').innerText")
    assert not evaluate("qa.errors")
