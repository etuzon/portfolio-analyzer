"""Behavioral checks for benchmark forms, async state, locale and permissions."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def run_ui(body):
    app = (ROOT / "web/app.js").read_text()
    path_helper = app[app.index("function historyLinePath("):app.index("function aggregateTrendAccounts(")]
    script = r'''
const assert=require('node:assert/strict');
const window={};
''' + (ROOT / "web/i18n.js").read_text() + r'''
const state={language:'en'};
let writer=true;
const canWrite=()=>writer;
const t=s=>window.PortfolioI18n.translate(s,state.language);
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
const decode=s=>String(s??'').replaceAll('&quot;','"').replaceAll('&lt;','<').replaceAll('&gt;','>').replaceAll('&#39;',"'").replaceAll('&amp;','&');
const fmt=(v,n=2)=>Number(v).toFixed(n);
const money=(v,c,n=2)=>`${c} ${Number(v).toFixed(n)}`;
const accountLabel=row=>row.account_id || row.id;
const parseDateInput=value=>{const s=String(value||'');const p=s.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);const iso=p?`${p[3]}-${p[2]}-${p[1]}`:s;if(!/^\d{4}-\d{2}-\d{2}$/.test(iso))return '';const d=new Date(iso+'T00:00:00Z');return Number.isNaN(+d)||d.toISOString().slice(0,10)!==iso?'':iso;};
const formatDate=value=>{const iso=parseDateInput(value);return iso?iso.split('-').reverse().join('/'):value||'';};
const nodes={};
const target={_html:'',get innerHTML(){return this._html},set innerHTML(html){
 this._html=html;for(const id of Object.keys(nodes))if(id!=='benchmarkContent')delete nodes[id];
 for(const match of html.matchAll(/<(input|select|textarea|details|p|button|span)\b([^>]*\bid="([^"]+)"[^>]*)>/g)){
  const [,tag,attrs,id]=match;const content=['select','textarea'].includes(tag)?html.slice(match.index+match[0].length).split('</'+tag+'>')[0]:'';let value=decode((attrs.match(/\bvalue="([^"]*)"/)||[])[1]||'');
  if(tag==='textarea')value=decode(content);
  if(tag==='select'){const options=[...content.matchAll(/<option\b([^>]*)>(.*?)<\/option>/g)];const selected=options.find(row=>/\bselected\b/.test(row[1]))||options[0];value=decode((selected?.[1].match(/\bvalue="([^"]*)"/)||[])[1]||'');}
  nodes[id]={value,checked:/\bchecked\b/.test(attrs),disabled:/\bdisabled\b/.test(attrs),readOnly:/\breadonly\b/.test(attrs),open:/\bopen\b/.test(attrs),textContent:content,innerHTML:content};
 }
}};
nodes.benchmarkContent=target;
const $=id=>nodes[id];
const listeners={};
const document={addEventListener(type,fn){(listeners[type] ||= []).push(fn);}};
const pending=[];
const api=(path,options={})=>new Promise((resolve,reject)=>pending.push({path,options,resolve,reject}));
const data={accounts:[{id:'a',type:'Investment',account_id:'One'},{id:'b',type:'Investment',account_id:'Two'}],catalog:[{id:'sp500',name:'S&P 500',currency:'USD'},{id:'ta25',name:'TA-25',valid_to:'2017-02-08'}],dataset:{currency:'USD',source:'statement <safe>',flows_complete:true,valuations:[{date:'2025-01-01',value:1000},{date:'2026-01-01',value:1210}],cash_flows:[]},index_dataset:{name:'S&P 500',currency:'USD',basis:'price',source:'official <safe>',levels:[{date:'2025-01-01',level:100},{date:'2026-01-01',level:110}]},suggested_valuations:[{date:'2025-01-01',value:999}],result:{currency:'USD',date_from:'2025-01-01',date_to:'2026-01-01',portfolio:{xirr:{value:21,status:'ok'},twrr:{value:21,status:'ok'},opening_value:1000,closing_value:1210,net_flows:0,gain:210},benchmark:{xirr:{value:10,status:'ok'},twrr:{value:10,status:'ok'},ending_value:1100,level_dates:[{date:'2025-01-01',level_date:'2024-12-31',level:100}]},chart:[{date:'2025-01-01',portfolio_growth:100,benchmark_growth:100},{date:'2026-01-01',portfolio_growth:121,benchmark_growth:110}]}};
function seed(scope=''){benchmarkView.data=data;benchmarkView.filters={account_id:scope,benchmark_id:'sp500',date_from:'2025-01-01',date_to:'2026-01-01'};benchmarkInitDrafts(data);renderBenchmarkComparison();}
''' + path_helper + (ROOT / "web/portfolio-charts.js").read_text() + (ROOT / "web/benchmark-ui.js").read_text() + "\n" + body
    result = subprocess.run(["node"], input=script, text=True, cwd=ROOT, capture_output=True)
    assert result.returncode == 0, result.stderr


def test_csv_dates_signs_invalid_duplicates_and_input_filters():
    run_ui(r'''
assert.deepEqual(benchmarkReadCsv('date,value\n01/01/2025,1000\n2026-01-01,1210','value'),data.dataset.valuations);
assert.deepEqual(benchmarkReadCsv('date,amount\n02/01/2025,100\n03/01/2025,-50','amount'),[{date:'2025-01-02',amount:100},{date:'2025-01-03',amount:-50}]);
for(const text of ['date,value\n31/02/2025,1','date,value\n01/01/2025,NaN','date,value\n01/01/2025,','date,value\n01/01/2025,100\n01/01/2025,200'])assert.throws(()=>benchmarkReadCsv(text,'value'));
seed();nodes.benchmarkFrom.value='01/01/2026';nodes.benchmarkTo.value='01/01/2025';assert.equal(benchmarkReadFilters(),null);
assert.ok(nodes.benchmarkStatus.textContent.includes('From before To'));
nodes.benchmarkFrom.value='01/01/2025';nodes.benchmarkTo.value='01/01/2026';assert.deepEqual(benchmarkReadFilters(),{date_from:'2025-01-01',date_to:'2026-01-01'});
''')


def test_render_both_languages_dates_escaped_evidence_and_statuses():
    run_ui(r'''
seed();
for(const language of ['en','he','en']){
 state.language=language;renderBenchmarkComparison();const html=target.innerHTML;
 assert.ok(html.includes('21.00%'));assert.ok(html.includes('10.00%'));assert.ok(html.includes('01/01/2025'));
 assert.ok(html.includes('official &lt;safe&gt;'));assert.ok(!html.includes('official <safe>'));
 assert.ok(html.includes('statement &lt;safe&gt;'));assert.ok(html.includes('31/12/2024'));
 assert.ok(html.includes('role="img"'));assert.ok(html.includes('scope="col"'));
 assert.ok(!html.includes('NaN'));assert.ok(!html.includes('undefined'));
 if(language==='he'){assert.ok(html.includes('תשואה מצטברת'));assert.ok(!html.includes('Portfolio XIRR'));assert.ok(!html.includes('Save portfolio inputs'));}
 else{assert.ok(html.includes('Portfolio XIRR'));assert.ok(!/[א-ת]/.test(html));}
 for(const status of ['incomplete_cash_flows','missing_boundary_valuation','missing_flow_valuation','nonpositive_base','negative_pre_flow_value','numeric_overflow','insufficient_dates','invalid_cash_flow_signs','ambiguous_cash_flows','no_convergence','invalid_cash_flows','currency_mismatch','index_outside_lifetime','missing_index','missing_index_level','benchmark_overdrawn']){
  const reason=benchmarkReason(status);assert.ok(reason);assert.ok(!reason.includes(status));
  if(language==='he')assert.ok(/[א-ת]/.test(reason));else assert.ok(!/[א-ת]/.test(reason));
 }
 assert.notEqual(benchmarkReason('missing_index'),benchmarkReason('missing_index_level'));
}
''')


def test_drafts_are_scoped_and_retained_on_save_failure_and_reload():
    run_ui(r'''
(async()=>{
 seed('a');nodes.benchmarkSource.value='unsaved account A';benchmarkCapture();
 benchmarkView.filters.account_id='b';benchmarkView.data={...data,dataset:{...data.dataset,source:'account B'}};benchmarkInitDrafts(benchmarkView.data);renderBenchmarkComparison();
 assert.equal(nodes.benchmarkSource.value,'account B');assert.equal(benchmarkView.drafts.a.source,'unsaved account A');
 nodes.benchmarkSource.value='unsaved account B';benchmarkCapture();benchmarkView.filters.account_id='a';renderBenchmarkComparison();assert.equal(nodes.benchmarkSource.value,'unsaved account A');
 const saving=benchmarkSave('portfolio');assert.equal(benchmarkView.busy,true);assert.equal(nodes.benchmarkAccount.disabled,true);
 const saved=JSON.parse(pending[0].options.body);assert.equal(saved.account_id,'a');assert.equal(saved.source,'unsaved account A');
 pending[0].reject(new Error('provider secret'));await saving;
 assert.equal(benchmarkView.busy,false);assert.equal(nodes.benchmarkSource.value,'unsaved account A');assert.ok(!target.innerHTML.includes('provider secret'));
 const reload=benchmarkReloadSaved();pending[1].reject(new Error('offline'));await reload;assert.equal(nodes.benchmarkSource.value,'unsaved account A');
 const retry=benchmarkReloadSaved();pending[2].resolve(data);await retry;assert.equal(nodes.benchmarkSource.value,'statement <safe>');assert.equal(benchmarkView.drafts.b.source,'unsaved account B');
})();
''')


def test_requests_race_logout_and_viewer_permissions():
    run_ui(r'''
(async()=>{
 seed();const first=loadBenchmarkComparison();const second=loadBenchmarkComparison();pending[1].resolve(data);await second;
 pending[0].resolve({...data,dataset:{...data.dataset,source:'old response'}});await first;assert.equal(benchmarkView.data.dataset.source,'statement <safe>');
 const stale=loadBenchmarkComparison();resetBenchmarkComparison();pending[2].resolve(data);await stale;assert.equal(benchmarkView.data,null);assert.deepEqual(benchmarkView.drafts,{});
 seed();writer=false;renderBenchmarkComparison();assert.equal(nodes.benchmarkSource.readOnly,true);assert.equal(nodes.benchmarkComplete.disabled,true);
 assert.ok(!target.innerHTML.includes('id="benchmarkRefresh"'));assert.ok(!target.innerHTML.includes('type="submit"'));await benchmarkSave('portfolio');assert.equal(pending.length,3);
})();
''')


def test_save_success_failed_recalculation_and_machine_errors():
    run_ui(r'''
(async()=>{
 seed();const save=benchmarkSave('index');pending[0].resolve({index_dataset:data.index_dataset});await new Promise(r=>setImmediate(r));
 assert.equal(pending[1].path.startsWith('/api/portfolio/benchmark?'),true);pending[1].reject(new Error('offline'));await save;
 assert.ok(benchmarkView.message.startsWith('Saved, but'));assert.equal(nodes.benchmarkIndexSource.value,'official <safe>');
 for(const language of ['en','he']){state.language=language;const reason=benchmarkText(benchmarkFailure({message:'benchmark_provider_not_configured'},'failure'));assert.ok(reason!== 'failure');if(language==='he')assert.ok(/[א-ת]/.test(reason));}
})();
''')


def test_cash_flow_same_day_entries_and_date_edits_survive_language_change():
    run_ui(r'''
assert.deepEqual(benchmarkReadCsv('date,amount\n01/06/2025,100\n01/06/2025,-25','amount'),[{date:'2025-06-01',amount:100},{date:'2025-06-01',amount:-25}]);
seed();nodes.benchmarkFrom.value='01/03/2025';nodes.benchmarkFrom.id='benchmarkFrom';nodes.benchmarkFrom.closest=()=>target;
for(const listener of listeners.input)listener({target:nodes.benchmarkFrom});
state.language='he';renderBenchmarkComparison();assert.equal(nodes.benchmarkFrom.value,'01/03/2025');assert.equal(benchmarkView.filters.date_from,'2025-03-01');
''')


def test_initial_portfolio_save_selects_saved_boundaries_unless_period_edited():
    run_ui(r'''
(async()=>{
 seed();delete benchmarkView.filters.date_from;delete benchmarkView.filters.date_to;nodes.benchmarkValues.value='date,value\n01/01/2024,1000\n31/12/2024,1100';benchmarkCapture();
 const save=benchmarkSave('portfolio');pending[0].resolve({});await new Promise(r=>setImmediate(r));
 assert.ok(!pending[1].path.includes('date_from='));assert.ok(!pending[1].path.includes('date_to='));
 pending[1].resolve({...data,date_from:'2024-01-01',date_to:'2024-12-31'});await save;
 assert.equal(nodes.benchmarkFrom.value,'01/01/2024');assert.equal(nodes.benchmarkTo.value,'31/12/2024');
 benchmarkView.filters.date_from='2025-01-01';benchmarkView.filters.date_to='2026-01-01';renderBenchmarkComparison();
 const again=benchmarkSave('portfolio');pending[2].resolve({});await new Promise(r=>setImmediate(r));assert.ok(pending[3].path.includes('date_from=2025-01-01'));pending[3].resolve(data);await again;
})();
''')


def test_investment_account_selector_rejects_other_and_untyped_accounts():
    run_ui(r'''
const outside=[{id:'esop-only',type:'ESOP',account_id:'Outside employee account'},{id:'bank-only',type:'Bank',account_id:'Outside bank account'},{id:'pension-only',type:'Long-Term Savings',account_id:'Outside pension account'},{id:'unknown-only',account_id:'Outside untyped account'}];
data.accounts.push(...outside);seed();renderBenchmarkComparison();
const html=target.innerHTML;for(const row of outside)assert.ok(!html.includes(row.account_id));
assert.ok(html.includes('All investment accounts'));
''')


def test_removed_account_recovers_to_investment_aggregate_without_old_draft():
    run_ui(r'''
(async()=>{seed('a');nodes.benchmarkSource.value='PRIVATE removed account draft';benchmarkCapture();const old=loadBenchmarkComparison();pending[0].reject(new Error('benchmark_unknown_account'));await new Promise(resolve=>setImmediate(resolve));assert.equal(benchmarkView.filters.account_id,'');assert.equal(benchmarkView.data,null);assert.ok(!target.innerHTML.includes('PRIVATE removed account draft'));assert.ok(!pending[1].path.includes('account_id=a'));pending[1].resolve({...data,accounts:data.accounts.filter(row=>row.id==='b'),dataset:{...data.dataset,source:'Investment aggregate evidence'}});await old;assert.equal(nodes.benchmarkSource.value,'Investment aggregate evidence');assert.ok(!benchmarkView.drafts.a);})();
''')


def test_index_name_combobox_switches_identity_without_overwriting_other_draft():
    run_ui(r'''
(async()=>{
seed();assert.ok(target.innerHTML.includes('list="benchmarkIndexNames"'));
assert.ok(target.innerHTML.includes('<option value="TA-25">'));
nodes.benchmarkIndexName.value='My custom saved label';nodes.benchmarkIndexSource.value='Unsaved sourced report';
nodes.benchmarkLevels.value='date,level\n01/01/2025,123';benchmarkCapture();
nodes.benchmarkIndexName.value='TA-25';nodes.benchmarkIndexName.id='benchmarkIndexName';nodes.benchmarkIndexName.matches=()=>false;
for(const listener of listeners.change)listener({target:nodes.benchmarkIndexName});
assert.equal(benchmarkView.filters.benchmark_id,'ta25');
assert.equal(benchmarkView.indexDrafts.sp500.name,'My custom saved label');
assert.equal(benchmarkView.indexDrafts.sp500.source,'Unsaved sourced report');
assert.equal(benchmarkView.indexDrafts.sp500.levels,'date,level\n01/01/2025,123');
assert.ok(pending[0].path.includes('benchmark_id=ta25'));
pending[0].resolve({...data,index_dataset:{name:'TA-25',currency:'ILS',basis:'price',source:'Legacy report',levels:[]}});
await new Promise(r=>setImmediate(r));assert.equal(nodes.benchmarkIndexName.value,'TA-25');
assert.equal(nodes.benchmarkIndexSource.value,'Legacy report');
benchmarkView.filters.benchmark_id='sp500';renderBenchmarkComparison();
assert.equal(nodes.benchmarkIndexName.value,'My custom saved label');
assert.equal(nodes.benchmarkIndexSource.value,'Unsaved sourced report');
})();
''')


def test_copy_history_draft_survives_render_and_switch_without_saving():
    run_ui(r'''
data.suggested_currency='USD';
seed('a');
const click = () => listeners.click.forEach(fn=>fn({target:{closest:id=>id==='#benchmarkUseSuggestions'}}));
nodes.benchmarkInputs.open=true;
nodes.benchmarkFlows.value='date,amount\n03/03/2025,15';
assert.equal(nodes.benchmarkComplete.checked,true);
state.language='he';click();
assert.ok(nodes.benchmarkCopyStatus.textContent.includes('הצעות השווי הועתקו'));
assert.equal(nodes.benchmarkComplete.checked,false);
assert.equal(nodes.benchmarkInputs.open,true);
assert.equal(nodes.benchmarkSource.value,'יתרות חשבון שמורות');
assert.equal(nodes.benchmarkValues.value,'date,value\n01/01/2025,999');
assert.equal(nodes.benchmarkFlows.value,'date,amount\n03/03/2025,15');
benchmarkView.filters.account_id='b';benchmarkInitDrafts(data);renderBenchmarkComparison();
assert.ok(nodes.benchmarkValues.value.includes('1210'));
benchmarkView.filters.account_id='a';state.language='he';renderBenchmarkComparison();
assert.equal(nodes.benchmarkValues.value,'date,value\n01/01/2025,999');
assert.equal(nodes.benchmarkComplete.checked,false);
assert.equal(nodes.benchmarkCopyStatus.textContent,'');
nodes.benchmarkCurrency.value='ILS';nodes.benchmarkValues.value='date,value\n01/01/2025,500';
click();
assert.equal(nodes.benchmarkValues.value,'date,value\n01/01/2025,500');
assert.ok(nodes.benchmarkCopyStatus.textContent.includes('מטבע הטופס'));
assert.equal(pending.length,0);
''')


def test_automatic_dates_follow_account_and_explicit_dates_survive_async_response():
    run_ui(r'''
(async()=>{
 const request=loadBenchmarkComparison();pending[0].resolve(data);await request;
 assert.equal(nodes.benchmarkFrom.value,'01/01/2025');
 assert.equal(nodes.benchmarkTo.value,'01/01/2026');
 const choose = value => listeners.change.forEach(fn=>fn({target:{id:'benchmarkAccount',value}}));
 choose('a');assert.ok(!pending[1].path.includes('date_from'));
 pending[1].resolve({...data,date_from:'2025-07-31'});await new Promise(r=>setImmediate(r));
 assert.equal(nodes.benchmarkFrom.value,'31/07/2025');
 const edit=(id,value)=>listeners.input.forEach(fn=>fn({target:{id,value}}));
 edit('benchmarkFrom','01/02/2025');choose('b');
 assert.ok(pending[2].path.includes('date_from=2025-02-01'));assert.ok(!pending[2].path.includes('date_to='));
 edit('benchmarkTo','01/10/2025');
 pending[2].resolve(data);await new Promise(r=>setImmediate(r));
 assert.equal(nodes.benchmarkFrom.value,'01/02/2025');
 assert.equal(nodes.benchmarkTo.value,'01/10/2025');
 listeners.click.forEach(fn=>fn({target:{closest:id=>id==='#benchmarkAutoDates'}}));
 assert.ok(!pending[3].path.includes('date_from=')&&!pending[3].path.includes('date_to='));
 pending[3].resolve(data);await new Promise(r=>setImmediate(r));
 assert.equal(nodes.benchmarkFrom.value,'01/01/2025');
 assert.equal(nodes.benchmarkTo.value,'01/01/2026');
})();
''')


def test_estimated_returns_are_labeled_per_metric_and_do_not_replace_confirmed_zero():
    run_ui(r'''
seed();
for(const language of ['en','he']){
 state.language=language;
 const label=language==='he'?'של התיק (אומדן)':'(estimate)';
 Object.assign(data.result.portfolio,{
  xirr:{status:'ok',value:0},twrr:{status:'missing_flow_valuation',value:null},
  estimated_xirr:{status:'ok',value:79},estimated_twrr:{status:'ok',value:0}});
 renderBenchmarkComparison();
 const cards=target.innerHTML.split('<section class="benchmark-kpi">').slice(1).map(s=>s.split('</section>')[0]);
 assert.equal(cards.length,2);
 assert.ok(cards[0].includes('0.00%')&&!cards[0].includes(label)&&!cards[0].includes('79.00%'));
 assert.ok(cards[1].includes(label)&&cards[1].includes('0.00%'));
 assert.ok(!cards[1].includes(benchmarkReason('missing_flow_valuation')));
}
''')


def test_estimated_gain_keeps_zero_and_yields_to_confirmed_gain_in_both_languages():
    run_ui(r'''
seed();
for(const language of ['en','he']){
 state.language=language;
 const estimated=language==='he'?'רווח השקעה משוער':'Estimated investment gain';
 const confirmed=language==='he'?'רווח השקעה':'Investment gain';
 Object.assign(data.result.portfolio,{gain:null,estimated_gain:0});
 renderBenchmarkComparison();
 assert.ok(target.innerHTML.includes(estimated+'<b><bdi>USD 0.00</bdi>'));
 Object.assign(data.result.portfolio,{gain:0,estimated_gain:120});
 renderBenchmarkComparison();
 assert.ok(target.innerHTML.includes(confirmed+'<b><bdi>USD 0.00</bdi>'));
 assert.ok(!target.innerHTML.includes(estimated));
}
''')


def test_currency_readout_when_only_ledger_amount_is_available():
    run_ui(r'''
data.dataset=null;
Object.assign(data.result,{currency:null,portfolio:{
 opening_value:null,closing_value:null,net_flows:null,
 recorded_cash_flows:{amount:-3661.75,currency:'USD',status:'recorded'},
}});
seed();
for(const language of ['en','he']){
 state.language=language;renderBenchmarkComparison();
 const label=language==='he'?'מטבע':'Currency';
 assert.ok(target.innerHTML.includes(label+': <bdi>USD</bdi>'));
 assert.ok(target.innerHTML.includes('USD -3661.75'));
}
''')


def test_failure_on_new_dates_hides_old_comparison_until_valid_retry():
    run_ui(r"""
