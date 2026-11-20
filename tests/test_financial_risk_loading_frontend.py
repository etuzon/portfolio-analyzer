"""Financial analysis errors preserve the distinction between loading and rendering."""
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def run(body):
    source=(ROOT/'web/financial-risk-ui.js').read_text()
    start=source.index('async function loadFinancialRisk(')
    end=start+re.search(r'^}',source[start:],re.M).end()
    script=r'''
const assert=require('node:assert/strict');
const nodes={};const $=id=>nodes[id] ||= {innerHTML:'old risk',textContent:'',replaceChildren(){this.innerHTML='';}};
let financialRiskView={version:0,context:null};
const state={baseCurrency:'USD'},t=s=>s,esc=s=>s;
const financialRiskSelection=()=>({threshold_pct:20,horizon_days:365,loss_definition:'drawdown'});
let api,renderFinancialRiskControls=()=>{},renderFinancialRiskResults=()=>{};
let loadFinancialRiskEvidence=async()=>{},loadFinancialFunding=async()=>{};
'''+source[start:end]+'\n(async()=>{\n'+body+'\n})().catch(e=>{console.error(e);process.exitCode=1;});'
    result=subprocess.run(['node'],input=script,text=True,capture_output=True)
    assert result.returncode==0,result.stderr


def test_reopening_does_not_leave_an_old_accounts_results_under_a_loading_error():
    run('''
api=async()=>{throw Object.assign(new Error('conflict'),{code:'risk_context_stale',status:409});};
await loadFinancialRisk();
assert.match($('financialRiskStatus').innerHTML,/Portfolio data changed/);
assert.equal($('financialRiskResults').innerHTML,'');
assert.equal($('financialRiskFunding').innerHTML,'');
assert.ok($('financialRiskStatus').innerHTML.includes('data-financial-retry'));
''')


def test_display_failure_does_not_tell_user_to_wait_for_the_dashboard():
    run('''
api=async()=>({items:[],accounts:[],transactions:[]});
renderFinancialRiskResults=()=>{throw new TypeError('render failed');};
await loadFinancialRisk();
assert.match($('financialRiskStatus').innerHTML,/data loaded.*could not be displayed/);
assert.ok(!$('financialRiskStatus').innerHTML.includes('Wait for the dashboard'));
''')


def test_network_failure_does_not_claim_saved_analysis_is_not_ready():
    run('''
api=async()=>{throw new TypeError('network unavailable');};
await loadFinancialRisk();
assert.match($('financialRiskStatus').innerHTML,/Check the connection/);
assert.ok(!$('financialRiskStatus').innerHTML.includes('not ready'));
''')


def test_retry_loads_and_renders_saved_context_without_dashboard_refresh():
    run('''
let attempts=0,rendered=0;
api=async()=>{if(!attempts++)throw Object.assign(new Error('preparing'),{code:'risk_context_not_ready'});return {items:[],accounts:[],transactions:[]};};
renderFinancialRiskResults=()=>rendered++;
await loadFinancialRisk();assert.match($('financialRiskStatus').innerHTML,/being prepared/);
await loadFinancialRisk();assert.equal(rendered,1);assert.equal($('financialRiskStatus').textContent,'');
assert.equal(financialRiskView.context.financial_selection.threshold_pct,20);
''')


def test_an_older_account_response_cannot_replace_the_current_view():
    run('''
let finish,rendered=0;api=()=>new Promise(resolve=>finish=resolve);
renderFinancialRiskResults=()=>rendered++;
const old=loadFinancialRisk();financialRiskView={version:0,context:null};
finish({items:[],accounts:[],transactions:[]});await old;
assert.equal(financialRiskView.context,null);assert.equal(rendered,0);
''')
