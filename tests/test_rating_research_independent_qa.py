"""Independent synthetic-only acceptance for rating research and funding layout.

No runtime portfolio, signed-in browser, external service or provider is used.
"""
from copy import deepcopy
import base64
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess

import pytest

from app.credit_rating_service import CreditRatingService
from app.local_portfolio import LocalPortfolioStore
from app.providers import SqliteCache
from app.security_research_tools import ResearchFailure, ResearchSession, WebRequestBudget
from app.stress_risk_inputs import StressRiskInputs, credit_research
from test_account_cash_update_qa import browser_wait, cash_browser_document, enter
from test_native_account_history_qa import chromium
from test_risk_scenarios_api import scenario_api, login


ROOT = Path(__file__).resolve().parents[1]
AGENCIES = {"moodys": "Moody's", "sp": "S&P", "fitch": "Fitch"}
IDENTITY = dict(security_key="JPM|NYSE|USD", symbol="JPM", stock_market="NYSE", currency="USD",
    name="JPMorgan Chase & Co.", issuer_name="JPMorgan Chase & Co.", has_open_position=True,
    asset_class="EQUITY", asset_sub_class="STOCK", issuer_identity_verified=True)


@pytest.fixture
def research(tmp_path):
    cache = SqliteCache(tmp_path / "qa-cache.sqlite", ttl_hours=24)
    inventory = [deepcopy(IDENTITY)]
    service = CreditRatingService(cache=lambda: cache, settings=lambda: {"verification_ttl_days": 30},
        inventory=lambda: inventory, research_settings=lambda: {"max_web_calls": 8})
    return service, cache, inventory


def run_research(service, candidate, *, search=None, queries=None, request="qa-negative"):
    candidate = {**deepcopy(candidate), "_request_id": request}
    session = ResearchSession({}, WebRequestBudget(8), search=search or (lambda *_: []))
    service._sessions[request] = session
    for query in queries or ["JPM " + agency + " long-term issuer credit rating" for agency in AGENCIES.values()]:
        service.research_tool(candidate, "search", {"query": query})
    result, = service.finalize([], "qa", request, candidates={candidate["security_key"]: candidate})
    return result


def slots(service, candidate):
    return {row["agency"]: row for row in service.read(candidate)["ratings"]}


def test_completed_targeted_zero_hits_persist_and_rebind_safely(research):
    service, cache, inventory = research
    before = deepcopy(inventory)
    run_research(service, inventory[0])
    rows = slots(service, inventory[0])
    assert set(rows) == set(AGENCIES)
    for row in rows.values():
        assert row["status"] == "unavailable"  # Legacy wire status remains stable.
        assert row["research_status"] == "completed_no_rating"
        assert row["reason_code"] == "no_rating_found" and row["checked_at"]
        assert not row.get("rating")
    restarted = CreditRatingService(cache=lambda: SqliteCache(cache.path, ttl_hours=24),
        settings=lambda: {"verification_ttl_days": 30}, inventory=lambda: inventory, research_settings=lambda: {})
    assert slots(restarted, inventory[0]) == rows
    assert inventory == before
    inventory[0]["issuer_name"] = "Different Legal Issuer"
    assert all(row.get("research_status") != "completed_no_rating" for row in slots(restarted, inventory[0]).values())


@pytest.mark.parametrize("mode", ["unread_hit", "search_failure", "generic_query", "unfinished", "legacy_attempt"])
def test_inconclusive_operations_never_become_no_rating_found(research, mode):
    service, _, inventory = research
    if mode == "legacy_attempt":
        service.record_attempt(inventory[0], list(AGENCIES), "data_unavailable")
    elif mode == "unfinished":
        service.finalize([], "qa", "not-started", candidates={inventory[0]["security_key"]: inventory[0]})
    else:
        def search(*_):
            if mode == "search_failure":
                raise ResearchFailure("search_failed", "Synthetic provider interruption")
            return [{"url": "https://www.fitchratings.com/research/banks/example", "title": "Credit rating"}] if mode == "unread_hit" else []
        run_research(service, inventory[0], search=search,
            queries=["JPM financial news"] if mode == "generic_query" else None)
    assert all(row.get("research_status") != "completed_no_rating" for row in slots(service, inventory[0]).values())


def test_partial_search_completion_keeps_each_agency_distinct(research):
    service, _, inventory = research
    run_research(service, inventory[0], queries=["JPM Fitch long-term issuer credit rating"])
    rows = slots(service, inventory[0])
    assert rows["fitch"]["research_status"] == "completed_no_rating"
    assert all(rows[agency].get("research_status") != "completed_no_rating" for agency in ("sp", "moodys"))


