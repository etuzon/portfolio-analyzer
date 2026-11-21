"""Independent synthetic-money acceptance through authenticated application APIs.

Raw oracle: actual calendar days / 365; interest first; principal is financing.
Only disposable stores are used. No broker or runtime portfolio is accessed.
"""
from datetime import date
from types import SimpleNamespace
from uuid import uuid4
import base64
import json
from pathlib import Path
import socket
import subprocess
import threading
import time

import pytest
from fastapi.testclient import TestClient

from app import main, account_loans
from app.auth import AuthStore
from app.local_portfolio import LocalPortfolioStore
from test_auth import _change_password, _login
from test_native_account_history_qa import chromium
from test_trade_planner import run_planner_js
from test_trade_simulator import run_simulation


def test_independent_planner_policy_uses_net_equity_and_frozen_context():
    run_planner_js(r'''
const ctx=context();ctx.accounts[0].initial_cash=50000;
ctx.accounts[0].loan_summary={currency:'USD',complete:true,loan_count:1,principal:30000,accrued_interest:20,total_due:30020,annual_interest_estimate:1500};
const frozen=JSON.stringify(ctx),result=planner.plan(ctx,request,adapters);
assert.equal(result.status,'ok',JSON.stringify(result));
// Raw 50000 - 30000 - 20 = 19980 equity; existing purchase cap is 2%.
assert.ok(result.recommendation.amount>0 && result.recommendation.amount<=399.6);
assert.equal(JSON.stringify(ctx),frozen);
delete ctx.accounts[0].loan_summary;
const legacy=JSON.stringify(planner.plan(ctx,request,adapters));
state.localAccounts=[{...ctx.accounts[0],loan_summary:{currency:'USD',complete:true,total_due:49999}}];
assert.equal(JSON.stringify(planner.plan(ctx,request,adapters)),legacy,'Live debt must not enter captured legacy contexts');
ctx.accounts[0].loan_summary={currency:'USD',complete:false,total_due:30020};
assert.equal(planner.plan(ctx,request,adapters).status,'unavailable');
''')


def test_independent_simulator_cash_trade_fee_and_debt_conservation():
    run_simulation(r'''
const ctx=simulationContext();ctx.accounts[0].initial_cash=20000;
ctx.accounts[0].loan_summary={currency:'USD',complete:true,loan_count:1,principal:2000,accrued_interest:10,total_due:2010,annual_interest_estimate:100};
const frozen=JSON.stringify(ctx),result=simulator.simulate(ctx,[trade({quantity:10,fee:3})],adapters);
assert.equal(result.status,'ok',JSON.stringify(result));
assert.equal(result.accounts[0].before.cash,20000);
assert.equal(result.accounts[0].before.netValue,17990);
assert.equal(result.accounts[0].after.cash,18997);
assert.equal(result.accounts[0].after.netValue,17987);
assert.equal(result.total.after.risk.funding.recorded_loans,2010);
assert.equal(JSON.stringify(ctx),frozen);
''')


def test_250_independent_raw_money_cases_for_registered_liability_scale_and_claims():
    """250 distinct synthetic cases validate arithmetic, never loss probabilities."""
    script=r'''
const assert=require('node:assert/strict'),fs=require('node:fs');
const stress=require('./web/stress-risk.js'),financial=require('./web/financial-risk.js');
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-7,`${a} != ${b}`);
const cases=[];
for(const count of [1,20])for(const capital of [100,1000,10000,100000,1000000])
for(const cashFactor of [-.5,0,.25,1,2])for(const debtFactor of [0,.1,.5,1,2]){
 const signedCash=capital*cashFactor,debt=capital*debtFactor,equity=capital+signedCash-debt;
 const items=Array.from({length:count},(_,i)=>({holding:{symbol:'QA'+i,account_id:'a',asset_class:'EQUITY',currency:'USD',quantity:1,market_value:capital/count},stress_risk:{valuation_date:'2026-11-21',issuer_id:'issuer'+i,issuer_identity_verified:true,country:{country_code:'US',basis:'economic_exposure'},country_rating:{status:'rated',rating:'AAA',scope:'sovereign',scale:'global',term:'long_term',verified:true,stale:false,source_kind:'agency_public'},currency_exposures:{USD:1},parameters:{instrument_kind:'equity',country_currency:'USD'}},financial_risk:{valuation_date:'2026-11-21'}}));
 const settings={baseCurrency:'USD',asOf:'2026-11-21',cashAccounts:[{account_id:'a',currency:'USD',value:signedCash}],loanAccounts:[{account_id:'a',currency:'USD',value:debt,principal:debt,accrued_interest:0,annual_interest:debt?debt*.06:null,loan_count:debt?1:0,complete:true}]};
 // Maintained v4: -60% issuer distress; separate dimensional severe: -99%.
 const loss=Math.max(.4*capital,.6*capital/count),severeLoss=Math.max(.4*capital,.99*capital/count),percent=equity>0?loss/equity*100:null;
 const actual=stress.calculate(items,settings),dimensional=financial.calculate(items,settings);
 close(actual.net_equity,equity);close(dimensional.net_equity,equity);
 close(actual.funding.recorded_loans,debt);close(actual.cash_debt,Math.max(0,-signedCash));
 if(equity>0){close(actual.stress_loss,loss);close(actual.loss_pct,percent);assert.equal(actual.score,Math.min(100,Math.round(percent)));close(dimensional.severe.loss,severeLoss);close(dimensional.severe.loss_pct,severeLoss/equity*100);}
 else {assert.equal(actual.loss_pct,null);assert.equal(dimensional.severe.loss_pct,null);}
 assert.equal(dimensional.funding[0].margin_call_status,'not_applicable');
 assert.equal(dimensional.funding[0].annual_interest_status,debt?'available':'not_applicable');
 cases.push({purpose:count===1?'single-issuer distress with independent debt/cash':'diversified issuer pool with independent debt/cash',raw:{count,capital,signedCash,debt},expected:{equity,loss,severeLoss,percent},actual:{model:actual.model,equity:actual.net_equity,loss:actual.stress_loss,severeLoss:dimensional.severe.loss,percent:actual.loss_pct,score:actual.score},claim:'illustrative instantaneous scenario; not probability',verdict:'pass'});
}
assert.equal(cases.length,250);
fs.writeFileSync('/tmp/account-loans-independent-money-cases.json',JSON.stringify(cases,null,2));
'''
    result=subprocess.run(["node"],input=script,text=True,capture_output=True,cwd=Path(__file__).resolve().parents[1])
    assert result.returncode==0,result.stderr


