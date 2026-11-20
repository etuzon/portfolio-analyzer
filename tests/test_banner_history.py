"""Historical market ranges preserve identity, dates, units and missing evidence."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
import json
import threading
import time

import httpx
import pytest

from app import main, providers
from app.banner_history import (fetch_frankfurter_history, fetch_yahoo_history,
                                resolve_banner_history, summarize_history)
from app.providers import SqliteCache, YahooChartProvider, FrankfurterFxProvider
from test_auth import _auth_environment, _client, _login, _change_password

AS_OF = date(2026, 11, 20)


def dataset(symbol='^NDX', kind='index', source='yahoo_finance', records=None, **changes):
    return {'schema_version':1,'symbol':symbol,'type':kind,'source':source,
            'source_symbol':symbol.replace('/','')+'=X' if kind=='fx' and source=='yahoo_finance' else symbol,
            'source_url':'https://query1.finance.yahoo.com/v8/finance/chart/'+symbol,
            'currency':'ILS' if kind=='fx' else 'USD','quote_unit':'index_points' if kind=='index' else 'currency_units',
            'basis':'daily_high_low','instrument_type':{'index':'INDEX','fx':'CURRENCY','commodity':'FUTURE','quote':'EQUITY'}[kind],
            'futures_continuation':kind=='commodity','records':records or [{'date':'2026-11-20','low':100,'high':150}],
            'rejected_dates':[],'retrieved_at':'2026-11-20T12:00:00Z',**changes}


def hub_with(tmp_path, *configured):
    return SimpleNamespace(providers=list(configured),cache=SqliteCache(tmp_path/'history.sqlite3',24))


def install_transport(monkeypatch, payload, calls=None):
    original = httpx.Client
    def handler(request):
        if calls is not None:calls.append(request)
        return httpx.Response(200,content=json.dumps(payload),headers={'Content-Type':'application/json'})
    monkeypatch.setattr(providers.httpx,'Client',lambda **kw:original(transport=httpx.MockTransport(handler),**kw))


def yahoo_payload(symbol='^NDX', kind='INDEX', currency='USD', days=None, highs=None, lows=None, closes=None, zone='America/New_York'):
    days=days or ['2026-11-19','2026-11-20']
    stamps=[int(datetime.fromisoformat(day+'T15:00:00+00:00').timestamp()) for day in days]
    return {'chart':{'result':[{'meta':{'symbol':symbol,'instrumentType':kind,'currency':currency,'exchangeTimezoneName':zone},
                              'timestamp':stamps,'indicators':{'quote':[{'high':highs or [150]*len(days),'low':lows or [100]*len(days),'close':closes or [125]*len(days)}]}}]}}


def test_calendar_windows_are_inclusive_exclude_future_and_retain_extrema_dates():
    data=dataset(records=[{'date':'2025-11-19','high':999,'low':1},
                          {'date':'2025-11-21','high':150,'low':90},
                          {'date':'2026-11-20','high':140,'low':80},
                          {'date':'2026-11-21','high':9999,'low':0}])
    result=summarize_history(data,'index','^NDX',AS_OF)
    first=result['windows'][0]
    assert (first['low'],first['high'])==(80,150)
    assert first['low_date']=='2026-11-20' and first['high_date']=='2025-11-21'
    assert first['status']=='partial' and first['max_gap_days']>14
    assert first['start']=='2025-11-20' and first['end']=='2026-11-20'
    assert result['latest_observation']=='2026-11-20'
    assert result['windows'][1]['high']==999


def test_leap_year_uses_february_28_and_zero_future_price_is_valid():
    result=summarize_history(dataset('CL=F','commodity',records=[{'date':'2023-02-28','low':-40,'high':-5},{'date':'2024-02-29','low':0,'high':1}]),'commodity','CL=F',date(2024,2,29))
    assert [row['start'] for row in result['windows']]==['2023-02-28','2021-02-28','2019-02-28']
    assert result['windows'][0]['low']==-40 and result['windows'][0]['high']==1
    assert result['futures_continuation'] is True


def test_dense_daily_history_can_be_ready_and_gaps_or_missing_records_are_partial():
    start=date(2021,11,20)
    records=[{'date':(start+timedelta(days=offset)).isoformat(),'low':2,'high':3} for offset in range((AS_OF-start).days+1)]
    data=dataset(records=records)
    assert summarize_history(data,'index','^NDX',AS_OF)['status']=='ready'
    data['rejected_dates']=['2026-11-19']
    assert all(row['status']=='partial' for row in summarize_history(data,'index','^NDX',AS_OF)['windows'])
    unavailable=summarize_history(None,'index','^NDX',AS_OF)
    assert all(row['low'] is None and row['high'] is None and row['status']=='unavailable' for row in unavailable['windows'])


@pytest.mark.parametrize('currency,kind,factor,quote_unit',[('ILA','EQUITY',.01,'currency_units'),('GBp','EQUITY',.01,'currency_units'),('GBX','EQUITY',.01,'currency_units'),('USX','EQUITY',.01,'currency_units'),('ILA','INDEX',1,'index_points')])
def test_yahoo_normalizes_unit_once_and_index_is_always_points(tmp_path,monkeypatch,currency,kind,factor,quote_unit):
    payload=yahoo_payload('SYNTHETIC',kind,currency,highs=[10000,20000],lows=[5000,10000])
    install_transport(monkeypatch,payload)
    provider=YahooChartProvider({},SqliteCache(tmp_path/'cache.sqlite3',24))
    row=provider.banner_history('SYNTHETIC','index' if kind=='INDEX' else 'quote',date(2021,11,20),AS_OF)
    assert row['records'][0]['high']==10000*factor and row['records'][0]['low']==5000*factor
    assert row['quote_unit']==quote_unit


@pytest.mark.parametrize('symbol,kind,currency,requested_type',[('WRONG','INDEX','USD','index'),('^NDX','ETF','USD','index'),('^NDX','INDEX','XXXx','index')])
def test_wrong_identity_type_or_unknown_scale_is_unavailable(tmp_path,monkeypatch,symbol,kind,currency,requested_type):
    install_transport(monkeypatch,yahoo_payload(symbol,kind,currency))
    provider=YahooChartProvider({},SqliteCache(tmp_path/'cache.sqlite3',24))
    result=resolve_banner_history(hub_with(tmp_path,provider),requested_type,'^NDX',as_of=AS_OF)
    assert result['status']=='unavailable' and result['windows'][0]['high'] is None


def test_yahoo_omits_all_null_bars_but_missing_high_low_with_close_marks_partial(tmp_path,monkeypatch):
    payload=yahoo_payload(days=['2026-11-18','2026-11-19','2026-11-20'],highs=[None,None,20],lows=[None,None,10],closes=[None,100,15])
    install_transport(monkeypatch,payload)
    provider=YahooChartProvider({},SqliteCache(tmp_path/'cache.sqlite3',24))
    data=provider.banner_history('^NDX','index',date(2021,11,20),AS_OF)
    assert data['records']==[{'date':'2026-11-20','high':20,'low':10}]
    assert data['rejected_dates']==['2026-11-19']
    result=summarize_history(data,'index','^NDX',AS_OF)
    assert result['windows'][0]['high']==20 and result['windows'][0]['status']=='partial'


def test_trading_dates_use_source_timezone_not_utc(tmp_path,monkeypatch):
    payload=yahoo_payload(zone='Asia/Jerusalem')
    payload['chart']['result'][0]['timestamp']=[int(datetime(2026,11,19,23,tzinfo=timezone.utc).timestamp())]
    install_transport(monkeypatch,payload)
    provider=YahooChartProvider({},SqliteCache(tmp_path/'cache.sqlite3',24))
    assert provider.banner_history('^NDX','index',date(2021,11,20),AS_OF)['records'][0]['date']=='2026-11-20'


def test_local_start_day_is_requested_even_when_timestamp_is_previous_utc_day(tmp_path,monkeypatch):
    payload=yahoo_payload(zone='Australia/Sydney')
    timestamp=int(datetime(2021,11,19,23,tzinfo=timezone.utc).timestamp())
    payload['chart']['result'][0]['timestamp']=[timestamp]
    calls=[];install_transport(monkeypatch,payload,calls)
    provider=YahooChartProvider({},SqliteCache(tmp_path/'cache.sqlite3',24))
    data=provider.banner_history('^NDX','index',date(2021,11,20),AS_OF)
    assert data['records'][0]['date']=='2021-11-20'
    assert int(calls[0].url.params['period1'])<timestamp


@pytest.mark.parametrize('high,low,kind,symbol',[(True,1,'INDEX','^NDX'),(10,20,'INDEX','^NDX'),(float('inf'),1,'INDEX','^NDX'),(10,-1,'INDEX','^NDX'),(10,0,'CURRENCY','USDILS=X')])
def test_invalid_daily_ranges_are_rejected_without_replacing_from_close(tmp_path,monkeypatch,high,low,kind,symbol):
    # A provider can send non-standard Infinity JSON; reject its parsed numeric
    # value rather than letting a nonfinite observation reach extrema.
    payload=yahoo_payload(symbol,kind,'ILS' if kind=='CURRENCY' else 'USD',highs=[high,high],lows=[low,low])
    install_transport(monkeypatch,payload)
    provider=YahooChartProvider({},SqliteCache(tmp_path/'cache.sqlite3',24))
    data=provider.banner_history('USD/ILS' if kind=='CURRENCY' else symbol,'fx' if kind=='CURRENCY' else 'index',date(2021,11,20),AS_OF)
    assert data['records']==[] and data['rejected_dates']==['2026-11-19','2026-11-20']


def test_frankfurter_reference_basis_and_quote_units_are_explicit(tmp_path,monkeypatch):
    calls=[]
    install_transport(monkeypatch,[{'date':'2026-11-19','base':'USD','quote':'ILS','rate':3.2},{'date':'2026-11-20','base':'USD','quote':'ILS','rate':3.3}],calls)
    provider=FrankfurterFxProvider({},SqliteCache(tmp_path/'cache.sqlite3',24))
    data=provider.banner_history('USD/ILS','fx',date(2021,11,20),AS_OF)
    assert data['basis']=='daily_reference' and data['currency']=='ILS'
    assert data['records'][0]=={'date':'2026-11-19','low':3.2,'high':3.2}
    assert calls[0].url.params['base']=='USD' and calls[0].url.params['quotes']=='ILS'
    assert calls[0].url.params['from']=='2021-11-20'


def test_wrong_reference_pair_cannot_be_used_as_fx_history(tmp_path,monkeypatch):
    install_transport(monkeypatch,[{'date':'2026-11-20','base':'EUR','quote':'ILS','rate':3.3}])
    provider=FrankfurterFxProvider({},SqliteCache(tmp_path/'cache.sqlite3',24))
    assert resolve_banner_history(hub_with(tmp_path,provider),'fx','USD/ILS',as_of=AS_OF)['status']=='unavailable'


def test_fallback_cache_and_disabled_provider_policy_preserve_identity(tmp_path):
    calls=[]
    def invalid(*args):
        calls.append('first');return {}
    def valid(symbol,kind,start,end):
        calls.append('second');return dataset(symbol,kind)
    first=SimpleNamespace(name='frankfurter_fx',banner_history=invalid)
    second=SimpleNamespace(name='yahoo_finance',banner_history=valid)
    hub=hub_with(tmp_path,first,second)
    assert resolve_banner_history(hub,'fx','USD/ILS',as_of=AS_OF)['source']=='yahoo_finance'
    assert resolve_banner_history(hub,'fx','USD/ILS',as_of=AS_OF)['source']=='yahoo_finance'
    assert calls==['first','second']
    hub.providers=[]
    assert resolve_banner_history(hub,'fx','USD/ILS',as_of=AS_OF)['reason']=='no_history_provider'


def test_saved_outage_data_keeps_original_dates_and_partial_state(tmp_path):
    provider=SimpleNamespace(name='yahoo_finance',banner_history=lambda *args:dataset())
    hub=hub_with(tmp_path,provider)
    first=resolve_banner_history(hub,'index','^NDX',as_of=AS_OF)
    def offline(*args):raise RuntimeError('offline')
    provider.banner_history=offline
    fallback=resolve_banner_history(hub,'index','^NDX',as_of=AS_OF+timedelta(days=10))
    assert fallback['data_status']=='saved' and fallback['windows'][0]['status']=='partial'
    assert fallback['latest_observation']=='2026-11-20' and fallback['retrieved_at']==first['retrieved_at']
    assert fallback['windows'][0]['high']==150
    assert fallback['as_of']=='2026-11-30'


def test_duplicate_configured_provider_names_do_not_expand_history_call_budget(tmp_path):
    calls=[]
    def missing(name):
        def load(*args):calls.append(name);return {}
        return SimpleNamespace(name=name,banner_history=load)
    hub=hub_with(tmp_path,missing('frankfurter_fx'),missing('yahoo_finance'),missing('yahoo_finance'))
    result=resolve_banner_history(hub,'fx','USD/ILS',as_of=AS_OF)
    assert calls==['frankfurter_fx','yahoo_finance']
    assert result['status']=='unavailable'


def test_simultaneous_same_identity_fetches_once_and_history_limit_is_two(tmp_path):
    lock=threading.Lock();active=0;peak=0;calls=[]
    def load(symbol,kind,start,end):
        nonlocal active,peak
        with lock:active+=1;peak=max(peak,active);calls.append(symbol)
        time.sleep(.04)
        with lock:active-=1
        return dataset(symbol,kind)
    hub=hub_with(tmp_path,SimpleNamespace(name='yahoo_finance',banner_history=load))
    with ThreadPoolExecutor(max_workers=4) as pool:
        same=list(pool.map(lambda _:resolve_banner_history(hub,'index','^NDX',as_of=AS_OF),range(4)))
    assert calls==['^NDX'] and all(row['windows'][0]['high']==150 for row in same)
    calls.clear()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(lambda sym:resolve_banner_history(hub,'index',sym,as_of=AS_OF),['^A','^B','^C','^D']))
    assert peak<=2
    assert all(row['status'] in {'partial','unavailable'} for row in results)


@pytest.mark.parametrize('kind,symbol',[('bad','^NDX'),('index','https://example.com/a'),('fx','USD/ILS/EXTRA'),('quote','A'*81),('quote','../../private')])
def test_invalid_input_never_calls_hub(monkeypatch,kind,symbol):
    monkeypatch.setattr(main,'hub',lambda:pytest.fail('Invalid input must not initialize market sources'))
    with pytest.raises(Exception) as error:
        main.banner_history(kind,symbol)
    assert error.value.status_code==400


def test_history_route_is_authenticated_and_viewer_read_only(tmp_path,monkeypatch):
    auth=_auth_environment(tmp_path,monkeypatch)
    hub=hub_with(tmp_path,SimpleNamespace(name='yahoo_finance',banner_history=lambda *args:dataset()))
    monkeypatch.setattr(main,'hub',lambda:hub)
    client=_client()
    assert client.get('/api/banner/history',params={'type':'index','symbol':'^NDX'}).status_code==401
    auth.create_user({'first_name':'Synthetic','last_name':'Viewer','username':'history-viewer','role':'Viewer','password':'History-Viewer-Password-2026!'})
    login=_login(client,'history-viewer','History-Viewer-Password-2026!')
    _change_password(client,login,'History-Viewer-Password-2026!','History-Viewer-Changed-2026!')
    before=main.local_store.change_token()
    response=client.get('/api/banner/history',params={'type':'index','symbol':'^NDX'})
    assert response.status_code==200 and response.json()['windows'][0]['high']==150
    assert main.local_store.change_token()==before
