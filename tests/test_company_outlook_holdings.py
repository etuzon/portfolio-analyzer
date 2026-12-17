from copy import deepcopy
from datetime import datetime, timezone
from threading import Event
from time import monotonic, sleep
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.company_outlook_holdings import ENDPOINT, HoldingsOutlookRuns


class Preferences:
    def __init__(self):
        self.values = {}

    def get_preference(self, name, default):
        return deepcopy(self.values.get(name, default))

    def set_preference(self, name, value):
        self.values[name] = deepcopy(value)


class Scheduler:
    def __init__(self):
        self.jobs = {}

    def get_job(self, name):
        return self.jobs.get(name)

    def add_job(self, function, trigger, *, id, **options):
        self.jobs[id] = SimpleNamespace(
            run=function, trigger=trigger, options=options,
            next_run_time=datetime(2026, 12, 14, 8, tzinfo=timezone.utc),
        )

    def remove_job(self, name):
        del self.jobs[name]


@pytest.fixture
def environment():
    store, scheduler = Preferences(), Scheduler()
    owners = {"editor"}
    calls = []

    def annual(candidate):
        calls.append(("annual", candidate["symbol"]))
        return {"status": "scored", "score": 72, "annual_status": "scored", "quarter_status": "reused"}

    def recent(candidate):
        calls.append(("recent", candidate["symbol"]))
        return {"status": "unavailable", "reason": "insufficient_comparison"}

    candidates = lambda: [{"symbol": "ACME", "market": "NYSE"}, {"symbol": "acme", "market": "nyse"}]
    service = HoldingsOutlookRuns(lambda: store, lambda: scheduler, owners.__contains__, candidates, annual, recent)
    return SimpleNamespace(store=store, scheduler=scheduler, owners=owners, calls=calls, service=service)


def client_for(service, role):
    app = FastAPI()
    app.include_router(service.router())

    @app.middleware("http")
    async def actor(request, next_handler):
        request.state.auth_user = {"role": role, "id": "editor"}
        return await next_handler(request)

    return TestClient(app)


def finished(service, *modes):
    deadline = monotonic() + 3
    while monotonic() < deadline:
        runs = service.status()["runs"]
        if all(runs[mode] and runs[mode]["status"] != "running" for mode in modes):
            return runs
        sleep(0.01)
    raise AssertionError("Holding outlook workers did not finish")


def test_manual_batch_deduplicates_holdings_and_exposes_separate_outcomes(environment):
    service = environment.service
    viewer = client_for(service, "Viewer")
    operator = client_for(service, "Operator")
    assert viewer.get(ENDPOINT).json()["runs"] == {"annual": None, "recent": None}
    assert viewer.post(f"{ENDPOINT}/run").status_code == 403
    assert viewer.put(f"{ENDPOINT}/schedules/annual", json={"enabled": True}).status_code == 403
    response = operator.post(f"{ENDPOINT}/run", json={})
    assert response.status_code == 202
    runs = finished(service, "annual", "recent")
    assert environment.calls == [("annual", "ACME"), ("recent", "ACME")]
    assert runs["annual"]["status"] == "completed"
    assert runs["annual"]["items"] == [{
        "symbol": "ACME", "market": "NYSE", "status": "scored", "score": 72,
        "annual_status": "scored", "quarter_status": "reused",
    }]
    assert runs["recent"]["status"] == "partial"
    assert runs["recent"]["items"][0]["reason"] == "insufficient_comparison"
    assert runs["annual"]["total"] == runs["recent"]["checked"] == 1
    for mode in runs:
        assert environment.store.get_preference(f"holding_outlook_{mode}_last_run", None) == runs[mode]