def test_a_later_empty_query_does_not_dispose_of_unread_discovered_rating_links(research):
    service, _, inventory = research
    count = 0
    def search(*_):
        nonlocal count
        count += 1
        return [{"url": "https://www.fitchratings.com/research/banks/jpmorgan-rating", "title": "JPMorgan Chase credit rating"}] if count == 1 else []
    run_research(service, inventory[0], search=search,
        queries=["JPM Fitch credit rating", "JPM Fitch long-term issuer credit rating 2026"])
    assert slots(service, inventory[0])["fitch"].get("research_status") != "completed_no_rating"


@pytest.mark.parametrize("text,eligible_negative", [
    ("JPMorgan Chase & Co. Credit Ratings\nCurrent agency opinions are not listed on this page.", True),
    ("JPMorgan Chase & Co. Credit Ratings\nAccess denied. Verify you are human.", False),
    ("Another Legal Issuer Credit Ratings\nNo agency grades are listed.", False),
    ("JPMorgan Chase & Co. Products and services\nContact our sales department.", False),
])
def test_primary_page_read_must_be_relevant_identity_bound_and_accessible(research, text, eligible_negative):
    service, _, inventory = research
    request = "qa-page"
    candidate = {**inventory[0], "_request_id": request}
    session = ResearchSession({}, WebRequestBudget(8), fetch=lambda *_: {"url": "https://www.jpmorganchase.com/ir/fixed-income", "text": text},
        resolver=lambda *_a, **_k: [(2, 1, 6, "", ("93.184.216.34", 443))])
    service._sessions[request] = session
    source_id = session._add(candidate["security_key"], "https://www.jpmorganchase.com/ir/fixed-income", "Credit ratings")
    result = service.research_tool(candidate, "read", {"source_id": source_id})
    service.finalize([], "qa", request, candidates={candidate["security_key"]: candidate},
        evidence_by_key={candidate["security_key"]: result.get("evidence", [])})
    rows = slots(service, inventory[0])
    assert all((row.get("research_status") == "completed_no_rating") is eligible_negative for row in rows.values())


def test_identity_changed_during_research_cannot_publish_negative(research):
    service, _, inventory = research
    captured = deepcopy(inventory[0])
    def search(*_):
        inventory[0]["issuer_name"] = "Another Legal Issuer"
        return []
    result = run_research(service, captured, search=search)
    assert result["status"] == "not_attempted"
    assert all(row.get("research_status") != "completed_no_rating" for row in slots(service, inventory[0]).values())


def test_search_freshness_is_separate_from_rating_freshness(research, tmp_path, monkeypatch):
    from app import credit_rating_service
    service, _, inventory = research
    past = datetime.now(timezone.utc) - timedelta(days=60)
    monkeypatch.setattr(credit_rating_service, "_now", lambda: past.isoformat())
    run_research(service, inventory[0])
    for row in slots(service, inventory[0]).values():
        assert row["research_status"] == "completed_no_rating" and row["research_stale"] is True
        assert row["stale"] is False and row["rating"] is None
    store = LocalPortfolioStore(tmp_path / "qa-stale.sqlite")
    risk = StressRiskInputs(store=lambda: store, inventory=lambda: inventory,
        credit=service.read, sovereign=lambda _: {}, countries=lambda _: {})
    metadata = risk.read(inventory[0])["credit_research"]
    assert metadata["status"] != "completed_no_rating" and metadata["research_stale"] is True


@pytest.mark.parametrize("field", ["fetched_at", "rating_date", "observed_at"])
def test_new_credit_metadata_rejects_rating_evidence_after_analysis_cutoff(field):
    row = dict(agency="sp", status="rated", rating="A", scale="global", term="long_term",
        scope="issuer", rating_type="issuer", source_kind="issuer_ir", entity_name=IDENTITY["issuer_name"],
        fetched_at="2026-11-20T10:00:00Z", rating_date="2026-11-20", observed_at="2026-11-20",
        checked_at="2026-11-20T10:00:00Z", research_status="completed")
    response = {"ratings": [row], "retrieved_ratings": [row]}
    before = credit_research(response, IDENTITY, as_of="2026-11-20")
    assert before["status"] == "rated" and before["agencies"][1]["eligible"] is True
    row[field] = "2026-11-21T10:00:00Z" if field == "fetched_at" else "2026-11-21"
    after = credit_research(response, IDENTITY, as_of="2026-11-20")
    assert after["status"] != "rated" and after["agencies"][1]["eligible"] is False
    assert after["agencies"][1]["status"] == "not_checked"


