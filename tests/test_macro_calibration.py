from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest

from app import macro_calibration as calibration
from app.local_portfolio import LocalPortfolioStore
from test_auth import _auth_environment, _change_password, _client, _login


START = datetime(2025, 1, 10, 10, tzinfo=timezone.utc)
URL = "https://fred.stlouisfed.org/series/DGS2"


def forecast(day=START, cycle="January", chance=.8, node="inc_2y_up"):
    return {
        "model_version": calibration.model_catalog()["version"], "workflow": "increase", "node": node,
        "probability": chance, "cycle": cycle, "criterion": "Two-year yield closes above the specified starting yield",
        "horizon": (day.date() + timedelta(days=2)).isoformat(),
    }


def finish(store, record, outcome, day):
    return calibration.resolve(store, "owner", record["id"],
                               {"outcome": outcome, "observed_on": record["horizon"], "source_url": URL}, day)


def test_timestamped_immutable_forecasts_and_excluded_outcomes(tmp_path):
    store = LocalPortfolioStore(tmp_path / "local.sqlite3")
    payload = forecast()
    # A double click and a competing browser tab receive the same immutable receipt.
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: calibration.freeze(store, "owner", payload, START), range(2)))
    first, = responses[0]["records"]
    assert responses[1] == responses[0]
    assert first["conditions"] == ["Federal Reserve raises interest rates", "Fed target surprise is at least 1 bp above futures pricing"]
    assert first["observation_start"] == first["frozen_at"] == START.isoformat()
    assert first["baseline"] == {"probability": None, "observations": 0, "cycles": 0}
    with pytest.raises(calibration.CalibrationError, match="already_frozen"):
        calibration.freeze(store, "owner", {**payload, "probability": .3}, START)
    with pytest.raises(calibration.CalibrationError, match="window_open"):
        finish(store, first, "occurred", START + timedelta(days=2))
    with pytest.raises(calibration.CalibrationError, match="forecast_not_found"):
        calibration.resolve(store, "other", first["id"], {"outcome": "occurred", "source_url": URL}, START + timedelta(days=3))
    with pytest.raises(calibration.CalibrationError, match="invalid_source"):
        calibration.resolve(store, "owner", first["id"], {"outcome": "occurred", "source_url": "data:text/plain,anon"})
    resolved = finish(store, first, "occurred", START + timedelta(days=3))
    assert resolved == finish(store, first, "occurred", START + timedelta(days=4))
    with pytest.raises(calibration.CalibrationError, match="already_resolved"):
        finish(store, first, "inconclusive", START + timedelta(days=4))
    for day, outcome in [(4, "conditioning_absent"), (9, "inconclusive")]:
        at = START + timedelta(days=day)
        record = calibration.freeze(store, "owner", forecast(at, str(day)), at)["records"][0]
        finish(store, record, outcome, at + timedelta(days=3))
    summary = calibration.read(store, "owner", "increase")["summary"]
    assert (summary["graded"], summary["cycles"], summary["pending"], summary["ungraded"]) == (1, 1, 0, 2)
    assert summary["brier"] == pytest.approx(.04)
    assert calibration.read(store, "other", "increase")["records"] == []


def test_scored_observation_has_to_follow_freeze_and_belong_to_its_window(tmp_path):
    store = LocalPortfolioStore(tmp_path / "local.sqlite3")
    receipt = calibration.freeze(store, "owner", forecast(), START)["records"][0]
    observed = {"outcome": "occurred", "source_url": URL}
    later = START + timedelta(days=45)
    for fields, error in [
        ({}, "invalid_observation_date"),
        ({"observed_on": "2025-01-09"}, "observation_outside_window"),
        ({"observed_on": "2025-01-13"}, "observation_outside_window"),
        ({"observed_on": "2025-01-10"}, "same_day_needs_time"),
        ({"observed_on": "2025-01-10", "observed_time": "11:59"}, "observation_outside_window"),
        ({"observed_on": "2025-01-10", "observed_time": "12:00"}, "observation_outside_window"),
        ({"outcome": "did_not_occur", "observed_on": "2025-01-11"}, "incomplete_observation_window"),
        ({"outcome": "did_not_occur", "observed_on": "2025-01-12", "observed_time": "09:00"}, "incomplete_observation_window"),
    ]:
        with pytest.raises(calibration.CalibrationError, match=error):
            calibration.resolve(store, "owner", receipt["id"], {**observed, **fields}, later)
    result = calibration.resolve(store, "owner", receipt["id"],
                                 {**observed, "observed_on": "2025-01-10", "observed_time": "12:01"}, later)
    assert result["summary"]["graded"] == 1 and result["records"][0]["resolution"]["recorded_at"] == later.isoformat()
    legacy = {**result["records"][0], "observation_start": None}
    assert calibration.response([legacy], "increase")["summary"]["graded"] == 0
    missing_date = {**receipt, "resolution": {"outcome": "occurred", "source_url": URL, "recorded_at": later.isoformat()}}
    assert calibration.response([missing_date], "increase")["summary"]["ungraded"] == 1
    subsequent = {**receipt, "cycle": "Next", "frozen_at": (later + timedelta(days=1)).isoformat()}
    assert calibration._historical_baseline([legacy, missing_date], subsequent)["probability"] is None


