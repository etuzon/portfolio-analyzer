"""Risk explanations identify evidence completeness without prediction claims."""
import base64
import json
from pathlib import Path

import pytest

from test_cash_fund_risk_frontend import run_ui
from test_account_cash_update_qa import browser_wait
from test_native_account_history_qa import chromium
from test_risk_scale_v4_browser_qa import fixture_page, press, tap


ROOT = Path(__file__).resolve().parents[1]


def test_completeness_is_early_localized_and_names_largest_missing_groups():
    run_ui(r"""
const evidence={model:'risk-input-completeness-v1',percent:73.25,missing_count:7,total_count:20,assumed_count:2,empty:false,blockers:[],groups:[
 {code:'credit',missing_count:1,total_count:2,affected_value_percent:10},
 {code:'currency',missing_count:3,total_count:5,affected_value_percent:75},
 {code:'issuer',missing_count:1,total_count:5,affected_value_percent:20},
 {code:'country',missing_count:2,total_count:5,affected_value_percent:50},
]};
const risk={model:'portfolio-risk-v4',score:40,loss_pct:40,net_equity:100,base_currency:'ILS',
 coverage:{complete:false,covered_value_percent:20},gaps:[{code:'fx',symbol:'SYNTHETIC'}],data_completeness:evidence};
const original=JSON.stringify(risk);
for(const language of ['en','he']) {
 state.language=language;
 const lines=stressRiskCompletenessLines(risk),tooltip=riskTooltip(risk),html=riskBadge(risk);
 assert.equal(lines[0],optionLabel('Risk data completeness: {percent}%').replace('{percent}','73.3'));
 assert.equal(lines[1],optionLabel('Missing input checks: {missing} of {total}').replace('{missing}','7').replace('{total}','20'));
 assert.ok(tooltip.indexOf(lines[0])<tooltip.indexOf(optionLabel('Fixed hypothetical shocks revalue current exposures immediately. These are assumptions, not forecasts, loss probabilities or a validated general risk rating.')));
 assert.ok(tooltip.includes(optionLabel('Data completeness, not prediction accuracy.')));
 const named=lines.filter(line=>line.startsWith('•'));
 assert.equal(named.length,3);
 assert.ok(named[0].includes(optionLabel('Economic currency exposure')));
 assert.ok(named[1].includes(optionLabel('Country exposure and credit')));
 assert.ok(named[2].includes(optionLabel('Issuer identity')));
 assert.ok(lines.includes(optionLabel('Additional missing input groups: {count}').replace('{count}','1')));
 assert.ok(lines.includes(optionLabel('Assumed input checks: {count}; not counted as verified.').replace('{count}','2')));
 assert.ok(tooltip.includes(optionLabel('Input coverage: {percent}% of gross securities and positive cash').replace('{percent}','20.0')));
 assert.ok(html.includes('aria-describedby="riskBadgeExplanation"'));
 assert.ok(html.includes('data-risk-explanation='));
 if(language==='he') for(const word of ['Risk data completeness','Missing input checks','Economic currency','Critical gap','prediction accuracy','Assumed input'])assert.ok(!tooltip.includes(word),word);
}
assert.equal(JSON.stringify(risk),original,'tooltip must not alter financial inputs or sidecar');
""")


def test_unknown_scope_empty_legacy_and_unrecorded_results_never_invent_completeness():
    run_ui(r"""
const base={model:'portfolio-risk-v4',score:40,loss_pct:40,net_equity:100};
for(const language of ['en','he']) {
 state.language=language;
 const unavailable=optionLabel('Risk data completeness: unavailable');
 assert.ok(stressRiskCompletenessLines(base).includes(unavailable));
 for(const percent of [null,undefined,NaN,Infinity,-1,101,'100',true]) {
  const risk={...base,data_completeness:{model:'risk-input-completeness-v1',percent,missing_count:1,total_count:4,blockers:[],groups:[]}};
  assert.equal(stressRiskCompletenessLines(risk)[0],unavailable);
 }
 const blocked={...base,data_completeness:{model:'risk-input-completeness-v1',percent:null,missing_count:1,total_count:4,
  blockers:[{code:'loan_balance'},{code:'source_scope'},{code:'loan_balance'}],groups:[]}};
 const blockedLines=stressRiskCompletenessLines(blocked);
 assert.equal(blockedLines[0],unavailable,'the engine withholds a percentage when the scope cannot be measured');
 assert.equal(blockedLines.filter(line=>line===optionLabel('Critical gaps:')).length,1);
 assert.equal(blockedLines.filter(line=>line.startsWith('• ')).length,2);
 assert.ok(blockedLines.some(line=>line.includes(optionLabel('A registered loan balance or currency is missing.'))));
 assert.ok(blockedLines.some(line=>line.includes(optionLabel('The source data do not cover the complete assessment scope.'))));
 const knownUnsupported={...base,data_completeness:{...blocked.data_completeness,percent:50,
  blockers:[{code:'unsupported_instrument'}]}};
 const unsupportedLines=stressRiskCompletenessLines(knownUnsupported);
 assert.equal(unsupportedLines[0],optionLabel('Risk data completeness: {percent}%').replace('{percent}','50.0'));
 assert.ok(unsupportedLines.some(line=>line.includes(optionLabel('This instrument needs a supported pricing model.'))));
 const empty={...base,data_completeness:{model:'risk-input-completeness-v1',percent:null,missing_count:0,total_count:0,empty:true,groups:[],blockers:[]}};
 assert.equal(stressRiskCompletenessLines(empty)[0],optionLabel('Risk data completeness: not applicable'));
 assert.ok(!stressRiskCompletenessLines(empty).join('\n').includes('100.0%'));
 assert.deepEqual(stressRiskCompletenessLines({...blocked,model:'portfolio-risk-v3'}),[],'legacy results retain their recorded meaning');
 const badCount={...base,data_completeness:{model:'risk-input-completeness-v1',percent:100,missing_count:5,total_count:4}};
 assert.equal(stressRiskCompletenessLines(badCount)[0],unavailable);
}
""")


