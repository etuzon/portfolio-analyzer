from datetime import date
from types import SimpleNamespace

import pytest

from app.models import Ohlcv
from app.providers import MarketDataHub, SqliteCache


START = date(2025, 1, 1)
END = date(2025, 1, 31)


@pytest.fixture
def hub(tmp_path):
    result = MarketDataHub.__new__(MarketDataHub)
    result.cache = SqliteCache(tmp_path / "valuation.sqlite3", 24)
    # No provider exposes live methods. Only saved evidence is available.
    result.providers = [SimpleNamespace(name=name) for name in (
        "stooq", "external_import_market_data", "alpha_vantage", "yahoo_finance",
        "financial_modeling_prep", "sec_company_facts",
    )]
    return result


def save(hub, provider, ticker, month_days):
    rows = [Ohlcv(date(2025, month, day), price, price, price, price, 1.23, 7)
            for month, day, price in month_days]
    hub.cache.set_prices(provider, ticker, rows)


def closes(hub, ticker="AAA", market="NYSE", currency="USD", asset="EQUITY", alias=""):
    return hub.cached_valuation_closes(ticker, START, END, stock_market=market,
                                       currency=currency, asset_class=asset, secondary_symbol=alias)


def test_complementary_qualified_history_uses_raw_close_and_source_priority(hub):
    save(hub, "alpha_vantage", "AAA", [(1, 3, 100), (1, 4, -8), (2, 1, 450)])
    save(hub, "yahoo_finance", "AAA", [(1, 2, 95), (1, 3, 101), (1, 4, 104)])
    save(hub, "financial_modeling_prep", "AAA", [(1, 6, 110), (1, 7, float("inf"))])
    save(hub, "stooq", "AAA", [(1, 7, 2)])
    save(hub, "external_import_market_data", "AAA", [(1, 8, 2)])
    save(hub, "yahoo_finance", "OTHER", [(1, 9, 400)])
    assert closes(hub, alias="OTHER") == {
        date(2025, 1, 2): 95, date(2025, 1, 3): 100,
        date(2025, 1, 4): 104, date(2025, 1, 6): 110,
    }
    assert closes(hub, ticker="MISSING", alias="OTHER") == {date(2025, 1, 9): 400}


def test_tase_listing_uses_only_local_yahoo_quote_units(hub):
    save(hub, "yahoo_finance", "ABC.TA", [(1, 2, 42.35)])
    save(hub, "yahoo_finance", "ABC", [(1, 3, 91)])
    save(hub, "alpha_vantage", "ABC.TA", [(1, 4, 4235)])
    hub.cache.set_security_snapshot("yahoo_finance", "ABC.TA", "quote",
        {"currency": "ILS", "source_currency": "ILA", "instrument_type": "EQUITY"})
    assert closes(hub, "ABC:TLV", "Tel Aviv", "ILS") == {date(2025, 1, 2): 42.35}
    assert closes(hub, "ABC", "TASE", "USD") == {}
    assert closes(hub, "ABC.TA", "NYSE", "USD") == {}


@pytest.mark.parametrize("field,value", [
    ("exchange", "Toronto"), ("currency", "CAD"), ("source_currency", "USX"),
    ("instrument_type", "FUTURE"), ("quote_unit", "index_points"), ("symbol", "OTHER"),
])
def test_known_contradiction_rejects_ambiguous_cache_entry(hub, field, value):
    save(hub, "yahoo_finance", "AAA", [(1, 2, 91)])
    hub.cache.set_security_snapshot("yahoo_finance", "AAA", "quote", {field: value})
    assert closes(hub) == {}


@pytest.mark.parametrize("ticker,market,asset", [
    ("ABC.TO", "US", "ETF"), ("ABC.L", "US", "EQUITY"), ("GB1234567890", "US", "EQUITY"),
    ("ABC", "LSE", "STOCK"), ("ABC", "NYSE", "BOND"), ("ABC", "US", "OPTION"),
])
def test_unsupported_listing_or_instrument_units_do_not_produce_prices(hub, ticker, market, asset):
    save(hub, "yahoo_finance", ticker, [(1, 2, 91)])
    assert closes(hub, ticker=ticker, market=market, asset=asset) == {}


def test_provider_label_requires_consistent_evidence_for_the_exact_candidate(hub):
    save(hub, "alpha_vantage", "AAA", [(1, 2, 91)])
    hub.cache.set_security_snapshot("yahoo_finance", "OTHER", "profile", {"exchange": "NasdaqGS"})
    assert closes(hub, market="YAHOO", alias="OTHER") == {}
    hub.cache.set_security_snapshot("sec_company_facts", "AAA", "profile", {"exchange": "Nasdaq"})
    assert closes(hub, market="YAHOO") == {date(2025, 1, 2): 91}
    hub.cache.set_security_snapshot("yahoo_finance", "AAA", "profile", {"exchange": "LSE", "currency": "GBP"})
    assert closes(hub, market="YAHOO") == {}
    assert closes(hub, market="US") == {}


@pytest.mark.parametrize("profile_venue,market", [
    ("New York Stock Exchange Inc.", "NYSE"), ("NYQ", "NYSE"),
    ("Nyse Mkt Llc", "AMEX"), ("NYSE Arca", "NYSEARCA"), ("PCX", "NYSEARCA"),
    ("NGM", "NASDAQ"), ("NCM", "NASDAQ"),
])
def test_saved_venue_names_only_qualify_the_matching_exchange(hub, profile_venue, market):
    save(hub, "yahoo_finance", "AAA", [(1, 2, 91)])
    hub.cache.set_security_snapshot("yahoo_finance", "AAA", "profile", {"exchange": profile_venue, "currency": "USD"})
    expected = {date(2025, 1, 2): 91}
    assert closes(hub, market=market) == closes(hub, market="YAHOO") == expected
    for other in {"NYSE", "AMEX", "NYSEARCA", "NASDAQ"} - {market}:
        assert closes(hub, market=other) == {}


def test_unqualified_prices_do_not_override_conflicting_identity_in_another_feed(hub):
    save(hub, "financial_modeling_prep", "AAA", [(1, 2, 91)])
    save(hub, "yahoo_finance", "AAA", [(1, 3, 71)])
    hub.cache.set_security_snapshot("yahoo_finance", "AAA", "profile", {"exchange": "LSE", "currency": "GBP"})
    assert closes(hub) == {}
    hub.cache.set_security_snapshot("financial_modeling_prep", "AAA", "profile", {"exchange": "NYSE", "currency": "USD"})
    assert closes(hub) == {date(2025, 1, 2): 91}
