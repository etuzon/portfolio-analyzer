"""F-014 cross-surface behavior with synthetic evidence and an isolated assistant."""

import json
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_account_cash_update_qa import browser_wait, cash_browser_document, enter
from test_assistant_chat_frontend import _functions, _run
from test_native_account_history_qa import chromium
from test_technical_analysis import alpha

from app import main
from app import technical_analysis as ta
from app.alerts import AlertStore, alert_rule_options
from app.technical_patterns import RULES


def _setup(monkeypatch):
    end = date(2026, 7, 20)
    hub, cache = alpha(end)
    holding = {
        "symbol": "ABC",
        "currency": "USD",
        "stock_market": "NYSE",
        "asset_class": "EQUITY",
        "account_id": "a",
        "account": "Fixture",
        "market_value": 100,
    }
    items = [{"holding": holding}]
    monkeypatch.setattr(
        main, "local_store", SimpleNamespace(list_accounts=lambda: [{"id": "a", "type": "Investment"}])
    )
    monkeypatch.setattr(main, "_portfolio_alert_source_items", lambda: (items, "cached"))
    monkeypatch.setattr(main, "config", SimpleNamespace(dashboard={"base_currency": "USD"}))
    monkeypatch.setattr(main, "hub", lambda: hub)
    monkeypatch.setattr(ta, "completed_session", lambda now: end)
    return items, cache["av:prices:ABC"]["Time Series (Daily)"][end.isoformat()]


def test_shared_chart_signal_and_saved_rule(monkeypatch, tmp_path):
    items, final = _setup(monkeypatch)
    store = AlertStore(tmp_path / "technical.json")
    key = "technical_breakout"
    store.add_rule(
        {"name": "Test", "signal": "watch", "conditions": [{"metric": key, "operator": "=", "value": "1"}]}
    )
    monkeypatch.setattr(main, "alert_store", AlertStore(store.path))
    items.append({"holding": dict(items[0]["holding"], account_id="other", stock_market="NASDAQ")})
    result = main._run_portfolio_alerts()[0]
    assert result["matches"][0]["reasons"][0]["metric"] == key
    assert result["matches"][0]["reasons"][0]["value"] == 1
    assert ta.analyze(main.hub(), "ABC", "NYSE", summary=True)["markers"][0]["rule"] == "breakout"
    final["1. open"] = None
    rechecked = main._run_portfolio_alerts()[0]
    assert rechecked["matches"] == [] and rechecked["rule"]["last_missing_count"] == 1
    assert AlertStore(store.path).list_rules()[0]["last_matches"] == []


@pytest.mark.parametrize(
    "change",
    [{"stock_market": "NASDAQ"}, {"asset_class": "BOND"}, {"secondary_symbol": "XYZ"}, {"currency": "EUR"}],
)
def test_symbol_collision_or_nontechnical_request_does_not_read_pattern_inputs(monkeypatch, change):
    items, _ = _setup(monkeypatch)
    monkeypatch.setattr(ta, "technical_alerts", lambda *_: pytest.fail("ambiguous or unrelated request"))
    main._portfolio_alert_rows({"confirmed_breakout"})
    items.append({"holding": dict(items[0]["holding"], **change)})
    rows, _ = main._portfolio_alert_rows({"technical_breakout"})
    assert "technical_breakout" not in rows[0]


def test_pattern_options_and_fixed_confirmation_only(tmp_path):
    keys = {item["key"] for item in alert_rule_options()["metrics"] if item["group"] == "Technical patterns"}
    assert keys == {"technical_" + key for key in RULES}
    store = AlertStore(tmp_path / "invalid.json")
    for operator, value in ((">", 0), ("=", 0), ("=", True)):
        with pytest.raises(ValueError, match="confirmed signal"):
            store.add_rule(
                {
                    "name": "Bad",
                    "conditions": [{"metric": "technical_hammer", "operator": operator, "value": value}],
                }
            )


