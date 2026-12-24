"""Exercise recovery, gates, archive identity and HTTP isolation without external services."""

import io
import json
import os
import shlex
from http.client import HTTPConnection
from threading import Thread
from zipfile import ZipFile

import audit
import director
import engine
import journal
import pytest
import workflow
from journal import Journal, Problem, encoded, write
from run import server


def metrics():
    cell = {
        "side": "above",
        "sessions": 5,
        "matched": 800,
        "matched_gains": 400,
        "eligible": 900,
        "supported": True,
        "v2_ece": 0.02,
        "v2_bias": -0.01,
        "v2_brier": 0.23,
    }
    for name in ("v1", "base", "origin_model"):
        cell[name + "_brier"] = 0.24
        key = "gain_vs_" + name
        cell.update({key: 0.01, key + "_lo": 0.002, key + "_hi": 0.015})
    return [dict(cell, run=mode) for mode in ("standard", "guarded")]


def predictions(p=0.5):
    header = "run,side,sessions,matched,ticker,origin,confirmation,entry,exit,maturity,actual,v2,block\n"
    return (
        header + "".join(f"standard,above,5,1,TKR,{i},b,c,d,e,1,{p},2021Q{i + 1}\n" for i in range(4))
    ).encode()


@pytest.fixture
def campaign(tmp_path, monkeypatch):
    source = tmp_path / "a file's.csv"
    source.write_text("private")
    j = Journal(tmp_path / "some dir", source)
    jobs = []
    calls = []

    def start(*args, pass_fds, **kwargs):
        jobs.append(os.dup(pass_fds[0]))

    def simulate(source, out, cycle):
        calls.append(cycle)
        write(out / "metrics.json", encoded(metrics()))
        write(out / "protocol.json", encoded(engine.protocol(cycle)))
        write(out / "predictions.csv", predictions())

    def finish():
        fd = jobs.pop()
        try:
            workflow.work(j, fd)
        finally:
            os.close(fd)
        return j.status()

    monkeypatch.setattr(journal.subprocess, "Popen", start)
    monkeypatch.setattr(workflow, "fingerprint", lambda path: {"digest": journal.digest(path)})
    monkeypatch.setattr(engine, "run", simulate)
    monkeypatch.setattr(audit, "verify", lambda *a: {"status": "passed"})
    monkeypatch.setattr(director.transport, "executable", lambda: "test")
    monkeypatch.setattr(
        director.transport, "invoke", lambda *a, **k: pytest.fail("Unexpected external review")
    )
    yield j, finish, calls
    for fd in jobs:
        os.close(fd)


def test_stop_resume_stagnation_archive_reproduction(campaign):
    j, finish, calls = campaign
    j.change("start", {})
    assert j.acquire() is None
    with pytest.raises(Problem, match="busy"):
        j.change("start", {})
    with pytest.raises(Problem, match="stale"):
        j.change("stop", {"revision": 0})
    j.change("stop", {})
    assert j.status()["state"] == "stopping"
    s = finish()
    assert s["state"] == "paused" and s["reason"] == "user_stop"
    first = j.archive(1)
    with ZipFile(io.BytesIO(first)) as z:
        cmd = json.loads(z.read("result.json"))["command"]
        assert shlex.split(cmd)[2:] == ["--state-dir", str(j.path), "--csv", str(j.source), "reproduce", "1"]
        assert cmd in z.read("decision/report.md").decode()
        assert z.testzip() is None
    j.change("resume", {"auto": True})
    s = finish()
    assert calls == [1, 2, 3] and s["reason"] == "stagnation" and not s["can_resume"]
    assert j.archive(1) == first
    assert workflow.reproduce(j, 1)["reproduced"]
    with pytest.raises(Problem, match="invalid_state"):
        j.change("resume", {})


def test_interruption_and_changed_inputs(campaign):
    j, finish, calls = campaign
    with j.locked() as s:
        s.update(state="running", active_cycle=1)
        j.save(s)
    assert j.status()["reason"] == "interrupted"
    j.change("resume", {"auto": False})
    assert finish()["reason"] == "single_cycle"
    j.source.write_text("different file")
    j.change("resume", {})
    assert finish()["reason"] == "input_changed" and calls == [1]


def test_verified_archive_required(campaign):
    j, finish, _calls = campaign
    j.change("start", {"auto": False})
    finish()
    (j.path / "cycle-1.zip").write_bytes(b"corrupt")
    assert j.status()["reason"] == "integrity"
    with pytest.raises(Problem, match="integrity"):
        j.change("resume", {})
    with pytest.raises(Problem, match="integrity"):
        j.archive(1)


