import time
from datetime import date, timedelta

import httpx
import pytest

from app.models import Ohlcv
from app import providers
from app.providers import FmpProvider, MarketDataHub, NasdaqQuoteProvider, SecCompanyFactsProvider, SqliteCache, YahooChartProvider


@pytest.fixture
def sec_issuer(monkeypatch, tmp_path):
    monkeypatch.setattr(providers, "data_dir", lambda: tmp_path)
    hub = MarketDataHub({"primary": "sec_company_facts", "fallback": []})
    hub.cache.set("sec:company-tickers", [{"ticker": "EX", "title": "Example", "cik_str": 1}])
    documents = {
        "submissions": {"cik": "0000000001", "sic": "1234"},
        "companyfacts": {"cik": 1, "facts": {
            "dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": [{"val": 42}]}}},
            "us-gaap": {"Revenues": {"units": {"USD": [{
                "start": "2024-01-01", "end": "2024-12-31", "filed": "2025-02-01",
                "form": "10-K", "fp": "FY", "val": 100,
            }]}}},
        }},
    }
    calls = []

    def respond(request):
        assert request.url.path.endswith("/CIK0000000001.json")
        kind = request.url.path.split("/")[-2]
        calls.append(kind)
        return httpx.Response(200, json=documents[kind])

    client = httpx.Client
    monkeypatch.setattr(providers.httpx, "Client", lambda **kw: client(transport=httpx.MockTransport(respond), **kw))
    return hub, documents, calls


@pytest.mark.parametrize("kind", ["companyfacts", "submissions"])
@pytest.mark.parametrize("entry", ["profile", "fundamentals", "recent"])
def test_sec_rejects_wrong_issuer_before_cache_write_and_recovers(sec_issuer, kind, entry):
    hub, documents, calls = sec_issuer
    provider = hub.providers[0]
    key = f"sec:{kind}:0000000001"
    if kind == "companyfacts":
        hub.cache.set("sec:submissions:0000000001", documents["submissions"])
    documents[kind]["cik"] = 2

    def read():
        if entry == "recent":
            return (provider.recent_company_facts("0000000001") if kind == "companyfacts"
                    else provider.recent_company_filings("EX")[1])
        return getattr(provider, entry)("EX")

    with pytest.raises(providers.ProviderError, match="issuer mismatch"):
        read()
    assert hub.cache.get(key) is None
    assert calls.count(kind) == 1
    documents[kind]["cik"] = "0000000001"
    assert read()
    assert hub.cache.get(key) == documents[kind]
    assert calls.count(kind) == 2


@pytest.mark.parametrize("kind", ["companyfacts", "submissions"])
def test_sec_rechecks_miskeyed_cached_documents_before_use(sec_issuer, kind):
    hub, documents, calls = sec_issuer
    provider = hub.providers[0]
    for name, document in documents.items():
        hub.cache.set(f"sec:{name}:0000000001", {**document, "cik": 2} if name == kind else document)
    documents["companyfacts"]["facts"]["dei"]["EntityCommonStockSharesOutstanding"]["units"]["shares"][0]["val"] = 55
    documents["submissions"]["sic"] = "5678"
    if kind == "companyfacts":
        assert provider.cached_fundamentals("EX") == {}
        assert provider.recent_company_facts("0000000001") == documents[kind]
        assert provider.profile("EX")["shares_outstanding"] == 55
    else:
        assert provider.recent_company_filings("EX")[1] == documents[kind]
        assert provider.profile("EX")["sic"] == "5678"
    assert calls == [kind]


@pytest.mark.parametrize("conflict", [{"cik": 2}, {"profile_source": "https://data.sec.gov/submissions/CIK0000000002.json"}])
def test_sec_rejects_conflicting_snapshots_for_cached_and_offline_views(sec_issuer, conflict):
    hub, documents, calls = sec_issuer
    provider = hub.providers[0]
    profile = {"cik": "0000000001", "shares_outstanding": 42, "exchange": "NYSE", **conflict}
    hub.cache.set_security_snapshot(provider.name, "EX", "profile", profile)
    reports = {"profile": profile, "fundamentals_parser_version": providers.SEC_FUNDAMENTALS_PARSER_VERSION,
               "income_statement": {"annualReports": [{"totalRevenue": 99}]}}
    for kind in ["fundamentals", "fundamentals_as_of:2025-03-01"]:
        hub.cache.set_security_snapshot(provider.name, "EX", kind, reports)
    assert hub.cached_profile("EX") == {}
    assert hub.cached_view().fundamentals("EX")[0] == {}
    assert not hub.cache.get_listing_snapshots("EX", [provider.name])
    assert calls == []
    documents["companyfacts"]["cik"] = 2
    assert hub.profile("EX")[0] == {}
    assert hub.fundamentals("EX")[0] == {}
    assert hub.fundamentals_as_of("EX", date(2025, 3, 1))[0] == {}
    assert hub.cache.get("sec:companyfacts:0000000001") is None


@pytest.mark.parametrize("kind", ["profile", "fundamentals", "fundamentals_as_of"])
def test_sec_reassignment_during_failed_refresh_cannot_resurrect_previous_issuer(sec_issuer, monkeypatch, kind):
    hub, documents, calls = sec_issuer
    now = time.time()
    monkeypatch.setattr(providers.time, "time", lambda: now)
    args = ("EX", date(2025, 3, 1)) if kind == "fundamentals_as_of" else ("EX",)
    read = getattr(hub, kind)
    assert read(*args)[0]
    now += 25 * 3600
    requests = []

    def respond(request):
        requests.append(request.url.path)
        if request.url.path.endswith("company_tickers.json"):
            return httpx.Response(200, json={"0": {"ticker": "EX", "cik_str": 2}})
        return httpx.Response(503)

    monkeypatch.setattr(httpx.MockTransport, "handle_request", lambda self, request: respond(request))
    assert read(*args)[0] == {}
    assert requests == ["/files/company_tickers.json", "/api/xbrl/companyfacts/CIK0000000002.json"]
    assert hub.cached_profile("EX") == {}
    assert hub.cached_view().fundamentals("EX")[0] == {}


