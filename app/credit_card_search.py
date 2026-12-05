"""Search the active statement history belonging to one signed-in user."""
from datetime import date
import re

from fastapi import HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from .credit_card_expenses import ExpenseError, STATEMENT_ISSUERS, _minor
from .credit_card_review import _merchant, _raw_rows
from .currency_units import CURRENCY_DIGITS


class TransactionSearch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    merchant: str = Field("", max_length=256)
    issuer: str = ""
    card: str = ""
    currency: str = ""
    minimum: str = Field("", max_length=24)
    maximum: str = Field("", max_length=24)
    basis: str = "billing"
    date_from: str = ""
    date_to: str = ""
    page: int = Field(0, ge=0)
    page_size: int = Field(50, ge=1, le=100)


def _date_bound(value):
    if value:
        try:
            if date.fromisoformat(value).isoformat() == value:
                return value
        except ValueError:
            pass
        raise ExpenseError("expense_search_date")
    return ""


def _amount_bound(value, currency):
    if not value:
        return None
    if not currency:
        raise ExpenseError("expense_search_currency")
    if not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", value):
        raise ExpenseError("expense_search_amount")
    if len(value.partition(".")[2]) > CURRENCY_DIGITS[currency]:
        raise ExpenseError("expense_search_amount")
    try:
        return _minor(value, currency)
    except ExpenseError:
        raise ExpenseError("expense_search_amount") from None


def search_transactions(connect, owner, *, merchant, issuer, card, currency, minimum, maximum,
                        basis, date_from, date_to, page, page_size):
    if basis not in {"billing", "purchase"}:
        raise ExpenseError("expense_search_invalid")
    if (issuer or card) and (issuer not in STATEMENT_ISSUERS or not re.fullmatch(r"[0-9]{4}", card)):
        raise ExpenseError("expense_search_invalid")
    if currency and currency not in CURRENCY_DIGITS:
        raise ExpenseError("expense_search_currency")
    date_from, date_to = _date_bound(date_from), _date_bound(date_to)
    if date_from and date_to and date_from > date_to:
        raise ExpenseError("expense_search_date")
    low, high = _amount_bound(minimum, currency), _amount_bound(maximum, currency)
    if low is not None and high is not None and low > high:
        raise ExpenseError("expense_search_amount_order")

    # A report contains precisely one issuer/card/billing month. Purchase dates can span years.
    query = "select transactions from credit_card_reports where user_id = ?"
    params = [owner]
    if issuer:
        query += " and issuer = ? and card = ?"
        params.extend((issuer, card))
    if basis == "billing" and date_from:
        query += " and billing_month >= ?"
        params.append(date_from[:7])
    if basis == "billing" and date_to:
        query += " and billing_month <= ?"
        params.append(date_to[:7])

    needle = _merchant(merchant)
    date_key = "billing_date" if basis == "billing" else "purchase_date"
    matches = []
    with connect() as conn:
        for row in _raw_rows(conn.execute(query, params)):
            when, amount = row[date_key], row["amount_minor"]
            if (date_from and when < date_from) or (date_to and when > date_to):
                continue
            if (currency and row["currency"] != currency) or (low is not None and amount < low) or (high is not None and amount > high):
                continue
            if needle and needle not in _merchant(row["merchant"]):
                continue
            matches.append({key: row[key] for key in
                            ("id", "merchant", "issuer", "card", "purchase_date", "billing_date", "amount_minor", "currency")})
    matches.sort(key=lambda row: (row[date_key], row["billing_date"], row["id"]), reverse=True)
    page = min(page, max(0, len(matches) - 1) // page_size)
    start = page * page_size
    return {"transactions": matches[start:start + page_size], "total": len(matches), "page": page, "page_size": page_size}


def add_search_route(router, connect):
    @router.post("/search")
    def search(request: Request, payload: TransactionSearch):
        try:
            return search_transactions(connect, request.state.auth_user["id"], **payload.model_dump())
        except ExpenseError as exc:
            raise HTTPException(exc.status, detail=exc.detail) from None
