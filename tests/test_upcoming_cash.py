from datetime import date
from uuid import uuid4

import pytest

from app import account_loans
from app.local_portfolio import LocalPortfolioStore
from app.upcoming_cash import upcoming_cash_movements


@pytest.fixture
def portfolio(tmp_path, monkeypatch):
    monkeypatch.setattr(account_loans, "today", lambda: date(2026, 1, 1))
    store = LocalPortfolioStore(tmp_path / "portfolio.sqlite")
    accounts = [store.save_account({"type": "Investment", "location": "USA", "currency": "USD",
                                    "account_id": label, "persons": [{"name": "Synthetic", "birth_date": "01/01/1980"}]})
                for label in ("First", "Second")]
    return store, accounts


def loan(store, account):
    account_loans.AccountLoans(store).create({
        "request_id": str(uuid4()), "account_id": account["id"], "name": "Installment loan",
        "opening_mode": "existing", "opening_principal": 110, "start_date": "2026-01-01", "annual_rate": 0,
        "payment_frequency": "monthly", "first_payment_date": "2026-01-31", "payment_amount": 50,
    })


def trade(store, account, action, day, symbol, quantity):
    store.add_transaction({"account_db_id": account["id"], "symbol": symbol, "action": action,
                           "trade_date": day, "quantity": quantity, "currency": "USD", "location": "USA",
                           "stock_market": "NYSE", "asset_class": "EQUITY", "price_input": 10})


def bond_trade(store, account, symbol, day, maturity, quantity, action="BUY"):
    return store.add_transaction({"account_db_id": account["id"], "symbol": symbol, "action": action,
                                  "trade_date": day, "quantity": quantity, "currency": "USD", "location": "USA",
                                  "stock_market": "OTC", "asset_class": "BOND", "price_input": 97.59,
                                  "maturity_date": maturity})


def dividend(store, account, day, **details):
    return store.record_dividend_event({"account_db_id": account["id"], "symbol": "DIST", "stock_market": "NYSE",
                                        "event_date": day, "currency": "USD", "gross_amount": 20, "net_amount": 17,
                                        "source_key": str(uuid4()), "details": details}, due=False)


def test_scheduled_installments_respect_final_balance_and_do_not_post(portfolio):
    store, (first, second) = portfolio
    loan(store, first)
    loan(store, second)
    with store._connect() as conn:
        rows = upcoming_cash_movements(conn, [first], date(2026, 1, 1))
        assert upcoming_cash_movements(conn, [first], date(2026, 4, 1)) == []
    assert [(r["date"], r["amount"]) for r in rows] == [("2026-01-31", -50), ("2026-02-28", -50), ("2026-03-31", -10)]
    assert all(r["kind"] == "loan_payment" and r["amount_basis"] == "scheduled"
               and r["account_id"] == first["id"] and r["currency"] == "USD" for r in rows)
    assert store.list_transactions() == []


def test_next_three_combines_kinds_in_order_and_scopes_selected_accounts(portfolio):
    store, (first, second) = portfolio
    loan(store, first)
    dividend(store, first, "2025-12-20", payment_date="2026-01-05")
    dividend(store, first, "2026-01-02")  # A saved generic provider date may be the ex-date.
    dividend(store, second, "2026-01-02", payment_date="2026-01-02")
    bond_trade(store, first, "MATURED", "2024-12-01", "2025-01-20", 5)
    bond_trade(store, first, "SHORTBOND", "2025-12-01", "2026-01-02", 3, action="SHORT")
    bond_trade(store, second, "OTHERBOND", "2025-12-01", "2026-01-01", 9)
    bond_trade(store, first, "BOND", "2025-12-01", "2026-01-20", 3)
    with store._connect() as conn:
        rows = upcoming_cash_movements(conn, [first], date(2026, 1, 1))
        assert upcoming_cash_movements(conn, [], date(2026, 1, 1)) == []
    assert [(r["date"], r["kind"], r["amount"], r["amount_basis"]) for r in rows] == [
        ("2026-01-05", "dividend", 17, "expected_net"),
        ("2026-01-20", "bond_maturity", 3, "projected_principal"),
        ("2026-01-31", "loan_payment", -50, "scheduled")]
    assert all(r["account_id"] == first["id"] for r in rows)


