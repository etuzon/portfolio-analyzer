"""Authenticated period-card checks using raw, dated account statements."""
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from app import main
from test_auth import _auth_environment, _change_password, _client, _login


PATH = "/api/local/portfolio-card"


class DecemberClock(datetime):
    @classmethod
    def now(cls, tz=None):
        assert tz == ZoneInfo("Asia/Jerusalem")
        return cls(2026, 12, 4, 12, tzinfo=tz)


@pytest.fixture
def portfolio(tmp_path, monkeypatch):
    _auth_environment(tmp_path, monkeypatch)
    client = _client()
    assert client.get(PATH).status_code == 401
    session = _change_password(client, _login(client), "admin", "Synthetic-Calendar-QA-Password-2026!")
    client.headers["X-CSRF-Token"] = session["csrf_token"]
    monkeypatch.setattr(main, "datetime", DecemberClock)
    monkeypatch.setattr(main, "schedule_portfolio_refresh", lambda: False)
    monkeypatch.setattr(main, "_portfolio_cache", None)
    monkeypatch.setattr(main, "_portfolio_refresh_failure", None)
    owner = post(client, "/api/local/accounts", {
        "type": "Investment", "location": "USA", "currency": "USD", "username": "Calendar QA",
        "initial_cash": 1000, "persons": [{"name": "Synthetic owner", "birth_date": "01/01/1990"}],
    })
    return client, owner["id"]


def post(client, path, payload):
    response = client.post(path, json=payload)
    assert response.is_success, response.text
    return response.json()


def statement(client, owner, day, amount):
    post(client, "/api/local/account-snapshots", {
        "account_db_id": owner, "snapshot_date": day, "value": amount,
        "cash": amount, "profit": 0, "source": "manual",
    })


def get_card(client, **params):
    response = client.get(PATH, params=params)
    assert response.is_success, response.text
    return response.json()


@pytest.mark.parametrize(
    "period,start,opening,end", [
        ("month", "2026-12-01", "2026-11-30", "2026-12-04"),
        ("last_month", "2026-11-01", "2026-10-31", "2026-11-30"),
        ("last_365_days", "2025-12-05", "2025-12-04", "2026-12-04"),
        ("ytd", "2026-01-01", "2025-12-31", "2026-12-04"),
        ("last_year", "2025-01-01", "2024-12-31", "2025-12-31"),
    ],
)
def test_calendar_presets(portfolio, period, start, opening, end):
    client, owner = portfolio
    for day in (opening, end):
        statement(client, owner, day, 1000)
    data = get_card(client, period=period)
    assert data["period"] == period
    assert data["as_of"] == "2026-12-04"
    assert (data["date_from"], data["opening_date"], data["date_to"]) == (start, opening, end)
    assert (data["trend"][0]["date"], data["trend"][-1]["date"]) == (opening, end)
    assert data["total"]["profit"] == 0
    assert data["average_monthly_profit"] == 0
    assert data["upcoming"] == get_card(client)["upcoming"]


def test_last_30_days_spans_new_year(portfolio, monkeypatch):
    class NewYearClock(datetime):
        @classmethod
        def now(cls, tz=None):
            assert tz == ZoneInfo("Asia/Jerusalem")
            return cls(2027, 1, 1, 12, tzinfo=tz)

    monkeypatch.setattr(main, "datetime", NewYearClock)
    client, owner = portfolio
    statement(client, owner, "2026-12-02", 1000)
    statement(client, owner, "2027-01-01", 1100)
    data = get_card(client, period="last_30_days")
    assert (data["opening_date"], data["date_from"], data["date_to"]) == (
        "2026-12-02", "2026-12-03", "2027-01-01",
    )
    assert len(data["trend"]) == 31
    assert data["trend"][0] == {"date": "2026-12-02", "value": 1000}
    assert data["trend"][-1] == {"date": "2027-01-01", "value": 1100}
    assert get_card(client)["period"] == "month"


