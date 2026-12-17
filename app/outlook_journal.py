"""Application-owned, append-only forecast audit. All writes share the ledger transaction."""
from __future__ import annotations

from datetime import date, datetime, timezone
import json

from .outlook_scoring import OUTLOOK_MODEL_VERSION, observed_direction, evaluation_contract


def initialize(conn):
    conn.execute("""create table if not exists outlook_audit (
        seq integer primary key, forecast text not null, event text not null,
        observed text not null, payload text not null)""")
    conn.execute("create index if not exists outlook_audit_ids on outlook_audit(forecast,seq)")
    for op in ("update", "delete"):
        conn.execute(f"""create trigger if not exists outlook_audit_no_{op}
                         before {op} on outlook_audit begin
                         select raise(abort, 'Forecast history is immutable'); end""")
    # Change a private revision in the writer's transaction. Include visible
    # card changes even when no audit event follows (e.g. a damaged restore).
    conn.execute("""create table if not exists outlook_revision (
        singleton integer primary key check(singleton=1), revision blob not null)""")
    conn.execute("insert or ignore into outlook_revision values(1,randomblob(16))")
    for table, operation in (("outlook_audit", "insert"), ("company_report_predictions", "insert"),
                             ("company_report_predictions", "update"), ("company_report_predictions", "delete")):
        condition = "when new.event != 'review'" if table == "outlook_audit" else ""
        conn.execute(f"""create trigger if not exists {table}_revision_{operation}
                         after {operation} on {table} {condition} begin
                         update outlook_revision set revision=randomblob(16); end""")
    conn.execute("create index if not exists outlook_review_dates on outlook_audit(seq) where event='review'")
    # A pre-existing forecast retains its actual dates and data. Never infer
    # an earlier recording, a missing original, or a historical shadow call.
    for row in conn.execute("""select * from company_report_predictions p where not exists
        (select 1 from outlook_audit a where a.forecast=p.id) order by p.rowid""").fetchall():
        append(conn, row["id"], "existing", dict(row))


def append(conn, key, event, payload):
    conn.execute("insert into outlook_audit(forecast,event,observed,payload) values(?,?,?,?)",
                 (key, event, datetime.now(timezone.utc).isoformat(),
                  json.dumps(payload, separators=(",", ":"), default=str)))


def prospective(row):
    baseline = row.get("baseline") or {}
    return (row.get("model_version") == OUTLOOK_MODEL_VERSION and isinstance(baseline, dict)
            and not baseline.get("batch") and isinstance(baseline.get("validation_evidence"), dict)
            and baseline["validation_evidence"].get("mode") == "prospective")


def original_evidence(row, *, require_identity=False):
    """Use the same publication checks on newly fetched and already saved evidence."""
    if row.get("original_conflict") or row.get("comparison_conflict"):
        return False
    identity = row.get("filing_identity")
    comparison = row.get("comparison_identity")
    filed = row.get("filing_date")
    prior = row.get("comparison_filing_date")
    if prior is not None:
        try:
            if date.fromisoformat(prior) > date.fromisoformat(row.get("first_filing_date") or filed):
                return False
        except (ValueError, TypeError):
            return False
    if identity is None and comparison is None:
        return not require_identity
    if (not isinstance(identity, dict) or identity.get("original") is not True
            or not isinstance(comparison, dict) or not prior
            or any(not item.get("accession") or item.get("form") not in {"10-K", "20-F", "40-F"}
                   for item in (identity, comparison))):
        return False
    # A prior-year comparative in the first outcome filing can be used
    # even though that filing isn't the first publication of the prior year.
    return comparison.get("original") is True or bool(
        comparison.get("revenue_verified") is True and identity.get("accession")
        and identity.get("accession") == comparison.get("accession")
        and identity.get("form") and identity.get("form") == comparison.get("form") and prior == filed)


def register(conn, row):
    """Freeze prior-year persistence only at actual issuance alongside new live v6."""
    if conn.execute("select 1 from outlook_audit where forecast=? limit 1", (row["id"],)).fetchone():
        raise ValueError("Forecast ID already registered")
    append(conn, row["id"], "register", dict(row))
    baseline = json.loads(row["baseline"])
    if (not prospective({**row, "baseline": baseline}) or row["actual_direction"] != "pending"
            or baseline.get("evaluation_contract") != evaluation_contract()):
        return
    peers, target = baseline.get("peers"), baseline.get("target")
    if isinstance(peers, list) and all(isinstance(p, dict) for p in [target, *peers]):
        direction = observed_direction(target, peers, evaluation_contract())
        if direction:
            append(conn, row["id"], "shadow", {"prior": direction, "version": "prior-v1",
                                               "recorded_at": row["recorded_at"]})


def read(conn, convert, visible=None):
    """First registration and first terminal evaluation win across card deletion and restore."""
    records, reviews = {}, []
    for event in conn.execute("select * from outlook_audit order by seq"):
        key, kind = event["forecast"], event["event"]
        data = json.loads(event["payload"])
        if kind == "review":
            reviews.append(dict(at=event["observed"], **data))
        elif kind in ("existing", "register", "import"):
            if key not in records:
                records[key] = {**convert(data), "audit_origin": kind, "observations": []}
                if visible is None:
                    records[key]["_baseline_text"] = data.get("baseline")
            elif kind == "import":
                # A conflicting replacement is a different card. It cannot
                # erase or update the already committed historical evaluation.
                records[key]["restored"] = True
        elif key in records:
            row = records[key]
            if kind == "shadow":
                row["shadow"] = data
            elif kind == "delete":
                row["removed"] = True
            elif kind == "observation":
                row["observations"].append({**data, "seen": event["observed"]})
            elif kind == "check" and row["actual_direction"] in ("pending", "inconclusive"):
                row.update(data)
    if visible is None:
        def registrations():
            fields = ", ".join(_REGISTRATION_FIELDS)
            for card in conn.execute(f"select id, {fields} from company_report_predictions"):
                original = records.get(card["id"])
                if not original or not prospective(original) or original.get("restored"):
                    continue
                if card["baseline"] == original.get("_baseline_text"):
                    yield {**card, "baseline": original["baseline"]}
                else:
                    yield convert(card)
        visible = registrations()
    # Hold damaged registrations for reconciliation without editing either
    # source. Keep the original in the first-record reservation map.
    for row in visible:
        original = records.get(row["id"])
        if original and prospective(original) and not original.get("restored") and not _same_registration(original, row):
            original["registration_conflict"] = True
    for record in records.values():
        record.pop("_baseline_text", None)
    return list(records.values()), reviews


_REGISTRATION_FIELDS = ("symbol", "model_version", "created_at", "recorded_at", "horizon_date", "score",
                        "direction", "baseline", "confidence", "thesis")


def _same_registration(first, row):
    def canonical(obj):
        return json.dumps(obj, sort_keys=True, separators=(",", ":"))

    for field in _REGISTRATION_FIELDS:
        a, b = first.get(field), row.get(field)
        if a is b or (type(a) is type(b) and type(a) in (str, int, float) and a == b):
            continue
        if canonical(a) != canonical(b):
            return False
    return True


def require_registration(conn, row):
    """Never join a restored or concurrently replaced card to another decision."""
    event = conn.execute("""select payload from outlook_audit where forecast=?
        and event in ('existing','register','import') order by seq limit 1""", (row["id"],)).fetchone()
    if not event:
        raise ValueError("Unverified forecast")
    first = json.loads(event["payload"])
    first["baseline"] = json.loads(first["baseline"])
    if not _same_registration(first, row):
        raise ValueError("Forecast registration mismatch")
