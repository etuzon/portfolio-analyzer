"""Banner discovery preserves exact index identity, quote units and source dates."""
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace

import httpx
import pytest

from app import main, providers
from app.banner_catalog import banner_catalog, catalog_item
from app.providers import MarketDataHub, ProviderError, SqliteCache, YahooChartProvider
from test_auth import _auth_environment, _client, _login, _change_password


def market_meta(**changes):
    return {"symbol": "GC=F", "instrumentType": "FUTURE", "currency": "USD",
            "regularMarketPrice": 100, "regularMarketTime": int(datetime.now(timezone.utc).timestamp()),
            "shortName": "Gold Dec 26", "chartPreviousClose": 80, **changes}


def chart(meta):
    return {"chart": {"result": [{"meta": meta}], "error": None}}


def install_transport(monkeypatch, handler):
    client = httpx.Client
    monkeypatch.setattr(providers.httpx, "Client", lambda **kw: client(transport=httpx.MockTransport(handler), **kw))


def test_catalog_exact_identities_aliases_and_futures_not_spot():
    rows = banner_catalog()["items"]
    assert 25 <= len(rows) <= 64
    assert len({row['id'] for row in rows}) == len(rows)
    assert all(row['label'] and row['label_he'] and row['aliases'] for row in rows)
    assert catalog_item("TA35.TA", "index")["id"] == "ta35"
    assert catalog_item("^TA35.TA", "index") is None
    legacy = catalog_item("^TA125.TA", "index")
    assert "TA100" in legacy['aliases'] and "TLV100" in legacy['aliases']
    assert "formerly TA-100" in legacy['label'] and "לשעבר" in legacy['label_he']
    assert catalog_item("TA100", "index") is None  # Search aliases cannot rewrite stored identities.
    assert catalog_item("GC=F", "commodity")['label'] == 'Gold futures'
    assert catalog_item("GC=F", "commodity")['unit'] == 'per troy ounce'
    assert catalog_item("BZ=F", "commodity")['description'].startswith('NYMEX')
    assert all("futures" in row['label'].lower() for row in rows if row['type'] == 'commodity')
    rows[0]['aliases'].append('mutated')
    assert 'mutated' not in banner_catalog()['items'][0]['aliases']


def test_catalog_get_is_authenticated_viewer_read_without_provider_calls(tmp_path, monkeypatch):
    auth = _auth_environment(tmp_path, monkeypatch)
    monkeypatch.setattr(main, 'hub', lambda: pytest.fail('Static discovery must not call quote providers'))
    c = _client()
    assert c.get('/api/banner/catalog').status_code == 401
    auth.create_user({'first_name': 'Synthetic', 'last_name': 'Viewer', 'username': 'catalog-viewer',
                      'role': 'Viewer', 'password': 'Catalog-Viewer-Password-2026!'})
    login = _login(c, 'catalog-viewer', 'Catalog-Viewer-Password-2026!')
    _change_password(c, login, 'Catalog-Viewer-Password-2026!', 'Catalog-Viewer-Changed-2026!')
    before = main.local_store.change_token()
    r = c.get('/api/banner/catalog')
    assert r.status_code == 200
    assert any(row['id'] == 'sp500' for row in r.json()['items'])
    assert main.local_store.change_token() == before


def test_yahoo_quote_retains_observation_identity_name_and_does_not_invent_daily_percent(monkeypatch, tmp_path):
    requests = []
    meta = market_meta()
    def respond(request):
        requests.append(request)
        assert request.url.path.endswith('/GC=F')
        assert dict(request.url.params) == {'range': '5d', 'interval': '1d'}
        return httpx.Response(200, json=chart(meta))
    install_transport(monkeypatch, respond)
    p = YahooChartProvider({}, SqliteCache(tmp_path/'cache.db', 24))
    quote = p.quote('gc=f')
    assert quote['price'] == 100 and quote['currency'] == 'USD'
    assert quote['time'] == datetime.fromtimestamp(meta['regularMarketTime'], timezone.utc).isoformat()
    assert quote['name'] == 'Gold Dec 26' and quote['instrument_type'] == 'FUTURE'
    assert quote['changes_percentage'] is None and quote['change'] is None
    assert p.quote('GC=F') == quote
    assert len(requests) == 1