@pytest.mark.parametrize("reader", ["ticker", "facts"])
def test_sec_ambiguous_symbol_cannot_replace_ticker_directory_or_feed_cached_views(sec_issuer, monkeypatch, reader):
    hub, documents, calls = sec_issuer
    now = time.time()
    monkeypatch.setattr(providers.time, "time", lambda: now)
    assert hub.profile("EX")[0] and hub.fundamentals("EX")[0]
    original = hub.cache.get("sec:company-tickers")
    ambiguous = [*original, {"ticker": "ex", "cik_str": "0000000002"}]
    now += 25 * 3600

    def respond(request):
        assert request.url.path.endswith("company_tickers.json")
        return httpx.Response(200, json=ambiguous)

    monkeypatch.setattr(httpx.MockTransport, "handle_request", lambda self, request: respond(request))
    with pytest.raises(providers.ProviderError, match="SEC ticker data unavailable"):
        if reader == "ticker":
            providers.SecCompanyTickerProvider({}, hub.cache).market_screener({"query": "EX"})
        else:
            hub.providers[0].profile("EX")
    assert hub.cache.get("sec:company-tickers") == original
    hub.cache.set("sec:company-tickers", ambiguous)
    assert hub.cached_profile("EX") == {}
    assert hub.cached_view().fundamentals("EX")[0] == {}
    assert hub.providers[0].cached_fundamentals("EX") == {}
    assert hub.profile("EX")[0] == {}


@pytest.mark.parametrize("bad", [{}, {"error": "temporary rate limit"}, {"message": "retry later"},
                                {"cik": 1, "error": "busy"}, {"filings": []}])
def test_sec_failed_submission_keeps_previous_metadata_and_allows_retry(sec_issuer, monkeypatch, bad):
    hub, documents, calls = sec_issuer
    provider = hub.providers[0]
    now = time.time()
    monkeypatch.setattr(providers.time, "time", lambda: now)
    key = "sec:submissions:0000000001"
    old = provider.recent_company_filings("EX")[1]
    now += 1801
    documents["submissions"] = bad
    with pytest.raises(providers.ProviderError, match="submissions unavailable"):
        provider.recent_company_filings("EX")
    assert hub.cache.get(key) == old
    documents["submissions"] = {"cik": 1, "sic": "5678"}
    assert provider.recent_company_filings("EX")[1] == documents["submissions"]
    hub.cache.set(key, bad)
    assert provider.recent_company_filings("EX")[1] == documents["submissions"]
    assert calls == ["submissions"] * 4


@pytest.mark.parametrize("units", [{}, {"USD": [{}]}, {"USD": []}])
def test_sec_empty_facts_do_not_displace_stale_observations(sec_issuer, monkeypatch, units):
    hub, documents, calls = sec_issuer
    provider = hub.providers[0]
    now = time.time()
    monkeypatch.setattr(providers.time, "time", lambda: now)
    cik = "0000000001"
    original = provider.recent_company_facts(cik)
    now += 1801
    documents["companyfacts"] = {"cik": 1, "facts": {"us-gaap": {"Revenues": {"units": units}}}}
    with pytest.raises(providers.ProviderError):
        provider.recent_company_facts(cik)
    assert hub.cache.get("sec:companyfacts:" + cik) == original
    documents["companyfacts"] = {**original, "error": "temporary"}
    with pytest.raises(providers.ProviderError):
        provider.recent_company_facts(cik)
    documents["companyfacts"] = original
    assert provider.recent_company_facts(cik) == original
    assert calls == ["companyfacts"] * 4


@pytest.mark.parametrize("expired", [False, True])
def test_sec_legacy_metadata_cannot_override_contradictory_submissions(sec_issuer, monkeypatch, expired):
    hub, _, calls = sec_issuer
    written = now = time.time()
    monkeypatch.setattr(providers.time, "time", lambda: now)
    hub.cache.set_security_snapshot("sec_company_facts", "EX", "profile", {
        "profile_source": "https://data.sec.gov/submissions/CIK0000000001.json", "sic": "1234"})
    hub.cache.set("sec:submissions:0000000001", {"cik": 2, "sic": "1234"})
    if expired:
        now += hub.cache.ttl_seconds + 1
    assert hub.cached_profile("EX") == {}
    now = written
    assert hub.cache.get("sec:submissions:0000000001") == {"cik": 2, "sic": "1234"}
    assert not calls


def test_sec_live_submission_refresh_requires_fresh_metadata_even_without_age_limit(sec_issuer, monkeypatch):
    hub, documents, calls = sec_issuer
    now = time.time()
    monkeypatch.setattr(providers.time, "time", lambda: now)
    cik = "0000000001"
    read = hub.providers[0]._company_submissions
    old = read(cik)
    now += hub.cache.ttl_seconds + 1
    documents["submissions"] = {"error": "temporary"}
    with pytest.raises(providers.ProviderError, match="submissions unavailable"):
        read(cik)
    assert hub.cache.get(f"sec:submissions:{cik}") == old
    documents["submissions"] = {"cik": 1, "sic": "5678"}
    assert read(cik) == documents["submissions"]
    assert calls == ["submissions"] * 3


