"""Preview and atomically restore revisions of a private card statement."""
from __future__ import annotations

from collections import Counter, defaultdict
import json
from uuid import uuid4

from fastapi import HTTPException, Request
from pydantic import BaseModel, Field

from .currency_units import CURRENCY_DIGITS

_REPORT_KEY = "user_id = ? and issuer = ? and card = ? and billing_month = ?"
_SOURCE_FIELDS = (
    "purchase_date", "billing_date", "merchant", "source_category", "kind",
    "currency", "amount_minor", "original_currency", "original_amount_minor",
)
_SCHEDULE_FIELDS = ("installment_number", "installment_total")
_NO_SCHEDULE = (None, None)


def initialize_schema(conn):
    conn.execute("""
        create table if not exists credit_card_report_versions (
            user_id text not null,
            issuer text not null,
            card text not null,
            billing_month text not null,
            revision text not null,
            previous_revision text,
            transactions text not null,
            primary key (user_id, issuer, card, billing_month, revision),
            foreign key (user_id, issuer, card, billing_month)
                references credit_card_reports (user_id, issuer, card, billing_month) on delete cascade
        )
    """)
    conn.execute("""
        create table if not exists credit_card_report_sources (
            user_id text not null,
            issuer text not null,
            card text not null,
            billing_month text not null,
            revision text not null,
            sources text not null,
            primary key (user_id, issuer, card, billing_month, revision),
            foreign key (user_id, issuer, card, billing_month)
                references credit_card_reports (user_id, issuer, card, billing_month) on delete cascade
        )
    """)


def load_sources(conn, key, revision):
    row = conn.execute(f"""
        select sources from credit_card_report_sources where {_REPORT_KEY} and revision = ?
    """, (*key, revision)).fetchone()
    return json.loads(row["sources"]) if row else {}


def save_sources(conn, key, revision, sources):
    conn.execute("""
        insert into credit_card_report_sources (user_id, issuer, card, billing_month, revision, sources)
        values (?, ?, ?, ?, ?, ?)
        on conflict (user_id, issuer, card, billing_month, revision) do update set sources = excluded.sources
    """, (*key, revision, json.dumps(sources, ensure_ascii=False, separators=(",", ":"))))


def seen_statement(conn, key, encoded):
    return conn.execute(f"""
        select 1 from credit_card_report_versions where {_REPORT_KEY} and transactions = ?
        union all
        select 1 from credit_card_report_sources, json_each(sources)
        where {_REPORT_KEY} and json_each.value = ?
        limit 1
    """, (*key, encoded, *key, encoded)).fetchone() is not None


def _schedule(row):
    return tuple(row.get(field) for field in _SCHEDULE_FIELDS)


def _without_schedules(rows):
    groups = defaultdict(Counter)
    for row in rows:
        signature = json.dumps(
            {key: value for key, value in row.items() if key not in _SCHEDULE_FIELDS},
            sort_keys=True,
        )
        groups[signature][_schedule(row)] += 1
    return groups


def is_schedule_enrichment(saved, replacement):
    saved_rows = _without_schedules(json.loads(saved))
    new_rows = _without_schedules(json.loads(replacement))
    if saved_rows.keys() != new_rows.keys() or saved_rows == new_rows:
        return False
    for key, old in saved_rows.items():
        new = new_rows[key]
        if old.total() != new.total():
            return False
        if any(new[schedule] < count for schedule, count in old.items() if schedule != _NO_SCHEDULE):
            return False
    return True


def _summarize(rows, merchant_key):
    transactions = defaultdict(lambda: defaultdict(Counter))
    totals = Counter()
    for row in rows:
        key = (merchant_key(row["merchant"]), row["purchase_date"], row["currency"])
        signature = tuple(row.get(field) for field in _SOURCE_FIELDS)
        transactions[key][signature][_schedule(row)] += 1
        totals[row["currency"]] += row["amount_minor"]
    return transactions, totals