def test_independent_schedules_and_revoked_owner(environment):
    service, scheduler = environment.service, environment.scheduler
    operator = client_for(service, "Operator")
    defaults = operator.get(ENDPOINT).json()["schedules"]
    assert defaults["annual"]["schedule_config"]["frequency"] == "weekly"
    assert defaults["recent"]["schedule_config"]["frequency"] == "daily"
    assert all(not item["enabled"] for item in defaults.values())
    annual = f"{ENDPOINT}/schedules/annual"
    recent = f"{ENDPOINT}/schedules/recent"
    hourly = {"enabled": True, "timezone": "Asia/Jerusalem",
              "schedule_config": {"frequency": "hourly", "interval": 2, "minute": 15}}
    assert operator.put(annual, json=hourly).status_code == 400
    assert operator.put(recent, json={**hourly, "timezone": "No/SuchZone"}).status_code == 400
    assert operator.put(annual, json={"enabled": True}).status_code == 200
    assert operator.put(recent, json=hourly).status_code == 200
    assert set(scheduler.jobs) == {"holding-outlook-annual", "holding-outlook-recent"}
    assert operator.put(annual, json={"enabled": False}).status_code == 200
    assert set(scheduler.jobs) == {"holding-outlook-recent"}
    state = operator.get(ENDPOINT).json()
    assert state["schedules"]["recent"]["timezone"] == "Asia/Jerusalem"
    assert state["schedules"]["recent"]["next_run"]
    assert "owner_id" not in state["schedules"]["recent"]
    scheduler.jobs["holding-outlook-recent"].run()
    assert finished(service, "recent")["recent"]["trigger"] == "scheduled"
    assert environment.calls == [("recent", "ACME")]
    environment.owners.clear()
    scheduler.jobs["holding-outlook-recent"].run()
    assert service.status()["runs"]["recent"]["failure_reason"] == "owner_not_authorized"
    assert environment.calls == [("recent", "ACME")]
    disabled = operator.put(recent, json={"enabled": False, "timezone": "No/SuchZone"})
    assert disabled.status_code == 200
    assert disabled.json()["schedules"]["recent"]["timezone"] == "Asia/Jerusalem"
    assert "holding-outlook-recent" not in scheduler.jobs


def test_repeated_start_joins_active_mode_and_restart_retains_checked_items(environment):
    entered, released = Event(), Event()
    service = environment.service

    def pending(candidate):
        entered.set()
        assert released.wait(3)
        raise RuntimeError("provider token SECRET")

    service._checks["annual"] = pending
    try:
        first = service.start("annual")["runs"]["annual"]
        assert entered.wait(3)
        second = service.start()["runs"]["annual"]
        assert second["id"] == first["id"]
        assert service.status()["runs"]["recent"]["status"] == "running"
        assert not environment.calls
    finally:
        released.set()
    runs = finished(service, "annual", "recent")
    run = runs["annual"]
    assert runs["recent"]["status"] == "partial"
    assert run["status"] == "failed"
    assert run["items"][0]["reason"] == "check_failed"
    assert "SECRET" not in str(run)
    key = "holding_outlook_annual_last_run"
    environment.store.set_preference(key, {**run, "status": "running", "finished_at": None})
    assert service.status()["runs"]["annual"]["status"] == "interrupted"
    assert environment.store.get_preference(key, None)["status"] == "running"
    service.configure()
    interrupted = service.status()["runs"]["annual"]
    assert interrupted["status"] == "interrupted"
    assert interrupted["checked"] == 1
    assert interrupted["items"] == run["items"]
    assert interrupted["finished_at"]


def test_report_component_failure_preserves_available_sibling_status(environment):
    service = environment.service
    service._checks["annual"] = lambda _: {
        "status": "failed", "reason": "annual_analysis_failed", "annual_status": "failed", "quarter_status": "scored",
    }
    service.start("annual")
    run = finished(service, "annual")["annual"]
    assert run["status"] == "partial"
    assert run["items"] == [{
        "symbol": "ACME", "market": "NYSE", "status": "failed", "reason": "annual_analysis_failed",
        "annual_status": "failed", "quarter_status": "scored",
    }]
