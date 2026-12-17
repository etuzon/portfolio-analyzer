"""Independent high/low acceptance using raw fixtures and disposable Chromium.

The browser runs repository assets against synthetic API responses. It never
attaches to a user browser or reads runtime configuration/portfolio databases.
"""
import base64
import json
import time

import pytest

from test_banner_combo_independent_qa import ready, key
from test_native_account_history_qa import chromium


def history(symbol='QA0', instrument_type='quote', basis='daily_high_low', currency='USD'):
    return {
        'symbol': symbol, 'type': instrument_type, 'status': 'ready', 'as_of': '2026-11-20',
        'source': 'synthetic_public_source', 'source_symbol': symbol,
        'source_url': 'https://example.org/qa-history', 'currency': currency,
        'quote_unit': 'index_points' if instrument_type == 'index' else 'currency_units', 'unit': 'points' if instrument_type == 'index' else '',
        'unit_he': 'נקודות' if instrument_type == 'index' else '', 'basis': basis,
        'latest_observation': '2026-11-19', 'observed_start': '2021-11-22',
        'observed_end': '2026-11-19', 'futures_continuation': instrument_type == 'commodity',
        'windows': [
            {'years': 1, 'start': '2025-11-20', 'end': '2026-11-20', 'low': 111.25, 'high': 222.75,
             'low_date': '2026-02-03', 'high_date': '2026-10-04', 'status': 'ready',
             'observed_start': '2025-11-20', 'observed_end': '2026-11-19', 'observations': 250, 'max_gap_days': 4},
            {'years': 3, 'start': '2023-11-20', 'end': '2026-11-20', 'low': 88.50, 'high': 333.75,
             'low_date': '2024-02-05', 'high_date': '2025-10-06', 'status': 'partial',
             'observed_start': '2024-01-20', 'observed_end': '2026-11-19', 'observations': 700, 'max_gap_days': 30},
            {'years': 5, 'start': '2021-11-20', 'end': '2026-11-20', 'low': None, 'high': None,
             'low_date': None, 'high_date': None, 'status': 'unavailable',
             'observed_start': None, 'observed_end': None, 'observations': 0, 'max_gap_days': None},
        ],
    }


def seed(evaluate, payload=None, count=2):
    payload = history() if payload is None else payload
    evaluate("""(()=>{
      closeModal($('bannerModal'));qa.historyCalls=[];qa.pending=[];qa.deferHistory=false;qa.failHistory=false;
      const oldApi=api;qa.oldApi=oldApi;qa.payload=QA_PAYLOAD;
      api=(path,opts)=>{
        if(path.startsWith('/api/banner/history')){
          qa.historyCalls.push(path);
          if(qa.failHistory)return Promise.reject(Error('Synthetic history failure'));
          if(qa.deferHistory)return new Promise(resolve=>qa.pending.push({path,resolve}));
          return Promise.resolve({...qa.payload,symbol:new URL(path,'https://example.org').searchParams.get('symbol')});
        }
        return oldApi(path,opts);
      };
      state.bannerItems=Array.from({length:QA_COUNT},(_,i)=>({type:qa.payload.type,symbol:qa.payload.type==='fx'?['USD/ILS','EUR/ILS'][i]:'QA'+i,label:'Synthetic market '+i}));
      renderBanner(state.bannerItems.map(i=>({...i,value:1234.50,currency:qa.payload.currency,time:'2026-11-19T12:00:00Z'})));
      renderBannerSettings();prepareMarketStrip();
    })()""".replace('QA_PAYLOAD', json.dumps(payload, ensure_ascii=False)).replace('QA_COUNT', str(count)))


def settle(evaluate, condition, timeout=5):
    deadline = time.monotonic() + timeout
    while not evaluate(condition) and time.monotonic() < deadline:
        time.sleep(.02)
    assert evaluate(condition), (condition, evaluate("({calls:qa.historyCalls,active:document.activeElement?.outerHTML,key:state.marketDetailKey,hidden:$('marketQuoteDetail').hidden,detail:$('marketQuoteDetail').textContent,errors:qa.errors})"))


