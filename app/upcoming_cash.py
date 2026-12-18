"""Read-only upcoming portfolio cash movements in their recorded currencies."""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal
from heapq import nsmallest
from itertools import chain
import math

from . import account_loans
from .bond_redemptions import remaining_parts, saved_parts
from .dividend_calendar import EX_DATE_PROVIDERS, US_MARKETS, _records
from .local_portfolio import LocalPortfolioStore, _account_label, _json_object, _location_key


def _day(value):
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        return None


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _movement(kind, day, account, name, currency, amount, basis):
    return {"kind": kind, "date": day.isoformat(), "account_id": account["id"],
            "account_label": _account_label(account) or account["id"], "name": name,
            "currency": currency, "amount": amount, "amount_basis": basis}


def _nominal_face(currency, market, location):
    return (currency == "USD" and (_location_key(location) == "usa"
                                   or market in {"OTC", "US", "USA", "FINRA", "TREASURY", "BOND"})) or (
        currency == "ILS" and market in {"TASE", "TLV", "TELAVIV"}
    )


def _principal_amounts(quantity, currency, due):
    if quantity is not None:
        try:
            face = account_loans.money(Decimal(str(quantity)), currency=currency)
            remaining = sum(percent for _, percent in due)
            cumulative, paid = Decimal(0), Decimal(0)
            amounts = []
            for _, percent in due:
                cumulative += percent
                cumulative_cash = account_loans.money(face * cumulative / remaining, currency=currency)
                amounts.append(float(cumulative_cash - paid))
                paid = cumulative_cash
            return amounts
        except (ArithmeticError, account_loans.LoanError):
            pass
    return [None] * len(due)


def _bonds(conn, accounts, placeholders, today):
    positions = {}
    ledger = conn.execute(f"""
        select t.*, m.symbol as issue_symbol, m.maturity_date, m.redemption_parts,
               coalesce(s.location, t.location) as bond_location
        from transactions t
        left join manual_securities s on s.id = t.security_id
            or (trim(t.security_id) = '' and s.symbol = t.symbol and s.stock_market = t.stock_market)
        join bond_maturity_dates m on m.symbol = coalesce(s.symbol, t.symbol) and m.stock_market = t.stock_market
        where t.account_db_id in ({placeholders}) and t.asset_class = 'BOND'
              and t.action in ('BUY','SELL','ADD','REMOVE','SHORT')
              and m.maturity_date >= ?
        order by t.trade_date, t.created_at, t.id
        """, (*accounts, today.isoformat()))
    for tx in ledger:
        day = _day(tx["trade_date"])
        if day and day > today:
            continue
        key = (tx["account_db_id"], tx["issue_symbol"], tx["stock_market"])
        position = positions.setdefault(key, {"quantity": 0.0, "cost_basis": 0.0, "realized_profit": 0.0,
                                              "currency": tx["currency"], "valid_face": True,
                                              "valid_position": True, "maturity": tx["maturity_date"],
                                              "parts": tx["redemption_parts"]})
        qty, price = tx["quantity"], tx["price"]
        if (day is None or day.isoformat() != tx["trade_date"] or not _finite(qty) or qty <= 0
                or not _finite(price) or price < 0 or not math.isfinite(qty * price)):
            position["valid_position"] = False
            continue
        position["valid_face"] &= (tx["currency"] == position["currency"]
                                   and _nominal_face(tx["currency"], key[2], tx["bond_location"]))
        LocalPortfolioStore._apply_tx(position, tx)

    for (account_id, symbol, _), position in positions.items():
        quantity, currency = position["quantity"], position["currency"]
        maturity = _day(position["maturity"])
        if not maturity or (position["valid_position"] and _finite(quantity) and quantity <= 0):
            continue
        try:
            parts = saved_parts(position["parts"], position["maturity"])
        except (TypeError, ValueError):
            yield _movement("bond_maturity", maturity, accounts[account_id], symbol, currency, None, "redemption_unknown")
            continue
        due = remaining_parts(parts, maturity, today)
        face = quantity if position["valid_position"] and position["valid_face"] and _finite(quantity) else None
        amounts = _principal_amounts(face, currency, due)
        basis = ("redemption_unknown" if None in amounts else "projected_principal_after_installment"
                 if any(row["date"] < today.isoformat() for row in parts) else "projected_principal")
        for (day, _), amount in zip(due, amounts):
            if amount == 0:
                continue
            kind = "bond_maturity" if day == maturity else "bond_redemption"
            yield _movement(kind, day, accounts[account_id], symbol, currency, amount, basis)


