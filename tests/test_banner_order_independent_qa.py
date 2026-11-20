"""Independent market ordering acceptance using synthetic, disposable Chromium."""
import base64
import time

import pytest

from test_banner_combo_independent_qa import ready, key
from test_native_account_history_qa import chromium


def seed(evaluate, count=8):
    evaluate("""(()=>{
      closeModal($('bannerModal'));
      state.bannerItems=Array.from({length:QA_COUNT},(_,i)=>({type:i===1?'fx':'quote',symbol:i===1?'USD/ILS':'QA'+i,label:'Synthetic market '+i}));
      state.bannerResolvedItems=state.bannerItems.map((item,i)=>({...item,value:i===1?3.7654:123456.78+i,currency:i===1?'ILS':'USD',changes_percentage:1.25,time:'2026-11-20T12:00:00Z'}));
      renderBanner(state.bannerResolvedItems);renderBannerSettings();prepareMarketStrip();
    })()""".replace('QA_COUNT', str(count)))


def symbols(evaluate):
    return evaluate("[...$('bannerItems').querySelectorAll('.ticker-card')].map(c=>JSON.parse(c.dataset.bannerKey)[1])")


def enter(command):
    command('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13, 'text': '\r', 'unmodifiedText': '\r'})
    command('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13})


@pytest.mark.parametrize('language', ['en', 'he'])
@pytest.mark.parametrize('width', [390, 1440, 1920])
@pytest.mark.parametrize('count', [2, 8, 24])
def test_saved_sequence_starts_at_language_edge_and_all_cards_remain_reachable(tmp_path, chromium, language, width, count):
    command, evaluate = ready(tmp_path, chromium, language, width)
    seed(evaluate, count)
    assert symbols(evaluate) == ['QA0', 'USD/ILS'] + [f'QA{i}' for i in range(2, count)]
    geometry = evaluate("""(()=>{
      const row=$('bannerItems'),r=row.getBoundingClientRect(),cards=[...row.querySelectorAll('.ticker-card')];
      return {direction:getComputedStyle(row).direction,row:{left:r.left,right:r.right,width:r.width},
       cards:cards.map(c=>{const b=c.getBoundingClientRect(),n=c.querySelector('strong');return {left:b.left,right:b.right,width:b.width,
         font:parseFloat(getComputedStyle(n).fontSize),value:n.textContent,clipped:n.scrollWidth>n.clientWidth+1,title:c.title}})};
    })()""")
    assert geometry['direction'] == ('rtl' if language == 'he' else 'ltr')
    first, second = geometry['cards'][:2]
    assert abs((first['right'] - geometry['row']['right']) if language == 'he' else (first['left'] - geometry['row']['left'])) <= 4
    assert first['left'] > second['left'] if language == 'he' else first['left'] < second['left']
    assert all(c['font'] >= 18 and not c['clipped'] for c in geometry['cards'])
    assert '123,456.78' in first['value'] and '3.7654' in second['value']
    assert all('20/11/2026' in c['title'] for c in geometry['cards'])
    assert geometry['row']['left'] >= 0 and geometry['row']['right'] <= width
    if count == 2 and width in [390, 1440]:
        shot = command('Page.captureScreenshot', {'format': 'png'})
        (tmp_path / f'markets-{language}-{width}.png').write_bytes(base64.b64decode(shot['data']))
    # Production focus handling must reveal both ends without moving the page.
    evaluate("$('bannerItems').firstElementChild.focus({preventScroll:true})")
    before = evaluate('scrollY')
    for _ in range(count - 1):
        key(command, 'Tab')
    assert evaluate("document.activeElement=== $('bannerItems').lastElementChild") is True
    assert evaluate("(()=>{const c=document.activeElement.getBoundingClientRect(),r=$('bannerItems').getBoundingClientRect();return c.left>=r.left-1&&c.right<=r.right+1})()") is True
    assert abs(evaluate('scrollY') - before) <= 1
    evaluate("$('bannerItems').firstElementChild.focus({preventScroll:true})")
    assert evaluate("(()=>{const c=document.activeElement.getBoundingClientRect(),r=$('bannerItems').getBoundingClientRect();return c.left>=r.left-1&&c.right<=r.right+1})()") is True
    assert evaluate('qa.errors') == []


@pytest.mark.parametrize('language,width', [('en', 1440), ('he', 1440), ('en', 390), ('he', 390)])
def test_reorder_keyboard_focus_boundaries_persistence_and_payload(tmp_path, chromium, language, width):
    command, evaluate = ready(tmp_path, chromium, language, width)
    seed(evaluate)
    evaluate("openModal('bannerModal');qa.payloads=[];const previousApi=api;api=async(path,opts)=>{if(path==='/api/settings/client-state')qa.payloads.push(JSON.parse(opts.body));return previousApi(path,opts);};")
    assert evaluate("$('bannerList').querySelector('[data-move-banner=\"0\"][data-banner-step=\"-1\"]').disabled") is True
    assert evaluate("$('bannerList').querySelector('[data-move-banner=\"7\"][data-banner-step=\"1\"]').disabled") is True
    move_name = evaluate("$('bannerList').querySelector('[data-move-banner=\"3\"][data-banner-step=\"-1\"]').getAttribute('aria-label')")
    assert move_name and ('Move earlier' in move_name if language == 'en' else 'Move earlier' not in move_name)
    before_values = evaluate("Object.fromEntries(state.bannerResolvedItems.map(x=>[x.symbol,{value:x.value,time:x.time}]))")
    before_fx = evaluate('JSON.stringify(state.bannerFxRates)')
    before_calls = evaluate("qa.calls.filter(x=>x==='/api/banner/resolve').length")
    evaluate("(()=>{const b=$('bannerList').querySelector('[data-move-banner=\"3\"][data-banner-step=\"-1\"]');b.scrollIntoView({block:'nearest'});b.focus({preventScroll:true});})()")
    enter(command)
    assert symbols(evaluate) == ['QA0', 'USD/ILS', 'QA3', 'QA2', 'QA4', 'QA5', 'QA6', 'QA7']
    assert evaluate("document.activeElement.dataset.moveBanner") == '2'
    assert evaluate("document.activeElement.dataset.bannerStep") == '-1'
    enter(command);enter(command)
    expected = ['QA3', 'QA0', 'USD/ILS', 'QA2', 'QA4', 'QA5', 'QA6', 'QA7']
    assert symbols(evaluate) == expected
    assert evaluate("document.activeElement.classList.contains('banner-setting-item')") is True
    assert evaluate("JSON.parse(document.activeElement.dataset.bannerKey)[1]") == 'QA3'
    enter(command)
    assert symbols(evaluate) == expected
    assert evaluate("Object.fromEntries(state.bannerResolvedItems.map(x=>[x.symbol,{value:x.value,time:x.time}]))") == before_values
    assert evaluate('JSON.stringify(state.bannerFxRates)') == before_fx
    assert evaluate("qa.calls.filter(x=>x==='/api/banner/resolve').length") == before_calls
    assert evaluate("JSON.parse(localStorage.getItem('portfolioAnalyzer.bannerItems')).map(x=>x.symbol)") == expected
    evaluate("new Promise(resolve=>setTimeout(resolve,600))")
    assert evaluate('qa.payloads.at(-1).bannerItems.map(x=>x.symbol)') == expected
    # Real reload retains the saved sequence through loadBanner's existing workflow.
    evaluate('qa.ready=false')
    command('Page.reload')
    deadline = time.monotonic() + 10
    while not evaluate('window.qa?.ready') and time.monotonic() < deadline:
        time.sleep(.05)
    evaluate('loadBanner()')
    assert symbols(evaluate) == expected
    assert evaluate('state.bannerItems.map(x=>x.symbol)') == expected
    assert evaluate('qa.errors') == []


def test_reorder_during_pending_quotes_remove_add_refresh_and_viewer_permissions(tmp_path, chromium):
    command, evaluate = ready(tmp_path, chromium, 'en')
    seed(evaluate, 8)
    evaluate("""(()=>{
      openModal('bannerModal');qa.pending=[];qa.oldApi=api;
      api=(path,opts)=>path==='/api/banner/resolve'?new Promise(resolve=>qa.pending.push({item:JSON.parse(opts.body).items[0],resolve})):qa.oldApi(path,opts);
      qa.loading=resolveBannerItems();
      $('bannerList').querySelector('[data-move-banner="3"][data-banner-step="-1"]').click();
    })()""")
    expected = ['QA0', 'USD/ILS', 'QA3', 'QA2', 'QA4', 'QA5', 'QA6', 'QA7']
    assert symbols(evaluate) == expected
    # Complete independent pending requests in waves. Their original indices must
    # never overwrite the new saved positions or drop a card.
    while evaluate('qa.pending.length'):
        evaluate("(async()=>{const pending=qa.pending.splice(0);pending.reverse().forEach(({item,resolve})=>resolve({items:[{...item,value:item.type==='fx'?3.9:777.25,currency:'USD',time:'2026-11-20T13:00:00Z'}]}));await new Promise(r=>setTimeout(r,0));})()")
        assert symbols(evaluate) == expected
    evaluate('qa.loading')
    assert evaluate('state.bannerResolvedItems.every(x=>x.value===(x.type===\'fx\'?3.9:777.25))') is True
    evaluate("api=qa.oldApi;$('bannerList').querySelector('[data-remove-banner=\"3\"]').click()")
    expected.remove('QA2')
    assert symbols(evaluate) == expected
    evaluate("$('bannerType').value='quote';$('bannerType').dispatchEvent(new Event('change',{bubbles:true}));$('bannerSymbol').focus();$('bannerSymbol').value='MSFT';$('bannerSymbol').dispatchEvent(new Event('input',{bubbles:true}));")
    key(command, 'ArrowDown');key(command, 'Enter')
    evaluate("$('addBannerItem').click()")
    expected.append('MSFT')
    assert symbols(evaluate) == expected
    evaluate('loadBanner()')
    assert symbols(evaluate) == expected
    assert evaluate('state.bannerItems.map(x=>x.symbol)') == expected
    evaluate("state.auth.user.role='Operator';renderBannerSettings();$('bannerList').querySelector('[data-move-banner=\"1\"][data-banner-step=\"1\"]').click()")
    expected[1], expected[2] = expected[2], expected[1]
    assert symbols(evaluate) == expected
    evaluate("state.auth.user.role='Viewer';renderBannerSettings()")
    assert evaluate("[...$('bannerList').querySelectorAll('[data-move-banner],[data-remove-banner]')].every(b=>b.disabled)") is True
    evaluate("moveBannerItem(1,-1);$('bannerList').querySelector('[data-remove-banner=\"0\"]').click()")
    assert evaluate('state.bannerItems.map(x=>x.symbol)') == expected
    assert evaluate('qa.errors') == []


@pytest.mark.parametrize('language', ['en', 'he'])
def test_mobile_touch_reorders_with_visible_44px_targets(tmp_path, chromium, language):
    command, evaluate = ready(tmp_path, chromium, language, 390)
    seed(evaluate, 24)
    evaluate("openModal('bannerModal')")
    command('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 1})
    point = evaluate("""(()=>{const b=$('bannerList').querySelector('[data-move-banner="23"][data-banner-step="-1"]');b.scrollIntoView({block:'center'});const r=b.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2,width:r.width,height:r.height,left:r.left,right:r.right};})()""")
    assert point['width'] >= 44 and point['height'] >= 44
    assert point['left'] >= 0 and point['right'] <= 390
    shot = command('Page.captureScreenshot', {'format': 'png'})
    (tmp_path / f'markets-manage-{language}-390.png').write_bytes(base64.b64decode(shot['data']))
    command('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': point['x'], 'y': point['y']}]})
    command('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    assert symbols(evaluate)[-2:] == ['QA23', 'QA22']
    assert evaluate('state.bannerItems.length') == 24
    assert evaluate('qa.errors') == []


def test_two_fx_reorder_preserves_rates_and_quotes_without_portfolio_redraw(tmp_path, chromium):
    _, evaluate = ready(tmp_path, chromium)
    evaluate("""(()=>{
      state.bannerItems=[{type:'fx',symbol:'USD/ILS',label:'Dollar'},{type:'fx',symbol:'EUR/ILS',label:'Euro'},{type:'quote',symbol:'MSFT',label:'Microsoft'}];
      const rows=state.bannerItems.map((item,i)=>({...item,value:[3.7654,4.0123,500][i],time:'2026-11-20T12:00:00Z'}));
      state.items=[{symbol:'SYNTHETIC'}];qa.redraws=0;renderPortfolio=()=>qa.redraws++;
      renderBanner(rows);renderBannerSettings();qa.redraws=0;
    })()""")
    fx = evaluate('state.bannerFxRates')
    quotes = evaluate('Object.fromEntries(state.bannerResolvedItems.map(i=>[i.symbol,[i.value,i.time]]))')
    calls = evaluate("qa.calls.filter(x=>x==='/api/banner/resolve').length")
    evaluate("$('bannerList').querySelector('[data-move-banner=\"1\"][data-banner-step=\"-1\"]').click()")
    assert symbols(evaluate) == ['EUR/ILS', 'USD/ILS', 'MSFT']
    assert evaluate('state.bannerFxRates') == fx
    assert evaluate('Object.fromEntries(state.bannerResolvedItems.map(i=>[i.symbol,[i.value,i.time]]))') == quotes
    assert evaluate('qa.redraws') == 0
    assert evaluate("qa.calls.filter(x=>x==='/api/banner/resolve').length") == calls
    assert evaluate('qa.errors') == []


@pytest.mark.parametrize('language', ['en', 'he'])
def test_mobile_native_touch_scroll_reaches_first_and_last_of_24_cards(tmp_path, chromium, language):
    command, evaluate = ready(tmp_path, chromium, language, 390)
    original_evaluate = evaluate
    def evaluate(expression):
        try:
            return original_evaluate(expression)
        except AssertionError as error:
            details = {'context': original_evaluate("({url:location.href,dollar:typeof $,ready:document.readyState})"), 'history': command('Page.getNavigationHistory'), 'frame': command('Page.getFrameTree')}
            raise AssertionError(details) from error
    command('Emulation.setDeviceMetricsOverride', {'width': 390, 'height': 850, 'deviceScaleFactor': 1, 'mobile': True})
    seed(evaluate, 24)
    command('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 1})
    initial_url = evaluate('location.href')
    initial_history_index = command('Page.getNavigationHistory')['currentIndex']
    def settle():
        # A new gesture begins after layout callbacks and native scroll inertia
        # finish, so its coordinates still identify the market strip.
        evaluate("""new Promise((resolve,reject)=>{
          let previous='',stable=0;const started=performance.now();
          const frame=()=>{
            const row=document.getElementById('bannerItems');
            if(!row){reject(Error('Market document disappeared during touch scrolling'));return;}
            const r=row.getBoundingClientRect(),current=JSON.stringify([r.x,r.y,r.width,r.height,row.scrollLeft,scrollY]);
            stable=current===previous?stable+1:0;previous=current;
            if(stable>=4){resolve(true);return;}
            if(performance.now()-started>5000){reject(Error('Market layout or touch scrolling did not settle'));return;}
            requestAnimationFrame(frame);
          };requestAnimationFrame(frame);
        })""")
        assert evaluate('location.href') == initial_url
        assert command('Page.getNavigationHistory')['currentIndex'] == initial_history_index
    settle()
    last_visible = "(()=>{const c=$('bannerItems').lastElementChild.getBoundingClientRect(),r=$('bannerItems').getBoundingClientRect();return {visible:c.left>=r.left-1&&c.right<=r.right+1,scroll:$('bannerItems').scrollLeft,left:c.left,right:c.right,row:r.toJSON()}})()"
    def swipe(forward):
        # Swipe within content rather than Chrome's screen-edge Back gesture.
        point = evaluate("(()=>{const r=$('bannerItems').getBoundingClientRect();return{left:r.left+r.width*.2,right:r.right-r.width*.2,y:r.y+r.height/2}})()")
        rightward = (language == 'he') == forward
        start, end = (point['left'], point['right']) if rightward else (point['right'], point['left'])
        assert evaluate("!!document.elementFromPoint(" + str(start) + "," + str(point['y']) + ")?.closest('#bannerItems')"), point
        command('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': start, 'y': point['y']}]})
        for part in [.2, .6, 1]:
            command('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': start + (end - start)*part, 'y': point['y']}]})
            time.sleep(.01)
        command('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        settle()
    for _ in range(60):
        if evaluate(last_visible)['visible']:
            break
        swipe(True)
    assert evaluate(last_visible)['visible'] is True, evaluate(last_visible)
    first_visible = "(()=>{const c=$('bannerItems').firstElementChild.getBoundingClientRect(),r=$('bannerItems').getBoundingClientRect();return c.left>=r.left-1&&c.right<=r.right+1})()"
    for _ in range(60):
        if evaluate(first_visible):
            break
        swipe(False)
    assert evaluate(first_visible) is True
    assert evaluate('qa.errors') == []