@pytest.mark.parametrize("bad", [{"error": "temporary"}, {"cik": 2, "sic": "1234"}])
def test_sec_failed_refresh_preserves_expired_identity_conflict(sec_issuer, monkeypatch, bad):
    hub, documents, calls = sec_issuer
    now = time.time()
    monkeypatch.setattr(providers.time, "time", lambda: now)
    key = "sec:submissions:0000000001"
    conflict = {"cik": 2, "sic": "1234"}
    hub.cache.set(key, conflict)
    hub.cache.set_security_snapshot("sec_company_facts", "EX", "profile", {
        "profile_source": "https://data.sec.gov/submissions/CIK0000000001.json", "sic": "1234"})
    now += hub.cache.ttl_seconds + 1
    hub.cache.set("sec:company-tickers", [{"ticker": "EX", "cik_str": 1}])
    hub.cache.set("sec:companyfacts:0000000001", documents["companyfacts"])
    documents["submissions"] = bad
    assert hub.profile("EX")[0] == {}
    assert hub.cached_profile("EX") == {}
    assert hub.cache.get(key) == conflict
    assert hub.cache.get(key, require_fresh=True) is None
    documents["submissions"] = {"cik": 1, "sic": "5678"}
    assert hub.profile("EX")[0]["sic"] == "5678"
    assert calls == ["submissions", "submissions"]


def test_sec_secondary_symbol_cannot_supply_another_issuers_metadata_or_reports(sec_issuer, monkeypatch):
    hub, documents, calls = sec_issuer
    provider = hub.providers[0]
    hub.cache.set("sec:company-tickers", [{"ticker": "EX", "cik_str": 1}, {"ticker": "OTHER", "cik_str": 2}])
    primary = {"cik": "0000000001", "sic": "1234"}
    secondary = {"cik": "0000000002", "shares_outstanding": 42,
                 "shares_source": "https://data.sec.gov/api/xbrl/companyfacts/CIK0000000002.json"}
    for symbol, data in [("EX", primary), ("OTHER", secondary)]:
        hub.cache.set_security_snapshot(provider.name, symbol, "profile", data)
    reports = {"profile": secondary, "fundamentals_parser_version": providers.SEC_FUNDAMENTALS_PARSER_VERSION}
    for kind in ("fundamentals", "fundamentals_as_of:2025-03-01"):
        hub.cache.set_security_snapshot(provider.name, "OTHER", kind, reports)
    def failed(*args, **kwargs):
        raise httpx.ConnectError("offline")
    monkeypatch.setattr(httpx.MockTransport, "handle_request", failed)
    context = {"secondary_symbol": "OTHER"}
    assert hub.cached_profile("EX", **context) == primary
    assert hub.profile("EX", **context)[0] == primary
    assert not hub.cached_view().fundamentals("EX", **context)[0]
    assert not hub.fundamentals("EX", **context)[0]
    assert not hub.fundamentals_as_of("EX", date(2025, 3, 1), **context)[0]


def test_sec_legacy_profile_with_wrong_issuer_shares_is_never_reused(sec_issuer):
    hub, documents, calls = sec_issuer
    profile = {"cik": "0000000001", "shares_outstanding": 42}
    hub.cache.set_security_snapshot("sec_company_facts", "EX", "profile", profile)
    hub.cache.set("sec:companyfacts:0000000001", {**documents["companyfacts"], "cik": 2})
    assert hub.cached_profile("EX") == {}
    assert calls == []
    documents["companyfacts"]["facts"]["dei"]["EntityCommonStockSharesOutstanding"]["units"]["shares"][0]["val"] = 55
    assert hub.profile("EX")[0]["shares_outstanding"] == 55
    assert hub.cached_profile("EX")["shares_outstanding"] == 55


def test_sec_profile_and_industry_peers_use_cached_official_metadata(monkeypatch, tmp_path):
    cache = SqliteCache(tmp_path / "cache.sqlite3", ttl_hours=24)
    cache.set("sec:company-tickers", {
        "0": {"ticker": "BRKR", "title": "BRUKER CORP", "cik_str": 1109354},
        "1": {"ticker": "A", "title": "AGILENT", "cik_str": 1090872},
        "2": {"ticker": "OTHER", "title": "OTHER", "cik_str": 99},
    })
    cache.set("sec:companyfacts:0001109354", {"facts": {"dei": {
        "EntityCommonStockSharesOutstanding": {"units": {"shares": []}},
    }}})
    calls = []

    def respond(request):
        calls.append(request)
        if "/submissions/" in request.url.path:
            return httpx.Response(200, json={"sic": "3826", "sicDescription": "Laboratory Analytical Instruments", "exchanges": ["Nasdaq"]})
        assert request.url.params["SIC"] == "3826"
        return httpx.Response(200, text='''<feed xmlns="http://www.w3.org/2005/Atom">
          <entry><content><company-info><cik>1109354</cik></company-info></content></entry>
          <entry><content><company-info><cik>1090872</cik></company-info></content></entry>
          <entry><content><company-info><cik>9999</cik></company-info></content></entry>
        </feed>''')

    client = httpx.Client
    monkeypatch.setattr(providers.httpx, "Client", lambda **kwargs: client(transport=httpx.MockTransport(respond), **kwargs))
    provider = SecCompanyFactsProvider({}, cache)
    profile = provider.profile("BRKR")
    assert profile["industry"] == "Laboratory Analytical Instruments"
    assert profile["sic"] == "3826"
    assert profile["exchange"] == "Nasdaq"
    criteria = {"industry": profile["industry"], "sic": profile["sic"], "exclude_symbol": "BRKR", "limit": 6}
    peers = provider.market_screener(criteria)
    assert [row["symbol"] for row in peers] == ["A"]
    assert provider.profile("BRKR") == profile
    assert provider.market_screener(criteria) == peers
    assert len(calls) == 2


def test_sec_metadata_outage_preserves_financial_statements(monkeypatch, tmp_path):
    provider = SecCompanyFactsProvider({}, SqliteCache(tmp_path / "cache.sqlite3", ttl_hours=24))
    monkeypatch.setattr(provider, "_ticker_row", lambda symbol: {"cik": "0001109354", "title": "BRUKER CORP"})
    monkeypatch.setattr(provider, "_company_facts", lambda cik: {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": [{"fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-01", "start": "2025-01-01", "end": "2025-12-31", "val": 1000}]}}
    }}})

    def unavailable(cik):
        raise httpx.ConnectError("metadata temporarily unavailable")

    monkeypatch.setattr(provider, "_company_submissions", unavailable)
    report = provider.fundamentals("BRKR")
    assert report["profile"]["name"] == "BRUKER CORP"
    assert report["income_statement"]["annualReports"][0]["totalRevenue"] == 1000


