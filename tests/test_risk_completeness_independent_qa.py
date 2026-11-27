"""Independent risk-input completion oracles from synthetic raw exposures.

The percentages describe required evidence checks, never predictive accuracy.
Browser cases use the production renderers in disposable, unauthenticated pages;
they do not access a runtime database, signed-in browser, or external provider.
"""
from copy import deepcopy
import base64
import json
from pathlib import Path
import subprocess

import pytest

from test_account_cash_update_qa import browser_wait, cash_browser_document
from test_native_account_history_qa import chromium
from test_risk_scale_v4_browser_qa import click, press, tap


ROOT = Path(__file__).resolve().parents[1]
AS_OF = "2026-11-22"


def opinion(**changes):
    return {"agency": "sp", "status": "rated", "rating": "AAA", "scope": "sovereign",
            "scale": "global", "term": "long_term", "verified": True,
            "source_kind": "agency_public", **changes}


def share(symbol="QA80", value=80, account="qa-a"):
    return {"holding": {"symbol": symbol, "account_id": account, "account": account,
                        "stock_market": "QA", "asset_class": "EQUITY", "currency": "ILS",
                        "quantity": value, "market_value": value},
            "stress_risk": {"security_key": f"{symbol}|QA|ILS", "valuation_date": AS_OF,
                            "issuer_id": f"legal:{symbol}",
                            "country": {"country_code": "IL", "basis": "economic_exposure"},
                            "country_rating": opinion(), "currency_exposures": {"ILS": 1},
                            "parameters": {"instrument_kind": "equity", "country_currency": "ILS",
                                           "country_basis": "economic_exposure"}}}


def bond(value=100):
    item = share("QABOND", value)
    item["holding"]["asset_class"] = "BOND"
    m = item["stress_risk"]
    m["credit_rating"] = opinion(scope="issue")
    m["parameters"].update(instrument_kind="corporate_bond", as_of=AS_OF,
                            pricing_model="zero_coupon_continuous", maturity_date="2030-11-22",
                            zero_coupon_confirmed=True, plain_nominal_noncallable=True,
                            current_spread_bps=50, country_sensitivity=1)
    return item