def preview(saved, replacement, merchant_key=str.casefold):
    old_groups, old_totals = _summarize(json.loads(saved), merchant_key)
    new_groups, new_totals = _summarize(json.loads(replacement), merchant_key)
    added = removed = changed = 0
    for key in old_groups.keys() | new_groups.keys():
        old_rows, new_rows = old_groups[key], new_groups[key]
        old_only = new_only = 0
        for signature in old_rows.keys() | new_rows.keys():
            old_schedules = old_rows[signature] - new_rows[signature]
            new_schedules = new_rows[signature] - old_rows[signature]
            old_count, new_count = old_schedules.total(), new_schedules.total()
            matched = min(old_count, new_count)
            enriched = min(old_schedules[_NO_SCHEDULE], new_count - new_schedules[_NO_SCHEDULE])
            changed += matched - enriched
            old_only += old_count - matched
            new_only += new_count - matched
        # The exports have no persistent transaction IDs. A unique unmatched
        # purchase on each side can be paired without conflating duplicates.
        if old_only == new_only == 1:
            changed += 1
        else:
            removed += old_only
            added += new_only
    currencies = sorted(old_totals.keys() | new_totals.keys())
    totals = [
        {
            "currency": currency,
            "previous_minor": old_totals[currency],
            "amount_minor": new_totals[currency],
            "change_minor": new_totals[currency] - old_totals[currency],
        }
        for currency in currencies
    ]
    return {"changes": {
        "added": added, "removed": removed, "changed": changed, "totals": totals,
        "currency_digits": {currency: CURRENCY_DIGITS[currency] for currency in currencies},
    }}


def _insert_version(conn, key, revision, previous_revision, transactions):
    conn.execute("""
        insert into credit_card_report_versions
          (user_id, issuer, card, billing_month, revision, previous_revision, transactions)
        values (?, ?, ?, ?, ?, ?, ?)
    """, (*key, revision, previous_revision, transactions))


def _capture_current(conn, key, saved):
    conn.execute("""
        insert into credit_card_report_versions
          (user_id, issuer, card, billing_month, revision, transactions)
        values (?, ?, ?, ?, ?, ?)
        on conflict (user_id, issuer, card, billing_month, revision) do nothing
    """, (*key, saved["revision"], saved["transactions"]))


def archive_replacement(conn, key, saved, encoded):
    # The first correction also captures statements saved before versioning.
    _capture_current(conn, key, saved)
    revision = uuid4().hex
    _insert_version(conn, key, revision, saved["revision"], encoded)
    return revision


def archive_enrichment(conn, key, saved, encoded):
    _capture_current(conn, key, saved)
    previous = conn.execute(f"""
        select previous_revision from credit_card_report_versions
        where {_REPORT_KEY} and revision = ?
    """, (*key, saved["revision"])).fetchone()
    revision = uuid4().hex
    _insert_version(conn, key, revision, previous["previous_revision"], encoded)
    return revision


def _restore(connect, key, expected_revision):
    with connect() as conn:
        conn.execute("begin immediate")
        saved = conn.execute(f"""
            select revision from credit_card_reports where {_REPORT_KEY}
        """, key).fetchone()
        if saved is None:
            raise HTTPException(404, "expense_no_revision")
        if saved["revision"] != expected_revision:
            raise HTTPException(409, "expense_restore_conflict")
        previous = conn.execute(f"""
            select revision, previous_revision, transactions
            from credit_card_report_versions where {_REPORT_KEY} and revision = (
                select previous_revision from credit_card_report_versions
                where {_REPORT_KEY} and revision = ?
            )
        """, (*key, *key, expected_revision)).fetchone()
        if previous is None:
            raise HTTPException(404, "expense_no_revision")
        # Use a fresh active token even when the restored payload is identical
        # to an older upload. A stale confirmation cannot match after undo.
        revision = uuid4().hex
        _insert_version(conn, key, revision, previous["previous_revision"], previous["transactions"])
        conn.execute(f"""
            update credit_card_reports set revision = ?, transactions = ? where {_REPORT_KEY}
        """, (revision, previous["transactions"], *key))
        sources = load_sources(conn, key, previous["revision"])
        if sources:
            save_sources(conn, key, revision, sources)
        _, issuer, card, month = key
        return {
            "status": "restored", "issuer": issuer, "card": card, "month": month,
            "revision": revision, "can_restore": previous["previous_revision"] is not None,
        }


class RestoreStatement(BaseModel):
    revision: str = Field(min_length=1, max_length=64)


def add_routes(router, connect):
    @router.post("/reports/{issuer}/{card}/{month}/restore")
    def restore(request: Request, issuer: str, card: str, month: str, payload: RestoreStatement):
        return _restore(connect, (request.state.auth_user["id"], issuer, card, month), payload.revision)
