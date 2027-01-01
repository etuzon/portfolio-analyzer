"""Application-boundary checks with synthetic statements, no live providers."""
from datetime import date
import json
from threading import RLock
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from app import main
from app.auth import AuthStore
from app.benchmark import BenchmarkError, load_index, save_index
from app.benchmark_data import benchmark_inputs, benchmark_comparison, refresh_index, save_portfolio_inputs, save_index_inputs
from app.local_portfolio import LocalPortfolioStore


class Store:
    def __init__(self):
        self.prefs = {}
        self.transactions = []
        self._sync_lock = RLock()
        self.accounts = [{"id": "a", "currency": "USD", "type": "Investment"}, {"id": "b", "currency": "USD", "type": "Investment"}]
        self.snapshots = [
            {"account_db_id": "a", "snapshot_date": "2024-01-01", "value": 100},
            {"account_db_id": "b", "snapshot_date": "2024-01-01", "value": 200},
            {"account_db_id": "a", "snapshot_date": "2024-12-31", "value": 110},
        ]
    def list_accounts(self): return self.accounts
    def list_account_snapshots(self, _filters): return self.snapshots
    def list_transactions(self): return self.transactions
    def get_preference(self, key, default=None): return self.prefs.get(key, default)
    def set_preference(self, key, value): self.prefs[key] = value


def portfolio(**kwargs):
    return {"currency": "USD", "source": "Synthetic annual statement", "flows_complete": True,
            "valuations": [{"date": "2024-01-01", "value": 100}, {"date": "2024-12-31", "value": 110}],
            "cash_flows": [], **kwargs}


def index(**kwargs):
    return {"name": "S&P 500", "currency": "USD", "basis": "price", "source": "Synthetic index",
            "levels": [{"date": "2024-01-01", "level": 100}, {"date": "2024-12-31", "level": 120}], **kwargs}


def ledger_flow(day, amount, **fields):
    row = {"id": day, "trade_date": day, "account_db_id": "a",
           "source": "cash_activity", "action": "CASH_IN" if amount > 0 else "CASH_OUT",
           "quantity": abs(amount), "price": 1, "currency": "USD",
           "comments": json.dumps({"cash_action": "deposit" if amount > 0 else "withdrawal"})}
    return {**row, **fields}


def test_recorded_flows_show_independently_without_enabling_returns():
    store = Store()
    store.transactions = [
        ledger_flow("2024-01-01", 500),
        ledger_flow("2024-02-01", 50),
        ledger_flow("2024-12-31", -20, source="cash_adjustment", comments='{"classified_action":"withdrawal"}'),
        ledger_flow("2024-12-31", 750, action="DIVIDEND"),
        ledger_flow("2025-01-01", 100),
    ]
    portfolio_result = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert portfolio_result["recorded_cash_flows"] == {"amount": 30, "currency": "USD", "status": "recorded"}
    assert portfolio_result["estimated_gain"] == -20
    assert portfolio_result["net_flows"] is portfolio_result["gain"] is portfolio_result["xirr"]["value"] is None
    assert store.prefs == {}
    store.transactions.append(ledger_flow("2024-02-03", 5, source="cash_adjustment", comments="{}"))
    preview = benchmark_comparison(store, "a")["result"]["portfolio"]["recorded_cash_flows"]
    assert preview == portfolio_result["recorded_cash_flows"]
    save_portfolio_inputs(store, {"account_id": "a", **portfolio(cash_flows=[
        {"date": "2024-02-01", "amount": 200}
    ])})
    subperiod = benchmark_comparison(store, "a", date_to="2024-06-30")["result"]["portfolio"]
    assert subperiod["net_flows"] == 200
    assert subperiod["closing_value"] is subperiod["gain"] is subperiod["xirr"]["value"] is None
    assert subperiod["estimated_gain"] is None
    assert "recorded_cash_flows" not in subperiod
    save_portfolio_inputs(store, {"account_id": "a", **portfolio()})
    confirmed = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert confirmed["net_flows"] == 0 and confirmed["gain"] == 10
    assert confirmed["estimated_gain"] is None
    assert "recorded_cash_flows" not in confirmed


def test_gain_estimate_uses_classified_flows_without_confirming_returns_or_adjustments():
    store = Store()
    store.accounts[0]["currency"] = "ILS"
    store.snapshots[0]["value"] = 10000.11
    store.snapshots[2]["value"] = 15750
    store.transactions = [
        ledger_flow("2024-02-01", -100, currency="ILS", source="cash_adjustment", comments="{}"),
        ledger_flow("2024-03-01", 5000, currency="ILS"),
    ]
    result = benchmark_comparison(store, "a")["result"]
    p = result["portfolio"]
    assert result["currency"] == "ILS" and p["estimated_gain"] == pytest.approx(749.89)
    assert p["gain"] is p["net_flows"] is p["xirr"]["value"] is p["twrr"]["value"] is None
    assert result["benchmark"]["ending_value"] is None and result["chart"] == []
    assert store.prefs == {}
    store.transactions.pop()
    assert benchmark_comparison(store, "a")["result"]["portfolio"]["estimated_gain"] is None


