"""A rate-limit envelope must not hide a later provider's real FX quote."""
from types import SimpleNamespace

import pytest

from app.providers import MarketDataHub, SqliteCache


def hub_with(tmp_path, *providers):
    hub = MarketDataHub.__new__(MarketDataHub)
    hub.config = {}
    hub.providers = list(providers)
    hub.cache = SqliteCache(tmp_path / "fx.sqlite3", ttl_hours=24)
    return hub


@pytest.mark.parametrize("rate", [None, True, False, 0, -3.2, float("nan"), float("inf"), "3.2"])
def test_invalid_primary_rate_does_not_block_valid_fallback(tmp_path, rate):
    real = {"pair": "USD/ILS", "rate": 3.2, "time": "2026-11-19"}
    hub = hub_with(tmp_path,
                   SimpleNamespace(name="limited", fx=lambda pair: {"pair": pair, "rate": rate, "time": None}),
                   SimpleNamespace(name="public", fx=lambda pair: real))
    quote, status = hub.fx("USD/ILS")
    assert quote == real
    assert status == {"limited": "missing", "public": "ok"}
    assert hub.cache.get_security_snapshot("limited", "USD/ILS", "fx") is None
    assert hub.cache.get_security_snapshot("public", "USD/ILS", "fx") == real


def test_wrong_pair_cannot_fill_another_currency(tmp_path):
    hub = hub_with(tmp_path, SimpleNamespace(name="wrong", fx=lambda pair: {"pair": "EUR/ILS", "rate": 3.6}))
    assert hub.fx("USD/ILS") == ({}, {"wrong": "missing"})


def test_invalid_saved_rate_is_not_a_fallback_after_outage(tmp_path):
    def unavailable(pair):
        raise RuntimeError("offline")
    hub = hub_with(tmp_path, SimpleNamespace(name="offline", fx=unavailable))
    hub.cache.set_security_snapshot("offline", "USD/ILS", "fx", {"pair": "USD/ILS", "rate": None})
    assert hub.fx("USD/ILS") == ({}, {"offline": "error: RuntimeError"})


def test_real_saved_rate_keeps_observation_date_after_invalid_live_result(tmp_path):
    hub = hub_with(tmp_path, SimpleNamespace(name="limited", fx=lambda pair: {"rate": None}))
    saved = {"pair": "USD/ILS", "rate": 3.2, "time": "2026-11-19"}
    hub.cache.set_security_snapshot("limited", "USD/ILS", "fx", saved)
    quote, status = hub.fx("USD/ILS")
    assert quote == saved
    assert status == {"limited": "stale (saved local history)"}


def test_legacy_rate_without_pair_and_case_normalization_remain_supported(tmp_path):
    hub = hub_with(tmp_path, SimpleNamespace(name="legacy", fx=lambda pair: {"rate": 3.2, "time": "2026-11-19"}))
    assert hub.fx("USD/ILS")[0]["rate"] == 3.2
    hub.providers = [SimpleNamespace(name="case", fx=lambda pair: {"pair": " usd/ils ", "rate": 3.3})]
    assert hub.fx("USD/ILS")[0]["rate"] == 3.3


@pytest.mark.parametrize("symbol", ["TA35.TA", "^NDX", "GC=F"])
def test_catalog_quotes_skip_only_stock_listing_adapters_without_reordering(tmp_path, symbol):
    calls = []
    def provider(name, data):
        def quote(requested):
            calls.append((name, requested))
            return data
        return SimpleNamespace(name=name, quote=quote)
    configured = [provider("financial_modeling_prep", {}), provider("nasdaq_quote", {"price": 99}),
                  provider("stooq", {"price": 99}), provider("yahoo_finance", {"symbol": symbol, "price": 100}),
                  provider("unused", {"price": 101})]
    hub = hub_with(tmp_path, *configured)
    quote, status = hub.quote(symbol)
    assert quote["price"] == 100
    assert calls == [("financial_modeling_prep", symbol), ("yahoo_finance", symbol)]
    assert hub.providers == configured
    assert status["nasdaq_quote"] == status["stooq"] == "unsupported instrument"


@pytest.mark.parametrize("symbol", ["AAPL", "CUSTOM", "TA100"])
def test_custom_and_equity_quote_paths_preserve_listing_provider_order(tmp_path, symbol):
    calls = []
    def provider(name, data):
        def quote(requested):
            calls.append(name)
            return data
        return SimpleNamespace(name=name, quote=quote)
    hub = hub_with(tmp_path, provider("nasdaq_quote", {}), provider("stooq", {"price": 100}),
                   provider("yahoo_finance", {"price": 101}))
    assert hub.quote(symbol)[0]["price"] == 100
    assert calls == ["nasdaq_quote", "stooq"]
