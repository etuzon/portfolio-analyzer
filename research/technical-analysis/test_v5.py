"""Local V5 contract and negative controls. No network or runtime data required."""

import json
from datetime import UTC, date, datetime, timedelta
from http.client import HTTPConnection
from threading import Thread

import numpy as np
import pytest

import journal
import v3
import v4
import v5
import v5_ml as ml
import v5_sources as sources


def test_prior_public_information_only():
    fri = date(2021, 8, 27)
    mon = date(2021, 8, 30)
    days = [fri - timedelta(days=i) for i in (7, 4, 3, 2, 1, 0)] + [mon]
    prices = {fri: 16.39, mon: 16.19, days[0]: 18.56}
    filings = [fri, mon, mon + timedelta(days=1)]
    assert sources.features(6, days, filings, prices) == pytest.approx(
        [3, 16.39, -2.17]
    )
    prices[mon] = 999
    del prices[fri]
    assert sources.features(6, days, filings, prices) == [3, None, None]
    for gap, expected in [(0, None), (120, 120), (121, None)]:
        assert (
            sources.features(6, days, [mon - timedelta(days=gap)], prices)[0]
            == expected
        )
    # The lagged value may exist while its earlier endpoint does not.
    assert sources.features(6, days, [], {fri: 12.0}) == [None, 12.0, None]
    assert sources.features(0, [date(2026, 12, 21)], [date(2026, 12, 15)], {}) == [
        None,
        None,
        None,
    ]


def test_late_filing_reused_ticker_and_ambiguous_records():
    stamp = datetime(2022, 1, 5, 1, tzinfo=UTC)
    row = {
        "form": "8-K",
        "ticker": "AXON",
        "cik": "0001069183",
        "accession_number": "1",
        "items": "2.02,9.01",
        "acceptance_source": "filing_header",
        "ticker_confidence": "as_of",
        "announced_at": stamp,
        "knowledge_date": stamp,
        "announced_date_et": date(2022, 1, 4),
        "filed_date": date(2022, 1, 5),
    }
    assert sources.accepted(row) == date(2022, 1, 5)
    assert sources.accepted(
        row | {"knowledge_date": stamp + timedelta(days=3)}
    ) == date(2022, 1, 7)
    for key, value in [
        ("form", "8-K/A"),
        ("cik", "0001636050"),
        ("items", "12.02"),
        ("ticker_confidence", "carried_back"),
        ("acceptance_source", "inferred"),
        ("ticker_confidence", "carried_forward"),
    ]:
        assert sources.accepted(row | {key: value}) is None
    with pytest.raises(journal.Problem, match="integrity"):
        sources.accepted(row | {"knowledge_date": stamp - timedelta(days=1)})


def test_changed_sources_fail_closed_without_overwriting(tmp_path, monkeypatch):
    monkeypatch.setattr(
        sources, "urlopen", lambda *a, **k: pytest.fail("unexpected network")
    )
    with pytest.raises(journal.Problem, match="missing_sources"):
        sources.verify(tmp_path)
    for key in sources.URLS:
        (tmp_path / key).write_bytes(b"mismatch")
    with pytest.raises(journal.Problem, match="input_changed"):
        sources.fetch(tmp_path)
    assert all((tmp_path / k).read_bytes() == b"mismatch" for k in sources.URLS)


def test_future_labels_and_control_values_cannot_affect_fitting():
    rng = np.random.default_rng(2)
    rows = []
    for i in range(175):
        y = 2020 if i < 128 else 2021
        day = f"{y}-05-07"
        x = rng.normal(size=9).tolist()
        if i % 4 == 0:
            x[6] = None
        rows.append(
            dict.fromkeys(ml.previous.FIELDS, day)
            | {
                "x": x,
                "controls": {"compression": 0.98},
                "ticker": str(i),
                "eligible": y == 2021,
                "fold": y,
                "actual": i % 2,
                "matched": int(i > 130),
            }
        )
    rows.append(dict(rows[0], origin="2020-12-28", maturity="2021-01-11"))
    first = ml.fold(rows, "standard", 2021)
    assert first["partitions"]["refit"]["n"] == 128
    assert len(first["rows"]) == 47
    for r in rows[128:]:
        r["actual"] = 1 - r["actual"]
        r["controls"]["compression"] = 0.1
    second = ml.fold(rows, "standard", 2021)
    assert first["models"] == second["models"]
    for a, b in zip(first["rows"], second["rows"], strict=True):
        assert a["predictions"] == b["predictions"]
    assert all(
        "filing_age" not in first["importance"][name] for name in ("volatility",)
    )
    assert ml.coverage(first["rows"]) == {"earnings": 35, "vix": 47, "both": 35}