@pytest.fixture
def loan_api(tmp_path, monkeypatch):
    clock = [date(2026, 1, 1)]
    monkeypatch.setattr(account_loans, "today", lambda: clock[0])
    store = LocalPortfolioStore(tmp_path / "independent-loans.sqlite")
    auth = AuthStore(store.path)
    auth.initialize()
    monkeypatch.setattr(main, "local_store", store)
    monkeypatch.setattr(main, "auth_store", auth)
    monkeypatch.setattr(main, "clear_portfolio_cache", lambda: None)
    main._login_failures.clear()
    client = TestClient(main.app, base_url="https://localhost:6443", raise_server_exceptions=False)
    session = _change_password(client, _login(client), "admin", "Independent-Loans-QA-2026!")
    client.headers["X-CSRF-Token"] = session["csrf_token"]
    response = client.post("/api/local/accounts", json={"type":"Investment", "location":"Israel", "currency":"ILS", "username":"Synthetic loan QA", "initial_cash":20000, "persons":[{"name":"Synthetic owner", "birth_date":"01/01/1980"}]})
    assert response.status_code == 200, response.text
    account = client.get("/api/local/accounts").json()["items"][0]
    assert account["loan_summary"]["complete"] is True
    assert account["loan_summary"]["total_due"]==0
    assert account["loan_summary"]["annual_interest_estimate"] is None
    return SimpleNamespace(client=client, store=store, auth=auth, account=account, clock=clock)


def create(env, **values):
    payload = {"request_id":str(uuid4()), "account_id":env.account["id"], "name":"Synthetic loan", "opening_mode":"existing", "opening_principal":10000, "start_date":"2026-01-01", "annual_rate":.12, **values}
    result = env.client.post("/api/local/loans", json=payload)
    assert result.status_code == 200, result.text
    return result.json()


def read(env, loan):
    result = env.client.get("/api/local/loans/" + loan["id"])
    assert result.status_code == 200, result.text
    return result.json()


def cash(env):
    return env.client.get(f"/api/local/accounts/{env.account['id']}/cash-balance").json()["cash"]


def payment(env, loan, amount, day):
    payload = {"request_id":str(uuid4()), "expected_revision":loan["revision"], "amount":amount, "payment_date":day}
    result = env.client.post(f"/api/local/loans/{loan['id']}/payments", json=payload)
    assert result.status_code == 200, result.text
    return result.json(), payload


def test_api_two_loans_new_proceeds_then_effective_rate_and_principal_neutral_nav(loan_api):
    env=loan_api
    a=create(env, opening_mode="new")
    b=create(env, name="Independent second loan", opening_principal=500, annual_rate=0)
    assert cash(env)==30000
    assert env.client.get("/api/local/accounts").json()["items"][0]["loan_summary"]["principal"]==10500
    env.clock[0]=date(2026,1,16)
    changed=env.client.put(f"/api/local/loans/{a['id']}",json={"expected_revision":a["revision"],"effective_date":"16/01/2026","annual_rate":.06,"payment_frequency":"none"})
    assert changed.status_code==200, changed.text
    env.clock[0]=date(2026,2,1)
    before=env.client.get("/api/local/reports").json()
    # 15 days at 12%, 16 at 6%: 75.616438... interest.
    assert before["value"]==pytest.approx(19424.38,abs=.000001)
    paid,intent=payment(env,changed.json(),1000,"01/02/2026")
    event=paid["history"][-1]
    assert (event["interest"],event["principal"],paid["principal"])==(75.62,924.38,9075.62)
    assert cash(env)==29000
    assert env.client.get("/api/local/reports").json()["value"]==before["value"]
    assert env.client.get("/api/local/reports").json()["profit"]==-75.62
    replay=env.client.post(f"/api/local/loans/{a['id']}/payments",json=intent)
    assert replay.status_code==200 and cash(env)==29000
    assert read(env,b)["principal"]==500
    assert a["history"][0]["actor"]["username"]=="admin"
    assert event["actor"]["kind"]=="user"


def test_api_restart_catchup_and_low_cash_boundary(loan_api):
    env=loan_api
    loan=create(env,opening_principal=30000,annual_rate=0,payment_amount=8000,payment_frequency="monthly",first_payment_date="2026-01-31")
    assert cash(env)==20000  # No future installment is posted early.
    env.clock[0]=date(2026,3,31)
    # A fresh application service after an outage replays original due dates.
    assert main.run_account_loan_payments()["payments_posted"]==3
    current=read(env,loan)
    assert [(e["date"],e["amount"]) for e in current["history"] if e["kind"]=="payment"]==[("2026-01-31",8000),("2026-02-28",8000),("2026-03-31",8000)]
    assert cash(env)==-4000 and current["principal"]==6000
    assert "loan_negative_account_cash" in current["warnings"]
    assert all(e["actor"]["kind"]=="system" for e in current["history"] if e["kind"]=="payment")
    assert main.run_account_loan_payments()["payments_posted"]==0
    env.clock[0]=date(2026,4,30)
    assert main.run_account_loan_payments()["payments_posted"]==1
    assert cash(env)==-10000 and read(env,loan)["principal"]==0


