"""Independent banner combobox acceptance in disposable synthetic Chromium.

No runtime configuration, portfolio state, or user browser sessions are used.
"""
import base64
import json
import re
import time
from pathlib import Path

import pytest
from app.banner_catalog import banner_catalog
from test_native_account_history_qa import chromium

ROOT = Path(__file__).resolve().parents[1]


def document(tmp_path, language):
    source = (ROOT / 'web/app.js').read_text().replace(
        'initializeApp().catch(reportBackgroundError).finally(revealInitializedApp);', '')
    setup = '''
window.qa={errors:[],calls:[],catalogFail:false};
window.addEventListener('error',e=>qa.errors.push(e.message));
window.addEventListener('unhandledrejection',e=>qa.errors.push(String(e.reason)));
api=async(path,opts)=>{qa.calls.push(path);if(path==='/api/banner/catalog'){if(qa.catalogFail)throw Error('Synthetic unavailable');return QA_CATALOG;}if(path==='/api/banner/resolve')return {items:JSON.parse(opts.body).items.map(i=>({...i,value:123.45,currency:'USD',time:'2026-11-20T12:00:00Z'}))};return {items:[]};};
appLog=()=>{};appWarn=()=>{};
state.auth.user={id:'qa-banner',username:'Synthetic QA',role:'Admin'};
state.language=QA_LANGUAGE;state.bannerItems=[];state.configuredBannerItems=[];
state.dashboard=defaultDashboard();state.baseCurrency='ILS';state.fxRates={};
document.documentElement.lang=state.language;document.documentElement.dir=state.language==='he'?'rtl':'ltr';
$('authOverlay').hidden=true;$('appShell').inert=false;$('appShell').removeAttribute('aria-hidden');revealInitializedApp();
window.PortfolioI18n.applyToDocument(state.language);
openModal('bannerModal');qa.ready=true;
'''.replace('QA_CATALOG', json.dumps(banner_catalog(), ensure_ascii=False)).replace('QA_LANGUAGE',json.dumps(language))
    (tmp_path/'app.js').write_text(source+'\n'+setup)
    page=(ROOT/'web/index.html').read_text()
    page=re.sub(r'<script src="https://[^\"]+"></script>', '', page)
    for relative in re.findall(r'(?:src|href)="/([^"?]+)(?:\?[^\"]*)?"',page):
        asset=ROOT/'web'/relative
        if not asset.exists():continue
        if relative=='app.js':asset=tmp_path/'app.js'
        elif relative.endswith('.css'):
            target=tmp_path/Path(relative).name
            target.write_text(re.sub(r'@import\s+url\([^)]*\)\s*;','',asset.read_text()));asset=target
        page=re.sub(r'(["\'])/'+re.escape(relative)+r'(?:\?[^"\']*)?(["\'])',lambda m:m[1]+asset.as_uri()+m[2],page)
    fixture=tmp_path/'banner-independent.html';fixture.write_text(page)
    return fixture


def ready(tmp_path,chromium,language='en',width=1440):
    command,evaluate=chromium
    command('Emulation.setDeviceMetricsOverride',{'width':width,'height':850,'deviceScaleFactor':1,'mobile':False})
    command('Page.navigate',{'url':document(tmp_path,language).as_uri()})
    deadline=time.monotonic()+10
    while not evaluate('window.qa?.ready || window.qa?.errors?.length') and time.monotonic()<deadline:time.sleep(.05)
    assert evaluate('qa.errors')==[]
    return command,evaluate


def key(command,key,code=None):
    for kind in ['keyDown','keyUp']:
        command('Input.dispatchKeyEvent',{'type':kind,'key':key,'code':code or key,'windowsVirtualKeyCode':{'ArrowDown':40,'ArrowUp':38,'Enter':13,'Escape':27,'Tab':9}.get(key,0)})


def query(evaluate,text):
    evaluate("$('bannerSymbol').focus();$('bannerSymbol').value="+json.dumps(text)+";$('bannerSymbol').dispatchEvent(new Event('input',{bubbles:true}));")


