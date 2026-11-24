"""Saved display identities do not alter the optimizer's asset or economics."""
from datetime import timedelta
from types import SimpleNamespace

import pytest

from app.optimization_data import _history, optimization_universe, optimize_portfolio
from test_optimization_data import Hub, Store, TODAY, holding


class SavedProfileHub(Hub):
    def __init__(self, profile):
        super().__init__()
        self.saved_profile = profile
        self.profile_reads = []

    def cached_view(self):
        return SimpleNamespace(profile=self.read_profile)

    def read_profile(self, symbol, **context):
        self.profile_reads.append((symbol, context))
        return dict(self.saved_profile), {"fixture": "cached"}

    def profile(self, *args, **kwargs):
        raise AssertionError("Display names must not download profiles")


def universe(profile, name=""):
    hub = SavedProfileHub(profile)
    store = Store([holding("AAA", stock_market="YAHOO", name=name)])
    result = optimization_universe(store, hub, currency="USD", today=TODAY)
    return result["assets"][0], hub


def test_saved_profile_supplies_missing_name_without_relabeling_original_identity():
    profile = {"name": "  Synthetic Alpha Company  ", "exchange": "NYSE", "currency": "USD"}
    asset, hub = universe(profile)
    unnamed, _ = universe({**profile, "name": ""})
    assert asset["name"] == "Synthetic Alpha Company"
    assert asset["symbol"] == "AAA" and asset["stock_market"] == "YAHOO"
    assert asset["resolved_stock_market"] == "NYSE"
    assert {k: v for k, v in asset.items() if k != "name"} == {k: v for k, v in unnamed.items() if k != "name"}
    assert len(hub.profile_reads) == 1
    assert hub.profile_reads[0][1]["stock_market"] == "YAHOO"


@pytest.mark.parametrize("changes", [
    {"currency": "ILS"}, {"exchange": "UNKNOWN"}, {"exchange": ""},
    {"name": None}, {"name": True}, {"name": 123}, {"name": "  "},
])
def test_missing_or_unqualified_profile_does_not_supply_a_display_name(changes):
    asset, _ = universe({"name": "Synthetic Alpha", "exchange": "NYSE", "currency": "USD", **changes})
    assert asset["name"] == "AAA"


def test_recorded_company_name_takes_precedence_over_cached_display_name():
    asset, _ = universe({"name": "Cached Alpha", "exchange": "NYSE", "currency": "USD"}, name="Recorded Alpha")
    assert asset["name"] == "Recorded Alpha"


@pytest.mark.parametrize("metadata", [{}, {"name": None}, {"name": True}, {"name": 123}])
@pytest.mark.parametrize("market", ["NYSE", "YAHOO"])
def test_shared_history_accepts_assets_without_string_display_metadata(metadata, market):
    profile = {"name": "Cached Alpha", "exchange": "NYSE", "currency": "USD"}
    asset = {"symbol": "AAA", "stock_market": market, "currency": "USD",
             "asset_class": "EQUITY", "secondary_symbol": "", **metadata}
    named = {**asset, "name": "AAA"}
    hub, named_hub = SavedProfileHub(profile), SavedProfileHub(profile)
    start = TODAY - timedelta(days=365)

    actual = _history(Store(), hub, asset, start, TODAY)
    expected = _history(Store(), named_hub, named, start, TODAY)

    assert actual == expected
    assert actual[0]  # Qualified price evidence is still returned to shared callers.
    assert {key: value for key, value in asset.items() if key != "name"} == {
        key: value for key, value in named.items() if key != "name"}
    assert ("name" in asset) == ("name" in metadata)
    assert asset.get("name") == metadata.get("name")
    assert hub.calls == named_hub.calls
    assert hub.profile_reads == named_hub.profile_reads


def test_display_name_enrichment_leaves_allocations_and_metrics_identical():
    store = Store([holding("AAA", stock_market="YAHOO"), holding("BBB", stock_market="YAHOO")])
    profile = {"exchange": "NYSE", "currency": "USD"}
    before = SavedProfileHub(profile)
    after = SavedProfileHub({**profile, "name": "Cached company name"})
    assets = optimization_universe(store, before, currency="USD", today=TODAY)["assets"]
    payload = {"currency": "USD", "asset_ids": [row["id"] for row in assets]}
    old = optimize_portfolio(store, before, payload, today=TODAY)
    new = optimize_portfolio(store, after, payload, today=TODAY)
    assert old["status"] == new["status"] == "ok"
    for key in ("solution", "current", "minimum_variance", "frontier", "covariance", "intervals", "warnings"):
        assert new[key] == old[key]