def test_api_underpayment_opening_interest_noncapitalization_and_final_cap(loan_api):
    env=loan_api
    loan=create(env,opening_interest=25)
    env.clock[0]=date(2026,2,1)
    loan,_=payment(env,loan,5,"01/02/2026")
    assert loan["principal"]==10000 and loan["accrued_interest"]==121.92
    env.clock[0]=date(2026,2,2)
    # Interest on the unchanged 10000 principal only: another 3.287671... .
    assert read(env,loan)["accrued_interest"]==125.21
    final,_=payment(env,loan,50000,"02/02/2026")
    assert final["history"][-1]["amount"]==10125.21
    assert final["principal"]==final["accrued_interest"]==0
    assert cash(env)==9869.79


def test_api_current_correction_preserves_past_ledger_and_is_idempotent(loan_api):
    env=loan_api
    loan=create(env,opening_mode="new")
    env.clock[0]=date(2026,2,1)
    loan,_=payment(env,loan,1000,"01/02/2026")
    frozen=loan["history"][:]
    payload={"request_id":str(uuid4()),"expected_revision":loan["revision"],"correction_date":"01/02/2026","principal":9000,"accrued_interest":10,"cash_change":7,"notes":"Synthetic lender reconciliation"}
    endpoint=f"/api/local/loans/{loan['id']}/balance-corrections"
    result=env.client.post(endpoint,json=payload)
    assert result.status_code==200,result.text
    corrected=result.json()
    assert corrected["history"][:len(frozen)]==frozen
    assert (corrected["principal"],corrected["accrued_interest"],cash(env))==(9000,10,29007)
    assert env.client.post(endpoint,json=payload).status_code==200
    assert cash(env)==29007
    assert env.client.post(endpoint,json={**payload,"principal":9999}).status_code==409
    env.clock[0]=date(2026,2,2)
    assert read(env,loan)["accrued_interest"]==12.96


@pytest.mark.parametrize("field,value",[("opening_principal",-1),("opening_principal",True),("annual_rate",None),("annual_rate",-1),("payment_frequency","daily"),("currency","USD")])
def test_api_invalid_inputs_atomic_or_currency_fixed(loan_api,field,value):
    env=loan_api
    payload={"request_id":str(uuid4()),"account_id":env.account["id"],"name":"Invalid loan QA","opening_mode":"new","opening_principal":100,"annual_rate":0,"start_date":"2026-01-01",field:value}
    result=env.client.post("/api/local/loans",json=payload)
    assert result.status_code in {400,422},result.text
    assert env.client.get("/api/local/loans").json()["items"]==[] and cash(env)==20000


def test_api_security_viewer_csrf_and_unknown_identity(loan_api):
    env=loan_api
    loan=create(env)
    anonymous=TestClient(main.app,base_url="https://localhost:6443")
    assert anonymous.get("/api/local/loans").status_code==401
    original=env.client.headers.pop("X-CSRF-Token")
    endpoint=f"/api/local/loans/{loan['id']}/payments"
    payload={"request_id":str(uuid4()),"expected_revision":loan["revision"],"payment_date":"2026-01-01","amount":100}
    assert env.client.post(endpoint,json=payload).status_code==403
    env.client.headers["X-CSRF-Token"]=original
    env.auth.create_user({"username":"qa-loan-viewer","password":"Independent-Initial-2026!","role":"Viewer","first_name":"Synthetic","last_name":"Viewer","email":"loan-viewer@example.test"})
    viewer=TestClient(main.app,base_url="https://localhost:6443")
    session=_change_password(viewer,_login(viewer,"qa-loan-viewer","Independent-Initial-2026!"),"Independent-Initial-2026!","Independent-Changed-2026!")
    viewer.headers["X-CSRF-Token"]=session["csrf_token"]
    assert viewer.get("/api/local/loans").status_code==200
    for method,url in [("post",endpoint),("put",f"/api/local/loans/{loan['id']}"),("post",f"/api/local/loans/{loan['id']}/balance-corrections"),("post",f"/api/local/loans/{loan['id']}/archive")]:
        assert getattr(viewer,method)(url,json=payload).status_code==403
    assert env.client.get("/api/local/loans/"+str(uuid4())).status_code==404
    assert cash(env)==20000
    env.auth.create_user({"username":"qa-loan-operator","password":"Independent-Initial-2026!","role":"Operator","first_name":"Synthetic","last_name":"Operator","email":"loan-operator@example.test"})
    operator=TestClient(main.app,base_url="https://localhost:6443")
    session=_change_password(operator,_login(operator,"qa-loan-operator","Independent-Initial-2026!"),"Independent-Initial-2026!","Independent-Changed-2026!")
    operator.headers["X-CSRF-Token"]=session["csrf_token"]
    paid=operator.post(endpoint,json=payload)
    assert paid.status_code==200,paid.text
    assert paid.json()["history"][-1]["actor"]["username"]=="qa-loan-operator"
    assert cash(env)==19900


def test_api_loan_currency_and_account_removal_guards(loan_api):
    env=loan_api
    create(env)
    changed=env.client.post("/api/local/accounts",json={**env.account,"currency":"USD"})
    assert changed.status_code in {400,409},changed.text
    deleted=env.client.delete(f"/api/local/accounts/{env.account['id']}")
    assert deleted.status_code in {400,409},deleted.text
    summary=env.client.get("/api/local/accounts").json()["items"][0]["loan_summary"]
    assert summary["currency"]=="ILS" and summary["principal"]==10000


