"""Administrator comparator exercised only on invented, in-memory SQLite fixtures."""
from contextlib import closing
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import zipfile

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "review_outlook_v5.py"
pytestmark = pytest.mark.skipif(
    not sys.platform.startswith("linux") or not Path("/dev/shm").is_dir()
    or not hasattr(sqlite3.Connection, "serialize"),
    reason="Offline review requires Linux tmpfs and SQLite serialization for fixtures",
)
CARDS = """
CREATE TABLE company_report_predictions(
 id TEXT PRIMARY KEY, symbol TEXT DEFAULT 'secret-marker', model_version TEXT DEFAULT 'v5',
 created_at TEXT, recorded_at TEXT, horizon_date TEXT, score REAL, direction TEXT,
 baseline TEXT, confidence TEXT, thesis TEXT, actual_direction TEXT DEFAULT 'pending',
 actual TEXT, accuracy_score REAL, evaluation TEXT, evaluated_at TEXT, checked_at TEXT,
 company_name TEXT, industry TEXT, label TEXT, mermaid TEXT);
INSERT INTO company_report_predictions(id,actual_direction,accuracy_score) VALUES('miss','negative',0);
INSERT INTO company_report_predictions(id) VALUES('waiting');
"""
AUDIT = """
CREATE TABLE outlook_audit(seq INTEGER PRIMARY KEY, forecast TEXT, event TEXT, observed TEXT, payload TEXT);
INSERT INTO outlook_audit VALUES(1,'miss','existing','2026-12-12','{}');
INSERT INTO outlook_audit VALUES(2,'waiting','register','2026-12-13','{}');
"""
DB = "data/local-portfolio.sqlite3"


def backup(path, day, sql, *, corrupt=False, sidecar=False):
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(CARDS + sql)
        members = {DB: db.serialize(), "portfolio-data.json": b"{}", "config.yaml": b"secret-marker"}
    if sidecar:
        members[DB + "-wal"] = b"sidecar"
    manifest = {
        "kind": "portfolio-analyzer-full-backup", "version": 1, "created_at": f"2026-12-{day}T00:00:00Z",
        "files": [{"path": key, "size_bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
                  for key, value in members.items()],
    }
    if corrupt:
        members["config.yaml"] = b"changed-value"
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest))
        for key, value in members.items():
            z.writestr(key, value)
    path.write_bytes(data.getvalue())
    return data.getvalue()


def compare(tmp_path, before="", after="", *, code=1, day=17, **options):
    old, new = (tmp_path / name for name in ("synthetic-before.zip", "synthetic-after.zip"))
    first = backup(old, 15, before)
    last = backup(new, day, after, **options)
    result = subprocess.run([sys.executable, "-I", "-B", "-S", SCRIPT, old, new],
                            cwd=tmp_path, env={}, capture_output=True, timeout=15)
    assert result.returncode == code, result.stdout
    assert result.stderr == b""
    assert old.read_bytes() == first and new.read_bytes() == last
    assert {old, new} == set(tmp_path.iterdir())
    assert b"secret-marker" not in result.stdout and b"synthetic" not in result.stdout
    report = json.loads(result.stdout)
    assert report["incident"] == "HUMAN REVIEW REQUIRED"
    assert report["execution"] == ("STOPPED" if code == 2 else "COMPLETE")
    return report


def test_v5_without_audit_is_unverified_even_on_identical_bytes(tmp_path):
    report = compare(tmp_path)
    assert report["portfolio_bytes"] == report["prior_registration_fields"] == "MATCH"
    assert report["prior_graded_outcomes"] == "MATCH"
    assert report["audit_table_presence"] == "NEITHER"
    assert report["prior_audit_prefix"] == "UNVERIFIED"


@pytest.mark.parametrize("change, field", [
    ("accuracy_score=100", "prior_graded_outcomes"), ("evaluated_at='new'", "prior_graded_outcomes"),
    ("checked_at='new'", "prior_check_times"), ("direction='new'", "prior_registration_fields"),
    ("actual_direction='pending', accuracy_score=NULL", "prior_graded_outcomes"),
    ("company_name='new'", "prior_card_details"),
])
def test_distinguishes_zero_grade_miss_from_edited_fields(tmp_path, change, field):
    report = compare(tmp_path, after=f"UPDATE company_report_predictions SET {change} WHERE id='miss';")
    assert report[field] == "DIFFERENCE"
    if change.startswith("checked_at"):
        assert report["prior_outcomes"] == "MATCH"


