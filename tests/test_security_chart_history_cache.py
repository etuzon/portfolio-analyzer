"""Opening a chart must reuse saved evidence before contacting providers."""
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from app import main
from app.models import Ohlcv
from app.providers import MarketDataHub, SqliteCache


def test_nref_chart_uses_saved_history_without_provider_io_and_preserves_local_overrides(monkeypatch, tmp_path):
    today = date.today()
    cached = [Ohlcv(today - timedelta(days=offset), 10, 11, 9, 10, 10, 100) for offset in range(40, -1, -1)]
    cache = SqliteCache(tmp_path / "market.sqlite3", ttl_hours=1)
    cache.set_prices("yahoo_finance", "NREF", cached)

    class Provider:
        name = "yahoo_finance"
        calls = 0

        def prices(self, *args, **kwargs):
            self.calls += 1
            raise AssertionError("The chart must not wait for an external provider when saved prices exist")

    market_hub = object.__new__(MarketDataHub)
    market_hub.providers = [Provider()]
    market_hub.cache = cache

    class Store:
        def price_history(self, *args):
            return [{"price_date": today.isoformat(), "price": 12}]

        def manual_security_exists(self, *args):
            return False

    monkeypatch.setattr(main, "hub", lambda: market_hub)
    monkeypatch.setattr(main, "local_store", Store())
    before = cache.get_prices("yahoo_finance", "NREF", today - timedelta(days=40), today)
    result = main.security_history("NREF", "MANUAL", period="1m")
    assert result["source"] == "merged"
    assert result["status"] == {"yahoo_finance": "cached"}
    assert result["points"][-1]["price"] == 12
    assert len(result["points"]) == 32
    assert result["points"][0]["date"] == (today - timedelta(days=31)).isoformat()
    assert market_hub.providers[0].calls == 0
    assert cache.get_prices("yahoo_finance", "NREF", today - timedelta(days=40), today) == before


def test_cached_us_ticker_cannot_be_used_for_a_different_tase_listing(tmp_path):
    cache = SqliteCache(tmp_path / "market.sqlite3", ttl_hours=1)
    cache.set_prices("yahoo_finance", "EXAMPLE", [Ohlcv(date.today(), 10, 10, 10, 10, 10, 1)])
    market_hub = object.__new__(MarketDataHub)
    market_hub.providers = [type("Provider", (), {"name": "yahoo_finance"})()]
    market_hub.cache = cache
    prices, status = market_hub.cached_prices("EXAMPLE", date.today() - timedelta(days=30), date.today(), stock_market="TASE")
    assert prices == []
    assert status == {"cache": "pending"}


@pytest.mark.parametrize("old_cache,local_override", [(True, False), (False, True)])
def test_uncovered_chart_interval_and_local_only_override_keep_live_history_fallback(monkeypatch, tmp_path, old_cache, local_override):
    today = date.today()
    cache = SqliteCache(tmp_path / "market.sqlite3", ttl_hours=1)
    if old_cache:
        cache.set_prices("yahoo_finance", "NREF", [Ohlcv(today - timedelta(days=180), 10, 10, 10, 10, 10, 1)])

    class Provider:
        name = "yahoo_finance"
        calls = 0

        def prices(self, *args, **kwargs):
            self.calls += 1
            return [Ohlcv(today - timedelta(days=offset), 10, 11, 9, 10, 10, 100) for offset in range(30, -1, -1)]

    market_hub = object.__new__(MarketDataHub)
    market_hub.providers = [Provider()]
    market_hub.cache = cache

    class Store:
        def price_history(self, *args):
            return [{"price_date": today.isoformat(), "price": 12}] if local_override else []

        def manual_security_exists(self, *args):
            return False

    monkeypatch.setattr(main, "hub", lambda: market_hub)
    monkeypatch.setattr(main, "local_store", Store())
    result = main.security_history("NREF", "NYSE", period="1m", date_from=(today - timedelta(days=31)).isoformat())
    assert market_hub.providers[0].calls == 1
    assert len(result["points"]) == 31
    assert result["points"][-1]["price"] == (12 if local_override else 10)


@pytest.mark.parametrize("old_cache", [False, True])
def test_failed_provider_without_visible_saved_prices_preserves_error_state_for_retry(monkeypatch, tmp_path, old_cache):
    class Provider:
        name = "yahoo_finance"

        def prices(self, *args, **kwargs):
            raise TimeoutError("private provider detail")

    market_hub = object.__new__(MarketDataHub)
    market_hub.providers = [Provider()]
    market_hub.cache = SqliteCache(tmp_path / "market.sqlite3", ttl_hours=1)
    if old_cache:
        market_hub.cache.set_prices("yahoo_finance", "NREF", [Ohlcv(date.today() - timedelta(days=180), 10, 10, 10, 10, 10, 1)])

    class Store:
        def price_history(self, *args):
            return []

        def manual_security_exists(self, *args):
            return False

    monkeypatch.setattr(main, "hub", lambda: market_hub)
    monkeypatch.setattr(main, "local_store", Store())
    result = main.security_history("NREF", "NYSE", date_from=(date.today() - timedelta(days=31)).isoformat())
    assert result["points"] == []
    assert result["state"] == "error"
    assert "TimeoutError" in result["status"]["yahoo_finance"]
    assert "private provider detail" not in str(result)


