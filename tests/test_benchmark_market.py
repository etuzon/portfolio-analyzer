"""Automatic index and FX evidence with isolated adapters and synthetic observations."""
from datetime import date, datetime, timezone

import pytest

from app import main
from app.benchmark_data import benchmark_comparison, save_index_inputs
from app.models import Ohlcv
from app.providers import MarketDataHub
from test_benchmark_api import Store, ledger_flow


def _hub(tmp_path, monkeypatch, name="yahoo_finance"):
    monkeypatch.setattr("app.providers.data_dir", lambda: tmp_path)
    return MarketDataHub({"primary": name, "yahoo_finance": {"enabled": True},
                          "financial_modeling_prep": {"api_key": "synthetic"}})


def _chart(symbol, currency, levels, kind="INDEX"):
    return {"chart": {"error": None, "result": [{
        "meta": {"currency": currency, "symbol": symbol, "instrumentType": kind},
        "timestamp": [datetime.fromisoformat(d).replace(hour=14, tzinfo=timezone.utc).timestamp() for d in levels],
        "indicators": {"quote": [{"close": list(levels.values())}]},
    }]}}


def _comparison(store, hub, key="sp500"):
    return benchmark_comparison(store, "a", key, hub_factory=lambda: hub,
                                run_backfills=main._run_period_backfills)


@pytest.mark.parametrize("provider", ["financial_modeling_prep", "yahoo_finance"])
def test_required_date_gap_is_filled_even_after_a_regular_chart_cache_hit(tmp_path, monkeypatch, provider):
    hub = _hub(tmp_path, monkeypatch, provider)
    store = Store()
    store.snapshots[2]["snapshot_date"] = "2024-01-11"
    store.transactions = [ledger_flow("2024-01-09", 10)]
    hub.cache.set_prices(provider, "^GSPC", [Ohlcv(date(2024, 1, day), v, v, v, v, v, 0)
                                             for day, v in [(1, 100), (11, 115)]])
    hub.cache.set_prices_checked(provider, "^GSPC", date(2024, 1, 11))
    calls = []

    def response(*args, **kwargs):
        calls.append(1)
        if provider == "yahoo_finance":
            return _chart("^GSPC", "USD", {"2024-01-09": 110})
        return [{"symbol": "^GSPC", "date": "2024-01-09", "close": 110, "open": 110, "low": 110, "high": 110}]

    monkeypatch.setattr(hub.providers[0], "_get_json", response)
    first = benchmark_comparison(store, "a", hub_factory=lambda: hub)
    assert first["result"]["estimated_benchmark"]["status"] == "missing_index_level" and not calls
    result = _comparison(store, hub)
    assert result["result"]["estimated_benchmark"]["twrr"]["value"] == pytest.approx(15)
    assert _comparison(store, hub) == result and len(calls) == 1 and store.prefs == {}


@pytest.mark.parametrize("symbol,currency,kind", [("^IXIC", "USD", "INDEX"), ("^GSPC", "EUR", "INDEX"),
                                                 ("^GSPC", "USD", "ETF")])
def test_reject_wrong_index_before_saving_closes(tmp_path, monkeypatch, symbol, currency, kind):
    hub = _hub(tmp_path, monkeypatch)
    store = Store()
    store.transactions = [ledger_flow("2024-12-31", 5)]
    data = _chart(symbol, currency, {"2024-01-01": 100, "2024-12-31": 120}, kind)
    monkeypatch.setattr(hub.providers[0], "_get_json", lambda *args, **kwargs: data)
    result = _comparison(store, hub)["result"]
    assert result["estimated_benchmark"]["status"] == "missing_index"
    assert not hub.cache.get_prices("yahoo_finance", "^GSPC", date(2024, 1, 1), date(2024, 12, 31))
    assert result["portfolio"]["estimated_gain"] == 5


@pytest.mark.parametrize("key,symbol", [("ta35", "TA35.TA"), ("ta125", "^TA125.TA")])
def test_tase_gross_return_starts_at_launch_without_predecessor_prices(tmp_path, monkeypatch, key, symbol):
    store = Store()
    store.accounts[0]["currency"] = "ILS"
    store.snapshots[0]["snapshot_date"] = "2017-02-09"
    store.snapshots[2]["snapshot_date"] = "2017-02-20"
    store.transactions = [ledger_flow("2017-02-20", 5, currency="ILS")]
    hub = _hub(tmp_path, monkeypatch)
    levels = {"2017-02-08": 1, "2017-02-20": 105}

    def response(url, *args, **kwargs):
        assert url.endswith("/" + symbol)
        return _chart(symbol, "ILS", levels)

    monkeypatch.setattr(hub.providers[0], "_get_json", response)
    assert _comparison(store, hub, key)["result"]["estimated_benchmark"]["status"] == "missing_index_level"
    levels["2017-02-09"] = 100
    result = _comparison(store, hub, key)["result"]["estimated_benchmark"]
    assert result["currency"] == "ILS" and result["basis"] == "total_return"
    assert result["twrr"]["value"] == pytest.approx(5) and result["ending_value"] == 110
    assert store.prefs == {}
    del levels["2017-02-09"]
    save_index_inputs(store, {"benchmark_id": key, "currency": "ILS", "name": key,
                              "basis": "total_return", "source": "Manual",
                              "levels": [{"date": d, "level": v} for d, v in levels.items()]})
    assert _comparison(store, hub, key)["result"]["estimated_benchmark"]["status"] == "missing_index_level"


@pytest.mark.parametrize("key,start,end", [("ta35", "2017-02-08", "2017-02-16"),
                                           ("ta125", "2017-02-08", "2017-02-16"),
                                           ("ta25", "2017-01-01", "2017-02-09"),
                                           ("ta100", "2017-01-01", "2017-02-09")])
def test_catalog_period_limits_apply_even_without_history(key, start, end):
    store = Store()
    store.snapshots[0]["snapshot_date"] = start
    store.snapshots[2]["snapshot_date"] = end
    store.transactions = [ledger_flow(end, 5)]
    result = benchmark_comparison(store, "a", key)["result"]
    for field in ("benchmark", "estimated_benchmark"):
        assert result[field]["status"] == "index_outside_lifetime"