@pytest.mark.parametrize('currency,normalized,factor', [('ILA', 'ILS', .01), ('GBp', 'GBP', .01), ('GBX', 'GBP', .01), ('USX', 'USD', .01), ('GBP', 'GBP', 1)])
def test_quote_units_normalize_price_and_change_exactly_once(monkeypatch, tmp_path, currency, normalized, factor):
    install_transport(monkeypatch, lambda request: httpx.Response(200, json=chart(market_meta(currency=currency, regularMarketPrice=10000, regularMarketChange=100, regularMarketChangePercent=1))))
    p = YahooChartProvider({}, SqliteCache(tmp_path/'cache.db', 24))
    result = p.quote('GC=F')
    assert result['price'] == 10000*factor and result['change'] == 100*factor
    assert result['currency'] == normalized and result['source_currency'] == currency
    assert result['changes_percentage'] == 1


def test_index_points_do_not_become_agorot_or_currency_value(monkeypatch, tmp_path):
    install_transport(monkeypatch, lambda request: httpx.Response(200, json=chart(market_meta(symbol='TA35.TA', instrumentType='INDEX', currency='ILS', regularMarketPrice=4500))))
    result = YahooChartProvider({}, SqliteCache(tmp_path/'cache.db', 24)).quote('TA35.TA')
    assert result['price'] == 4500 and result['quote_unit'] == 'index_points'


@pytest.mark.parametrize('patch', [{'symbol':'SI=F'}, {'regularMarketPrice':None}, {'regularMarketPrice':True}, {'regularMarketPrice':float('inf')}, {'regularMarketTime':None}, {'regularMarketTime':True}, {'regularMarketTime':0}, {'currency':'unknown'}, {'regularMarketTime':int((datetime.now(timezone.utc)+timedelta(days=1)).timestamp())}])
def test_invalid_quote_does_not_poison_retry_cache(monkeypatch, tmp_path, patch):
    calls = []
    # httpx refuses nonfinite JSON when constructing a response; use encoded raw source.
    import json
    def wire(request):
        calls.append(request)
        value = market_meta(**patch) if len(calls)==1 else market_meta()
        return httpx.Response(200, content=json.dumps(chart(value)), headers={'Content-Type':'application/json'})
    install_transport(monkeypatch, wire)
    cache = SqliteCache(tmp_path/'cache.db', 24)
    p = YahooChartProvider({}, cache)
    with pytest.raises(ProviderError): p.quote('GC=F')
    assert cache.get('yahoo:quote:v1:GC=F') is None
    assert p.quote('GC=F')['price'] == 100
    assert len(calls) == 2


def test_outage_keeps_honest_saved_fallback_and_next_read_can_recover(monkeypatch, tmp_path):
    calls = []
    def respond(request):
        calls.append(request)
        return httpx.Response(503) if len(calls)==2 else httpx.Response(200, json=chart(market_meta(regularMarketPrice=100*len(calls))))
    install_transport(monkeypatch, respond)
    cache = SqliteCache(tmp_path/'cache.db', 24)
    p = YahooChartProvider({}, cache)
    h = MarketDataHub.__new__(MarketDataHub);h.cache=cache;h.providers=[p];h.config={}
    assert h.quote('GC=F')[0]['price'] == 100
    cache.ttl_seconds=-1
    saved,status = h.quote('GC=F')
    assert saved['price'] == 100 and status['yahoo_finance'].startswith('stale')
    fresh,status = h.quote('GC=F')
    assert fresh['price'] == 300 and status['yahoo_finance'] == 'ok'


def test_yahoo_remains_opt_in_and_symbol_input_cannot_change_request_url(monkeypatch, tmp_path):
    p = YahooChartProvider({}, SqliteCache(tmp_path/'cache.db', 24))
    monkeypatch.setattr(providers.httpx,'Client',lambda **kw:pytest.fail('Invalid symbol must not request a URL'))
    for symbol in ['../../config','https://example.com','AAPL?x=1','AAPL/other','']:
        with pytest.raises(ProviderError):p.quote(symbol)
    assert not MarketDataHub({'primary':'yahoo_finance','yahoo_finance':{'enabled':False}}).providers