def test_api_backup_export_restore_preserves_money_and_immutable_events(loan_api,monkeypatch,tmp_path):
    env=loan_api
    loan=create(env,opening_mode="new")
    env.clock[0]=date(2026,2,1)
    loan,_=payment(env,loan,1000,"01/02/2026")
    export=env.client.get("/api/local/export")
    assert export.status_code==200
    target=LocalPortfolioStore(tmp_path/"restored-qa.sqlite")
    monkeypatch.setattr(main,"local_store",target)
    imported=env.client.post("/api/local/import",json=export.json())
    assert imported.status_code==200,imported.text
    assert read(env,loan)["history"]==loan["history"]
    assert cash(env)==29000
    assert env.client.get("/api/local/reports").json()["value"]==pytest.approx(19898.08)


@pytest.fixture
def browser_loan_server(loan_api,monkeypatch):
    import uvicorn
    env=loan_api
    payload={"items":[],"status":{},"refresh_pending":False,"refresh_state":"ready"}
    monkeypatch.setattr(main,"portfolio_payload",lambda **kwargs:payload)
    monkeypatch.setattr(main,"_record_log",lambda *args,**kwargs:None)
    monkeypatch.setattr(main,"_portfolio_cache",{"signature":main.portfolio_cache_signature(),"expires_at":time.time()+300,"payload":payload})
    monkeypatch.setattr(main,"_portfolio_refresh_in_progress",False)
    monkeypatch.setattr(main,"_portfolio_refresh_failure",None)
    sock=socket.socket();sock.bind(("127.0.0.1",0));sock.listen(100)
    server=uvicorn.Server(uvicorn.Config(main.app,log_level="critical",lifespan="off"))
    thread=threading.Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True);thread.start()
    env.url=f"http://localhost:{sock.getsockname()[1]}/"
    try:
        yield env
    finally:
        server.should_exit=True;thread.join(timeout=5);sock.close()


def browser_wait(evaluate,expression,seconds=15):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if evaluate("Boolean("+expression+")"):return
        time.sleep(.05)
    raise AssertionError(expression)


def browser_open_loans(command,evaluate):
    # Open the actual responsive menu hierarchy and physically click its visible
    # Loans entry. Programmatic clicks on a hidden navigation item are insufficient.
    evaluate("(()=>{const b=document.querySelector('[data-account-loans]');if(innerWidth<=760&&!$('appNavigation').classList.contains('is-expanded'))$('navigationToggle').click();const parents=[];for(let p=b.parentElement;p;p=p.parentElement)if(p.matches('details'))parents.unshift(p);for(const p of parents)if(!p.open)p.querySelector('summary').click();b.scrollIntoView({block:'center'});})()")
    point=evaluate("(()=>{const b=document.querySelector('[data-account-loans]'),r=b.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2,visible:!!b.getClientRects().length};})()")
    assert point["visible"]
    for kind in ["mousePressed","mouseReleased"]:
        command("Input.dispatchMouseEvent",{"type":kind,"x":point["x"],"y":point["y"],"button":"left","clickCount":1})


@pytest.mark.parametrize("language,width",[("en",1440),("he",1440),("en",390),("he",390)])
def test_actual_browser_loan_creation_edit_payment_history_and_layout(browser_loan_server,chromium,language,width):
    env=browser_loan_server
    command,evaluate=chromium
    command("Page.enable")
    command("Emulation.setDeviceMetricsOverride",{"width":width,"height":1000,"deviceScaleFactor":1,"mobile":False})
    command("Page.addScriptToEvaluateOnNewDocument",{"source":"window.qaErrors=[];addEventListener('error',e=>qaErrors.push(e.message));addEventListener('unhandledrejection',e=>qaErrors.push(String(e.reason)));"})
    command("Page.navigate",{"url":env.url})
    browser_wait(evaluate,"typeof state!=='undefined' && $('loginUsername')")
    evaluate("$('loginUsername').value='admin';$('loginPassword').value='Independent-Loans-QA-2026!';$('loginButton').click()")
    browser_wait(evaluate,"state.auth.user && state.localAccounts.length===1")
    evaluate("state.language="+json.dumps(language)+";applyLanguage()")
    browser_open_loans(command,evaluate)
    browser_wait(evaluate,"accountLoansView.data && !accountLoansView.loading")
    evaluate("$('accountLoanAdd').click()")
    assert evaluate("document.activeElement.id")=="accountLoanFormTitle"
    # Modal trapping may first visit the close/list controls; its form is reachable.
    for _ in range(12):
        command("Input.dispatchKeyEvent",{"type":"keyDown","key":"Tab","code":"Tab","windowsVirtualKeyCode":9})
        command("Input.dispatchKeyEvent",{"type":"keyUp","key":"Tab","code":"Tab","windowsVirtualKeyCode":9})
        assert evaluate("Boolean(document.activeElement.closest('#accountLoansModal'))")
        if evaluate("document.activeElement.name")=="account_id":break
    assert evaluate("document.activeElement.name")=="account_id"
    evaluate("window.qaField=(name,value)=>{const f=$('accountLoanForm').elements.namedItem(name);f.value=value;f.dispatchEvent(new Event('input',{bubbles:true}));f.dispatchEvent(new Event('change',{bubbles:true}));};qaField('name','Browser synthetic loan');qaField('opening_mode','new');qaField('opening_principal','10000');qaField('start_date','01/01/2026');qaField('annual_rate','12');qaField('payment_frequency','monthly');qaField('payment_amount','1000');qaField('first_payment_date','01/02/2026');")
    assert evaluate("$('accountLoanForm').elements.namedItem('annual_rate').value")=="12"
    assert evaluate("$('accountLoanForm').elements.namedItem('start_date').value")=="01/01/2026"
    assert evaluate("[...$('accountLoanForm').querySelectorAll('input[type=number]')].every(e=>e.clientWidth>=140)")
    evidence=Path("/tmp/account-loans-independent-qa");evidence.mkdir(exist_ok=True)
    (evidence/f"form-{language}-{width}.png").write_bytes(base64.b64decode(command("Page.captureScreenshot",{"format":"png","captureBeyondViewport":False})["data"]))
    evaluate("$('accountLoanForm').requestSubmit()")
    browser_wait(evaluate,"!accountLoansView.busy && accountLoansView.detail && !accountLoansView.mode")
    current=env.client.get("/api/local/loans").json()["items"][0]
    assert current["annual_rate"]==.12 and cash(env)==30000
    env.clock[0]=date(2026,1,16)
    evaluate("reloadAccountLoans()")
    evaluate("document.querySelector('[data-loan-edit]').click();qaField('annual_rate','6');qaField('effective_date','16/01/2026');$('accountLoanForm').requestSubmit()")
    browser_wait(evaluate,"!accountLoansView.busy && accountLoansView.detail?.annual_rate===.06")
    env.clock[0]=date(2026,2,1)
    assert main.run_account_loan_payments()["payments_posted"]==1
    evaluate("reloadAccountLoans()")
    assert evaluate("accountLoansView.detail.principal")==9075.62
    assert evaluate("accountLoansView.detail.history.at(-1).interest")==75.62
    assert cash(env)==29000
    # A subsequent explicit local payment remains separate from the installment.
    evaluate("document.querySelector('[data-loan-payment]').click();const f=$('accountLoanPaymentForm');f.elements.namedItem('amount').value='50';f.elements.namedItem('amount').dispatchEvent(new Event('input',{bubbles:true}));f.requestSubmit()")
    browser_wait(evaluate,"!accountLoansView.busy && accountLoansView.detail?.principal===9025.62")
    assert cash(env)==28950
    assert evaluate("$('accountLoansContent').scrollWidth<=$('accountLoansContent').clientWidth+1")
    assert evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    history_text=evaluate("$('accountLoansContent').innerText")
    assert "01/02/2026" in history_text and "2026-02-01" not in history_text
    assert not __import__('re').search(r"\b\d{2}\.\d{2}\.\d{4}\b",history_text)
    if language=="he":
        assert "Scheduled payment" not in history_text and "Annual interest" not in history_text and "Remaining principal" not in history_text
    (evidence/f"history-{language}-{width}.png").write_bytes(base64.b64decode(command("Page.captureScreenshot",{"format":"png","captureBeyondViewport":False})["data"]))
    assert evaluate("accountLoansDidChange().then(()=>null,e=>e.stack)") is None
    assert evaluate("qaErrors")==[]
    # Reports must render the same API net value, rather than gross cash alone.
    evaluate("closeModal($('accountLoansModal'));openModal('reportsModal')")
    browser_wait(evaluate,"state.activeReport && !$('loadReports').disabled")
    assert evaluate("reportAccountAmounts(state.activeReport.account_details[0]).value")==pytest.approx(19924.38)
    assert evaluate("$('reportsSummary').innerText.includes(t('Net equity'))")
    assert evaluate("$('reportsSummary').innerText.includes(t('Recorded loans'))")


