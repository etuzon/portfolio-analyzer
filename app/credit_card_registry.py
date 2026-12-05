"""Per-user card companies and exact links to imported statements."""
from collections import Counter
import re
import sqlite3
from unicodedata import normalize
from uuid import uuid4

from fastapi import HTTPException, Request

from .credit_card_expenses import ExpenseError, STATEMENT_ISSUERS


BUILTIN_COMPANIES = {
    "max": "Max", "cal": "Cal", "yahav": "Bank Yahav", "isracard": "Isracard",
}


def initialize_registry_schema(conn):
    conn.execute("""
        create table if not exists credit_card_companies (
            user_id text not null references app_users(id) on delete cascade,
            id text not null,
            name text not null,
            name_key text not null,
            primary key (user_id, id),
            unique (user_id, name_key)
        )
    """)
    # Family IDs survive portable restores that replace the family table.
    conn.execute("""
        create table if not exists registered_credit_cards (
            user_id text not null references app_users(id) on delete cascade,
            id text not null,
            company_id text not null,
            member_id text not null,
            issuer text,
            card text not null,
            primary key (user_id, id),
            unique (user_id, issuer, card)
        )
    """)
    conn.execute("""
        create unique index if not exists registered_credit_cards_unlinked
        on registered_credit_cards(user_id, company_id, member_id, card) where issuer is null
    """)


def load_registry(conn, user_id, reports):
    companies = [
        {"id": key, "name": name, "builtin": True}
        for key, name in BUILTIN_COMPANIES.items()
    ]
    companies.extend(dict(row) for row in conn.execute("""
        select id, name from credit_card_companies where user_id = ? order by name_key
    """, (user_id,)))
    people = [dict(row) for row in conn.execute("select id, name from family_members order by name, id")]
    names = {person["id"]: person["name"] for person in people}
    counts = Counter((row["issuer"], row["card"]) for row in reports)
    cards = [dict(row) for row in conn.execute("""
        select id, company_id, member_id, issuer, card from registered_credit_cards
        where user_id = ? order by company_id, card, id
    """, (user_id,))]
    for card in cards:
        card["cardholder"] = names.get(card["member_id"])
        card["statement_count"] = counts.pop((card["issuer"], card["card"]), 0)
    unlinked = [
        {"issuer": issuer, "card": card, "statement_count": count}
        for (issuer, card), count in sorted(counts.items())
    ]
    return {"companies": companies, "people": people, "cards": cards, "unlinked": unlinked}


def _save_company(conn, user_id, payload):
    name = payload.get("name")
    if not isinstance(name, str) or not set(payload) <= {"name", "id"}:
        raise ExpenseError("expense_company_invalid")
    name = " ".join(name.split())
    if not 1 <= len(name) <= 100 or any(not char.isprintable() for char in name):
        raise ExpenseError("expense_company_invalid")
    key = normalize("NFKC", name).casefold()
    if key in {label.casefold() for label in BUILTIN_COMPANIES.values()}:
        raise ExpenseError("expense_company_exists", 409)
    company_id = payload.get("id")
    try:
        if company_id is None:
            company_id = str(uuid4())
            conn.execute("insert into credit_card_companies values (?, ?, ?, ?)", (user_id, company_id, name, key))
        else:
            if not isinstance(company_id, str) or not conn.execute("""
                update credit_card_companies set name = ?, name_key = ?
                where user_id = ? and id = ?
            """, (name, key, user_id, company_id)).rowcount:
                raise ExpenseError("expense_company_missing", 404)
    except sqlite3.IntegrityError:
        raise ExpenseError("expense_company_exists", 409) from None
    return {"id": company_id, "name": name}


def _save_card(conn, user_id, payload):
    if not set(payload) <= {"id", "company_id", "member_id", "issuer", "card"}:
        raise ExpenseError("expense_registered_card_invalid")
    card_id, company_id, member_id, issuer, card = (
        payload.get(key) for key in ("id", "company_id", "member_id", "issuer", "card")
    )
    if not isinstance(card, str) or not re.fullmatch(r"[0-9]{4}", card):
        raise ExpenseError("expense_card_suffix_invalid")
    if issuer is not None and (not isinstance(issuer, str) or issuer not in STATEMENT_ISSUERS):
        raise ExpenseError("expense_registered_card_invalid")
    if not isinstance(company_id, str) or (company_id not in BUILTIN_COMPANIES and not conn.execute("""
        select 1 from credit_card_companies where user_id = ? and id = ?
    """, (user_id, company_id)).fetchone()):
        raise ExpenseError("expense_company_missing", 404)
    if not isinstance(member_id, str) or not conn.execute(
        "select 1 from family_members where id = ?", (member_id,)
    ).fetchone():
        raise ExpenseError("expense_cardholder_missing", 404)
    try:
        if card_id is None:
            card_id = str(uuid4())
            conn.execute("insert into registered_credit_cards values (?, ?, ?, ?, ?, ?)",
                         (user_id, card_id, company_id, member_id, issuer, card))
        else:
            if not isinstance(card_id, str) or not conn.execute("""
                update registered_credit_cards set company_id = ?, member_id = ?, issuer = ?, card = ?
                where user_id = ? and id = ?
            """, (company_id, member_id, issuer, card, user_id, card_id)).rowcount:
                raise ExpenseError("expense_registered_card_missing", 404)
    except sqlite3.IntegrityError:
        raise ExpenseError("expense_registered_card_exists", 409) from None
    return {"id": card_id}


def add_registry_routes(router, connect):
    def save(request, payload, writer):
        try:
            with connect() as conn:
                conn.execute("begin immediate")
                return writer(conn, request.state.auth_user["id"], payload)
        except ExpenseError as exc:
            raise HTTPException(exc.status, detail=exc.detail) from None

    @router.post("/card-companies")
    def save_company(request: Request, payload: dict):
        return save(request, payload, _save_company)

    @router.post("/cards")
    def save_card(request: Request, payload: dict):
        return save(request, payload, _save_card)