def test_sqlite_cache_round_trips_and_reports_limit(tmp_path):
    cache = SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1)
    cache.set("quote:AAPL", {"symbol": "AAPL", "price": 200})

    assert cache.get("quote:AAPL") == {"symbol": "AAPL", "price": 200}
    status = cache.status()
    assert status["entries"] == 1
    assert status["max_mb"] == 1


def test_sqlite_cache_persists_daily_prices_and_checked_date(tmp_path):
    cache = SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1)
    rows = [
        Ohlcv(date=date(2026, 1, 2), open=10, high=11, low=9, close=10.5, adjusted_close=10.5, volume=1000),
        Ohlcv(date=date(2026, 1, 3), open=11, high=12, low=10, close=11.5, adjusted_close=11.5, volume=1200),
    ]

    cache.set_prices("provider", "aapl", rows)
    cache.set_prices_checked("provider", "AAPL", date(2026, 1, 4))

    cached = cache.get_prices("provider", "AAPL", date(2026, 1, 1), date(2026, 1, 5))
    assert [row.date for row in cached] == [date(2026, 1, 2), date(2026, 1, 3)]
    assert cache.price_bounds("provider", "AAPL") == (date(2026, 1, 2), date(2026, 1, 3))
    assert cache.get_prices_checked("provider", "AAPL") == date(2026, 1, 4)
    assert cache.status()["price_entries"] == 2


def test_sqlite_cache_persists_normalized_security_snapshots(tmp_path):
    path = tmp_path / "market-cache.sqlite3"
    cache = SqliteCache(path, ttl_hours=1, max_mb=1)
    cache.set_security_snapshot(
        "provider",
        "fdus",
        "fundamentals",
        {"income_statement": {"annualReports": [{"totalRevenue": 100, "netIncome": 20}]}},
    )

    reopened = SqliteCache(path, ttl_hours=1, max_mb=1)

    assert reopened.get_security_snapshot("provider", "FDUS", "fundamentals")["income_statement"]["annualReports"][0]["netIncome"] == 20
    assert reopened.status()["security_snapshots"] == 1
    assert reopened.status()["security_symbols"] == 1


def test_sqlite_cache_persists_company_logos_and_missing_results(tmp_path):
    path = tmp_path / "market-cache.sqlite3"
    cache = SqliteCache(path, ttl_hours=1, max_mb=1)
    cache.set_company_logo("aapl", "nasdaq", status="ready", mime_type="image/png", image=b"logo")
    cache.set_company_logo("unknown", "", status="missing")

    reopened = SqliteCache(path, ttl_hours=1, max_mb=1)

    assert reopened.get_company_logo("AAPL", "NASDAQ")["image"] == b"logo"
    assert reopened.get_company_logo("UNKNOWN")["status"] == "missing"
    assert reopened.status()["company_logos"] == 1
    assert reopened.status()["missing_company_logos"] == 1


def test_market_data_hub_uses_saved_security_history_when_provider_is_offline(monkeypatch, tmp_path):
    class SwitchableProvider:
        name = "switchable"
        offline = False

        def _check(self):
            if self.offline:
                raise ConnectionError("offline")

        def prices(self, symbol, from_date, to_date):
            self._check()
            return [Ohlcv(date=to_date, open=10, high=11, low=9, close=10, adjusted_close=10, volume=100)]

        def fundamentals(self, symbol):
            self._check()
            return {"income_statement": {"annualReports": [{"totalRevenue": 100, "netIncome": 20}]}}

        def dividends(self, symbol, force_refresh=False, to_date=None):
            self._check()
            return [{"date": "2026-06-01", "amount": 0.5}]

        def profile(self, symbol):
            self._check()
            return {"name": "Saved Corp", "sector": "Financial Services"}

        def quote(self, symbol):
            self._check()
            return {"symbol": symbol, "price": 10, "currency": "USD"}

        def fx(self, pair):
            self._check()
            return {"pair": pair, "rate": 3.2}

    monkeypatch.setattr(providers, "data_dir", lambda: tmp_path)
    hub = MarketDataHub({"primary": "frankfurter_fx", "fallback": [], "experimental_fallback": [], "cache_ttl_hours": 24}, {})
    hub.cache = SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1)
    provider = SwitchableProvider()
    hub.providers = [provider]
    from_date = date(2026, 1, 1)
    to_date = date(2026, 8, 1)

    assert hub.prices("FDUS", from_date, to_date)[0][-1].close == 10
    assert hub.fundamentals("FDUS")[0]["income_statement"]["annualReports"][0]["netIncome"] == 20
    assert hub.dividends("FDUS")[0][0]["amount"] == 0.5
    assert hub.profile("FDUS")[0]["sector"] == "Financial Services"
    assert hub.quote("FDUS")[0]["price"] == 10
    assert hub.fx("USD/ILS")[0]["rate"] == 3.2

    provider.offline = True

    saved_prices, price_status = hub.prices("FDUS", from_date, to_date)
    saved_fundamentals, fundamental_status = hub.fundamentals("FDUS")
    saved_dividends, dividend_status = hub.dividends("FDUS")
    saved_profile, profile_status = hub.profile("FDUS")
    saved_quote, quote_status = hub.quote("FDUS")
    saved_fx, fx_status = hub.fx("USD/ILS")

    assert saved_prices[-1].close == 10
    assert saved_fundamentals["income_statement"]["annualReports"][0]["totalRevenue"] == 100
    assert saved_dividends[0]["amount"] == 0.5
    assert saved_profile["name"] == "Saved Corp"
    assert saved_quote["price"] == 10
    assert saved_fx["rate"] == 3.2
    for status in [price_status, fundamental_status, dividend_status, profile_status, quote_status, fx_status]:
        assert "stale (saved local history; ConnectionError)" in status.values()


