from datetime import date, datetime
from uuid import uuid4

import pytest

from app import local_portfolio, main
from app.local_portfolio import CashBalanceError, LocalPortfolioStore, to_dict
from app.metrics import price_range_metrics
from app.models import Ohlcv
from app.var_fx import save_fx_history


START = date(2025, 1, 1)
MID = date(2025, 1, 5)
END = date(2025, 1, 10)


@pytest.fixture
def store(tmp_path):
    return LocalPortfolioStore(tmp_path / "portfolio.sqlite3")


def account(store, name, cash, currency="USD", **fields):
    return store.save_account({"account_id": name, "management_company": "Test broker",
                               "location": "Israel" if currency == "ILS" else "USA",
                               "currency": currency, "initial_cash": cash, "created_at": "2024-01-01",
                               "persons": [{"name": "Test Owner", "birth_date": "01/01/1980"}], **fields})


def cash_request(store, owner, **fields):
    context = store.account_cash_balance(owner["id"])
    return {"cash_revision": context["cash_revision"], "request_id": str(uuid4()), **fields}


def activity(store, owner, action, amount, day=MID, **fields):
    return store.update_account_cash(owner["id"], cash_request(
        store, owner, action=action, amount=amount, date=day.isoformat(), **fields,
    ))


def price(store, day, amount, currency="USD"):
    store.save_price({"symbol": "ABC", "stock_market": "NYSE", "asset_class": "EQUITY",
                      "location": "USA", "currency": currency, "price_date": day, "price_input": amount})


def performance(store, *, valuation_items=None, **filters):
    return store.reports({**filters, "performance_from": START, "performance_to": END},
                         valuation_items=valuation_items)["performance"]


def test_imported_account_carries_recorded_cash_with_later_ledger_movements(store, monkeypatch):
    class CashClock(datetime):
        day = 20

        @classmethod
        def now(cls, tz=None):
            return cls(2024, 12, cls.day, 15, tzinfo=tz)

    owner = account(store, "Imported shares", 900)
    store.add_transaction({"account_db_id": owner["id"], "action": "ADD", "symbol": "ABC",
                           "stock_market": "NYSE", "quantity": 10, "price_input": 10,
                           "trade_date": "2024-12-18", "source": "external_import"})
    monkeypatch.setattr(local_portfolio, "datetime", CashClock)
    activity(store, owner, "deposit", 25, date(2024, 12, 20))
    store.update_account_cash(owner["id"], cash_request(store, owner, target_cash=100))
    activity(store, owner, "fee", 5, date(2024, 12, 20))
    monkeypatch.undo()
    activity(store, owner, "deposit", 30)
    price(store, "2024-12-31", 12)
    price(store, END, 13)
    total = performance(store)["total"]
    assert (total["opening_value"], total["closing_value"], total["net_flows"], total["profit"]) == (215, 255, 30, 10)
    assert total["carried_cash_balance"] is True
    assert store.portfolio_card("month", END, [], cached_dividends=None)["total"] == total


def test_cash_only_source_import_does_not_backdate_latest_balance(store):
    owner = account(store, "Cash account", 50)
    sync = store.import_external([], [{"account": "Cash account", "currency": "USD", "cash": 999}])
    assert sync["account_cash_updated"] == 1
    assert store.account_cash_balance(owner["id"])["cash"] == 999
    result = performance(store)["total"]
    assert result["opening_value"] is None
    assert "missing_dated_cash_balance" in result["reasons"]


def test_manual_bond_price_carries_at_saved_face_value_units(store):
    owner = account(store, "Bond", 1000)
    listing = {"symbol": "TESTBOND", "stock_market": "OTC", "asset_class": "BOND",
               "location": "USA", "currency": "USD"}
    store.add_transaction({**listing, "account_db_id": owner["id"], "action": "BUY", "quantity": 1000,
                           "price_input": 99, "trade_date": "2024-11-28"})
    for day, quote, source in (("2024-12-01", 97.591, "manual"), ("2024-12-05", 105, "external_import"),
                               ("2024-12-29", 104, "source_import"), ("2025-01-02", 98, "api_evidence"),
                               ("2025-01-11", 250, "manual")):
        store.save_price({**listing, "price_date": day, "price_input": quote, "source": source})
    total = performance(store)["total"]
    assert (total["opening_value"], total["closing_value"], total["profit"]) == pytest.approx((1050, 990, -60))
    assert total["oldest_carried_price_date"] == "2025-01-02"

    # Without a recent dated source quote, the older explicit price can carry
    # across the opening date, while the import-time holding estimate cannot.
    imported_price = next(row for row in store.price_history("TESTBOND", "OTC") if row["source"] == "source_import")
    store.delete_price(imported_price["id"])
    total = performance(store)["total"]
    assert (total["opening_value"], total["closing_value"], total["profit"]) == pytest.approx((985.91, 990, 4.09))
    assert total["oldest_carried_price_date"] == "2024-12-01"
    assert store.portfolio_card("month", END, [], cached_dividends=None)["total"] == total


