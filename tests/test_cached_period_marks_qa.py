"""Period equity from dated provider closes in a disposable, offline portfolio."""
from datetime import date, datetime, timezone
from io import BytesIO
import socket
from threading import Event
import time

import pytest
from pypdf import PdfReader

from app import main
from app.models import Ohlcv
from app.providers import AlphaVantageProvider, FmpProvider, MarketDataHub, ProviderError
from app.var_fx import load_fx_histories, save_fx_history
from test_account_cash_update_qa import cash_env
from test_account_performance import account, activity


OPEN = "2026-11-30"
END = "2026-12-04"
SYMBOL = "QACLOSE"
SCOPE = {"date_from": "2026-12-01", "date_to": END, "account_type": "dashboard_accounts"}


@pytest.fixture
def environment(cash_env, tmp_path, monkeypatch):
    store, client, owner = cash_env
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    market = MarketDataHub({"primary": "yahoo_finance", "fallback": ["financial_modeling_prep"],
                            "yahoo_finance": {"enabled": True}, "financial_modeling_prep": {"api_key": "fixture"}})
    live_calls = []

    def unexpected_live_prices(*args, **kwargs):
        live_calls.append("prices")
        raise AssertionError("Period reports must read retained market evidence")

    def unexpected_network(*args, **kwargs):
        live_calls.append("network")
        raise AssertionError("Isolated report requests must work offline")

    for provider in market.providers:
        monkeypatch.setattr(provider, "prices", unexpected_live_prices)
    def offline_fx(*_args):
        raise ProviderError("unavailable in stock price fixture")
    monkeypatch.setattr(market, "fx_history", offline_fx)
    monkeypatch.setattr(socket.socket, "connect", unexpected_network)
    monkeypatch.setattr(main, "hub", lambda: market)
    monkeypatch.setattr(main, "_portfolio_cache", None)
    monkeypatch.setattr(main, "_portfolio_refresh_failure", None)
    monkeypatch.setattr(main, "schedule_portfolio_refresh", lambda: False)

    class ReportClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 4, 12, tzinfo=tz)

    monkeypatch.setattr(main, "datetime", ReportClock)
    yield store, client, owner, market.cache
    assert live_calls == []


def trade(store, owner, *, symbol=SYMBOL, action="BUY", market="NYSE", price=10, day="2026-11-02"):
    return store.add_transaction({"account_db_id": owner["id"], "action": action, "symbol": symbol,
                                  "stock_market": market, "quantity": 10, "price_input": price,
                                  "trade_date": day, "asset_class": "EQUITY", "currency": owner["currency"]})


def retain(cache, observations, *, symbol=SYMBOL, provider="yahoo_finance"):
    # Deliberately unrelated adjusted close exposes accidental adjusted-price use.
    bars = [Ohlcv(date.fromisoformat(day), close, close, close, close, close * 0.5, 10)
            for day, close in observations]
    cache.set_prices(provider, symbol, bars)


def get(client, path, params=None):
    response = client.get(path, params=params)
    assert response.status_code == 200, response.text
    return response


def report(client, **scope):
    return get(client, "/api/local/report-view", {**SCOPE, **scope}).json()["report"]["performance"]


def card(client):
    return get(client, "/api/local/portfolio-card", {"period": "month"}).json()


def amounts(subject):
    return tuple(subject[key] for key in ("opening_value", "closing_value", "net_flows", "profit"))


def test_cached_boundary_equity_in_card_report_and_pdf(environment, monkeypatch):
    store, client, owner, cache = environment
    trade(store, owner)
    retain(cache, [(OPEN, 12), ("2026-12-02", 12.5), (END, 13)])
    actual = card(client)
    assert amounts(actual["total"]) == (1020, 1030, 0, 10)
    assert actual["total"]["return_percent"] == pytest.approx(100 * 10 / 1020)
    assert [p["value"] for p in actual["trend"]] == [1020, 1020, 1025, 1025, 1030]
    assert actual["total"] == report(client)["total"]

    response = get(client, "/api/local/reports.pdf", SCOPE)
    document = PdfReader(BytesIO(response.content))
    text = " ".join(" ".join(page.extract_text() for page in document.pages).split())
    assert "USD 1,020.00 USD 1,030.00 USD 0.00 USD 10.00 0.98%" in text

    # A valid warm aggregate can predate a correction to the underlying raw bars.
    payload = main.portfolio_payload(defer_enrichment=True)
    monkeypatch.setattr(main, "_portfolio_cache", {"signature": main.portfolio_cache_signature(),
                                                   "expires_at": time.time() + 300, "payload": payload})
    retain(cache, [(OPEN, 11), (END, 14)])
    assert amounts(report(client)["total"]) == (1010, 1040, 0, 30)
    assert amounts(card(client)["total"]) == (1010, 1040, 0, 30)
    assert store.price_history(SYMBOL, "NYSE") == []