def test_live_provider_wins_over_earlier_saved_fallback(monkeypatch, tmp_path):
    class OfflineProvider:
        name = "offline"

        def fundamentals(self, symbol):
            raise ConnectionError("offline")

    class LiveProvider:
        name = "live"

        def fundamentals(self, symbol):
            return {"income_statement": {"annualReports": [{"totalRevenue": 200}]}}

    monkeypatch.setattr(providers, "data_dir", lambda: tmp_path)
    hub = MarketDataHub({"primary": "frankfurter_fx", "fallback": [], "experimental_fallback": [], "cache_ttl_hours": 24}, {})
    hub.cache = SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1)
    hub.cache.set_security_snapshot("offline", "FDUS", "fundamentals", {"income_statement": {"annualReports": [{"totalRevenue": 100}]}})
    hub.providers = [OfflineProvider(), LiveProvider()]

    data, status = hub.fundamentals("FDUS")

    assert data["income_statement"]["annualReports"][0]["totalRevenue"] == 200
    assert status["offline"].startswith("stale")
    assert status["live"] == "ok"


def test_market_data_hub_chooses_fuller_price_series(monkeypatch, tmp_path):
    class SparseProvider:
        name = "sparse"

        def prices(self, symbol, from_date, to_date):
            return [Ohlcv(date=to_date - timedelta(days=3), open=1, high=1, low=1, close=1, adjusted_close=1, volume=0)]

    class FullProvider:
        name = "full"

        def prices(self, symbol, from_date, to_date):
            return [
                Ohlcv(date=from_date + timedelta(days=idx), open=1, high=1, low=1, close=idx, adjusted_close=idx, volume=0)
                for idx in range(35)
            ]

    monkeypatch.setattr(providers, "data_dir", lambda: tmp_path)
    hub = MarketDataHub({"primary": "frankfurter_fx", "fallback": [], "experimental_fallback": [], "cache_ttl_hours": 24}, {})
    hub.providers = [SparseProvider(), FullProvider()]

    rows, status = hub.prices("ABC", date(2026, 1, 1), date(2026, 3, 1))

    assert len(rows) == 35
    assert status == {"sparse": "ok", "full": "ok"}


def test_market_data_hub_uses_yahoo_tase_secondary_symbol_when_primary_is_missing(monkeypatch, tmp_path):
    class YahooProvider:
        name = "yahoo_finance"

        def __init__(self):
            self.calls = []

        def prices(self, symbol, from_date, to_date):
            self.calls.append(symbol)
            if symbol == "1101534.TA":
                raise providers.ProviderError("symbol not found")
            return [Ohlcv(date=to_date, open=32, high=33, low=31, close=32.47, adjusted_close=32.47, volume=100)]

    monkeypatch.setattr(providers, "data_dir", lambda: tmp_path)
    hub = MarketDataHub({"primary": "frankfurter_fx", "fallback": [], "experimental_fallback": []}, {})
    provider = YahooProvider()
    hub.providers = [provider]

    rows, status = hub.prices(
        "1101534",
        date(2026, 8, 1),
        date(2026, 8, 14),
        secondary_symbol="CEL",
        stock_market="TASE",
    )

    assert provider.calls == ["1101534.TA", "CEL.TA"]
    assert rows[-1].close == 32.47
    assert status == {"yahoo_finance": "ok"}


def test_market_data_hub_does_not_use_secondary_when_yahoo_primary_succeeds(monkeypatch, tmp_path):
    class YahooProvider:
        name = "yahoo_finance"

        def __init__(self):
            self.calls = []

        def prices(self, symbol, from_date, to_date):
            self.calls.append(symbol)
            return [Ohlcv(date=to_date, open=10, high=11, low=9, close=10, adjusted_close=10, volume=100)]

    monkeypatch.setattr(providers, "data_dir", lambda: tmp_path)
    hub = MarketDataHub({"primary": "frankfurter_fx", "fallback": [], "experimental_fallback": []}, {})
    provider = YahooProvider()
    hub.providers = [provider]

    hub.prices(
        "PRIMARY",
        date(2026, 8, 1),
        date(2026, 8, 14),
        secondary_symbol="SECONDARY",
        stock_market="TASE",
    )

    assert provider.calls == ["PRIMARY.TA"]


def test_historical_cache_prefixes_do_not_expire(tmp_path):
    cache = SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=1, max_mb=1)
    cache.set("sec:companyfacts:0000000001", {"facts": {"ok": True}})
    with cache._connect() as conn:
        conn.execute("update cache set created_at = ? where key = ?", (time.time() - 7200, "sec:companyfacts:0000000001"))

    assert cache.get("sec:companyfacts:0000000001") == {"facts": {"ok": True}}


def test_market_screener_falls_back_to_sec_ticker_lookup(monkeypatch, tmp_path):
    class StubSecProvider:
        name = "sec_company_tickers"

        def __init__(self, config, cache):
            self.config = config
            self.cache = cache

        def market_screener(self, criteria):
            return [{"symbol": "CSCO", "name": "CISCO SYSTEMS, INC.", "price": None}]

    monkeypatch.setattr(providers, "SecCompanyTickerProvider", StubSecProvider)
    monkeypatch.setattr(providers, "data_dir", lambda: tmp_path)
    hub = MarketDataHub({"primary": "frankfurter_fx", "fallback": [], "experimental_fallback": [], "cache_ttl_hours": 24}, {})
    hub.cache = SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1)

    rows, status = hub.market_screener({"query": "CSCO"})

    assert status["sec_company_tickers"] == "ok"
    assert rows[0]["symbol"] == "CSCO"
    assert rows[0]["name"] == "CISCO SYSTEMS, INC."


