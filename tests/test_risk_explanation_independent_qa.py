"""Independent explanation UX acceptance using synthetic disposable browsers."""
import base64
import json

import pytest

from test_account_cash_update_qa import browser_wait, cash_browser_document
from test_native_account_history_qa import chromium
from test_risk_scale_v4_browser_qa import click, fixture_page, press, tap
from test_cash_fund_risk_frontend import run_ui
from test_risk_scale_v4_independent_qa import CASES


def test_explanation_boundaries_preserve_unavailable_zero_cap_and_legacy_meaning():
    cases = [CASES[number - 1] for number in (1, 2, 4, 6, 13, 20, 50, 21)]
    run_ui("const cases=" + json.dumps(cases) + r''';
const model=require('./web/stress-risk.js'),results=cases.map(c=>model.calculate(c.items,c.options));
for(const risk of results) {
 const original=JSON.stringify(risk),sections=stressRiskExplanationSections(risk);
 assert.equal(sections.length,5);
 assert.ok(sections.at(-1).technical&&sections.at(-1).collapsed);
 assert.equal(JSON.stringify(risk),original);
}
const plain=r=>stressRiskExplanationSections(r).flatMap(s=>s.lines).join('\n');
assert.ok(plain(results[0]).includes('zero modeled loss'));
assert.ok(plain(results[1]).includes('zero modeled loss'));
assert.ok(plain(results[2]).includes('not a measured 100% loss'));
assert.ok(!plain(results[2]).includes('largest tested loss is 100'));
assert.ok(plain(results[3]).includes('raise or lower'));
assert.ok(plain(results[5]).includes('108.00%')&&plain(results[5]).includes('capped at 100'));
assert.ok(plain(results[6]).includes('cannot be established'));
assert.ok(!plain(results[6]).includes('score is 0'));
const shortDriver=stressRiskExplanationSections(results[7])[1].lines.join('\n');
assert.ok(/100(?:\.0+)?%/.test(shortDriver),'Short issuer-rally loss must expose the upward price assumption');
assert.ok(!shortDriver.includes('assumes distress'),'A price increase that harms shorts is not issuer distress');
const tiny={...results[4],score:0,loss_pct:.000001,stress_loss:.000001,net_equity:100};
assert.ok(plain(tiny).includes('<0.0001%'));
assert.ok(!/Modeled loss \u20680\.00 /.test(plain(tiny)),'A tiny positive monetary loss must not become a displayed zero');
for(const version of ['portfolio-risk-v2','portfolio-risk-v3'])assert.deepEqual(stressRiskExplanationSections({...results[4],model:version}),[]);
''')


def test_all_raw_economic_case_explanation_labels_and_lines_are_localized():
    run_ui("const cases=" + json.dumps(CASES) + r''';
const model=require('./web/stress-risk.js');
for(const c of cases) {
 const risk=model.calculate(c.items,c.options);
 state.language='en';const en=stressRiskExplanationSections(risk);
 state.language='he';const he=stressRiskExplanationSections(risk);
 assert.equal(en.length,he.length);
 for(let i=0;i<en.length;i++) {
  assert.notEqual(en[i].title,he[i].title,'Untranslated heading: '+en[i].title);
  assert.equal(en[i].lines.length,he[i].lines.length);
  for(let j=0;j<en[i].lines.length;j++)assert.notEqual(en[i].lines[j],he[i].lines[j],'Untranslated explanation: '+en[i].lines[j]);
 }
}
''')