def test_retry_does_not_repeat_completed_fits(campaign, monkeypatch):
    j, finish, calls = campaign

    def fail(*args):
        raise RuntimeError("sensitive")

    with monkeypatch.context() as m:
        m.setattr(audit, "verify", fail)
        j.change("start", {"auto": False})
        assert finish()["reason"] == "audit_error"
        assert b"sensitive" not in j.file.read_bytes()
    j.change("resume", {})
    assert finish()["reason"] == "single_cycle" and calls == [1]


def test_qa_discrepancy_stops_with_diagnostic(campaign, monkeypatch):
    j, finish, calls = campaign

    def fail(*args):
        raise ValueError("audit_probability")

    monkeypatch.setattr(audit, "verify", fail)
    j.change("start", {})
    s = finish()
    assert s["state"] == "blocked" and not s["can_resume"]
    assert s["cycles"][0]["action"] == "correct" and not s["cycles"][0]["improved"]
    assert calls == [1]
    with ZipFile(io.BytesIO(j.archive(1))) as z:
        assert b"audit_probability" in z.read("audit/checks.json")


def test_opt_in_review_only_receives_aggregates(campaign, monkeypatch):
    j, finish, _calls = campaign
    roles = []

    def review(profile, instructions, payload, schema, settings, lock_fd):
        assert profile == "director"
        assert all(k not in json.dumps(payload) for k in ("TKR", str(j.path), str(j.source), "private"))
        roles.append(instructions)
        return {"note": "example", "veto": "F-014 qa." in instructions}, 20, 0

    monkeypatch.setattr(director.transport, "invoke", review)
    j.change("start", {"codex": True})
    assert finish()["reason"] == "qa_blocked"
    assert len(roles) == 2


def test_tampered_checkpoint(campaign):
    j, finish, calls = campaign
    j.change("start", {})
    phase = j.path / "cycle-1" / "research"
    phase.mkdir(parents=True)
    (phase / "proposal.json").write_text("change")
    assert finish()["reason"] == "integrity" and not calls


def test_matched_prior_and_policy():
    result = director.compare_prior(
        predictions(0.9), [(1, predictions(0.4)), (2, predictions(0.8))], {"min_matched": 3}
    )
    assert result["cycle"] == 2 and result["gain"] == pytest.approx(0.03)
    with pytest.raises(ValueError, match="prior_mismatch"):
        director.compare_prior(predictions(), [(1, predictions().replace(b"TKR", b"OTHER"))], {})

    def decide(rows, cycle=2, **options):
        return director.decide(rows, result, engine.THRESHOLDS, 0, cycle, **options)

    assert decide(metrics(), 5)["reason"] == "cycle_limit"
    assert decide(metrics(), veto=True)["reason"] == "director_stop"
    assert decide(metrics())["improved"]
    for field, value in (
        ("v2_bias", -0.04),
        ("v2_ece", 0.051),
        ("gain_vs_v1_lo", 0),
        ("gain_vs_base", 0.001),
    ):
        rows = metrics()
        rows[1][field] = value
        assert not decide(rows)["improved"]
    rows = metrics()
    rows[0]["supported"] = False
    assert decide(rows)["reason"] == "insufficient"


def test_http_origin_token_and_body(campaign):
    j, finish, _calls = campaign
    with server(j, 0) as http:
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:

            def fetch(path, body=None, **headers):
                connection = HTTPConnection(*http.server_address, timeout=3)
                connection.request("GET" if body is None else "POST", path, body, headers)
                response = connection.getresponse()
                return response.status, response.read()

            assert fetch("/api/status")[0] == 403
            assert fetch("/", Host="malicious.example")[0] == 403
            assert fetch("/../journal.py")[0] == 404
            headers = {"X-Research-Token": http.token, "Content-Type": "application/json"}
            assert http.token.encode() in fetch("/")[1]
            assert fetch("/api/status", **headers)[0] == 200
            assert fetch("/api/start", "{}", **headers)[0] == 400
            start = encoded({"auto": False, "codex": False, "revision": 0})
            assert fetch("/api/start", start, Origin="http://other", **headers)[0] == 403
            assert fetch("/api/start", start, **headers)[0] == 200
            assert fetch("/api/start", start, **headers)[0] == 409
            finish()
            assert fetch("/api/cycles/1.zip", **headers) == (200, j.archive(1))
        finally:
            http.shutdown()
            thread.join()