@pytest.mark.parametrize("old", [False, True])
def test_negative_search_preserves_current_and_stale_rating_facts(research, old):
    service, _, inventory = research
    stamp = datetime.now(timezone.utc) - timedelta(days=60 if old else 0)
    source = dict(source_id="qa-primary", url="https://www.jpmorganchase.com/ir/fixed-income",
        title="Issuer credit ratings", retrieved_at=stamp.isoformat(),
        text="JPMorgan Chase & Co.\n | Moody's | S&P | Fitch\nLong-term issuer rating | A1 | A | AA-\n")
    accepted = service._accept_sources(inventory[0], [source])
    assert len(accepted) == 3 and service.publish(inventory[0], accepted)
    before = slots(service, inventory[0])
    run_research(service, inventory[0])
    after = slots(service, inventory[0])
    for agency in AGENCIES:
        assert after[agency]["rating"] == before[agency]["rating"]
        assert after[agency]["status"] == "rated"
        assert after[agency]["stale"] is old
        assert after[agency].get("research_status") != "completed_no_rating"


def test_cache_only_risk_enrichment_carries_negative_research_and_invalidates_revision(research, tmp_path):
    service, _, inventory = research
    store = LocalPortfolioStore(tmp_path / "qa-risk.sqlite")
    risk = StressRiskInputs(store=lambda: store, inventory=lambda: inventory,
        credit=service.read, sovereign=lambda _: {}, countries=lambda _: {})
    item = {"holding": {**deepcopy(inventory[0]), "quantity": 1, "market_value": 100}}
    before = risk.revision()
    run_research(service, inventory[0])
    enriched, = risk.enrich([item])
    research_state = enriched["stress_risk"]["credit_research"]
    assert research_state["status"] == "completed_no_rating"
    assert research_state["required"] is False
    assert len(research_state["agencies"]) == 3
    assert all(row["research_status"] == "completed_no_rating" for row in research_state["agencies"])
    assert enriched["stress_risk"]["credit_rating"] is None
    assert "stress_risk" not in item and risk.revision() != before


def test_financial_context_reenriches_saved_portfolio_after_search_without_provider_refresh(research, scenario_api, monkeypatch):
    from app import main
    service, _, inventory = research
    client, store, raw = scenario_api
    risk = StressRiskInputs(store=lambda: store, inventory=lambda: inventory,
        credit=service.read, sovereign=lambda _: {}, countries=lambda _: {})
    monkeypatch.setattr(main, "credit_rating_service", service)
    monkeypatch.setattr(main, "stress_risk_inputs", risk)
    raw["items"][0]["holding"].update({**inventory[0], "account_id": "investment", "quantity": 2, "market_value": 100})
    before_cached = deepcopy(main._portfolio_cache["payload"])
    login(client)
    first = client.get("/api/portfolio/financial-risk/context?base_currency=ILS")
    assert first.status_code == 200, first.text
    assert first.json()["items"][0]["stress_risk"]["credit_research"]["status"] != "completed_no_rating"
    run_research(service, inventory[0])
    second = client.get("/api/portfolio/financial-risk/context?base_currency=ILS")
    assert second.status_code == 200, second.text
    body = second.json()
    assert body["items"][0]["stress_risk"]["credit_research"]["status"] == "completed_no_rating"
    assert body["items"][0]["holding"]["market_value"] == 100
    assert main._portfolio_cache["payload"] == before_cached


def run_js(source):
    result = subprocess.run(["node"], input=source, text=True, capture_output=True, cwd=ROOT)
    assert result.returncode == 0, result.stderr


