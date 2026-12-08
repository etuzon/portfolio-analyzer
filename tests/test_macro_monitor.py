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


def portfolio():
    return [
        {"item": {"holding": {"symbol": "BULLION", "asset_class": "ETF", "name": "Physical Gold Bullion Fund"}}, "value": 100},
        {"item": {"holding": {"symbol": "HY", "asset_class": "BOND", "name": "High Yield Corporate Bond"}}, "value": 100},
        {"item": {"holding": {"symbol": "HEALTH", "asset_class": "EQUITY", "sector": "Health Care"}}, "value": 200},
    ]


def estimate(scope, value=.5, horizon_days=7):
    return {"status": "estimated", "scope": scope, "calculated_on": TODAY.isoformat(),
            "observed_on": TODAY.isoformat(), "horizon": (TODAY + timedelta(days=horizon_days)).isoformat(),
            "probabilities": {scope: value}}


def test_signed_alerts_use_shared_model_and_absolute_probability():
    estimates = {scope: estimate(scope) for scope in ("russia_ukraine", "global_credit")}
    rule = monitor.validate_rule({"scope": "all", "sides": ["upside", "downside"], "threshold": .4,
                                  "enabled": True}, "owner")
    positions = portfolio()
    results = {row["id"]: row for row in monitor.evaluate(rule, estimates, positions, "ILS")}
    up, = results["russia_ukraine"]["matches"]
    down, = results["global_credit"]["matches"]
    assert (up["side"], up["holdings"]) == ("upside", ["BULLION"])
    assert up["amount"] == pytest.approx(2.1)
    assert up["pct"] == pytest.approx(.525)
    assert down["side"] == "downside"
    assert down["amount"] == pytest.approx(-3.4153)
    assert results["increase"]["status"] == "unavailable"
    positions[0]["value"] = -100
    results = {row["id"]: row for row in monitor.evaluate(rule, estimates, positions, "ILS")}
    short, = results["russia_ukraine"]["matches"]
    assert short["side"] == "downside"
    assert short["amount"] == pytest.approx(-2.1)


def test_impossible_hold_clears_both_branches_without_local_odds():
    fed = {**estimate("fed"), "probabilities": {"increase": .4, "decrease": .6, "unchanged": 0}}
    rule = monitor.validate_rule({"scope": "all", "sides": ["downside"], "threshold": .3, "enabled": True}, "owner")
    rows = {row["id"]: row for row in monitor.evaluate(rule, {"fed": fed}, portfolio(), "ILS")}
    for branch in ("unchanged", "quiet_hold"):
        assert rows[branch] == {"id": branch, "status": "checked", "matches": []}


def test_monitor_flags_only_the_scenario_with_conflicting_guidance_chances():
    estimates = {scope: estimate(scope) for scope in ("fed", "local", "russia_ukraine")}
    estimates["fed"]["probabilities"] = {"increase": .2, "decrease": .2, "unchanged": .6}
    rule = monitor.validate_rule({"scope": "all", "sides": ["upside"], "threshold": .4, "enabled": True,
                                  "assumptions": {"modelVersion": monitor.MODEL_VERSION, "overrides": {
                                      "quiet_guidance_up": .8, "quiet_guidance_down": .75}}}, "owner")
    rows = {row["id"]: row for row in monitor.evaluate(rule, estimates, portfolio(), "ILS")}
    assert rows["quiet_hold"] == {"id": "quiet_hold", "status": "invalid_assumptions", "matches": []}
    assert rows["russia_ukraine"]["status"] == "checked"
    assert rows["russia_ukraine"]["matches"][0]["side"] == "upside"
    rule["scope"] = "quiet_hold"
    for down in (.2, .1, None):
        rule["assumptions"]["overrides"]["quiet_guidance_down"] = down
        assert monitor.evaluate(rule, estimates, portfolio(), "ILS") == [
            {"id": "quiet_hold", "status": "checked", "matches": []}]


def test_monitor_check_tracks_episode_and_missing_evidence():
    permission = True
    value = .5
    calls = []

    def research(scope):
        calls.append(scope)
        return estimate(scope, value) if value is not None else {"status": "insufficient_evidence"}

    service = monitor.MacroMonitor(MemoryStore(), lambda owner: permission, lambda: (portfolio(), "ILS"), research, lambda: TODAY)
    service.save({"scope": "russia_ukraine", "sides": ["upside"], "threshold": .4, "enabled": True}, "owner")
    service.run()
    first, = service.public_state()["alarms"]
    assert calls == ["russia_ukraine"]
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
    scope = "russia_ukraine"
    today = TODAY
    proposal = {**estimate(scope, .5), "method": "ai_assumption", "range": {"low": .25, "high": .75}}
    latest = proposal
    service = monitor.MacroMonitor(MemoryStore(), lambda _: True, lambda: (portfolio(), "ILS"),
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
    assert alarm["amount"] == pytest.approx(2.1 * .75 / .5)
    assert alarm["ai_assumptions"][scope] == high
    assert alarm["ai_assumption_scopes"] == [scope]

    latest = estimate(scope, .25)
    service.run()
    alarm, = service.public_state()["alarms"]
    assert alarm["ai_assumption_scopes"] == []
    assert alarm["amount"] == pytest.approx(2.1 * .25 / .5)
    latest = {"status": "insufficient_evidence"}
    today = TODAY + timedelta(days=7)
    service.run()
    assert service.public_state()["runs"][0]["checked"] == 0
    with pytest.raises(ValueError, match="invalid_approval"):
        service.save({**payload, "approved_ai_estimates": {scope: high}}, "alice")