def test_simultaneous_loss_and_changed_surviving_grade(tmp_path):
    report = compare(tmp_path, after="""
        DELETE FROM company_report_predictions WHERE id='waiting';
        INSERT INTO company_report_predictions(id) VALUES('new');
        UPDATE company_report_predictions SET accuracy_score=100 WHERE id='miss';
        CREATE INDEX altered_schema ON company_report_predictions(id);
    """)
    assert report["prior_forecast_ids"] == "MISSING"
    assert report["additional_forecast_ids"] == "YES"
    assert report["schema"] == "DIFFERENCE"
    assert report["prior_registration_fields"] == report["prior_graded_outcomes"] == "UNVERIFIED"
    assert report["surviving_registration_fields"] == "MATCH"
    assert report["surviving_graded_outcomes"] == "DIFFERENCE"
    assert report["missing_graded_forecasts"] == "NO"


def test_lost_zero_grade_and_no_survivors(tmp_path):
    report = compare(tmp_path, after="DELETE FROM company_report_predictions;")
    assert report["missing_graded_forecasts"] == "YES"
    assert report["surviving_graded_outcomes"] == "UNVERIFIED"


def test_schema_loss_does_not_hide_remaining_grade_change(tmp_path):
    report = compare(tmp_path, after="""
        ALTER TABLE company_report_predictions DROP COLUMN confidence;
        UPDATE company_report_predictions SET accuracy_score=100 WHERE id='miss';
    """)
    assert report["schema"] == "DIFFERENCE"
    assert report["prior_registration_fields"] == "UNVERIFIED"
    assert report["prior_graded_outcomes"] == "DIFFERENCE"


def test_later_only_audit_with_gap_is_not_continuity(tmp_path):
    report = compare(tmp_path, after=AUDIT + "UPDATE outlook_audit SET seq=5 WHERE seq=2;", code=2)
    assert report["audit_table_presence"] == "LATER ONLY"
    assert report["prior_audit_prefix"] == "UNVERIFIED"
    assert report["later_audit_sequence"] == "GAP"


def test_identical_audits_missing_card_history_do_not_pass(tmp_path):
    missing = AUDIT + "DELETE FROM outlook_audit WHERE seq=2;"
    report = compare(tmp_path, missing, missing)
    assert report["prior_audit_prefix"] == "MATCH"
    assert report["later_card_origins"] == "MISSING"


@pytest.mark.parametrize("mutation, status", [
    ("UPDATE outlook_audit SET payload='changed' WHERE seq=1;", "DIFFERENCE"),
    ("DELETE FROM outlook_audit WHERE seq=2;", "DIFFERENCE"),
    ("INSERT INTO outlook_audit VALUES(3,'miss','check','2026-12-17','{}');", "MATCH"),
    ("", "MATCH"),
])
def test_audit_prefix(tmp_path, mutation, status):
    report = compare(tmp_path, AUDIT, AUDIT + mutation, code=1 if mutation else 0)
    assert report["prior_audit_prefix"] == status
    if status == "MATCH":
        assert report["additional_audit_events"] == ("YES" if mutation else "NO")


@pytest.mark.parametrize("options", [{"day": 15}, {"day": 14}, {"corrupt": True}, {"sidecar": True}])
def test_invalid_input_stops_without_disclosure(tmp_path, options):
    compare(tmp_path, code=2, **options)


@pytest.mark.parametrize("sql", [
    "UPDATE outlook_audit SET seq=3 WHERE seq=2;",
    "INSERT INTO outlook_audit VALUES(4,'miss','check','2026-12-16','{}');",
])
def test_gapped_audits_require_incomplete_exit(tmp_path, sql):
    report = compare(tmp_path, AUDIT, AUDIT + sql, code=2)
    assert report["later_audit_sequence"] == "GAP"
    assert report["check"] == "audit comparison"


