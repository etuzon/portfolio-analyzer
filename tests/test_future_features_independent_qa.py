"""Requirements-derived acceptance checks owned by independent QA.

Economic fixtures/oracles were frozen before executing the new risk engine.
Application source fixes belong to development, not this reviewer.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from app import main
from app.auth import AuthStore
from app.local_portfolio import CashBalanceError, LocalPortfolioStore


ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "docs/qa-future-features"
CATALOG = json.loads((ARTIFACTS / "catalog.json").read_text())
FUTURE_ACCOUNT_CASES=json.loads((ARTIFACTS/"per-account-future-oracle.json").read_text())["cases"]


def _account(store, label="Independent QA"):
    return store.save_account({"type": "Investment", "account_id": label,
        "currency": "USD", "location": "USA", "initial_cash": 100,
        "persons": [{"name": "Synthetic QA", "birth_date": "01/01/1990"}]})


@pytest.mark.parametrize("note", [None, "", "First line\nSecond line", "עברית\r\nשורה שנייה\rשלישית", '<script>alert("x")</script>\n& text'])
def test_cash_history_reloads_edits_clears_without_financial_mutation(tmp_path, note):
    path = tmp_path / "qa.sqlite3"
    store = LocalPortfolioStore(path)
    account = _account(store)
    before = store.account_cash_balance(account["id"])
    request = dict(target_cash=-25.5, cash_revision=before["cash_revision"], request_id=str(uuid4()))
    if note is not None:
        request["note"] = note
    saved = store.update_account_cash(account["id"], request)
    assert saved["delta"] == -125.5
    reopened = LocalPortfolioStore(path)
    row, = reopened.list_account_cash_updates(account["id"])
    normalized = (note or "").replace("\r\n", "\n").replace("\r", "\n")
    assert row["note"] == normalized
    assert row["account_id"] == account["id"] and row["delta"] == -125.5
    original = deepcopy(reopened.export_data()["data"])
    financial_token = reopened.change_token()
    amended = reopened.update_account_cash_note(account["id"], row["id"],
        {"note": "Revised\nExplanation", "note_revision": row["note_revision"]})
    assert amended["note"] == "Revised\nExplanation"
    with pytest.raises(CashBalanceError) as conflict:
        reopened.update_account_cash_note(account["id"], row["id"],
            {"note": "Lost update", "note_revision": row["note_revision"]})
    assert conflict.value.status_code == 409
    cleared = reopened.update_account_cash_note(account["id"], row["id"],
        {"note": "", "note_revision": amended["note_revision"]})
    assert cleared["note"] == ""
    assert reopened.account_cash_balance(account["id"])["cash"] == -25.5
    assert reopened.account_cash_balance(account["id"])["cash_revision"] == saved["cash_revision"]
    assert reopened.change_token() == financial_token, "Cash note annotations must not strand a completed financial context"
    # Notes are the only changed ledger field; dates, action, money and all other
    # stored financial tables remain byte-for-byte equivalent.
    after = reopened.export_data()["data"]
    for data in (original, after):
        for tx in data.get("transactions", []):
            tx.pop("comments", None)
    assert after == original
    assert LocalPortfolioStore(path).list_account_cash_updates(account["id"])[0]["note"] == ""
    # A retry after note editing replays its original intent without overwriting it.
    assert reopened.update_account_cash(account["id"], request)["replayed"] is True
    assert reopened.list_account_cash_updates(account["id"])[0]["note"] == ""


@pytest.mark.parametrize("invalid", [None, 10, [], {}, "n" * 10001])
def test_invalid_cash_notes_cannot_create_adjustments(tmp_path, invalid):
    store = LocalPortfolioStore(tmp_path / "qa.sqlite3")
    account = _account(store)
    before = store.account_cash_balance(account["id"])
    with pytest.raises(CashBalanceError):
        store.update_account_cash(account["id"], dict(target_cash=50, note=invalid,
            cash_revision=before["cash_revision"], request_id=str(uuid4())))
    assert store.account_cash_balance(account["id"]) == before
    assert store.list_account_cash_updates(account["id"]) == []


def test_presentation_preferences_do_not_strand_financial_context(tmp_path):
    store=LocalPortfolioStore(tmp_path / "qa.sqlite3")
    account=_account(store)
    token=store.change_token()
    store.set_preference("client_state", {"dashboard":{"mode":"expanded","accountTrendFrom":"01/11/2026"},"language":"he"})
    assert store.change_token()==token,"Dashboard display preferences changed the portfolio's financial signature"
    assert store.account_cash_balance(account["id"])["cash"]==100


def test_cash_history_auth_csrf_and_wrong_account(tmp_path, monkeypatch):
    store = LocalPortfolioStore(tmp_path / "qa.sqlite3")
    account, other = _account(store), _account(store, "Other account")
    before = store.account_cash_balance(account["id"])
    store.update_account_cash(account["id"], dict(target_cash=80,
        cash_revision=before["cash_revision"], request_id=str(uuid4()), note="original"))
    row, = store.list_account_cash_updates(account["id"])
    auth = AuthStore(store.path)
    auth.initialize()
    monkeypatch.setattr(main, "auth_store", auth)
    monkeypatch.setattr(main, "local_store", store)
    api = TestClient(main.app, base_url="https://localhost:6443")
    endpoint = f'/api/local/accounts/{account["id"]}/cash-updates'
    assert api.get(endpoint).status_code == 401
    for role in ("Viewer", "Operator"):
        username = "qa" + role.lower()
        user = auth.create_user(dict(username=username, first_name="Synthetic", last_name=role,
                                    role=role, password="Independent-QA-2026!"))
        with auth._connect() as conn:
            conn.execute("update app_users set must_change_password=0 where id=?", (user["id"],))
        api = TestClient(main.app, base_url="https://localhost:6443")
        session = api.post("/api/auth/login", json=dict(username=username, password="Independent-QA-2026!")).json()
        headers = {"X-CSRF-Token": session["csrf_token"]}
        assert api.get(endpoint).json()["items"][0]["note"] == "original"
        payload = dict(note="revised", note_revision=row["note_revision"])
        assert api.put(endpoint + f'/{row["id"]}/note', json=payload).status_code == 403
        response = api.put(endpoint + f'/{row["id"]}/note', json=payload, headers=headers)
        assert response.status_code == (403 if role == "Viewer" else 200)
        assert api.put(f'/api/local/accounts/{other["id"]}/cash-updates/{row["id"]}/note',
                       json=payload, headers=headers).status_code == (403 if role == "Viewer" else 404)
    assert store.account_cash_balance(account["id"])["cash"] == 80


def test_financial_evidence_real_app_routes_permissions_revision_and_ledger_boundary(tmp_path, monkeypatch):
    store = LocalPortfolioStore(tmp_path / "qa.sqlite3")
    account = _account(store)
    auth = AuthStore(store.path)
    auth.initialize()
    monkeypatch.setattr(main, "auth_store", auth)
    monkeypatch.setattr(main, "local_store", store)
    service = main.financial_risk_inputs
    candidate = dict(security_key="QA|NYSE|USD", symbol="QA", stock_market="NYSE", currency="USD",
        asset_class="OPTION", issuer_identity_verified=True, issuer_name="Synthetic issuer")
    monkeypatch.setattr(service, "inventory", lambda: [deepcopy(candidate)])
    monkeypatch.setattr(service, "_company", lambda candidate, as_of: None)
    before = store.export_data()["data"]
    endpoint = "/api/financial-risk/inputs"
    anonymous = TestClient(main.app, base_url="https://localhost:6443")
    assert anonymous.get(endpoint, params={"security_key": candidate["security_key"]}).status_code == 401
    for role in ("Viewer", "Operator"):
        username = "financialqa" + role.lower()
        user = auth.create_user(dict(username=username, first_name="Synthetic", last_name=role,
                                    role=role, password="Independent-QA-2026!"))
        with auth._connect() as conn:
            conn.execute("update app_users set must_change_password=0 where id=?", (user["id"],))
        api = TestClient(main.app, base_url="https://localhost:6443")
        session = api.post("/api/auth/login", json=dict(username=username, password="Independent-QA-2026!")).json()
        headers = {"X-CSRF-Token": session["csrf_token"]}
        current = api.get(endpoint, params={"security_key":candidate["security_key"]}).json()
        terms = deepcopy(CATALOG["cases"][-1]["baseline"]["holdings"][0]["contract"])
        terms.pop("verification_status", None)
        payload = dict(security_key=candidate["security_key"], expected_identity=current["identity_token"],
                       expected_revision=current["revision"], data={"contract":terms})
        assert api.put(endpoint, json=payload).status_code == 403
        response = api.put(endpoint, json=payload, headers=headers)
        assert response.status_code == (403 if role == "Viewer" else 200), response.text
        if role == "Operator":
            saved = response.json()
            assert saved["contract"]["verification_status"] == "user_entered"
            assert api.put(endpoint, json=payload, headers=headers).status_code == 409
            assert api.request("DELETE", endpoint, json={k:v for k,v in payload.items() if k!="data"}, headers=headers).status_code == 409
            clear = {k:v for k,v in payload.items() if k!="data"}
            clear["expected_revision"] = saved["revision"]
            assert api.request("DELETE", endpoint, json=clear, headers=headers).status_code == 200
        funding_path = "/api/financial-risk/funding"
        current_funding = api.get(funding_path,params={"account_id":account["id"]}).json()
        funding = dict(account_id=account["id"],expected_identity=current_funding["identity_token"],
            expected_revision=current_funding["revision"],data=dict(as_of="2026-11-20",notes="Synthetic borrowing terms",
                cash_status="confirmed_borrowing",currency="USD",annual_rate=.05,transferable=False))
        response = api.put(funding_path,json=funding,headers=headers)
        assert response.status_code == (403 if role == "Viewer" else 200), response.text
    after = store.export_data()["data"]
    for table in ("accounts", "transactions", "prices", "account_snapshots"):
        assert after.get(table) == before.get(table), table
    assert store.account_cash_balance(account["id"])["cash"] == 100


def test_economic_catalog_is_frozen_and_purposeful():
    digest = hashlib.sha256((ARTIFACTS / "catalog.json").read_bytes()).hexdigest()
    assert (ARTIFACTS / "catalog.sha256").read_text().split()[0] == digest
    cases = CATALOG["cases"]
    assert len(cases) == len({case["id"] for case in cases}) == 240
    families = {case["family"] for case in cases}
    assert len(families) == 24
    assert all(sum(case["family"] == family for case in cases) == 10 for family in families)
    assert all(case["purpose"] and case["oracle"] and case["baseline"] != case["projected"] for case in cases)


@pytest.fixture(scope="module")
def economic_results():
    result = subprocess.run(["node", str(ARTIFACTS / "run_economic_cases.cjs")],
        cwd=ROOT, text=True, capture_output=True, check=True)
    return {row["id"]: row for row in json.loads(result.stdout)}


@pytest.mark.parametrize("case", CATALOG["cases"], ids=lambda case: case["id"])
def test_frozen_economic_case(case, economic_results):
    row = economic_results[case["id"]]
    assert not row["failures"], "\n".join(row["failures"])


@pytest.mark.parametrize("scenario", ["long_option", "short_option", "protective_put", "vertical_spread", "future"])
def test_actual_trade_simulator_uses_live_dimensional_assessment(scenario):
    from test_trade_simulator import run_simulation

    run_simulation("const qaScenario=" + json.dumps(scenario) + r''';
const PortfolioFinancialRisk=require('./web/financial-risk.js');
const ctx=simulationContext();ctx.accounts=[account('us1','USA',1000)];
const terms=(overrides={})=>({kind:'option',as_of:'2026-10-30',notes:'Independent synthetic terms',verification_status:'user_entered',
 underlying_key:'issuer:STK',underlying_price:100,multiplier:100,maturity_date:'2026-10-30',
 option_type:'call',strike:100,exercise_style:'european',settlement:'cash',implied_volatility:.2,
 risk_free_rate:0,dividend_yield:0,premium_fully_paid:true,quote_basis:'per_unit',market_value_basis:'market_value',margin_posted:0,...overrides});
function instrument(symbol,contract,mark){
 const row=stock(symbol);row.holding.asset_class=contract.kind==='future'?'FUTURE':'OPTION';
 row.holding.quantity=0;row.holding.market_value=0;row.financial_risk={security_key:symbol,contract};
 row.stress_risk.security_key=symbol;row.stress_risk.issuer_identity_verified=true;
 row.price_ranges={'1m':{current:mark,current_date:'2026-10-29'}};return row;
}
const call=instrument('CALL',terms(),5),put=instrument('PUT',terms({option_type:'put',strike:90}),3);
const short=instrument('HIGH',terms({strike:110,premium_fully_paid:false}),2);
const future=instrument('FUT',terms({kind:'future',multiplier:10,futures_price:100,market_value_basis:'unsettled_pnl',margin_in_cash:true,margin_account_id:'us1'}),100);
const shares=stock('STK',10000);shares.stress_risk.issuer_identity_verified=true;
const entry=security=>({symbol:security.holding.symbol,stock_market:'NASDAQ',security});
ctx.securities=[call,put,short,future].map(entry);let trades,expectedEquity=1000,expectedCash;
if(qaScenario==='long_option'){trades=[trade({symbol:'CALL',quantity:1})];expectedCash=500;}
if(qaScenario==='short_option'){trades=[trade({symbol:'CALL',action:'SHORT',quantity:1})];expectedCash=1500;}
if(qaScenario==='future'){trades=[trade({symbol:'FUT',quantity:1})];expectedCash=1000;}
if(qaScenario==='protective_put'){
 ctx.items=[shares];ctx.accounts[0].initial_cash=300;trades=[trade({symbol:'PUT',quantity:1})];expectedEquity=10300;expectedCash=0;
}
if(qaScenario==='vertical_spread'){trades=[trade({symbol:'CALL',quantity:1}),trade({id:'short',symbol:'HIGH',action:'SHORT',quantity:1})];expectedCash=700;}
const frozen=JSON.stringify(ctx),result=simulator.simulate(ctx,trades,adapters);
assert.equal(result.status,'ok',JSON.stringify(result));assert.equal(JSON.stringify(ctx),frozen,'simulation altered source context');
assert.equal(result.total.before.netValue,expectedEquity);assert.equal(result.total.after.netValue,expectedEquity);
assert.equal(result.accounts[0].after.cash,expectedCash);
const a=result.accounts[0].after.risk.assessment,t=result.total.after.risk.assessment;
assert.equal(t.model,PortfolioFinancialRisk.MODEL);assert.equal(t.as_of,'2026-10-30');
assert.equal(t.net_equity,expectedEquity);assert.equal(a.net_equity,expectedEquity);
assert.deepEqual(a.securities,t.securities,'one account total/security parity');
const severe=t.severe.scenarios.find(s=>s.name==='issuer_near_total:issuer:STK');
if(qaScenario==='long_option')assert.equal(severe.loss,500);
if(qaScenario==='short_option')assert.equal(t.severe.scenarios.find(s=>s.name==='issuer_jump:issuer:STK').loss,19500);
if(qaScenario==='protective_put')assert.ok(Math.abs(severe.loss-1300)<1e-6,JSON.stringify(severe));
if(qaScenario==='vertical_spread')assert.equal(severe.loss,300);
if(qaScenario==='future'){
 assert.equal(t.securities[0].notional,1000);assert.equal(result.total.after.economicExposure,1000);
 assert.equal(severe.loss,990,'future economic loss must not depend on posted margin');
}
''')


def test_issuer_identity_joint_pooling_and_unknown_denominators():
    script = r'''
const assert=require('node:assert/strict'),api=require('./web/financial-risk.js');
const item=(symbol,issuer,value,account='a')=>({holding:{symbol,account_id:account,currency:'USD',asset_class:'EQUITY',quantity:value,market_value:value},
 stress_risk:{security_key:symbol,issuer_id:issuer,issuer_identity_verified:true,currency_exposures:{USD:1},parameters:{instrument_kind:'equity'}},financial_risk:{security_key:symbol},price_ranges:{'1d':{current:1,current_date:'2026-11-20'}}});
const options={baseCurrency:'USD',asOf:'2026-11-20',cashAccounts:[]};
const aliases=api.calculate([item('A','sec:000123',50),item('B','sec:123',50)],options);
assert.equal(aliases.exposures.issuers.length,1,'padded SEC CIKs represent one legal issuer');
assert.equal(aliases.exposures.issuers[0].value,100);
assert.equal(aliases.severe.loss,99,'same-issuer lots cannot receive artificial diversification');
const pair=[item('LONG','sec:123',100,'a'),item('SHORT','sec:123',-100,'b')];
const pooled=api.calculate(pair,{...options,cashAccounts:[{account_id:'a',currency:'USD',value:0},{account_id:'b',currency:'USD',value:200}]});
assert.equal(pooled.net_equity,200);assert.equal(pooled.severe.loss,0,'opposite exposures must pool in one common scenario');
const insolvent=api.calculate([item('A','sec:123',100)],{...options,cashAccounts:[{account_id:'a',currency:'USD',value:-150}]});
assert.equal(insolvent.net_equity,-50);assert.equal(insolvent.severe.loss_pct,null);
const missing=api.calculate([item('A','sec:123',100)],{...options,normalizeField:()=>null});
assert.equal(missing.net_equity,null);assert.equal(missing.severe.loss_pct,null);assert.equal(missing.historical.probability,null);
assert.notEqual(missing.severe.status,'ok');
'''
    result = subprocess.run(["node"],input=script,cwd=ROOT,text=True,capture_output=True)
    assert result.returncode == 0,result.stderr


def test_funding_account_switch_ignores_late_previous_account_response():
    source = (ROOT / "web/financial-risk-ui.js").read_text()
    start = source.index("async function loadFinancialFunding(")
    end = re.search(r"^}", source[start:], re.M).end()
    script = source[start:start + end] + r'''
const assert=require('node:assert/strict');
const targets=new Map();const $=id=>{if(!targets.has(id))targets.set(id,{innerHTML:'',textContent:''});return targets.get(id);};
const t=x=>x,esc=x=>String(x??''),currencyDisplayLabel=x=>x,canWrite=()=>false;
const financialRiskProvenance=()=>'',financialRiskField=()=>'',financialRiskSelect=()=>'';
let financialRiskView={account:'a'},pending={};
const api=url=>new Promise(resolve=>{pending[new URL(url,'http://localhost').searchParams.get('account_id')]=resolve;});
(async()=>{
 const a=loadFinancialFunding();financialRiskView.account='b';const b=loadFinancialFunding();
 pending.b({account_id:'b',currency:'EUR',revision:2,data:{notes:'Account B'}});await b;
 pending.a({account_id:'a',currency:'USD',revision:1,data:{notes:'Account A'}});await a;
 assert.equal(financialRiskView.funding.account_id,'b','late account A funding must not overwrite account B');
})().catch(e=>{console.error(e);process.exitCode=1;});
'''
    result = subprocess.run(["node"],input=script,cwd=ROOT,text=True,capture_output=True)
    assert result.returncode == 0,result.stderr


def test_dated_marks_joint_factors_and_derivative_economic_units():
    script=r'''
const assert=require('node:assert/strict'),api=require('./web/financial-risk.js');
const stock=(id,value=100,sector='technology',country='US')=>({holding:{symbol:id,account_id:'a',currency:'USD',asset_class:'EQUITY',quantity:value,market_value:value,sector},
 stress_risk:{security_key:id,issuer_id:'issuer:'+id,issuer_identity_verified:true,country_code:country,currency_exposures:{USD:1},parameters:{instrument_kind:'equity'}},
 financial_risk:{security_key:id,company:{as_of:'2026-11-20',notes:'Synthetic dated business exposure',sector,business_exposures:[{dimension:'country',key:country,weight:1}]}},price_ranges:{'1d':{current:1,current_date:'2026-11-20'}}});
const options={baseCurrency:'USD',asOf:'2026-11-20',cashAccounts:[]};
for(const stamp of [undefined,'2026-11-12','2026-11-21']){
 const s=stock('STALE');s.price_ranges['1d'].current_date=stamp;const r=api.calculate([s],options);
 assert.equal(r.severe.loss,null,'missing, future or older-than-seven-day quote must not produce current severe money');
 assert.notEqual(r.historical.status,'ok');
}
const countries=['US','IL','GB','FR','DE','JP','AU','CA','CH','SE','NO','DK','NL','ES','IT','BE','SG','NZ','FI','IE'];
const sectors=['technology','healthcare','energy','materials','industrials','consumer_discretionary','consumer_staples','financials','utilities','real_estate'];
const holdings=Array.from({length:100},(_,i)=>stock('I'+i,1,sectors[i%10],countries[Math.floor(i/5)]));
const diversified=api.calculate(holdings,options);
assert.equal(diversified.net_equity,100);assert.ok(Math.abs(diversified.severe.loss-40)<1e-7,'100 supported country/sector/issuer exposures still have common market loss');
assert.equal(diversified.severe.scenarios.find(s=>s.name==='sector_down:technology').loss,5);
assert.equal(diversified.severe.scenarios.find(s=>s.name==='economic_country_down:US').loss,2.5);
const terms={kind:'option',as_of:'2026-11-20',notes:'Synthetic independent terms',verification_status:'user_entered',underlying_key:'issuer:U',underlying_price:100,multiplier:100,
 maturity_date:'2027-11-20',option_type:'call',strike:100,exercise_style:'european',settlement:'cash',implied_volatility:.2,risk_free_rate:.03,dividend_yield:0,
 premium_fully_paid:true,quote_basis:'per_unit',market_value_basis:'market_value',margin_posted:0};
assert.equal(api.repriceContract(terms,2,100,'2026-11-20',5),0,'unchanged factors must preserve observed option mark');
assert.ok(api.repriceContract(terms,2,100,'2026-11-20',5,.3)>0,'increased volatility raises long vanilla option value');
const derivative=stock('D',1000);derivative.holding.asset_class='OPTION';derivative.holding.quantity=2;derivative.financial_risk.contract=terms;
let d=api.calculate([derivative],options);
assert.equal(d.securities[0].market_value,1000);assert.equal(d.securities[0].notional,20000);assert.equal(d.gross_exposure,20000);
assert.equal(d.exposures.issuers.find(x=>x.key==='issuer:U').value,20000,'issuer economic units equal underlying notional, separate from premium');
derivative.holding.asset_class='FUTURE';derivative.holding.quantity=1;derivative.holding.market_value=0;
derivative.financial_risk.contract={...terms,kind:'future',multiplier:10,futures_price:100,market_value_basis:'unsettled_pnl',margin_in_cash:true,margin_account_id:'a',margin_posted:100};
d=api.calculate([derivative],{...options,cashAccounts:[{account_id:'a',currency:'USD',value:1000}]});
assert.equal(d.net_equity,1000);assert.equal(d.securities[0].notional,1000);assert.equal(d.gross_exposure,1000);
assert.equal(d.exposures.issuers.find(x=>x.key==='issuer:U').value,1000);
const liquid=stock('LIQ',100);liquid.volume=999999;
assert.equal(api.calculate([liquid],options).securities[0].liquidity.status,'unknown','undated top-level volume is not evidence');
liquid.financial_risk.history={source:'Synthetic dated volumes',basis:'close',prices:Array.from({length:20},(_,i)=>({date:new Date(Date.parse('2026-11-20T00:00:00Z')-i*86400000).toISOString().slice(0,10),close:1,volume:1000}))};
let liquidity=api.calculate([liquid],options).securities[0].liquidity;
assert.equal(liquidity.average_daily_volume_20d,1000);assert.equal(liquidity.position_share_of_daily_volume_pct,10);
assert.equal(liquidity.status,'partial');assert.equal(liquidity.executable_depth,null,'daily volume does not establish executable depth');
for(const row of liquid.financial_risk.history.prices)row.date=new Date(Date.parse(row.date+'T00:00:00Z')-30*86400000).toISOString().slice(0,10);
assert.equal(api.calculate([liquid],options).securities[0].liquidity.average_daily_volume_20d,null,'stale volume cannot establish current liquidity');
'''
    result=subprocess.run(["node"],input=script,cwd=ROOT,text=True,capture_output=True)
    assert result.returncode==0,result.stderr


def test_economic_currency_exposure_does_not_follow_listing_currency():
    script=r'''
const assert=require('node:assert/strict'),api=require('./web/financial-risk.js');
const item={holding:{symbol:'EURBUSINESS',account_id:'a',currency:'USD',asset_class:'EQUITY',quantity:100,market_value:100},
 stress_risk:{security_key:'E',issuer_id:'issuer:e',issuer_identity_verified:true,parameters:{instrument_kind:'equity'},currency_exposures:{EUR:1}},
 financial_risk:{security_key:'E'},price_ranges:{'1d':{current:1,current_date:'2026-11-20'}}};
const options={baseCurrency:'USD',asOf:'2026-11-20',cashAccounts:[]};
let a=api.calculate([item],options),scenario=a.severe.scenarios.find(s=>s.name==='market_down:fx_down');
assert.ok(Math.abs(scenario.loss-49)<1e-8,'100*(1-(1-.4)*(1-.15))=49 for verified EUR exposure despite USD listing');
item.stress_risk.currency_exposures={EUR:.5,USD:.5};a=api.calculate([item],options);
scenario=a.severe.scenarios.find(s=>s.name==='market_down:fx_down');
assert.ok(Math.abs(scenario.loss-44.5)<1e-8,'half EUR exposure gives 7.5% portfolio FX change compounded after local return');
item.stress_risk.currency_exposures={EUR:.2,USD:.2};a=api.calculate([item],options);
assert.equal(a.severe.status,'incomplete','incomplete currency weights cannot be normalized into known exposure');
assert.ok(a.gaps.some(g=>g.code==='economic_fx'));
'''
    result=subprocess.run(["node"],input=script,cwd=ROOT,text=True,capture_output=True)
    assert result.returncode==0,result.stderr


def test_credit_opinions_match_the_obligation_and_cross_currency_contract_is_unknown():
    script=r'''
const assert=require('node:assert/strict'),api=require('./web/financial-risk.js');
const opinion=(scope,rating)=>({scope,rating,agency:'sp',status:'rated',scale:'global',term:'long_term',verified:true});
function item(kind){return {holding:{symbol:'Q',account_id:'a',currency:'USD',asset_class:kind.toUpperCase(),quantity:1,market_value:100},
 stress_risk:{security_key:'Q',issuer_id:'issuer:q',issuer_identity_verified:true,currency_exposures:{USD:1},parameters:{instrument_kind:kind},sovereign_rating:opinion('sovereign','AAA')},
 financial_risk:{security_key:'Q'},price_ranges:{'1d':{current:100,current_date:'2026-11-20'}}};}
const options={baseCurrency:'USD',asOf:'2026-11-20',cashAccounts:[]};
let s=item('equity');assert.equal(api.calculate([s],options).securities[0].credit.status,'unknown','sovereign rating cannot certify company equity');
s.stress_risk.credit_rating=[opinion('issue','AA'),opinion('issuer','BBB')];
assert.deepEqual(api.calculate([s],options).securities[0].credit.opinions.map(o=>o.rating),['BBB']);
s=item('corporate_bond');s.stress_risk.credit_rating=opinion('issuer','BB');
assert.deepEqual(api.calculate([s],options).securities[0].credit.opinions.map(o=>o.rating),['BB']);
s=item('sovereign_bond');
assert.deepEqual(api.calculate([s],options).securities[0].credit.opinions,[],'a sovereign opinion without the obligation LC/FC basis is not eligible');
assert.equal(api.calculate([s],options).securities[0].credit.calculation_status,'unavailable');
assert.equal(api.calculate([s],options).credit_coverage.required_missing,1);
s.stress_risk.parameters.sovereign_currency_basis='local_currency';
assert.deepEqual(api.calculate([s],options).securities[0].credit.opinions,[],'a known obligation basis cannot fill a missing opinion basis');
assert.equal(api.calculate([s],options).securities[0].credit.calculation_status,'unavailable');
assert.equal(api.calculate([s],options).credit_coverage.required_missing,1);
s.stress_risk.sovereign_rating.currency_basis='foreign_currency';
assert.deepEqual(api.calculate([s],options).securities[0].credit.opinions,[],'a foreign-currency opinion cannot certify a local-currency obligation');
assert.equal(api.calculate([s],options).securities[0].credit.calculation_status,'unavailable');
assert.equal(api.calculate([s],options).credit_coverage.required_missing,1);
s.stress_risk.sovereign_rating.currency_basis='local_currency';
assert.deepEqual(api.calculate([s],options).securities[0].credit.opinions.map(o=>o.rating),['AAA']);
assert.equal(api.calculate([s],options).securities[0].credit.calculation_status,'available');
assert.equal(api.calculate([s],options).credit_coverage.required_missing,0);
delete s.stress_risk.parameters.sovereign_currency_basis;
assert.deepEqual(api.calculate([s],options).securities[0].credit.opinions,[],'a known opinion basis cannot fill a missing obligation basis');
assert.equal(api.calculate([s],options).securities[0].credit.calculation_status,'unavailable');
assert.equal(api.calculate([s],options).credit_coverage.required_missing,1);
s=item('fund');s.stress_risk.credit_rating=opinion('issuer','AAA');
assert.equal(api.calculate([s],options).securities[0].credit.opinions.length,0,'manager credit is not fund holdings credit');
s=item('option');s.holding.market_value=500;s.stress_risk.credit_rating=opinion('issuer','AAA');
s.financial_risk.contract={kind:'option',as_of:'2026-11-20',notes:'Synthetic unmatched payoff currency',underlying_key:'issuer:u',underlying_currency:'EUR',underlying_price:100,multiplier:100,maturity_date:'2027-11-20',option_type:'call',strike:100,exercise_style:'european',settlement:'cash',quote_basis:'per_unit',market_value_basis:'market_value',implied_volatility:.2,risk_free_rate:.03,dividend_yield:0,premium_fully_paid:true};
const r=api.calculate([s],options);
assert.equal(r.securities[0].contract_status,'unavailable');assert.equal(r.securities[0].notional,null);
assert.equal(r.gross_exposure,null);assert.equal(r.securities[0].credit.opinions.length,0);
assert.equal(r.severe.status,'incomplete','cross-currency underlying does not establish a quanto payoff');
'''
    result=subprocess.run(["node"],input=script,cwd=ROOT,text=True,capture_output=True)
    assert result.returncode==0,result.stderr


def test_financial_context_preserves_legitimate_zero_future_unsettled_pnl():
    from app.risk_history import canonical_inputs
    item={"holding":{"symbol":"QAFUT","account_id":"a","currency":"USD","asset_class":"FUTURE",
        "quantity":1,"market_value":0},"financial_risk":{"security_key":"QAFUT|MANUAL|USD",
        "valuation":{"status":"ok","model":"current-derivative-valuation-v1","basis":"unsettled_pnl"},"contract":{
        "kind":"future","as_of":"2026-11-20","notes":"Known zero unsettled P&L, not a zero settlement price",
        "underlying_key":"issuer:u","underlying_currency":"USD","underlying_price":100,"futures_price":100,
        "multiplier":10,"maturity_date":"2027-11-20","settlement":"cash","market_value_basis":"unsettled_pnl",
        "margin_posted":0,"margin_in_cash":True,"margin_account_id":"a"}}}
    account={"id":"a","type":"Investment","currency":"USD","initial_cash":1000}
    context=canonical_inputs([item],[account],[],{"quotes":[]},"USD",allow_financial_derivatives=True)
    assert context["items"][0]["holding"]["market_value"]==0
    assert context["items"][0]["financial_risk"]["contract"]["futures_price"]==100
    from app.risk_history import RiskHistoryError
    with pytest.raises(RiskHistoryError):
        canonical_inputs([item],[account],[],{"quotes":[]},"USD")


@pytest.mark.parametrize("kind,quantity,quote,quote_basis,expected_value", [
    ("option",1,5,"per_unit",500),("option",2,5,"per_unit",1000),
    ("option",1,500,"per_contract",500),("future",1,100,"per_unit",0),
])
def test_actual_registered_source_normalization_matches_simulator_baseline(tmp_path,kind,quantity,quote,quote_basis,expected_value):
    from app.financial_risk import FinancialRiskInputs
    from app.risk_history import canonical_inputs
    store=LocalPortfolioStore(tmp_path/"registered.sqlite3")
    account=_account(store)
    # Override the helper's opening100 to the independently specified1000.
    account=store.save_account({**account,"initial_cash":1000})
    registry=store.save_manual_security({"symbol":"QAREG","name":"Synthetic registered derivative","stock_market":"MANUAL",
        "instrument_type":kind.upper(),"asset_class":kind.upper(),"option_type":"CALL","underlying_symbol":"QAUNDERLYING",
        "expiration_date":"2027-11-20","strike_price":100,"contract_multiplier":100 if kind=="option" else 10,
        "currency":"USD","location":"USA"})
    store.add_transaction({"account_db_id":account["id"],"security_id":registry["id"],"action":"ADD","quantity":quantity,
        "price_input":quote,"trade_date":"2026-11-20"})
    store.save_price({"symbol":"QAREG","stock_market":"MANUAL","price_input":quote,"price_date":"2026-11-20"})
    original=asdict(store.holdings()[0])
    candidate={**registry,"security_key":"QAREG|MANUAL|USD"}
    class NoProvider:
        def fundamentals(self,*args,**kwargs):raise AssertionError("Derivative normalization must not fetch company/provider data")
    service=FinancialRiskInputs(store=lambda:store,inventory=lambda:[{**store.manual_security_by_id(registry["id"]),"security_key":candidate["security_key"]}],cached_hub=NoProvider,annual_rows=lambda *args,**kwargs:[])
    before=service.enrich([original],as_of="2026-11-20")[0]
    assert before["holding"]["market_value"] is None and before["financial_risk"]["valuation"]["status"]=="unavailable"
    incomplete=canonical_inputs([before],[account],store.list_transactions(),{"quotes":[]},"USD",allow_financial_derivatives=True,allow_incomplete=True)
    assert incomplete["items"][0]["holding"]["market_value"] is None
    current=service.read(candidate,as_of="2026-11-20")
    terms=deepcopy(CATALOG["cases"][-1]["baseline"]["holdings"][0]["contract"])
    terms.pop("verification_status",None)
    terms.update(kind=kind,maturity_date="2027-11-20",underlying_currency="USD",quote_basis=quote_basis,
        multiplier=100 if kind=="option" else 10,margin_account_id=account["id"],margin_in_cash=True,
        market_value_basis="market_value" if kind=="option" else "unsettled_pnl",unsettled_pnl=0)
    service.update(dict(security_key=candidate["security_key"],expected_identity=current["identity_token"],
        expected_revision=current["revision"],data={"contract":terms}),{"id":"qa","role":"Operator"})
    corrected=service.enrich([original],as_of="2026-11-20")[0]
    assert corrected["holding"]["market_value"]==expected_value
    assert corrected["financial_risk"]["valuation"]["status"]=="ok"
    assert corrected["holding"]["unrealized_profit"] is None
    assert corrected["holding"]["cost_basis"]==original["holding"]["cost_basis"]
    assert asdict(store.holdings()[0])==original,"Current risk normalization cannot rewrite recorded source/cost/profit history"
    assert service.enrich([corrected],as_of="2026-11-20")[0]["holding"]["market_value"]==expected_value,"Normalization must be idempotent"
    corrected["stress_risk"]={"security_key":candidate["security_key"],"issuer_id":"issuer:underlying","issuer_identity_verified":True,
        "currency_exposures":{"USD":1},"parameters":{"instrument_kind":kind}}
    raw=dict(item=corrected,account=account,transactions=store.list_transactions(),expected_value=expected_value)
    script=r'''
const fs=require('node:fs'),assert=require('node:assert/strict'),risk=require('./web/financial-risk.js'),sim=require('./web/trade-simulator.js');
const raw=JSON.parse(fs.readFileSync(0,'utf8')),asOf='2026-11-20T12:00:00Z',calc=(items,options)=>({assessment:risk.calculate(items,options)});
const current=risk.calculate([raw.item],{baseCurrency:'USD',asOf,cashAccounts:[{account_id:raw.account.id,currency:'USD',value:1000}]});
const c={accounts:[raw.account],items:[raw.item],transactions:raw.transactions,securities:[{symbol:'QAREG',stock_market:'MANUAL',security:raw.item}],base_currency:'USD',fx_quotes:[],calculated_at:asOf};
const simulated=sim.simulate(c,[{id:'buy',accountId:raw.account.id,symbol:'QAREG',market:'MANUAL',action:'BUY',quantity:1,priceInput:'',fee:0}],{risk:calc,horizon:()=>1,derivative:()=>true});
assert.equal(simulated.status,'ok',JSON.stringify(simulated.errors));
assert.equal(current.net_equity,1000+raw.expected_value);assert.equal(simulated.total.before.netValue,current.net_equity);
assert.equal(simulated.total.before.risk.assessment.net_equity,current.net_equity);assert.equal(simulated.total.after.netValue,current.net_equity);
assert.equal(simulated.accounts[0].before.risk.assessment.net_equity,current.net_equity);
assert.equal(current.securities[0].market_value,raw.expected_value);
'''
    result=subprocess.run(["node","-e",script],input=json.dumps(raw),cwd=ROOT,text=True,capture_output=True)
    assert result.returncode==0,result.stderr
    if kind=="option" and quantity==1 and quote_basis=="per_unit":
        frozen=deepcopy(corrected)
        store.save_manual_security({**registry,"strike_price":101})
        changed=service.read(service.inventory()[0],as_of="2026-11-20")
        assert changed["identity_token"]!=current["identity_token"] and changed["contract"] is None
        assert service.enrich([original],as_of="2026-11-20")[0]["holding"]["market_value"] is None
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as stale:
            service.update(dict(security_key=candidate["security_key"],expected_identity=current["identity_token"],
                expected_revision=1,data={"contract":terms}),{"id":"qa","role":"Operator"})
        assert stale.value.status_code==409
        assert corrected==frozen,"A registered-term change cannot mutate an earlier frozen assessment input"
        assert store.account_cash_balance(account["id"])["cash"]==1000


@pytest.mark.parametrize("case",FUTURE_ACCOUNT_CASES,ids=lambda c:c["id"])
def test_same_registered_future_keeps_each_account_actual_values(tmp_path,case):
    from app.financial_risk import FinancialRiskInputs
    store=LocalPortfolioStore(tmp_path/"future-accounts.sqlite3")
    registry=store.save_manual_security({"symbol":"QAJOINTFUT","name":"Synthetic shared future","stock_market":"MANUAL",
        "instrument_type":"FUTURE","asset_class":"FUTURE","currency":"USD","location":"USA","contract_multiplier":10,"expiration_date":"2027-11-20"})
    aliases={}
    for row in case["accounts"]:
        account=_account(store,row["id"])
        account=store.save_account({**account,"initial_cash":row["cash"]})
        aliases[row["id"]]=account
        store.add_transaction({"account_db_id":account["id"],"security_id":registry["id"],"action":"SHORT" if row["quantity"]<0 else "ADD",
            "quantity":abs(row["quantity"]),"price_input":0,"trade_date":"2026-11-20"})
    store.save_price({"symbol":"QAJOINTFUT","stock_market":"MANUAL","price_input":100,"price_date":"2026-11-20"})
    candidate={**registry,"security_key":"QAJOINTFUT|MANUAL|USD"}
    class NoProvider:
        def fundamentals(self,*args,**kwargs):raise AssertionError("Future source must not call providers")
    service=FinancialRiskInputs(store=lambda:store,inventory=lambda:[candidate],cached_hub=NoProvider,annual_rows=lambda *args,**kwargs:[])
    for row in case["accounts"]:
        if "unsettled_pnl" not in row:continue
        current=service.read(candidate,as_of="2026-11-20")
        terms=dict(kind="future",as_of="2026-11-20",notes="Independent account-bound actual settlement P&L",underlying_key="issuer:U",
            underlying_currency="USD",underlying_price=100,futures_price=100,multiplier=10,maturity_date="2027-11-20",settlement="cash",
            market_value_basis="unsettled_pnl",unsettled_pnl=row["unsettled_pnl"],margin_posted=row["margin_posted"],
            margin_in_cash=True,margin_account_id=aliases[row["id"]]["id"])
        service.update(dict(security_key=candidate["security_key"],expected_identity=current["identity_token"],
            expected_revision=current["revision"],data={"contract":terms}),{"id":"qa","role":"Operator"})
    original=[asdict(item) for item in store.holdings()]
    enriched=service.enrich(original,as_of="2026-11-20")
    for item in enriched:
        item["stress_risk"]={"security_key":candidate["security_key"],"issuer_id":"issuer:U","issuer_identity_verified":True,
            "currency_exposures":{"USD":1},"parameters":{"instrument_kind":"future"}}
    by_account={item["holding"]["account_id"]:item for item in enriched}
    for row in case["accounts"]:
        actual=by_account[aliases[row["id"]]["id"]]
        assert actual["holding"]["market_value"]==row.get("unsettled_pnl")
        if "unsettled_pnl" in row:assert actual["financial_risk"]["contract"]["margin_posted"]==row["margin_posted"]
    assert [asdict(item) for item in store.holdings()]==original
    payload=dict(items=enriched,accounts=[{"id":a["id"],"alias":alias,"cash":store.account_cash_balance(a["id"])["cash"]} for alias,a in aliases.items()],oracle=case["expected"])
    script=r'''
const fs=require('node:fs'),assert=require('node:assert/strict'),risk=require('./web/financial-risk.js'),raw=JSON.parse(fs.readFileSync(0,'utf8'));
const near=(a,b)=>b===null?assert.equal(a,null):assert.ok(typeof a==='number'&&Math.abs(a-b)<1e-7,`${a} != ${b}`);
const cash=raw.accounts.map(a=>({account_id:a.id,currency:'USD',value:a.cash}));
const options={asOf:'2026-11-20',baseCurrency:'USD',cashAccounts:cash};
const total=risk.calculate(raw.items,options),accounts={};near(total.net_equity,raw.oracle.total_equity);
if(raw.oracle.gross_notional!==undefined)near(total.gross_exposure,raw.oracle.gross_notional);
if(raw.oracle.near_total_joint_loss!==undefined)near(total.severe.scenarios.find(s=>s.name==='issuer_near_total:issuer:U').loss,raw.oracle.near_total_joint_loss);
if(raw.oracle.joint_severe_loss!==undefined)near(total.severe.loss,raw.oracle.joint_severe_loss);
for(const a of raw.accounts){const r=risk.calculate(raw.items.filter(i=>i.holding.account_id===a.id),{...options,cashAccounts:cash.filter(c=>c.account_id===a.id)});accounts[a.alias]=r;near(r.net_equity,raw.oracle.account_equity[a.alias]);if(raw.oracle.individual_severe_loss)near(r.severe.loss,raw.oracle.individual_severe_loss[a.alias]);}
process.stdout.write(JSON.stringify({model:total.model,as_of:total.as_of,total,accounts}));
'''
    result=subprocess.run(["node","-e",script],input=json.dumps(payload),cwd=ROOT,text=True,capture_output=True)
    assert result.returncode==0,result.stderr
    if os.environ.get("QA_RETAIN_FUTURE_ACCOUNT_RESULTS")=="1":
        def redact(value):
            if isinstance(value,dict):return {k:redact(v) for k,v in value.items() if "token" not in k.lower()}
            if isinstance(value,list):return [redact(v) for v in value]
            return value
        record={"case":case,"raw":redact(payload),"actual":json.loads(result.stdout),"verdict":"pass",
            "engine_sha256":hashlib.sha256((ROOT/"web/financial-risk.js").read_bytes()).hexdigest(),
            "source_bridge_sha256":hashlib.sha256((ROOT/"app/financial_risk.py").read_bytes()).hexdigest()}
        (ARTIFACTS/f'per-account-future-results-{case["id"]}.json').write_text(json.dumps(record,indent=2))
    if case["id"]=="different_account_pnl":
        a_id,b_id=aliases["a"]["id"],aliases["b"]["id"]
        first=next(tx for tx in store.list_transactions() if tx["account_db_id"]==a_id)
        store.update_transaction(first["id"],{"comments":"Annotation only; no economic trade changes"})
        still_current=service.enrich([asdict(item) for item in store.holdings()],as_of="2026-11-20")
        assert next(i for i in still_current if i["holding"]["account_id"]==a_id)["holding"]["market_value"]==-20
        # Equal BUY/SELL restores quantity and cash but creates a different
        # actual position history. Prior absolute P&L must not silently survive.
        for action in ("BUY","SELL"):
            store.add_transaction({"account_db_id":a_id,"security_id":registry["id"],"action":action,
                "quantity":1,"price_input":100,"trade_date":"2026-11-20"})
        source=[asdict(item) for item in store.holdings()]
        assert next(i for i in source if i["holding"]["account_id"]==a_id)["holding"]["quantity"]==1
        assert store.account_cash_balance(a_id)["cash"]==1000
        stale=service.enrich(source,as_of="2026-11-20")
        assert next(i for i in stale if i["holding"]["account_id"]==a_id)["holding"]["market_value"] is None
        assert next(i for i in stale if i["holding"]["account_id"]==b_id)["holding"]["market_value"]==40
        public=service.read(candidate,as_of="2026-11-20")["position_values"]
        assert public[a_id]["binding_status"]=="unavailable" and public[b_id]["binding_status"]=="ok"


def test_position_editor_uses_selected_account_amounts_and_provenance():
    source=(ROOT/"web/financial-risk-ui.js").read_text()
    start=source.index("function financialRiskPositionContract(")
    end=re.search(r"^}",source[start:],re.M).end()
    script=source[start:start+end]+r'''
const assert=require('node:assert/strict');
const evidence={local_data:{contract:{kind:'future',multiplier:10,underlying_price:100,as_of:'2026-11-20',notes:'Account B source',margin_account_id:'b',unsettled_pnl:40,margin_posted:200}},
 position_values:{a:{as_of:'2026-11-19',notes:'Account A source',margin_account_id:'a',unsettled_pnl:-20,margin_posted:100,margin_in_cash:true},b:{as_of:'2026-11-20',notes:'Account B source',margin_account_id:'b',unsettled_pnl:40,margin_posted:200,margin_in_cash:true}}};
const original=JSON.stringify(evidence),a=financialRiskPositionContract(evidence,'a'),b=financialRiskPositionContract(evidence,'b'),missing=financialRiskPositionContract(evidence,'c');
assert.equal(a.unsettled_pnl,-20);assert.equal(a.margin_posted,100);assert.equal(a.notes,'Account A source');assert.equal(a.as_of,'2026-11-19');
assert.equal(b.unsettled_pnl,40);assert.equal(b.margin_posted,200);assert.equal(b.notes,'Account B source');
assert.equal(missing.unsettled_pnl,undefined);assert.equal(missing.margin_posted,undefined);assert.equal(missing.notes,undefined);assert.equal(missing.as_of,undefined);
assert.equal(missing.margin_account_id,'c');assert.equal(missing.multiplier,10);assert.equal(JSON.stringify(evidence),original);
'''
    result=subprocess.run(["node"],input=script,cwd=ROOT,text=True,capture_output=True)
    assert result.returncode==0,result.stderr


def test_external_future_collateral_matches_dashboard_account_and_engine_equity():
    source=(ROOT/"web/app.js").read_text()
    functions=[]
    for name in ("financialExternalCollateral","groupByAccount","normalizedField","normalizedAmount"):
        start=source.index(f"function {name}(")
        end=re.search(r"^}",source[start:],re.M).end()
        functions.append(source[start:start+end])
    script="\n".join(functions)+r'''
const assert=require('node:assert/strict'),risk=require('./web/financial-risk.js');
const state={baseCurrency:'USD',fxRates:{},localTransactions:[]},cleanSourceLabel=x=>String(x||''),accountLabel=a=>a.id;
const accounts=[{id:'a',currency:'USD',initial_cash:1000,type:'Investment'},{id:'b',currency:'USD',initial_cash:1000,type:'Investment'}];
const portfolioAccounts=()=>accounts,accountCashBalance=a=>a.initial_cash;
function future(account,margin){return {holding:{symbol:'FUT',account_id:account,account,account_type:'Investment',currency:'USD',asset_class:'FUTURE',quantity:1,market_value:0,unrealized_profit:null},
 price_ranges:{'1m':{current:100,current_date:'2026-11-20'}},stress_risk:{security_key:'FUT',issuer_id:'issuer:u',issuer_identity_verified:true,currency_exposures:{USD:1},parameters:{instrument_kind:'future'}},
 financial_risk:{security_key:'FUT',valuation:{status:'ok'},contract:{kind:'future',as_of:'2026-11-20',notes:'Independent outside-cash collateral',underlying_key:'issuer:u',underlying_currency:'USD',underlying_price:100,futures_price:100,multiplier:10,maturity_date:'2027-11-20',settlement:'cash',market_value_basis:'unsettled_pnl',unsettled_pnl:0,margin_account_id:account,margin_posted:margin,margin_in_cash:false}}};}
const items=[future('a',100),future('b',200)],groups=groupByAccount(items);
assert.equal(financialExternalCollateral(items[0]),100);assert.equal(groups.find(g=>g.accountId==='a').value,1100);assert.equal(groups.find(g=>g.accountId==='b').value,1200);
const total=risk.calculate(items,{asOf:'2026-11-20',baseCurrency:'USD',cashAccounts:accounts.map(a=>({account_id:a.id,currency:'USD',value:1000}))});
assert.equal(total.net_equity,2300);assert.equal(groups.reduce((v,g)=>v+g.value,0),total.net_equity);
items[0].financial_risk.contract.margin_in_cash=true;
assert.equal(financialExternalCollateral(items[0]),0);assert.equal(groupByAccount(items).find(g=>g.accountId==='a').value,1000,'already included margin cannot be counted twice');
items[1].financial_risk.contract.margin_account_id='wrong';
assert.equal(financialExternalCollateral(items[1]),0,'another account collateral cannot be assigned here');
'''
    result=subprocess.run(["node"],input=script,cwd=ROOT,text=True,capture_output=True)
    assert result.returncode==0,result.stderr


def test_future_expiry_gates_active_notional_but_preserves_known_cash_pnl():
    script=r'''
const assert=require('node:assert/strict'),risk=require('./web/financial-risk.js');
function future(maturity){return {holding:{symbol:'EXPIRED',account_id:'a',currency:'USD',asset_class:'FUTURE',quantity:1,market_value:5},
 price_ranges:{'1m':{current:100,current_date:'2026-11-20'}},stress_risk:{security_key:'F',issuer_identity_verified:true,issuer_id:'issuer:u',currency_exposures:{USD:1},parameters:{instrument_kind:'future'}},
 financial_risk:{security_key:'F',valuation:{status:'ok'},contract:{kind:'future',as_of:'2026-11-20',notes:'Known settlement receivable; active maturity must be established',underlying_key:'issuer:u',underlying_currency:'USD',underlying_price:100,futures_price:100,multiplier:10,maturity_date:maturity,settlement:'cash',market_value_basis:'unsettled_pnl',unsettled_pnl:5,margin_posted:0,margin_in_cash:true,margin_account_id:'a'}}};}
const options={asOf:'2026-11-20',baseCurrency:'USD',cashAccounts:[{account_id:'a',currency:'USD',value:1000}]};
for(const maturity of [undefined,'2026-11-19']){const r=risk.calculate([future(maturity)],options);assert.equal(r.net_equity,1005);assert.equal(r.securities[0].contract_status,'unavailable');assert.equal(r.securities[0].notional,null,'an expired/missing-maturity contract does not establish active current underlying exposure');assert.equal(r.gross_exposure,null);assert.equal(r.severe.loss,null);}
assert.equal(risk.calculate([future('2026-11-20')],options).securities[0].notional,1000,'exact date retained as conditional pre-settlement scenario');
'''
    result=subprocess.run(["node"],input=script,cwd=ROOT,text=True,capture_output=True)
    assert result.returncode==0,result.stderr


def test_future_full_sale_cannot_make_unknown_current_positions_look_cash_only():
    source=(ROOT/"web/app.js").read_text()
    start=source.index("function financialRiskSourceIssues(")
    end=re.search(r"^}",source[start:],re.M).end()
    script=source[start:start+end]+r'''
const assert=require('node:assert/strict'),risk=require('./web/financial-risk.js');
const state={riskAsOf:'2026-11-20T12:00:00Z',localTransactions:[{account_db_id:'a',action:'SELL',quantity:10,trade_date:'2026-11-21'}],financialSourceIssues:['future_transactions'],financialSourceAccounts:['a']};
const a={asOf:state.riskAsOf,baseCurrency:'USD',cashAccounts:[{account_id:'a',currency:'USD',value:1000}]};
let issues=financialRiskSourceIssues([],a);assert.deepEqual(issues,['future_transactions']);
let r=risk.calculate([],{...a,sourceIssues:issues});assert.equal(r.net_equity,null);assert.equal(r.gross_exposure,null);assert.equal(r.severe.loss,null);assert.equal(r.funding[0].signed_cash,1000,'known ledger cash remains readable separately');
const b={...a,cashAccounts:[{account_id:'b',currency:'USD',value:1000}]};
assert.deepEqual(financialRiskSourceIssues([],b),[]);assert.equal(risk.calculate([],{...b,sourceIssues:[]}).net_equity,1000,'unaffected account retains its current assessment');
state.financialSourceIssues=[];state.financialSourceAccounts=[];state.localTransactions=[{account_db_id:'a',action:'DIVIDEND',trade_date:'2026-11-21'}];
assert.deepEqual(financialRiskSourceIssues([],a),[],'future cash-only entries do not alter current security quantity');
'''
    result=subprocess.run(["node"],input=script,cwd=ROOT,text=True,capture_output=True)
    assert result.returncode==0,result.stderr


def test_empty_future_source_withholds_legacy_zero_and_frozen_simulation_stays_captured():
    from test_trade_simulator import run_simulation
    run_simulation(r'''
const PortfolioFinancialRisk=require('./web/financial-risk.js');
const options={asOf:'2026-10-30T12:00:00Z',baseCurrency:'USD',cashAccounts:[{account_id:'us1',currency:'USD',value:1000}]};
const unknown=riskScoreForItems([],{...options,sourceIssues:['future_transactions']});
assert.equal(unknown.score,null);assert.equal(unknown.estimated_score,null);assert.equal(unknown.assessment.net_equity,null);
assert.equal(unknown.assessment.funding[0].signed_cash,1000);assert.equal(unknown.assessment.funding[0].variation_margin,null);
const clean=riskScoreForItems([],{...options,sourceIssues:[]});assert.equal(clean.score,0);assert.equal(clean.assessment.net_equity,1000);
state.financialSourceIssues=['future_transactions'];state.financialSourceAccounts=['us1'];state.financialRevision='live changed';
state.localTransactions=[{account_db_id:'us1',action:'SELL',trade_date:'2026-10-31',quantity:1,price:1}];
const ctx=simulationContext();ctx.financial_revision='captured-financial';ctx.securities[0].security.stress_risk.issuer_identity_verified=true;
const actual=simulator.simulate(ctx,[trade({quantity:1})],adapters);
assert.equal(actual.status,'ok');assert.equal(actual.total.after.risk.assessment.net_equity,100000,'captured source must not inherit later live transactions');
assert.equal(actual.total.after.risk.assessment.source_revision,'captured-financial');
''')


def test_current_python_financial_context_flags_missing_future_position_account_only(monkeypatch):
    initial={"model":"portfolio-risk-v4","base_currency":"USD","items":[{"holding":{"symbol":"B","account_id":"b","market_value":100}}],
        "accounts":[{"id":"a","initial_cash":1000,"currency":"USD"},{"id":"b","initial_cash":1000,"currency":"USD"}],
        "transactions":[{"account_db_id":"a","action":"SELL","trade_date":"2099-01-01"},
                        {"account_db_id":"b","action":"DIVIDEND","trade_date":"2099-01-01"}]}
    def saved_inputs(currency,**options):
        assert currency=="USD" and options=={"saved_only":True,"financial_view":True}
        return deepcopy(initial)
    monkeypatch.setattr(main,"_risk_history_inputs",saved_inputs)
    current=main.financial_risk_context("USD")
    assert current["source_issues"]==["future_transactions"]
    assert current["source_issue_accounts"]==["a"]
    assert current["items"][0]["holding"]["market_value"]==100
    assert current["accounts"][0]["initial_cash"]==1000