def test_investment_period_backfills_fx_and_preserves_saved_rate(environment, monkeypatch):
    store, client, owner, _ = environment
    assert store.delete_account(owner["id"])
    account(store, "Dollar investment", 1000)
    account(store, "Shekel investment", 200, currency="ILS")
    account(store, "Bank balance", 90000, currency="ILS", type="Bank")
    linked = account(store, "Savings", 5000, currency="ILS", type="Long-Term Savings")
    store.save_fund({"account_id": linked["id"], "fund_name": "Savings fixture", "pension_id": "fixture", "amount": 5000})
    local = save_fx_history(store, {"currency": "USD", "source": "Recorded FX", "expected_revision": 0,
                                   "rates": [{"date": "2026-11-20", "rate": 3.7}, {"date": OPEN, "rate": 3.7}]})
    market = main.hub()
    calls = []

    def historical_fx(currency, start, end):
        calls.append((currency, start.isoformat(), end.isoformat()))
        return {"currency": currency, "source": "Fixture reference rates", "rates": [
            {"date": day, "rate": rate} for day, rate in (
                ("2026-10-30", 3.5), ("2026-11-06", 3.5), ("2026-11-13", 3.5),
                ("2026-11-20", 9.9), ("2026-11-27", 3.5),
            ) if start.isoformat() <= day <= end.isoformat()
        ]}

    monkeypatch.setattr(market, "fx_history", historical_fx)
    params = {"period": "custom", "date_from": "2026-11-01", "date_to": END}
    cached = get(client, "/api/local/portfolio-card", params).json()
    assert cached["historical_fx_missing"] is True
    assert "linked_fund_statements_required" not in cached["total"]["reasons"]
    assert calls == []
    updated = get(client, "/api/local/portfolio-card", {**params, "backfill": True}).json()
    assert amounts(updated["total"]) == pytest.approx((3700, 3900, 0, 200))
    assert updated["historical_fx_missing"] is False
    assert updated["fx_impact"]["amount"] == pytest.approx(200)
    assert next(row["value"] for row in updated["trend"] if row["date"] == "2026-11-20") == pytest.approx(3900)
    assert calls == [("USD", "2026-10-24", "2026-11-29")]
    assert load_fx_histories(store)["USD"] == local
    assert report(client, date_from="2026-11-01")["total"] == updated["total"]


def test_sold_listings_use_price_dates_and_local_evidence_precedence(environment):
    store, client, owner, cache = environment
    trade(store, owner)
    trade(store, owner, action="SELL", price=14, day="2026-12-03")
    assert store.holdings() == []
    retain(cache, [(OPEN, 12), ("2026-12-01", 12.5)])
    retain(cache, [("2026-12-01", 99), ("2026-12-02", 13)], provider="financial_modeling_prep")
    saved = store.save_price({"symbol": SYMBOL, "stock_market": "NYSE", "currency": "USD",
                              "price_date": OPEN, "price_input": 11.5, "source": "web_evidence"})
    result = card(client)
    assert amounts(result["total"]) == (1015, 1040, 0, 25)
    assert [p["value"] for p in result["trend"]] == [1015, 1025, 1030, 1040, 1040]
    assert amounts(report(client)["total"]) == (1015, 1040, 0, 25)
    store.delete_price(saved["id"])
    assert amounts(report(client)["total"]) == (1020, 1040, 0, 20)

    store.save_account_snapshot({"account_db_id": owner["id"], "snapshot_date": OPEN,
                                 "value": 1011, "source": "manual"})
    assert amounts(card(client)["total"]) == (1011, 1040, 0, 29)


