"""Monthly review regressions using two disposable databases and no model calls."""
from datetime import date
from pathlib import Path
from uuid import uuid4

import pytest

from app.local_portfolio import LocalPortfolioStore
from app.models import Ohlcv
from app.providers import SqliteCache


SCRIPTS = Path(__file__).resolve().parents[1] / ".agents/skills/monthly-portfolio-review/scripts"


def test_windows_share_completed_leap_month_end(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    from run_review import periods

    assert periods(date(2024, 3, 17)) == (date(2024, 2, 29), {
        1: date(2024, 2, 1), 6: date(2023, 9, 1),
        12: date(2023, 3, 1), 24: date(2022, 3, 1),
    })


@pytest.fixture
def portfolio(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    from evidence import collect

    ledger = LocalPortfolioStore(tmp_path / "data/local-portfolio.sqlite3")
    cache = SqliteCache(tmp_path / "data/market-cache.sqlite3", ttl_hours=24)
    for name in ["first", "second"]:
        ledger.save_account({"id": name, "account_id": name, "type": "Investment", "location": "USA",
                             "currency": "USD", "initial_cash": 1000, "created_at": "2024-01-01",
                             "persons": [{"name": "Test Owner", "birth_date": "01/01/1980"}]})

    def review():
        return collect(tmp_path, date(2025, 10, 31), [date(2025, 10, 1)])

    return ledger, cache, review


def test_yahoo_price_requires_matching_listing_evidence_at_boundary(portfolio):
    ledger, cache, review = portfolio
    for symbol, venue, currency in [("VALID", "NasdaqGS", "USD"), ("WRONG", "LSE", "GBP")]:
        ledger.add_transaction({"account_db_id": "first", "symbol": symbol, "stock_market": "YAHOO",
                                "action": "BUY", "quantity": 2, "price_input": 12, "asset_class": "STOCK",
                                "location": "USA", "currency": "USD", "trade_date": "2025-09-15"})
        prices = [Ohlcv(day, px, px, px, px, px, 100) for day, px in
                  [(date(2025, 9, 30), 12), (date(2025, 10, 31), 16), (date(2025, 11, 1), 99)]]
        cache.set_prices("yahoo_finance", symbol, prices)
        cache.set_security_snapshot("yahoo_finance", symbol, "profile", {
            "exchange": venue, "currency": currency, "instrument_type": "EQUITY",
        })
    with cache._connect() as conn:
        conn.execute("update security_snapshot set updated_at=strftime('%s','2025-09-15')")
    data = review()
    symbols = {row["id"]: row["symbol"] for row in data["instruments"]}
    positions = {symbols[p["instrument"]]: p for p in data["windows"][0]["positions"]}
    assert positions["VALID"]["price_pnl"] == 8
    assert positions["WRONG"]["opening_mark"] is None
    assert positions["WRONG"]["closing_mark"] is None
    assert positions["WRONG"]["price_pnl"] is None


def test_daily_mixed_currency_snapshot_cannot_be_used_as_a_statement(portfolio):
    ledger, _, review = portfolio
    ledger.add_transaction({"account_db_id": "first", "symbol": "FOREIGN", "stock_market": "NYSE",
                            "action": "BUY", "currency": "EUR", "quantity": 2,
                            "price_input": 10, "trade_date": "2025-09-15"})
    for account, source in [("first", "daily"), ("second", "manual")]:
        ledger.save_account_snapshot({"account_db_id": account, "source": source,
                                      "snapshot_date": "2025-10-31", "value": 320, "cash": 10})
    snapshots = {s["source"]: s for a in review()["windows"][0]["accounts"] if (s := a["closing_snapshot"])}
    assert snapshots["daily"]["quality"] == "mixed_transaction_currencies"
    assert snapshots["daily"]["cash"] is None and snapshots["daily"]["value"] is None
    assert (snapshots["manual"]["currency"], snapshots["manual"]["value"], snapshots["manual"]["cash"]) == ("USD", 320, 10)


def test_equal_external_flows_and_paired_transfer_remain_distinct(portfolio):
    ledger, _, review = portfolio
    def activity(account, action, **other):
        ledger.update_account_cash(account, {"action": action, "amount": 20, "date": "2025-10-06",
                                   "request_id": str(uuid4()), "cash_revision": ledger.account_cash_balance(account)["cash_revision"],
                                   **other})
    activity("first", "transfer", to_account_id="second", to_cash_revision=ledger.account_cash_balance("second")["cash_revision"])
    activity("first", "external_out")
    activity("second", "external_in")
    flows = {event["cash_class"]: event for event in review()["transactions"]}
    assert set(flows) == {"transfer", "transfer_in", "external_out", "external_in"}
    outbound, inbound = flows["transfer"], flows["transfer_in"]
    assert outbound["transfer_ref"] == inbound["transfer_ref"] and outbound["transfer_ref"]
    assert outbound["transfer_status"] == inbound["transfer_status"] == "paired"
    assert (outbound["counterparty_account"], inbound["counterparty_account"]) == (inbound["account"], outbound["account"])
    assert "transfer_ref" not in flows["external_in"] and "transfer_ref" not in flows["external_out"]