def test_redemption_schedule_uses_current_face_and_projects_unpaid_percentages(portfolio):
    store, (first, _) = portfolio
    bond_trade(store, first, "PARTS", "2025-12-01", "2026-06-30", 21000)
    initial = store.bond_redemption_schedule("PARTS", "OTC")
    updated = store.bond_redemption_schedule("PARTS", "OTC", {
        "expected_revision": initial["revision"],
        "parts": [{"date": "01/02/2026", "percent": 20}, {"date": "01/03/2026", "percent": 30}],
    })
    bond_trade(store, first, "PARTS", "2026-02-01", "2026-06-30", 4200, action="SELL")
    bond_trade(store, first, "PARTS", "2026-04-01", "2026-06-30", 5000)
    ledger = store.list_transactions()
    with store._connect() as conn:
        initial_events = upcoming_cash_movements(conn, [first], date(2026, 1, 1))
        later = upcoming_cash_movements(conn, [first], date(2026, 2, 2))
    assert [row["amount"] for row in initial_events] == [4200, 6300, 10500]
    assert [(row["kind"], row["amount"]) for row in later] == [("bond_redemption", 6300), ("bond_maturity", 10500)]
    assert all(row["amount_basis"] == "projected_principal_after_installment" for row in later)
    assert store.list_transactions() == ledger
    default = store.bond_redemption_schedule("PARTS", "OTC", {"expected_revision": updated["revision"], "parts": []})
    assert default["parts"] == []
    with store._connect() as conn:
        restored = upcoming_cash_movements(conn, [first], date(2026, 2, 2))
    assert [(row["date"], row["amount"]) for row in restored] == [("2026-06-30", 16800)]


def test_bad_bond_schedule_or_ledger_keeps_other_upcoming_events(portfolio):
    store, (first, _) = portfolio
    bond_trade(store, first, "BADMARK", "2025-12-01", "2026-01-20", 21000)
    dividend(store, first, "2025-12-20", payment_date="2026-01-05")
    with store._connect() as conn:
        conn.execute("update bond_maturity_dates set redemption_parts='' where symbol='BADMARK'")
        unknown = upcoming_cash_movements(conn, [first], date(2026, 1, 1))
        conn.execute("update bond_maturity_dates set redemption_parts='[]' where symbol='BADMARK'")
        conn.execute("update transactions set trade_date='2025-11-31', quantity='bad' where symbol='BADMARK'")
        corrupt_ledger = upcoming_cash_movements(conn, [first], date(2026, 1, 1))
    for results in (unknown, corrupt_ledger):
        assert [(r["kind"], r["amount"]) for r in results] == [("dividend", 17), ("bond_maturity", None)]


def test_declared_dividend_entitlement_uses_ex_date_and_currency(portfolio):
    store, (first, second) = portfolio
    trade(store, first, "BUY", "2026-01-01", "DIST", 10)
    trade(store, first, "SELL", "2026-01-05", "DIST", 10)
    trade(store, second, "BUY", "2026-01-03", "DIST", 5)
    def cached(symbol, **context):
        assert symbol == "DIST" and context["stock_market"] == "NYSE"
        return {"provider": "financial_modeling_prep", "items": [
            {"date": "2026-01-03", "payment_date": "2026-01-15", "amount": 2},
            {"date": "2026-01-03", "payment_date": "2026-01-15", "amount": 2},
            {"date": "2026-01-03", "payment_date": "2026-01-14", "amount": 1, "currency": "CAD"},
            {"date": "2026-01-03", "amount": 3},
            {"date": "2026-01-12", "payment_date": "2026-01-18", "amount": 1}]}
    with store._connect() as conn:
        rows = upcoming_cash_movements(conn, [first, second], date(2026, 1, 10), cached_dividends=cached)
    assert [(r["date"], r["account_id"], r["amount"], r["amount_basis"]) for r in rows] == [
        ("2026-01-15", first["id"], 20, "estimated_gross"),
        ("2026-01-18", second["id"], 5, "estimated_gross")]
    dividend(store, first, "2026-01-03", payment_date="2026-01-15", gross_per_share=2)
    with store._connect() as conn:
        rows = upcoming_cash_movements(conn, [first], date(2026, 1, 10), cached_dividends=cached)
    assert [(r["amount"], r["amount_basis"]) for r in rows] == [(17, "expected_net")]