def test_banner_resolver_keeps_saved_custom_identity_and_exposes_catalog_units(monkeypatch):
    calls=[]
    def quote(symbol):
        calls.append(symbol)
        return {'price':100,'currency':'USD','time':'2026-11-20T10:00:00+00:00','name':'Gold Dec 26','instrument_type':'FUTURE','quote_unit':'currency_units'}, {'fixture':'ok'}
    monkeypatch.setattr(main,'hub',lambda:SimpleNamespace(quote=quote))
    original=[{'type':'index','symbol':'TA100','label':'Legacy selection'}, {'type':'commodity','symbol':'GC=F','label':'Gold futures'}]
    rows=main._resolve_banner_items(deepcopy(original))
    assert calls == ['TA100','GC=F']
    assert rows[0]['symbol']=='TA100' and rows[0]['catalog_id'] is None
    assert rows[1]['catalog_id']=='gold-futures' and rows[1]['unit']=='per troy ounce'
    assert rows[1]['source_name']=='Gold Dec 26'


@pytest.mark.parametrize("bad", [{"error":"not covered"},{"price":None},{"price":True},{"price":float("nan")},{"price":float("inf")}])
def test_primary_invalid_quote_continues_to_enabled_yahoo(monkeypatch, tmp_path, bad):
    install_transport(monkeypatch, lambda request: httpx.Response(200, json=chart(market_meta())))
    cache=SqliteCache(tmp_path/'cache.db',24)
    h=MarketDataHub.__new__(MarketDataHub);h.cache=cache;h.config={}
    h.providers=[SimpleNamespace(name='primary',quote=lambda symbol:bad),YahooChartProvider({},cache)]
    quote,status=h.quote('GC=F')
    assert quote['price']==100 and status=={'primary':'missing','yahoo_finance':'ok'}


def test_invalid_retained_primary_quote_does_not_hide_valid_stale_yahoo(monkeypatch,tmp_path):
    cache=SqliteCache(tmp_path/'cache.db',24)
    cache.set_security_snapshot('primary','GC=F','quote',{'price':None})
    cache.set_security_snapshot('yahoo_finance','GC=F','quote',{'price':100,'time':'2026-11-20'})
    h=MarketDataHub.__new__(MarketDataHub);h.cache=cache;h.config={}
    def unavailable(symbol):raise httpx.ConnectError('temporary')
    h.providers=[SimpleNamespace(name='primary',quote=lambda symbol:{}),SimpleNamespace(name='yahoo_finance',quote=unavailable)]
    quote,status=h.quote('GC=F')
    assert quote['price']==100 and status['yahoo_finance'].startswith('stale')


@pytest.mark.parametrize('price',[0,-1])
def test_zero_and_negative_futures_quotes_are_not_missing(tmp_path,price):
    h=MarketDataHub.__new__(MarketDataHub);h.cache=SqliteCache(tmp_path/'cache.db',24);h.config={}
    h.providers=[SimpleNamespace(name='source',quote=lambda symbol:{'price':price})]
    assert h.quote('CL=F')==({'price':price},{'source':'ok'})


def test_banner_numeric_market_observation_is_unix_seconds_not_browser_milliseconds(monkeypatch):
    monkeypatch.setattr(main,'hub',lambda:SimpleNamespace(quote=lambda symbol:({'price':100,'time':1700000000},{'source':'ok'})))
    row=main._resolve_banner_items([{'symbol':'CUSTOM','type':'quote'}])[0]
    assert row['time']=='2023-11-14T22:13:20+00:00'


@pytest.mark.parametrize('symbol,wrong_kind',[('^GSPC','ETF'),('GC=F','INDEX')])
def test_known_catalog_instrument_cannot_resolve_to_another_kind(monkeypatch,tmp_path,symbol,wrong_kind):
    cache=SqliteCache(tmp_path/'cache.db',24)
    install_transport(monkeypatch,lambda request:httpx.Response(200,json=chart(market_meta(symbol=symbol,instrumentType=wrong_kind))))
    p=YahooChartProvider({},cache)
    with pytest.raises(ProviderError):p.quote(symbol)
    assert cache.get('yahoo:quote:v1:'+symbol) is None


