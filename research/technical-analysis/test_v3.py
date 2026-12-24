"""Synthetic controller and negative controls. Never open the original campaign."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from threading import Thread

import numpy as np
import pytest

import journal
import v3
import v3_audit
import v3_ml as ml


def test_mutating_outer_labels_cannot_change_fits_or_predictions():
    rng = np.random.default_rng(42)
    rows = []
    for year, month in ((2019, 1), (2020, 1), (2020, 7), (2021, 1)):
        for i in range(104):
            day = f"{year}-{month:02}-03"
            x = rng.normal(size=12).tolist()
            if i % 4 == 0:
                x[1] = None
            rows.append(
                dict.fromkeys(ml.FIELDS, day)
                | {
                    "x": x,
                    "ticker": str(i),
                    "fold": year,
                    "actual": i % 2,
                    "matched": int(i > 10),
                    "eligible": int(year == 2021),
                    "controls": {},
                }
            )
    first = ml.fold(rows, "standard", 2021)
    for row in rows:
        if row["eligible"]:
            row["actual"] = 1 - row["actual"]
            row["controls"]["cycle_1"] = 0.999
    second = ml.fold(rows, "standard", 2021)
    assert first["models"] == second["models"]
    assert len(first["rows"]) == 104
    for a, b in zip(first["rows"], second["rows"], strict=True):
        assert a["predictions"] == b["predictions"]
        p = a["predictions"]
        assert p["ensemble"] == pytest.approx(np.mean([p[k] for k in ml.GRID]))
    for model in first["models"].values():
        best = min(model["trials"], key=lambda v: v["brier"])
        assert (best["width"], best["param"]) == (model["width"], model["param"])


@pytest.fixture
def job(tmp_path, monkeypatch):
    source = tmp_path / "sample.csv"
    source.write_text("synthetic")
    legacy = journal.Journal(tmp_path / "history", source)
    cycles = [{"cycle": n, "audit": "passed", "stagnation": 0} for n in range(1, 4)]
    legacy.save(dict(journal.initial(), state="finished", cycles=cycles))
    saved = legacy.file.read_bytes()
    campaign = v3.Campaign(legacy)
    workers = []
    calls = []

    def launch(*args, pass_fds, **kwargs):
        workers.append(os.dup(pass_fds[0]))

    def finish():
        fd = workers.pop()
        try:
            campaign.work()
        finally:
            os.close(fd)
        return campaign.status()

    def fold(rows, mode, year):
        calls.append((mode, year))
        return {"mode": mode, "year": year}

    monkeypatch.setattr(v3.subprocess, "Popen", launch)
    monkeypatch.setattr(v3, "history_snapshot", lambda j, **kwargs: ({"id": journal.digest(j.source)}, {}))
    monkeypatch.setattr(ml, "prepare", lambda *args: {key: [] for key in ml.MODES})
    monkeypatch.setattr(ml, "fold", fold)
    monkeypatch.setattr(ml, "report", lambda group: {"years": len(group)})
    monkeypatch.setattr(ml, "decide", lambda r: {"reason": "no_untouched", "results": r})
    monkeypatch.setattr(v3_audit, "verify", lambda *args: {"status": "passed"})
    yield campaign, finish, calls
    for fd in workers:
        os.close(fd)
    assert legacy.file.read_bytes() == saved


def test_atomic_pause_resume_and_closed_campaign(job, monkeypatch):
    campaign, finish, calls = job
    fold = ml.fold

    def pause(*args):
        if len(calls) == 2:
            campaign.change("stop", {})
        return fold(*args)

    monkeypatch.setattr(ml, "fold", pause)
    campaign.change("start", {"revision": 0})
    assert campaign.acquire() is None
    state = finish()
    assert state["state"] == "paused" and state["done"] == 3
    assert state["results"] is None
    campaign.change("resume", {"revision": state["revision"]})
    state = finish()
    assert state["state"] == "finished" and calls == v3.FOLDS
    assert state["results"]["guarded"]["years"] == 6
    with pytest.raises(journal.Problem, match="invalid_state"):
        campaign.change("start", {})
    (campaign.path / "guarded-2023" / "fold.json").write_text("{}")
    assert campaign.status()["state"] == "blocked" and campaign.status()["results"] is None


def test_failed_qa_is_terminal(job, monkeypatch):
    campaign, finish, _ = job

    def veto(*args):
        raise ValueError("audit_test_missing")

    monkeypatch.setattr(v3_audit, "verify", veto)
    campaign.change("start", {})
    state = finish()
    assert (state["state"], state["reason"]) == ("blocked", "qa_blocked")
    assert not (campaign.path / "director").exists() and not state["can_resume"]


def test_interrupted_worker_and_source_change(job):
    campaign, finish, calls = job
    with campaign.locked() as s:
        s.update(state="running", stage="model")
        campaign.save(s)
    assert campaign.status()["reason"] == "interrupted"
    campaign.change("resume", {})
    campaign.change("stop", {})
    assert finish()["state"] == "paused"
    campaign.source.write_text("different")
    assert campaign.status()["reason"] == "input_changed" and not campaign.status()["can_resume"]
    with pytest.raises(journal.Problem, match="input_changed"):
        campaign.change("resume", {})
    assert not calls
    campaign.source.write_text("synthetic")
    assert campaign.status()["can_resume"]


def test_reject_untracked_checkpoint(job):
    campaign, finish, calls = job
    campaign.change("start", {})
    campaign.change("stop", {})
    assert finish()["state"] == "paused"
    journal.checkpoint(campaign.path, "standard-2021", lambda p: journal.write(p / "fold.json", b"{}"))
    with pytest.raises(journal.Problem, match="integrity"):
        campaign.change("resume", {})
    assert campaign.status()["state"] == "blocked" and not calls


def test_token_origin_body_and_concurrent_commands(job):
    campaign, finish, _ = job
    with v3.server(campaign.legacy, 0) as http:
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()

        def request(payload, **headers):
            client = HTTPConnection(*http.server_address, timeout=3)
            try:
                client.request(
                    "POST",
                    "/api/v3/start",
                    json.dumps(payload),
                    {"Content-Type": "application/json", "X-Research-Token": http.token, **headers},
                )
                response = client.getresponse()
                return response.status, json.loads(response.read())
            finally:
                client.close()

        try:
            valid = {"revision": 0}
            assert request(valid, **{"X-Research-Token": "wrong"})[0] == 403
            assert request(valid, Origin="https://example.invalid")[0] == 403
            assert request({"revision": False})[0] == 400
            assert request(valid | {"goal": 0.3})[0] == 400
            with ThreadPoolExecutor(max_workers=2) as pool:
                replies = list(pool.map(request, [valid, valid]))
            assert sorted(code for code, _ in replies) == [200, 409]
            assert next(r["error"] for code, r in replies if code == 409) == "stale"
            campaign.change("stop", {})
            assert finish()["state"] == "paused"
        finally:
            http.shutdown()
            thread.join(timeout=3)


def test_even_perfect_development_results_cannot_validate():
    winners = [
        {
            "model": name,
            "brier": 0.0,
            "ece": 0.0,
            "bias": 0.0,
            "comparisons": {"cycle_3": {"gain": 0.25, "lo": 0.2}},
        }
        for name in ml.CANDIDATES
    ]
    decision = ml.decide(
        {
            key: {"rankings": winners, "matched": 2000, "tickers": 100, "blocks": 20, "years": 6}
            for key in ml.MODES
        }
    )
    assert all(decision["historical_gates"].values())
    assert decision["action"] == "stop"
    assert decision["acceptance"] == {
        "target": 0.15,
        "brier": None,
        "untouched_n": 0,
        "accepted": False,
        "promotion": False,
    }


@pytest.mark.parametrize("state,action", [("idle", "start"), ("paused", "resume")])
def test_missing_legacy_archive_disables_actions_before_mutation(tmp_path, monkeypatch, state, action):
    legacy = journal.Journal(tmp_path / "v2", tmp_path / "file.csv")
    legacy.source.write_text("fixture")
    monkeypatch.setattr(v3.workflow, "fingerprint", lambda _: {"test": True})
    cycles = [{"cycle": n, "audit": "passed", "stagnation": 0, "sha256": "no_file"} for n in range(1, 4)]
    legacy.save(dict(journal.initial(), state="finished", cycles=cycles, fingerprint={"test": True}))
    campaign = v3.Campaign(legacy)
    campaign.save(dict(journal.initial(), state=state))
    before = campaign.file.read_bytes()
    status = campaign.status()
    assert status["state"] == "blocked" and not status["can_" + action]
    with pytest.raises(journal.Problem, match="integrity"):
        campaign.change(action, {})
    assert campaign.file.read_bytes() == before
