"""Isolated browser orchestration; no AI calls or private runtime data."""
import shutil
import subprocess
from pathlib import Path

import pytest

from test_native_account_history_qa import chromium


def test_macro_research_batch_and_auto_application():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js required for frontend behavior checks")
    result = subprocess.run(
        [node, "-e", NODE_CHECKS],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == 0, result.stdout + result.stderr


NODE_CHECKS = r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync('web/app.js','utf8');
const model=require(process.cwd()+'/web/scenario-model.js');
function fn(name){let start=code.indexOf('function '+name+'(');if(code.slice(start-6,start)==='async ')start-=6;let end=code.indexOf('\nfunction ',start+10);return code.slice(start,end);}
function setup(scope='all'){
 let uid=1,write=true,pending=[],saved=[],calls=[];
 const c={URLSearchParams,AbortController,JSON,window:{PortfolioScenarioModel:model},state:{language:'en',macroScenarioSettings:model.defaultSettings()},macroResearch:{scope,pending:false},canWrite:()=>write,currentUser:()=>({id:uid}),optionLabel:x=>x,renderMacroResearch(){},macroResearchLabel:x=>x,renderMacroScenario(){c.state.macroScenarioSettings=model.normalizeSettings(c.state.macroScenarioSettings)},saveMacroScenarioSettings(){saved.push(JSON.parse(JSON.stringify(c.state.macroScenarioSettings)))},$:()=>({focus(){}}),api(url){calls.push(new URL('https://test'+url).searchParams.get('scope'));return new Promise((resolve,reject)=>pending.push({resolve,reject}));}};
 c.document={activeElement:null};vm.createContext(c);vm.runInContext(code.slice(code.indexOf('const macroOutcomeLabels ='),code.indexOf('function macroResearchLabel'))+'\n'+fn('macroResearchScopeIsEditing')+'\n'+fn('runMacroProbabilityResearch')+'\n'+fn('applyMacroProbabilityResearch'),c);
 const estimate=(scope)=>({scope,status:'estimated',probabilities:scope==='fed'?{increase:.2,decrease:.3,unchanged:.5}:{[scope]:.4},calculated_on:'2026-11-27',observed_on:'2026-11-26',horizon:'2099-12-31'});
 return {c,pending,saved,calls,estimate,setUser:x=>uid=x,setWrite:x=>write=x};
}
const tick=()=>new Promise(r=>setImmediate(r));
(async()=>{
 let t=setup('fed'),p=t.c.runMacroProbabilityResearch();assert.deepEqual(t.calls,['fed']);t.pending.shift().resolve(t.estimate('fed'));await p;assert.equal(t.c.state.macroScenarioSettings.priors.increase,.2);assert.equal(t.saved[0].research.fed.observed_on,'2026-11-26');console.log('PASS single auto apply + persisted metadata');
 t=setup();p=t.c.runMacroProbabilityResearch();assert.equal(t.calls.length,1);t.pending.shift().reject(Error('fail'));await tick();assert.deepEqual(t.calls,['fed','local']);t.pending.shift().resolve(t.estimate('local'));await tick();assert.equal(t.c.state.macroScenarioSettings.localTrigger,.4);while(t.c.macroResearch.pending){t.pending.shift().resolve({status:'insufficient_evidence',reason:'no_matching_probability'});await tick();}await p;
 assert.equal(t.c.macroResearch.outcomes.fed,'failed');assert.equal(t.c.macroResearch.outcomes.local,'applied');const before=t.calls.length;
 p=t.c.runMacroProbabilityResearch(true);assert.deepEqual(t.calls.slice(before),['fed']);t.pending.shift().resolve(t.estimate('fed'));await p;
 assert.equal(t.c.macroResearch.outcomes.fed,'applied');assert.equal(t.c.macroResearch.outcomes.local,'applied');
 assert.equal(t.c.macroResearch.outcomes.china_trade,'no_matching_probability');console.log('PASS sequential batch + partial failure');
 t=setup('local');p=t.c.runMacroProbabilityResearch();t.setUser(2);t.pending.shift().resolve(t.estimate('local'));await p;assert.equal(t.saved.length,0);console.log('PASS changed-session guard');
 t=setup();p=t.c.runMacroProbabilityResearch();t.pending.shift().resolve(t.estimate('fed'));await tick();t.c.state.macroScenarioSettings.localTrigger=.9;t.c.renderMacroScenario();t.pending.shift().resolve(t.estimate('local'));await tick();assert.equal(t.c.state.macroScenarioSettings.localTrigger,.9,'manual local edit after first batch result must survive');while(t.c.macroResearch.pending){t.pending.shift().resolve({status:'unsupported'});await tick();}await p;console.log('PASS edits after batch render');
 t=setup('local');p=t.c.runMacroProbabilityResearch();t.setWrite(false);t.pending.shift().resolve(t.estimate('local'));await p;assert.equal(t.saved.length,0);
 t=setup('local');p=t.c.runMacroProbabilityResearch();t.c.document.activeElement={id:'macroLocalTrigger'};t.pending.shift().resolve(t.estimate('local'));await p;assert.equal(t.saved.length,0);console.log('PASS active draft and permission guards');
 t=setup('local');p=t.c.runMacroProbabilityResearch();let e=t.estimate('local');e.horizon='2000-01-01';t.pending.shift().resolve(e);await p;assert.equal(t.saved.length,0);console.log('PASS expired estimate');

 t=setup('china_downturn');
 const published=t.estimate('china_downturn');published.method='published_probability';
 const settings=t.c.state.macroScenarioSettings;
 settings.triggerPriors.china_downturn=.4;settings.research.china_downturn=published;
 p=t.c.runMacroProbabilityResearch();
 const assumption={...t.estimate('china_downturn'),method:'ai_assumption',probabilities:{china_downturn:.3},range:{low:.1,high:.6},approval_id:'fixture'};
 t.pending.shift().resolve(assumption);await p;
 assert.equal(t.c.macroResearch.outcomes.china_downturn,'kept');assert.equal(settings.triggerPriors.china_downturn,.4);
 settings.triggerPriors.taiwan_conflict=.22;model.setAssumptionCase(settings,'high');
 assert.equal(settings.triggerPriors.china_downturn,.4);assert.equal(settings.triggerPriors.taiwan_conflict,.22);
 console.log('PASS current published and manual priors survive AI assumptions and scale changes');
 const tooltip=vm.runInNewContext('('+fn('macroProbabilityTooltip')+')',{optionLabel:x=>x,formatDate:d=>d.split('-').reverse().join('/')});assert.match(tooltip(t.estimate('local')),/27\/11\/2026/);assert.match(tooltip(t.estimate('local')),/26\/11\/2026/);assert.equal(tooltip(null),'');console.log('PASS date tooltip');
 const first=model.TRIGGER_MODULES[0].id,second=model.TRIGGER_MODULES[1].id;
 const focused={dataset:{macroTriggerPrior:first},value:'79',title:''},other={dataset:{macroTriggerPrior:second},value:'',title:''};
 const library={contains:x=>x===focused,querySelectorAll:()=>[focused,other]};
 Object.defineProperty(library,'innerHTML',{set:()=>{throw Error('Focused draft DOM was rebuilt')}});
 const dom={state:{macroScenarioSettings:model.defaultSettings()},window:{PortfolioScenarioModel:model},document:{activeElement:focused},$:()=>library,macroProbabilityTooltip:()=> 'date'};
 dom.state.macroScenarioSettings.triggerPriors[second]=.42;
 vm.createContext(dom);vm.runInContext(fn('macroNumericInput')+'\n'+fn('renderMacroTriggerLibrary'),dom);dom.renderMacroTriggerLibrary();assert.equal(focused.value,'79');assert.equal(other.value,'42');assert.equal(other.title,'date');console.log('PASS focused library draft DOM retained');

})().catch(e=>{console.error(e.message);process.exitCode=1});

'''

@pytest.mark.parametrize(("language", "width"), [("he", 390), ("en", 1440)])
def test_ai_case_reprices_study_and_requires_separate_alarm_approval(tmp_path, language, width, chromium):
    from test_account_cash_update_qa import browser_wait, cash_browser_document

    fixture = cash_browser_document(tmp_path, language)
    script = tmp_path / "cash-app.js"
    script.write_text(script.read_text() + r"""
state.macroScenarioSettings = PortfolioScenarioModel.defaultSettings();
state.items = [];
state.alertData = {macro_monitor: {rule: null, runs: [], alarms: []}};
qa.estimate = {
  status:"estimated", scope:"china_downturn", method:"ai_assumption", approval_id:"synthetic-estimate-1",
  probabilities:{china_downturn:.30},range:{low:.10,high:.60},calculated_on:"2026-11-28",observed_on:"2026-11-24",
  horizon:"2099-12-31",rationale:"Fixture rationale",limitation:"Fixture uncertainty",
  anchor:{relation:"subset",probability:.0000027,definition:"Synthetic <untrusted-source> benchmark",observed_on:"2026-11-24"},
  evidence:[{url:"https://example.org/fixture",quote:"Fixture evidence"}]
};
qa.estimate2 = {...qa.estimate, approval_id:"synthetic-estimate-2"};
api=async(path,options={})=>{
  if(path.startsWith("/api/market-research/macro-probability"))return qa.estimate;
  if(path.endsWith("/macro-monitor") && options.method==="PUT"){
    const rule=JSON.parse(options.body);qa.posts.push(rule);return {rule,alarms:[],runs:[]};
  }
  return state.alertData;
};
$("macroScenarioModal").hidden=false;
renderMacroScenario();
renderMacroMonitor({hydrate:true});
qa.change=(id,value)=>{const el=$(id);el.value=value;el.dispatchEvent(new Event("change",{bubbles:true}));};
qa.change("macroResearchScope","china_downturn");
qa.pct=()=>Number(document.querySelector("[data-macro-trigger-prior=china_downturn]").value);
qa.readyToStudy=true;
""")
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 920, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": fixture.as_uri()})
    browser_wait(evaluate, "window.qa?.readyToStudy")
    if language == "he":
        assert evaluate("[...$('macroAiCase').options].map(o=>o.textContent)") == ["נמוכה", "בינונית", "גבוהה"]
    tooltip = evaluate("$('macroAiCaseHelp').getAttribute('data-tooltip')")
    assert ("בבינונית ב־10%" if language == "he" else "Medium uses 10%") in tooltip
    assert evaluate("$('macroAiCase').getAttribute('aria-describedby')") == "macroAiCaseHelp"
    evaluate("$('macroAiCaseHelp').focus()")
    assert evaluate("document.activeElement.id") == "macroAiCaseHelp"
    browser_wait(evaluate, "getComputedStyle($('macroAiCaseHelp'), '::after').opacity", "1")
    assert evaluate("""(() => {
      const anchor = $('macroAiCaseHelp').parentElement.getBoundingClientRect();
      const tooltip = getComputedStyle($('macroAiCaseHelp'), '::after');
      const width = ['width', 'paddingLeft', 'paddingRight', 'borderLeftWidth', 'borderRightWidth']
        .reduce((sum, key) => sum + parseFloat(tooltip[key]), 0);
      return document.documentElement.dir === 'rtl' ? anchor.right - width >= 0
        : anchor.left + width <= window.innerWidth;
    })()""")
    evaluate("$('runMacroProbabilityResearch').click()")
    browser_wait(evaluate, "qa.pct()", 30)
    assert evaluate("document.querySelector('[data-macro-trigger-prior=china_downturn]').title.includes('28/11/2026')")
    assert evaluate("$('macroApprovalOptions').textContent.includes('0.00027%')")
    assert evaluate("$('macroApprovalOptions').querySelector('untrusted-source') === null")
    assert evaluate("!$('macroApproveAll').checked")
    evaluate("qa.change('macroAiCase','low')")
    assert evaluate("qa.pct()") == 10
    evaluate("loadMacroScenarioSettings();renderMacroScenario()")
    assert evaluate("qa.pct()") == 10
    assert evaluate("PortfolioScenarioModel.calculateScenario('china_downturn',state.macroScenarioSettings).triggerProbability") == .10
    evaluate("$('macroMonitorPanel').open=true;$('macroApproveEstimates').open=true;$('macroApproveAll').click()")
    assert evaluate("$('macroApprove-china_downturn').checked")
    evaluate("$('saveMacroMonitor').click()")
    browser_wait(evaluate, "qa.posts.length", 1)
    approval = evaluate("qa.posts[0].approved_ai_estimates.china_downturn")
    assert approval["selected_case"] == "low" and approval["probabilities"]["china_downturn"] == .3
    assert evaluate("$('macroApprove-china_downturn').checked")
    evaluate("qa.change('macroAiCase','high')")
    assert evaluate("qa.pct()") == 60
    assert evaluate("!$('macroApprove-china_downturn').checked")
    evaluate("qa.change('macroAiCase','low');qa.estimate=qa.estimate2;$('runMacroProbabilityResearch').click()")
    browser_wait(evaluate, "state.macroScenarioSettings.research.china_downturn.approval_id", "synthetic-estimate-2")
    assert evaluate("!$('macroApprove-china_downturn').checked")
    evaluate("$('saveMacroMonitor').click()")
    browser_wait(evaluate, "qa.posts.length", 2)
    assert "approved_ai_estimates" not in evaluate("qa.posts[1]")
    evaluate("const input=document.querySelector('[data-macro-trigger-prior=china_downturn]');input.value='23';input.dispatchEvent(new Event('change',{bubbles:true}));$('runMacroProbabilityResearch').click()")
    browser_wait(evaluate, "macroResearch.outcomes.china_downturn", "kept")
    assert evaluate("qa.pct()") == 23
    if width < 500:
        assert evaluate("""(() => { const el=document.querySelector('[data-macro-trigger-prior=china_downturn]');
          el.closest('details').open=true;
          const row=el.closest('label'), label=row.firstElementChild.getBoundingClientRect(), field=el.parentElement.getBoundingClientRect();
          return label.right <= field.left + 1 || field.right <= label.left + 1;
        })()""")
    assert evaluate("qa.errors") == []
    assert evaluate("$('macroScenarioModal').querySelector('.modal-card').scrollWidth <= $('macroScenarioModal').querySelector('.modal-card').clientWidth + 1")