def _loan_installments(conn, accounts, placeholders, today):
    rows = conn.execute(f"select * from account_loans where archived=0 and account_id in ({placeholders})", tuple(accounts))
    for saved in rows:
        loan = account_loans._unpack(saved)
        events = account_loans._events(conn, loan["id"])
        doc, currency = loan["document"], loan["currency"]
        first_dates = [account_loans.day(term["first_payment_date"]) for term in doc["terms"] if term["first_payment_date"]]
        if not first_dates:
            continue
        paid_dates = {e["event_date"] for e in events if e["kind"] == "payment" and e["details"].get("scheduled")}
        horizon = date.fromordinal(min(date.max.toordinal(), max(today, *first_dates).toordinal() + 3 * 366))
        shown = 0
        for day, term in account_loans.due_dates(doc, horizon):
            if day.isoformat() in paid_dates:
                continue
            current = account_loans.state(loan, events, day)
            due = account_loans.money(current["principal"] + current["accrued"], currency=currency)
            payment = min(Decimal(term["payment_amount"]), due)
            if payment <= 0:
                continue
            interest = min(payment, account_loans.money(current["accrued"], currency=currency))
            principal = min(account_loans.money(current["principal"], currency=currency), payment - interest)
            events.append({"kind": "payment", "event_date": day.isoformat(),
                           "details": {"principal": principal, "interest": interest}})
            # Overdue installments are simulated in order so later installments
            # respect the remaining balance. Reads never post a cash transaction.
            events.sort(key=lambda event: event["event_date"])
            if day >= today:
                yield _movement("loan_payment", day, accounts[loan["account_id"]], doc["name"],
                                currency, -float(payment), "scheduled")
                shown += 1
            if shown == 3 or (payment == due and not any(e["kind"] == "balance_corrected" and
                                                          e["event_date"] > day.isoformat() for e in events)):
                break


def _dividends(conn, accounts, placeholders, today, cached_dividends):
    params = tuple(accounts)
    recorded = defaultdict(list)
    for event in conn.execute(f"""select * from events where account_db_id in ({placeholders})
                                   and type='DIVIDEND'""", params):
        details = _json_object(event["details"])
        pay = _day(details.get("payment_date"))
        key = (event["account_db_id"], event["symbol"], event["stock_market"], event["currency"])
        recorded[key].append((event, details, pay))
        if (event["status"] == "pending" and pay and pay >= today
                and _finite(event["net_amount"]) and event["net_amount"] > 0):
            yield _movement("dividend", pay, accounts[key[0]], key[1], key[3], event["net_amount"], "expected_net")
    if cached_dividends is None:
        return

    # Reconstruct quantities at entitlement, including positions sold between
    # the ex-date and payment date. Restrict cache reads to eligible listings.
    groups = defaultdict(lambda: defaultdict(list))
    ledger = conn.execute(f"""
        select t.account_db_id,t.symbol,t.stock_market,t.currency,t.action,t.trade_date,t.quantity,
               s.id as manual_security_id,s.secondary_symbol
        from transactions t left join manual_securities s on s.id=t.security_id or
             (trim(t.security_id)='' and s.symbol=t.symbol and s.stock_market=t.stock_market)
        where t.account_db_id in ({placeholders}) and t.asset_class in ('EQUITY','ETF','MUTUALFUND','RSU')
              and t.action in ('BUY','SELL','ADD','REMOVE','SHORT') and t.trade_date <= ?
        order by t.trade_date,t.created_at,t.id""", (*params, today.isoformat()))
    for tx in ledger:
        if tx["manual_security_id"] and not tx["secondary_symbol"]:
            continue
        listing = (tx["symbol"], tx["stock_market"], tx["secondary_symbol"] or "")
        groups[listing][(tx["account_db_id"], tx["currency"])].append(tx)

    for (symbol, market, secondary), positions in groups.items():
        snapshot = cached_dividends(symbol, stock_market=market, secondary_symbol=secondary)
        provider = snapshot.get("provider")
        rows = snapshot.get("items") or []
        for (account_id, currency), txs in positions.items():
            # With no source currency, only the calendar's conventional
            # USD-denominated US market records have a usable cash amount.
            eligible = [row for row in rows if isinstance(row, dict) and
                        (row.get("currency") == currency or (not row.get("currency") and
                         market in US_MARKETS and currency == "USD" and provider in EX_DATE_PROVIDERS))]
            records, _ = _records(eligible, provider, currency)
            for item in records:
                pay, ex = _day(item["payment_date"]), _day(item["ex_date"])
                if not pay or pay < today or not ex or ex > pay:
                    continue
                matches = recorded[(account_id, symbol, market, currency)]
                if any((known_pay == pay and details.get("gross_per_share", item["amount_per_share"]) == item["amount_per_share"])
                       or (event["status"] == "processed" and event["event_date"] == ex.isoformat()
                           and details.get("gross_per_share") == item["amount_per_share"])
                       for event, details, known_pay in matches):
                    continue
                quantity = 0.0
                for tx in txs:
                    if tx["trade_date"] >= ex.isoformat():
                        break
                    qty = tx["quantity"]
                    if not _finite(qty) or qty < 0:
                        quantity = math.nan
                        break
                    if tx["action"] == "REMOVE":
                        quantity -= math.copysign(min(abs(quantity), qty), quantity)
                    else:
                        quantity += qty if tx["action"] in {"BUY", "ADD"} else -qty
                estimated = quantity * item["amount_per_share"]
                if math.isfinite(estimated) and estimated > 0:
                    yield _movement("dividend", pay, accounts[account_id], symbol, currency, estimated, "estimated_gross")


def upcoming_cash_movements(conn, accounts, today, *, cached_dividends=None):
    """Return the first three dated events, without modifying the cash ledger."""
    selected = {row["id"]: row for row in accounts}
    if not selected:
        return []
    marks = ",".join("?" for _ in selected)
    events = chain(_bonds(conn, selected, marks, today), _loan_installments(conn, selected, marks, today),
                   _dividends(conn, selected, marks, today, cached_dividends))
    return nsmallest(3, events, key=lambda row: (row["date"], row["kind"], row["account_id"], row["name"]))