def test_first_view_marks_assumed_percentages_and_preserves_verified_precision():
    cases = [CASES[number - 1] for number in (27, 6, 50)]
    run_ui("const cases=" + json.dumps(cases) + r''';
const model=require('./web/stress-risk.js');
const verified=model.calculate(cases[0].items,cases[0].options);
const manual=JSON.parse(JSON.stringify(cases[0]));
manual.items[0].stress_risk.sovereign_rating.manual_override=true;
manual.items[0].stress_risk.parameters.assumptions_enabled=true;
const explicit=model.calculate(manual.items,manual.options);
const proxy=model.calculate(cases[1].items,cases[1].options);
const unknown=model.calculate(cases[2].items,cases[2].options);
assert.equal(verified.status,'ok');assert.equal(explicit.status,'estimate');
assert.equal(explicit.score,null);assert.ok(Number.isFinite(explicit.estimated_score));
assert.equal(explicit.loss_pct,verified.loss_pct,'Evidence status must not change this scenario arithmetic');
for(const language of ['en','he']) {
 state.language=language;
 const first=r=>stressRiskExplanationSections(r)[0].lines.join('\n');
 const exact=stressRiskExactPercent(verified.loss_pct);
 assert.ok(first(verified).includes(exact)&&!first(verified).includes('~'),'Verified first view retains the exact percentage without approximation');
 assert.ok(first(explicit).includes('~'+exact),'Explicit assumptions must remain visibly estimated in first view');
 assert.ok(first(proxy).includes('~'+stressRiskExactPercent(proxy.provisional_loss_pct)),'Asset-class proxies must remain visibly estimated in first view');
 assert.ok(!first(unknown).includes('~0%'),'Unknown whole scope must not become an estimated zero');
 for(const risk of [explicit,proxy]) {
  const badge=riskBadge(risk),number=badge.match(/<bdi dir="ltr">([^<]*)<\/bdi>/)[1];
  assert.ok(!number.includes('~')&&!number.includes('%'),'Compact integer badge convention remains unchanged');
 }
}
''')


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_real_dashboard_explanation_localization_and_layout(tmp_path, chromium, language, width):
    page = fixture_page(tmp_path, language)
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 850, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.browserReady===true")
    click(command, evaluate, '[data-account-summary="qa-leveraged"] .risk-badge')
    popup = evaluate("(()=>{const p=$('riskBadgeExplanation'),r=p.getBoundingClientRect();return{text:p.innerText,sections:p.children.length,details:[...p.querySelectorAll('details')].map(d=>d.open),left:r.left,right:r.right,top:r.top,bottom:r.bottom,overflow:document.documentElement.scrollWidth>innerWidth}})()")
    assert popup["sections"] == 5 and popup["details"] == [False, False]
    assert "108.00%" in popup["text"]
    assert 0 <= popup["left"] < popup["right"] <= width
    assert 0 <= popup["top"] < popup["bottom"] <= 850
    assert not popup["overflow"]
    (tmp_path / "risk-explanation.png").write_bytes(base64.b64decode(command("Page.captureScreenshot", {"format": "png"})["data"]))
    if language == "he":
        for word in ["Why is", "What drives", "What can", "Improve the estimate", "Calculation details", "Modeled loss", "not a probability", "issuer and reprices"]:
            assert word not in popup["text"], popup["text"]
    else:
        assert "Why is the score 100?" in popup["text"]
        assert "not a probability" in popup["text"]
    assert evaluate("document.fonts.status") == "loaded"
    assert evaluate("qa.errors") == []


