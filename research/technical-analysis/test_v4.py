"""Local V4 leakage, recovery, integrity and learning checks on synthetic inputs."""

import json
from http.client import HTTPConnection
from threading import Thread

import numpy as np
import pytest

import journal
import v3
import v4
import v4_ml as ml
import v4_models as models
import v4_replay


def rows():
    rng = np.random.default_rng(20)
    for year in range(2018, 2022):
        for i in range(125):
            day = f"{year}-01-03"
            x = rng.normal(size=19).tolist()
            x[4] = 0.01
            x[5] = 0.02
            if i % 4 == 0:
                x[16] = None
            yield dict.fromkeys(ml.previous.FIELDS, day) | {
                "x": x,
                "ticker": str(i),
                "fold": year,
                "actual": i % 2,
                "matched": int(i > 10),
                "eligible": int(year == 2021),
                "controls": {},
            }


def test_purge_boundaries_and_future_labels():
    data = list(rows())
    extra = [
        dict(data[0], fold=year, origin=f"{year}-12-27", maturity=f"{year + 1}-01-03")
        for year in range(2018, 2022)
    ]
    parts = ml.split(data + extra, 2021)
    assert [len(r) for r in parts.values()] == [125, 125, 251, 125, 377, 125]
    for name in ("test", "calibration", "tune"):
        assert not any(r in parts[name] for r in extra)


def test_materialized_forecasts_and_selection_independent_of_outer_labels():
    for name in models.BOOSTERS:
        pytest.importorskip(name)
    data = list(rows())
    first = ml.fold(data, "standard", 2021)
    for row in data:
        if row["eligible"]:
            row["actual"] = 1 - row["actual"]
            row["controls"]["cycle_3"] = 0.999
    second = ml.fold(data, "standard", 2021)
    for key in ("models", "experts", "trials", "meta"):
        assert first[key] == second[key]
    assert len(first["rows"]) == 125 and len(ml.CANDIDATES) == 16
    for a, b in zip(first["rows"], second["rows"], strict=True):
        assert a["predictions"] == b["predictions"]
        assert set(a["predictions"]) == set(ml.CANDIDATES)
    saved = json.loads(journal.encoded(first))
    x = np.array([r["x"] for r in saved["rows"]], float)
    for name, model in saved["models"].items():
        assert v4_replay.predict(model, x) == pytest.approx(
            [r["predictions"][name] for r in saved["rows"]], abs=2e-7
        )
    assert set(saved["experts"]) == {"3"}
    assert sum(first["meta"]["weights"]) == pytest.approx(1)


def test_single_families_and_regime_priority():
    added = [i for indices in ml.FAMILY_COLUMNS.values() for i in indices[4:]]
    assert sorted(added) == list(range(4, 19))
    assert all(cols[:4] == [0, 1, 2, 3] for cols in ml.FAMILY_COLUMNS.values())
    x = np.zeros((5, 6))
    x[:, 4] = [-0.021, 0.02, 0.021, 0.03, np.nan]
    x[3, 5] = 0.015
    assert models.regime_id(x).tolist() == [0, 1, 2, 3, -1]


def test_never_present_retrospective_brier_as_acceptance():
    entries = [
        {
            "model": name,
            "brier": 0.01,
            "ece": 0.01,
            "bias": 0.01,
            "adjusted_lo": 0.012,
            "comparisons": {"control": {"gain": 0.2, "lo": 0.1}},
        }
        for name in ml.CANDIDATES
    ]
    reports = {
        key: {"matched": 1000, "tickers": 40, "blocks": 20, "years": 5, "rankings": entries}
        for key in ml.previous.MODES
    }
    verdict = ml.decide(reports)
    assert all(verdict["historical_gates"].values())
    assert verdict["acceptance"] == {
        "untouched_n": 0,
        "brier": None,
        "accepted": False,
        "target": 0.15,
        "promotion": False,
    }
    entries[0]["adjusted_lo"] = -0.001
    assert not ml.decide(reports)["historical_gates"][ml.CANDIDATES[0]]


def test_missing_or_changed_prior_evidence_cannot_start(tmp_path, monkeypatch):
    legacy = journal.Journal(tmp_path / "scope", tmp_path / "x.csv")
    campaign = v4.Campaign(legacy)
    monkeypatch.setattr(v3.Campaign, "preflight", lambda self, s: {"id": 1})
    assert campaign.status()["reason"] == "missing_history"
    old = v3.Campaign(legacy)
    s = journal.initial() | {"state": "finished", "fingerprint": {"id": 1}, "seals": {}}
    for phase in v3.PHASES:
        path = journal.checkpoint(
            old.path, phase, lambda p: journal.write(p / "checks.json", b'{"status":"passed"}')
        )
        s["seals"][phase] = journal.digest(path / "seal.json")
    old.save(s)
    monkeypatch.setattr(v4, "version", lambda k: "synthetic")
    assert campaign.status()["can_start"]
    (old.path / "standard-2025" / "checks.json").write_text("{}")
    assert not campaign.status()["can_start"]
    with pytest.raises(journal.Problem, match="integrity"):
        campaign.change("start", {})
    assert not campaign.file.exists()


def test_http_isolation_and_legacy_write_barrier(tmp_path, monkeypatch):
    j = journal.Journal(tmp_path / "old", tmp_path / "absent")
    actions = []
    with v4.server(j, 0) as http:
        monkeypatch.setattr(http.campaign, "change", lambda action, body: actions.append((action, body)))
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()

        def call(path, body=None, **headers):
            client = HTTPConnection(*http.server_address, timeout=3)
            try:
                client.request(
                    "POST" if body else "GET",
                    path,
                    json.dumps(body) if body else None,
                    {"Content-Type": "application/json", "X-Research-Token": http.token, **headers},
                )
                result = client.getresponse()
                return result.status, result.read()
            finally:
                client.close()

        try:
            payload = {"revision": 1}
            assert b'data-version="4"' in call("/")[1]
            assert call("/api/v3/start", payload)[0] == 400
            assert call("/api/start", payload)[0] == 400
            assert call("/api/v4/start", payload, Origin="https://example.invalid")[0] == 403
            assert call("/api/v4/start", payload | {"target": 0.5})[0] == 400
            assert call("/api/v4/status", **{"X-Research-Token": "wrong"})[0] == 403
            assert call("/api/v4/start", payload)[0] == 200
            assert actions == [("start", payload)]
        finally:
            http.shutdown()
            thread.join(timeout=3)