def test_saved_bond_mark_is_not_carried_across_its_maturity(store):
    owner = account(store, "Maturing bond", 1000)
    listing = {"symbol": "MATBOND", "stock_market": "OTC", "asset_class": "BOND",
               "location": "USA", "currency": "USD"}
    store.add_transaction({**listing, "account_db_id": owner["id"], "action": "BUY", "quantity": 1000,
                           "price_input": 95, "trade_date": "2024-11-28", "maturity_date": "2025-01-05"})
    store.save_price({**listing, "price_date": "2025-01-03", "price_input": 99})
    total = performance(store)["total"]
    assert total["closing_value"] is None
    assert "matured_security_needs_value" in total["reasons"]


def test_manual_bond_mark_with_wrong_price_units_is_unavailable(store):
    owner = account(store, "Bond with mismatched mark", 1000)
    listing = {"symbol": "WRONGUNITS", "stock_market": "OTC", "asset_class": "BOND", "currency": "USD"}
    store.add_transaction({**listing, "account_db_id": owner["id"], "action": "ADD", "quantity": 1000,
                           "location": "USA", "price_input": 95, "trade_date": "2024-11-28"})
    store.save_price({**listing, "location": "United Kingdom", "price_date": "2024-12-01", "price_input": 97.591})
    total = performance(store)["total"]
    assert (total["opening_value"], total["closing_value"], total["profit"]) == (None, None, None)


def test_manual_bond_purchase_supplies_estimated_mark_until_saved_quote(store):
    owner = account(store, "Purchased bond", 1000)
    listing = {"symbol": "FILLBOND", "stock_market": "OTC", "asset_class": "BOND",
               "currency": "USD", "location": "USA"}
    store.add_transaction({**listing, "account_db_id": owner["id"], "action": "BUY", "quantity": 1000,
                           "price_input": 97.591, "trade_date": MID.isoformat()})
    estimated = performance(store)["total"]
    assert (estimated["opening_value"], estimated["closing_value"], estimated["profit"]) == pytest.approx((1000, 1000, 0))
    assert estimated["oldest_bond_purchase_price_date"] == MID.isoformat()
    assert store.portfolio_card("month", END, [], cached_dividends=None)["total"] == estimated
    assert store.price_history("FILLBOND", "OTC") == []

    store.save_price({**listing, "price_input": 89, "price_date": "2024-12-31"})
    older_quote = performance(store)["total"]
    assert older_quote["profit"] == pytest.approx(-85.91)
    assert older_quote["oldest_carried_price_date"] == "2024-12-31"
    assert "oldest_bond_purchase_price_date" not in older_quote

    store.save_price({**listing, "price_input": 98, "price_date": MID.isoformat()})
    observed = performance(store)["total"]
    assert observed["profit"] == pytest.approx(4.09)
    assert observed["oldest_carried_price_date"] == MID.isoformat()
    assert "oldest_bond_purchase_price_date" not in observed


def test_dated_imported_buy_order_supplies_bond_estimate_without_changing_cash(store, monkeypatch):
    class CashClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2024, 12, 20, 15, tzinfo=tz)

    owner = account(store, "Imported bond", 900)
    listing = {"symbol": "ORDERBOND", "stock_market": "MANUAL", "asset_class": "BOND",
               "currency": "USD", "location": "USA"}
    store.add_transaction({**listing, "account_db_id": owner["id"], "action": "ADD", "quantity": 1000,
                           "price_input": 70.4055, "trade_date": "2024-12-18", "source": "external_import",
                           "comments": "Imported source BUY"})
    monkeypatch.setattr(local_portfolio, "datetime", CashClock)
    store.update_account_cash(owner["id"], cash_request(store, owner, target_cash=100))
    estimated = performance(store)["total"]
    assert (estimated["opening_value"], estimated["closing_value"], estimated["profit"]) == pytest.approx((804.055, 804.055, 0))
    assert estimated["oldest_imported_bond_price_date"] == "2024-12-18"
    assert "oldest_bond_purchase_price_date" not in estimated
    assert store.account_cash_balance(owner["id"])["cash"] == 100