def test_credit_completion_changes_research_coverage_without_inventing_stock_loss():
    run_js(r'''
const assert=require('node:assert/strict'),model=require('./web/financial-risk.js'),stress=require('./web/stress-risk.js');
const agencies=['moodys','sp','fitch'];
const make=(status,kind='equity')=>({holding:{symbol:'QASHARE',stock_market:'QA',account_id:'qa',currency:'ILS',asset_class:kind==='equity'?'EQUITY':'BOND',quantity:1,market_value:100},
 financial_risk:{valuation_date:'2026-11-21'},stress_risk:{security_key:'QASHARE|QA|ILS',issuer_id:'legal:QA',issuer_identity_verified:true,
  parameters:{instrument_kind:kind},currency_exposures:{ILS:1},credit_research:{status,required:kind!=='equity',checked_at:status==='completed_no_rating'?'2026-11-21T10:00:00Z':null,
  agencies:agencies.map(agency=>({agency,status:'unavailable',research_status:status==='completed_no_rating'?'completed_no_rating':'not_checked',reason_code:status==='completed_no_rating'?'no_rating_found':'not_checked',checked_at:'2026-11-21T10:00:00Z'}))}}});
const options={baseCurrency:'ILS',asOf:'2026-11-21',cashAccounts:[{account_id:'qa',currency:'ILS',value:0}]};
const unknown=make('not_checked'),negative=make('completed_no_rating'),a=model.calculate([unknown],options),b=model.calculate([negative],options);
assert.equal(a.net_equity,100);assert.equal(b.net_equity,100);
assert.equal(a.severe.loss,99);assert.equal(b.severe.loss,99);
assert.deepEqual(a.severe,b.severe);
assert.equal(a.securities[0].credit.applicability,'optional');assert.equal(b.securities[0].credit.applicability,'optional');
assert.equal(a.securities[0].credit.required,false);assert.equal(b.securities[0].credit.required,false);
assert.equal(a.securities[0].credit.status,'unknown');assert.equal(b.securities[0].credit.status,'completed_no_rating');
assert(!b.gaps.some(g=>/credit/.test(g.code)));assert(!b.securities[0].gaps.some(g=>/credit/.test(g)));
const pendingStress=stress.calculate([unknown],options),negativeStress=stress.calculate([negative],options);
const {research_tasks:pendingTasks,...pendingFinancial}=pendingStress,{research_tasks:completedTasks,...completedFinancial}=negativeStress;
assert.deepEqual(pendingFinancial,completedFinancial);
assert.deepEqual(pendingTasks,[{code:'company_rating_research',symbol:'QASHARE',security_key:'QASHARE|QA|ILS',account_id:'qa'}]);
assert.deepEqual(completedTasks,[]);
const bond=model.calculate([make('completed_no_rating','corporate_bond')],options);
assert.equal(bond.securities[0].credit.applicability,'required');
assert.equal(bond.securities[0].credit.required,true);
assert.equal(bond.securities[0].credit.status,'completed_no_rating');
assert.notEqual(bond.severe.status,'ok');
assert(bond.gaps.some(g=>/credit/.test(g.code)) || bond.securities[0].gaps.some(g=>/credit/.test(g)));
''')


@pytest.mark.parametrize("checked", [None, "not-a-date", "2099-01-01T00:00:00Z", "2026-11-21T10:00:00"])
def test_negative_risk_metadata_requires_a_real_dated_search_at_the_cutoff(checked):
    from app.stress_risk_inputs import credit_research
    rows = [{"agency":agency, "status":"unavailable", "research_status":"completed_no_rating",
        "reason_code":"no_rating_found", "checked_at":checked} for agency in AGENCIES]
    assert credit_research({"ratings":rows, "retrieved_ratings":rows}, IDENTITY,
        as_of="2026-11-21")["status"] != "completed_no_rating"


@pytest.mark.parametrize("status", ["unrated", "withdrawn", "conflicting", "stale", "wrong_scope"])
def test_known_rating_states_are_not_relabelled_as_negative_searches(status):
    from app.stress_risk_inputs import credit_research
    rows = [{"agency":agency, "status":status, "research_status":"completed_no_rating",
        "reason_code":"no_rating_found", "checked_at":"2026-11-21T10:00:00Z"} for agency in AGENCIES]
    result = credit_research({"ratings":rows, "retrieved_ratings":rows}, IDENTITY, as_of="2026-11-21")
    assert result["status"] == status
    assert all(row["research_status"] != "completed_no_rating" for row in result["agencies"])


def test_bond_negative_gap_wording_respects_each_agency_cutoff_and_freshness():
    run_js(r'''
const assert=require('node:assert/strict'),model=require('./web/stress-risk.js');
const research=()=>({status:'completed_no_rating',research_stale:false,agencies:['moodys','sp','fitch'].map(agency=>({agency,status:'unavailable',research_status:'completed_no_rating',reason_code:'no_rating_found',checked_at:'2026-11-21T10:00:00Z',research_stale:false}))});
const item=()=>({holding:{symbol:'QA-BOND',market_value:100,quantity:1,currency:'USD',asset_class:'BOND'},stress_risk:{issuer_id:'qa',parameters:{instrument_kind:'corporate_bond'},credit_research:research()}});
const detail=i=>model.calculate([i],{baseCurrency:'USD',asOf:'2026-11-21',cash:0}).gaps.find(row=>row.code==='credit_rating')?.detail;
assert.equal(detail(item()),'no_rating_found');
for(const edit of [r=>r.agencies[1].checked_at='2099-01-01',r=>r.agencies[1].checked_at=null,r=>r.agencies[1].research_stale=true,r=>r.agencies.pop(),r=>r.agencies[1].research_status='unavailable']){
 const i=item();edit(i.stress_risk.credit_research);assert.notEqual(detail(i),'no_rating_found',JSON.stringify(i));
}
''')


