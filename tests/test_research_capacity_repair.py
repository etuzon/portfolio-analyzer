"""Shared-capacity and whole-inventory regressions; no real models or data."""
from concurrent.futures import ThreadPoolExecutor, wait
from contextlib import contextmanager
from copy import deepcopy
import json
import socket
from threading import BoundedSemaphore, Event, Lock, Thread

import httpx
import pytest

from app import codex_bridge as bridge
from app.portfolio_ai_research import PortfolioAIResearch
from test_portfolio_ai_research import Children, Deferred, row


@pytest.fixture
def local_bridge(tmp_path, monkeypatch):
    path = tmp_path / "capacity.sock"
    monkeypatch.setattr(bridge, "_slots", BoundedSemaphore(4))
    monkeypatch.setattr(bridge, "_COMPLETION_TIMEOUT", 2.0)
    with bridge._Server(str(path), bridge._Handler) as server:
        worker = Thread(target=lambda: server.serve_forever(poll_interval=.01), daemon=True)
        worker.start()
        try:
            yield path
        finally:
            server.shutdown()
            worker.join(timeout=3)


def completion(path, number=0):
    with httpx.Client(transport=httpx.HTTPTransport(uds=str(path)), base_url="http://local", timeout=3) as client:
        return client.post("/completion", json={"messages": [{"role": "user", "content": str(number)}],
            "tools": [], "purpose": "security_research"})


@contextmanager
def occupied_slots():
    for _ in range(4):
        assert bridge._slots.acquire(blocking=False)
    try:
        yield
    finally:
        for _ in range(4):
            bridge._slots.release()


def test_fifth_request_waits_for_shared_capacity_and_every_call_completes_once(local_bridge, monkeypatch):
    release, first_four, fifth_arrived = Event(), Event(), Event()
    lock, running, peak, arrivals, calls = Lock(), 0, 0, 0, []
    acquire = bridge._acquire_completion_slot

    def observed_acquire(connection, deadline):
        nonlocal arrivals
        with lock:
            arrivals += 1
            if arrivals == 5:
                fifth_arrived.set()
        return acquire(connection, deadline)

    def planner(messages, tools, **options):
        nonlocal running, peak
        with lock:
            running += 1
            peak = max(peak, running)
            calls.append((messages[0]["content"], options))
            if running == 4:
                first_four.set()
        try:
            assert release.wait(1), "Test must release the held model turns"
            return {"choices": [{"message": {"content": "Supported response"}}]}
        finally:
            with lock:
                running -= 1

    monkeypatch.setattr(bridge, "_acquire_completion_slot", observed_acquire)
    monkeypatch.setattr(bridge, "codex_completion", planner)
    with ThreadPoolExecutor(max_workers=5) as workers:
        requests = [workers.submit(completion, local_bridge, number) for number in range(4)]
        try:
            assert first_four.wait(1)
            fifth = workers.submit(completion, local_bridge, 4)
            requests.append(fifth)
            assert fifth_arrived.wait(1)
            assert not wait([fifth], timeout=.05).done, "The fifth request must wait, not fail as busy"
        finally:
            release.set()
        assert [future.result(timeout=3).status_code for future in requests] == [200] * 5
    assert peak == 4 and len(calls) == 5
    assert {number for number, _ in calls} == {str(number) for number in range(5)}
    assert all(0 < options["timeout"] <= 2 for _, options in calls)
    assert all(options["policy"] == bridge.SECURITY_RESEARCH_PLANNER_POLICY for _, options in calls)
    # A released worker must restore capacity for the next planning turn.
    assert completion(local_bridge, 5).status_code == 200


def test_capacity_wait_has_one_deadline_and_never_launches_an_expired_model(local_bridge, monkeypatch):
    calls = []
    monkeypatch.setattr(bridge, "_COMPLETION_TIMEOUT", .06)
    monkeypatch.setattr(bridge, "codex_completion", lambda *args, **kwargs: calls.append(True) or {"ok": True})
    with occupied_slots():
        response = completion(local_bridge)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "ai_provider_timeout"
    assert calls == []
    assert completion(local_bridge).status_code == 200
    assert calls == [True]


