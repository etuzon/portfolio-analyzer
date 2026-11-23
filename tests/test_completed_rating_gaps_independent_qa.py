"""Independent acceptance for completed searches versus absent risk evidence.

Synthetic observations only; no runtime database, provider or signed-in session.
"""
from copy import deepcopy
import base64
from datetime import datetime, timezone
from pathlib import Path
import subprocess

import pytest

from app.risk_input_retrieval import missing_fields
from test_ai_research_targets import complete_risk

ROOT = Path(__file__).resolve().parents[1]


def negative_research():
    checked = datetime.now(timezone.utc).isoformat()
    return {"status": "completed_no_rating", "research_stale": False,
            "checked_at": checked, "agencies": [
                {"agency": agency, "status": "unavailable", "research_status": "completed_no_rating",
                 "reason_code": "no_rating_found", "research_stale": False, "checked_at": checked}
                for agency in ("moodys", "sp", "fitch")]}


def test_unknown_country_has_its_own_task_before_a_dependent_rating_can_be_researched():
    item = complete_risk()
    item.update(country=None, country_rating=None, currency_exposures=None, credit_research=negative_research())
    item["parameters"].pop("country_currency")
    gaps = set(missing_fields(item, {"asset_class": "EQUITY"}))
    assert {"country", "fx", "country_currency"} <= gaps
    assert "country_rating" not in gaps
    item["country"] = {"country_code": "US", "basis": "issuer_domicile_proxy"}
    gaps = set(missing_fields(item, {"asset_class": "EQUITY"}))
    assert {"country_rating", "country_exposure", "fx", "country_currency"} <= gaps
    assert "country" not in gaps


def test_negative_company_search_never_completes_an_identified_countrys_sovereign_evidence():
    item = complete_risk()
    item.update(country_rating=None, credit_research=negative_research())
    assert missing_fields(item, {"asset_class": "EQUITY"}) == ["country_rating"]


def test_completed_bond_rating_search_removes_only_its_research_task():
    item = complete_risk("corporate_bond")
    item.update(credit_rating=None, credit_research=negative_research())
    assert "credit_rating" not in missing_fields(item, {"asset_class": "BOND"})
    assert item["credit_rating"] is None
    item["country_rating"] = None
    assert missing_fields(item, {"asset_class": "BOND"}) == ["country_rating"]


@pytest.mark.parametrize("case", ["unchecked", "error", "blocked", "partial", "stale", "future", "wrong_scope", "legacy", "missing_agency"])
def test_inconclusive_bond_rating_searches_remain_actionable(case):
    item = complete_risk("corporate_bond")
    item.update(credit_rating=None, credit_research=negative_research())
    research = item["credit_research"]
    if case in {"unchecked", "error", "blocked", "partial"}:
        research["status"] = {"unchecked": "not_checked", "error": "unavailable", "blocked": "unavailable", "partial": "partial"}[case]
        research["agencies"][0]["research_status"] = "unavailable"
        research["agencies"][0]["reason_code"] = {"unchecked": "not_checked", "error": "source_read_failed", "blocked": "access_denied", "partial": "research_incomplete"}[case]
    elif case == "stale":
        research["agencies"][0]["research_stale"] = True
    elif case == "future":
        research["agencies"][0]["checked_at"] = "2099-01-01T10:00:00Z"
    elif case == "wrong_scope":
        research["status"] = research["agencies"][0]["status"] = "wrong_scope"
    elif case == "legacy":
        for row in research["agencies"]:
            row.pop("research_status")
    else:
        research["agencies"].pop()
    assert "credit_rating" in missing_fields(item, {"asset_class": "BOND"}), case


def node(body):
    result = subprocess.run(["node"], input=body, text=True, capture_output=True, cwd=ROOT)
    assert result.returncode == 0, result.stderr