def test_profit_includes_trading_and_income_but_excludes_capital_movements(store):
    a = account(store, "A", 1000)
    b = account(store, "B", 400)
    store.add_transaction({"account_db_id": a["id"], "action": "BUY", "symbol": "ABC",
                           "stock_market": "NYSE", "quantity": 10, "price_input": 10,
                           "trade_date": "2024-12-31"})
    price(store, "2024-12-31", 10)
    price(store, END, 14)
    activity(store, a, "deposit", 200)
    activity(store, a, "transfer", 100, to_account_id=b["id"],
             to_cash_revision=store.account_cash_balance(b["id"])["cash_revision"])
    for action, amount in (("dividend", 15), ("interest", 5), ("tax", 4), ("fee", 6)):
        activity(store, a, action, amount)
    activity(store, b, "external_out", 50)
    report = performance(store)
    by_id = {row["account_id"]: row for row in report["accounts"]}
    assert (by_id[a["id"]]["profit"], by_id[a["id"]]["net_flows"]) == (50, 100)
    assert by_id[a["id"]]["return_percent"] == pytest.approx(50 / 1050 * 100)
    assert (by_id[b["id"]]["profit"], by_id[b["id"]]["net_flows"]) == (0, 50)
    assert (report["total"]["profit"], report["total"]["net_flows"]) == (50, 150)
    assert report["total"]["return_percent"] == pytest.approx(50 / 1475 * 100)
    assert performance(store, account_id=a["id"])["total"]["net_flows"] == 100
    assert [holding.holding.symbol for holding in store.holdings()] == ["ABC"]
    assert [row["action"] for row in store.list_account_cash_updates(b["id"])] == ["external_out", "transfer_in"]


def test_cross_currency_transfer_uses_both_dated_legs_and_retries(store):
    a = account(store, "A", 1000)
    b = account(store, "B", 0, "ILS")
    payload = cash_request(store, a, action="transfer", amount=100, date=MID.isoformat(),
                           to_account_id=b["id"], to_cash_revision=store.account_cash_balance(b["id"])["cash_revision"],
                           received_amount=1000)
    saved = store.update_account_cash(a["id"], payload)
    assert store.update_account_cash(a["id"], payload)["replayed"] is True
    with pytest.raises(CashBalanceError, match="request_id_conflict"):
        store.update_account_cash(a["id"], {**payload, "received_amount": 900})
    assert len(store.list_transactions()) == 2
    assert store.account_cash_balance(a["id"])["cash"] == 900
    assert store.account_cash_balance(b["id"])["cash"] == 1000
    assert saved["to_transaction_id"] == store.list_account_cash_updates(b["id"])[0]["id"]
    missing = performance(store)
    assert missing["total"]["profit"] is None
    assert "missing_historical_fx" in missing["total"]["reasons"]
    assert {item["currency"]: item["profit"] for item in missing["currency_totals"]} == {"ILS": 0, "USD": 0}
    save_fx_history(store, {"currency": "USD", "source": "Synthetic", "expected_revision": 0,
                            "rates": [{"date": d, "rate": 3.5} for d in ("2024-12-31", "2025-01-05", "2025-01-10")]})
    total = performance(store)["total"]
    assert (total["net_flows"], total["profit"], total["return_percent"]) == (650, 0, 0)


def test_transfer_stale_destination_or_failed_snapshot_leaves_both_ledgers_unchanged(store, monkeypatch):
    a, b = account(store, "A", 100), account(store, "B", 100)
    payload = cash_request(store, a, action="transfer", amount=20, date=MID.isoformat(),
                           to_account_id=b["id"], to_cash_revision="stale")
    with pytest.raises(CashBalanceError, match="transfer_cash_revision_conflict"):
        store.update_account_cash(a["id"], payload)
    assert store.list_transactions() == []
    payload["to_cash_revision"] = store.account_cash_balance(b["id"])["cash_revision"]

    def fail(*_):
        raise RuntimeError("snapshot failed")

    monkeypatch.setattr(store, "_refresh_transaction_snapshots", fail)
    with pytest.raises(RuntimeError, match="snapshot failed"):
        store.update_account_cash(a["id"], payload)
    assert store.list_transactions() == []