def test_history_returns_use_dated_flows_without_confirming_performance_or_index():
    store = Store()
    store.transactions = [
        ledger_flow("2024-01-01", 500),  # already in the opening value
        ledger_flow("2024-04-01", -10, source="cash_adjustment", comments="{}"),
        ledger_flow("2024-07-01", 30),
        ledger_flow("2024-07-01", 20),
    ]
    # Choose closing wealth consistent with 10% annual XIRR over 365 days.
    closing = 110 + 50 * 1.1 ** (183 / 365)
    store.snapshots[2]["value"] = closing
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["estimated_xirr"]["value"] == pytest.approx(10)
    assert p["estimated_twrr"] == {"value": None, "status": "missing_flow_valuation"}
    store.snapshots.append({"account_db_id": "a", "snapshot_date": "2024-07-01", "value": 155})
    result = benchmark_comparison(store, "a")["result"]
    p = result["portfolio"]
    assert p["estimated_xirr"]["value"] == pytest.approx(10)
    assert p["estimated_twrr"]["value"] == pytest.approx((1.05 * closing / 155 - 1) * 100)
    assert p["xirr"]["value"] is p["twrr"]["value"] is p["net_flows"] is p["gain"] is None
    assert result["chart"] == [] and store.prefs == {}
    save_index_inputs(store, {"benchmark_id": "sp500", **index()})
    result = benchmark_comparison(store, "a")["result"]
    assert result["portfolio"]["estimated_xirr"] == p["estimated_xirr"]
    assert result["benchmark"]["ending_value"] is result["benchmark"]["twrr"]["value"] is None
    assert result["chart"] == []


def test_separate_flow_dates_survive_net_zero_and_same_day_offsets_cancel():
    store = Store()
    store.transactions = [ledger_flow("2024-03-01", 50), ledger_flow("2024-12-31", -50)]
    store.snapshots.append({"account_db_id": "a", "snapshot_date": "2024-03-01", "value": 150})
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["recorded_cash_flows"]["amount"] == 0
    assert 0 < p["estimated_xirr"]["value"] < 10
    assert p["estimated_twrr"]["value"] == pytest.approx((160 / 150 - 1) * 100)
    store.transactions[1]["trade_date"] = "2024-03-01"
    store.snapshots.pop()
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["estimated_twrr"]["value"] == pytest.approx(10)
    assert p["estimated_xirr"]["value"] == pytest.approx(10)


def test_only_missing_twrr_uses_history_with_confirmed_cash_flows():
    store = Store()
    store.transactions = [ledger_flow("2024-02-01", 500)]
    save_portfolio_inputs(store, {"account_id": "a", **portfolio(
        cash_flows=[{"date": "2024-03-01", "amount": 10}])})
    store.snapshots[0]["value"] = 700  # saved valuation takes precedence
    store.snapshots.append({"account_db_id": "a", "snapshot_date": "2024-03-01", "value": 110})
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["xirr"]["value"] == pytest.approx(0, abs=1e-9)
    assert "estimated_xirr" not in p
    assert p["twrr"]["status"] == "missing_flow_valuation"
    assert p["estimated_twrr"]["value"] == 0
    assert p["net_flows"] == 10 and p["gain"] == 0
    save_portfolio_inputs(store, {"account_id": "a", **portfolio()})
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert "estimated_twrr" not in p and "estimated_xirr" not in p


def test_fractional_cash_offsets_preserve_real_small_flows_and_return_dates():
    store = Store()
    day = "2024-06-01"
    store.transactions = [ledger_flow(day, amount) for amount in (10.1, 20.2, -30.3)]
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["recorded_cash_flows"]["amount"] == 0
    assert p["estimated_twrr"]["value"] == pytest.approx(10)
    store.transactions.append(ledger_flow("2024-09-01", 10))
    store.snapshots.append({"account_db_id": "a", "snapshot_date": "2024-09-01", "value": 110})
    store.snapshots[2]["value"] = 120
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["estimated_xirr"]["status"] == "ok"
    assert p["estimated_twrr"]["value"] == pytest.approx(100 / 11)
    for amount in (0.01, 1e-11):
        store.transactions.append(ledger_flow(day, amount))
        p = benchmark_comparison(store, "a")["result"]["portfolio"]
        assert p["estimated_twrr"]["status"] == "missing_flow_valuation"
        store.transactions.pop()
    save_portfolio_inputs(store, {"account_id": "a", **portfolio(cash_flows=[
        {"date": day, "amount": amount} for amount in (10.1, 20.2, -30.3)])})
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["net_flows"] == 0 and p["twrr"]["value"] == pytest.approx(10)


def test_offsetting_fx_flows_do_not_require_an_extra_valuation(monkeypatch):
    store = Store()
    store.accounts[1]["currency"] = "ILS"
    store.snapshots.append({"account_db_id": "b", "snapshot_date": "2024-12-31", "value": 220})
    store.transactions = [ledger_flow("2024-06-01", 3), ledger_flow("2024-06-01", -9.60,
                                                                 account_db_id="b", currency="ILS")]
    rates = [{"date": day, "rate": 3.2} for day in ("2024-01-01", "2024-06-01", "2024-12-31")]
    monkeypatch.setattr("app.benchmark_data.load_fx_histories", lambda _: {"USD": {"rates": rates}})
    p = benchmark_comparison(store)["result"]["portfolio"]
    assert p["recorded_cash_flows"]["amount"] == 0
    assert p["estimated_twrr"]["value"] == pytest.approx(10)
    assert p["estimated_xirr"]["value"] == pytest.approx(10)


def test_estimates_preserve_independent_return_failures_and_ignore_unconfirmed_csv():
    store = Store()
    save_portfolio_inputs(store, {"account_id": "a", **portfolio(
        cash_flows=[{"date": "2024-06-01", "amount": 60}], flows_complete=False)})
    store.transactions = [ledger_flow("2024-02-01", -50), ledger_flow("2024-07-01", 50)]
    store.snapshots.extend([
        {"account_db_id": "a", "snapshot_date": "2024-02-01", "value": 50},
        {"account_db_id": "a", "snapshot_date": "2024-07-01", "value": 100},
    ])
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["estimated_xirr"]["status"] == "ambiguous_cash_flows"
    assert p["estimated_twrr"]["value"] == pytest.approx(10)
    store.transactions.pop(0)
    store.snapshots[-1]["value"] = 20
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["estimated_xirr"]["status"] == "ok"
    assert p["estimated_twrr"]["status"] == "negative_pre_flow_value"