def test_orphaned_check_event_cannot_prove_history(tmp_path):
    orphans = AUDIT + "INSERT INTO outlook_audit VALUES(3,'removed','check','2026-12-14','{}');"
    report = compare(tmp_path, orphans, orphans)
    assert report["prior_audit_prefix"] == "MATCH"
    assert report["earlier_event_origins"] == report["later_event_origins"] == "MISSING"


def test_review_and_removed_cards_need_no_visible_card(tmp_path):
    valid = AUDIT + """
        INSERT INTO outlook_audit VALUES(3,'removed','import','2026-12-14','{}');
        INSERT INTO outlook_audit VALUES(4,'removed','delete','2026-12-14','{}');
        INSERT INTO outlook_audit VALUES(5,'day','review','2026-12-14','{}');
    """
    report = compare(tmp_path, valid, valid, code=0)
    assert report["earlier_event_origins"] == report["later_event_origins"] == "PRESENT"


def test_later_only_schema_incomplete(tmp_path):
    report = compare(tmp_path, after=AUDIT + "ALTER TABLE outlook_audit DROP COLUMN payload;", code=2)
    assert report["schema"] == "DIFFERENCE"
    assert report["prior_audit_prefix"] == "UNVERIFIED"


def test_foreign_key_failure_stops_analysis(tmp_path):
    report = compare(tmp_path, after="""
        PRAGMA foreign_keys=OFF;
        CREATE TABLE orphan(id TEXT REFERENCES company_report_predictions(id));
        INSERT INTO orphan VALUES('not-a-card');
    """, code=2)
    assert report["check"] == "later portfolio checks"


def test_new_outcome_does_not_change_prior_grade(tmp_path):
    report = compare(tmp_path, after="""
        UPDATE company_report_predictions SET actual_direction='positive', accuracy_score=100 WHERE id='waiting';
    """)
    assert report["prior_outcomes"] == "DIFFERENCE"
    assert report["prior_graded_outcomes"] == "MATCH"


@pytest.mark.parametrize("removed", ["evaluation", "actual_direction", "actual", "evaluated_at", "checked_at"])
def test_partial_outcome_schema_reports_available_zero_grade_change(tmp_path, removed):
    report = compare(tmp_path, after=f"""
        ALTER TABLE company_report_predictions DROP COLUMN {removed};
        UPDATE company_report_predictions SET accuracy_score=100;
    """)
    assert report["schema"] == "DIFFERENCE"
    assert report["prior_graded_outcomes"] == "UNVERIFIED"
    assert report["prior_graded_available_accuracy_score"] == "DIFFERENCE"
    if removed != "checked_at":
        assert report["prior_outcomes"] == "UNVERIFIED"
        assert report["prior_available_accuracy_score"] == "DIFFERENCE"
        assert report["prior_available_" + removed] == "UNVERIFIED"


def test_partial_schema_with_missing_id_never_claims_full_coverage(tmp_path):
    report = compare(tmp_path, after="""
        DELETE FROM company_report_predictions WHERE id='waiting';
        ALTER TABLE company_report_predictions DROP COLUMN thesis;
        ALTER TABLE company_report_predictions DROP COLUMN accuracy_score;
        UPDATE company_report_predictions SET score=12, actual_direction='positive';
    """)
    assert report["prior_graded_outcomes"] == report["surviving_graded_outcomes"] == "UNVERIFIED"
    assert report["surviving_graded_available_actual_direction"] == "DIFFERENCE"
    assert report["surviving_registration_fields"] == "UNVERIFIED"
    assert report["surviving_available_score"] == "DIFFERENCE"
    assert report["surviving_available_symbol"] == "MATCH"
    assert "prior_available_symbol" not in report


def test_partial_earlier_schema_has_no_confirmed_grade_denominator(tmp_path):
    report = compare(tmp_path, before="ALTER TABLE company_report_predictions DROP COLUMN actual_direction;",
                     after="UPDATE company_report_predictions SET accuracy_score=100;")
    assert report["prior_available_accuracy_score"] == "DIFFERENCE"
    assert report["prior_graded_outcomes"] == "UNVERIFIED"
    assert "prior_graded_available_accuracy_score" not in report