def test_sovereign_credit_coverage_prefers_exact_issue_then_currency_matched_sovereign():
    run_js(r'''
const assert=require('node:assert/strict'),model=require('./web/financial-risk.js');
const grade=(rating,scope,basis)=>({agency:'sp',rating,status:'rated',scope,currency_basis:basis,scale:'global',term:'long_term',stale:false,eligible:true});
const item=()=>({holding:{symbol:'QA-GOV',market_value:100,quantity:1,currency:'USD',asset_class:'BOND'},financial_risk:{valuation_date:'2026-11-21'},stress_risk:{issuer_id:'sovereign:QA',parameters:{instrument_kind:'sovereign_bond',sovereign_currency_basis:'foreign_currency'},credit_rating:grade('BBB','issuer','foreign_currency'),sovereign_rating:grade('AA','sovereign','foreign_currency')}});
const assess=i=>model.calculate([i],{baseCurrency:'USD',asOf:'2026-11-21',cashAccounts:[{currency:'USD',value:0}]}),credit=i=>assess(i).securities[0].credit;
let i=item();assert.equal(credit(i).calculation_status,'available');assert.equal(credit(i).opinions[0].rating,'AA');assert.equal(assess(i).credit_coverage.required_missing,0);
i=item();i.stress_risk.credit_rating=grade('A','issue','foreign_currency');assert.equal(credit(i).opinions[0].rating,'A');
i=item();i.stress_risk.sovereign_rating.currency_basis='local_currency';assert.equal(credit(i).calculation_status,'unavailable');assert.equal(assess(i).credit_coverage.required_missing,1);
i=item();i.stress_risk.credit_rating=grade('A','issue','local_currency');assert.equal(credit(i).opinions[0].rating,'AA');
i=item();i.stress_risk.sovereign_rating.stale=true;assert.equal(credit(i).calculation_status,'unavailable');
i=item();i.stress_risk.credit_rating=grade('A','issue','foreign_currency');i.stress_risk.credit_rating.eligible=false;i.stress_risk.sovereign_rating=null;assert.equal(credit(i).calculation_status,'unavailable');
''')


def test_twenty_equal_unleveraged_stocks_lose_forty_with_every_optional_rating_state():
    # Raw oracle: 20 different issuers at 5 USD each; a -40% market shock loses
    # 40 USD of 100 USD equity. Optional issuer evidence cannot change that.
    run_js(r'''
const assert=require('node:assert/strict'),financial=require('./web/financial-risk.js'),stress=require('./web/stress-risk.js');
const grade={agency:'sp',status:'rated',rating:'AAA',scope:'sovereign',scale:'global',term:'long_term',verified:true,stale:false,source_kind:'agency_public'};
const make=state=>Array.from({length:20},(_,i)=>({holding:{symbol:'QA'+i,market_value:5,quantity:1,currency:'USD',asset_class:'EQUITY',account_id:'qa'},financial_risk:{valuation_date:'2026-11-21'},stress_risk:{valuation_date:'2026-11-21',security_key:'QA'+i+'|NYSE|USD',issuer_id:'legal:'+i,issuer_identity_verified:true,parameters:{instrument_kind:'equity',country_currency:'USD'},country:{country_code:'US',basis:'economic_exposure'},country_rating:grade,currency_exposures:{USD:1},credit_research:{status:state,agencies:['moodys','sp','fitch'].map(agency=>({agency,status:'unavailable',research_status:state==='completed_no_rating'?state:'unavailable',reason_code:state==='completed_no_rating'?'no_rating_found':'data_unavailable',checked_at:'2026-11-21T10:00:00Z'}))}}}));
const options={asOf:'2026-11-21',baseCurrency:'USD',cashAccounts:[{account_id:'qa',currency:'USD',value:0}]};
for(const state of ['not_checked','unavailable','partial','completed_no_rating','unrated','withdrawn','conflicting','stale','wrong_scope']){
 const items=make(state),a=financial.calculate(items,options),b=stress.calculate(items,options);
 assert.equal(a.net_equity,100);assert.equal(a.severe.loss,40,state);assert.equal(a.severe.loss_pct,40,state);
 assert.equal(b.score,40,state);assert.equal(b.stress_loss,40,state);assert.equal(b.loss_pct,40,state);
 assert.equal(a.credit_coverage.required,0);assert.equal(a.credit_coverage.status,'not_required');
}
''')