def test_gain_estimate_uses_the_displayed_sources_including_confirmed_zero_flows():
    store = Store()
    store.transactions = [ledger_flow("2024-02-01", -5)]
    saved = portfolio(cash_flows=[{"date": "2024-02-01", "amount": 80}], flows_complete=False)
    save_portfolio_inputs(store, {"account_id": "a", **saved})
    # Ignore unconfirmed input rows. A recorded withdrawal increases the gain.
    assert benchmark_comparison(store, "a")["result"]["portfolio"]["estimated_gain"] == 15
    store.transactions = []
    assert benchmark_comparison(store, "a")["result"]["portfolio"]["estimated_gain"] is None
    store.transactions = [ledger_flow("2024-02-01", 10)]
    assert benchmark_comparison(store, "a")["result"]["portfolio"]["estimated_gain"] == 0
    save_portfolio_inputs(store, {"account_id": "a", **portfolio()})
    store.snapshots.append({"account_db_id": "a", "snapshot_date": "2024-03-31", "value": 102})
    p = benchmark_comparison(store, "a", date_to="2024-03-31")["result"]["portfolio"]
    assert p["net_flows"] == 0 and p["estimated_gain"] == 2
    assert p["estimated_xirr"]["value"] == pytest.approx((1.02 ** (365 / 90) - 1) * 100)
    assert p["estimated_twrr"]["value"] == pytest.approx(2)
    assert p["gain"] is p["xirr"]["value"] is p["twrr"]["value"] is None


def test_mixed_estimates_use_each_dated_rate_and_require_flow_fx(monkeypatch):
    store = Store()
    store.accounts[1]["currency"] = "ILS"
    store.snapshots.append({"account_db_id": "b", "snapshot_date": "2024-12-31", "value": 200})
    store.transactions = [ledger_flow("2024-06-01", 10)]
    rates = [{"date": "2024-01-01", "rate": 3.5}, {"date": "2024-12-31", "rate": 4}]
    monkeypatch.setattr("app.benchmark_data.load_fx_histories", lambda _: {"USD": {"rates": rates}})
    missing = benchmark_comparison(store)["result"]["portfolio"]
    assert missing["estimated_gain"] is None
    assert "estimated_xirr" not in missing and "estimated_twrr" not in missing
    rates.insert(1, {"date": "2024-06-01", "rate": 3.8})
    store.snapshots.extend([
        {"account_db_id": "a", "snapshot_date": "2024-06-01", "value": 110},
        {"account_db_id": "b", "snapshot_date": "2024-06-01", "value": 200},
    ])
    result = benchmark_comparison(store)["result"]
    assert result["currency"] == "ILS"
    assert result["portfolio"]["estimated_gain"] == 640 - 550 - 38
    p = result["portfolio"]
    assert p["estimated_twrr"]["value"] == pytest.approx(((618 - 38) / 550 * 640 / 618 - 1) * 100)
    rate = 1 + p["estimated_xirr"]["value"] / 100
    assert 550 * rate + 38 * rate ** (213 / 365) == pytest.approx(640)


def test_balance_correction_only_changes_preview_when_classified_as_a_cash_flow():
    store = Store()
    store.accounts[0]["currency"] = "ILS"
    correction = ledger_flow("2024-04-10", -310.25, currency="ILS", source="cash_adjustment",
                             comments='{"target_cash":800}')
    store.transactions = [correction]

    def preview():
        result = benchmark_comparison(store, "a")["result"]["portfolio"]
        assert result["net_flows"] is result["gain"] is result["xirr"]["value"] is result["twrr"]["value"] is None
        return result["recorded_cash_flows"]

    assert preview() == {"amount": None, "currency": "ILS", "status": "no_records"}
    store.transactions.append(ledger_flow("2024-05-01", 5000, currency="ILS"))
    assert preview() == {"amount": 5000, "currency": "ILS", "status": "recorded"}
    correction["comments"] = '{"target_cash":800,"classified_action":"withdrawal"}'
    assert preview()["amount"] == 4689.75
    correction["comments"] = '{"target_cash":800}'
    assert preview()["amount"] == 5000
    assert store.prefs == {}


@pytest.mark.parametrize("invalid", [
    {"source": "cash_activity"}, {"comments": "invalid"}, {"comments": "[]"},
    {"comments": '{"classified_action":"deposit"}'}, {"comments": '{"classified_action":"unknown"}'},
    {"currency": "EUR"}, {"quantity": 0}, {"price": 2}, {"trade_date": "2024-02-31"},
])
def test_invalid_cash_entries_still_withhold_the_recorded_preview(invalid):
    store = Store()
    correction = ledger_flow("2024-04-10", -20, source="cash_adjustment", comments="{}")
    store.transactions = [ledger_flow("2024-02-01", 50), {**correction, **invalid}]
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    preview = p["recorded_cash_flows"]
    assert preview["amount"] is None and preview["status"] == "unclassified"
    assert p["estimated_gain"] is None
    assert "estimated_xirr" not in p and "estimated_twrr" not in p