def test_legacy_reconciliation_can_be_classified_with_unchanged_cash(store):
    a = account(store, "A", 100)
    context = store.account_cash_balance(a["id"])
    today = date.fromisoformat(context["effective_date"])
    saved = store.update_account_cash(a["id"], cash_request(store, a, target_cash=80))
    filters = {"performance_from": today, "performance_to": today}
    def read():
        return store.reports(filters)["performance"]["total"]
    assert read()["reasons"] == ["unclassified_cash_adjustment"]
    entry = store.list_account_cash_updates(a["id"])[0]
    updated = store.classify_cash_update(a["id"], saved["transaction_id"],
                                         {"action": "tax", "note_revision": entry["note_revision"]})
    assert updated["classified_action"] == "tax"
    context = store.account_cash_balance(a["id"])
    assert context["cash"] == 80
    assert context["cash_revision"] == saved["cash_revision"]
    assert (read()["profit"], read()["return_percent"]) == (-20, -20)
    with pytest.raises(CashBalanceError, match="cash_note_revision_conflict"):
        store.classify_cash_update(a["id"], saved["transaction_id"],
                                   {"action": "withdrawal", "note_revision": entry["note_revision"]})
    store.classify_cash_update(a["id"], saved["transaction_id"],
                               {"action": "withdrawal", "note_revision": updated["note_revision"]})
    assert (read()["profit"], read()["net_flows"]) == (0, -20)


def test_linked_funds_require_saved_statements_for_period_performance(store):
    owner = account(store, "Statements", 0, type="Long-Term Savings")
    store.save_fund({"account_id": owner["id"], "fund_name": "Monthly savings", "pension_id": "test-fund", "amount": 1000})
    assert "linked_fund_statements_required" in performance(store)["total"]["reasons"]
    for day, value in (("2024-12-31", 1000), ("2025-01-10", 1200)):
        store.save_account_snapshot({"account_db_id": owner["id"], "snapshot_date": day,
                                     "value": value, "source": "manual"})
    assert performance(store)["total"]["profit"] == 200


def test_previous_calendar_year_uses_saved_statements_in_report_and_pdf(store, monkeypatch):
    owner = account(store, "Statements", 0)
    for day, value in (("2024-12-31", 1000), ("2025-12-31", 1200)):
        store.save_account_snapshot({"account_db_id": owner["id"], "snapshot_date": day,
                                     "value": value, "source": "manual"})
    activity(store, owner, "deposit", 100, START)
    store.delete_history_before(main.HISTORY_START_DATE, preserve_statements=True)
    monkeypatch.setattr(main, "local_store", store)
    monkeypatch.setattr(main, "_with_local_valuation", lambda reader: reader([]))
    filters = {"date_from": "01/01/2025", "date_to": "31/12/2025", "account_id": owner["id"]}
    view = main.local_report_view(**filters)
    assert [point["date"] for point in view["trend"]["accounts"][0]["points"]] == ["2025-12-31"]
    assert [point["snapshot_date"] for point in view["snapshots"]["items"]] == ["2025-12-31", "2024-12-31"]
    result = view["report"]["performance"]
    assert (result["opening_date"], result["date_to"], result["total"]["profit"]) == ("2024-12-31", "2025-12-31", 100)
    monkeypatch.setattr(main, "build_portfolio_report_pdf", lambda report, trend, **options:
                        b"%PDF-1.7" if report["performance"] == result else b"Incorrect")
    assert main.local_reports_pdf(**filters).body.startswith(b"%PDF-1.7")


def test_missing_or_wrong_currency_mark_does_not_fall_back_to_purchase_cost(store):
    owner = account(store, "Marks", 1000)
    store.add_transaction({"account_db_id": owner["id"], "action": "BUY", "symbol": "ABC",
                           "stock_market": "NYSE", "quantity": 10, "price_input": 10,
                           "trade_date": "2024-12-31"})
    price(store, "2024-12-31", 10)
    price(store, END, 50, currency="EUR")
    total = performance(store, valuation_items=[to_dict(item) for item in store.holdings()])["total"]
    assert total["opening_value"] == 1000
    assert total["closing_value"] is None
    assert total["profit"] is None
    assert total["reasons"] == ["closing_history_missing"]


def test_period_quote_uses_unadjusted_close_with_recorded_dividend(store):
    owner = account(store, "Marks", 1000)
    store.add_transaction({"account_db_id": owner["id"], "action": "BUY", "symbol": "ABC",
                           "stock_market": "NYSE", "quantity": 10, "price_input": 10,
                           "trade_date": "2024-12-31"})
    price(store, "2024-12-31", 10)
    activity(store, owner, "dividend", 10)
    items = [to_dict(item) for item in store.holdings()]
    items[0]["price_ranges"] = price_range_metrics([
        Ohlcv(date=END, open=9, high=9, low=9, close=9, adjusted_close=8, volume=100),
    ])
    total = performance(store, valuation_items=items)["total"]
    assert (total["opening_value"], total["closing_value"], total["profit"]) == (1000, 1000, 0)
