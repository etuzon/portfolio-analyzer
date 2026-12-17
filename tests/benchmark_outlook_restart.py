"""Opt-in startup and scheduler drill on a newly created temporary installation."""
import multiprocessing
from pathlib import Path
from tempfile import TemporaryDirectory
import threading


from isolated_runtime import ERROR, identity, require_pytest_runtime, verify


def _startup(initial, expected):
    if multiprocessing.parent_process() is None:
        raise RuntimeError(ERROR)
    verify(expected)
    import socket
    from unittest.mock import patch
    from fastapi.testclient import TestClient

    # Both processes inherit only the disposable test location and example config.
    with patch.object(socket.socket, "connect", side_effect=AssertionError("no network")):
        from app import main
        reviewed = threading.Event()
        review = main._review_outlook

        def on_start():
            review()
            reviewed.set()

        with (patch.object(main, "_review_outlook", on_start),
              patch.object(main, "_refresh_portfolio_fx_history", lambda: None),
              TestClient(main.app, base_url="https://localhost:6443") as client):
            assert reviewed.wait(15)
            job = main.scheduler.get_job("company-outlook-monitor")
            assert job.coalesce and job.max_instances == 1 and job.misfire_grace_time == 3600
            assert job.trigger.interval.total_seconds() == 86400
            api = "/api/company-outlook/monitor"
            assert client.get(api).status_code == 401
            login = "/api/auth/login"
            new = "Temporary-Restart-Only-82!"
            if initial:
                auth = client.post(login, json=dict(username="admin", password="admin")).json()
                assert client.post("/api/auth/change-password", headers={"X-CSRF-Token": auth["csrf_token"]},
                                   json=dict(current_password="admin", new_password=new, confirm_password=new)).status_code == 200
                from app import local_portfolio
                from test_outlook_validation import save_forecast, evaluate
                clock = {"now": "2025-06-01T12:00:00Z"}
                with patch.object(local_portfolio, "_now", lambda: clock["now"]):
                    row = save_forecast(main.local_store)
                    evaluate(main.local_store, clock, row, correct=False)
            else:
                assert client.post(login, json=dict(username="admin", password=new)).status_code == 200
            data = client.get(api).json()
            assert len(data["reviews"]) == 1
            assert data["gate"]["eligible_count"] == 1 and data["gate"]["matched_count"] == 0
            assert not data["director"]["promotion"] and not data["releases"]


def test_two_application_starts(monkeypatch):
    context = multiprocessing.get_context("spawn")
    with TemporaryDirectory(prefix="portfolio-pytest-", dir=require_pytest_runtime()) as installation:
        monkeypatch.setenv("DATA_DIR", installation)
        for initial in (True, False):
            process = context.Process(target=_startup, args=(initial, identity(Path(installation))))
            process.start()
            process.join(60)
            if process.is_alive():
                process.kill()
                process.join()
            assert process.exitcode == 0