def test_wrong_kind_primary_falls_through_without_substituting_an_etf(monkeypatch,tmp_path):
    install_transport(monkeypatch,lambda request:httpx.Response(200,json=chart(market_meta(symbol='^GSPC',instrumentType='INDEX'))))
    cache=SqliteCache(tmp_path/'cache.db',24)
    h=MarketDataHub.__new__(MarketDataHub);h.cache=cache;h.config={}
    h.providers=[SimpleNamespace(name='primary',quote=lambda symbol:{'price':100,'instrument_type':'ETF'}),YahooChartProvider({},cache)]
    quote,status=h.quote('^GSPC')
    assert quote['instrument_type']=='INDEX' and status=={'primary':'missing','yahoo_finance':'ok'}


@pytest.mark.parametrize('kind',['INDEX','EQUITY','ETF','MUTUALFUND'])
def test_negative_known_nonfutures_price_is_invalid_but_zero_remains_known(kind):
    assert not providers._usable_quote({'price':-1,'instrument_type':kind},'CUSTOM')
    assert providers._usable_quote({'price':0,'instrument_type':kind},'CUSTOM')


def test_negative_index_without_kind_is_invalid_and_legacy_unknown_kind_is_preserved():
    assert not providers._usable_quote({'price':-1},'^GSPC')
    assert providers._usable_quote({'price':0},'^GSPC')
    assert providers._usable_quote({'price':-1},'CUSTOM')
    assert providers._usable_quote({'price':-1,'instrument_type':'FUTURE'},'CL=F')


@pytest.mark.parametrize('bad',[{'price':-1},{'price':100,'symbol':'SPY'}])
def test_negative_index_or_wrong_reported_symbol_cannot_block_valid_fallback(monkeypatch,tmp_path,bad):
    install_transport(monkeypatch,lambda request:httpx.Response(200,json=chart(market_meta(symbol='^GSPC',instrumentType='INDEX'))))
    cache=SqliteCache(tmp_path/'cache.db',24)
    h=MarketDataHub.__new__(MarketDataHub);h.cache=cache;h.config={}
    h.providers=[SimpleNamespace(name='primary',quote=lambda symbol:bad),YahooChartProvider({},cache)]
    quote,status=h.quote('^GSPC')
    assert quote['symbol']=='^GSPC' and quote['price']==100
    assert status=={'primary':'missing','yahoo_finance':'ok'}


def test_known_catalog_returned_symbol_is_case_insensitive_and_missing_compatible():
    assert providers._usable_quote({'price':100,'symbol':'^gspc'},'^GSPC')
    assert providers._usable_quote({'price':100},'^GSPC')
    assert not providers._usable_quote({'price':100,'symbol':'SPY'},'^GSPC')
    assert providers._usable_quote({'price':100,'symbol':'legacy-alias'},'CUSTOM')


def test_configured_banner_can_load_without_waiting_for_any_provider(monkeypatch):
    from app import main
    items = [{"type": "fx", "symbol": "USD/ILS", "label": "Dollar"}]
    monkeypatch.setattr(main, "_configured_banner_items", lambda: items)
    def no_provider_work(_items):
        raise AssertionError("Selection discovery must not retrieve quotes")
    monkeypatch.setattr(main, "_resolve_banner_items", no_provider_work)
    assert main.banner(resolve=False) == {"configured": items, "items": []}


def test_legacy_banner_route_still_resolves_quotes_by_default(monkeypatch):
    from app import main
    items = [{"type": "fx", "symbol": "USD/ILS"}]
    quote = {**items[0], "value": 3.5, "time": "2026-11-20"}
    monkeypatch.setattr(main, "_configured_banner_items", lambda: items)
    monkeypatch.setattr(main, "_resolve_banner_items", lambda requested: [quote] if requested == items else [])
    assert main.banner() == {"configured": items, "items": [quote]}