@pytest.mark.parametrize('language,width',[('en',1440),('he',1440),('en',390),('he',390)])
def test_category_keyboard_localization_units_and_layout(tmp_path,chromium,language,width):
    command,evaluate=ready(tmp_path,chromium,language,width)
    assert evaluate('innerWidth')==width
    evaluate("$('bannerType').value='index';$('bannerType').dispatchEvent(new Event('change',{bubbles:true}));")
    query(evaluate,'nasdaq')
    assert evaluate("bannerInstrumentView.options.map(o=>o.row?.symbol)")==['^IXIC','^NDX']
    before=evaluate('state.bannerItems.length')
    key(command,'ArrowDown');key(command,'Enter')
    assert evaluate('state.bannerItems.length')==before
    assert evaluate('bannerInstrumentView.selected.symbol')=='^IXIC'
    assert evaluate("$('bannerInstrumentOptions').hidden") is True
    key(command,'ArrowDown');key(command,'Escape')
    assert evaluate("$('bannerModal').hidden") is False
    assert evaluate("$('bannerInstrumentOptions').hidden") is True
    query(evaluate,'TLV100')
    assert evaluate('bannerInstrumentView.options[0].row.symbol')=='^TA125.TA'
    assert ('100' in evaluate("$('bannerInstrumentOptions').textContent"))
    query(evaluate,'TLV35');key(command,'ArrowDown');key(command,'Enter')
    evaluate("$('addBannerItem').click()")
    assert evaluate('state.bannerItems[0].symbol')=='TA35.TA'
    assert ('נקודות' if language=='he' else 'points') in evaluate("$('bannerItems').textContent")
    assert evaluate("$('bannerItems').querySelector('.ticker-symbol')") is None
    assert evaluate("Array.from($('bannerModal').querySelectorAll('input,select,button')).filter(e=>e.getClientRects().length).every(e=>{let r=e.getBoundingClientRect();return r.width>0&&r.left>=0&&r.right<=innerWidth+1})") is True
    assert evaluate('qa.calls.filter(x=>x==="/api/banner/catalog").length')==1
    assert '20/11/2026' in evaluate("$('bannerItems').textContent")
    assert evaluate('qa.errors')==[]
    shot=command('Page.captureScreenshot', {'format':'png'})
    (tmp_path/f'banner-{language}-{width}.png').write_bytes(base64.b64decode(shot['data']))
    key(command,'Escape')
    assert evaluate("$('bannerModal').hidden") is True


def test_custom_symbol_duplicate_limits_persistence_and_category_switch(tmp_path,chromium):
    command,evaluate=ready(tmp_path,chromium)
    evaluate("$('bannerType').value='quote';$('bannerType').dispatchEvent(new Event('change',{bubbles:true}));")
    query(evaluate,'AAPL');key(command,'ArrowDown');key(command,'Enter')
    evaluate("$('bannerLabel').value='My preserved label';$('addBannerItem').click()")
    assert evaluate("JSON.parse(localStorage.getItem('portfolioAnalyzer.bannerItems'))[0]")=={'type':'quote','symbol':'AAPL','label':'My preserved label'}
    query(evaluate,'aapl');key(command,'ArrowDown');key(command,'Enter');evaluate("$('addBannerItem').click()")
    assert evaluate('state.bannerItems.length')==1
    assert 'already' in evaluate("$('bannerFormStatus').textContent")
    evaluate("$('bannerType').value='index';$('bannerType').dispatchEvent(new Event('change',{bubbles:true}));")
    assert evaluate("$('bannerSymbol').value")==''
    assert evaluate('bannerInstrumentView.selected') is None
    query(evaluate,'Gold')
    assert not evaluate("bannerInstrumentView.options.some(o=>o.row?.type==='commodity')")
    evaluate("state.bannerItems=Array.from({length:24},(_,i)=>({type:'quote',symbol:'S'+i,label:'S'+i}));")
    query(evaluate,'TLV35');key(command,'ArrowDown');key(command,'Enter');evaluate("$('addBannerItem').click()")
    assert evaluate('state.bannerItems.length')==24
    assert '24' in evaluate("$('bannerFormStatus').textContent")
    assert evaluate('qa.errors')==[]