def test_actual_browser_risk_context_save_frozen_liability_and_na_funding(browser_loan_server,chromium,monkeypatch):
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo
    env=browser_loan_server
    env.clock[0]=datetime.now(ZoneInfo("Asia/Jerusalem")).date()
    loan=create(env,opening_mode="new",opening_principal=5000,start_date=env.clock[0].isoformat(),annual_rate=.06)
    command,evaluate=chromium
    command("Page.enable")
    command("Emulation.setDeviceMetricsOverride",{"width":1440,"height":1000,"deviceScaleFactor":1,"mobile":False})
    command("Page.navigate",{"url":env.url})
    browser_wait(evaluate,"typeof state!=='undefined' && $('loginUsername')")
    evaluate("$('loginUsername').value='admin';$('loginPassword').value='Independent-Loans-QA-2026!';$('loginButton').click()")
    browser_wait(evaluate,"state.auth.user && state.localAccounts.length===1")
    evaluate("(async()=>{state.language='en';state.baseCurrency='ILS';applyLanguage();window.qaContext=await api('/api/portfolio/risk-history/context?base_currency=ILS');window.qaSnapshot=riskHistoryCalculate(qaContext);window.qaPayload={token:qaContext.token,total:riskHistoryRiskRecord(qaSnapshot.total),accounts:qaSnapshot.accounts.map(r=>({account_id:r.key,risk:riskHistoryRiskRecord(r.risk)}))};})()")
    # Proceeds + liability = original 20000 equity; no floating loan-cost guesses.
    assert evaluate("qaSnapshot.total.net_equity")==20000
    assert evaluate("qaSnapshot.total.funding.recorded_loans")==5000
    assert evaluate("qaSnapshot.total.liability_model")=="registered-loans-v1"
    funding=evaluate("qaSnapshot.total.assessment.funding[0]")
    assert funding["recorded_loans"]==5000 and funding["loan_annual_interest"]==300
    assert funding["margin_call"] is None and funding["margin_call_status"]=="not_applicable"
    saved=env.client.post("/api/portfolio/risk-history",json=evaluate("qaPayload"))
    assert saved.status_code==200,saved.text
    original=saved.json()["observation"]
    assert original["total"]["liability_model"]=="registered-loans-v1"
    assert original["performance_snapshot"]["accounts"][0]["equity"]==20000
    # Changing the live loan never mutates the captured browser context or record.
    paid,_=payment(env,loan,500,env.clock[0].isoformat())
    assert evaluate("riskHistoryCalculate(qaContext).total.funding.recorded_loans")==5000
    stale=env.client.post("/api/portfolio/risk-history",json=evaluate("qaPayload"))
    assert stale.status_code==409,stale.text
    history=env.client.get("/api/portfolio/risk-history?base_currency=ILS&days=0").json()["items"]
    assert next(row for row in history if row["id"]==original["id"])["total"]==original["total"]
    # Payoff leaves a known zero liability and no annual-interest/futures input gap.
    payment(env,paid,100000,env.clock[0].isoformat())
    evaluate("(async()=>{window.qaAfter=await api('/api/portfolio/risk-history/context?base_currency=ILS');window.qaResult=riskHistoryCalculate(qaAfter);openFinancialRisk();})()")
    after=evaluate("qaResult.total.assessment.funding[0]")
    assert after["recorded_loans"]==0 and after["loan_balance_status"]=="available"
    assert after["loan_annual_interest"] is None and after["annual_interest_status"]=="not_applicable"
    assert after["margin_call_status"]=="not_applicable"
    assert evaluate("qaResult.total.net_equity")==20000
    browser_wait(evaluate,"financialRiskView.context && financialRiskView.assessment")
    funding_cells=evaluate("(()=>{const h=[...$('financialRiskResults').querySelectorAll('h3')].find(n=>n.textContent===t('Account funding'));return [...h.nextElementSibling.querySelectorAll('tbody td')].map(n=>n.textContent)})()")
    assert "0" in funding_cells[2] and funding_cells[2]!=evaluate("t('Unknown')")
    assert funding_cells[3:6]==[evaluate("t('Not applicable')")]*3
    # Isolated typography fixture through the real risk renderer, after the live
    # API journey. This fake credit opinion is never sent to the backend.
    evaluate("state.language='he';applyLanguage();window.qaRealCalculate=riskHistoryCalculate;riskHistoryCalculate=context=>{const s=qaRealCalculate(context);s.total.assessment.securities.push({symbol:'Synthetic Fitch typography fixture',market_value:1,valuation_date:context.date,valuation_status:'current',notional_status:'not_applicable',duration_status:'not_applicable',credit:{opinions:[{agency:'fitch',rating:'BBB-'}]}});return s;};renderFinancialRiskResults();")
    for width in [1440,390]:
        command("Emulation.setDeviceMetricsOverride",{"width":width,"height":1000,"deviceScaleFactor":1,"mobile":False})
        evaluate("window.qaRating=[...$('financialRiskResults').querySelectorAll('bdi')].find(n=>n.textContent==='Fitch: BBB-');qaRating.scrollIntoView({block:'center',inline:'center'});")
        assert evaluate("getComputedStyle(qaRating).direction")=="ltr"
        assert evaluate("getComputedStyle(qaRating).unicodeBidi")=="isolate"
        assert evaluate("(()=>{const node=qaRating.firstChild,r=document.createRange();const x=i=>{r.setStart(node,i);r.setEnd(node,i+1);return r.getBoundingClientRect().left;};const firstB=node.textContent.indexOf('BBB');return x(0)<x(firstB)&&x(firstB+2)<x(node.length-1);})()")
        evidence=Path("/tmp/account-loans-independent-qa");evidence.mkdir(exist_ok=True)
        (evidence/f"synthetic-fitch-he-{width}.png").write_bytes(base64.b64decode(command("Page.captureScreenshot",{"format":"png","captureBeyondViewport":False})["data"]))
    evaluate("riskHistoryCalculate=qaRealCalculate")