def test_bilingual_editor_reviewable_draft_and_outlook_races():
    js = Path("web/technical-analysis.js").read_text()
    functions = _functions(
        "technicalEvidenceDraft",
        "explainTechnicalAnalysis",
        "loadOutlookTechnical",
        "renderOutlookTechnical",
        "alertMetric",
        "updateAlertConditionGuidance",
    )
    _run(
        functions
        + """
const document = {addEventListener() {}};
const formatDate = day => day.split('-').reverse().join('/');
const money = value => '$' + value;
const operator={value:'<',dataset:{}}, threshold={value:'8',dataset:{}}, metric={value:'technical_breakout'};
const row = {querySelector: selector => ({'[data-alert-condition-metric]':metric,
 '[data-alert-condition-operator]':operator,'[data-alert-condition-value]':threshold})[selector]};
const ALERT_METRIC_LOCALIZATIONS = {};
state.alertOptions = """
        + json.dumps(alert_rule_options())
        + ";\n"
        + js
        + """
updateAlertConditionGuidance(row);
assert.ok(operator.disabled && threshold.readOnly && operator.value === '=' && threshold.value === '1');
metric.value='current_ratio';
updateAlertConditionGuidance(row);
assert.ok(!operator.disabled && !threshold.readOnly && operator.value === '<' && threshold.value === '8');
const day='2026-07-20';
const event={date:day,confirmed_on:day,status:'confirmed',status_date:day,rule:'breakout',level:101,price:102};
const data={symbol:'ABC',stock_market:'NYSE',snapshot:'example',source:'alpha_vantage',as_of:day,state:'ok',
  series:[{date:day,close:102,rsi14:75}],markers:[event],reasons:[]};
const ui = assistantUi();
ui.chat={id:'old',risk_context:{kind:'other'}};
$('assistantPrompt').value='Unrelated unsent question';
$('technicalExplain').closest=()=>null;
for (const language of ['en','he']) {
 state.language=language;
 const he=language==='he';
 for(const entry of state.alertOptions.metrics.filter(m=>m.key.startsWith('technical_'))) {
   const localized=alertMetric(entry.key);
   assert.equal(/[א-ת]/.test(localized.label),he, entry.key);
   if (!he) assert.equal(localized.label,entry.label);
 }
 api=async()=>assert.fail('must not send automatically');
 explainTechnicalAnalysis(data,{...event});
 assert.equal(opened.at(-1)[0],'assistantModal');
 assert.equal(ui.chat,null); assert.equal(ui.pendingRiskContext,null);
 assert.equal(ui.drafts.old,'Unrelated unsent question');
 const prompt=$('assistantPrompt').value;
 assert.ok(prompt.includes('20/07/2026') && prompt.includes('102') && !prompt.includes('Unrelated'));
 assert.equal(/[א-ת]/.test(prompt),he);
 assert.equal(/Selected chart event|Confirmed event|Explain the technical/.test(prompt),!he);
 assert.equal(prompt.split(window.technicalRuleLabel('breakout')).length,2);
 assert.equal(/[א-ת]/.test(alertMetric('technical_breakout').guidance.description),he);
 api=async path=>path.endsWith('/chats') ? {chats:[{id:'old'}]} : {enabled:true};
 await loadAssistantChats(); assert.equal(ui.chat,null);
 assert.equal($('assistantPrompt').value,prompt);
 const original=state.companyOutlook=Object.freeze({symbol:'ABC',score:73});
 renderOutlookTechnical(original);
 api=async path=>{assert.ok(path.includes('summary=true'));return data;};
 await loadOutlookTechnical();
 const reading=$('outlookTechnicalStatus').textContent;
 assert.ok(reading.includes('20/07/2026') && reading.includes('102') && reading.includes(window.technicalRuleLabel('breakout')));
 api=async()=>({...data,state:'stale'});
 await loadOutlookTechnical();
 assert.ok(!$('outlookTechnicalStatus').textContent.includes('102'));
 let finish;
 api=()=>new Promise(resolve=>{finish=resolve;});
 const stale=loadOutlookTechnical();
 state.companyOutlook={symbol:'XYZ'};
 renderOutlookTechnical(state.companyOutlook);
 finish(data); await stale;
 assert.equal($('outlookTechnicalStatus').textContent,'');
 renderOutlookTechnical({...original,backtest:true});assert.ok($('outlookTechnical').hidden);
}
"""
    )