def test_recorded_flows_convert_dated_amounts_and_exclude_paired_internal_transfers(monkeypatch):
    store = Store()
    store.accounts[1]["currency"] = "ILS"
    store.transactions = [
        ledger_flow("2024-01-08", 50),
        ledger_flow("2024-12-31", -20, account_db_id="b", currency="ILS"),
        ledger_flow("2024-01-09", -10, id="transfer", comments=json.dumps(
            {"cash_action": "transfer", "counterparty_account_id": "b", "received_amount": 35})),
        ledger_flow("2024-01-09", 35, id="transfer-in", account_db_id="b", currency="ILS", comments=json.dumps(
            {"cash_action": "transfer_in", "counterparty_account_id": "a", "transfer_id": "transfer"})),
    ]
    rates = [{"date": "2024-01-01", "rate": 3.6}, {"date": "2024-01-09", "rate": 9}]
    monkeypatch.setattr("app.benchmark_data.load_fx_histories", lambda _: {"USD": {"rates": rates}})
    dates = {"date_from": "2024-01-01", "date_to": "2024-12-31"}
    def preview(scope=""):
        return benchmark_comparison(store, scope, **dates)["result"]["portfolio"]["recorded_cash_flows"]
    assert preview()["amount"] == pytest.approx(160)
    assert preview("a")["amount"] == 40
    assert preview("b")["amount"] == 15
    store.accounts[1]["currency"] = "USD"
    for row in store.transactions:
        row["currency"] = "USD"
    assert preview()["status"] == "unclassified"
    store.accounts[1]["currency"] = "ILS"
    store.transactions[1]["currency"] = store.transactions[3]["currency"] = "ILS"
    rates.pop(0)
    assert preview()["status"] == "missing_fx"
    store.transactions.pop()
    assert preview()["status"] == "unclassified"


def test_snapshot_suggestions_require_all_accounts_on_identical_dates_and_currency(monkeypatch):
    store = Store()
    data = benchmark_inputs(store)
    assert data["dataset"] is None
    assert data["suggested_valuations"] == [{"date": "2024-01-01", "value": 300}]
    assert len(benchmark_inputs(store, "a")["suggested_valuations"]) == 2
    store.accounts[1]["currency"] = "ILS"
    monkeypatch.setattr("app.benchmark_data.load_fx_histories", lambda store: {})
    assert benchmark_inputs(store)["suggested_valuations"] == []
    assert benchmark_inputs(store)["suggested_currency"] == ""
    assert benchmark_inputs(store, "a")["suggested_currency"] == "USD"


def test_history_previews_are_exact_and_independent_of_saved_returns():
    store = Store()
    data = benchmark_comparison(store, "a")
    assert (data["date_from"], data["date_to"]) == ("2024-01-01", "2024-12-31")
    p = data["result"]["portfolio"]
    assert (p["opening_value"], p["closing_value"]) == (100, 110)
    assert p["opening_source"] == p["closing_source"] == "history"
    assert p["net_flows"] is p["gain"] is p["xirr"]["value"] is p["twrr"]["value"] is None
    assert data["dataset"] is None and store.prefs == {}
    result = benchmark_comparison(store, "a", date_from="2023-12-31")["result"]
    assert result["portfolio"]["opening_value"] is None
    assert result["portfolio"]["closing_value"] == 110
    result = benchmark_comparison(store, "a", date_to="2024-06-15")["result"]
    assert result["portfolio"]["opening_value"] == 100
    assert result["portfolio"]["closing_value"] is None
    store.snapshots[0]["value"] = 0
    assert benchmark_comparison(store, "a")["result"]["portfolio"]["opening_value"] == 0


def test_preview_never_extends_saved_flow_confirmation_or_changes_units():
    store = Store()
    save_index_inputs(store, {"benchmark_id": "sp500", **index()})
    saved = portfolio(valuations=[{"date": "2024-01-01", "value": 98}])
    save_portfolio_inputs(store, {"account_id": "a", **saved})
    result = benchmark_comparison(store, "a")["result"]
    p = result["portfolio"]
    assert (p["opening_value"], p["closing_value"]) == (98, 110)
    assert (p["opening_source"], p["closing_source"]) == ("performance", "history")
    assert p["gain"] is result["benchmark"]["ending_value"] is None
    assert result["chart"] == []
    save_portfolio_inputs(store, {"account_id": "a", **saved, "currency": "ILS"})
    result = benchmark_comparison(store, "a", date_from="2024-01-01", date_to="2024-12-31")["result"]
    assert result["currency"] == "ILS"
    assert result["portfolio"]["opening_value"] == 98
    assert result["portfolio"]["closing_value"] is None
    assert result["portfolio"]["estimated_gain"] is None
    assert result["benchmark"]["ending_value"] is None


def test_one_explicit_date_can_use_history_outside_saved_performance():
    store = Store()
    save_portfolio_inputs(store, {"account_id": "a", **portfolio(valuations=[
        {"date": "2024-02-01", "value": 102}, {"date": "2024-11-01", "value": 108},
    ])})
    past = benchmark_comparison(store, "a", date_to="2024-01-10")["result"]
    assert past["date_from"] == "2024-01-01"
    assert past["portfolio"]["opening_value"] == 100
    later = benchmark_comparison(store, "a", date_from="2024-12-01")["result"]
    assert later["date_to"] == "2024-12-31"
    assert later["portfolio"]["closing_value"] == 110
    assert later["portfolio"]["gain"] is None