JS_FIXTURES = r'''
const assert=require('node:assert/strict'),stress=require('./web/stress-risk.js'),financial=require('./web/financial-risk.js');
const asOf='2026-11-21',options={baseCurrency:'USD',asOf,cash:0,cashAccounts:[{account_id:'qa',currency:'USD',value:0}]};
const grade={status:'rated',agency:'sp',rating:'AAA',scope:'sovereign',scale:'global',term:'long_term',verified:true,source_kind:'agency_public'};
const negative=()=>({status:'completed_no_rating',research_stale:false,checked_at:asOf+'T10:00:00Z',agencies:['moodys','sp','fitch'].map(agency=>({agency,status:'unavailable',research_status:'completed_no_rating',reason_code:'no_rating_found',research_stale:false,checked_at:asOf+'T10:00:00Z'}))});
const item=(kind='equity')=>({holding:{symbol:'QA',stock_market:'NYSE',currency:'USD',asset_class:kind==='equity'?'EQUITY':'BOND',quantity:1,market_value:100,account_id:'qa'},financial_risk:{valuation_date:asOf},stress_risk:{security_key:'QA|NYSE|USD',valuation_date:asOf,issuer_id:'legal:QA',issuer_identity_verified:true,parameters:{instrument_kind:kind,country_currency:'USD',as_of:asOf,plain_nominal_noncallable:true,pricing_model:'zero_coupon_continuous',zero_coupon_confirmed:true,maturity_date:'2027-11-21',current_spread_bps:100,country_sensitivity:1},country:{country_code:'US',basis:'economic_exposure'},country_rating:grade,currency_exposures:{USD:1}}});
'''


def test_bond_numerical_coverage_and_loss_stay_incomplete_when_rating_task_is_complete():
    node(JS_FIXTURES + r'''
const before=item('corporate_bond'),after=structuredClone(before);after.stress_risk.credit_research=negative();
const a=stress.calculate([before],options),b=stress.calculate([after],options);
assert.equal(a.score,null);assert.equal(b.score,null);assert.equal(b.coverage.complete,false);
assert.equal(b.coverage.covered_value_percent,a.coverage.covered_value_percent);
assert.equal(b.stress_loss,a.stress_loss);assert.equal(b.loss_pct,a.loss_pct);
const x=financial.calculate([before],options),y=financial.calculate([after],options);
assert.equal(y.credit_coverage.required_missing,1);assert.equal(y.securities[0].credit.calculation_status,'unavailable');
assert.deepEqual(y.severe,x.severe);assert.equal(after.stress_risk.credit_rating,undefined);
''')


def test_unknown_country_dependency_does_not_hide_other_model_gaps_or_complete_coverage():
    node(JS_FIXTURES + r'''
const i=item();i.stress_risk.credit_research=negative();i.stress_risk.country=null;i.stress_risk.country_rating=null;i.stress_risk.currency_exposures=null;delete i.stress_risk.parameters.country_currency;
const result=stress.calculate([i],options),codes=result.gaps.map(g=>g.code);
assert.equal(result.coverage.complete,false);assert.equal(result.score,null);
for(const code of ['country','fx','country_currency'])assert(codes.includes(code),code);
assert(!codes.includes('country_rating'));
i.stress_risk.country={country_code:'US',basis:'issuer_domicile_proxy'};
const known=stress.calculate([i],options),knownCodes=known.gaps.map(g=>g.code);
for(const code of ['country_rating','country_exposure','fx','country_currency'])assert(knownCodes.includes(code),code);
assert.equal(known.coverage.complete,false);assert.equal(known.score,null);
''')


def test_parent_reconciliation_does_not_invent_a_rating_when_prerequisite_removes_task():
    from test_portfolio_risk_research import manager

    parent, risk_jobs, _, _ = manager()
    candidate = risk_jobs.rows[0]
    key = candidate["security_key"]
    raw = risk_jobs.values[key]
    raw["country"] = None
    raw["country_rating"] = None
    original = deepcopy(raw)
    job = {"risk_inputs": {"outcomes": [{"security_key": key, "status": "partial", "code": "partial_data",
               "available_fields": ["issuer_id"], "missing_fields": ["country_rating"]}]}, "_done": {"risk": {key}}}
    parent._refresh_risk_outcomes(job)
    outcome, = job["risk_inputs"]["outcomes"]
    assert "country" in outcome["missing_fields"]
    assert "country_rating" not in outcome["missing_fields"]
    assert "country_rating" not in outcome["available_fields"]
    assert outcome["status"] == "partial"
    assert raw == original