@pytest.mark.parametrize("currency,digits,payment_amount,expected_interest,expected_principal,expected_cash",[("JPY",0,1000,102,9102,19000),("KWD",3,1000.123,101.918,9101.795,18999.877)])
def test_native_currency_minor_units_actual_api_and_hebrew_browser(browser_loan_server,chromium,currency,digits,payment_amount,expected_interest,expected_principal,expected_cash):
    env=browser_loan_server
    changed=env.client.post("/api/local/accounts",json={**env.account,"currency":currency})
    assert changed.status_code==200,changed.text
    env.account={**env.account,"currency":currency}
    loan=create(env)
    env.clock[0]=date(2026,2,1)
    loan,_=payment(env,loan,payment_amount,"01/02/2026")
    assert loan["currency_digits"]==digits
    assert loan["history"][-1]["interest"]==expected_interest
    assert loan["principal"]==expected_principal
    assert cash(env)==pytest.approx(expected_cash,abs=.0000001)
    command,evaluate=chromium
    command("Page.enable")
    command("Emulation.setDeviceMetricsOverride",{"width":390,"height":1000,"deviceScaleFactor":1,"mobile":False})
    command("Page.navigate",{"url":env.url})
    browser_wait(evaluate,"typeof state!=='undefined' && $('loginUsername')")
    evaluate("$('loginUsername').value='admin';$('loginPassword').value='Independent-Loans-QA-2026!';$('loginButton').click()")
    browser_wait(evaluate,"state.auth.user && state.localAccounts.length===1")
    evaluate("state.language='he';applyLanguage()")
    browser_open_loans(command,evaluate)
    browser_wait(evaluate,"accountLoansView.data && !accountLoansView.loading")
    evaluate("selectAccountLoan("+json.dumps(loan["id"])+")")
    assert evaluate("loanCurrencyDigits("+json.dumps(currency)+")")==digits
    assert evaluate("accountLoansView.detail.principal")==expected_principal
    principal_text=evaluate("loanMoney(accountLoansView.detail.principal,accountLoansView.detail.currency)")
    assert ("9,102" in principal_text and ".00" not in principal_text) if digits==0 else "9,101.795" in principal_text
    risk_amount=evaluate("financialRiskAmount(accountLoansView.detail.principal,accountLoansView.detail.currency)")
    assert ("9,102" in risk_amount and ".00" not in risk_amount) if digits==0 else "9,101.795" in risk_amount
    evaluate("document.querySelector('[data-loan-payment]').click()")
    expected_step="1" if digits==0 else "0.001"
    assert evaluate("$('accountLoanPaymentForm').elements.namedItem('amount').step")==expected_step
    assert evaluate("$('accountLoanPaymentForm').elements.namedItem('amount').min")==expected_step
    evaluate("$('accountLoanPaymentForm').elements.namedItem('amount').value="+json.dumps("0.5" if digits==0 else "0.0001"))
    assert evaluate("$('accountLoanPaymentForm').elements.namedItem('amount').validity.stepMismatch")
    evaluate("document.querySelector('[data-loan-cancel]').click()")
    evidence=Path("/tmp/account-loans-independent-qa");evidence.mkdir(exist_ok=True)
    (evidence/f"native-{currency}-he-390.png").write_bytes(base64.b64decode(command("Page.captureScreenshot",{"format":"png","captureBeyondViewport":False})["data"]))