def hover(command, evaluate, index=0):
    point = evaluate("""(()=>{const c=$('bannerItems').children[QA_INDEX];c.scrollIntoView({block:'nearest',inline:'nearest'});const r=c.getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2}})()""".replace('QA_INDEX', str(index)))
    command('Input.dispatchMouseEvent', {'type': 'mouseMoved', **point})


@pytest.mark.parametrize('language,width', [('en', 1440), ('he', 1440), ('en', 390), ('he', 390)])
def test_hover_ranges_dates_units_partial_missing_and_detail_layout(tmp_path, chromium, language, width):
    command, evaluate = ready(tmp_path, chromium, language, width)
    seed(evaluate, history(instrument_type='index', currency='ILA'))
    assert evaluate('qa.historyCalls.length') == 0, 'History must be lazy'
    hover(command, evaluate)
    settle(evaluate, "!!$('marketQuoteDetail').querySelector('table')")
    text = evaluate("$('marketQuoteDetail').textContent")
    for value in ['111.25', '222.75', '88.50', '333.75', '03/02/2026', '04/10/2026', '20/01/2024', '19/11/2026']:
        assert value in text
    assert ('Partial' if language == 'en' else 'חלקי') in text
    assert ('unavailable' in text.lower()) if language == 'en' else ('זמין' in text)
    assert ('points' if language == 'en' else 'נקודות') in text
    assert '₪' not in text, 'Index units must remain points, even with ILA quote metadata'
    assert '2026-02-03' not in text and '2026-10-04' not in text
    assert evaluate("$('marketQuoteDetail').querySelectorAll('tbody tr').length") == 3
    assert evaluate("$('marketQuoteDetail').getAttribute('role')") == 'region'
    assert evaluate("$('marketQuoteDetail').hasAttribute('aria-label') || $('marketQuoteDetail').hasAttribute('aria-labelledby')") is True
    assert evaluate("$('marketQuoteDetail').tabIndex") >= 0
    geometry = evaluate("(()=>{const d=$('marketQuoteDetail'),r=d.getBoundingClientRect();return{left:r.left,right:r.right,width:r.width,scroll:d.scrollWidth,client:d.clientWidth}})()")
    assert geometry['left'] >= 0 and geometry['right'] <= width + 1
    assert geometry['scroll'] <= geometry['client'] + 1
    assert evaluate('qa.historyCalls.length') == 1
    assert evaluate('qa.errors') == []
    shot = command('Page.captureScreenshot', {'format': 'png'})
    (tmp_path / f'market-ranges-{language}-{width}.png').write_bytes(base64.b64decode(shot['data']))


def test_history_deduplicates_and_late_response_cannot_change_active_identity(tmp_path, chromium):
    command, evaluate = ready(tmp_path, chromium)
    seed(evaluate)
    evaluate('qa.deferHistory=true')
    hover(command, evaluate)
    evaluate("$('bannerItems').firstElementChild.focus({preventScroll:true})")
    hover(command, evaluate)
    settle(evaluate, 'qa.historyCalls.length === 1')
    assert evaluate('qa.historyCalls.length') == 1
    assert '1,234.5' in evaluate("$('marketQuoteDetail').textContent"), 'Quote remains readable while history loads'
    hover(command, evaluate, 1)
    settle(evaluate, 'qa.historyCalls.length === 2')
    assert evaluate('qa.historyCalls.length') == 2
    evaluate("qa.pending[1].resolve({...qa.payload,symbol:'QA1',windows:qa.payload.windows.map(w=>({...w,high:777.25}))})")
    settle(evaluate, "$('marketQuoteDetail').textContent.includes('777.25')")
    evaluate("qa.pending[0].resolve({...qa.payload,symbol:'QA0',windows:qa.payload.windows.map(w=>({...w,high:999.75}))})")
    assert '777.25' in evaluate("$('marketQuoteDetail').textContent")
    assert '999.75' not in evaluate("$('marketQuoteDetail').textContent")
    hover(command, evaluate, 0)
    settle(evaluate, "$('marketQuoteDetail').textContent.includes('999.75')")
    assert evaluate('qa.historyCalls.length') == 2
    key(command, 'Escape')
    assert evaluate("$('marketQuoteDetail').hidden") is True
    evaluate('renderBanner(state.bannerResolvedItems)')
    assert evaluate("$('marketQuoteDetail').hidden") is True
    # A stationary pointer gets a new hit target after card replacement.
    # Check after the browser has processed the layout and pointer events.
    evaluate('new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))))')
    assert evaluate("$('marketQuoteDetail').hidden") is True
    assert evaluate("document.activeElement===$('bannerItems').firstElementChild") is True
    hover(command, evaluate, 1)
    settle(evaluate, "!$('marketQuoteDetail').hidden && $('marketQuoteDetail').textContent.includes('777.25')")
    assert evaluate('qa.historyCalls.length') == 2
    assert evaluate('qa.errors') == []