def test_abandoned_queued_request_does_not_use_a_model_or_leak_a_slot(local_bridge, monkeypatch):
    abandoned, calls = Event(), []
    disconnected = bridge._disconnected

    def observe_disconnect(connection):
        result = disconnected(connection)
        if result:
            abandoned.set()
        return result

    monkeypatch.setattr(bridge, "_disconnected", observe_disconnect)
    monkeypatch.setattr(bridge, "codex_completion", lambda *args, **kwargs: calls.append(True) or {"ok": True})
    body = json.dumps({"messages": [], "tools": []}).encode()
    with occupied_slots():
        with socket.socket(socket.AF_UNIX) as client:
            client.connect(str(local_bridge))
            client.sendall(b"POST /completion HTTP/1.1\r\nHost: local\r\nContent-Length: "
                + str(len(body)).encode() + b"\r\n\r\n" + body)
        assert abandoned.wait(1), "The disconnected client must leave the capacity queue"
        assert calls == []
    assert completion(local_bridge).status_code == 200
    assert calls == [True]


def test_twenty_seven_batches_finish_independently_and_resume_only_failed_listing():
    Deferred.callbacks = []
    child = Children(fail_call=5)
    child.settings = lambda: {"research_concurrency": 5}
    start = child.start

    def busy_fifth(*args, **kwargs):
        result = start(*args, **kwargs)
        if len(child.calls) == 5:
            result["code"] = "ai_provider_busy"
            child._jobs[result["request_id"]] = deepcopy(result)
        return result

    child.start = busy_fifth
    parent = PortfolioAIResearch(Children(), child,
        lambda *_: {"market_items": [], "credit_items": [row(number) for number in range(1, 28)]},
        worker_factory=Deferred, poll_seconds=0)
    identifier = parent.start("owner", {}, "en")["request_id"]
    Deferred.callbacks.pop(0)()
    failed = parent.get(identifier, "owner")
    assert len(child.calls) == 27
    assert failed["status"] == "failed" and failed["code"] == "ai_provider_busy"
    assert failed["failure"]["security_key"] == row(5)["security_key"]
    assert failed["credit_ratings"]["progress"]["completed"] == 26
    assert failed["credit_ratings"]["summary"]["not_attempted"] == 1
    assert len(failed["children"]) == 27
    assert failed["counts"]["model_requests"] == 54
    assert failed["counts"]["max_model_requests"] == 27 * 8
    parent.start("owner", {}, "en", resume_request_id=identifier)
    Deferred.callbacks.pop(0)()
    assert child.calls[27:] == [[row(5)["security_key"]]]
    assert parent.get(identifier, "owner")["status"] == "completed"


def test_failed_market_child_cannot_prevent_independent_credit_branch():
    Deferred.callbacks = []
    market, credit = Children(fail_call=2), Children()
    parent = PortfolioAIResearch(market, credit,
        lambda *_: {"market_items": [row(n) for n in range(1, 4)], "credit_items": [row(n) for n in range(4, 8)]},
        worker_factory=Deferred, poll_seconds=0)
    identifier = parent.start("owner", {}, "en")["request_id"]
    Deferred.callbacks.pop(0)()
    failed = parent.get(identifier, "owner")
    assert len(market.calls) == 3 and len(credit.calls) == 4
    assert failed["status"] == "failed" and failed["failure"]["branch"] == "market"
    assert failed["credit_ratings"]["status"] == "completed"
    assert failed["credit_ratings"]["progress"]["completed"] == 4
    assert failed["counts"]["max_model_requests"] == 7 * 8
    parent.start("owner", {}, "en", resume_request_id=identifier)
    Deferred.callbacks.pop(0)()
    assert market.calls[3:] == [[row(2)["security_key"]]]
    assert len(credit.calls) == 4
    assert parent.get(identifier, "owner")["status"] == "completed"


def test_lost_authorization_stops_new_work_and_keeps_remaining_candidates_unattempted():
    Deferred.callbacks = []
    market, credit = Children(fail_call=1), Children()
    original = market.start

    def denied(*args, **kwargs):
        result = original(*args, **kwargs)
        result["code"] = "owner_not_authorized"
        market._jobs[result["request_id"]] = deepcopy(result)
        return result

    market.start = denied
    parent = PortfolioAIResearch(market, credit,
        lambda *_: {"market_items": [row(1), row(2)], "credit_items": [row(3)]},
        worker_factory=Deferred, poll_seconds=0)
    identifier = parent.start("owner", {}, "en")["request_id"]
    Deferred.callbacks.pop(0)()
    failed = parent.get(identifier, "owner")
    assert failed["status"] == "failed" and failed["code"] == "owner_not_authorized"
    assert len(market.calls) == 1 and credit.calls == []
    assert failed["credit_ratings"]["outcomes"][0]["attempted"] is False