def browser_fixture(tmp_path, language):
    page = cash_browser_document(tmp_path, language)
    source = tmp_path / "cash-app.js"
    setup = r'''
state.baseCurrency='ILS';state.fxRates={};state.coreFxRates={};
const qname=state.language==='he'?'חשבון השקעות משפחתי לטווח ארוך 12345':'Family Long Term Investment Account 12345';
const qaccount={id:'qa-funding',username:qname,account_id:'QA-12345',type:'Investment',currency:'ILS',persons:[],initial_cash:-123456789.88,
 loan_summary:{currency:'ILS',complete:true,total_due:987654321.12,principal:980000000,accrued_interest:7654321.12,annual_interest_estimate:12345678.90,loan_count:2,as_of:'2026-11-21'}};
const qagencies=['moodys','sp','fitch'];
const qstock=(symbol,status)=>({holding:{symbol,stock_market:'QA',currency:'ILS',asset_class:'EQUITY',asset_sub_class:'STOCK',account_id:'qa-funding',quantity:1,market_value:1000000000},
 financial_risk:{model:'financial-risk-assessment-v1',security_key:symbol+'|QA|ILS',valuation_date:'2026-11-21'},
 stress_risk:{security_key:symbol+'|QA|ILS',issuer_id:'legal:'+symbol,parameters:{instrument_kind:'equity'},currency_exposures:{ILS:1},
 credit_research:{status,required:false,checked_at:status==='not_checked'?null:'2026-11-21T10:00:00Z',
 agencies:qagencies.map((agency,index)=>({agency,status:status==='partial'&&index?'not_checked':'unavailable',research_status:status==='completed_no_rating'||status==='partial'&&!index?'completed_no_rating':'not_checked',reason_code:status==='completed_no_rating'||status==='partial'&&!index?'no_rating_found':'not_checked',checked_at:status==='not_checked'?null:'2026-11-21T10:00:00Z'}))}}});
const qitems=[qstock('NO-RATING','completed_no_rating'),qstock('NOT-CHECKED','not_checked'),qstock('PARTIAL','partial')];
const qcontext={accounts:[qaccount],items:qitems,transactions:[],base_currency:'ILS',observed_at:'2026-11-21T10:00:00Z',date:'2026-11-21',fingerprint:'qa-synthetic',
 financial_model:'financial-risk-assessment-v1',financial_selection:{threshold_pct:20,horizon_days:365,loss_definition:'drawdown'},fx:{quotes:[]}};
state.localAccounts=qcontext.accounts;state.localTransactions=[];state.allPortfolioItems=qitems;state.items=qitems;
financialRiskModal();financialRiskView={version:1,context:qcontext,account:'',security:'',evidence:null,funding:null};
renderFinancialRiskControls();renderFinancialRiskResults();openModal('financialRiskModal');
PortfolioI18n.applyToDocument(state.language);qa.reviewReady=true;
'''
    source.write_text(source.read_text() + setup)
    return page


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_real_financial_renderer_localizes_research_and_keeps_funding_values_readable(tmp_path, chromium, language, width):
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 1000, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": browser_fixture(tmp_path, language).as_uri()})
    browser_wait(evaluate, "window.qa?.reviewReady===true||!!window.qa?.errors?.length")
    evaluate("document.fonts.ready")
    assert evaluate("qa.errors") == []
    assert evaluate("innerWidth") == width
    assert evaluate("document.documentElement.scrollWidth") <= width
    rows = evaluate("Array.from($('financialRiskResults').querySelectorAll('tr')).filter(row=>['NO-RATING','NOT-CHECKED','PARTIAL'].includes(row.cells[0]?.innerText)).map(row=>({symbol:row.cells[0].innerText,date:row.cells[3].innerText,credit:row.cells[4].innerText,title:row.cells[4].title+' '+Array.from(row.cells[4].querySelectorAll('[title]')).map(e=>e.title).join(' ')}))")
    assert len(rows) == 3, rows
    by_symbol = {row["symbol"]: row for row in rows}
    negative = "No public rating found" if language == "en" else "לא נמצא דירוג במקורות ציבוריים"
    unknown = "Unknown" if language == "en" else "לא ידוע"
    assert negative in by_symbol["NO-RATING"]["credit"], rows
    assert unknown in by_symbol["NOT-CHECKED"]["credit"], rows
    assert unknown in by_symbol["PARTIAL"]["credit"], rows
    assert all("21/11/2026" in row["date"] for row in rows)
    if language == "he":
        assert not any("Unknown" in row["credit"] or "No public rating found" in row["credit"] for row in rows)
    assert negative in by_symbol["PARTIAL"]["title"] or negative in by_symbol["PARTIAL"]["credit"], rows
    assert "21/11/2026" in by_symbol["NO-RATING"]["title"] or "21/11/2026" in by_symbol["NO-RATING"]["credit"], rows
    geometry = evaluate(r'''(()=>{
 const table=document.querySelector('.financial-risk-funding-table'),wrap=table.parentElement,cells=Array.from(table.tBodies[0].rows[0].cells);
 return{overflow:wrap.scrollWidth>wrap.clientWidth,tabIndex:wrap.tabIndex,role:wrap.getAttribute('role'),label:wrap.getAttribute('aria-label'),
 cells:cells.map((cell,index)=>{const range=document.createRange();range.selectNodeContents(cell);const r=range.getBoundingClientRect(),c=cell.getBoundingClientRect();return{index,text:cell.innerText,whiteSpace:getComputedStyle(cell).whiteSpace,textWidth:r.width,cellWidth:c.width,padding:parseFloat(getComputedStyle(cell).paddingLeft)+parseFloat(getComputedStyle(cell).paddingRight),lines:range.getClientRects().length,client:cell.clientWidth,scroll:cell.scrollWidth};}),
 cardWidth:document.querySelector('.financial-risk-card').getBoundingClientRect().width};})()''')
    evaluate("document.querySelector('.financial-risk-funding-table').scrollIntoView({block:'center'})")
    (tmp_path / "funding-layout.png").write_bytes(base64.b64decode(command("Page.captureScreenshot", {"format": "png"})["data"]))
    assert geometry["cells"][0]["whiteSpace"] == "nowrap", geometry
    assert geometry["cells"][0]["cellWidth"] >= 230, geometry
    assert geometry["cardWidth"] <= width, geometry
    for cell in geometry["cells"]:
        assert cell["scroll"] <= cell["client"] + 1, cell
        assert cell["textWidth"] <= cell["cellWidth"] - cell["padding"] + 2, cell
    assert geometry["tabIndex"] == 0 and geometry["role"] == "region" and geometry["label"]
    if width == 390:
        assert geometry["overflow"], geometry
        evaluate("(()=>{const wrap=document.querySelector('.financial-risk-funding-table').parentElement;wrap.scrollIntoView({block:'center'});wrap.focus();wrap.scrollLeft=0;})()")
        before = evaluate("document.querySelector('.financial-risk-funding-table').parentElement.scrollLeft")
        key = "ArrowLeft" if language == "he" else "ArrowRight"
        for _ in range(4):
            command("Input.dispatchKeyEvent", {"type": "keyDown", "key": key, "code": key, "windowsVirtualKeyCode": 37 if language == "he" else 39})
            command("Input.dispatchKeyEvent", {"type": "keyUp", "key": key, "code": key, "windowsVirtualKeyCode": 37 if language == "he" else 39})
        browser_wait(evaluate, "document.querySelector('.financial-risk-funding-table').parentElement.scrollLeft!==" + str(before))
    evaluate("(()=>{const summary=document.querySelector('.financial-risk-credit-details summary');summary.scrollIntoView({block:'center',inline:'center'});summary.focus();})()")
    enter(command)
    browser_wait(evaluate, "document.querySelector('.financial-risk-credit-details').open")
    detail = evaluate("(()=>{const d=document.querySelector('.financial-risk-credit-details');return {text:d.innerText,summary:d.querySelector('summary').innerText,agencies:Array.from(d.querySelectorAll('li')).map(row=>row.innerText),caveat:d.querySelector('p').innerText};})()")
    assert len(detail["agencies"]) == 3 and all(negative in row for row in detail["agencies"])
    assert negative in detail["summary"]
    assert ("does not exist" if language == "en" else "אינו קיים") in detail["caveat"]
    assert "21/11/2026" in detail["text"]
    assert evaluate("qa.posts") == []