def test_mixed_account_history_uses_only_dated_fx(tmp_path):
    from app.var_fx import save_fx_history
    store = LocalPortfolioStore(tmp_path / "history.sqlite3")
    for key, currency, value in (("a", "USD", 100), ("b", "ILS", 200)):
        store.save_account({"id": key, "type": "Investment", "currency": currency,
                            "location": "USA" if currency == "USD" else "Israel",
                            "account_id": key, "persons": [{"name": "Fixture", "birth_date": "01/01/1980"}]})
        for day in ["2024-01-01", "2024-01-08", "2024-01-09", "2024-01-10"]:
            store.save_account_snapshot({"account_db_id": key, "snapshot_date": day,
                                         "source": "daily", "value": value})
    save_fx_history(store, {"currency": "USD", "source": "Synthetic", "expected_revision": 0,
                            "rates": [{"date": "2024-01-01", "rate": 3.5}, {"date": "2024-01-10", "rate": 4}]})
    data = benchmark_comparison(store)
    assert data["suggested_currency"] == data["result"]["currency"] == "ILS"
    assert data["suggested_valuations"] == [{"date": "2024-01-01", "value": 550},
                                           {"date": "2024-01-08", "value": 550},
                                           {"date": "2024-01-10", "value": 600}]
    assert data["missing_fx_dates"] == ["2024-01-09"]
    gap = benchmark_comparison(store, date_from="2024-01-09", date_to="2024-01-10")["result"]["portfolio"]
    assert gap["opening_value"] is None and gap["closing_value"] == 600
    store.add_transaction({"account_db_id": "a", "symbol": "FOREIGN", "stock_market": "NYSE",
                           "action": "BUY", "currency": "EUR", "quantity": 1,
                           "price_input": 10, "trade_date": "2024-01-08"})
    store.save_account_snapshot({"account_db_id": "a", "source": "manual",
                                 "snapshot_date": "2024-01-10", "value": 105})
    assert benchmark_inputs(store, "a")["suggested_valuations"] == [
        {"date": "2024-01-01", "value": 100}, {"date": "2024-01-10", "value": 105}]


def test_default_period_uses_saved_boundaries_and_preserves_independent_scopes():
    store = Store()
    save_portfolio_inputs(store, {"account_id": "a", **portfolio()})
    save_index_inputs(store, {"benchmark_id": "sp500", **index()})
    result = benchmark_comparison(store, "a")
    assert result["date_from"] == "2024-01-01" and result["date_to"] == "2024-12-31"
    assert result["result"]["portfolio"]["xirr"]["value"] == pytest.approx(10)
    assert result["result"]["benchmark"]["twrr"]["value"] == pytest.approx(20)
    assert benchmark_comparison(store)["result"]["portfolio"]["status"] == "missing_portfolio"
    assert result["index_dataset"]["id"] == "sp500"


def test_missing_index_history_and_missing_required_level_are_distinct():
    store = Store()
    dates = {"date_from": "2024-01-01", "date_to": "2024-12-31"}
    result = benchmark_comparison(store, **dates)["result"]
    assert result["portfolio"]["status"] == "missing_portfolio"
    assert result["benchmark"]["status"] == "missing_index"

    save_portfolio_inputs(store, portfolio())
    result = benchmark_comparison(store, **dates)["result"]
    assert result["portfolio"]["xirr"]["value"] == pytest.approx(10)
    assert result["portfolio"]["twrr"]["value"] == pytest.approx(10)
    assert result["benchmark"]["status"] == "missing_index"

    save_index_inputs(store, {"benchmark_id": "sp500", **index(levels=[{"date": "2024-01-01", "level": 100}])})
    result = benchmark_comparison(store, **dates)["result"]
    assert result["benchmark"]["status"] == "missing_index_level"
    assert result["benchmark"]["level_dates"][-1] == {"date": "2024-12-31", "level_date": None, "level": None}


def test_legacy_all_account_input_is_not_reused_as_investment_only_history():
    store=Store()
    legacy=portfolio()
    store.prefs['benchmark_portfolio_v1:all']=legacy
    assert benchmark_inputs(store)['dataset'] is None
    save_portfolio_inputs(store,portfolio(source='Investment statements only'))
    assert benchmark_inputs(store)['dataset']['source']=='Investment statements only'
    assert store.prefs['benchmark_portfolio_v1:all']==legacy


def test_aggregate_inputs_are_bound_to_the_actual_investment_account_membership():
    store=Store()
    saved=save_portfolio_inputs(store,portfolio())
    assert saved['investment_account_ids']==['a','b']
    store.accounts[1]['type']='ESOP'
    assert benchmark_inputs(store)['dataset'] is None
    assert store.prefs['benchmark_portfolio_v2:all_investments']['investment_account_ids']==['a','b']
    save_portfolio_inputs(store,portfolio())
    assert benchmark_inputs(store)['dataset']['investment_account_ids']==['a']
    store.accounts.append({'id':'c','type':'Investment','currency':'USD'})
    assert benchmark_inputs(store)['dataset'] is None


def test_single_observation_remains_editable_with_missing_boundary_explanation():
    store = Store()
    save_portfolio_inputs(store, portfolio(valuations=[{"date": "2024-12-31", "value": 110}]))
    data = benchmark_comparison(store)
    assert data["dataset"]["valuations"] == [{"date": "2024-12-31", "value": 110}]
    assert data["result"]["portfolio"]["status"] == "missing_boundary_valuation"
    with pytest.raises(BenchmarkError):
        benchmark_comparison(store, date_from="2024-12-31", date_to="2024-12-31")


@pytest.mark.parametrize("method,args", [
    (benchmark_inputs, ("missing",)), (benchmark_inputs, ("", "missing")),
    (save_portfolio_inputs, ({"account_id": "missing", **portfolio()},)),
    (save_index_inputs, ({"benchmark_id": "missing", **index()},)),
])
def test_unknown_scopes_never_create_or_read_detached_inputs(method, args):
    store = Store()
    with pytest.raises(BenchmarkError): method(store, *args)
    assert store.prefs == {}