def test_malformed_or_manually_asserted_completion_cannot_hide_a_bond_search():
    node(JS_FIXTURES + r'''
const changes=[
 r=>r.agencies[0].checked_at='2026-11-21T10:00:00',
 r=>r.agencies[0].checked_at='2026-02-30T10:00:00Z',
 r=>r.agencies.push({...r.agencies[0]}),
 r=>r.agencies[0].manual_override=true,
 r=>r.agencies[0].source_kind='manual',
 r=>r.agencies[0].status='wrong_scope',
 r=>r.agencies[0].reason_code='source_read_failed',
 r=>r.agencies[0].research_stale=true,
 r=>r.agencies[0].checked_at='2099-01-01T00:00:00Z'
];
for(const change of changes){
 const i=item('corporate_bond');i.stress_risk.credit_research=negative();change(i.stress_risk.credit_research);
 const gap=stress.calculate([i],options).gaps.find(g=>g.code==='credit_rating');
 assert(gap);assert.notEqual(gap.detail,'no_rating_found',JSON.stringify(i.stress_risk.credit_research));
}
''')


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_actual_disclosure_preserves_country_fx_tasks_and_dated_search_refresh(tmp_path, chromium, language, width):
    from test_account_cash_update_qa import cash_browser_document, browser_wait, enter

    page = cash_browser_document(tmp_path, language)
    source = tmp_path / "cash-app.js"
    setup = r'''
const qnegative={status:'completed_no_rating',research_stale:false,checked_at:'2026-11-21T10:00:00Z',agencies:['moodys','sp','fitch'].map(agency=>({agency,status:'unavailable',research_status:'completed_no_rating',reason_code:'no_rating_found',research_stale:false,checked_at:'2026-11-21T10:00:00Z'}))};
const qmake=(symbol,kind='equity')=>({exposure_profile:{fx_basis:'unknown'},holding:{symbol,stock_market:'NYSE',currency:'USD',asset_class:kind==='equity'?'EQUITY':'BOND',quantity:1,market_value:100,account_id:'qa'},stress_risk:{security_key:symbol+'|NYSE|USD',valuation_date:'2026-11-21',issuer_id:'legal:'+symbol,parameters:{instrument_kind:kind},credit_research:qnegative}});
qa.items=[qmake('COMPLETED','corporate_bond'),qmake('UNCHECKED','corporate_bond'),qmake('COUNTRY-KNOWN')];
delete qa.items[1].stress_risk.credit_research;
qa.items[2].stress_risk.country={country_code:'US',basis:'issuer_domicile_proxy'};
qa.risk=PortfolioStressRisk.calculate(qa.items,{baseCurrency:'USD',asOf:'2026-11-21',cash:0});
$('analyticsBoard').innerHTML=stressRiskGapsHtml(qa.risk);
qa.gapsReady=true;
'''
    source.write_text(source.read_text() + setup)
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.gapsReady===true||!!window.qa?.errors?.length")
    evaluate("document.fonts.ready")
    assert evaluate("qa.errors") == []
    assert evaluate("innerWidth") == width
    assert evaluate("qa.risk.coverage.complete") is False
    assert evaluate("qa.risk.gaps.some(g=>g.symbol==='COMPLETED'&&g.code==='credit_rating')") is True
    evaluate("(()=>{const s=document.querySelector('.stress-risk-gaps summary');s.scrollIntoView({block:'center'});s.focus();})()")
    enter(command)
    browser_wait(evaluate, "document.querySelector('.stress-risk-gaps').open")
    keys = evaluate("Array.from(document.querySelectorAll('[data-risk-gap-key]')).map(row=>JSON.parse(row.dataset.riskGapKey).slice(0,2))")
    assert ["credit_rating", "COMPLETED"] not in keys
    assert ["credit_rating", "UNCHECKED"] in keys
    assert ["country_rating", "COUNTRY-KNOWN"] in keys
    for symbol in ["COMPLETED", "UNCHECKED", "COUNTRY-KNOWN"]:
        assert ["fx", symbol] in keys and ["country_currency", symbol] in keys
    assert ["country", "COMPLETED"] in keys and ["country_rating", "COMPLETED"] not in keys
    assert ["country_exposure", "COUNTRY-KNOWN"] in keys
    assert evaluate("document.documentElement.scrollWidth") <= width
    evaluate(r'''
state.securityDetail={symbol:'COMPLETED',stock_market:'NYSE',market_key:'NYSE',currency:'USD',asset_class:'BOND'};
creditRatingsEntry().context={security_key:'COMPLETED|NYSE|USD',issuer_name:'Synthetic QA Issuer',ratings:qnegative.agencies,retrieved_ratings:qnegative.agencies};
renderSecurityCreditRatings();openModal('securityDetailModal');$('securityCreditRatings').scrollIntoView({block:'start'});
''')
    evaluate("document.querySelectorAll('#securityCreditRatings details').forEach(detail=>detail.open=true)")
    text = evaluate("$('securityCreditRatings').innerText")
    assert ("No public rating found" if language == "en" else "לא נמצא דירוג במקורות ציבוריים") in text
    assert "21/11/2026" in text
    assert evaluate("$('refreshSecurityCreditRatings').disabled") is False
    assert evaluate("$('refreshSecurityCreditRatings').textContent") == ("Refresh ratings" if language == "en" else "רענון דירוגים")
    assert ("does not exist" if language == "en" else "אינו קיים") in text
    if language == "he":
        assert "No public rating found" not in text and "Last checked" not in text
    (tmp_path / "rating-gaps.png").write_bytes(base64.b64decode(command("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})["data"]))
    assert evaluate("qa.posts") == []
    assert evaluate("qa.errors") == []


# Disposable browser/profile only; never the user's authenticated browser.
from test_native_account_history_qa import chromium


def test_company_selection_skips_clean_fresh_negative_but_explicit_refresh_rechecks_all(monkeypatch):
    from app import main
    from app.credit_rating_service import CreditRatingService

    identity = {"security_key": "QA|NYSE|USD", "symbol": "QA", "name": "Synthetic QA Issuer", "issuer_name": "Synthetic QA Issuer",
                "stock_market": "NYSE", "currency": "USD", "asset_class": "EQUITY", "has_open_position": True}
    rows = negative_research()["agencies"]
    response = {"ratings": rows, "retrieved_ratings": rows}
    service = CreditRatingService(cache=lambda: None, settings=lambda: {}, inventory=lambda: [identity], research_settings=lambda: {})
    monkeypatch.setattr(service, "read", lambda _: deepcopy(response))
    monkeypatch.setattr(main, "credit_rating_service", service)
    monkeypatch.setattr(main, "_enrichment_scope_keys", lambda _: {identity["security_key"]})
    monkeypatch.setattr(main, "_credit_rating_inventory", lambda: [identity])
    assert service.missing(response) == []
    for policy in ("missing", "stale"):
        assert main._portfolio_ai_inventory(data_types=["company_ratings"], refresh_policy=policy)["credit_items"] == []
    assert main._portfolio_ai_inventory(data_types=["company_ratings"], refresh_policy="refresh_existing")["credit_items"] == [identity]
    explicit, = service.candidates(security_keys=[identity["security_key"]])["items"]
    assert explicit["requested_agencies"] == ["moodys", "sp", "fitch"]
    assert explicit["missing_agencies"] == ["moodys", "sp", "fitch"]
    for row in rows:
        row["research_stale"] = True
    assert set(service.missing(response)) == {"moodys", "sp", "fitch"}
    for policy in ("missing", "stale", "refresh_existing"):
        assert main._portfolio_ai_inventory(data_types=["company_ratings"], refresh_policy=policy)["credit_items"] == [identity]


def test_company_negative_search_never_closes_direct_sovereign_debt_requirement():
    risk = complete_risk("sovereign_bond")
    risk.update(sovereign_rating=None, credit_rating=None, credit_research=negative_research())
    risk["parameters"]["sovereign_currency_basis"] = "foreign_currency"
    assert "credit_rating" in missing_fields(risk, {"asset_class": "BOND"})
    node(JS_FIXTURES + r'''
const i=item('sovereign_bond');i.stress_risk.credit_research=negative();i.stress_risk.parameters.sovereign_currency_basis='foreign_currency';
const result=stress.calculate([i],options),gap=result.gaps.find(g=>g.code==='credit_rating');
assert(gap);assert.notEqual(gap.detail,'no_rating_found');assert.equal(result.coverage.complete,false);assert.equal(result.score,null);
''')


def test_parent_does_not_claim_saved_evidence_when_only_research_task_completed():
    from test_portfolio_risk_research import manager
    parent, risk_jobs, _, _ = manager()
    key = risk_jobs.rows[0]["security_key"]
    current = complete_risk("corporate_bond")
    current.update(credit_rating=None, credit_research=negative_research())
    risk_jobs.rows[0]["asset_class"] = "BOND"
    risk_jobs.values[key] = current
    job = {"risk_inputs": {"outcomes": [{"security_key": key, "status": "unavailable", "code": "data_unavailable",
               "available_fields": [], "missing_fields": ["credit_rating"]}]}, "_done": {"risk": {key}}}
    parent._refresh_risk_outcomes(job)
    row, = job["risk_inputs"]["outcomes"]
    assert row["missing_fields"] == []
    assert row["available_fields"] == []
    assert row["code"] != "data_found"


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_ordinary_stock_incomplete_rating_research_is_actionable_without_changing_financial_evidence(tmp_path, chromium, language, width):
    """A stock's optional numerical grade is a separate user research action."""
    from test_account_cash_update_qa import cash_browser_document, browser_wait, enter

    page = cash_browser_document(tmp_path, language)
    source = tmp_path / "cash-app.js"
    setup = r'''
const qsovereign={status:'rated',agency:'sp',rating:'AAA',scope:'sovereign',scale:'global',term:'long_term',verified:true,source_kind:'agency_public'};
const qnegative=()=>({status:'completed_no_rating',research_stale:false,checked_at:'2026-11-21T10:00:00Z',agencies:['moodys','sp','fitch'].map(agency=>({agency,status:'unavailable',research_status:'completed_no_rating',reason_code:'no_rating_found',research_stale:false,checked_at:'2026-11-21T10:00:00Z'}))});
const qmake=(symbol,state)=>{
 const research=qnegative();
 if(state==='unchecked')research.status='not_checked',research.agencies.forEach(r=>{r.status='not_checked';r.research_status='not_checked';delete r.checked_at;});
 if(state==='error')research.status='unavailable',research.agencies[0].research_status='unavailable',research.agencies[0].reason_code='source_read_failed';
 if(state==='partial')research.status='partial',research.agencies[0].research_status='not_checked';
 if(state==='stale')research.research_stale=true,research.agencies.forEach(r=>r.research_stale=true);
 if(state==='wrong_scope')research.status='wrong_scope',research.agencies[0].status='wrong_scope';
 if(state==='legacy')research.status='unavailable',research.agencies.forEach(r=>{delete r.research_status;r.reason_code='data_unavailable';});
 return {holding:{symbol,stock_market:'NYSE',currency:'USD',asset_class:'EQUITY',asset_sub_class:'STOCK',quantity:1,market_value:100,account_id:'qa'},stress_risk:{security_key:symbol+'|NYSE|USD',valuation_date:'2026-11-21',issuer_id:'legal:QA',issuer_identity_verified:true,parameters:{instrument_kind:'equity',country_currency:'USD'},country:{country_code:'US',basis:'economic_exposure'},country_rating:qsovereign,currency_exposures:{USD:1},credit_research:research}};
};
qa.stockCases=['unchecked','error','partial','stale','wrong_scope','legacy','completed'];
qa.stockItems=qa.stockCases.map(state=>qmake(state.toUpperCase(),state));
qa.stockRisks=qa.stockItems.map(item=>PortfolioStressRisk.calculate([item],{baseCurrency:'USD',asOf:'2026-11-21',cash:0}));
$('analyticsBoard').style.display='block';
$('analyticsBoard').innerHTML=qa.stockRisks.map((risk,index)=>`<section id="qa-stock-${index}">${stressRiskGapsHtml(risk)}</section>`).join('');
qa.stockReady=true;
'''
    source.write_text(source.read_text() + setup)
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.stockReady===true||!!window.qa?.errors?.length")
    assert evaluate("qa.errors") == []
    # Optional issuer research must never become unavailable numerical evidence.
    baseline = evaluate("({gaps:qa.stockRisks[6].gaps,loss:qa.stockRisks[6].stress_loss,coverage:qa.stockRisks[6].coverage,score:qa.stockRisks[6].score})")
    assert baseline["gaps"] == [] and baseline["coverage"]["complete"] is True
    for index, symbol in enumerate(["UNCHECKED", "ERROR", "PARTIAL", "STALE", "WRONG_SCOPE", "LEGACY"]):
        assert evaluate(f"({{gaps:qa.stockRisks[{index}].gaps,loss:qa.stockRisks[{index}].stress_loss,coverage:qa.stockRisks[{index}].coverage,score:qa.stockRisks[{index}].score}})") == baseline
        assert evaluate(f"document.querySelector('#qa-stock-{index} .stress-risk-gaps')!==null"), symbol
        evaluate(f"(()=>{{const s=document.querySelector('#qa-stock-{index} summary');s.scrollIntoView({{block:'center'}});s.focus();}})()")
        enter(command)
        assert evaluate(f"document.querySelector('#qa-stock-{index} details').open")
        content = evaluate(f"document.querySelector('#qa-stock-{index}').innerText")
        assert symbol in content
        assert ("Company-rating checks do not change stock losses, scores or model coverage." if language == "en" else "בדיקות דירוג החברה אינן משנות את הפסדי המניות, הציונים או היקף הנתונים הזמינים למודל.") in content
        assert evaluate(f"document.querySelector('#qa-stock-{index} [data-open-risk-input-retrieval]')===null")
        assert evaluate(f"document.querySelector('#qa-stock-{index} button[data-security-detail-symbol]')!==null")
        if language == "he":
            assert "rating research" not in content.lower() and "Review ratings" not in content
    assert evaluate("document.querySelector('#qa-stock-6 .stress-risk-gaps')===null")
    evaluate("document.querySelector('#qa-stock-0').scrollIntoView({block:'center'})")
    (tmp_path / "stock-research-tasks.png").write_bytes(base64.b64decode(command("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})["data"]))
    assert evaluate("document.documentElement.scrollWidth") <= width
    assert evaluate("qa.posts") == []
    assert evaluate("qa.errors") == []


def test_optional_stock_tasks_preserve_every_financial_field_and_recognize_only_eligible_public_issuer_evidence():
    node(JS_FIXTURES + r'''
const baselineItem=item(),baseline=stress.calculate([baselineItem],options);
const separate=result=>{const {research_tasks,...financialFields}=result;return {research_tasks,financialFields};};
const reference=separate(baseline);
assert.deepEqual(reference.research_tasks,[{code:'company_rating_research',symbol:'QA',security_key:'QA|NYSE|USD',account_id:'qa'}]);
const publicGrade=()=>({agency:'sp',status:'rated',rating:'A',scope:'issuer',scale:'global',term:'long_term',verified:true,source_kind:'issuer_ir',fetched_at:'2026-11-20T10:00:00Z',rating_date:'2026-11-20'});
const mutations=[
 [i=>i.stress_risk.credit_research=negative(),false],
 [i=>i.stress_risk.credit_rating=publicGrade(),false],
 [i=>i.stress_risk.credit_rating={...publicGrade(),rating:'D'},false],
 [i=>i.stress_risk.credit_rating={...publicGrade(),rating:'SD'},false],
 [i=>i.stress_risk.credit_rating={...publicGrade(),agency:'fitch',rating:'RD'},false],
 [i=>i.stress_risk.credit_rating={...publicGrade(),agency:'moodys',rating:'C'},false],
 [i=>i.stress_risk.credit_research={status:'rated',agencies:[{...publicGrade(),eligible:true}]},false],
 [i=>i.stress_risk.credit_rating={...publicGrade(),source_kind:'manual',manual_override:true},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),verified:false},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),scope:'issue'},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),primary_eligible:false},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),rating_type:'issue'},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),rating_type:'issuer_default'},false],
 [i=>i.stress_risk.credit_rating={...publicGrade(),scope:'sovereign'},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),stale:true},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),conflicting:true},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),eligible:false},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),fetched_at:'2099-01-01T10:00:00Z'},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),rating_date:'2099-01-01'},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),rating:'NOT-A-GRADE'},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),scale:'national'},true],
 [i=>i.stress_risk.credit_rating={...publicGrade(),term:'short_term'},true],
];
for(const [mutate,pending] of mutations){
 const i=structuredClone(baselineItem);mutate(i);
 const actual=separate(stress.calculate([i],options));
 assert.deepEqual(actual.financialFields,reference.financialFields);
 assert.equal(actual.research_tasks.length,pending?1:0,JSON.stringify(i.stress_risk));
}
for(const asset of ['STOCK','RSU']){const i=item();i.holding.asset_class=asset;assert.equal(stress.calculate([i],options).research_tasks.length,1);}
for(const asset of ['ETF','MUTUALFUND','BOND']){const i=item();i.holding.asset_class=asset;assert.deepEqual(stress.calculate([i],options).research_tasks,[]);}
for(const subtype of ['OPTION','FUTURE','STOCK_OPTION','EMPLOYEE_STOCK_OPTION','DERIVATIVE']){const i=item();i.holding.asset_sub_class=subtype;assert.deepEqual(stress.calculate([i],options).research_tasks,[]);}
for(const field of ['asset_sub_class','instrument_type']){const i=item();i.holding[field]='ETF';assert.deepEqual(stress.calculate([i],options).research_tasks,[]);}
const zero=item();zero.holding.quantity=zero.holding.market_value=0;assert.deepEqual(stress.calculate([zero],options).research_tasks,[]);
const privateItem=item();privateItem.holding.stock_market='PRIVATE';assert.deepEqual(stress.calculate([privateItem],options).research_tasks,[]);
''')


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 390)])
def test_general_ai_negative_completion_refreshes_stock_tasks_once_from_cached_portfolio(tmp_path, chromium, language, width):
    """Actual acceptance/event/debounce/loadPortfolio path; synthetic REST only."""
    from test_account_cash_update_qa import cash_browser_document, browser_wait

    page = cash_browser_document(tmp_path, language)
    source = tmp_path / "cash-app.js"
    script = source.read_text().replace("loadLocalAccounts=async()=>{qa.refreshes++;};loadPortfolio=async()=>{qa.refreshes++;};",
        "qa.originalLoadPortfolio=loadPortfolio;loadLocalAccounts=async()=>{qa.refreshes++;};loadPortfolio=async()=>{qa.refreshes++;};")
    assert "qa.originalLoadPortfolio=loadPortfolio" in script
    setup = r'''
qa.negative={status:'completed_no_rating',research_stale:false,checked_at:'2026-11-21T10:00:00Z',agencies:['moodys','sp','fitch'].map(agency=>({agency,status:'unavailable',research_status:'completed_no_rating',reason_code:'no_rating_found',research_stale:false,checked_at:'2026-11-21T10:00:00Z'}))};
qa.saved={holding:{symbol:'SEQUENCE',stock_market:'NYSE',currency:'USD',asset_class:'EQUITY',quantity:1,market_value:100,account_id:'qa'},stress_risk:{security_key:'SEQUENCE|NYSE|USD',valuation_date:'2026-11-21',issuer_id:'legal:QA',parameters:{instrument_kind:'equity',country_currency:'USD'},country:{country_code:'US',basis:'economic_exposure'},country_rating:{status:'rated',agency:'sp',rating:'AAA',scope:'sovereign',scale:'global',term:'long_term',verified:true,source_kind:'agency_public'},currency_exposures:{USD:1}}};
qa.cacheCalls=[];qa.reloadOptions=[];qa.events=0;
document.addEventListener('stress-risk-inputs-changed',()=>qa.events++);
qa.draw=items=>{qa.latestRisk=PortfolioStressRisk.calculate(items,{baseCurrency:'USD',asOf:'2026-11-21',cash:0});$('analyticsBoard').innerHTML=stressRiskGapsHtml(qa.latestRisk);};
state.items=state.allPortfolioItems=[structuredClone(qa.saved)];qa.draw(state.items);
qa.before=structuredClone(qa.latestRisk);
api=async(path,options={})=>{
 qa.cacheCalls.push({path,method:options.method||'GET'});
 if(options.method&&options.method!=='GET')throw new Error('Unexpected synthetic mutation '+path);
 if(path==='/api/portfolio')return {items:[structuredClone(qa.saved)],count:1,status:'ok',risk_as_of:'2026-11-21',refresh_pending:false};
 if(path==='/api/fx')return {quotes:[]};
 if(path.startsWith('/api/local/account-trends'))return {accounts:[]};
 if(path.startsWith('/api/securities/credit-ratings/summary'))return {items:[],not_found_keys:[]};
 if(['/api/local/accounts','/api/local/securities','/api/local/security-industry-overrides'].includes(path))return {items:[]};
 throw new Error('Unexpected synthetic read '+path);
};
renderPortfolio=qa.draw;populateOptions=()=>{};loadHeatmap=()=>{};watchPortfolioUpdates=()=>{};
recordRiskHistory=async()=>{};checkTradePlannerInputs=()=>{};
loadPortfolio=async options=>{qa.reloadOptions.push(options);await qa.originalLoadPortfolio(options);};
qa.job=(id,attempted=true,status='completed')=>({request_id:id,status,portfolio_refresh_required:false,outcomes:[],credit_ratings:{status,summary:{updated:0,partial:0,unavailable:1,not_attempted:0},progress:{completed:1,total:1},outcomes:[{symbol:'SEQUENCE',stock_market:'NYSE',currency:'USD',security_key:'SEQUENCE|NYSE|USD',status:attempted?'unavailable':'not_attempted',attempted,code:attempted?'no_rating_found':'not_checked',agency_statuses:{moodys:'unavailable',sp:'unavailable',fitch:'unavailable'},agency_research_statuses:{moodys:'completed_no_rating',sp:'completed_no_rating',fitch:'completed_no_rating'}}]}});
qa.sequenceReady=true;
'''
    source.write_text(script + setup)
    command, evaluate = chromium
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.sequenceReady===true||!!window.qa?.errors?.length")
    assert evaluate("qa.errors") == []
    assert evaluate("qa.latestRisk.research_tasks.length") == 1
    evaluate("qa.saved.stress_risk.credit_research=qa.negative;qa.done=qa.job('negative-completion');acceptAIEnrichmentJob(qa.done)")
    browser_wait(evaluate, "qa.reloadOptions.length===1&&qa.latestRisk.research_tasks.length===0")
    assert evaluate("qa.events") == 1
    assert evaluate("qa.reloadOptions") == [{"notification": True}]
    assert evaluate("state.items[0].stress_risk.credit_research.status") == "completed_no_rating"
    assert evaluate("document.querySelector('#analyticsBoard .stress-risk-gaps')===null")
    assert evaluate("(()=>{const {research_tasks:a,...before}=qa.before,{research_tasks:b,...after}=qa.latestRisk;return JSON.stringify(before)===JSON.stringify(after);})()")
    evaluate("acceptAIEnrichmentJob(qa.done);acceptAIEnrichmentJob(qa.done)")
    evaluate("refreshAIEnrichmentCreditRatings(qa.job('already-reloaded'),state.aiEnrichment,{table:false})")
    evaluate("acceptAIEnrichmentJob(qa.job('untouched',false));refreshAIEnrichmentCreditRatings(qa.job('running',true,'running'),state.aiEnrichment)")
    evaluate("refreshAIEnrichmentCreditRatings(qa.job('old-session'),{...state.aiEnrichment})")
    evaluate("new Promise(resolve=>setTimeout(resolve,250))")
    assert evaluate("qa.events") == 1
    assert evaluate("qa.reloadOptions") == [{"notification": True}]
    calls = evaluate("qa.cacheCalls")
    assert sum(call["path"] == "/api/portfolio" for call in calls) == 1
    assert all(call["method"] == "GET" and "refresh=true" not in call["path"] for call in calls)
    assert evaluate("qa.posts") == []
    assert evaluate("qa.errors") == []
