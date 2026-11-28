"""Isolated browser orchestration; no AI calls or private runtime data."""
import shutil
import subprocess
from pathlib import Path

import pytest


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
 const tooltip=vm.runInNewContext('('+fn('macroProbabilityTooltip')+')',{optionLabel:x=>x,formatDate:d=>d.split('-').reverse().join('/')});assert.match(tooltip(t.estimate('local')),/27\/11\/2026/);assert.match(tooltip(t.estimate('local')),/26\/11\/2026/);assert.equal(tooltip(null),'');console.log('PASS date tooltip');
 const first=model.TRIGGER_MODULES[0].id,second=model.TRIGGER_MODULES[1].id;
 const focused={dataset:{macroTriggerPrior:first},value:'79',title:''},other={dataset:{macroTriggerPrior:second},value:'',title:''};
 const library={contains:x=>x===focused,querySelectorAll:()=>[focused,other]};
 Object.defineProperty(library,'innerHTML',{set:()=>{throw Error('Focused draft DOM was rebuilt')}});
 const dom={state:{macroScenarioSettings:model.defaultSettings()},window:{PortfolioScenarioModel:model},document:{activeElement:focused},$:()=>library,macroProbabilityTooltip:()=> 'date'};
 dom.state.macroScenarioSettings.triggerPriors[second]=.42;
 vm.createContext(dom);vm.runInContext(fn('renderMacroTriggerLibrary'),dom);dom.renderMacroTriggerLibrary();assert.equal(focused.value,'79');assert.equal(other.value,'42');assert.equal(other.title,'date');console.log('PASS focused library draft DOM retained');

})().catch(e=>{console.error(e.message);process.exitCode=1});

'''