@pytest.mark.parametrize("period,levels,isolated", [("1m", "5y", None), ("5y", "1y", 0), ("5y", "1y", -365)])
def test_five_year_request_after_short_chart_reaches_older_saved_and_provider_prices(
        monkeypatch, tmp_path, period, levels, isolated):
    from datetime import datetime, time
    from app.providers import YahooChartProvider

    today = date.today()
    start = date(today.year - 5, today.month, min(today.day, 28) if today.month == 2 else today.day)
    cache = SqliteCache(tmp_path / "chart.sqlite3", ttl_hours=24)
    provider = YahooChartProvider({}, cache)
    cache.set_prices(provider.name, "XYZ", [
        Ohlcv(today - timedelta(days=n), 20, 20, 20, 20, 20, 100) for n in range(32)])
    if isolated is not None:
        cache.set_prices(provider.name, "XYZ", [Ohlcv(start + timedelta(days=isolated), 20, 20, 20, 20, 20, 100)])
    cache.set_prices_checked(provider.name, "XYZ", today)
    assert provider._refresh_slot("XYZ", "prices")
    calls = []

    def fake_chart(url, params, cache_key):
        calls.append(params)
        assert date.fromtimestamp(params["period1"]) == start
        days = [start + timedelta(days=n) for n in range((today - start).days + 1)]
        closes = [20.0] * len(days)
        closes[7], closes[17] = 16, 24
        return {"chart": {"result": [{
            "timestamp": [datetime.combine(d, time(12)).timestamp() for d in days],
            "indicators": {"quote": [{"close": closes}]},
        }]}}

    monkeypatch.setattr(provider, "_get_json", fake_chart)
    market = object.__new__(MarketDataHub)
    market.providers, market.cache = [provider], cache
    monkeypatch.setattr(main, "hub", lambda: market)
    monkeypatch.setattr(main, "local_store", SimpleNamespace(
        price_history=lambda *args: [{"price_date": today.isoformat(), "price": 21}]))
    for _ in range(2):
        result = main.security_history("XYZ", "NYSE", period=period, level_periods=levels)
        assert result["points"][-1]["price"] == 21
        assert result["points"][0]["date"] == (start if period == "5y" else today - timedelta(days=31)).isoformat()
        assert result["coverage"]["limited"] is False
        assert result["level_coverage"][levels]["limited"] is False
        assert result["line_support_resistance"]["5y"]["support"]["price"] == 16
        assert result["line_support_resistance"]["1y"]["support"] is None
    assert len(calls) == 1


def test_partial_chart_keeps_saved_series_on_provider_failure_and_reports_real_range(monkeypatch, tmp_path):

    market = object.__new__(MarketDataHub)
    market.cache = SqliteCache(tmp_path / "chart.sqlite3", ttl_hours=24)
    today = date.today()
    rows = [Ohlcv(today - timedelta(days=n), 20, 20, 20, 20, 20, 100) for n in range(42)]
    market.cache.set_prices("yahoo_finance", "XYZ", rows)
    calls = []

    def fail(*args):
        calls.append(args)
        raise TimeoutError("private provider detail")

    market.providers = [SimpleNamespace(name="yahoo_finance", prices=fail)]
    monkeypatch.setattr(main, "hub", lambda: market)
    monkeypatch.setattr(main, "local_store", SimpleNamespace(price_history=lambda *args: []))
    result = main.security_history("XYZ", "NYSE", period="5y", level_periods="1m,5y")
    assert len(calls) == 1
    assert result["coverage"] == result["level_coverage"]["5y"] == {
        "first": rows[-1].date.isoformat(), "last": today.isoformat(), "limited": True, "count": 42}
    assert result["level_coverage"]["1m"]["limited"] is False
    assert len(result["points"]) == 42 and result["state"] == "ok"
    assert "private provider detail" not in str(result)


def test_short_and_long_views_include_the_same_prior_breakout_evidence(monkeypatch, tmp_path):

    today = date.today()
    market = object.__new__(MarketDataHub)
    market.cache = SqliteCache(tmp_path / "chart.sqlite3", ttl_hours=24)
    prices = [Ohlcv(today - timedelta(days=n), 118, 118, 118, 118, 118, 100) for n in range(1900, -1, -1)]
    prices[-366].high = 120
    prices[-2].high = prices[-2].close = prices[-2].adjusted_close = 119
    prices[-1].high = prices[-1].close = prices[-1].adjusted_close = 122
    prices[-1].volume = 200
    market.cache.set_prices("yahoo_finance", "XYZ", prices[-367:])
    market.providers = [SimpleNamespace(name="yahoo_finance", prices=lambda sym, start, end: [
        row for row in prices if start <= row.date <= end])]
    monkeypatch.setattr(main, "hub", lambda: market)
    monkeypatch.setattr(main, "local_store", SimpleNamespace(price_history=lambda *args: []))
    short, long = [main.security_history("XYZ", "NYSE", period=p, level_periods="1y") for p in ("1m", "5y")]
    assert len(short["points"]) == 32
    assert len(short["overlay_history"]) == 199
    assert short["overlay_history"] == [
        {"date": row.date.isoformat(), "price": row.adjusted_close, "open": row.open, "high": row.high,
         "low": row.low, "close": row.close, "adjusted_close": row.adjusted_close, "volume": row.volume}
        for row in prices[-231:-32]
    ]
    assert long["overlay_history"] == []
    assert short["technical_signals"] == long["technical_signals"]
    assert short["technical_signals"]["confirmed_breakout"]["triggered"]
    assert short["support_resistance"]["1y"]["previous_resistance"]["price"] == 120