def test_nasdaq_quote_provider_maps_public_stock_quote(monkeypatch, tmp_path):
    provider = NasdaqQuoteProvider({}, SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1))

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "data": {
                    "symbol": "CSCO",
                    "companyName": "Cisco Systems, Inc.",
                    "exchange": "NASDAQ-GS",
                    "isNasdaqListed": True,
                    "primaryData": {
                        "lastSalePrice": "$115.99",
                        "netChange": "+2.43",
                        "percentageChange": "+2.14%",
                        "lastTradeTimestamp": "Jul 30, 2026",
                    },
                }
            }

    class Client:
        def __init__(self, *args, **kwargs):
            self.kwargs = kwargs

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def get(self, url, params):
            assert url.endswith("/CSCO/info")
            assert params == {"assetclass": "stocks"}
            return Response()

    monkeypatch.setattr(providers.httpx, "Client", Client)

    quote = provider.quote("csco")

    assert quote["symbol"] == "CSCO"
    assert quote["price"] == 115.99
    assert quote["currency"] == "USD"
    assert quote["change"] == 2.43
    assert quote["changes_percentage"] == 2.14


def test_nasdaq_profile_maps_company_website_for_logo_discovery(monkeypatch, tmp_path):
    provider = NasdaqQuoteProvider({}, SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1))

    monkeypatch.setattr(
        provider,
        "_nasdaq_json",
        lambda url, params, cache_key: {
            "data": {
                "CompanyName": {"label": "Company Name", "value": "Fidus Investment Corporation"},
                "CompanyUrl": {"label": "Company Url", "value": "https://www.fdus.com"},
                "Industry": {"label": "Industry", "value": "Finance"},
                "Sector": {"label": "Sector", "value": "Finance"},
            }
        },
    )

    profile = provider.profile("fdus")

    assert profile["name"] == "Fidus Investment Corporation"
    assert profile["website"] == "https://www.fdus.com"
    assert profile["industry"] == "Finance"


def test_yahoo_summary_maps_fundamentals_and_profile(monkeypatch, tmp_path):
    provider = YahooChartProvider({}, SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1))

    def fake_get_json(url, params, cache_key, force_refresh=False):
        return {
            "quoteSummary": {
                "result": [
                    {
                        "incomeStatementHistory": {
                            "incomeStatementHistory": [
                                {"endDate": {"fmt": "2025-12-31"}, "totalRevenue": {"raw": 200}, "netIncome": {"raw": 20}},
                                {"endDate": {"fmt": "2024-12-31"}, "totalRevenue": {"raw": 100}, "netIncome": {"raw": 10}},
                            ]
                        },
                        "assetProfile": {"industry": "Medical Instruments", "sector": "Healthcare", "website": "https://www.bruker.com"},
                        "price": {"longName": "Bruker Corporation", "currency": {"raw": "ILA"}, "marketCap": {"raw": 1000}},
                    }
                ]
            }
        }

    monkeypatch.setattr(provider, "_get_json", fake_get_json)

    fundamentals = provider.fundamentals("BRKR")
    profile = provider.profile("BRKR")

    assert fundamentals["income_statement"]["annualReports"][0]["totalRevenue"] == 200
    assert fundamentals["income_statement"]["annualReports"][1]["netIncome"] == 10
    assert profile["industry"] == "Medical Instruments"
    assert profile["currency"] == "ILS"
    assert profile["market_cap"] == 1000
    assert profile["website"] == "https://www.bruker.com"


def test_yahoo_summary_stops_retrying_after_an_unauthorized_response(monkeypatch, tmp_path):
    provider = YahooChartProvider({}, SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1))
    calls = []

    def unauthorized(*_args, **_kwargs):
        calls.append(True)
        request = httpx.Request("GET", "https://query2.finance.yahoo.com/v10/finance/quoteSummary/TEST")
        response = httpx.Response(401, request=request)
        raise httpx.HTTPStatusError("Unauthorized", request=request, response=response)

    monkeypatch.setattr(provider, "_get_json", unauthorized)

    with pytest.raises(httpx.HTTPStatusError):
        provider.fundamentals("TEST")

    assert provider.profile("TEST")["name"] is None
    assert calls == [True]


def test_yahoo_summary_uses_saved_data_outside_its_refresh_window(monkeypatch, tmp_path):
    cache = SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1)
    cache.set_security_snapshot("yahoo_finance", "TEST", "summary", {"price": {"longName": "Cached company"}})
    provider = YahooChartProvider({}, cache)
    monkeypatch.setattr(provider, "_refresh_slot", lambda *_args: False)
    monkeypatch.setattr(provider, "_get_json", lambda *_args, **_kwargs: pytest.fail("Yahoo must not be queried outside its refresh window"))

    assert provider.profile("TEST")["name"] == "Cached company"


def test_fmp_profile_maps_logo_and_company_website(monkeypatch, tmp_path):
    provider = FmpProvider({"api_key": "test"}, SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1))
    monkeypatch.setattr(
        provider,
        "_get_json",
        lambda *args, **kwargs: [{
            "companyName": "Example Corp",
            "website": "https://example.com",
            "image": "https://cdn.example.com/logo.png",
        }],
    )

    profile = provider.profile("EXM")

    assert profile["website"] == "https://example.com"
    assert profile["logo_url"] == "https://cdn.example.com/logo.png"


