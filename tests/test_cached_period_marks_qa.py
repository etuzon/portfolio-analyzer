"""Period equity from dated provider closes in a disposable, offline portfolio."""
from datetime import date, datetime
from io import BytesIO
import socket
import time

import pytest
from pypdf import PdfReader

from app import main
from app.models import Ohlcv
from app.providers import MarketDataHub
from test_account_cash_update_qa import cash_env
from test_account_performance import account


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
