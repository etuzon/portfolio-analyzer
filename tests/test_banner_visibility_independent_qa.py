"""Independent saved-banner visibility acceptance in isolated Chromium.

Uses synthetic quotes only; never starts the app or reads private runtime data.
"""
import base64
import json

import pytest
from test_banner_combo_independent_qa import key, ready as combo_ready
from test_native_account_history_qa import chromium

SAVED = [
    {'type':'fx','symbol':'USD/ILS','label':'USD / ILS'},
    {'type':'fx','symbol':'EUR/ILS','label':'EUR / ILS'},
    {'type':'index','symbol':'TA35.TA','label':'TA-35'},
    {'type':'index','symbol':'^DJI','label':'Dow Jones'},
    {'type':'index','symbol':'^NDX','label':'Nasdaq 100'},
    {'type':'index','symbol':'^FTSE','label':'FTSE 100'},
    {'type':'index','symbol':'^GDAXI','label':'DAX'},
    {'type':'commodity','symbol':'GC=F','label':'Gold'},
]


def ready(tmp_path, chromium, language='en', width=1440):
    command, evaluate = combo_ready(tmp_path, chromium, language, width)
    evaluate('''
closeModal($('bannerModal'));scheduleClientStateSync=()=>{};
qa.requests=[];qa.settle=(i,items,fail=false)=>{const r=qa.requests[i];r.done=true;const requested=r.opts?.body?JSON.parse(r.opts.body).items:null;const matching=requested?items.filter(row=>requested.some(item=>bannerItemIdentity(item)===bannerItemIdentity(row))):items;fail?r.reject(Error('Synthetic provider unavailable')):r.resolve({items:matching,configured:items});};
api=(path,opts)=>new Promise((resolve,reject)=>qa.requests.push({path,opts,resolve,reject}));
state.bannerResolvedItems=[];state.bannerItems=[];state.configuredBannerItems=[];state.coreFxRates={'USD/ILS':3.5};state.bannerFxRates={};updateFxRates();
localStorage.setItem('portfolioAnalyzer.bannerItems',JSON.stringify('''+json.dumps(SAVED)+'''));
''')
    return command, evaluate


def symbols(evaluate):
    return evaluate("Array.from($('bannerItems').querySelectorAll('.ticker-meta bdi:first-child')).map(e=>e.textContent)")


def begin(evaluate):
    evaluate("qa.loading=loadBanner().then(()=>qa.done=true).catch(e=>qa.failure=String(e));undefined")


def requests(evaluate, path):
    return evaluate('qa.requests.map((r,i)=>({path:r.path,i,done:r.done})).filter(r=>r.path==='+json.dumps(path)+').filter(r=>!r.done).map(r=>r.i)')


def settle_all(evaluate, rows=(), fail=False):
    # Completion starts later worker slots; drain them without assuming one batch.
    for _ in range(8):
        waiting=requests(evaluate,'/api/banner/resolve')
        if not waiting:return
        for i in waiting:
            evaluate('qa.settle('+str(i)+','+json.dumps(rows)+','+json.dumps(fail)+')')
    assert not requests(evaluate,'/api/banner/resolve')