def test_yahoo_normalizes_tase_agorot_prices_and_dividends_to_ils(monkeypatch, tmp_path):
    provider = YahooChartProvider({}, SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1))
    trading_day = date(2026, 8, 14)
    timestamp = int(time.mktime(trading_day.timetuple()))

    def fake_get_json(url, params, cache_key, force_refresh=False):
        return {
            "chart": {
                "result": [
                    {
                        "meta": {"currency": "ILA"},
                        "timestamp": [timestamp],
                        "indicators": {
                            "quote": [{"open": [3200], "high": [3300], "low": [3100], "close": [3247], "volume": [1234]}],
                            "adjclose": [{"adjclose": [3247]}],
                        },
                        "events": {"dividends": {"one": {"date": timestamp, "amount": 118.81}}},
                    }
                ]
            }
        }

    monkeypatch.setattr(provider, "_get_json", fake_get_json)

    prices = provider.prices("CEL.TA", trading_day, trading_day)
    dividends = provider.dividends("CEL.TA", force_refresh=True, to_date=trading_day)

    assert prices[0].open == 32
    assert prices[0].high == 33
    assert prices[0].low == 31
    assert prices[0].close == pytest.approx(32.47)
    assert prices[0].adjusted_close == pytest.approx(32.47)
    assert prices[0].volume == 1234
    assert dividends == [{"date": "2026-08-14", "amount": pytest.approx(1.1881)}]


def test_sec_company_facts_maps_net_income_revenue_and_shares(monkeypatch, tmp_path):
    provider = SecCompanyFactsProvider({}, SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1))
    monkeypatch.setattr(provider, "_company_submissions", lambda cik: {})

    monkeypatch.setattr(provider, "_ticker_row", lambda symbol: {"cik": "0000000001", "title": "Example Corp"})
    monkeypatch.setattr(
        provider,
        "_company_facts",
        lambda cik: {
            "facts": {
                "us-gaap": {
                    "Revenues": {
                        "units": {
                            "USD": [
                                {"fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-02-01", "start": "2024-01-01", "end": "2024-12-31", "val": 1000},
                                {"fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-01", "start": "2025-01-01", "end": "2025-12-31", "val": 1200},
                            ]
                        }
                    },
                    "NetIncomeLoss": {
                        "units": {
                            "USD": [
                                {"fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-02-01", "start": "2024-01-01", "end": "2024-12-31", "val": 100},
                                {"fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-01", "start": "2025-01-01", "end": "2025-12-31", "val": 180},
                            ]
                        }
                    },
                },
                "dei": {
                    "EntityCommonStockSharesOutstanding": {
                        "units": {
                            "shares": [
                                {"filed": "2026-02-01", "end": "2025-12-31", "val": 50000000}
                            ]
                        }
                    }
                },
            }
        },
    )

    fundamentals = provider.fundamentals("EXM")
    profile = provider.profile("EXM")

    assert fundamentals["income_statement"]["annualReports"][-1]["netIncome"] == 180
    assert fundamentals["income_statement"]["annualReports"][-1]["totalRevenue"] == 1200
    assert profile["shares_outstanding"] == 50000000


def test_sec_company_facts_maps_investment_company_income_as_revenue(monkeypatch, tmp_path):
    provider = SecCompanyFactsProvider({}, SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1))
    monkeypatch.setattr(provider, "_company_submissions", lambda cik: {})
    monkeypatch.setattr(provider, "_ticker_row", lambda symbol: {"cik": "0000000001", "title": "Investment Corp"})
    monkeypatch.setattr(
        provider,
        "_company_facts",
        lambda cik: {
            "facts": {
                "us-gaap": {
                    "GrossInvestmentIncomeOperating": {"units": {"USD": [
                        {"fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-01", "start": "2025-01-01", "end": "2025-12-31", "val": 125000000}
                    ]}},
                    "NetIncomeLoss": {"units": {"USD": [
                        {"fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-01", "start": "2025-01-01", "end": "2025-12-31", "val": 82000000}
                    ]}},
                },
                "dei": {},
            }
        },
    )

    reports = provider.fundamentals("FDUS")["income_statement"]["annualReports"]

    assert reports[-1]["totalRevenue"] == 125000000
    assert reports[-1]["netIncome"] == 82000000


@pytest.mark.parametrize(
    ("other_income_concept", "other_income"),
    [
        ("NoninterestIncome", 224_914_000),
        ("NonoperatingIncomeExpense", 109_653_000),
    ],
)
def test_sec_company_facts_derives_financial_revenue_from_net_interest_and_other_income(
    monkeypatch,
    tmp_path,
    other_income_concept,
    other_income,
):
    provider = SecCompanyFactsProvider({}, SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1))
    monkeypatch.setattr(provider, "_company_submissions", lambda cik: {})
    monkeypatch.setattr(provider, "_ticker_row", lambda symbol: {"cik": "0000000001", "title": "Financial Corp"})
    monkeypatch.setattr(
        provider,
        "_company_facts",
        lambda cik: {
            "facts": {
                "us-gaap": {
                    "InterestIncomeExpenseNet": {"units": {"USD": [
                        {"fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-03-01", "start": "2024-01-01", "end": "2024-12-31", "val": 40_305_000},
                        {"fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-03-01", "start": "2025-01-01", "end": "2025-12-31", "val": 59_885_000},
                    ]}},
                    other_income_concept: {"units": {"USD": [
                        {"fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-03-01", "start": "2024-01-01", "end": "2024-12-31", "val": 217_312_000},
                        {"fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-03-01", "start": "2025-01-01", "end": "2025-12-31", "val": other_income},
                    ]}},
                    "NetIncomeLoss": {"units": {"USD": [
                        {"fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-03-01", "start": "2024-01-01", "end": "2024-12-31", "val": 50_853_000},
                        {"fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-03-01", "start": "2025-01-01", "end": "2025-12-31", "val": 60_512_000},
                    ]}},
                },
                "dei": {},
            }
        },
    )

    reports = provider.fundamentals("FIN")["income_statement"]["annualReports"]

    assert reports[-2]["totalRevenue"] == 40_305_000 + 217_312_000
    assert reports[-1]["totalRevenue"] == 59_885_000 + other_income
    assert reports[-1]["netIncome"] == 60_512_000