@pytest.mark.parametrize("language,width", [("en",1440),("he",1440),("en",390),("he",390)])
def test_rating_surfaces_consistently_show_completed_negative_and_unknown(tmp_path, chromium, language, width):
    from test_ai_enrichment_frontend import ready
    command,evaluate=ready(tmp_path,chromium,language,width)
    evaluate(r'''
qa.negative={agency:'moodys',status:'unavailable',research_status:'completed_no_rating',reason_code:'no_rating_found',checked_at:'2026-11-21T10:00:00Z',outlook:'unknown',watch:'unknown'};
qa.unknown={agency:'sp',status:'unavailable',research_status:'unavailable',reason_code:'source_read_failed',checked_at:'2026-11-21T10:00:00Z',outlook:'unknown',watch:'unknown'};
qa.unrated={agency:'fitch',status:'unrated',reason_code:'explicitly_unrated',outlook:'unknown',watch:'unknown'};
qa.context={security_key:'QA|NYSE|USD',issuer_name:'Synthetic QA Issuer',ratings:[qa.negative,qa.unknown,qa.unrated],retrieved_ratings:[qa.negative,qa.unknown,qa.unrated]};
state.securityDetail={symbol:'QA',stock_market:'NYSE',market_key:'NYSE',currency:'USD',asset_class:'EQUITY'};
creditRatingsEntry().context=qa.context;renderSecurityCreditRatings();openModal('securityDetailModal');
''')
    negative="No public rating found" if language=="en" else "לא נמצא דירוג במקורות ציבוריים"
    unknown="Unknown" if language=="en" else "לא ידוע"
    unrated="Unrated" if language=="en" else "ללא דירוג"
    rows=evaluate("Array.from($('securityCreditRatingsRows').querySelectorAll('tr')).map(row=>row.cells[1].innerText)")
    assert negative in rows[0] and unknown in rows[1] and unrated in rows[2],rows
    assert negative not in rows[1] and negative not in rows[2],rows
    evaluate("$('securityCreditRatings').scrollIntoView({block:'start'})")
    (tmp_path/'security-ratings.png').write_bytes(base64.b64decode(command('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})['data']))
    assert evaluate("creditRatingsDate(qa.negative.checked_at)")=="21/11/2026"
    assert negative in evaluate("manualCreditEvidenceHtml({agency:'moodys',status:'rated',rating:'Baa2',source_kind:'manual'},qa.negative,'Moody’s')")
    evaluate(r'''
closeModal($('securityDetailModal'));
const holding={symbol:'QA',name:'Synthetic QA Issuer',stock_market:'NYSE',platform:'NYSE',currency:'USD',asset_class:'EQUITY',account:'Synthetic QA account',quantity:1,market_value:100,cost_basis:100};
state.items=state.allPortfolioItems=[{holding,missing:[],price_ranges:{},moving_averages:{},support_resistance:{},api_data_route:{owner:'api'}}];
const cache=holdingsCreditRatingsSession();cache.portfolioVersion=state.portfolioLoadVersion||0;cache.requested.add('QA|NYSE|USD');
const entry=holdingsCreditRatingsEntry('QA|NYSE|USD');entry.state='ready';entry.context=qa.context;
renderRows(state.items);applyLanguage();renderHoldingsCreditRatings();document.querySelector('.holding-credit-ratings-cell').scrollIntoView({block:'center'});
''')
    holding=evaluate("document.querySelector('.holding-credit-ratings-cell').innerText")
    assert negative in holding and unknown in holding and unrated in holding,holding
    assert "21/11/2026" in evaluate("document.querySelector('[data-holdings-credit-info]').dataset.explanation")
    (tmp_path/'holdings-ratings.png').write_bytes(base64.b64decode(command('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})['data']))
    evaluate(r'''
state.aiEnrichment.job={request_id:'qa-negative',status:'completed',credit_ratings:{status:'completed',summary:{unavailable:1,partial:0,updated:0,not_attempted:0},progress:{completed:1,total:1},outcomes:[{symbol:'QA',stock_market:'NYSE',currency:'USD',status:'unavailable',code:'no_rating_found',verified_agencies:[],agency_statuses:{moodys:'unavailable',sp:'unavailable',fitch:'not_checked'},agency_research_statuses:{moodys:'completed_no_rating',sp:'unavailable',fitch:'not_checked'}}]}};
renderAIEnrichment();openModal('aiEnrichmentModal');$('aiCreditRatings').scrollIntoView({block:'start'});
''')
    results=evaluate("$('aiCreditRatingsResults').innerText")
    assert negative in results and unknown in results,results
    assert negative in evaluate("$('aiCreditRatingsSummary').innerText")
    if language=="he":
        assert not any(term in results for term in ['No public rating found','No rating found','Unknown','Supported evidence','search result','Open ratings']),results
    (tmp_path/'ai-ratings.png').write_bytes(base64.b64decode(command('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})['data']))
    assert evaluate("document.documentElement.scrollWidth-innerWidth")<=1
    assert evaluate('qa.errors')==[]
    assert evaluate('qa.aiPosts')==0
