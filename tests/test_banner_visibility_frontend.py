"""Selected market cards must not depend on completion of quote requests."""
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def run(body):
    source=(ROOT/'web/app.js').read_text()
    section=source[source.index('function loadSavedBannerItems()'):source.index('\nfunction alertMetric(')]
    script=r'''
const assert=require('node:assert/strict');
const state={bannerItems:[],configuredBannerItems:[],bannerResolvedItems:[],bannerFxRates:{},coreFxRates:{'EUR/ILS':4},fxRates:{},items:[],auth:{user:{id:'a'}}};
const nodes={};const $=id=>nodes[id] ||= {value:'',innerHTML:'',textContent:''};
const document={};const storage=new Map();
const localStorage={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,v)};
const scheduleClientStateSync=()=>{};const currentUser=()=>state.auth.user,canWrite=()=>true;
const t=s=>s,esc=s=>String(s??''),fmt=n=>String(n),pct=n=>n+'%',changeArrow=()=>'';
const bannerIconHtml=()=>'<i></i>',bannerValueSymbol=()=>'',bannerQuoteDate=s=>s,bannerQuoteIsStale=()=>false;
const renderPortfolio=()=>{};const updateFxRates=()=>{state.fxRates={...state.coreFxRates,...state.bannerFxRates};};
const prepareBannerInstrumentPicker=()=>{},loadBannerInstrumentCatalog=()=>{};
let nextItem;const bannerInstrumentDraft=()=>nextItem,resetBannerInstrumentPicker=()=>{};
const bannerInstrumentStatus=s=>{$('bannerFormStatus').textContent=s;};
const requests=[];let api=(path,options)=>new Promise((resolve,reject)=>requests.push({path,options,resolve,reject}));
const fx={type:'fx',symbol:'USD/ILS',label:'Dollar',value:3.5,time:'2026-11-20T12:00:00Z',currency:'ILS',status:{fx:'ok'}};
const index={type:'index',symbol:'TA35.TA',label:'TA-35'};
const tick=()=>new Promise(resolve=>setTimeout(resolve,0));
'''+section+'\nconst guard=setTimeout(()=>{console.error("Scenario did not finish");process.exit(1);},2000);(async()=>{'+body+'})().then(()=>clearTimeout(guard),e=>{clearTimeout(guard);console.error(e);process.exit(1);});'
    result=subprocess.run(['node'],input=script,text=True,capture_output=True,timeout=10)
    assert result.returncode==0,result.stderr


def test_add_paints_selected_index_while_quotes_are_pending_and_retains_fx():
    run('''
state.bannerItems=[{type:'fx',symbol:'USD/ILS',label:'Dollar'}];renderBanner([fx]);nextItem=index;
addBannerItem();
assert.ok($('bannerItems').innerHTML.includes('TA-35'),'saved index must appear before quote resolution');
assert.equal(state.bannerResolvedItems.find(row=>row.symbol==='TA35.TA').value,null);
assert.equal(state.bannerFxRates['USD/ILS'],3.5);assert.equal(state.fxRates['EUR/ILS'],4);
assert.equal(JSON.parse(storage.get('portfolioAnalyzer.bannerItems')).length,2);
requests[0].resolve({items:[fx]});requests[1].resolve({items:[{...index,value:2000,currency:'ILS',quote_unit:'index_points'}]});await tick();
assert.ok($('bannerItems').innerHTML.includes('2000'));
''')


def test_saved_selection_is_rendered_before_initial_response_and_defaults_are_not_requested():
    run('''
localStorage.setItem('portfolioAnalyzer.bannerItems',JSON.stringify([fx,index]));
const loading=loadBanner();
assert.ok($('bannerItems').innerHTML.includes('TA-35'),'saved selection must be visible while loading');
assert.equal(requests[0].path,'/api/banner/resolve');
requests[0].resolve({items:[fx]});requests[1].resolve({items:[]});await loading;
assert.ok($('bannerItems').innerHTML.includes('TA-35'),'a missing quote row must not remove a chosen market');
''')


def test_failed_quote_request_keeps_selected_cards_and_marks_last_quote_as_saved():
    run('''
state.bannerItems=[fx,index];renderBanner([fx,{...index,value:1500,time:'2026-11-19T10:00:00Z',status:{market:'ok'}}]);
const loading=resolveBannerItems();requests.forEach(r=>r.reject(new Error('offline')));
await assert.rejects(loading,/offline/);
assert.equal(state.bannerResolvedItems.length,2);
const old=state.bannerResolvedItems.find(row=>row.symbol===index.symbol);
assert.equal(old.value,1500);assert.equal(old.time,'2026-11-19T10:00:00Z');assert.equal(old.banner_quote_state,'saved');
assert.ok($('bannerItems').innerHTML.includes('1500'));assert.ok($('bannerItems').innerHTML.includes('Saved quote; current data unavailable'));
assert.equal(state.bannerFxRates['USD/ILS'],3.5);
''')