@pytest.mark.parametrize("stale_days", [14, 61])
@pytest.mark.parametrize("cached_current", [True, False])
def test_long_overlay_keeps_recent_view_when_other_provider_is_stale(monkeypatch, tmp_path, stale_days, cached_current):

    today = date.today()
    current = [Ohlcv(today - timedelta(days=n), 20, 20, 20, 20, 20, 100) for n in range(40, -1, -1)]
    old = [Ohlcv(today - timedelta(days=n), 10, 10, 10, 10, 10, 100) for n in range(480, stale_days - 1, -1)]
    market = object.__new__(MarketDataHub)
    market.cache = SqliteCache(tmp_path / "chart.sqlite3", ttl_hours=24)
    market.cache.set_prices("first", "XYZ", current if cached_current else old)
    market.providers = [SimpleNamespace(name="first", prices=lambda *args: []),
                        SimpleNamespace(name="second", prices=lambda *args: old if cached_current else current)]
    monkeypatch.setattr(main, "hub", lambda: market)
    monkeypatch.setattr(main, "local_store", SimpleNamespace(price_history=lambda *args: []))
    for _ in range(2):  # On the second request both series are cached.
        result = main.security_history("XYZ", "NYSE", period="1m", level_periods="5y")
        assert len(result["points"]) == 32
        assert all(point["price"] == 20 for point in result["points"])
        assert result["coverage"]["limited"] is False
        assert result["level_coverage"]["5y"]["limited"] is True


def test_one_year_chart_reuses_earlier_cached_candles_without_extending_signals(monkeypatch):
    today = date.today()
    start = main.chart_period_start("1y", today)
    rows = [Ohlcv(today - timedelta(days=n), 10, 12, 9, 11, 10, 500) for n in range(430, -1, -1)]

    def cached(provider, symbol, first, end):
        return [r for r in rows if first <= r.date <= end]

    market = object.__new__(MarketDataHub)
    market.cache = SimpleNamespace(get_prices=cached)
    market.providers = [SimpleNamespace(name="yahoo_finance", prices=lambda *a, **k: pytest.fail("unexpected provider request"))]
    monkeypatch.setattr(main, "hub", lambda: market)
    monkeypatch.setattr(main, "local_store", SimpleNamespace(price_history=lambda *a: []))
    result = main.security_history("ABC", "NYSE", period="1y")
    assert result["points"][0]["date"] == start.isoformat()
    assert len(result["overlay_history"]) == 45
    assert all(p["low"] == 9 and p["high"] == 12 and p["open"] == 10 for p in result["overlay_history"])
    original = main._security_history_response("ABC", "NYSE", "1y", "cached",
        [r for r in rows if r.date >= start], rows[-381:])
    for key in ("support_resistance", "technical_signals", "moving_averages", "volume"):
        assert result[key] == original[key]


@pytest.mark.parametrize("competitor_days", [365, 374, None])
def test_range_history_preserves_cache_choice_and_timeout_fallback(monkeypatch, tmp_path, competitor_days):

    today = date.today()
    cache = SqliteCache(tmp_path / "market.sqlite3", ttl_hours=1)
    market = object.__new__(MarketDataHub)
    market.cache = cache
    calls = []

    def timeout(symbol, start, end):
        calls.append(start)
        raise TimeoutError

    def saved(name, offsets, price):
        market.providers.append(SimpleNamespace(name=name, prices=timeout))
        cache.set_prices(name, "ABC", [
            Ohlcv(today - timedelta(days=n), price, price + 1, price - 1, price, price, 100)
            for n in offsets
        ])

    market.providers = []
    if competitor_days:
        saved("yahoo_finance", range(381), 100)
        # More total bars, but fewer within the requested history.
        saved("alpha_vantage", [*range(competitor_days + 1), *range(381, 411)], 200)
    else:
        saved("yahoo_finance", range(8, 411), 100)
    monkeypatch.setattr(main, "hub", lambda: market)
    monkeypatch.setattr(main, "local_store", SimpleNamespace(price_history=lambda *a: []))
    result = main.security_history("ABC", "NYSE", period="1y")
    assert calls == ([] if competitor_days else [today - timedelta(days=380)])
    assert len(result["overlay_history"]) == (15 if competitor_days else 45)
    assert {p["close"] for p in result["overlay_history"] + result["points"]} == {100}