def test_keyboard_and_touch_can_read_detail_and_escape_closes(tmp_path, chromium):
    command, evaluate = ready(tmp_path, chromium, 'he', 390)
    command('Page.bringToFront')
    seed(evaluate)
    evaluate("$('bannerItems').firstElementChild.focus({preventScroll:true})")
    settle(evaluate, "!!$('marketQuoteDetail').querySelector('table')")
    # Traverse the remaining market card and into its named region using real Tab.
    key(command, 'Tab')
    assert evaluate("document.activeElement===$('bannerItems').lastElementChild") is True
    settle(evaluate, "!!$('marketQuoteDetail').querySelector('table')")
    key(command, 'Tab')
    assert evaluate("document.activeElement===$('marketQuoteDetail') && !$('marketQuoteDetail').hidden") is True
    key(command, 'Escape')
    assert evaluate("$('marketQuoteDetail').hidden") is True
    assert evaluate("document.activeElement===$('bannerItems').lastElementChild") is True
    command('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 1})
    point = evaluate("(()=>{const r=$('bannerItems').firstElementChild.getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2}})()")
    command('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [point]})
    command('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    assert evaluate("!$('marketQuoteDetail').hidden && !!$('marketQuoteDetail').querySelector('table')") is True
    assert evaluate('qa.errors') == []


def test_raw_daily_extrema_calendar_boundaries_future_exclusion_and_partial_span():
    from datetime import date
    from app.banner_history import summarize_history
    raw = {'source': 'raw-qa', 'currency': 'USD', 'quote_unit': 'currency_units',
           'basis': 'daily_high_low', 'records': [
               {'date': '2019-02-27', 'low': -900, 'high': 9000},  # Outside all windows.
               {'date': '2019-02-28', 'low': 5, 'high': 505},
               {'date': '2021-02-28', 'low': 15, 'high': 405},
               {'date': '2023-02-27', 'low': 10, 'high': 400},  # Outside 1 year.
               {'date': '2023-02-28', 'low': 25, 'high': 205},
               {'date': '2024-02-29', 'low': 50, 'high': 300},
               {'date': '2024-03-01', 'low': -500, 'high': 99999},  # After as-of.
           ]}
    result = summarize_history(raw, 'quote', 'QA', date(2024, 2, 29))
    assert [w['start'] for w in result['windows']] == ['2023-02-28', '2021-02-28', '2019-02-28']
    assert [(w['low'], w['high']) for w in result['windows']] == [(25, 300), (10, 405), (5, 505)]
    assert [w['low_date'] for w in result['windows']] == ['2023-02-28', '2023-02-27', '2019-02-28']
    assert [w['observations'] for w in result['windows']] == [2, 4, 5]
    assert all(w['status'] == 'partial' for w in result['windows'])
    assert result['latest_observation'] == '2024-02-29'


@pytest.mark.parametrize('case,currency,instrument,kind,raw_high,raw_low,expected_high,expected_low', [
    ('agorot', 'ILA', 'EQUITY', 'quote', 25000, 10000, 250, 100),
    ('pence', 'GBp', 'EQUITY', 'quote', 25000, 10000, 250, 100),
    ('points', 'ILA', 'INDEX', 'index', 25000, 10000, 25000, 10000),
    ('negative_future', 'USD', 'FUTURE', 'commodity', -10, -40.32, -10, -40.32),
])
def test_source_ohlc_units_and_negative_futures_from_raw_chart(monkeypatch, case, currency, instrument, kind,
                                                              raw_high, raw_low, expected_high, expected_low):
    from datetime import datetime, date, timezone
    from types import SimpleNamespace
    import httpx
    from app import banner_history
    symbol = 'GC=F' if kind == 'commodity' else 'QA'
    payload = {'chart': {'result': [{'meta': {'symbol': symbol, 'instrumentType': instrument,
                'currency': currency, 'exchangeTimezoneName': 'UTC'},
                'timestamp': [int(datetime(2026, 11, 19, 12, tzinfo=timezone.utc).timestamp())],
                'indicators': {'quote': [{'high': [raw_high], 'low': [raw_low], 'close': [1234567]}]}}], 'error': None}}
    original = httpx.Client
    monkeypatch.setattr(banner_history.httpx, 'Client', lambda **kw: original(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload)), **kw))
    data = banner_history.fetch_yahoo_history(SimpleNamespace(name='yahoo_finance'), symbol, kind,
                                               date(2021, 11, 20), date(2026, 11, 20))
    assert data['records'] == [{'date': '2026-11-19', 'high': expected_high, 'low': expected_low}]
    assert data['quote_unit'] == ('index_points' if kind == 'index' else 'currency_units')
    assert data['currency'] == ('ILS' if currency == 'ILA' else 'GBP' if currency == 'GBp' else 'USD')


def test_missing_ohlc_does_not_become_close_and_invalid_fx_is_not_zero(monkeypatch):
    from datetime import datetime, date, timezone
    from types import SimpleNamespace
    import httpx
    from app import banner_history
    stamps = [int(datetime(2026, 11, day, 12, tzinfo=timezone.utc).timestamp()) for day in [16, 17, 18, 19]]
    payload = {'chart': {'result': [{'meta': {'symbol': 'USDILS=X', 'instrumentType': 'CURRENCY',
                'currency': 'ILS', 'exchangeTimezoneName': 'UTC'}, 'timestamp': stamps,
                'indicators': {'quote': [{'high': [None, 0, -1, 4], 'low': [None, 0, -2, 3],
                                         'close': [999, 999, 999, 999]}]}}], 'error': None}}
    original = httpx.Client
    monkeypatch.setattr(banner_history.httpx, 'Client', lambda **kw: original(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload)), **kw))
    data = banner_history.fetch_yahoo_history(SimpleNamespace(name='yahoo_finance'), 'USD/ILS', 'fx',
                                               date(2021, 11, 20), date(2026, 11, 20))
    assert data['records'] == [{'date': '2026-11-19', 'high': 4, 'low': 3}]
    result = banner_history.summarize_history(data, 'fx', 'USD/ILS', date(2026, 11, 20))
    assert all(w['status'] == 'partial' and w['observations'] == 1 and w['low'] == 3 and w['high'] == 4
               for w in result['windows'])