@pytest.mark.parametrize("currency,principal,expected_day_two_interest",[("JPY",10000,2),("KWD",1000,.002)])
def test_native_two_loan_summary_sums_postable_minor_units_not_raw_fractional_interest(loan_api,currency,principal,expected_day_two_interest):
    env=loan_api
    result=env.client.post("/api/local/accounts",json={**env.account,"currency":currency})
    assert result.status_code==200,result.text
    env.account={**env.account,"currency":currency}
    # Each loan earns exactly .4 JPY / .0004 KWD daily; two subunits do not
    # become a postable unit until each individual loan has earned that unit.
    annual_rate=.0146 if currency=="JPY" else .000146
    loans=[create(env,opening_principal=principal,annual_rate=annual_rate) for _ in range(2)]
    env.clock[0]=date(2026,1,2)
    summary=env.client.get("/api/local/accounts").json()["items"][0]["loan_summary"]
    assert summary["accrued_interest"]==0
    assert summary["total_due"]==principal*2
    assert sum(read(env,loan)["total_due"] for loan in loans)==summary["total_due"]
    env.clock[0]=date(2026,1,3)
    summary=env.client.get("/api/local/accounts").json()["items"][0]["loan_summary"]
    assert summary["accrued_interest"]==expected_day_two_interest
    assert sum(read(env,loan)["total_due"] for loan in loans)==summary["total_due"]


def test_correction_reopens_paid_loan_without_old_zero_balance_dates_blocking_schedule(loan_api):
    env=loan_api
    loan=create(env,opening_principal=100,annual_rate=0,payment_frequency="monthly",payment_amount=100,first_payment_date="2026-01-01")
    assert loan["status"]=="paid" and cash(env)==19900
    env.clock[0]=date(2026,3,1)
    response=env.client.post(f"/api/local/loans/{loan['id']}/balance-corrections",json={"request_id":str(uuid4()),"expected_revision":loan["revision"],"correction_date":"2026-03-01","principal":100,"accrued_interest":0,"notes":"Synthetic payoff discrepancy discovered today"})
    assert response.status_code==200,response.text
    reopened=response.json()
    assert reopened["next_payment_date"]=="2026-03-01"
    # February had no liability. It must neither debit retrospectively nor
    # prevent the current March installment and subsequent catch-up retries.
    assert main.run_account_loan_payments()["payments_posted"]==1
    after=read(env,loan)
    assert [(e["date"],e["amount"]) for e in after["history"] if e["kind"]=="payment"]==[("2026-01-01",100),("2026-03-01",100)]
    assert cash(env)==19800 and after["total_due"]==0
    assert main.run_account_loan_payments()["payments_posted"]==0


@pytest.mark.parametrize("frequency,start,first,until,dates",[
    ("weekly","2026-01-01","2026-01-31","2026-02-14",["2026-01-31","2026-02-07","2026-02-14"]),
    ("quarterly","2026-01-01","2026-01-31","2026-07-31",["2026-01-31","2026-04-30","2026-07-31"]),
    ("yearly","2024-02-29","2024-02-29","2028-02-29",["2024-02-29","2025-02-28","2026-02-28","2027-02-28","2028-02-29"]),
])
def test_api_calendar_frequency_anchors_survive_catchup(loan_api,frequency,start,first,until,dates):
    env=loan_api;env.clock[0]=date.fromisoformat(start)
    loan=create(env,start_date=start,annual_rate=0,payment_frequency=frequency,payment_amount=100,first_payment_date=first)
    env.clock[0]=date.fromisoformat(until)
    main.run_account_loan_payments()
    after=read(env,loan)
    assert [e["date"] for e in after["history"] if e["kind"]=="payment"]==dates
    assert after["principal"]==10000-len(dates)*100
    assert main.run_account_loan_payments()["payments_posted"]==0


def test_api_future_rate_switch_and_leap_actual365(loan_api):
    env=loan_api
    loan=create(env)
    result=env.client.put(f"/api/local/loans/{loan['id']}",json={"expected_revision":loan["revision"],"effective_date":"16/01/2026","annual_rate":.06,"payment_frequency":"none"})
    assert result.status_code==200,result.text
    assert result.json()["current_rate"]==.12
    env.clock[0]=date(2026,1,16)
    current=read(env,loan)
    assert current["current_rate"]==.06 and current["accrued_interest"]==49.32
    env.clock[0]=date(2026,2,1)
    assert read(env,loan)["accrued_interest"]==75.62
    env.clock[0]=date(2024,2,28)
    leap=create(env,start_date="2024-02-28",opening_principal=3650,annual_rate=.1)
    env.clock[0]=date(2024,3,1)
    # Two actual days, despite the leap year: 3650*.10*2/365=2 exactly.
    assert read(env,leap)["accrued_interest"]==2


def test_actual_registered_background_scheduler_books_due_payments(loan_api,monkeypatch):
    from apscheduler.schedulers.background import BackgroundScheduler
    from datetime import datetime, timezone
    env=loan_api
    loan=create(env,annual_rate=0,payment_frequency="weekly",payment_amount=100,first_payment_date="2026-01-08")
    env.clock[0]=date(2026,1,22)
    scheduler=BackgroundScheduler(timezone="UTC")
    monkeypatch.setattr(main,"scheduler",scheduler)
    main.configure_account_loan_job()
    job=scheduler.get_job("account-loan-payments")
    assert job.trigger.interval.total_seconds()==60
    try:
        scheduler.start(paused=True)
        # Dispatch the production-registered callback now, avoiding a minute's
        # wall-clock delay while retaining the real scheduler worker thread.
        job.modify(next_run_time=datetime.now(timezone.utc))
        scheduler.resume()
        end=time.monotonic()+5
        while cash(env)!=19700 and time.monotonic()<end:time.sleep(.05)
        assert cash(env)==19700
        assert read(env,loan)["principal"]==9700
        assert main.run_account_loan_payments()["payments_posted"]==0
    finally:
        scheduler.shutdown(wait=True)