def test_profits_with_fixed_raw_calendar_statements(portfolio):
    client, owner = portfolio
    for day, amount in {
        "2023-12-31": 900, "2024-02-13": 1000, "2024-03-02": 900,
        "2024-12-31": 1000, "2025-12-31": 2200, "2026-12-03": 1000,
        "2026-12-04": 1001,
    }.items():
        statement(client, owner, day, amount)

    full = get_card(client, period="last_year")
    assert full["total"]["profit"] == 1200
    assert full["average_monthly_profit"] == pytest.approx(100)
    two_years = get_card(client, period="custom", date_from="2024-01-01", date_to="2025-12-31")
    assert two_years["total"]["profit"] == 1300
    assert two_years["average_monthly_profit"] == pytest.approx(1300 / 24)
    fractional = get_card(client, period="custom", date_from="2024-02-14", date_to="2024-03-02")
    assert fractional["total"]["profit"] == -100
    assert fractional["average_monthly_profit"] == pytest.approx(-100 / (16 / 29 + 2 / 31))
    single = get_card(client, period="custom", date_from="2026-12-04", date_to="2026-12-04")
    assert single["total"]["profit"] == 1
    assert single["average_monthly_profit"] == pytest.approx(31)


@pytest.mark.parametrize("params", [
    {"period": "invalid"},
    {"period": "custom"},
    {"period": "custom", "date_from": "2026-12-01"},
    {"period": "custom", "date_to": "2026-12-04"},
    {"period": "custom", "date_from": "2026-02-29", "date_to": "2026-12-04"},
    {"period": "custom", "date_from": "2026-12-03", "date_to": "2026-12-02"},
    {"period": "custom", "date_from": "2026-12-04", "date_to": "2026-12-05"},
    {"period": "custom", "date_from": "0001-01-01", "date_to": "2026-12-04"},
    {"period": "custom", "date_from": "2016-11-26", "date_to": "2026-12-04"},
    {"period": "month", "date_from": "2026-12-04", "date_to": "2026-12-04"},
])
def test_invalid_calendar_scope(portfolio, params):
    client, _ = portfolio
    response = client.get(PATH, params=params)
    assert response.status_code == 400, (response.status_code, response.text[:150])


def test_unknown_equity_never_produces_numeric_average(portfolio):
    client, owner = portfolio
    post(client, "/api/local/securities", {
        "account_db_id": owner, "action": "BUY", "symbol": "SYNTHETICCALENDARPRICE",
        "stock_market": "MANUAL", "asset_class": "EQUITY", "currency": "USD",
        "quantity": 10, "price_input": 5, "trade_date": "2026-04-01", "allow_manual": True,
    })
    data = get_card(client, period="custom", date_from="2026-12-01", date_to="2026-12-04")
    assert data["total"]["profit"] is None
    assert data["average_monthly_profit"] is None


def test_maximum_custom_range_includes_both_endpoints(portfolio):
    client, _ = portfolio
    data = get_card(client, period="custom", date_from="2016-11-27", date_to="2026-12-04")
    assert len(data["trend"]) == 3661  # Opening observation precedes the 3660 included days.


@pytest.mark.parametrize("day,expected", [
    ((2024, 3, 1), ("2024-02-01", "2024-01-31", "2024-02-29")),
    ((2027, 1, 1), ("2026-12-01", "2026-11-30", "2026-12-31")),
])
def test_previous_month_handles_leap_day_and_year_rollover(portfolio, monkeypatch, day, expected):
    client, _ = portfolio

    class BoundaryClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(*day, 12, tzinfo=tz)

    monkeypatch.setattr(main, "datetime", BoundaryClock)
    value = get_card(client, period="last_month")
    assert (value["date_from"], value["opening_date"], value["date_to"]) == expected


def test_custom_dates_include_both_cashflow_boundaries_and_match_report(portfolio):
    client, owner = portfolio
    statement(client, owner, "2026-11-29", 1000)
    statement(client, owner, "2026-12-02", 1300)
    for day, action, value in (
        ("2026-11-29", "deposit", 33),
        ("2026-11-30", "deposit", 275),
        ("2026-12-02", "external_out", 75),
        ("2026-12-03", "deposit", 12),
    ):
        path = f"/api/local/accounts/{owner}/cash-balance"
        revision = client.get(path).json()["cash_revision"]
        post(client, path, {"action": action, "date": day, "amount": value,
                            "cash_revision": revision, "request_id": str(uuid4())})
    dates = dict(date_from="2026-11-30", date_to="2026-12-02")
    data = get_card(client, period="custom", **dates)
    assert data["total"]["net_flows"] == 200
    assert data["total"]["profit"] == 100
    assert data["average_monthly_profit"] == pytest.approx(100 / (1 / 30 + 2 / 31))
    report = client.get("/api/local/report-view", params={**dates, "account_type": "dashboard_accounts"})
    assert report.is_success, report.text
    backend = report.json()["report"]["performance"]
    assert all(backend[key] == value for key, value in dates.items())
    assert data["total"] == backend["total"]