def test_seven_calendar_day_boundary_and_no_lookahead(environment):
    store, client, owner, cache = environment
    trade(store, owner)
    retain(cache, [("2026-11-22", 11), (END, 13)])
    values = card(client)
    assert amounts(values["total"]) == (None, 1030, 0, None)
    assert [p["value"] for p in values["trend"]] == [None, None, None, None, 1030]
    assert "opening_history_missing" in values["total"]["reasons"]

    retain(cache, [("2026-11-23", 12)])
    values = card(client)
    assert [p["value"] for p in values["trend"]] == [1020, None, None, None, 1030]
    assert amounts(values["total"]) == (1020, 1030, 0, 10)
    assert amounts(report(client)["total"]) == (1020, 1030, 0, 10)


def test_card_backfills_a_missing_weekend_close_from_the_configured_feed(environment, monkeypatch):
    store, client, owner, cache = environment
    trade(store, owner)
    activity(store, owner, "deposit", 100, date(2026, 11, 29))
    retain(cache, [(END, 13)])
    yahoo = main.hub().providers[0]
    # Simulate the ordinary price refresh already having run today.
    monkeypatch.setattr(yahoo, "_refresh_slot", lambda *_: False)
    calls = []

    def chart(url, params, cache_key, *, force_refresh):
        calls.append((url, params))
        dates = [datetime(2026, 11, day, 16, tzinfo=timezone.utc).timestamp() for day in (20, 27, 30)]
        result = {"meta": {"symbol": SYMBOL, "currency": "USD", "exchangeName": "NYQ", "instrumentType": "EQUITY"},
                  "timestamp": dates, "indicators": {"quote": [{"close": [8, 12, 50]}],
                                                    "adjclose": [{"adjclose": [4, 6, 25]}]}}
        return {"chart": {"result": [result]}}

    monkeypatch.setattr(yahoo, "_get_json", chart)
    params = {**SCOPE, "period": "custom", "date_from": "2026-11-30"}
    saved = get(client, "/api/local/portfolio-card", params).json()
    assert amounts(saved["total"]) == (None, 1130, 0, None)
    assert saved["historical_prices_missing"] is True
    assert calls == []

    recovered = get(client, "/api/local/portfolio-card", {**params, "backfill": True}).json()
    assert recovered["opening_date"] == "2026-11-29"
    assert amounts(recovered["total"]) == (1120, 1130, 0, 10)
    assert recovered["historical_prices_missing"] is False
    assert len(calls) == 1
    assert [row.date.isoformat() for row in cache.get_prices("yahoo_finance", SYMBOL, date(2026, 11, 20), date(2026, 11, 30))] == ["2026-11-27"]
    assert store.price_history(SYMBOL, "NYSE") == []
    assert report(client, date_from="2026-11-30")["total"] == recovered["total"]


def test_overlapping_backfills_fetch_each_missing_boundary(environment, monkeypatch):
    store, client, owner, _ = environment
    trade(store, owner)
    market = main.hub()
    yahoo = market.providers[0]
    opening = date(2026, 11, 29)
    closing = date(2026, 12, 1)
    opening_saved = Event()
    backfill = market.backfill_valuation_closes

    def ordered(symbol, start, end, **listing):
        if end == closing:
            assert opening_saved.wait(timeout=5)
        backfill(symbol, start, end, **listing)
        if end == opening:
            opening_saved.set()

    def chart(*_args, **_kwargs):
        dates = [datetime(2026, month, day, 16, tzinfo=timezone.utc).timestamp() for month, day in ((11, 27), (12, 1))]
        result = {"meta": {"symbol": SYMBOL, "currency": "USD", "exchangeName": "NYQ", "instrumentType": "EQUITY"},
                  "timestamp": dates, "indicators": {"quote": [{"close": [12, 13]}]}}
        return {"chart": {"result": [result]}}

    monkeypatch.setattr(market, "backfill_valuation_closes", ordered)
    monkeypatch.setattr(yahoo, "_get_json", chart)
    params = {"period": "custom", "date_from": "2026-11-30", "date_to": closing.isoformat(), "backfill": True}
    result = get(client, "/api/local/portfolio-card", params).json()
    assert amounts(result["total"]) == (1020, 1030, 0, 10)


