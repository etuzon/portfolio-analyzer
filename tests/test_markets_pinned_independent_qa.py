"""Independent markets-strip acceptance using synthetic disposable Chromium only.

No application runtime, private config, or market cache is read by this fixture.
"""
import base64
import json
import time

import pytest

from test_banner_combo_independent_qa import ready as combo_ready
from test_banner_visibility_independent_qa import SAVED
from test_native_account_history_qa import chromium


def ready(tmp_path, chromium, language='en', width=1440):
    command, evaluate = combo_ready(tmp_path, chromium, language, width)
    command('Emulation.setFocusEmulationEnabled',{'enabled':True})
    evaluate('''
closeModal($('bannerModal'));scheduleClientStateSync=()=>{};loadPortfolio=async()=>{};
state.bannerItems=QA_ITEMS;state.bannerResolvedItems=[];state.configuredBannerItems=[];
prepareMarketStrip();
state.coreFxRates={'USD/ILS':3.5};state.bannerFxRates={};updateFxRates();saveBannerItems();
qa.requests=[];
qa.settle=(i,rows,fail=false)=>{const r=qa.requests[i];r.done=true;fail?r.reject(Error('Synthetic unavailable')):r.resolve({items:rows});};
api=(path,opts={})=>new Promise((resolve,reject)=>qa.requests.push({path,opts,resolve,reject,done:false}));
qa.nativeSetTimeout=window.setTimeout.bind(window);
window.setTimeout=(fn,ms,...args)=>qa.nativeSetTimeout(fn,ms===30000?qa.timeoutMs:ms,...args);
qa.timeoutMs=60000;
'''.replace('QA_ITEMS', json.dumps(SAVED)))
    evaluate('new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
    return command, evaluate


def wait_for(evaluate, expression, timeout=5):
    deadline = time.monotonic()+timeout
    while time.monotonic()<deadline:
        if evaluate(expression):
            return
        time.sleep(.02)
    assert evaluate(expression), expression


def start(evaluate):
    evaluate('qa.finished=false;qa.loading=resolveBannerItems().then(()=>qa.finished=true).catch(()=>qa.finished=true);undefined')


def pending(evaluate):
    return evaluate("qa.requests.map((r,i)=>({i,path:r.path,done:r.done,items:r.opts.body?JSON.parse(r.opts.body).items:[]})).filter(r=>r.path==='/api/banner/resolve'&&!r.done)")


def result(item, value):
    return {**item, 'value':value, 'currency':'ILS' if item['type']=='fx' else 'USD',
            'time':'2026-11-20T12:00:00Z', 'changes_percentage':1.25,
            **({'instrument_type':'FUTURE','unit':'per troy ounce','unit_he':'לאונקיית טרוי'} if item['type']=='commodity' else {})}


def settle(evaluate, request, value=123.45, fail=False):
    evaluate('qa.settle('+str(request['i'])+','+json.dumps([result(item,value) for item in request['items']])+','+json.dumps(fail)+')')


def card(evaluate, symbol, property='textContent'):
    return evaluate("[...$('bannerItems').querySelectorAll('.ticker-card')].find(e=>e.querySelector('.ticker-meta bdi')?.textContent==="+json.dumps(symbol)+")."+property)


@pytest.mark.parametrize('language,width',[('en',1440),('he',1440),('en',1805),('he',1805),('en',1920),('he',1920),('en',390),('he',390)])
def test_compact_strip_stays_visible_readable_and_usable_on_scroll(tmp_path,chromium,language,width):
    command,evaluate=ready(tmp_path,chromium,language,width)
    evaluate('renderBanner('+json.dumps([result(item,3.7123 if item['type']=='fx' else 25000 if item['type']=='index' else 2710.50) for item in SAVED])+');')
    assert evaluate('innerWidth')==width
    assert evaluate("document.querySelector('.ticker-panel .eyebrow, .ticker-panel h2')") is None
    assert evaluate("$('bannerItems').querySelectorAll('.ticker-card').length")==8
    assert evaluate("[...$('bannerItems').querySelectorAll('.ticker-card')].every(e=>{const v=e.querySelector('strong'),s=getComputedStyle(v);return v.scrollWidth<=v.clientWidth+1&&parseFloat(s.fontSize)>=18&&parseFloat(getComputedStyle(e.querySelector('.ticker-label')).fontSize)>=12&&parseFloat(getComputedStyle(e.querySelector('.ticker-change')).fontSize)>=12})")
    text=evaluate("$('bannerItems').textContent")
    assert '20/11/2026' in text
    assert ('נקודות' if language=='he' else 'points') in text
    assert ('לאונקיית טרוי' if language=='he' else 'per troy ounce') in text
    assert evaluate("[...$('bannerItems').querySelectorAll('[role=img]')].every(e=>e.getAttribute('aria-label'))")
    assert evaluate("[...$('bannerItems').querySelectorAll('.ticker-card')].every(e=>e.tabIndex===0&&e.title.includes('20/11/2026')&&e.getAttribute('aria-label')===e.title)")
    layout=evaluate("(()=>{let c=[...$('bannerItems').querySelectorAll('.ticker-card')].map(e=>e.getBoundingClientRect()),p=document.querySelector('.ticker-panel').getBoundingClientRect();return {first:c.filter(r=>Math.abs(r.top-c[0].top)<2&&r.left>=$('bannerItems').getBoundingClientRect().left-1&&r.right<=$('bannerItems').getBoundingClientRect().right+1).length,height:p.height,left:p.left,right:p.right,body:document.documentElement.scrollWidth}})()")
    assert layout['left']>=0 and layout['right']<=width+1 and layout['body']<=width+1,layout
    if width>=1440:
        assert layout['first']>=(4 if width==1440 else 8),layout
    else:
        assert layout['height']<=260,layout
    evaluate("$('analyticsBoard').style.minHeight='2400px';document.documentElement.style.scrollBehavior='auto';document.body.style.scrollBehavior='auto';")
    for position in [1300,500,1800,0]:
        evaluate('scrollTo(0,'+str(position)+')')
        time.sleep(.08)
        geometry=evaluate("(()=>{const e=document.querySelector('.ticker-panel'),r=e.getBoundingClientRect(),b=e.querySelector('[data-modal=bannerModal]'),q=b.getBoundingClientRect();return {top:r.top,bottom:r.bottom,h:r.height,button:q.width>0&&q.height>0&&q.left>=0&&q.right<=innerWidth+1,hit:e.contains(document.elementFromPoint(q.x+q.width/2,q.y+q.height/2))}})()")
        assert geometry['top']>=0 and geometry['bottom']<=850,geometry
        assert geometry['button'] and geometry['hit'],geometry
    evaluate("document.querySelector('.ticker-panel [data-modal=bannerModal]').focus()")
    command('Input.dispatchKeyEvent',{'type':'keyDown','key':'Enter','code':'Enter','text':'\r','windowsVirtualKeyCode':13})
    command('Input.dispatchKeyEvent',{'type':'keyUp','key':'Enter','code':'Enter','windowsVirtualKeyCode':13})
    assert evaluate("$('bannerModal').hidden") is False, evaluate("({active:document.activeElement?.outerHTML,errors:qa.errors,auth:$('authOverlay').hidden,shell:$('appShell').inert})")
    evaluate("closeModal($('bannerModal'))")
    screenshot=command('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
    (tmp_path/f'markets-pinned-{language}-{width}.png').write_bytes(base64.b64decode(screenshot['data']))
    assert evaluate('qa.errors')==[]


@pytest.mark.parametrize('language',['en','he'])
def test_success_is_published_while_slow_quotes_remain_pending_and_refresh_recovers(tmp_path,chromium,language):
    _,evaluate=ready(tmp_path,chromium,language)
    start(evaluate)
    initial=pending(evaluate)
    assert len(initial)==4 and all(len(r['items'])==1 for r in initial)
    good=next(r for r in initial if r['items'][0]['symbol']=='USD/ILS')
    settle(evaluate,good,3.7123)
    assert '3.7123' in card(evaluate,'USD/ILS')
    assert 'aria-busy="false"' in card(evaluate,'USD/ILS','outerHTML')
    assert 'aria-busy="true"' in card(evaluate,'EUR/ILS','outerHTML')
    assert evaluate('qa.finished') is False
    # An isolated unavailable quote cannot erase the successful USD quote.
    failed=next(r for r in pending(evaluate) if r['items'][0]['symbol']=='EUR/ILS')
    settle(evaluate,failed,fail=True)
    assert '3.7123' in card(evaluate,'USD/ILS')
    assert ('אינו זמין' in card(evaluate,'EUR/ILS') or 'לא זמין' in card(evaluate,'EUR/ILS')) if language=='he' else 'unavailable' in card(evaluate,'EUR/ILS').lower()
    while pending(evaluate):
        for request in pending(evaluate):settle(evaluate,request)
    wait_for(evaluate,'qa.finished')
    assert evaluate("$('bannerItems').querySelectorAll('[aria-busy=true]').length")==0
    evaluate("$('refresh').click()")
    retry=next(r for r in pending(evaluate) if r['items'][0]['symbol']=='EUR/ILS')
    settle(evaluate,retry,4.025)
    assert '4.025' in card(evaluate,'EUR/ILS')
    assert 'aria-busy="false"' in card(evaluate,'EUR/ILS','outerHTML')
    assert evaluate('qa.errors')==[]


def test_hung_requests_reach_finite_unavailable_state_without_fabricated_fx(tmp_path,chromium):
    _,evaluate=ready(tmp_path,chromium)
    evaluate('qa.timeoutMs=60')
    start(evaluate)
    wait_for(evaluate,'qa.finished')
    assert evaluate("$('bannerItems').querySelectorAll('[aria-busy=true]').length")==0
    assert all('unavailable' in card(evaluate,item['symbol']).lower() for item in SAVED)
    assert evaluate('state.bannerResolvedItems.every(r=>r.value===null)')
    assert evaluate("state.fxRates['USD/ILS']")==3.5
    assert evaluate('state.bannerFxRates')=={}
    assert evaluate('qa.errors')==[]


def test_removed_selection_and_user_switch_reject_all_late_responses(tmp_path,chromium):
    _,evaluate=ready(tmp_path,chromium)
    start(evaluate)
    old=pending(evaluate)
    evaluate("renderBannerSettings();$('bannerList').querySelector('[data-remove-banner=\"0\"]').click()")
    after_removal=evaluate("$('bannerItems').textContent")
    assert 'USD/ILS' not in after_removal
    for request in old:settle(evaluate,request,999)
    assert 'USD/ILS' not in evaluate("$('bannerItems').textContent")
    in_flight=pending(evaluate)
    count=evaluate('qa.requests.length')
    evaluate("state.auth.user={id:'another-qa-user',username:'Other',role:'Admin'};state.bannerItems=[];renderBanner([])")
    for request in in_flight:settle(evaluate,request,888)
    assert evaluate('qa.requests.length')==count
    assert evaluate("$('bannerItems').querySelectorAll('.ticker-card').length")==0
    assert evaluate('state.bannerFxRates')=={}
    assert evaluate('qa.errors')==[]


@pytest.mark.parametrize('bad', [None,0,-1,True,float('nan'),float('inf'),'3.7'])
def test_invalid_primary_fx_cannot_block_real_dated_fallback(tmp_path,bad):
    from types import SimpleNamespace
    from app.providers import MarketDataHub, SqliteCache
    hub=MarketDataHub.__new__(MarketDataHub)
    hub.cache=SqliteCache(tmp_path/'synthetic-quotes.sqlite',24)
    hub.config={}
    valid={'pair':'USD/ILS','rate':3.7123,'time':'2026-11-20'}
    calls=[]
    hub.providers=[SimpleNamespace(name='first',fx=lambda pair:{'pair':pair,'rate':bad}),
                   SimpleNamespace(name='second',fx=lambda pair:(calls.append(pair) or valid))]
    # Invalid retained values must not be revived after the current rejection.
    if bad is not None and not isinstance(bad,float):
        hub.cache.set_security_snapshot('first','USD/ILS','fx',{'pair':'USD/ILS','rate':bad,'time':'2026-11-19'})
    actual,status=hub.fx('USD/ILS')
    assert calls==['USD/ILS']
    assert actual==valid and status['second']=='ok'
    assert actual['rate']>0 and actual['time']=='2026-11-20'


@pytest.mark.parametrize('language',['en','he'])
def test_mobile_keyboard_and_touch_reach_complete_quote_details(tmp_path,chromium,language):
    command,evaluate=ready(tmp_path,chromium,language,390)
    evaluate('renderBanner('+json.dumps([result(item,1234.56) for item in SAVED])+');')
    evaluate("$('bannerItems').querySelector('.ticker-card').focus()")
    for _ in range(7):
        for kind in ['keyDown','keyUp']:
            command('Input.dispatchKeyEvent',{'type':kind,'key':'Tab','code':'Tab','windowsVirtualKeyCode':9})
    assert evaluate("document.activeElement.querySelector('.ticker-meta bdi').textContent")=='GC=F'
    wait_for(evaluate,"(()=>{let a=document.activeElement.getBoundingClientRect(),r=$('bannerItems').getBoundingClientRect();return a.left>=r.left-1&&a.right<=r.right+1})()")
    geometry=evaluate("(()=>{let a=document.activeElement.getBoundingClientRect(),r=$('bannerItems').getBoundingClientRect();return {left:a.left,right:a.right,start:r.left,end:r.right}})()")
    assert geometry['left']>=geometry['start']-1 and geometry['right']<=geometry['end']+1,geometry
    assert evaluate("$('marketQuoteDetail').hidden") is False
    details=evaluate("$('marketQuoteDetail').textContent")
    assert 'GC=F' in details and '20/11/2026' in details
    assert ('לאונקיית טרוי' if language=='he' else 'per troy ounce') in details
    for kind in ['keyDown','keyUp']:
        command('Input.dispatchKeyEvent',{'type':kind,'key':'Escape','code':'Escape','windowsVirtualKeyCode':27})
    assert evaluate("$('marketQuoteDetail').hidden") is True
    command('Emulation.setTouchEmulationEnabled',{'enabled':True,'maxTouchPoints':1})
    point=evaluate("(()=>{let r=document.activeElement.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
    command('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[point]})
    command('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    wait_for(evaluate,"!$('marketQuoteDetail').hidden")
    assert evaluate("$('marketQuoteDetail').textContent")==details
    assert evaluate('qa.errors')==[]


def test_large_quote_and_change_never_overlap_or_clip(tmp_path,chromium):
    _,evaluate=ready(tmp_path,chromium,'en',390)
    value={**result({'type':'quote','symbol':'SYNTHETIC','label':'Synthetic long observation'},123456789.12),'changes_percentage':-99.99}
    evaluate('renderBanner('+json.dumps([value])+')')
    geometry=evaluate("(()=>{const c=$('bannerItems').querySelector('.ticker-card'),v=c.querySelector('strong'),p=c.querySelector('.ticker-change'),r=v.getBoundingClientRect(),q=p.getBoundingClientRect();return {value:r.right,change:q.left,vw:v.clientWidth,vs:v.scrollWidth,width:c.offsetWidth,body:document.documentElement.scrollWidth}})()")
    assert geometry['value']<=geometry['change'],geometry
    assert geometry['vs']<=geometry['vw']+1 and geometry['body']<=390,geometry


def test_quote_completion_preserves_keyboard_focus_and_open_details(tmp_path,chromium):
    command,evaluate=ready(tmp_path,chromium)
    start(evaluate)
    evaluate("$('bannerItems').querySelector('.ticker-card').focus()")
    assert evaluate("$('marketQuoteDetail').hidden") is False, evaluate("({active:document.activeElement.outerHTML,ready:state.marketStripReady,key:state.marketDetailKey,detail:$('marketQuoteDetail').outerHTML})")
    focus_symbol=evaluate("document.activeElement.querySelector('.ticker-meta bdi').textContent")
    other=next(r for r in pending(evaluate) if r['items'][0]['symbol']!=focus_symbol)
    settle(evaluate,other,123)
    assert evaluate("document.activeElement?.querySelector('.ticker-meta bdi')?.textContent")==focus_symbol
    own=next(r for r in pending(evaluate) if r['items'][0]['symbol']==focus_symbol)
    settle(evaluate,own,3.7123)
    assert evaluate("document.activeElement?.querySelector('.ticker-meta bdi')?.textContent")==focus_symbol
    assert evaluate("$('marketQuoteDetail').hidden") is False
    assert '3.7123' in evaluate("$('marketQuoteDetail').textContent")
    for kind in ['keyDown','keyUp']:
        command('Input.dispatchKeyEvent',{'type':kind,'key':'Escape','code':'Escape','windowsVirtualKeyCode':27})
    assert evaluate("$('marketQuoteDetail').hidden") is True
    later=pending(evaluate)[0]
    settle(evaluate,later,100)
    assert evaluate("$('marketQuoteDetail').hidden") is True
    assert evaluate('qa.errors')==[]