def test_all_gates_cannot_create_a_holdout_or_authorize_promotion():
    entries = [
        {
            "model": name,
            "ece": 0.02,
            "bias": 0.01,
            "adjusted_lo": 0.0001,
            "comparisons": {"compression": {"gain": 0.003, "lo": 0.0003}},
        }
        for name in ml.CANDIDATES
    ]
    reports = {
        k: {
            "matched": 1700,
            "tickers": 75,
            "blocks": 24,
            "years": 6,
            "rankings": entries,
        }
        for k in ml.previous.MODES
    }
    verdict = ml.decide(reports)
    assert all(verdict["historical_gates"].values())
    assert verdict["action"] == "stop"
    assert verdict["acceptance"] == {
        "target": 0.15,
        "accepted": False,
        "promotion": False,
        "untouched_n": 0,
        "brier": None,
    }
    entries[0]["adjusted_lo"] = 0
    assert not ml.decide(reports)["historical_gates"]["earnings"]


def test_v4_seal_and_earlier_research_required(tmp_path, monkeypatch):
    j = journal.Journal(tmp_path / "legacy", tmp_path / "missing")
    campaign = v5.Campaign(j)
    monkeypatch.setattr(v3.Campaign, "preflight", lambda *args: {"id": 1})
    monkeypatch.setattr(v4, "extend_identity", lambda *args: {"id": 2})
    assert campaign.status()["reason"] == "missing_history"
    prior = v4.Campaign(j)
    state = journal.initial() | {
        "state": "finished",
        "seals": {},
        "fingerprint": {"id": 2},
    }
    for phase in v3.PHASES:
        d = journal.checkpoint(
            prior.path,
            phase,
            lambda p: journal.write(p / "checks.json", b'{"status":"passed"}'),
        )
        state["seals"][phase] = journal.digest(d / "seal.json")
    prior.save(state)
    assert campaign.status()["reason"] == "missing_sources"
    (prior.path / "qa" / "checks.json").write_text("{}")
    with pytest.raises(journal.Problem, match="integrity"):
        campaign.change("start", {})
    assert not campaign.file.exists()


def test_http_isolation_and_legacy_write_barrier(tmp_path, monkeypatch):
    j = journal.Journal(tmp_path / "old", tmp_path / "absent")
    actions = []
    with v5.server(j, 0) as http:
        monkeypatch.setattr(
            http.campaign, "change", lambda action, body: actions.append((action, body))
        )
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()

        def call(path, body=None, **headers):
            client = HTTPConnection(*http.server_address, timeout=3)
            try:
                client.request(
                    "POST" if body else "GET",
                    path,
                    json.dumps(body) if body else None,
                    {
                        "Content-Type": "application/json",
                        "X-Research-Token": http.token,
                        **headers,
                    },
                )
                result = client.getresponse()
                return result.status, result.read()
            finally:
                client.close()

        try:
            payload = {"revision": 1}
            assert b'data-version="5"' in call("/")[1]
            assert call("/api/v3/start", payload)[0] == 400
            assert call("/api/v4/start", payload)[0] == 400
            assert call("/api/start", payload)[0] == 400
            assert (
                call("/api/v5/start", payload, Origin="https://example.invalid")[0]
                == 403
            )
            assert call("/api/v5/start", payload | {"target": 0.5})[0] == 400
            assert call("/api/v5/status", **{"X-Research-Token": "wrong"})[0] == 403
            assert call("/api/v5/start", payload)[0] == 200
            assert actions == [("start", payload)]
        finally:
            http.shutdown()
            thread.join(timeout=3)