@pytest.mark.parametrize("adapter", [AlphaVantageProvider, FmpProvider])
@pytest.mark.parametrize(("symbol", "close"), [("WRONG", 99), (SYMBOL, True)])
def test_backfill_rejects_wrong_listing_or_boolean_before_caching(environment, monkeypatch, adapter, symbol, close):
    _, _, _, cache = environment
    market = main.hub()
    provider = adapter({"api_key": "fixture"}, cache)
    market.providers = [provider]
    cache.set_security_snapshot(provider.name, SYMBOL, "profile",
                                {"symbol": SYMBOL, "exchange": "NYSE", "currency": "USD"})
    if adapter is AlphaVantageProvider:
        data = {"Meta Data": {"2. Symbol": symbol}, "Time Series (Daily)": {
            OPEN: {"1. open": "10", "2. high": "12", "3. low": "9", "4. close": close,
                   "5. adjusted close": "10", "6. volume": "20"}}}
    else:
        data = [{"symbol": symbol, "date": OPEN, "open": 10, "high": 12, "low": 9, "close": close}]
    monkeypatch.setattr(provider, "_get_json", lambda *_args, **_kwargs: data)
    start, end = date.fromisoformat(OPEN), date.fromisoformat(END)
    market.backfill_valuation_closes(SYMBOL, start, end, stock_market="NYSE", currency="USD", asset_class="EQUITY")
    assert cache.get_prices(provider.name, SYMBOL, start, end) == []


def test_tase_uses_normalized_local_listing_and_refuses_bare_us_ticker(environment):
    store, client, _, cache = environment
    shekels = account(store, "ILS shares", 1000, currency="ILS")
    trade(store, shekels, price=1000, market="TASE")  # 1,000 agorot = ILS 10 per share
    retain(cache, [(OPEN, 50), (END, 90)])  # USD listing of the same ticker
    scoped = {"account_id": shekels["id"]}
    assert amounts(report(client, **scoped)["total"]) == (None, None, 0, None)

    retain(cache, [(OPEN, 12), (END, 13)], symbol=SYMBOL + ".TA")  # already in ILS
    assert amounts(report(client, **scoped)["total"]) == (1020, 1030, 0, 10)


@pytest.mark.parametrize("account_currency,profile", [
    ("EUR", {"currency": "USD"}),
    ("USD", {"currency": "CAD", "exchange": "NYSE"}),
    ("USD", {"currency": "USD", "exchange": "LSE"}),
])
def test_incompatible_listing_evidence_cannot_supply_a_boundary(environment, account_currency, profile):
    store, client, _, cache = environment
    owner = account(store, "Listing mismatch", 1000, currency=account_currency)
    trade(store, owner)
    retain(cache, [(OPEN, 12), (END, 13)])
    cache.set_security_snapshot("yahoo_finance", SYMBOL, "profile", profile)
    result = report(client, account_id=owner["id"])["total"]
    assert amounts(result) == (None, None, 0, None)
    assert set(result["reasons"]) == {"opening_history_missing", "closing_history_missing"}


@pytest.mark.parametrize("market,expected", [
    ("NYSE", (1020, 1030, 0, 10)),
    ("PRIVATE", (None, None, 0, None)),
])
def test_registered_share_with_and_without_a_public_listing(environment, market, expected):
    store, client, owner, cache = environment
    store.save_manual_security({"symbol": SYMBOL, "name": "QA registered stock", "stock_market": market,
                                "instrument_type": "STOCK", "currency": "USD", "location": "USA"})
    trade(store, owner, market=market)
    retain(cache, [(OPEN, 12), (END, 13)])
    assert amounts(report(client)["total"]) == expected
    assert amounts(card(client)["total"]) == expected


@pytest.mark.parametrize("saved_ticker", [SYMBOL, "QAALIAS"])
def test_registered_stock_accepts_history_under_primary_or_alternate_ticker(environment, saved_ticker):
    store, client, owner, cache = environment
    store.save_manual_security({"symbol": SYMBOL, "name": "QA stock with alternate ticker",
                                "secondary_symbol": "QAALIAS", "stock_market": "NYSE",
                                "instrument_type": "STOCK", "currency": "USD", "location": "USA"})
    trade(store, owner)
    retain(cache, [(OPEN, 12), (END, 13)], symbol=saved_ticker)
    cache.set_security_snapshot("yahoo_finance", saved_ticker, "profile",
                                {"symbol": saved_ticker, "exchange": "NYSE", "currency": "USD"})
    assert amounts(report(client)["total"]) == (1020, 1030, 0, 10)