def test_frozen_baseline_uses_only_previously_resolved_other_cycles(tmp_path):
    store = LocalPortfolioStore(tmp_path / "local.sqlite3")
    def add(at_day, cycle, probability):
        at = START + timedelta(days=at_day)
        return calibration.freeze(store, "owner", forecast(at, cycle, probability), at)["records"][0]

    jan = add(0, "A", .8)
    pending = add(1, "B", .25)
    finish(store, jan, "occurred", START + timedelta(days=3))
    # Cycle B's forecast still awaits an outcome. Reusing A excludes cycle A's own history.
    same_cycle = add(4, "a", .5)
    assert same_cycle["baseline"]["probability"] is None
    before = add(5, "C", .9)
    assert before["baseline"]["probability"] is None
    finish(store, pending, "did_not_occur", START + timedelta(days=5, hours=1))
    finish(store, same_cycle, "did_not_occur", START + timedelta(days=7))
    after = add(8, "D", .2)
    assert after["baseline"] == {"cycles": 2, "observations": 3, "probability": .25}
    result = finish(store, after, "did_not_occur", START + timedelta(days=11))
    by_id = {row["id"]: row for row in result["records"]}
    assert by_id[before["id"]]["baseline"]["probability"] is None
    summary = result["summary"]
    assert (summary["graded"], summary["cycles"], summary["paired"], summary["pending"]) == (4, 3, 1, 1)
    assert summary["brier"] == pytest.approx(((.04 + .25) / 2 + .25**2 + .2**2) / 3)
    assert summary["paired_brier"] == pytest.approx(.04)
    assert summary["baseline_brier"] == pytest.approx(.25**2)
    assert sum(row["count"] for row in summary["bands"]) == 4
    retired = {**by_id[after["id"]], "model_version": "older-model"}
    isolated = calibration.response([retired], "increase")
    assert isolated["records"] == [retired] and isolated["summary"]["graded"] == 0
    assert isolated["summary"]["brier"] is None


def test_private_receipts_survive_portfolio_import_and_do_not_change_valuation(tmp_path):
    store = LocalPortfolioStore(tmp_path / "local.sqlite3")
    portable, token = store.export_data(), store.change_token()
    frozen = calibration.freeze(store, "owner", forecast(), START)
    record, = frozen["records"]
    assert store.change_token() == token
    assert store.export_data()["data"] == portable["data"]
    portable["data"]["macro_forecast_receipts"] = [{"id": record["id"], "owner": "other", "frozen": "{}"}]
    store.import_data(portable)
    assert calibration.read(store, "owner", "increase") == frozen
    assert calibration.read(store, "other", "increase")["records"] == []
    finish(store, record, "occurred", START + timedelta(days=3))
    assert store.change_token() == token
    restored_path = tmp_path / "restored.sqlite3"
    restored_path.write_bytes(store.sqlite_snapshot_bytes())
    restored = calibration.read(LocalPortfolioStore(restored_path), "owner", "increase")
    assert restored["summary"]["brier"] == pytest.approx(.04)


def test_calibration_uses_authenticated_owner_and_jerusalem_horizon(tmp_path, monkeypatch):
    auth = _auth_environment(tmp_path, monkeypatch)
    path = "/api/market-research/macro-calibration"
    writer, reader = _client(), _client()
    assert writer.get(path, params={"workflow": "increase"}).status_code == 401
    admin = _change_password(writer, _login(writer), "admin", "Calibration-admin-01")
    headers = {"X-CSRF-Token": admin["csrf_token"]}
    auth.create_user({"first_name": "Read", "last_name": "Only", "username": "reader",
                      "password": "Calibration-reader-01", "role": "Viewer"})
    viewer = _change_password(reader, _login(reader, "reader", "Calibration-reader-01"), "Calibration-reader-01", "Calibration-reader-02")
    current = datetime.now(calibration.LOCAL_ZONE)
    payload = forecast(current)
    assert writer.post(path, json=payload).status_code == 403
    assert reader.post(path, headers={"X-CSRF-Token": viewer["csrf_token"]}, json=payload).status_code == 403
    for fields in [
        {"probability": None}, {"probability": True}, {"probability": 1.01}, {"node": "unknown"},
        {"model_version": "old"}, {"cycle": " "}, {"horizon": current.date().isoformat()},
    ]:
        assert writer.post(path, headers=headers, json={**payload, **fields}).status_code == 422
    frozen = writer.post(path, headers=headers, json={**payload, "probability": 0})
    assert frozen.status_code == 200
    record, = frozen.json()["records"]
    assert record["probability"] == 0
    assert reader.get(path, params={"workflow": "increase"}).json()["records"] == []
    viewer_export = reader.get("/api/local/export")
    assert viewer_export.status_code == 200 and record["id"] not in viewer_export.text
    premature = writer.post(path + "/" + record["id"] + "/outcome", headers=headers,
                            json={"outcome": "occurred", "source_url": URL})
    assert premature.status_code == 409 and premature.json()["detail"]["code"] == "window_open"
    # 22:30 UTC is already the next local date in winter.
    late = START.replace(hour=22, minute=30)
    with pytest.raises(calibration.CalibrationError, match="invalid_horizon"):
        calibration.freeze(LocalPortfolioStore(tmp_path / "second.sqlite3"), "other",
                           {**forecast(late), "horizon": "2025-01-11"}, late)