def test_refresh_uses_only_supported_configured_index_adapters_and_sanitizes_errors():
    store = Store()
    save_index_inputs(store, {"benchmark_id": "sp500", **index()})
    before = load_index(store, "sp500")
    def fail(*args): raise RuntimeError("SENSITIVE provider response")
    payload = {"benchmark_id": "sp500", "date_from": "2024-01-01", "date_to": "2024-12-31"}
    hub = SimpleNamespace(providers=[SimpleNamespace(name="financial_modeling_prep", prices=fail)])
    with pytest.raises(BenchmarkError, match="^benchmark_refresh_failed$"): refresh_index(store, hub, payload)
    assert load_index(store, "sp500") == before
    with pytest.raises(BenchmarkError, match="benchmark_provider_not_configured"):
        refresh_index(store, SimpleNamespace(providers=[]), payload)
    with pytest.raises(BenchmarkError, match="benchmark_refresh_unsupported"):
        refresh_index(store, hub, {**payload, "benchmark_id": "ta125"})
    def rows(symbol, start, end):
        assert symbol == "^GSPC" and start.isoformat() == "2023-12-25"
        return [SimpleNamespace(date=date(2024, 1, 1), close=100), SimpleNamespace(date=date(2024, 12, 31), close=120)]
    hub.providers[0].prices = rows
    saved = refresh_index(store, hub, payload)
    assert saved["basis"] == "price" and saved["currency"] == "USD"
    assert "financial_modeling_prep" in saved["source"]


def test_late_provider_refresh_cannot_overwrite_a_new_manual_index_report():
    store = Store()
    def raced(*args):
        save_index(store, "sp500", index(source="New manual evidence"))
        return [SimpleNamespace(date=date(2024, 1, 1), close=100), SimpleNamespace(date=date(2024, 12, 31), close=120)]
    hub = SimpleNamespace(providers=[SimpleNamespace(name="financial_modeling_prep", prices=raced)])
    with pytest.raises(BenchmarkError, match="benchmark_inputs_changed"):
        refresh_index(store, hub, {"benchmark_id": "sp500", "date_from": "2024-01-01", "date_to": "2024-12-31"})
    assert load_index(store, "sp500")["source"] == "New manual evidence"


@pytest.mark.parametrize("role", ["Viewer", "Operator"])
def test_api_auth_readonly_get_persistence_and_validation(monkeypatch, tmp_path, role):
    store = LocalPortfolioStore(tmp_path / "local.sqlite3")
    auth = AuthStore(store.path)
    auth.initialize()
    password = "Benchmark-Fixture123!"
    user = auth.create_user({"username": "benchmarkqa", "first_name": "Fixture", "last_name": "User", "role": role, "password": password})
    with auth._connect() as conn:
        conn.execute("update app_users set must_change_password=0 where id=?", (user["id"],))
    monkeypatch.setattr(main, "local_store", store)
    monkeypatch.setattr(main, "auth_store", auth)
    monkeypatch.setattr(main, "hub", lambda: (_ for _ in ()).throw(AssertionError("GET must use saved data only")))
    client = TestClient(main.app, base_url="https://localhost:6443")
    assert client.get("/api/portfolio/benchmark").status_code == 401
    session = client.post("/api/auth/login", json={"username": "benchmarkqa", "password": password}).json()
    headers = {"X-CSRF-Token": session["csrf_token"]}
    assert client.get("/api/portfolio/benchmark").status_code == 200
    assert client.get("/api/portfolio/benchmark-inputs").json()["dataset"] is None
    assert client.get("/api/portfolio/benchmark?account_id=invalid").status_code == 400
    assert client.get("/api/portfolio/benchmark?date_from=bad").status_code == 400
    expected = 403 if role == "Viewer" else 200
    assert client.put("/api/local/benchmark-portfolio", json=portfolio(), headers=headers).status_code == expected
    assert client.put("/api/local/benchmark-index", json={"benchmark_id": "sp500", **index()}, headers=headers).status_code == expected
    if role == "Viewer":
        assert client.post("/api/portfolio/benchmark/refresh", json={}, headers=headers).status_code == 403
    else:
        saved = client.get("/api/portfolio/benchmark").json()
        assert saved["result"]["portfolio"]["xirr"]["value"] == pytest.approx(10)
        assert client.put("/api/local/benchmark-portfolio", json=portfolio(source=""), headers=headers).status_code == 400
        assert client.get("/api/portfolio/benchmark-inputs").json()["dataset"]["source"] == "Synthetic annual statement"
        exported = store.export_data()
        restored = LocalPortfolioStore(tmp_path / "restored.sqlite3")
        restored.import_data(exported)
        assert benchmark_comparison(restored)["result"]["portfolio"]["xirr"]["value"] == pytest.approx(10)