def test_explanation_reconciles_raw_cash_issuer_fx_and_intrinsic_scope():
    run_ui(r'''
const model=require('./web/stress-risk.js');
const item={holding:{symbol:'QA',account_id:'a',quantity:20,market_value:2558,currency:'USD',asset_class:'EQUITY'},
 stress_risk:{valuation_date:'2026-11-27',security_key:'QA|NASDAQ|USD',issuer_id:'legal:qa',instrument_kind:'equity',parameters:{}}};
const options={baseCurrency:'ILS',asOf:'2026-11-27',normalizeField:(row,field)=>row.holding[field]*(row.holding.currency==='USD'?4:1)};
const calc=(value,cash)=>model.calculate([{...item,holding:{...item.holding,market_value:value}}],{...options,cashAccounts:[{value:cash,currency:'ILS',account_id:'a'}]});
const risk=calc(2558,1768),before=JSON.stringify(risk);
// Independent monetary oracle: 2558*4 exposure, issuer distress60%, cash1768.
assert.ok(Math.abs(risk.provisional_loss-2558*4*.6)<1e-8);
assert.ok(Math.abs(risk.provisional_loss_pct-51.16)<1e-8);
const sections=stressRiskExplanationSections(risk),visible=sections.filter(s=>!s.collapsed).flatMap(s=>s.lines).join('\n');
assert.ok(visible.includes('51')&&visible.includes('51.16%'));
assert.ok(visible.includes('6,139.20')&&visible.includes('12,000.00'));
assert.ok(/60(?:\.0+)?%/.test(visible),'Binding issuer-distress assumption must explain the 51.16% result');
assert.ok(visible.includes('not a probability'));
assert.ok(!visible.includes('65.9%'),'Data completeness is not the loss calculation');
assert.ok(stressRiskExplanationSections(risk).some(s=>s.lines.some(l=>l.includes('raise or lower'))));
assert.equal(JSON.stringify(risk),before,'Explanation must not mutate financial data');
const half=calc(1279,6884),intrinsic={...calc(1279,0),intrinsic:true};
assert.ok(Math.abs(half.provisional_loss_pct-25.58)<1e-8);
assert.ok(Math.abs(intrinsic.provisional_loss_pct-60)<1e-8);
assert.ok(stressRiskExplanationSections(intrinsic).flatMap(s=>s.lines).join('\n').includes('does not change this score'));
assert.deepEqual(stressRiskExplanationSections({...risk,model:'portfolio-risk-v3'}),[]);
''')


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_structured_popup_keyboard_refresh_and_text_safety(tmp_path, chromium, language, width):
    page = cash_browser_document(tmp_path, language)
    source = tmp_path / "cash-app.js"
    source.write_text(source.read_text() + r'''
qa.attack='<img src=x onerror="window.qa.injected=true">';
qa.sections=[{title:qa.attack,lines:[qa.attack,'Score 51 means 51.16% modeled loss.']},
 {title:'Technical details',technical:true,collapsed:true}];
$('analyticsBoard').replaceChildren();
for(const id of ['qa-risk-a','qa-risk-b']) {
 const button=document.createElement('button');button.id=id;button.textContent='51';
 button.dataset.riskExplanation=qa.attack+'\n'+('Long synthetic technical line\n'.repeat(50));
 button.dataset.riskExplanationSections=JSON.stringify(qa.sections);
 $('analyticsBoard').append(button);
}
qa.browserReady=true;
''')
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 800, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.browserReady===true")
    for identifier in ["qa-risk-a", "qa-risk-b"]:
        evaluate("$(" + json.dumps(identifier) + ").scrollIntoView({behavior:'instant',block:'center'})")
        point = evaluate("(()=>{const r=$(" + json.dumps(identifier) + ").getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2}})()")
        command("Input.dispatchMouseEvent", {"type": "mouseMoved", **point})
        browser_wait(evaluate, "$(" + json.dumps(identifier) + ").getAttribute('aria-expanded')==='true'")
    assert evaluate("$('qa-risk-a').getAttribute('aria-expanded')") == "false"
    click(command, evaluate, "#qa-risk-a")
    browser_wait(evaluate, "!$('riskBadgeExplanation').hidden")
    assert evaluate("$('riskBadgeExplanation').querySelectorAll('img').length") == 0
    assert evaluate("qa.injected===true") is False
    assert evaluate("$('riskBadgeExplanation').innerText.includes(qa.attack)")
    assert evaluate("$('riskBadgeExplanation').querySelector('details').open") is False
    press(command, "Tab", "Tab", 9)
    assert evaluate("document.activeElement.matches('#riskBadgeExplanation summary')"), "Technical details must be reachable directly from pinned badge"
    press(command, "Enter", "Enter", 13, "\r")
    browser_wait(evaluate, "$('riskBadgeExplanation').querySelector('details').open")
    press(command, "End", "End", 35)
    browser_wait(evaluate, "$('riskBadgeExplanation').scrollTop>0")
    scroll = evaluate("$('riskBadgeExplanation').scrollTop")
    evaluate("$('qa-risk-a').dataset.riskExplanation+=' updated'")
    browser_wait(evaluate, "$('riskBadgeExplanation').textContent.includes('updated')")
    assert evaluate("$('riskBadgeExplanation').querySelector('details').open") is True
    assert evaluate("$('riskBadgeExplanation').scrollTop") == scroll
    bounds = evaluate("(()=>{const p=$('riskBadgeExplanation'),r=p.getBoundingClientRect();return [r.left,r.right,r.top,r.bottom,document.documentElement.scrollWidth,innerWidth]})()")
    assert 0 <= bounds[0] < bounds[1] <= width and 0 <= bounds[2] < bounds[3] <= 800
    assert bounds[4] <= bounds[5]
    press(command, "Escape", "Escape", 27)
    browser_wait(evaluate, "$('riskBadgeExplanation').hidden")
    assert evaluate("document.activeElement.id") == "qa-risk-a"
    click(command, evaluate, "#qa-risk-b")
    assert evaluate("$('riskBadgeExplanation').querySelector('details').open") is False
    assert evaluate("$('riskBadgeExplanation').scrollTop") == 0
    press(command, "Escape", "Escape", 27)
    if width == 390:
        command("Emulation.setTouchEmulationEnabled", {"enabled": True})
        tap(command, evaluate, "#qa-risk-a")
        browser_wait(evaluate, "!$('riskBadgeExplanation').hidden")
        tap(command, evaluate, "#qa-risk-a")
        browser_wait(evaluate, "$('riskBadgeExplanation').hidden")
        command("Emulation.setTouchEmulationEnabled", {"enabled": False})
    # Invalid structured payloads retain the safe plain-text compatibility path.
    for encoded in ["not json", "[]", '[{"title":"Bad","lines":[12]}]']:
        evaluate("$('qa-risk-b').dataset.riskExplanationSections=" + json.dumps(encoded))
        click(command, evaluate, "#qa-risk-b")
        assert evaluate("$('riskBadgeExplanation').getAttribute('role')") == "tooltip"
        assert evaluate("$('riskBadgeExplanation').querySelectorAll('img,details').length") == 0
        assert evaluate("$('riskBadgeExplanation').textContent.includes(qa.attack)")
        press(command, "Escape", "Escape", 27)
    assert evaluate("qa.errors") == []
    assert evaluate("qa.posts") == []
