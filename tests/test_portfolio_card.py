from datetime import date

import pytest

from app import main
from app.var_fx import save_fx_history
from test_account_performance import account, activity, cash_request, store


def card(store, period="month", today=date(2025, 1, 10)):
    return store.portfolio_card(period, today, [], cached_dividends=None)


def test_scoped_card_reconciles_to_report_and_preserves_flow_directions(store):
    usd = account(store, "US", 100)
    ils = account(store, "IL", 200, currency="ILS")
    other = account(store, "Stock plan", 999, type="ESOP")
    activity(store, usd, "deposit", 50, date(2025, 1, 5))
    activity(store, usd, "interest", 10)
    activity(store, ils, "transfer", 50, to_account_id=other["id"],
             to_cash_revision=store.account_cash_balance(other["id"])["cash_revision"], received_amount=14)
    save_fx_history(store, {"currency": "USD", "source": "Fixture", "expected_revision": 0, "rates": [
        {"date": "2024-12-31", "rate": 3.5}, {"date": "2025-01-05", "rate": 3.6},
        {"date": "2025-01-10", "rate": 3.7}]})
    result = card(store)
    report = store.reports({"account_type": "dashboard_accounts", "performance_from": date(2025, 1, 1),
                            "performance_to": date(2025, 1, 10)})
    assert report["accounts"] == 2
    assert result["total"] == report["performance"]["total"]
    assert result["total"]["profit"] == pytest.approx(62)
    assert result["fx_impact"]["amount"] == pytest.approx(25)
    assert (result["trend"][0]["value"], result["trend"][-1]["value"]) == (550, 742)
    assert [row["amount"] for row in result["flows"]] == [180, -50]


def test_unclassified_and_internal_movements_are_not_deposit_markers(store):
    first = account(store, "Source", 100)
    second = account(store, "Receiver", 0)
    today = date.fromisoformat(store.account_cash_balance(first["id"])["effective_date"])
    activity(store, first, "transfer", 25, today, to_account_id=second["id"],
             to_cash_revision=store.account_cash_balance(second["id"])["cash_revision"])
    store.update_account_cash(first["id"], cash_request(store, first, target_cash=99))
    result = card(store, today=today)
    assert "unclassified_cash_adjustment" in result["total"]["reasons"]
    assert result["flows"] == []
    assert result["fx_impact"]["amount"] is None


def test_last_year_and_missing_chart_observations(store):
    a = account(store, "Statements", 0, created_at="2026-01-15")
    for day, value in (("2024-12-31", 100), ("2025-06-01", 140), ("2025-12-31", 160)):
        store.save_account_snapshot({"account_db_id": a["id"], "snapshot_date": day, "value": value, "source": "manual"})
    result = card(store, "last_year", date(2026, 1, 20))
    assert (result["date_from"], result["date_to"]) == ("2025-01-01", "2025-12-31")
    assert len(result["trend"]) == 366
    assert [row["value"] for row in result["trend"] if row["value"] is not None] == [100, 140, 160]
    assert result["total"]["profit"] == 60
    assert result["fx_impact"]["amount"] is None
    assert card(store, "ytd", date(2026, 3, 2))["date_from"] == "2026-01-01"


def test_reject_invalid_period_before_dashboard_read():
    with pytest.raises(main.HTTPException) as exc:
        main.local_portfolio_card("ever")
    assert exc.value.status_code == 400