def test_history_endpoint_anonymous_viewer_validation_and_no_portfolio_mutation(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from app import main
    from app.providers import SqliteCache
    from test_auth import _auth_environment, _client, _login, _change_password
    auth = _auth_environment(tmp_path, monkeypatch)
    cache = SqliteCache(tmp_path / 'market-cache.sqlite', ttl_hours=1)
    monkeypatch.setattr(main, 'hub', lambda: SimpleNamespace(providers=[], cache=cache))
    client = _client()
    assert client.get('/api/banner/history', params={'type': 'quote', 'symbol': 'QA'}).status_code == 401
    auth.create_user({'first_name': 'Synthetic', 'last_name': 'Viewer', 'username': 'range-viewer',
                      'role': 'Viewer', 'password': 'Range-Viewer-Password-2026!'})
    login = _login(client, 'range-viewer', 'Range-Viewer-Password-2026!')
    _change_password(client, login, 'Range-Viewer-Password-2026!', 'Range-Viewer-Changed-2026!')
    before = main.local_store.change_token()
    response = client.get('/api/banner/history', params={'type': 'quote', 'symbol': 'QA'})
    assert response.status_code == 200
    assert response.json()['status'] == 'unavailable'
    assert [w['years'] for w in response.json()['windows']] == [1, 3, 5]
    assert all(w['low'] is None and w['high'] is None for w in response.json()['windows'])
    assert main.local_store.change_token() == before
    for kind, symbol in [('unsupported', 'QA'), ('quote', '../../config.yaml'), ('fx', 'USD'), ('quote', 'https://example.org')]:
        assert client.get('/api/banner/history', params={'type': kind, 'symbol': symbol}).status_code == 400
    assert main.local_store.change_token() == before


def test_failure_is_localized_and_dashboard_refresh_retries_without_hiding_quote(tmp_path, chromium):
    command, evaluate = ready(tmp_path, chromium, 'he', 390)
    seed(evaluate)
    evaluate('qa.failHistory=true')
    hover(command, evaluate)
    settle(evaluate, "$('marketQuoteDetail').textContent.includes('רענון')")
    assert '1,234.5' in evaluate("$('marketQuoteDetail').textContent")
    assert 'Synthetic history failure' not in evaluate("$('marketQuoteDetail').textContent")
    assert 'Historical ranges unavailable' not in evaluate("$('marketQuoteDetail').textContent")
    assert evaluate('qa.historyCalls.length') == 1
    # Use the real Refresh listener while isolating unrelated portfolio work.
    evaluate("qa.failHistory=false;loadPortfolio=async()=>{};loadBanner=async()=>{};$('refresh').click()")
    settle(evaluate, "!!$('marketQuoteDetail').querySelector('table')")
    assert evaluate('qa.historyCalls.length') == 2
    assert evaluate('state.bannerItems.length') == 2
    assert evaluate('qa.errors') == []


def test_bounded_requests_progress_to_active_third_card_and_reset_blocks_old_data(tmp_path, chromium):
    command, evaluate = ready(tmp_path, chromium)
    seed(evaluate, count=4)
    evaluate('qa.deferHistory=true')
    hover(command, evaluate)
    settle(evaluate, 'qa.pending.length === 1')
    hover(command, evaluate, 1)
    settle(evaluate, 'qa.pending.length === 2')
    hover(command, evaluate, 2)
    evaluate('new Promise(resolve=>setTimeout(resolve,250))')
    assert evaluate('qa.pending.length') == 2, 'History concurrency must stay bounded'
    evaluate("qa.pending[0].resolve({...qa.payload,symbol:'QA0'})")
    settle(evaluate, 'qa.pending.length === 3')
    evaluate("qa.pending[2].resolve({...qa.payload,symbol:'QA2',windows:qa.payload.windows.map(w=>({...w,high:888.25}))})")
    settle(evaluate, "$('marketQuoteDetail').textContent.includes('888.25')")
    # Invalidate all pending work through real dashboard Refresh, then complete
    # a pre-refresh request. Its values must not populate the new cache or popup.
    evaluate("loadPortfolio=async()=>{};loadBanner=async()=>{};$('refresh').click()")
    settle(evaluate, 'qa.pending.length === 4')
    evaluate("qa.pending[1].resolve({...qa.payload,symbol:'QA1',windows:qa.payload.windows.map(w=>({...w,high:999.25}))});qa.pending[3].resolve({...qa.payload,symbol:'QA2',windows:qa.payload.windows.map(w=>({...w,high:444.25}))})")
    settle(evaluate, "$('marketQuoteDetail').textContent.includes('444.25')")
    assert '999.25' not in evaluate("$('marketQuoteDetail').textContent")
    assert evaluate('state.bannerItems.length') == 4
    assert evaluate('qa.errors') == []


@pytest.mark.parametrize('basis,expected', [('daily_reference', 'Daily reference rates'), ('daily_high_low', 'Daily highs and lows')])
def test_source_basis_saved_history_and_futures_are_visible(tmp_path, chromium, basis, expected):
    command, evaluate = ready(tmp_path, chromium)
    payload = history(instrument_type='fx' if basis == 'daily_reference' else 'commodity', basis=basis, currency='ILS' if basis == 'daily_reference' else 'USD')
    payload['data_status'] = 'saved'
    seed(evaluate, payload)
    hover(command, evaluate)
    settle(evaluate, "!!$('marketQuoteDetail').querySelector('table')")
    text = evaluate("$('marketQuoteDetail').textContent")
    assert expected in text
    assert 'Saved history; current data unavailable' in text
    if basis == 'daily_high_low':
        assert 'successive contracts' in text and 'spot price' in text
    else:
        assert 'per 1' in text and 'ILS' in text and 'USD' in text
    assert '19/11/2026' in text and '20/11/2026' in text
