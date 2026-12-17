"""Regression for an out-of-session monitor helper import. No database is opened here."""
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from unittest.mock import Mock

import pytest

from isolated_runtime import EXAMPLE, ERROR, clean_environment, require_pytest_runtime

ROOT = EXAMPLE.parent
SCRIPT = ROOT / "scripts" / "outlook_incident.py"


def child(tmp_path, *args, data=b"", env=None):
    return subprocess.run([sys.executable, "-I", "-B", *args], env=env or {}, cwd=tmp_path,
                          input=data, capture_output=True, timeout=30)


@pytest.mark.parametrize("module", [
    "test_outlook_monitor_ui", "benchmark_outlook_monitor", "benchmark_outlook_recovery",
    "test_scheduling", "test_monitor_lifecycle", "test_monitor_publication_qa", "test_outlook_monitor",
    "test_company_outlook_accuracy", "test_company_outlook_recent", "test_company_outlook_report_checks_qa",
    "test_outlook_scoring_v5", "test_outlook_evidence_v6",
    "test_accounts_manager_rename_qa", "test_scope_schedules_qa", "test_scope_schedules",
    "test_trade_simulator", "test_trade_planner", "test_shared_cash_risk_qa",
])
def test_standalone_helper_refuses_before_application_import(tmp_path, module):
    # The old basename checks would accept these lookalike locations.
    fake = tmp_path / "portfolio-pytest-lookalike"
    fake.mkdir()
    code = """
import importlib, sys
sys.path[:0] = sys.argv[1:3]
class RefuseApp:
    def find_spec(self, fullname, *args):
        if fullname.split('.')[0] == 'app':
            raise AssertionError('reached app import')
sys.meta_path.insert(0, RefuseApp())
try:
    importlib.import_module(sys.argv[3])
except RuntimeError as exc:
    assert str(exc) == sys.argv[4]
else:
    raise AssertionError('standalone import accepted')
"""
    result = child(tmp_path, "-c", code, str(ROOT / "tests"), str(ROOT), module, ERROR,
                   env={"DATA_DIR": str(fake), "CONFIG_PATH": str(tmp_path / EXAMPLE.name)})
    assert result.returncode == 0, result.stderr
    assert not list(fake.iterdir())


def test_restart_child_rejects_unguarded_invocation_and_replaced_root(tmp_path, monkeypatch):
    from benchmark_outlook_restart import _startup
    from isolated_runtime import identity, verify

    root = tmp_path / "portfolio-pytest-lookalike"
    root.mkdir()
    snapshot = identity(root)
    monkeypatch.setenv("DATA_DIR", str(root))
    with pytest.raises(RuntimeError, match=ERROR):
        _startup(True, snapshot)
    root.rename(tmp_path / "moved")
    root.mkdir()
    with pytest.raises(RuntimeError, match=ERROR):
        verify(snapshot)
    root.rmdir()
    root.symlink_to(tmp_path / "moved", target_is_directory=True)
    with pytest.raises(RuntimeError, match=ERROR):
        verify(snapshot)


def test_chromium_fixture_does_not_initialize_application(tmp_path):
    result = child(tmp_path, "-c", """
import sys
sys.path[:0] = sys.argv[1:3]
class RefuseMain:
    def find_spec(self, fullname, *args):
        if fullname == "app.main":
            raise AssertionError("unexpected initialization")
sys.meta_path.insert(0, RefuseMain())
from test_signal_attention_frontend import chromium
""", str(ROOT / "tests"), str(ROOT), env={"DATA_DIR": str(tmp_path), "CONFIG_PATH": str(EXAMPLE)})
    assert result.returncode == 0, result.stderr


def test_guard_is_bound_to_current_session(monkeypatch, tmp_path):
    root = require_pytest_runtime()
    assert root.name.startswith("portfolio-pytest-")
    assert os.environ["CONFIG_PATH"] == str(EXAMPLE)
    assert {"ACCOUNTS_OUTLOOK_HANDOFF", "ACCOUNTS_OUTLOOK_CONTACT", "ACCOUNTS_OUTLOOK_PIN"} <= clean_environment()
    assert not clean_environment().intersection(os.environ)
    for key, value in [
        ("CONFIG_PATH", str(tmp_path / EXAMPLE.name)), ("DATA_DIR", str(tmp_path / root.name)),
        *((key, "synthetic-only") for key in clean_environment()),
    ]:
        with monkeypatch.context() as patch:
            patch.setenv(key, value)
            with pytest.raises(RuntimeError, match=ERROR):
                require_pytest_runtime()