(async()=>{
 const first=loadBenchmarkComparison();pending[0].resolve(data);await first;
 assert.ok(target.innerHTML.includes("21.00%"));
 const date=nodes.benchmarkTo;date.id="benchmarkTo";date.value="01/08/2025";
 benchmarkCommitDate(date);
 assert.ok(pending[1].path.includes("date_to=2025-08-01"));
 pending[1].reject(new Error('network unavailable'));await new Promise(r=>setImmediate(r));
 assert.ok(!target.innerHTML.includes("21.00%") && !target.innerHTML.includes('benchmarkGrowthPlot'));
 assert.ok(target.innerHTML.includes('id="benchmarkRetry"'));
 assert.equal(nodes.benchmarkTo.value,"01/08/2025");
 listeners.click.forEach(fn=>fn({target:{closest:id=>id==='#benchmarkRetry'}}));
 assert.equal(pending[2].path,pending[1].path);
 pending[2].resolve({...data,date_to:'2025-08-01',result:{...data.result,date_to:'2025-08-01'}});
 await new Promise(r=>setImmediate(r));
 assert.ok(target.innerHTML.includes("21.00%"));
})();
""")


def test_benchmark_card_readings_and_changes_have_separate_meanings():
    run_ui(r'''
seed();
for(const language of ["en","he"]){
 state.language=language;
 const card=(value,prior,comparable=true)=>{
   const previous={date_to:"2025-12-30",xirr:{value:prior,estimated:true,comparable}};
   return benchmarkMetricCard("xirr",{value:null},{value:-1},{value},true,previous);
 };
 let html=card(-2,-5);
 assert.ok(html.includes("30/12/2025") && html.includes(language==="he"?"אומדן התשואה הקודמת":"Estimated previous return"));
 assert.ok(html.includes('data-return="down">-2.00%') && html.includes('data-return="down">-5.00%'));
 assert.ok(html.includes('class="benchmark-change" data-return="up"') && html.includes("+3.00"));
 assert.ok(html.includes(language==="he"?"ההפסד במונחים שנתיים הצטמצם":"Smaller annualized loss"));
 html=card(4.01,5.01);
 assert.ok(html.includes('data-return="up">4.01%') && html.includes('class="benchmark-change" data-return="down"'));
 assert.ok(html.includes(language==="he"?"נקודת אחוז":"percentage point ·"));
 html=card(-0.004,0.004);
 assert.ok(html.includes('data-return="flat">0.00%') && !html.includes("-0.00"));
 assert.ok(html.includes('class="benchmark-change" data-return="flat"'));
 assert.ok(html.includes(language==="he"?"ללא שינוי":"unchanged"));
 html=card(1.005,1.004);
 assert.ok(html.includes('1.01%') && html.includes('+0.01'));
 for(const partial of [card(null,5),card(5,null),card(5,3,false)]) {
   assert.ok(!partial.includes('class="benchmark-change"'));
   assert.ok(partial.includes("30/12/2025"));
 }
 assert.ok(card(5,3,false).includes(language==="he"?"מקורות הנתונים שונים":"data sources differ"));
}
''')