def test_automatic_simulation_dated_fx_and_missing_flow_mark(monkeypatch):
    store = Store()
    days = ["2023-01-01", "2023-07-02", "2024-01-01"]
    store.accounts[0]["currency"] = "ILS"
    store.snapshots = [{"account_db_id": "a", "snapshot_date": day, "value": amount}
                       for day, amount in zip(days, (1000, 1600, 1680))]
    store.transactions = [ledger_flow(days[1], 500, currency="ILS")]
    rates = [{"date": d, "rate": rate} for d, rate in zip(days, (4, 4, 3.5))]
    monkeypatch.setattr("app.benchmark_data.load_fx_histories", lambda _: {"USD": {"rates": rates}})
    save_index_inputs(store, {"benchmark_id": "sp500", **index(levels=[
        {"date": "2022-12-30", "level": 100}, {"date": "2023-06-30", "level": 110},
        {"date": days[2], "level": 120}])})
    before = json.dumps(store.prefs)
    result = benchmark_comparison(store, "a")["result"]
    b = result["estimated_benchmark"]
    assert b["ending_value"] == pytest.approx((1000 / 400 + 500 / 440) * 420)
    assert b["level_dates"][1]["level_date"] == "2023-06-30"
    assert b["level_dates"][1]["fx"] == [{"currency": "USD", "rate": 4, "date": days[1]}]
    assert b["twrr"]["value"] == pytest.approx(5)
    annual = 1 + b["xirr"]["value"] / 100
    assert 1000 * annual + 500 * annual ** (183 / 365) == pytest.approx(b["ending_value"])
    assert b["gain"] == pytest.approx(27.272727)
    assert b["gain_difference"] == pytest.approx(152.727273)
    assert result["portfolio"]["estimated_gain"] == 180
    assert [row["portfolio_growth"] for row in result["estimated_chart"]] == pytest.approx([100, 110, 115.5])
    assert [row["benchmark_growth"] for row in result["estimated_chart"]] == pytest.approx([100, 110, 105])
    assert result["chart"] == [] and result["benchmark"]["ending_value"] is None
    store.snapshots.pop(1)
    result = benchmark_comparison(store, "a")["result"]
    assert result["estimated_benchmark"] == b and not result.get("estimated_chart")
    assert result["portfolio"]["estimated_xirr"]["status"] == "ok"
    rates[1]["date"] = "2023-07-03"
    result = benchmark_comparison(store, "a")["result"]
    assert result["estimated_benchmark"]["status"] == "missing_index_fx"
    assert result["portfolio"]["estimated_gain"] == 180
    assert json.dumps(store.prefs) == before


def test_automatic_index_and_fx_cache_fill_read_only_and_reusable(monkeypatch):
    store = Store()
    store.accounts[0]["currency"] = "ILS"
    store.transactions = [ledger_flow("2024-12-31", 10, currency="ILS")]
    monkeypatch.setattr("app.benchmark_data.load_fx_histories", lambda _: {})
    prices, rates, calls = [], [], []

    def fetch(symbol, start, end, **opts):
        calls.append((symbol, start, end))
        prices.extend(SimpleNamespace(date=date.fromisoformat(d), close=v)
                      for d, v in [("2024-01-01", 50), ("2024-12-31", 60)])
        return prices

    def fx(code, start, end):
        calls.append((code, start, end))
        rates.extend([{"date": "2024-01-01", "rate": 3}, {"date": "2024-12-31", "rate": 3.3}])

    hub = SimpleNamespace(providers=[SimpleNamespace(name="untrusted"), SimpleNamespace(name="yahoo_finance", prices=fetch)],
                          cache=SimpleNamespace(get_prices=lambda *_: prices), cached_period_fx=lambda *_: rates,
                          backfill_period_fx=fx)

    def read(fill=False):
        return benchmark_comparison(store, "a", hub_factory=lambda: hub,
                                    run_backfills=main._run_period_backfills if fill else None)

    initial = read()
    assert initial["market_data_missing"] and calls == []
    assert initial["result"]["portfolio"]["estimated_twrr"]["value"] == 0
    loaded = read(True)
    assert {call[0] for call in calls} == {"USD", "^GSPC"} and len(calls) == 2
    assert not loaded["market_data_missing"] and loaded["index_dataset"] is None
    simulation = loaded["result"]["estimated_benchmark"]
    assert simulation["gain"] == pytest.approx(32) and simulation["ending_value"] == pytest.approx(142)
    assert simulation["source"] == "yahoo_finance: ^GSPC"
    assert read(True) == loaded and len(calls) == 2 and store.prefs == {}
    # Do not patch an imported total-return series with price-only data.
    save_index_inputs(store, {"benchmark_id": "sp500", **index(basis="total_return", levels=[
        {"date": "2024-01-01", "level": 45}])})
    assert read(True)["result"]["estimated_benchmark"]["status"] == "missing_index_level"
    assert len(calls) == 2


def test_automatic_simulation_protects_zero_and_confirmed_returns():
    store = Store()
    save_index_inputs(store, {"benchmark_id": "sp500", **index(levels=[
        {"date": "2024-01-01", "level": 100}, {"date": "2024-03-01", "level": 100},
        {"date": "2024-12-31", "level": 100}])})
    # No ledger evidence cannot imply zero money in or out.
    result = benchmark_comparison(store, "a")["result"]
    assert not result.get("estimated_benchmark") and not result.get("estimated_chart")
    store.transactions = [ledger_flow("2024-03-01", 600)]
    store.snapshots.append({"account_db_id": "a", "snapshot_date": "2024-03-01", "value": 110})
    save_portfolio_inputs(store, {"account_id": "a", **portfolio(
        cash_flows=[{"date": "2024-03-01", "amount": 10}])})
    result = benchmark_comparison(store, "a")["result"]
    assert result["benchmark"]["gain"] == result["benchmark"]["gain_difference"] == 0
    assert result["benchmark"]["ending_value"] == 110
    assert "estimated_benchmark" not in result
    assert result["estimated_chart"][-1]["benchmark_growth"] == 100
    assert result["portfolio"]["estimated_twrr"]["value"] == 0
    assert result["portfolio"]["xirr"]["value"] == pytest.approx(0, abs=1e-9)


