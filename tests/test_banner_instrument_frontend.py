"""Category discovery, displayed units and asynchronous banner ownership."""
import json
from pathlib import Path
import subprocess

from app.banner_catalog import banner_catalog
from test_assistant_chat_frontend import _functions

ROOT=Path(__file__).resolve().parents[1]


def run(body):
    script=r'''
const assert=require('node:assert/strict');
const window={};const document={addEventListener(){}};
const state={language:'en',bannerItems:[],auth:{user:{id:'a'}}};
const nodes={};const $=id=>nodes[id] ||= {value:'',innerHTML:'',textContent:'',hidden:true,attributes:{},focus(){},setAttribute(k,v){this.attributes[k]=v;},removeAttribute(k){delete this.attributes[k];}};
const esc=s=>String(s??''),currentUser=()=>state.auth.user;
let api;
let published=[];const renderBanner=items=>{state.bannerResolvedItems=items;published.push(items);};const renderBannerSettings=()=>{};
''' + (ROOT/'web/i18n.js').read_text()+r'''
const t=s=>window.PortfolioI18n.translate(s,state.language);
const assistantText=(text,values={})=>Object.entries(values).reduce((s,[key,value])=>s.replaceAll('{'+key+'}',String(value)),t(text));
''' +(ROOT/'web/banner-instrument-ui.js').read_text()
    app_source=(ROOT/'web/app.js').read_text()
    script+=app_source[app_source.index('function bannerItemIdentity('):app_source.index('async function resolveBannerItems(')]
    script+=_functions('resolveBannerItems','bannerValueSymbol')
    script+='\nbannerInstrumentView.items='+json.dumps(banner_catalog()['items'],ensure_ascii=False)+';bannerInstrumentView.loaded=true;\n'
    script+='(async()=>{'+body+'})().catch(e=>{console.error(e);process.exit(1);});'
    result=subprocess.run(['node'],input=script,text=True,capture_output=True,timeout=10)
    assert result.returncode==0,result.stderr


def test_ta100_discovery_discloses_current_identity_and_filters_categories():
    run('''
const rows=bannerInstrumentView.items.filter(row=>row.type==='index' && bannerInstrumentMatches(row,'TLV100'));
assert.equal(rows.length,1);assert.equal(rows[0].symbol,'^TA125.TA');assert.ok(rows[0].label.includes('TA-100'));
assert.ok(!bannerInstrumentView.items.some(row=>row.symbol==='TA100.TA'));
$('bannerType').value='commodity';$('bannerSymbol').value='Nasdaq';renderBannerInstrumentOptions({open:true});
assert.ok(bannerInstrumentView.options.every(option=>option.custom),'other categories offer only an explicit custom-symbol choice');
$('bannerType').value='index';$('bannerSymbol').value='נאסדק';renderBannerInstrumentOptions({open:true});
assert.equal(bannerInstrumentView.options.length,2);
''')


def test_explicit_selection_is_required_and_custom_name_and_duplicates_are_respected():
    run('''
$('bannerType').value='index';$('bannerSymbol').value='TLV100';$('bannerLabel').value='My explicit label';
assert.equal(bannerInstrumentDraft(),null);
renderBannerInstrumentOptions({open:true});chooseBannerInstrument(0);
const draft=bannerInstrumentDraft();assert.equal(draft.label,'My explicit label');assert.equal(draft.symbol,'^TA125.TA');
state.bannerItems=[draft];assert.equal(bannerInstrumentDraft(),null);
assert.match($('bannerFormStatus').textContent,/already in the banner/);
''')


def test_dates_and_index_units_are_localized_without_currency_symbols():
    run('''
for(const language of ['en','he']) {
 state.language=language;
 assert.match(bannerQuoteDate('2026-11-20T12:30:00Z'),/20\\/11\\/2026/);
 assert.equal(bannerValueSymbol({type:'index',currency:'ILS'}),'');
 assert.equal(bannerInstrumentUnit({type:'index'}),language==='he'?'נקודות':'points');
}
assert.equal(bannerQuoteDate('invalid date'),'');
''')


def test_stale_primary_does_not_mislabel_a_fresh_fallback_quote():
    run('''
assert.ok(bannerQuoteIsStale({status:{primary:'stale (saved local history)'}}));
assert.equal(bannerQuoteIsStale({status:{primary:'stale (saved local history)',yahoo_finance:'ok'}}),false);
assert.equal(bannerQuoteIsStale({status:{yahoo_finance:'ok'}}),false);
''')


def test_late_quote_response_cannot_overwrite_newer_banner_settings():
    run('''
const requests=[];api=()=>new Promise(resolve=>requests.push(resolve));
state.bannerItems=[{type:'index',symbol:'^GSPC',label:'S&P 500'}];const older=resolveBannerItems();
state.bannerItems.push({type:'index',symbol:'TA35.TA',label:'TA-35'});const newer=resolveBannerItems();
assert.equal(published.length,2);assert.equal(published[0].length,1);assert.equal(published[1].length,2);
assert.ok(published[1].every(row=>row.value===null && row.banner_quote_state==='loading'));
requests[1]({items:[{type:'index',symbol:'^GSPC',value:2000}]});requests[2]({items:[{type:'index',symbol:'TA35.TA',value:1000}]});assert.equal(await newer,true);
requests[0]({items:[{type:'index',symbol:'^GSPC',value:9999}]});assert.equal(await older,false);
assert.equal(published.length,4);assert.equal(published.at(-1)[0].value,2000);assert.equal(published.at(-1).length,2);
''')


def test_quote_errors_from_old_settings_or_a_previous_user_are_not_published():
    run('''
let fail;api=()=>new Promise((resolve,reject)=>fail=reject);
state.bannerItems=[{type:'index',symbol:'^GSPC'}];const old=resolveBannerItems();state.auth.user={id:'b'};
assert.equal(published.length,1);assert.equal(published[0][0].banner_quote_state,'loading');
fail(new Error('previous user request'));assert.equal(await old,false);assert.equal(published.length,1,'an old user failure must not republish quotes or failure state');
''')