def test_frozen_legacy_mark_age_keeps_original_clock_while_loan_context_uses_jerusalem_day():
    from test_risk_history_frontend import run as run_history_js
    run_history_js(r'''
const financial=require('./web/financial-risk.js');
const originalState=JSON.stringify(state);
const item={holding:{symbol:'QA',account_id:'a',asset_class:'EQUITY',currency:'USD',quantity:1,market_value:100},
 financial_risk:{security_key:'QA|TEST|USD',valuation_date:'2026-11-13'},
 stress_risk:{issuer_id:'synthetic-issuer',issuer_identity_verified:true,currency_exposures:{USD:1}}};
// Use the actual financial model behind the real frozen-context state adapter.
compute=items=>({total:{assessment:financial.calculate(items,{baseCurrency:state.baseCurrency,asOf:state.riskAsOf,cashAccounts:[{account_id:'a',currency:'USD',value:0}]})},accounts:[]});
const legacy={base_currency:'USD',financial_model:'financial-risk-v1',observed_at:'2026-11-20T22:10:00Z',date:'2026-11-21',
 accounts:[{id:'a',currency:'USD',initial_cash:0}],transactions:[],items:[item],fx:{quotes:[]}};
const frozen=JSON.stringify(legacy),old=riskHistoryCalculate(legacy).total.assessment;
assert.equal(old.as_of,'2026-11-20');
assert.equal(old.securities[0].valuation_status,'current','A mark exactly seven original UTC days old remains current');
assert.ok(!old.gaps.some(g=>g.code==='valuation_stale'));
const current=JSON.parse(frozen);
current.accounts[0].loan_summary={as_of:'2026-11-21',currency:'USD',complete:true,loan_count:0,total_loan_count:0,principal:0,accrued_interest:0,total_due:0,annual_interest_estimate:null};
const currentFrozen=JSON.stringify(current),fresh=riskHistoryCalculate(current).total.assessment;
assert.equal(fresh.as_of,'2026-11-21');
assert.equal(fresh.securities[0].valuation_status,'unavailable','Loan-aware Jerusalem cutoff makes the same mark eight days old');
assert.ok(fresh.gaps.some(g=>g.code==='valuation_stale'));
assert.equal(JSON.stringify(legacy),frozen);assert.equal(JSON.stringify(current),currentFrozen);
assert.equal(JSON.stringify(state),originalState,'Neither frozen calculation leaks its clock into the live dashboard');
''')


def test_frozen_planner_and_simulator_share_loan_calendar_without_changing_legacy_mark_age():
    run_simulation(r'''
const PortfolioFinancialRisk=require('./web/financial-risk.js');
const setup=loanAware=>{
 const ctx=simulationContext();ctx.calculated_at='2026-11-20T22:10:00Z';
 const held=stock('HELD',10000);held.stress_risk.issuer_identity_verified=true;
 held.stress_risk.valuation_date='2026-11-13';held.financial_risk={valuation_date:'2026-11-13'};
 for(const range of Object.values(held.price_ranges))range.current_date='2026-11-13';
 const fresh=ctx.securities[0].security;fresh.stress_risk.issuer_identity_verified=true;
 fresh.stress_risk.valuation_date='2026-11-20';fresh.financial_risk={valuation_date:'2026-11-20'};
 for(const range of Object.values(fresh.price_ranges))range.current_date='2026-11-20';
 ctx.items=[held];ctx.security=fresh;
 if(loanAware)ctx.accounts[0].loan_summary={as_of:'2026-11-21',currency:'USD',complete:true,loan_count:0,principal:0,accrued_interest:0,total_due:0,annual_interest_estimate:null};
 return ctx;
};
for(const loanAware of [false,true]){
 const ctx=setup(loanAware),frozen=JSON.stringify(ctx),expectedDay=loanAware?'2026-11-21':'2026-11-20';
 const result=simulator.simulate(ctx,[trade({quantity:1})],adapters);
 assert.equal(result.status,'ok',JSON.stringify(result));
 for(const risk of [result.accounts[0].before.risk,result.accounts[0].after.risk,result.total.before.risk,result.total.after.risk]){
  assert.equal(risk.assessment.as_of,expectedDay);
  assert.equal(risk.gaps.some(g=>g.code==='valuation_stale'),loanAware);
  const held=risk.assessment.securities.find(s=>s.symbol==='HELD');
  assert.equal(held.valuation_status,loanAware?'unavailable':'current');
 }
 const calls=[],tracked={...adapters,risk:(items,options)=>{const risk=adapters.risk(items,options);calls.push({items,risk,asOf:options.asOf});return risk;}};
 const plan=planner.plan(ctx,request,tracked);
 assert.ok(calls.length>0);
 const before=calls[0].risk;
 assert.equal(before.assessment.as_of,expectedDay);
 assert.equal(before.gaps.some(g=>g.code==='valuation_stale'),loanAware);
 assert.equal(before.assessment.securities[0].valuation_status,loanAware?'unavailable':'current');
 assert.equal(plan.status,loanAware?'unavailable':'ok',JSON.stringify(plan));
 if(loanAware)assert.ok(plan.excluded.some(e=>e.reason==='risk_inputs_incomplete'));
 assert.equal(JSON.stringify(ctx),frozen);
}
''')