def test_sec_company_facts_prefers_reported_revenue_over_financial_components(monkeypatch, tmp_path):
    provider = SecCompanyFactsProvider({}, SqliteCache(tmp_path / "market-cache.sqlite3", ttl_hours=24, max_mb=1))
    monkeypatch.setattr(provider, "_company_submissions", lambda cik: {})
    monkeypatch.setattr(provider, "_ticker_row", lambda symbol: {"cik": "0000000001", "title": "Example Corp"})
    monkeypatch.setattr(
        provider,
        "_company_facts",
        lambda cik: {
            "facts": {
                "us-gaap": {
                    "Revenues": {"units": {"USD": [
                        {"fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-01", "start": "2025-01-01", "end": "2025-12-31", "val": 500_000_000}
                    ]}},
                    "InterestIncomeExpenseNet": {"units": {"USD": [
                        {"fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-01", "start": "2025-01-01", "end": "2025-12-31", "val": 60_000_000}
                    ]}},
                    "NoninterestIncome": {"units": {"USD": [
                        {"fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-01", "start": "2025-01-01", "end": "2025-12-31", "val": 225_000_000}
                    ]}},
                },
                "dei": {},
            }
        },
    )

    reports = provider.fundamentals("EXM")["income_statement"]["annualReports"]

    assert reports[-1]["totalRevenue"] == 500_000_000


def test_sec_company_facts_as_of_uses_filing_available_at_historical_cutoff(monkeypatch, tmp_path):
    provider = SecCompanyFactsProvider({}, SqliteCache(tmp_path / "cache.sqlite3", ttl_hours=24))
    monkeypatch.setattr(provider, "_company_submissions", lambda cik: {})
    monkeypatch.setattr(provider, "_ticker_row", lambda symbol: {"ticker": symbol, "cik": "0000000001", "title": "Example"})
    monkeypatch.setattr(
        provider,
        "_company_facts",
        lambda cik: {
            "facts": {
                "us-gaap": {
                    "Revenues": {"units": {"USD": [
                        {"fy": 2023, "fp": "FY", "form": "10-K", "filed": "2023-09-01", "start": "2022-07-31", "end": "2023-07-29", "val": 100},
                        {"fy": 2024, "fp": "FY", "form": "10-K", "filed": "2024-09-01", "start": "2022-07-31", "end": "2023-07-29", "val": 101},
                        {"fy": 2024, "fp": "FY", "form": "10-K", "filed": "2024-09-01", "start": "2023-07-30", "end": "2024-07-27", "val": 120},
                    ]}},
                    "NetIncomeLoss": {"units": {"USD": [
                        {"fy": 2023, "fp": "FY", "form": "10-K", "filed": "2023-09-01", "start": "2022-07-31", "end": "2023-07-29", "val": 10},
                        {"fy": 2024, "fp": "FY", "form": "10-K", "filed": "2024-09-01", "start": "2023-07-30", "end": "2024-07-27", "val": 12},
                    ]}},
                },
                "dei": {},
            }
        },
    )

    reports = provider.fundamentals_as_of("EXM", date(2024, 8, 5))["income_statement"]["annualReports"]

    assert reports == [{
        "fiscalDateEnding": "2023-07-29", "periodStart": "2022-07-31", "reportedCurrency": "USD",
        "accountingStandard": "US-GAAP",
        "totalRevenue": 100.0, "firstFilingDate": "2023-09-01", "filingDate": "2023-09-01", "netIncome": 10.0,
    }]


def test_cache_readers_retain_saved_evidence_during_exclusive_writer(tmp_path):
    import sqlite3
    path = tmp_path / 'concurrent.sqlite3'
    cache = SqliteCache(path, ttl_hours=24)
    original = {'name': 'Synthetic Legal Issuer', 'country': 'US', 'observed_at': '2026-11-01'}
    cache.set_security_snapshot('provider', 'QA', 'profile', original)
    with sqlite3.connect(path) as writer:
        writer.execute('begin exclusive')
        writer.execute("update security_snapshot set value = '{}' where symbol = 'QA'")
        try:
            assert cache.get_security_snapshot('provider', 'QA', 'profile') == original
            reopened = SqliteCache(path, ttl_hours=24)
            assert reopened.get_security_snapshot('provider', 'QA', 'profile') == original
        finally:
            writer.rollback()
    assert cache.get_security_snapshot('provider', 'QA', 'profile') == original


def test_cache_migrates_delete_journal_without_losing_saved_evidence(tmp_path):
    import sqlite3
    path = tmp_path / 'legacy-cache.sqlite3'
    with sqlite3.connect(path) as legacy:
        legacy.execute('pragma journal_mode=delete')
        legacy.execute('create table cache (key text primary key, created_at real not null, value text not null)')
        legacy.execute('insert into cache values (?, ?, ?)', ('quote:QA', time.time(), '{"value": 12}'))
    cache = SqliteCache(path, ttl_hours=24)
    assert cache.get('quote:QA') == {'value': 12}
    with sqlite3.connect(path) as observed:
        assert observed.execute('pragma journal_mode').fetchone()[0] == 'wal'


def test_parallel_cache_publishers_preserve_all_security_snapshots(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    path = tmp_path / 'parallel-cache.sqlite3'
    cache = SqliteCache(path, ttl_hours=24)
    ready = Barrier(5)
    def publish(number):
        worker = SqliteCache(path, ttl_hours=24)
        ready.wait(timeout=5)
        worker.set_security_snapshot('provider', f'QA{number}', 'profile', {'name': f'Issuer {number}'})
    with ThreadPoolExecutor(max_workers=5) as workers:
        list(workers.map(publish, range(5)))
    assert [cache.get_security_snapshot('provider', f'QA{n}', 'profile') for n in range(5)] == [
        {'name': f'Issuer {n}'} for n in range(5)]