@pytest.mark.parametrize('language,width',[('en',1440),('he',1440),('en',390),('he',390)])
def test_saved_eight_visible_before_network_and_when_provider_fails(tmp_path,chromium,language,width):
    command,evaluate=ready(tmp_path,chromium,language,width)
    begin(evaluate)
    assert symbols(evaluate)==[r['symbol'] for r in SAVED]
    assert evaluate("Array.from($('bannerItems').querySelectorAll('.ticker-card strong')).every(e=>!/^0(?:[.,]0+)?$/.test(e.textContent.trim()))")
    # A late default response containing only FX must never shrink saved selection.
    for i in requests(evaluate,'/api/banner?resolve=false'):
        evaluate('qa.settle('+str(i)+','+json.dumps(SAVED[:2])+')')
    assert symbols(evaluate)==[r['symbol'] for r in SAVED]
    settle_all(evaluate,fail=True)
    assert symbols(evaluate)==[r['symbol'] for r in SAVED]
    text=evaluate("$('bannerItems').textContent")
    assert ('אינו זמין' in text) if language=='he' else ('unavailable' in text.lower())
    assert evaluate('qa.errors')==[]
    assert evaluate("$('bannerItems').querySelectorAll('[role=img][aria-label]').length")==8
    assert evaluate("!!$('bannerItems').querySelector('.commodity-gold svg .metal-face')")
    assert evaluate("$('bannerItems').querySelectorAll('.currency-icon').length")==2
    assert evaluate("$('bannerItems').querySelectorAll('.index-icon').length")==5
    assert evaluate('innerWidth')==width
    assert evaluate("$('bannerItems').getBoundingClientRect().left>=0&&$('bannerItems').getBoundingClientRect().right<=innerWidth+1&&document.documentElement.scrollWidth<=innerWidth+1")
    assert evaluate("Array.from($('bannerItems').querySelectorAll('.ticker-card')).every(e=>e.offsetWidth>0&&e.tabIndex===0)")
    shot=command('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
    (tmp_path/f'banner-saved-{language}-{width}.png').write_bytes(base64.b64decode(shot['data']))


def test_get_failure_does_not_hide_saved_selection(tmp_path,chromium):
    _,evaluate=ready(tmp_path,chromium)
    begin(evaluate)
    for i in requests(evaluate,'/api/banner?resolve=false'):
        evaluate(f'qa.settle({i},[],true)')
    settle_all(evaluate,fail=True)
    assert symbols(evaluate)==[r['symbol'] for r in SAVED]


def test_add_remove_is_immediate_and_old_responses_cannot_revert(tmp_path,chromium):
    command,evaluate=ready(tmp_path,chromium)
    begin(evaluate)
    evaluate("openModal('bannerModal');$('bannerType').value='quote';$('bannerType').dispatchEvent(new Event('change',{bubbles:true}));$('bannerSymbol').focus();$('bannerSymbol').value='QA.EXTRA';$('bannerSymbol').dispatchEvent(new Event('input',{bubbles:true}))")
    key(command,'ArrowDown');key(command,'Enter')
    evaluate("$('bannerLabel').value='Synthetic extra';$('addBannerItem').click()")
    assert symbols(evaluate)==[r['symbol'] for r in SAVED]+['QA.EXTRA']
    assert evaluate("JSON.parse(localStorage.getItem('portfolioAnalyzer.bannerItems')).length")==9
    evaluate("$('bannerList').querySelector('[data-remove-banner=\"2\"]').click()")
    expected=[r['symbol'] for r in SAVED if r['symbol']!='TA35.TA']+['QA.EXTRA']
    assert symbols(evaluate)==expected
    # Deliver every stale response after two edits. No deleted item may reappear.
    for i in range(evaluate('qa.requests.length')-1,-1,-1):
        evaluate('qa.settle('+str(i)+','+json.dumps(SAVED[:2])+')')
    assert symbols(evaluate)==expected
    assert [r['symbol'] for r in evaluate('loadSavedBannerItems()')]==expected
    assert evaluate('qa.errors')==[]


def test_partial_quotes_preserve_fx_evidence_until_pair_is_removed(tmp_path,chromium):
    _,evaluate=ready(tmp_path,chromium)
    evaluate('state.bannerItems='+json.dumps(SAVED)+';renderBanner('+json.dumps([{**SAVED[0],'value':3.75,'currency':'ILS','time':'2026-11-20T12:00:00Z'},{**SAVED[-1],'value':2710.5,'currency':'USD','time':'2026-11-20T12:00:00Z','instrument_type':'FUTURE','unit':'troy_ounce'}])+');qa.resolving=resolveBannerItems().catch(()=>{});undefined')
    assert symbols(evaluate)==[r['symbol'] for r in SAVED]
    assert evaluate("state.fxRates['USD/ILS']")==3.75
    i=evaluate("qa.requests.findIndex(r=>r.path==='/api/banner/resolve'&&JSON.parse(r.opts.body).items.some(i=>i.symbol==='TA35.TA'))")
    evaluate('qa.settle('+str(i)+','+json.dumps([{**SAVED[2],'value':3400,'currency':'ILS','time':'2026-11-20T12:00:00Z'}])+')')
    assert len(symbols(evaluate))==8
    assert evaluate("state.fxRates['USD/ILS']")==3.75
    evaluate("renderBannerSettings();$('bannerList').querySelector('[data-remove-banner=\"0\"]').click()")
    assert 'USD/ILS' not in symbols(evaluate)
    assert evaluate("state.fxRates['USD/ILS']")==3.5
    assert evaluate("state.bannerFxRates['USD/ILS']") is None


def test_late_default_get_cannot_replace_selection_added_during_load(tmp_path,chromium):
    _,evaluate=ready(tmp_path,chromium)
    evaluate("localStorage.removeItem('portfolioAnalyzer.bannerItems')")
    begin(evaluate)
    pending=requests(evaluate,'/api/banner?resolve=false')
    assert len(pending)==1
    evaluate('state.bannerItems='+json.dumps(SAVED)+';saveBannerItems();qa.newer=resolveBannerItems().catch(()=>{});undefined')
    evaluate('qa.settle('+str(pending[0])+','+json.dumps(SAVED[:2])+')')
    assert symbols(evaluate)==[r['symbol'] for r in SAVED]
    assert evaluate('state.bannerItems')==SAVED


def test_viewer_can_see_saved_cards_but_cannot_add_or_remove(tmp_path,chromium):
    _,evaluate=ready(tmp_path,chromium)
    evaluate("state.auth.user.role='Viewer';applyRolePermissions();")
    begin(evaluate)
    evaluate("openModal('bannerModal');applyRolePermissions($('bannerModal'));")
    assert symbols(evaluate)==[r['symbol'] for r in SAVED]
    assert evaluate("$('addBannerItem').disabled")
    assert evaluate("Array.from($('bannerList').querySelectorAll('[data-remove-banner]')).every(e=>e.disabled)")
    evaluate("$('bannerList').querySelector('[data-remove-banner]').click();$('addBannerItem').click();")
    assert evaluate('state.bannerItems')==SAVED


def test_legacy_fx_inference_trims_only_and_does_not_alias_identities(tmp_path,chromium):
    _,evaluate=ready(tmp_path,chromium)
    legacy=[{'symbol':' USD/ILS '},{'type':'index','symbol':'^NDX'},{'type':'quote','symbol':'^NDX'},{'type':'index','symbol':'TLV100'}]
    evaluate('state.bannerItems='+json.dumps(legacy)+';qa.resolve=resolveBannerItems().catch(()=>{});undefined')
    assert symbols(evaluate)==['USD/ILS','^NDX','^NDX','TLV100']
    rows=[{'type':'fx','symbol':'USD/ILS','value':3.7},
          {'type':'index','symbol':'^NDX','value':25000},
          {'type':'quote','symbol':'^NDX','value':42},
          {'type':'index','symbol':'^TA125.TA','value':9999}]
    settle_all(evaluate,rows)
    assert symbols(evaluate)==['USD/ILS','^NDX','^NDX','TLV100']
    assert evaluate('state.bannerResolvedItems.map(r=>r.value)')==[3.7,25000,42,None]
    assert evaluate("state.bannerFxRates['USD/ILS']")==3.7
    assert evaluate('state.bannerItems')==legacy