def test_delayed_configured_default_response_cannot_overwrite_a_new_saved_selection():
    run('''
const initial=loadBanner();assert.equal(requests[0].path,'/api/banner?resolve=false');
nextItem=index;addBannerItem();
requests[0].resolve({configured:[fx],items:[fx]});await initial;
assert.deepEqual(state.bannerItems,[index]);assert.ok($('bannerItems').innerHTML.includes('TA-35'));
requests[1].resolve({items:[{...index,value:2000}]});await tick();
assert.equal(state.bannerResolvedItems.length,1);assert.equal(state.bannerResolvedItems[0].symbol,index.symbol);
''')


def test_remove_is_immediate_and_old_quote_response_cannot_restore_the_card_or_rate():
    run('''
state.bannerItems=[fx,index];renderBanner([fx,{...index,value:2000}]);
const old=resolveBannerItems();state.bannerItems=[index];saveBannerItems();const newer=resolveBannerItems();
assert.ok(!$('bannerItems').innerHTML.includes('Dollar'));
assert.equal(state.bannerFxRates['USD/ILS'],undefined);assert.equal(state.fxRates['EUR/ILS'],4);
requests[2].resolve({items:[{...index,value:2001}]});await newer;
requests[0].resolve({items:[fx,{...index,value:9999}]});assert.equal(await old,false);
assert.equal(state.bannerResolvedItems.length,1);assert.equal(state.bannerResolvedItems[0].value,2001);
''')


def test_account_switch_discards_initial_configuration_response():
    run('''
const loading=loadBanner();state.auth.user={id:'b'};
requests[0].resolve({configured:[fx],items:[fx]});assert.equal(await loading,false);
assert.deepEqual(state.bannerItems,[]);assert.deepEqual(state.bannerResolvedItems,[]);
''')


def test_saved_settings_cannot_supply_prices_or_override_fresh_observation_dates():
    run('''
const settings={...fx,value:99,time:'2001-01-01T00:00:00Z',changes_percentage:999};
localStorage.setItem('portfolioAnalyzer.bannerItems',JSON.stringify([settings]));
const loading=loadBanner();
assert.equal(state.bannerResolvedItems[0].value,null);assert.equal(state.bannerResolvedItems[0].time,null);
assert.equal(state.bannerResolvedItems[0].currency,undefined);assert.equal(state.bannerFxRates['USD/ILS'],undefined);
requests[0].resolve({items:[{...fx,value:3.75,time:'2026-11-20T13:00:00Z'}]});await loading;
assert.equal(state.bannerResolvedItems[0].value,3.75);assert.equal(state.bannerResolvedItems[0].time,'2026-11-20T13:00:00Z');
''')


def test_an_invalid_fx_reply_retains_last_selected_valid_rate_without_changing_core():
    run('''
state.bannerItems=[fx,index];renderBanner([fx,{...index,value:0}]);
const loading=resolveBannerItems();requests[0].resolve({items:[{...fx,value:0,time:null}]});requests[1].resolve({items:[{...index,value:0}]});await loading;
assert.equal(state.bannerFxRates['USD/ILS'],3.5);assert.equal(state.fxRates['EUR/ILS'],4);
assert.equal(state.bannerResolvedItems.find(row=>row.symbol===index.symbol).value,0);
assert.equal(state.bannerResolvedItems.find(row=>row.symbol===fx.symbol).banner_quote_state,'saved');
''')


def test_legacy_configured_currency_without_type_uses_backend_fx_identity():
    run('''
const loading=loadBanner();
requests[0].resolve({configured:[{label:'Legacy dollar',symbol:' USD/ILS '}],items:[]});await tick();requests[1].resolve({items:[fx]});await loading;
assert.equal(state.bannerResolvedItems[0].type,'fx');assert.equal(state.bannerResolvedItems[0].symbol,'USD/ILS');
assert.equal(state.bannerResolvedItems[0].value,3.5);assert.equal(state.bannerFxRates['USD/ILS'],3.5);
assert.ok($('bannerList').innerHTML.includes('fx ·'));assert.ok(!$('bannerList').innerHTML.includes('quote ·'));
''')