def test_fx_replay_allows_exact_final_withdrawal_and_protects_edited_index(monkeypatch):
    store = Store()
    store.accounts[0]["currency"] = "ILS"
    store.snapshots[0]["value"], store.snapshots[2]["value"] = 300, 0
    store.transactions = [ledger_flow("2024-12-31", -230, currency="ILS")]
    rates = [{"date": "2024-01-01", "rate": 3}, {"date": "2024-12-31", "rate": 2.3}]
    monkeypatch.setattr("app.benchmark_data.load_fx_histories", lambda _: {"USD": {"rates": rates}})
    series = index(source="yahoo_finance: ^GSPC", levels=[{"date": row["date"], "level": 100} for row in rates])
    save_index_inputs(store, {"benchmark_id": "sp500", **series})
    result = benchmark_comparison(store, "a")["result"]["estimated_benchmark"]
    assert result["ending_value"] == 0 and result["gain"] == -70
    assert result["twrr"]["value"] == pytest.approx(-70 / 3)
    store.transactions = [ledger_flow("2024-12-31", -230.01, currency="ILS")]
    assert benchmark_comparison(store, "a")["result"]["estimated_benchmark"]["status"] == "benchmark_overdrawn"
    series["levels"].pop()
    saved = save_index_inputs(store, {"benchmark_id": "sp500", **series, "market_provider": "yahoo_finance"})
    assert "market_provider" not in saved
    hub = SimpleNamespace(providers=[SimpleNamespace(name="yahoo_finance")])
    result = benchmark_comparison(store, "a", hub_factory=lambda: hub)
    assert result["result"]["estimated_benchmark"]["status"] == "missing_index_level"


@pytest.mark.parametrize("withdrawal,expected", [(340, "ok"), (340.01, "benchmark_overdrawn")])
def test_repeating_inverse_fx_at_full_liquidation(monkeypatch, withdrawal, expected):
    store = Store()
    store.snapshots[0]["value"], store.snapshots[2]["value"] = 300, 0
    store.transactions = [ledger_flow("2024-12-31", -withdrawal)]
    rates = [{"date": "2024-01-01", "rate": 3.4}, {"date": "2024-12-31", "rate": 3}]
    monkeypatch.setattr("app.benchmark_data.load_fx_histories", lambda _: {"USD": {"rates": rates}})
    save_index_inputs(store, {"benchmark_id": "ta35", **index(
        name="TA-35", currency="ILS", levels=[{"date": row["date"], "level": 100} for row in rates])})
    result = benchmark_comparison(store, "a", "ta35")["result"]["estimated_benchmark"]
    assert result["status"] == expected
    if expected == "ok":
        assert result["ending_value"] == 0 and result["gain"] == 40


def test_previous_returns_use_same_opening_and_most_recent_earlier_valuation():
    store = Store()
    # A conflicting account snapshot cannot replace a saved statement mark.
    store.snapshots = [{"account_db_id": "a", "snapshot_date": "2022-01-01", "value": 800},
                       {"account_db_id": "b", "snapshot_date": "2022-12-31", "value": 999}]
    save_portfolio_inputs(store, {"account_id": "a", **portfolio(valuations=[
        {"date": "2021-01-01", "value": 100}, {"date": "2021-05-01", "value": 102},
        {"date": "2022-01-01", "value": 110}, {"date": "2023-01-01", "value": 121},
        {"date": "2024-01-01", "value": 190}])})
    p = benchmark_comparison(store, "a", date_to="2023-01-01")["result"]["portfolio"]
    earlier = p["previous"]
    assert (earlier["date_from"], earlier["date_to"]) == ("2021-01-01", "2022-01-01")
    assert p["xirr"]["value"] == pytest.approx(10)
    assert p["twrr"]["value"] == pytest.approx(21)
    for key in ("xirr", "twrr"):
        assert earlier[key] == {"value": pytest.approx(10), "status": "ok", "estimated": False, "comparable": True}
    narrowed = benchmark_comparison(store, "a", date_from="2022-01-01", date_to="2023-01-01")
    assert "previous" not in narrowed["result"]["portfolio"]
    store.snapshots.append({"account_db_id": "a", "snapshot_date": "2022-11-01", "value": 113})
    previous = benchmark_comparison(store, "a", date_to="2023-01-01")["result"]["portfolio"]["previous"]
    assert previous["date_to"] == "2022-11-01"
    assert previous["twrr"]["value"] == pytest.approx(13)
    assert previous["twrr"]["estimated"] and not previous["twrr"]["comparable"]


def test_previous_estimates_recheck_ledger_coverage_for_each_cutoff():
    store = Store()
    store.snapshots.extend([
        {"account_db_id": "a", "snapshot_date": "2024-03-01", "value": 150},
        {"account_db_id": "a", "snapshot_date": "2024-09-01", "value": 165},
    ])
    store.transactions = [ledger_flow("2024-12-31", 10)]
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["estimated_twrr"]["value"] is not None
    for key in ("xirr", "twrr"):
        assert p["previous"][key]["value"] is None and not p["previous"][key]["comparable"]
    store.transactions.append(ledger_flow("2024-03-01", 50))
    store.snapshots[2]["value"] = 175
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["previous"]["date_to"] == "2024-09-01"
    assert p["previous"]["twrr"]["value"] == pytest.approx(10)
    assert p["estimated_twrr"]["value"] == pytest.approx(10)
    assert p["previous"]["twrr"]["estimated"] and p["previous"]["twrr"]["comparable"]
    # A missing mark on the deposit date blocks only time-weighted returns.
    store.snapshots.pop(-2)
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["previous"]["xirr"]["comparable"]
    assert p["previous"]["twrr"]["status"] == "missing_flow_valuation"
    assert p["previous"]["twrr"]["value"] is None and not p["previous"]["twrr"]["comparable"]
    # A bad later entry cannot erase the earlier valid reading.
    store.transactions[0]["comments"] = "invalid"
    p = benchmark_comparison(store, "a")["result"]["portfolio"]
    assert p["previous"]["xirr"]["value"] is not None and not p["previous"]["xirr"]["comparable"]
    assert "estimated_xirr" not in p
