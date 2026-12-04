"""Independent browser and transfer checks for cash activity and period reports."""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app import main
from test_account_cash_update_qa import browser_wait, cash_browser_document, cash_env, chromium, context, enter, path
from test_auth import _change_password, _login
from test_native_account_history_qa import account


@pytest.mark.parametrize("width,language", [(390, "he"), (1440, "en")])
def test_dated_cash_transfer_and_legacy_classification(tmp_path, chromium, width, language):
    command, evaluate = chromium
    fixture = cash_browser_document(tmp_path, language)
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 800, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": fixture.as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate(r"""
state.localAccounts.push(
  {id:'qa-receiver',username:'Synthetic Receiver',type:'Bank',currency:'ILS',initial_cash:0,persons:[]},
  {id:'qa-same',username:'Synthetic Same Currency',type:'Investment',currency:'USD',initial_cash:0,persons:[]}
);
qa.writes=[];
qa.initialApi=api;
qa.legacy={id:'qa-legacy',account_id:'qa-dollar',date:'2026-11-06',currency:'USD',delta:-200,action:'balance_update',note_revision:'legacy-revision'};
api=async(path,options={})=>{
  if(path.endsWith('/classification')){
    const data=JSON.parse(options.body);qa.classification=data;
    qa.legacy={...qa.legacy,classified_action:data.action,note_revision:'classified-revision'};
    return qa.legacy;
  }
  if(path.endsWith('/cash-updates'))return {items:[qa.legacy]};
  if(path.includes('/qa-receiver/')||path.includes('/qa-same/')){
    qa.destinations=(qa.destinations||[]).concat(path);
    const receiver=path.includes('/qa-receiver/');
    return {account_id:receiver?'qa-receiver':'qa-same',currency:receiver?'ILS':'USD',cash:0,available:true,effective_date:'2026-11-06',cash_revision:receiver?'receiver-revision':'same-revision'};
  }
  if(options.method==='POST'){
    const data=JSON.parse(options.body);qa.writes.push(data);
    if(qa.writes.length===1)throw new Error('Synthetic network interruption');
    return {account_id:'qa-dollar',currency:'USD',cash:675,available:true,effective_date:'2026-11-06',cash_revision:'updated',adjusted:true};
  }
  return qa.initialApi(path,options);
};
qa.select=(id,value)=>{$(id).value=value;$(id).dispatchEvent(new Event('change',{bubbles:true}));};
qa.input=(id,value)=>{$(id).value=value;$(id).dispatchEvent(new Event('input',{bubbles:true}));};
$('qa-cash-trigger').click();
""")
    browser_wait(evaluate, "!$('accountCashAction').disabled")
    assert evaluate("$('accountCashTarget').value") == "800"
    assert evaluate("$('accountCashDate').readOnly") is True
    evaluate("qa.select('accountCashAction','transfer');")
    assert evaluate("[...$('accountCashDestination').options].map(option=>option.value)") == ["", "qa-receiver", "qa-same"]
    assert evaluate("$('accountCashTransferFields').hidden") is False
    assert evaluate("$('accountCashDate').readOnly") is False
    evaluate("qa.select('accountCashDestination','qa-same');")
    browser_wait(evaluate, "state.accountCash.destinationContext?.currency", "USD")
    assert evaluate("$('accountCashReceivedField').hidden") is True
    evaluate("qa.select('accountCashDestination','qa-receiver');")
    browser_wait(evaluate, "state.accountCash.destinationContext?.currency", "ILS")
    assert evaluate("$('accountCashReceivedField').hidden") is False
    evaluate("qa.input('accountCashTarget','125');qa.input('accountCashDate','07/11/2026');")
    assert evaluate("$('accountCashSave').disabled") is True
    evaluate("qa.input('accountCashDate','21/10/2026');")
    assert evaluate("$('accountCashSave').disabled") is True
    evaluate("qa.input('accountCashReceived','437.50');")
    assert evaluate("$('accountCashSave').disabled") is False
    assert evaluate("""['accountCashAction','accountCashDate','accountCashDestination','accountCashReceived'].every(id=>{
      const r=$(id).getBoundingClientRect();return r.width>=120&&r.left>=0&&r.right<=innerWidth;
    })""")
    screenshot = command("Page.captureScreenshot", {"format": "png"})
    (tmp_path / f"transfer-{language}-{width}.png").write_bytes(b64decode(screenshot["data"]))
    evaluate("$('accountCashSave').focus()")
    enter(command)
    browser_wait(evaluate, "qa.writes.length", 1)
    browser_wait(evaluate, "!accountCashSaving()")
    assert evaluate("$('accountCashAction').disabled && $('accountCashReceived').readOnly")
    evaluate("$('accountCashSave').focus()")
    enter(command)
    browser_wait(evaluate, "$('accountCashModal').hidden")
    writes = evaluate("qa.writes")
    assert writes[0] == writes[1]
    assert {key: value for key, value in writes[0].items() if key != "request_id"} == {
        "note": "", "cash_revision": "r1", "action": "transfer", "amount": 125,
        "date": "2026-10-21", "to_account_id": "qa-receiver", "to_cash_revision": "receiver-revision",
        "received_amount": 437.5,
    }
    evaluate("""
