"""F001–F003 acceptance from synthetic local ledgers and production UI helpers."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import main
from app.local_portfolio import LocalPortfolioStore
from test_account_cash_update_qa import cash_env, context, path
from test_account_cash_update_qa import cash_browser_document, browser_wait
from test_native_account_history_qa import chromium
from test_auth import _change_password, _login
from test_holdings_credit_ratings_frontend import run_ui
from test_shared_cash_risk_qa import app_functions


ROOT = Path(__file__).resolve().parents[1]


def history_path(owner):
    return f"/api/local/accounts/{owner['id']}/cash-updates"


def cash_update(client, owner, target, note=""):
    payload = {"target_cash": target, "note": note, "request_id": str(uuid4()),
               "cash_revision": context(client, owner)["cash_revision"]}
    response = client.post(path(owner), json=payload)
    assert response.status_code == 200, response.text
    return response.json(), payload


def test_optional_multiline_notes_edit_clear_reload_and_replay_preserve_cash(cash_env, tmp_path):
    store, client, owner = cash_env
    result, intent = cash_update(client, owner, 700, "first line\r\nsecond line\n<script>safe text</script>")
    cash_update(client, owner, -25)
    history = client.get(history_path(owner)).json()["items"]
    assert len(history) == 2
    first = next(item for item in history if item["id"] == result["transaction_id"])
    assert first["account_id"] == owner["id"] and first["currency"] == "USD"
    assert first["delta"] == -300 and first["target_cash"] == 700
    assert first["note"] == "first line\nsecond line\n<script>safe text</script>"
    assert next(item for item in history if item["id"] != first["id"])["note"] == ""
    cash_before = context(client, owner)
    snapshots_before = deepcopy(store.list_account_snapshots({"account_id": owner["id"]}))
    ledger_before = {row["id"]: {key: value for key, value in row.items() if key != "comments"}
                     for row in store.list_transactions()}
    edit_path = history_path(owner) + f"/{first['id']}/note"
    edit = client.put(edit_path, json={"note": "amended\nexplanation", "note_revision": first["note_revision"]})
    assert edit.status_code == 200, edit.text
    changed = edit.json()
    assert changed["note"] == "amended\nexplanation" and changed["note_revision"] != first["note_revision"]
    assert client.put(edit_path, json={"note": "stale edit", "note_revision": first["note_revision"]}).status_code == 409
    cleared = client.put(edit_path, json={"note": "", "note_revision": changed["note_revision"]})
    assert cleared.status_code == 200 and cleared.json()["note"] == ""
    reopened = LocalPortfolioStore(store.path)
    assert next(row for row in reopened.list_account_cash_updates(owner["id"]) if row["id"] == first["id"])["note"] == ""
    assert reopened.account_cash_balance(owner["id"])["cash"] == -25
    assert store.list_account_snapshots({"account_id": owner["id"]}) == snapshots_before
    assert {row["id"]: {key: value for key, value in row.items() if key != "comments"}
            for row in store.list_transactions()} == ledger_before
    assert context(client, owner)["cash"] == cash_before["cash"]
    # An interrupted original save remains replayable after its note was edited.
    replay = client.post(path(owner), json=intent)
    assert replay.status_code == 200 and replay.json()["replayed"]
    assert context(client, owner)["cash"] == -25
    assert client.post(path(owner), json={**intent, "note": "different original intent"}).status_code == 409
    restored = LocalPortfolioStore(tmp_path / "restore.sqlite")
    restored.import_data(store.export_data())
    assert restored.list_account_cash_updates(owner["id"])[0]["note"] == reopened.list_account_cash_updates(owner["id"])[0]["note"]


def test_cash_history_note_limits_scope_permissions_and_noop(cash_env):
    store, client, owner = cash_env
    noop, _ = cash_update(client, owner, 1000, "No balance change")
    assert not noop["adjusted"] and client.get(history_path(owner)).json()["items"] == []
    result, _ = cash_update(client, owner, 900, "A" * 10000)
    item = client.get(history_path(owner)).json()["items"][0]
    edit_path = history_path(owner) + f"/{result['transaction_id']}/note"
    for note in (None, True, {}, 42, "B" * 10001):
        response = client.put(edit_path, json={"note": note, "note_revision": item["note_revision"]})
        assert response.status_code == 400, response.text
    other = store.save_account({"type": "Investment", "currency": "USD", "account_id": "other",
                                "persons": [{"name": "Other", "birth_date": "01/01/1990"}]})
    wrong_scope = history_path(other) + f"/{result['transaction_id']}/note"
    assert client.put(wrong_scope, json={"note": "bad", "note_revision": item["note_revision"]}).status_code == 404
    assert client.get("/api/local/accounts/missing/cash-updates").status_code == 404
    assert client.put(edit_path, json={"note": "bad", "note_revision": item["note_revision"]},
                      headers={"X-CSRF-Token": ""}).status_code == 403
    anonymous = TestClient(main.app, base_url="https://localhost:6443")
    assert anonymous.get(history_path(owner)).status_code == 401
    for role in ("Viewer", "Operator"):
        assert client.post("/api/auth/users", json={"first_name": "QA", "last_name": role, "username": role.lower(),
                           "password": "QA-Initial-Password-2026!", "role": role}).status_code == 200
        account_client = TestClient(main.app, base_url="https://localhost:6443")
        session = _change_password(account_client, _login(account_client, role.lower(), "QA-Initial-Password-2026!"),
                                   "QA-Initial-Password-2026!", "QA-Changed-Password-2026!")
        account_client.headers["X-CSRF-Token"] = session["csrf_token"]
        assert account_client.get(history_path(owner)).json()["items"][0]["note"] == "A" * 10000
        response = account_client.put(edit_path, json={"note": role + "\nnote", "note_revision": item["note_revision"]})
        assert response.status_code == (403 if role == "Viewer" else 200), response.text
    assert context(client, owner)["cash"] == 900


def test_inclusive_dates_open_ends_validation_and_all_chart_series():
    script = "const assert=require('node:assert/strict');\n"
    script += app_functions("parseDateInput", "validIsoDate", "formatDate", "accountTrendDateRange", "filterAccountTrendPoints",
                            "selectedTrendPoints", "trendAccountOptions", "renderAccountValueTrend", "accountTrendDateControls")
    script += r'''
const state={dashboard:{accountTrendFrom:'02/01/2026',accountTrendTo:'03/01/2026',accountTrendAccountId:'total'},language:'en'};
const rows=[1,2,3,4].map(n=>({date:`2026-01-0${n}`,value:100+n,cash:10+n}));
const original=JSON.stringify(rows), range=accountTrendDateRange();
assert.deepEqual(filterAccountTrendPoints(rows).map(p=>p.date),['2026-01-02','2026-01-03']);
assert.equal(JSON.stringify(rows),original,'filtering cannot alter saved observations');
state.dashboard.accountTrendFrom='';assert.equal(filterAccountTrendPoints(rows).length,3);
state.dashboard.accountTrendTo='';assert.equal(filterAccountTrendPoints(rows).length,4);
state.dashboard.accountTrendFrom='31/02/2026';assert.ok(accountTrendDateRange().error.includes('valid dates'));
assert.deepEqual(filterAccountTrendPoints(rows),[]);
state.dashboard.accountTrendFrom='03/01/2026';state.dashboard.accountTrendTo='02/01/2026';
assert.ok(accountTrendDateRange().error.includes('on or before'));
state.dashboard.accountTrendFrom='03/01/2026';state.dashboard.accountTrendTo='03/01/2026';
assert.deepEqual(filterAccountTrendPoints(rows).map(p=>p.date),['2026-01-03']);
const t=v=>v,esc=v=>String(v??''),money=v=>String(v),trendAmount=(p,k)=>p[k];
const accounts=[{account:{id:'one',currency:'USD',account_id:'one'}},{account:{id:'two',currency:'USD',account_id:'two'}}];
state.accountTrend={accounts};
const accountTrendAccounts=()=>accounts,accountLabel=a=>a.id;
const historyCurrencySelection=(a,mode)=>({accounts:a,mode:mode||'base',currency:mode==='native'?'USD':'ILS'});
const historyCurrencyControl=()=>'',trendSeriesForAccount=()=>rows,aggregateTrendAccounts=()=>rows;
const sum=a=>a.reduce((a,b)=>a+b,0),fmt=v=>String(v),chartPath=()=>'',chartArea=()=>'',currencySymbol=()=>'$';
assert.deepEqual(selectedTrendPoints().map(p=>p.date),['2026-01-03']);
state.dashboard.accountTrendAccountId='one';state.dashboard.accountTrendCurrencyMode='native';
assert.deepEqual(selectedTrendPoints().map(p=>p.date),['2026-01-03']);
state.dashboard.accountTrendFrom='01/01/2027';state.dashboard.accountTrendTo='02/01/2027';
assert.deepEqual(selectedTrendPoints(),[]);
const empty=renderAccountValueTrend();assert.ok(empty.includes('No account history in this date range'));
assert.ok(empty.includes('dd/mm/yyyy') && empty.includes('Clear dates'));
'''
    result = subprocess.run(["node"], input=script, text=True, capture_output=True, cwd=ROOT)
    assert result.returncode == 0, result.stderr


def test_unknown_rating_forward_values_render_no_empty_wrappers_or_separators():
    run_ui(r'''
for(const language of ['en','he']){
 state.language=language;
 for(const [outlook,watch,count] of [['unknown','unknown',0],[null,null,0],['stable','unknown',1],['unknown','negative',1],['positive','negative',2],['unknown','none',1]]){
  const record={agency:'sp',status:'rated',rating:'AA',outlook,watch};const before=JSON.stringify(record);
  const html=holdingsCreditRatingForwardHtml(record,false);
  assert.equal((html.match(/holding-credit-divider/g)||[]).length,count===2?1:0);
  assert.equal(html.includes('holding-credit-forward'),count>0);
  assert.ok(!html.includes(language==='he'?'לא ידוע':'Unknown'));
  const description=holdingsCreditRatingsDescription({state:'ready',context:{ratings:[record]}},'SYNTH');
  assert.ok(description.includes('AA'));
  assert.equal(JSON.stringify(record),before,'rendering cannot alter rating evidence');
 }
}
''')


@pytest.mark.parametrize("width,language", [(390, "en"), (1440, "en"), (390, "he"), (1440, "he")])
def test_cash_history_ui_notes_viewer_access_and_retry(tmp_path, chromium, width, language):
    """Execute production handlers/styles with clearly synthetic REST fixtures."""
    import base64
    fixture = cash_browser_document(tmp_path, language)
    command, evaluate = chromium
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": fixture.as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate(r'''qa.baseApi=api;qa.notes=[{id:'note-one',account_id:'qa-dollar',date:'2026-11-06',delta:-200,currency:'USD',note:'first\nsecond <script>',note_revision:'r1'}];qa.noteWrites=[];
api=async(path,options={})=>{
 if(path.endsWith('/cash-updates')){if(qa.failHistory){qa.failHistory=false;throw Error('synthetic read failure');}return {items:structuredClone(qa.notes)};}
 if(path.endsWith('/note')){const payload=JSON.parse(options.body);qa.noteWrites.push(payload);if(qa.failNote){qa.failNote=false;throw Error('synthetic note failure');}qa.notes[0]={...qa.notes[0],note:payload.note,note_revision:'r'+(qa.noteWrites.length+1)};return structuredClone(qa.notes[0]);}
 return qa.baseApi(path,options);
};
$('analyticsBoard').innerHTML=accountCashSummaryHtml(state.localAccounts[0]);
document.querySelector('[data-account-cash-history]').click();''')
    browser_wait(evaluate, "state.accountCash.historyLoaded")
    assert evaluate("$('accountCashHistoryList').textContent.includes('first\\nsecond <script>')") is True
    assert evaluate("$('accountCashHistoryList').querySelectorAll('script').length") == 0
    assert evaluate("$('accountCashHistoryList').textContent.includes('06/11/2026')")
    evaluate("$('accountCashHistoryList').querySelector('[data-edit-cash-note]').click();")
    assert evaluate("document.activeElement.matches('[data-cash-note-input]')")
    evaluate("document.querySelector('[data-cash-note-input]').value='changed\\nexplanation';document.querySelector('[data-cash-note-input]').dispatchEvent(new Event('input',{bubbles:true}));qa.failNote=true;document.querySelector('[data-save-cash-note]').click();")
    browser_wait(evaluate, "!state.accountCash.historySaving")
    assert evaluate("state.accountCash.editingNote.draft") == "changed\nexplanation"
    evaluate("document.querySelector('[data-save-cash-note]').click();")
    browser_wait(evaluate, "!state.accountCash.editingNote")
    assert evaluate("qa.notes[0].note") == "changed\nexplanation"
    assert evaluate("qa.cash") == 800
    evaluate("document.querySelector('[data-edit-cash-note]').click();document.querySelector('[data-cash-note-input]').value='';document.querySelector('[data-cash-note-input]').dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('[data-save-cash-note]').click();")
    browser_wait(evaluate, "!state.accountCash.editingNote")
    assert evaluate("qa.notes[0].note") == ""
    # Reopen as read-only: history remains usable and no note/cash editor is offered.
    evaluate("$('accountCashModal').querySelector('button[data-close]').click();state.auth.user.role='Viewer';$('analyticsBoard').innerHTML=accountCashSummaryHtml(state.localAccounts[0]);qa.failHistory=true;document.querySelector('[data-account-cash-history]').click();")
    browser_wait(evaluate, "!!state.accountCash.historyError")
    assert evaluate("$('accountCashForm').hidden") is True
    assert evaluate("$('accountCashHistoryReload').disabled") is False
    evaluate("$('accountCashHistoryReload').click();")
    browser_wait(evaluate, "state.accountCash.historyLoaded")
    assert evaluate("$('accountCashHistoryList').querySelectorAll('textarea,[data-edit-cash-note]').length") == 0
    assert evaluate("qa.cash") == 800
    bounds = evaluate("(()=>{const r=$('accountCashModal').querySelector('.modal-card').getBoundingClientRect();return {left:r.left,right:r.right,scroll:document.documentElement.scrollWidth,width:innerWidth};})()")
    assert bounds["left"] >= 0 and bounds["right"] <= width and bounds["scroll"] <= width, bounds
    if language == "he":
        text = evaluate("$('accountCashModal').textContent")
        for word in ("Cash update history", "Reload history", "No note", "Cash history", "Current cash"):
            assert word not in text
    screenshot = command("Page.captureScreenshot", {"format": "png"})
    (tmp_path / f"cash-history-{language}-{width}.png").write_bytes(base64.b64decode(screenshot["data"]))
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("width,language", [(390, "en"), (1440, "en"), (390, "he"), (1440, "he")])
def test_history_date_controls_filter_all_series_validate_and_reset(tmp_path, chromium, width, language):
    import base64
    fixture = cash_browser_document(tmp_path, language)
    command, evaluate = chromium
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": fixture.as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate(r'''state.accountTrend={accounts:[{account:{id:'one',currency:'USD',account_id:'Synthetic One'},points:[1,2,3,4].map(n=>({date:`2026-01-0${n}`,value:100+n,cash:10+n,profit:n,native_available:true,native_currency:'USD'}))},{account:{id:'two',currency:'USD',account_id:'Synthetic Two'},points:[1,2,3,4].map(n=>({date:`2026-01-0${n}`,value:200+n,cash:20+n,profit:n,native_available:true,native_currency:'USD'}))}]};state.dashboard={accountTrendAccountId:'total',accountTrendCurrencyMode:'native:USD',edit:true};state.baseCurrency='USD';
$('analyticsBoard').innerHTML=withDashboardToolbar({id:'account_trend'},renderAccountValueTrend());
qa.changeDate=(id,value)=>{const field=$(id);field.value=value;field.dispatchEvent(new Event('change',{bubbles:true}));};
qa.changeDate('dashboardAccountTrendFrom','02/01/2026');qa.changeDate('dashboardAccountTrendTo','03/01/2026');''')
    assert evaluate("selectedTrendPoints().map(p=>p.date)") == ["2026-01-02", "2026-01-03"]
    assert evaluate("document.querySelectorAll('[data-widget=account_trend] svg g[tabindex]').length") == 4
    assert evaluate("[...document.querySelectorAll('[data-widget=account_trend] svg g[tabindex]')].every(e=>/0[23]\\/01\\/2026/.test(e.getAttribute('aria-label')))")
    evaluate("qa.changeDate('dashboardAccountTrendFrom','04/01/2026');")
    assert evaluate("$('dashboardAccountTrendFrom').getAttribute('aria-invalid')") == "true"
    assert evaluate("document.querySelectorAll('[data-widget=account_trend] svg').length") == 0
    assert evaluate("$('accountTrendDateStatus').textContent.length") > 5
    evaluate("qa.changeDate('dashboardAccountTrendFrom','01/01/2027');qa.changeDate('dashboardAccountTrendTo','02/01/2027');")
    assert evaluate("document.querySelector('[data-widget=account_trend] .empty').textContent.length") > 5
    evaluate("document.querySelector('[data-account-trend-clear]').click();")
    assert evaluate("selectedTrendPoints().length") == 4
    assert evaluate("$('dashboardAccountTrendFrom').value") == ""
    assert evaluate("$('dashboardAccountTrendTo').value") == ""
    for selector in ("dashboardAccountTrendFrom", "dashboardAccountTrendTo"):
        size = evaluate(f"(()=>{{const e=$('{selector}'),r=e.getBoundingClientRect();return {{left:r.left,right:r.right,width:r.width,scroll:e.scrollWidth-e.clientWidth}};}})()")
        assert size["width"] >= 130 and size["left"] >= 0 and size["right"] <= width and size["scroll"] <= 1, size
    if language == "he":
        text = evaluate("document.querySelector('[data-widget=account_trend]').textContent")
        for word in ("Clear dates", "From", "To", "Account value trend"):
            assert word not in text
    screenshot = command("Page.captureScreenshot", {"format": "png"})
    (tmp_path / f"history-dates-{language}-{width}.png").write_bytes(base64.b64decode(screenshot["data"]))
    assert evaluate("qa.errors") == []