@pytest.mark.parametrize("first_failure", ["pragma journal_mode=wal", "insert or ignore into outlook_revision", None])
def test_import_can_reach_same_loan_error_via_different_paths(monkeypatch, tmp_path, first_failure):
    """Run the real app initializer against a recording double with no SQLite handle."""
    require_pytest_runtime()
    from app import alerts, auth, config, local_portfolio

    events = []
    load = config.load_config
    alert = alerts.AlertStore

    def load_example():
        result = load()
        assert result.path == EXAMPLE
        events.append("configuration")
        return result

    def create_alerts():
        result = alert()
        assert result.path == tmp_path / "alerts.json"
        events.append("alerts")
        return result

    class RecordingDouble:
        def __init__(self, path, **kwargs):
            assert path == tmp_path / "local-portfolio.sqlite3"
            events.append("connect")

        def __enter__(self):
            return self

        def __exit__(self, kind, value, tb):
            events.append("exception" if kind else "complete")

        def execute(self, sql, *args):
            sql = " ".join(sql.lower().split())
            events.append(sql)
            if sql.startswith("create table if not exists account_loans") or (
                    first_failure and sql.startswith(first_failure)):
                raise sqlite3.OperationalError("attempt to write a readonly database")
            return self

        def fetchall(self):
            return []

    forbidden = Mock(side_effect=AssertionError("reached post-loan step"))
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setattr(config, "load_config", load_example)
    monkeypatch.setattr(alerts, "AlertStore", create_alerts)
    monkeypatch.setattr(sqlite3, "connect", RecordingDouble)
    monkeypatch.setattr(auth, "AuthStore", forbidden)
    monkeypatch.setattr(local_portfolio.LocalPortfolioStore, "normalize_source_data", forbidden)
    spec = importlib.util.spec_from_file_location("app._incident_simulation", ROOT / "app" / "main.py")
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        spec.loader.exec_module(importlib.util.module_from_spec(spec))
    assert events[:6] == ["configuration", "alerts", "connect", "pragma foreign_keys=on",
                          "pragma busy_timeout=30000", "pragma journal_mode=wal"]
    assert events.count("connect") == 2
    assert events[-6] == ("exception" if first_failure else "complete")
    assert events[-5:-2] == ["connect", "pragma foreign_keys=on", "pragma busy_timeout=30000"]
    assert events[-2].startswith("create table if not exists account_loans")
    assert events[-1] == "exception"
    if first_failure:
        assert events[-7].startswith(first_failure)
    else:
        assert any(sql.startswith("select * from company_report_predictions") for sql in events)
        assert any(sql.startswith("update transactions") for sql in events)
        assert "from funds f" in events[-7]
    forbidden.assert_not_called()
    assert not list(tmp_path.iterdir())


def test_inventory_output_is_bounded_and_cannot_clear_incident(tmp_path):
    template = child(tmp_path, SCRIPT, "--template")
    assert template.returncode == 0
    inventory = json.loads(template.stdout)
    for side in inventory.values():
        assert all(value is None for value in side.values())
        side.update(dict.fromkeys(side, "a" * 64))
    result = child(tmp_path, SCRIPT, data=json.dumps(inventory).encode())
    report = json.loads(result.stdout)
    assert result.returncode == 0 and not result.stderr
    assert report["incident"] == "REQUIRES HUMAN VERIFICATION"
    assert set(report["inventory"].values()) == {"MATCH"}
    assert b"a" * 64 not in result.stdout
    inventory["after"].update(wal="b" * 64, configuration=None)
    result = child(tmp_path, SCRIPT, data=json.dumps(inventory).encode())
    assert result.returncode == 1
    assert json.loads(result.stdout)["inventory"]["configuration"] == "NOT VERIFIED"
    assert json.loads(result.stdout)["inventory"]["wal"] == "DIFFERENCE"
    for value in (b'{}', b'{"before":{},"before":{}}', b'{"secret":"NO ECHO"}',
                  b'\xff', b"[" * 2000, b' ' * 9000, template.stdout.replace(b'null', b'true', 1),
                  template.stdout.replace(b'"wal":', b'"wal":null,"wal":', 1)):
        result = child(tmp_path, SCRIPT, data=value)
        assert result.returncode == 2 and not result.stderr
        assert json.loads(result.stdout) == {"incident": "REQUIRES HUMAN VERIFICATION", "input": "FAIL"}