def test_percentage_precision_does_not_round_missing_evidence_into_complete():
    run_ui(r"""
const risk={model:'portfolio-risk-v4',data_completeness:{model:'risk-input-completeness-v1',percent:99.999,
 missing_count:1,total_count:20,blockers:[],groups:[{code:'currency',missing_count:1,total_count:20,affected_value_percent:.0005}]}};
for(const language of ['en','he']) {
 state.language=language;
 const lines=stressRiskCompletenessLines(risk);
 assert.equal(lines[0],optionLabel('Risk data completeness: {percent}%').replace('{percent}','>99.9'));
 assert.ok(lines.find(line=>line.startsWith('•')).includes('<0.1%'));
 assert.ok(!lines[0].includes('100.0'));
}
""")


def test_help_explains_scope_weighting_and_independent_full_model_coverage():
    help_source = (ROOT / "web/index.html").read_text()
    paragraph = help_source.split("Hover, focus or tap a current stress-loss badge for Risk data completeness", 1)[1].split("</p>", 1)[0]
    for phrase in ("same holding, account or portfolio scope", "count equally", "absolute exposure values",
                   "not prediction accuracy", "does not change the stress-loss score", "Full-model input coverage remains a separate measure"):
        assert phrase in paragraph
    run_ui("""
const help=""" + json.dumps("Hover, focus or tap a current stress-loss badge for Risk data completeness" + paragraph) + r""";
const translated=window.PortfolioI18n.translate(help,'he');
assert.notEqual(translated,help);assert.ok(translated.includes('שלמות נתוני הסיכון'));
""")


@pytest.mark.parametrize("language", ["en", "he"])
def test_phone_tooltip_completeness_is_visible_by_focus_and_tap(tmp_path, chromium, language):
    page = fixture_page(tmp_path, language)
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    command("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 800, "deviceScaleFactor": 1, "mobile": False})
    command("Emulation.setTouchEmulationEnabled", {"enabled": True})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.browserReady===true||!!window.qa?.errors?.length")
    assert evaluate("qa.errors") == []
    evaluate(r"""(()=>{
      const current=state.riskSnapshot.accounts.find(row=>row.key==='qa-leveraged').risk;
      current.data_completeness={model:'risk-input-completeness-v1',percent:75,missing_count:2,total_count:8,assumed_count:1,
       empty:false,blockers:[],groups:[{code:'currency',missing_count:1,total_count:2,affected_value_percent:50},
       {code:'country',missing_count:1,total_count:2,affected_value_percent:25}]};
      const badge=document.querySelector('[data-account-summary="qa-leveraged"] .risk-badge');
      badge.dataset.riskExplanation=stressRiskTooltip(current);
      badge.scrollIntoView({behavior:'instant',block:'center'});badge.focus();
    })()""")
    browser_wait(evaluate, "!$('riskBadgeExplanation').hidden")
    prefix = "Risk data completeness" if language == "en" else "שלמות נתוני הסיכון"
    state = evaluate("(()=>{const p=$('riskBadgeExplanation'),r=p.getBoundingClientRect();return{text:p.innerText,left:r.left,right:r.right,top:r.top,bottom:r.bottom,scroll:p.scrollTop,description:document.activeElement.getAttribute('aria-describedby')}})()")
    assert "108.00%" in state["text"]
    assert prefix + ": 75.0%" not in state["text"], "Detailed coverage belongs below the score explanation"
    assert state["description"] == "riskBadgeExplanation"
    assert 0 <= state["left"] < state["right"] <= 390
    assert 0 <= state["top"] < state["bottom"] <= 800
    assert state["scroll"] == 0
    press(command, "Enter", "Enter", 13, "\r")  # Pin the focused explanation.
    press(command, "Tab", "Tab", 9)
    press(command, "Tab", "Tab", 9)
    press(command, "Enter", "Enter", 13, "\r")
    browser_wait(evaluate, "$('riskBadgeExplanation').querySelector('details:last-child').open")
    assert prefix + ": 75.0%" in evaluate("$('riskBadgeExplanation').innerText")
    press(command, "End", "End", 35)
    if evaluate("$('riskBadgeExplanation').scrollHeight>$('riskBadgeExplanation').clientHeight"):
        assert evaluate("$('riskBadgeExplanation').scrollTop") > 0
    press(command, "Escape", "Escape", 27)
    browser_wait(evaluate, "$('riskBadgeExplanation').hidden")
    tap(command, evaluate, '[data-account-summary="qa-leveraged"] .risk-badge')
    browser_wait(evaluate, "!$('riskBadgeExplanation').hidden")
    tap(command, evaluate, '#riskBadgeExplanation details:last-child summary')
    assert prefix in evaluate("$('riskBadgeExplanation').innerText")
    screenshot = command("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True})
    (tmp_path / "risk-completeness-phone.png").write_bytes(base64.b64decode(screenshot["data"]))