def test_catalog_failure_retry_manual_and_unit_labels(tmp_path,chromium):
    command,evaluate=ready(tmp_path,chromium)
    evaluate("(async()=>{qa.catalogFail=true;bannerInstrumentView.loaded=false;await loadBannerInstrumentCatalog({retry:true});})()")
    assert evaluate('bannerInstrumentView.error') is True
    assert evaluate("!!$('bannerInstrumentHint').querySelector('[data-banner-catalog-retry]')") is True
    evaluate("$('bannerType').value='quote';$('bannerType').dispatchEvent(new Event('change',{bubbles:true}));")
    query(evaluate,'MSFT');key(command,'ArrowDown');key(command,'Enter');evaluate("$('addBannerItem').click()")
    assert evaluate('state.bannerItems[0].symbol')=='MSFT'
    evaluate("qa.catalogFail=false;$('bannerInstrumentHint').querySelector('[data-banner-catalog-retry]').click()")
    assert evaluate('bannerInstrumentView.error') is False
    evaluate("$('bannerType').value='commodity';$('bannerType').dispatchEvent(new Event('change',{bubbles:true}));")
    query(evaluate,'Gold');key(command,'ArrowDown');key(command,'Enter');evaluate("$('addBannerItem').click()")
    assert 'per troy ounce' in evaluate("$('bannerItems').textContent")
    assert 'futures' in evaluate("$('bannerItems').textContent")
    assert evaluate('qa.errors')==[]


def test_render_saved_labels_stale_and_missing_quote_recovery(tmp_path,chromium):
    command,evaluate=ready(tmp_path,chromium,'he')
    evaluate("renderBanner([{type:'index',symbol:'TA35.TA',label:'TA-35',value:4000,currency:'ILS',time:'2026-11-20T12:00:00Z',status:{yahoo_finance:'stale (saved local history; HTTPStatusError)'}}])")
    text=evaluate("$('bannerItems').textContent")
    assert 'מחיר שמור' in text and '20/11/2026' in text and 'נקודות' in text
    assert 'HTTPStatusError' not in text and 'yahoo_finance' not in text
    evaluate("renderBanner([{type:'commodity',symbol:'GC=F',label:'My special name',value:null,currency:'USD',unit:'per troy ounce',unit_he:'לאונקיית טרוי',status:{yahoo_finance:'error: HTTPStatusError'}}])")
    text=evaluate("$('bannerItems').textContent")
    assert 'My special name' in text and 'לאונקיית טרוי' in text
    assert 'המחיר אינו זמין' in text or 'מחיר לא זמין' in text
    assert 'HTTPStatusError' not in text
    evaluate("state.bannerItems=[{type:'quote',symbol:'CUSTOM',label:'Preserved custom label'}];saveBannerItems();state.bannerItems=[];state.bannerItems=loadSavedBannerItems();renderBannerSettings();")
    assert evaluate("$('bannerList').textContent").find('Preserved custom label')>=0
    evaluate("$('bannerList').querySelector('[data-remove-banner]').click()")
    assert evaluate('state.bannerItems')==[]
    assert evaluate('loadSavedBannerItems()')==[]
    assert evaluate('qa.errors')==[]


def test_mobile_touch_option_selection_keeps_explicit_add(tmp_path,chromium):
    command,evaluate=ready(tmp_path,chromium,'he',390)
    command('Emulation.setTouchEmulationEnabled',{'enabled':True,'maxTouchPoints':1})
    evaluate("$('bannerType').value='index';$('bannerType').dispatchEvent(new Event('change',{bubbles:true}));")
    query(evaluate,'TLV100')
    point=evaluate("(()=>{const e=$('bannerInstrumentOption0');e.scrollIntoView({block:'nearest'});let r=e.getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2,width:r.width,height:r.height,right:r.right}})()")
    assert point['right']<=390 and point['width']>100 and point['height']>=44
    shot=command('Page.captureScreenshot', {'format':'png'})
    (tmp_path/'banner-he-390-open-ta100.png').write_bytes(base64.b64decode(shot['data']))
    command('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':point['x'],'y':point['y']}]})
    command('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    assert evaluate('bannerInstrumentView.selected.symbol')=='^TA125.TA'
    assert evaluate('state.bannerItems')==[]
    assert evaluate("$('bannerInstrumentOptions').hidden") is True
    assert evaluate('qa.errors')==[]
