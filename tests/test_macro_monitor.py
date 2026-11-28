from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app import macro_monitor as monitor


TODAY = datetime.now(ZoneInfo("Asia/Jerusalem")).date()


class MemoryStore:
    def __init__(self):
        self.saved = {}

    def get_preference(self, key, default):
        return self.saved.get(key, default)

    def set_preference(self, key, value):
        self.saved[key] = value


def position(symbol, value, sector):
    return {"item": {"holding": {"symbol": symbol, "sector": sector, "asset_class": "EQUITY", "currency": "ILS"}},
            "value": value}


def estimate(scope, value=.5, horizon_days=7):
    return {"status": "estimated", "scope": scope, "calculated_on": TODAY.isoformat(),
            "observed_on": TODAY.isoformat(), "horizon": (TODAY + timedelta(days=horizon_days)).isoformat(),
            "probabilities": {scope: value}}


def test_signed_alerts_use_shared_model_and_absolute_probability():
    estimates = {scope: estimate(scope) for scope in ("china_stimulus", "china_downturn")}
    rule = monitor.validate_rule({"scope": "all", "sides": ["upside", "downside"], "threshold": .4,
                                  "enabled": True}, "owner")
    positions = [position("MAT", 100, "Materials"), position("OTHER", 300, "Health Care")]
    results = {row["id"]: row for row in monitor.evaluate(rule, estimates, positions, "ILS")}
    up, = results["china_stimulus"]["matches"]
    down, = results["china_downturn"]["matches"]
    assert (up["side"], up["holdings"]) == ("upside", ["MAT"])
    assert up["amount"] == pytest.approx(1.701)
    assert up["pct"] == pytest.approx(.42525)
    assert down["side"] == "downside"
    assert down["amount"] == pytest.approx(-1.96875)
    assert results["increase"]["status"] == "unavailable"
    positions[0]["value"] = -100
    results = {row["id"]: row for row in monitor.evaluate(rule, estimates, positions, "ILS")}
    short, = results["china_stimulus"]["matches"]
    assert short["side"] == "downside"
    assert short["amount"] == pytest.approx(-1.701)


def test_monitor_check_tracks_episode_and_missing_evidence():
    portfolio = [position("MAT", 100, "Materials"), position("OTHER", 300, "Health Care")]
    permission = True
    value = .5
    calls = []

    def research(scope):
        calls.append(scope)
        return estimate(scope, value) if value is not None else {"status": "insufficient_evidence"}

    service = monitor.MacroMonitor(MemoryStore(), lambda owner: permission, lambda: (portfolio, "ILS"), research, lambda: TODAY)
    service.save({"scope": "china_stimulus", "sides": ["upside"], "threshold": .4, "enabled": True}, "owner")
    service.run()
    first, = service.public_state()["alarms"]
    assert calls == ["china_stimulus"]
    service.run()
    assert service.public_state()["alarms"][0]["episode"] == first["episode"]
    value = None
    service.run()
    assert not service.public_state()["alarms"]
    assert service.public_state()["runs"][0]["status"] == "partial"
    value = .5
    service.run()
    assert service.public_state()["alarms"][0]["episode"] == first["episode"]
    value = .1
    service.run()
    assert not service.public_state()["alarms"]
    value = .5
    service.run()
    assert service.public_state()["alarms"][0]["episode"] != first["episode"]
    permission = False
    last_calls = len(calls)
    service.run()
    assert len(calls) == last_calls
    assert not service.public_state()["alarms"]


def test_stale_quotes_or_missing_currency_cannot_inflate_threshold():
    item = {"holding": {"symbol": "US", "currency": "USD", "asset_class": "EQUITY", "market_value": 10},
            "price_ranges": {"1m": {"current": 10, "current_date": TODAY.isoformat()}}}
    quote = {"pair": "USD/ILS", "quote": {"rate": 3.5, "time": TODAY.isoformat()}}
    assert monitor.positions_for_monitor([item], [], "ILS", TODAY) is None
    positions = monitor.positions_for_monitor([item], [quote], "ILS", TODAY)
    assert positions[0]["value"] == 35
    quote["quote"]["time"] = (TODAY - timedelta(days=8)).isoformat()
    assert monitor.positions_for_monitor([item], [quote], "ILS", TODAY) is None


def test_alert_uses_only_approved_case_until_expiry_and_prefers_fresh_published_estimate():
    scope = "china_stimulus"
    today = TODAY
    proposal = {**estimate(scope, .5), "method": "ai_assumption", "range": {"low": .25, "high": .75}}
    latest = proposal
    portfolio = [position("MAT", 100, "Materials"), position("OTHER", 300, "Health Care")]
    service = monitor.MacroMonitor(MemoryStore(), lambda _: True, lambda: (portfolio, "ILS"),
                                   lambda _: latest, lambda: today)
    payload = {"scope": scope, "sides": ["upside"], "threshold": .01, "enabled": True}
    issued = service.remember_estimate(proposal, "alice")
    service.save(payload, "alice")
    service.run()
    assert service.public_state()["runs"][0]["checked"] == 0

    high = {**issued, "selected_case": "high"}
    for changed, owner in [({**high, "probabilities": {scope: .9}}, "alice"),
                           ({**high, "selected_case": "unknown"}, "alice"), (high, "bob")]:
        with pytest.raises(ValueError, match="invalid_approval"):
            service.save({**payload, "approved_ai_estimates": {scope: changed}}, owner)
    service.save({**payload, "approved_ai_estimates": {scope: high}}, "alice")
    with pytest.raises(ValueError, match="invalid_approval"):
        service.save({**payload, "approved_ai_estimates": {scope: {**issued, "selected_case": "low"}}}, "bob")
    service.save({**payload, "approved_ai_estimates": {scope: high}}, "bob")
    service.run()
    alarm, = service.public_state()["alarms"]
    assert alarm["amount"] == pytest.approx(1.701 * .75 / .5)
    assert alarm["ai_assumptions"][scope] == high
    assert alarm["ai_assumption_scopes"] == [scope]

    latest = estimate(scope, .25)
    service.run()
    alarm, = service.public_state()["alarms"]
    assert alarm["ai_assumption_scopes"] == []
    assert alarm["amount"] == pytest.approx(1.701 * .25 / .5)
    latest = {"status": "insufficient_evidence"}
    today = TODAY + timedelta(days=7)
    service.run()
    assert service.public_state()["runs"][0]["checked"] == 0
    with pytest.raises(ValueError, match="invalid_approval"):
        service.save({**payload, "approved_ai_estimates": {scope: high}}, "alice")