$('qa-cash-trigger').click();
$('accountCashHistory').open=true;
""")
    browser_wait(evaluate, "!!document.querySelector('[data-classify-cash]')")
    evaluate("document.querySelector('[data-classify-cash]').click()")
    assert evaluate("[...document.querySelector('[data-cash-classification-input]').options].map(option=>option.value)") == [
        "", "withdrawal", "external_out", "fee", "tax", "investment_expense",
    ]
    evaluate(r"""
const selector=document.querySelector('[data-cash-classification-input]');
selector.value='tax';selector.dispatchEvent(new Event('change',{bubbles:true}));
document.querySelector('[data-save-cash-classification]').click();
""")
    browser_wait(evaluate, "!!qa.classification")
    assert evaluate("qa.classification") == {"action": "tax", "note_revision": "legacy-revision"}
    browser_wait(evaluate, "!!document.querySelector('[data-classify-cash]')")
    if language == "he":
        text = evaluate("$('accountCashModal').textContent")
        for english in ("Transfer to another tracked account", "Tax paid", "Balance adjustment", "Last calendar year"):
            assert english not in text
    evaluate("""
$('accountCashModal').querySelector('button[data-close]').click();
state.auth.user={id:'qa-viewer',role:'Viewer'};
const trigger=document.createElement('button');
trigger.dataset.accountCashHistory='qa-dollar';
$('analyticsBoard').append(trigger);
trigger.click();
""")
    browser_wait(evaluate, "$('accountCashHistory').open")
    browser_wait(evaluate, "!!document.querySelector('[data-cash-history-item]')")
    assert evaluate("$('accountCashForm').hidden") is True
    assert evaluate("!document.querySelector('[data-classify-cash],[data-edit-cash-note]')")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("width,language", [(390, "he"), (1440, "en")])
def test_last_calendar_year_renders_exact_dates_and_currency_fallback(tmp_path, chromium, width, language):
    command, evaluate = chromium
    fixture = cash_browser_document(tmp_path, language)
    script = tmp_path / "cash-app.js"
    script.write_text(script.read_text().replace("loadReports=async()=>{};", ""))
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 850, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": fixture.as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate(r"""
api=async path=>{
  const query=new URL(path,'https://localhost').searchParams;
  qa.reportQuery=Object.fromEntries(query.entries());
  const start=query.get('date_from'),end=query.get('date_to');
  const account={account_id:'qa-dollar',label:'Synthetic Dollar',currency:'USD',opening_value:1000,closing_value:1225,net_flows:200,profit:25,return_percent:2.27,reasons:[]};
  const other={account_id:'qa-receiver',label:'Synthetic Receiver',currency:'ILS',opening_value:400,closing_value:380,net_flows:0,profit:-20,return_percent:-5,reasons:[]};
  const total={currency:'ILS',profit:null,return_percent:null,reasons:['missing_historical_fx']};
  return {report:{accounts:2,holdings:0,performance:{date_from:start,date_to:end,opening_date:(Number(start.slice(0,4))-1)+'-12-31',accounts:[account,other],total,currency_totals:[account,other]}},
          trend:{from:start,to:end,accounts:[]},snapshots:{items:[]}};
};
openModal('reportsModal');
$('reportLastCalendarYear').focus();
""")
    enter(command)
    browser_wait(evaluate, "!!$('reportPerformance').querySelector('table')")
    year = datetime.now(ZoneInfo("Asia/Jerusalem")).year - 1
    query = evaluate("qa.reportQuery")
    assert (query["date_from"], query["date_to"]) == (f"{year}-01-01", f"{year}-12-31")
    text = evaluate("$('reportPerformance').innerText")
    assert all(value in text for value in (f"01/01/{year}", f"31/12/{year}", f"31/12/{year-1}", "25.00", "2.27%", "-5%")), text
    assert evaluate("$('reportPerformance').querySelectorAll('tbody tr').length") == 5
    if language == "he":
        assert all(value not in text for value in ("Period profit", "Historical exchange rates are missing", "Subtotal in")), text
    else:
        assert "historical exchange rates are missing" in text.lower()
    assert evaluate("""(()=>{const r=$('reportPerformance').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth;})()""")
    screenshot = command("Page.captureScreenshot", {"format": "png"})
    (tmp_path / f"period-{language}-{width}.png").write_bytes(b64decode(screenshot["data"]))
    assert evaluate("qa.errors") == []


def test_competing_cash_transfers_to_the_same_receiver_are_atomic(cash_env):
    store, client, first_sender = cash_env
    second_sender = account(store, "Second sender")
    receiver = account(store, "Receiver", initial_cash=0)
    destination_revision = context(client, receiver)["cash_revision"]
    requests = [
        (sender, {
            "action": "transfer", "date": "2025-01-10", "amount": amount,
            "cash_revision": context(client, sender)["cash_revision"], "request_id": str(uuid4()),
            "to_account_id": receiver["id"], "to_cash_revision": destination_revision,
        })
        for sender, amount in ((first_sender, 325), (second_sender, 175))
    ]
    barrier = Barrier(2)

    def transfer(request):
        sender, payload = request
        barrier.wait(timeout=5)
        return sender, payload, client.post(path(sender), json=payload)

    with ThreadPoolExecutor(max_workers=2) as pool:
        attempts = list(pool.map(transfer, requests))
    assert sorted(response.status_code for _, _, response in attempts) == [200, 409]
    winner, winning_payload, saved = next(attempt for attempt in attempts if attempt[2].status_code == 200)
    loser, _, rejected = next(attempt for attempt in attempts if attempt[2].status_code == 409)
    assert rejected.json()["detail"]["reason"] == "transfer_cash_revision_conflict"
    winning_amount = winning_payload["amount"]
    assert context(client, winner)["cash"] == 1000 - winning_amount
    assert context(client, loser)["cash"] == 1000
    assert context(client, receiver)["cash"] == winning_amount

    replay = client.post(path(winner), json=winning_payload)
    assert replay.status_code == 200 and replay.json()["replayed"] is True
    receiver_history = client.get(f"/api/local/accounts/{receiver['id']}/cash-updates").json()["items"]
    assert len(receiver_history) == 1
    assert receiver_history[0]["id"] == saved.json()["to_transaction_id"]
    assert receiver_history[0]["delta"] == winning_amount
    assert receiver_history[0]["counterparty_account_id"] == winner["id"]


@pytest.mark.parametrize("target, classification", [(900, "tax"), (1100, "dividend")])
def test_an_open_cash_form_stays_valid_after_classification(cash_env, target, classification):
    _, client, owner = cash_env
    balance_path = path(owner)
    adjustment = client.post(balance_path, json={
        "target_cash": target, "request_id": str(uuid4()), "cash_revision": context(client, owner)["cash_revision"],
    })
    assert adjustment.status_code == 200, adjustment.text
    open_form = context(client, owner)
    history_path = f"/api/local/accounts/{owner['id']}/cash-updates"
    item = client.get(history_path).json()["items"][0]
    classified = client.put(f"{history_path}/{item['id']}/classification", json={
        "action": classification, "note_revision": item["note_revision"],
    })
    assert classified.status_code == 200, classified.text
    assert classified.json()["delta"] == target - 1000

    movement = {"action": "deposit", "amount": 75, "date": open_form["effective_date"],
                "request_id": str(uuid4()), "cash_revision": open_form["cash_revision"]}
    deposited = client.post(balance_path, json=movement)
    assert deposited.status_code == 200, deposited.text
    assert deposited.json()["cash"] == target + 75
    stale = client.post(balance_path, json={**movement, "request_id": str(uuid4())})
    assert stale.status_code == 409
    assert stale.json()["detail"]["reason"] == "cash_revision_conflict"
    assert context(client, owner)["cash"] == target + 75


def test_viewer_can_read_period_reports_and_cannot_classify_cash(cash_env):
    _, editor, owner = cash_env
    revision = context(editor, owner)["cash_revision"]
    adjustment = editor.post(path(owner), json={"target_cash": 900, "request_id": str(uuid4()), "cash_revision": revision})
    assert adjustment.status_code == 200
    history_path = f"/api/local/accounts/{owner['id']}/cash-updates"
    response = editor.post("/api/auth/users", json={"first_name": "QA", "last_name": "Reader", "username": "period-reader",
                           "password": "Fixture-Reader-Initial!", "role": "Viewer"})
    assert response.status_code == 200, response.text
    reader = TestClient(main.app, base_url="https://localhost:6443")
    session = _change_password(reader, _login(reader, "period-reader", "Fixture-Reader-Initial!"),
                               "Fixture-Reader-Initial!", "Fixture-Reader-Updated!")
    reader.headers["X-CSRF-Token"] = session["csrf_token"]
    item = reader.get(history_path).json()["items"][0]
    assert reader.put(f"{history_path}/{item['id']}/classification", json={
        "action": "fee", "note_revision": item["note_revision"],
    }).status_code == 403
    assert reader.post(path(owner), json={
        "action": "deposit", "date": "2025-01-10", "amount": 100, "request_id": str(uuid4()),
        "cash_revision": context(reader, owner)["cash_revision"],
    }).status_code == 403
    response = reader.get("/api/local/report-view", params={"date_from": "01/01/2025", "date_to": "31/12/2025"})
    assert response.status_code == 200, response.text
    assert response.json()["report"]["performance"]["date_to"] == "2025-12-31"
    assert context(editor, owner)["cash"] == 900