@pytest.mark.parametrize("language,width", [("en", 1366), ("he", 390)])
def test_pattern_controls_and_new_chat_in_browser(tmp_path, chromium, language, width):
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    command(
        "Emulation.setDeviceMetricsOverride",
        {"width": width, "height": 850, "deviceScaleFactor": 1, "mobile": False},
    )
    command("Page.navigate", {"url": cash_browser_document(tmp_path, language).as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate("state.alertOptions = " + json.dumps(alert_rule_options()) + "; void 0;")
    evaluate(r"""
    $('researchModal').hidden=false;
    setResearchSection('signals');
    resetAlertForm();
    const measure=$('alertConditionMetric0');
    measure.value='technical_breakout';
    measure.dispatchEvent(new Event('change',{bubbles:true}));
    """)
    assert evaluate("readAlertConditions()") == [{"metric": "technical_breakout", "operator": "=", "value": "1"}]
    assert evaluate("document.querySelector('[data-alert-condition-operator]').disabled")
    assert evaluate("document.querySelector('[data-alert-condition-value]').readOnly")
    assert evaluate(
        "document.querySelector('.signal-condition-guidance').textContent.includes(technicalRuleLabel('breakout'))"
    )
    evaluate(r"""
    $('researchModal').hidden=true;
    api=async (path, options={})=>{
      if(options.method==='POST') qa.posts.push(path);
      if(path==='/api/assistant/status')return {enabled:true};
      if(path==='/api/assistant/chats')return {chats:[{id:'other',title:'Previous chat',message_count:1}],max_chats:10};
      return {items:[]};
    };
    $('securityDetailModal').hidden=false;
    const day='2026-07-20', eventMarker={rule:'breakout',status:'confirmed',date:day,status_date:day,price:103,level:102};
    explainTechnicalAnalysis({symbol:'ABC',stock_market:'NYSE',snapshot:'fixture',source:'alpha_vantage',
      state:'ok',as_of:day,series:[{close:103,date:day}],markers:[eventMarker]},eventMarker);
    """)
    browser_wait(evaluate, "!assistantUi().loading && document.activeElement.id==='assistantPrompt'")
    assert evaluate("assistantUi().chat===null && $('securityDetailModal').inert")
    assert evaluate(
        "$('assistantPrompt').value.includes('20/07/2026') && $('assistantPrompt').value.includes(technicalRuleLabel('breakout'))"
    )
    assert evaluate("qa.posts.length===0 && !qa.errors.length")
    evaluate("closeModal($('assistantModal')); void 0;")
    assert evaluate("!$('securityDetailModal').inert")


@pytest.mark.parametrize("width,language", [(1376, "en"), (390, "he")])
def test_expanded_chart_releases_focus_for_explanation(tmp_path, chromium, monkeypatch, width, language):
    from test_chart_toolbar_layout import ready
    from test_security_plot import OPEN_CHART

    end = date(2026, 7, 20)
    hub, _ = alpha(end, 402)
    monkeypatch.setattr(ta, "completed_session", lambda _: end)
    data = ta.analyze(hub, "ABC", "NYSE")
    command, evaluate = ready(tmp_path, chromium, width, language)
    evaluate(OPEN_CHART.replace("EXAMPLE", "ABC").replace("NASDAQ", "NYSE"))
    evaluate("qa.technical=" + json.dumps(data) + "; void 0;")
    evaluate("""
    api=async (path,options={})=>{
      if(options.method==='POST') qa.posts.push(path);
      if(path.startsWith('/api/security/technical'))return qa.technical;
      if(path==='/api/assistant/status')return {enabled:true};
      if(path==='/api/assistant/chats')return {chats:[],max_chats:10};
      return {items:[]};
    };
    $('technicalToggle').click();
    """)
    browser_wait(evaluate, "!$('technicalStudy').hidden")
    evaluate("$('expandSecurityChart').click(); $('technicalExplain').focus();")
    assert evaluate("$('expandedChart').open && document.activeElement.id==='technicalExplain'")
    enter(command)
    browser_wait(evaluate, "document.activeElement.id==='assistantPrompt'")
    assert evaluate("!$('expandedChart').open && !$('assistantModal').hidden && qa.posts.length===0")
    evaluate("closeModal($('assistantModal')); void 0;")
    browser_wait(evaluate, "document.activeElement.id==='technicalExplain' && !$('securityDetailModal').inert")