def node(script):
    result = subprocess.run(["node"], input=script, cwd=ROOT, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def calculate(items, **options):
    settings = {"baseCurrency": "ILS", "asOf": AS_OF, **options}
    return node("const model=require('./web/stress-risk.js');console.log(JSON.stringify(model.calculate("
                + json.dumps(items, allow_nan=False) + "," + json.dumps(settings, allow_nan=False) + ")));" )


def group(result, code):
    return next(row for row in result["data_completeness"]["groups"] if row["code"] == code)


@pytest.mark.parametrize("missing_value,expected", [(80, 84), (20, 96)])
def test_independent_weighted_completion_and_country_alias_deduplication(missing_value, expected):
    missing = share("QAMISSING", missing_value)
    del missing["stress_risk"]["country_rating"]
    complete = share("QAFULL", 100 - missing_value, "qa-b")
    result = calculate([missing, complete])
    evidence = result["data_completeness"]
    assert evidence["model"] == "risk-input-completeness-v1"
    assert evidence["percent"] == pytest.approx(expected)
    assert (evidence["missing_count"], evidence["total_count"]) == (1, 10)
    assert group(result, "country")["affected_value_percent"] == pytest.approx(missing_value)
    # Three absent fields in one economic requirement still represent one
    # missing group, rather than making the metric depend on message count.
    del missing["stress_risk"]["country"]
    del missing["stress_risk"]["parameters"]["country_currency"]
    many_messages = calculate([missing, complete])
    assert len(many_messages["gaps"]) > len(result["gaps"])
    assert many_messages["data_completeness"]["percent"] == pytest.approx(expected)
    assert many_messages["data_completeness"]["missing_count"] == 1


def test_bond_credit_group_is_required_once_and_optional_company_facts_do_not_complete_it():
    item = bond()
    del item["stress_risk"]["credit_rating"]
    del item["stress_risk"]["parameters"]["current_spread_bps"]
    before = calculate([item])
    assert before["data_completeness"]["percent"] == pytest.approx(100 * 5 / 6)
    assert (before["data_completeness"]["missing_count"], before["data_completeness"]["total_count"]) == (1, 6)
    item["stress_risk"]["company_facts"] = {"description": "Synthetic borrower", "revenue": 1000000}
    after = calculate([item])
    assert after["data_completeness"] == before["data_completeness"]
    stock = share()
    stock_before = calculate([stock])
    stock["stress_risk"]["credit_rating"] = opinion(scope="issuer", rating="BBB")
    stock_after = calculate([stock])
    assert stock_after["data_completeness"] == stock_before["data_completeness"]
    assert stock_after["score"] == stock_before["score"]


def test_manual_rating_and_country_proxy_remain_unverified_even_with_a_computable_estimate():
    item = share(value=100)
    item["stress_risk"]["country_rating"].update(source_kind="manual", manual_override=True)
    item["stress_risk"]["parameters"]["assumptions_enabled"] = True
    manual = calculate([item])
    assert manual["estimated_score"] is not None
    assert manual["data_completeness"]["percent"] == 80
    assert manual["data_completeness"]["assumed_count"] >= 1
    item["stress_risk"]["country_rating"] = opinion()
    item["stress_risk"]["parameters"]["country_basis"] = "issuer_domicile_proxy"
    proxy = calculate([item])
    assert proxy["data_completeness"]["percent"] == 80
    assert group(proxy, "country")["missing_count"] == 1


def test_negative_cash_and_registered_debt_use_absolute_exposure_weights():
    item = share(value=100)
    del item["stress_risk"]["country_rating"]
    result = calculate([item], cashAccounts=[{"value": -100, "currency": "ILS", "account_id": "qa-a"}],
                       loanAccounts=[{"value": 100, "currency": "ILS", "complete": True, "account_id": "qa-a"}])
    # (100*.8 + abs(-100)*1 + abs(100)*1) / 300; net equity
    # must not be the completeness denominator, even at the funding boundary.
    assert result["data_completeness"]["percent"] == pytest.approx(100 * 280 / 300)
    assert result["net_equity"] == -100 and result["score"] == 100
    assert (result["data_completeness"]["missing_count"], result["data_completeness"]["total_count"]) == (1, 7)
    for cash in [-100, 100]:
        cash_only = calculate([], cashAccounts=[{"value": cash, "currency": "ILS"}])
        assert cash_only["data_completeness"]["percent"] == 100
        assert cash_only["data_completeness"]["total_count"] == 1


@pytest.mark.parametrize("state", ["missing_valuation", "stale_valuation", "unknown_cash", "unknown_loan", "source_scope"])
def test_unknown_denominator_or_scope_cannot_receive_a_completeness_percentage(state):
    item = share(value=100)
    options = {}
    if state == "missing_valuation":
        item["holding"]["market_value"] = None
    elif state == "stale_valuation":
        item["stress_risk"]["valuation_date"] = "2026-11-01"
    elif state == "unknown_cash":
        options["cashAccounts"] = [{"value": None, "currency": "ILS"}]
    elif state == "unknown_loan":
        options["loanAccounts"] = [{"value": None, "currency": "ILS", "complete": False}]
    else:
        options["sourceIssues"] = ["future_transactions"]
    evidence = calculate([item], **options)["data_completeness"]
    assert evidence["percent"] is None
    assert evidence["blockers"] and not evidence["empty"]


def test_unsupported_unknown_and_early_returning_funds_do_not_fabricate_complete_evidence():
    unknown = share(value=100)
    unknown["holding"]["asset_class"] = "OTHER"
    del unknown["stress_risk"]["parameters"]["instrument_kind"]
    unknown_result = calculate([unknown])["data_completeness"]
    assert unknown_result["percent"] == 0
    assert unknown_result["missing_count"] == unknown_result["total_count"] == 5
    assert unknown_result["blockers"]
    fund = share(value=100)
    fund["holding"]["asset_class"] = "ETF"
    fund["stress_risk"]["parameters"]["instrument_kind"] = "fund"
    for children in [None, [{"weight": .5, "item": share()}]]:
        if children is not None:
            fund["stress_risk"]["lookthrough"] = children
            fund["stress_risk"]["lookthrough_verified"] = True
        evidence = calculate([fund])["data_completeness"]
        assert evidence["percent"] == 0
        assert evidence["missing_count"] == evidence["total_count"] == 5
        assert {row["code"] for row in evidence["blockers"]} >= {"fund_lookthrough"}
    fund["stress_risk"]["lookthrough"] = [{"weight": 1, "item": share(value=100)}]
    assert calculate([fund])["data_completeness"]["percent"] == 100
    # An unverified decomposition cannot become verified by enabling estimates.
    fund["stress_risk"]["lookthrough_verified"] = False
    fund["stress_risk"]["parameters"]["assumptions_enabled"] = True
    assert calculate([fund])["data_completeness"]["percent"] < 100


def test_empty_scope_is_not_applicable_and_same_symbol_accounts_keep_separate_evidence():
    evidence = calculate([])["data_completeness"]
    assert evidence["empty"] is True and evidence["percent"] is None
    assert evidence["missing_count"] == evidence["total_count"] == 0
    first, second = share("QASAME", 80, "qa-a"), share("QASAME", 20, "qa-b")
    del first["stress_risk"]["country_rating"]
    result = calculate([first, second])["data_completeness"]
    assert result["percent"] == 84 and result["missing_count"] == 1


def test_new_sidecar_does_not_change_frozen_stress_economics_or_coverage():
    current = ROOT / "web/stress-risk.js"
    previous = subprocess.run(["git", "show", "HEAD:web/stress-risk.js"], cwd=ROOT,
                              text=True, capture_output=True, check=True).stdout
    fund = share("QAFUND", 100)
    fund["holding"]["asset_class"] = "ETF"
    fund["stress_risk"]["parameters"]["instrument_kind"] = "fund"
    fund["stress_risk"]["lookthrough"] = [{"weight": 1, "item": share(value=100)}]
    fund["stress_risk"]["lookthrough_verified"] = True
    incomplete_fund = deepcopy(fund)
    del incomplete_fund["stress_risk"]["lookthrough"]
    proxy = share("QAPROXY", 100)
    proxy["stress_risk"]["parameters"].update(country_basis="issuer_domicile_proxy", assumptions_enabled=True)
    manual = share("QAMANUAL", 100)
    manual["stress_risk"]["parameters"]["assumptions_enabled"] = True
    manual["stress_risk"]["country_rating"].update(source_kind="manual", manual_override=True)
    unknown = share("QAUNKNOWN", 100)
    unknown["holding"]["market_value"] = None
    cases = [([share(value=100)], {}), ([bond()], {}), ([share(value=-100)], {"cash": 200}),
             ([], {"cash": -100}), ([], {"cash": 100}), ([], {}), ([fund], {}), ([incomplete_fund], {}),
             ([proxy], {}), ([manual], {}), ([unknown], {}),
             ([share(value=100)], {"loanAccounts": [{"value": 50, "currency": "ILS", "complete": True}]})]
    fixture = json.dumps([{"items": items, "options": {"baseCurrency": "ILS", "asOf": AS_OF, **options}} for items, options in cases])
    # HEAD can already include the sidecar after its release. Exclude only
    # that additive metadata from both outputs; compare every other field.
    result = node("const vm=require('node:vm');const assert=require('node:assert/strict');const model=require("
                  + json.dumps(str(current)) + ");const oldModule={exports:{}};vm.runInNewContext("
                  + json.dumps(previous) + ",{module:oldModule,exports:oldModule.exports,require:()=>require('./web/stress-risk-estimate.js')});"
                  + "for(const c of " + fixture + "){const now=model.calculate(c.items,c.options);delete now.data_completeness;"
                  + "const old=oldModule.exports.calculate(c.items,c.options);delete old.data_completeness;assert.equal(JSON.stringify(now),JSON.stringify(old));}console.log(true);")
    assert result is True


def completeness_browser_document(tmp_path, language):
    page = cash_browser_document(tmp_path, language)
    first, second = share("QAMISSING", 80, "qa-a"), share("QAFULL", 20, "qa-b")
    del first["stress_risk"]["country_rating"]
    setup = "\nqa.holdings=" + json.dumps([first, second]) + ";\n" + r"""
state.localAccounts=['qa-a','qa-b'].map(id=>({id,username:id,account_id:id,type:'Investment',location:'Israel',currency:'ILS',persons:[],initial_cash:0}));
state.localTransactions=[];state.localFunds=[];state.baseCurrency='ILS';state.fxRates={};
state.riskAsOf='2026-11-22';state.items=state.allPortfolioItems=qa.holdings;
state.portfolioReady=true;state.portfolioSourceState='ready';state.portfolioRefreshPending=false;
state.dashboard=defaultDashboard();state.dashboard.widgets=state.dashboard.widgets.map(w=>({...w,view:w.id==='portfolio_value'?'basic':'hidden'}));
qa.before=JSON.stringify({items:qa.holdings,accounts:state.localAccounts,transactions:state.localTransactions});
qa.render=()=>{renderAnalytics(qa.holdings);PortfolioI18n.applyToDocument(state.language);};qa.render();
qa.browserReady=true;
"""
    source = tmp_path / "cash-app.js"
    source.write_text(source.read_text() + setup)
    return page


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_scoped_completeness_is_near_top_localized_and_keyboard_touch_scroll_readable(tmp_path, chromium, language, width):
    page = completeness_browser_document(tmp_path, language)
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 1000, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.browserReady===true||!!window.qa?.errors?.length")
    assert evaluate("qa.errors") == []
    # Holding, account and pooled portfolio derive from their own scope.
    scopes = evaluate("({total:state.riskSnapshot.total.data_completeness.percent,accounts:state.riskSnapshot.accounts.map(x=>[x.key,x.risk.data_completeness.percent]),holdings:Array.from(state.riskSnapshot.total.position_risks.values()).map(x=>x.data_completeness.percent)})")
    assert scopes == {"total": 84, "accounts": [["qa-a", 80], ["qa-b", 100]], "holdings": [80, 100]}
    selector = '[data-account-summary="qa-a"] .risk-badge'
    click(command, evaluate, selector)
    browser_wait(evaluate, "!$('riskBadgeExplanation').hidden")
    assert evaluate("$('riskBadgeExplanation').children.length") == 5
    assert evaluate("Array.from($('riskBadgeExplanation').querySelectorAll('details')).every(d=>!d.open)")
    press(command, "Tab", "Tab", 9)
    press(command, "Tab", "Tab", 9)
    press(command, "Enter", "Enter", 13, "\r")
    browser_wait(evaluate, "$('riskBadgeExplanation').querySelector('details:last-child').open")
    popup = evaluate("(()=>{const p=$('riskBadgeExplanation'),r=p.getBoundingClientRect();return{text:p.innerText,left:r.left,right:r.right,top:r.top,bottom:r.bottom,client:p.clientHeight,scroll:p.scrollHeight};})()")
    expected = "Risk data completeness: 80.0%" if language == "en" else "שלמות נתוני הסיכון: 80.0%"
    assert expected in popup["text"], popup["text"]
    assert ("Data completeness, not prediction accuracy." if language == "en" else "שלמות נתונים, לא דיוק תחזית.") in popup["text"]
    if language == "he":
        for forbidden in ["Risk data completeness", "Missing input checks", "Applicable checks", "Country exposure", "prediction accuracy", "Full-model input coverage"]:
            assert forbidden not in popup["text"], popup["text"]
    assert 0 <= popup["left"] < popup["right"] <= width
    assert 0 <= popup["top"] < popup["bottom"] <= 1000
    assert evaluate("document.fonts.status") == "loaded"
    (tmp_path / "risk-completeness-tooltip.png").write_bytes(base64.b64decode(
        command("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True})["data"]))
    if popup["scroll"] > popup["client"]:
        press(command, "End", "End", 35)
        browser_wait(evaluate, "$('riskBadgeExplanation').scrollTop>0")
        press(command, "Home", "Home", 36)
        browser_wait(evaluate, "$('riskBadgeExplanation').scrollTop===0")
    press(command, "Escape", "Escape", 27)
    browser_wait(evaluate, "$('riskBadgeExplanation').hidden")
    assert evaluate("document.activeElement.matches(" + json.dumps(selector) + ")")
    press(command, "Enter", "Enter", 13, "\r")
    browser_wait(evaluate, "!$('riskBadgeExplanation').hidden")
    press(command, "Tab", "Tab", 9)
    press(command, "Tab", "Tab", 9)
    press(command, "Enter", "Enter", 13, "\r")
    assert expected in evaluate("$('riskBadgeExplanation').innerText")
    press(command, "Escape", "Escape", 27)
    browser_wait(evaluate, "$('riskBadgeExplanation').hidden")
    if width == 390:
        command("Emulation.setTouchEmulationEnabled", {"enabled": True})
        tap(command, evaluate, selector)
        browser_wait(evaluate, "!$('riskBadgeExplanation').hidden")
        tap(command, evaluate, '#riskBadgeExplanation details:last-child summary')
        assert expected in evaluate("$('riskBadgeExplanation').innerText")
        tap(command, evaluate, selector)
        browser_wait(evaluate, "$('riskBadgeExplanation').hidden")
    assert evaluate("qa.errors") == [] and evaluate("qa.posts") == []
    assert evaluate("JSON.stringify({items:qa.holdings,accounts:state.localAccounts,transactions:state.localTransactions})===qa.before")
    # Older current-model records must be unavailable, and truly legacy model
    # records retain their original explanation without fabricated completeness.
    texts = evaluate("(()=>{const r={...state.riskSnapshot.total};delete r.data_completeness;const current=stressRiskTooltip(r);r.model='portfolio-risk-v3';return{current,legacy:stressRiskTooltip(r)};})()")
    unavailable = "Risk data completeness: unavailable" if language == "en" else "שלמות נתוני הסיכון: לא זמינה"
    assert unavailable in texts["current"]
    assert ("Risk data completeness" if language == "en" else "שלמות נתוני הסיכון") not in texts["legacy"]


def test_real_wrapper_propagates_source_scope_and_missing_base_fx_without_contaminating_other_accounts(tmp_path, chromium):
    page = completeness_browser_document(tmp_path, "en")
    command, evaluate = chromium
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.browserReady===true||!!window.qa?.errors?.length")
    result = evaluate("""(()=>{
      state.localTransactions=[{account_db_id:'qa-a',action:'BUY',trade_date:'2026-11-23',symbol:'QAFUTURE',quantity:1,price:1,currency:'ILS'}];
      const pending=portfolioRiskSnapshot(qa.holdings);
      const first=qa.holdings[0];state.localTransactions=[];
      first.holding.currency='USD';first.stress_risk.currency_exposures={USD:1};
      const noFx=portfolioRiskSnapshot(qa.holdings);
      const summarize=s=>({total:s.total.data_completeness,accounts:Object.fromEntries(s.accounts.map(a=>[a.key,a.risk.data_completeness]))});
      return{pending:summarize(pending),noFx:summarize(noFx)};
    })()""")
    for state in ["pending", "noFx"]:
        assert result[state]["total"]["percent"] is None
        assert result[state]["accounts"]["qa-a"]["percent"] is None
        assert result[state]["accounts"]["qa-b"]["percent"] == 100
    assert {row["code"] for row in result["pending"]["total"]["blockers"]} >= {"source_scope"}
    assert {row["code"] for row in result["noFx"]["total"]["blockers"]} >= {"valuation"}
    assert evaluate("qa.errors") == [] and evaluate("qa.posts") == []
