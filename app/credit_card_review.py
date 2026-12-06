"""Private card review preferences and analyses over reconciled statement rows."""
from __future__ import annotations

from calendar import monthrange
from collections import Counter, defaultdict
from datetime import date, datetime
from hashlib import sha256
import json
import re
from statistics import median
from unicodedata import normalize
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from .credit_card_expenses import CATEGORIES, STATEMENT_ISSUERS, ExpenseError, _metric_rows, _previous_month, _recurring
from .credit_card_registry import load_registry
from .currency_units import CURRENCY_DIGITS

CATEGORY_KEYS = {*CATEGORIES.values(), "uncategorized"}
PREFERENCES = ("cards", "rules", "categories", "limits", "subscriptions", "installments", "refunds",
               "expected_refunds", "reviewed", "bank_bills")


def initialize_review_schema(conn):
    conn.execute("""
        create table if not exists credit_card_review_settings (
            user_id text primary key references app_users(id) on delete cascade,
            preferences text not null
        )
    """)


def _preferences(conn, owner):
    found = conn.execute("select preferences from credit_card_review_settings where user_id = ?", (owner,)).fetchone()
    saved = json.loads(found["preferences"]) if found else {}
    return {key: saved.get(key, {}) for key in PREFERENCES}


def _stored_reports(conn, owner):
    return conn.execute("""
        select r.issuer, r.card, r.billing_month, r.revision, r.transactions,
               v.previous_revision is not null as can_restore
        from credit_card_reports r
        left join credit_card_report_versions v on v.user_id = r.user_id and v.issuer = r.issuer
          and v.card = r.card and v.billing_month = r.billing_month and v.revision = r.revision
        where r.user_id = ? order by r.billing_month desc, r.issuer, r.card
    """, (owner,)).fetchall()


def _month(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value) or value.startswith("0000"):
        raise ExpenseError("expense_invalid_month")
    return value


def _merchant(value):
    return " ".join(normalize("NFKC", value).casefold().split())


def _card(row):
    return row["issuer"], row["card"]


def _scope(row):
    return *_card(row), row["currency"]


def _series(row):
    return *_scope(row), _merchant(row["merchant"])


def _key(values):
    return json.dumps(values, ensure_ascii=False, separators=(",", ":"))


def _raw_rows(stored):
    for report in stored:
        occurrences = Counter()
        for row in json.loads(report["transactions"]):
            fields = {key: value for key, value in row.items() if key not in {"installment_number", "installment_total"}}
            digest = sha256(json.dumps(fields, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            occurrences[digest] += 1
            row["id"] = f"{digest}.{occurrences[digest]}"
            yield row


def _rows(stored, settings):
    rules = settings["rules"]
    skip = {key: set(rule["skip_ids"]) for key, rule in rules.items()}
    rows = []
    for row in _raw_rows(stored):
        identity = row["id"]
        row["issuer_category"] = row["category"]
        merchant = _merchant(row["merchant"])
        category = settings["categories"].get(identity)
        if category is None and merchant in rules:
            rule = rules[merchant]
            category = rule.get("frozen", {}).get(identity) if identity in skip[merchant] else rule["category"]
        row["category_override"] = category
        if category:
            row["category"] = category
        row["reviewed"] = identity in settings["reviewed"]
        rows.append(row)
    if settings["refunds"]:
        by_id, links, _, _ = _refunds(rows, settings)
        for credit_id, purchase_id in links.items():
            credit = by_id[credit_id]
            if credit["category_override"] is None:
                credit["category"] = by_id[purchase_id]["category"]
    return rows


def _group(rows, key):
    grouped = defaultdict(list)
    for row in rows:
        grouped[key(row)].append(row)
    return grouped


def _card_list(scopes):
    grouped = defaultdict(set)
    for issuer, card, currency in scopes:
        grouped[(issuer, card)].add(currency)
    return [
        {"issuer": issuer, "card": card, "currencies": sorted(currencies)}
        for (issuer, card), currencies in sorted(grouped.items())
    ]


def _coverage(stored, preferences, month):
    if not month:
        return [], {"expected": 0, "present": 0, "complete": False}
    first_seen = {}
    present = set()
    for report in stored:
        key = _card(report)
        first_seen[key] = min(first_seen.get(key, report["billing_month"]), report["billing_month"])
        if report["billing_month"] == month:
            present.add(key)
    keys = set(first_seen) | {tuple(json.loads(key)) for key in preferences}
    cards = []
    for issuer, card in sorted(keys):
        key = (issuer, card)
        months = preferences.get(_key(key), {})
        effective = max((as_of for as_of in months if as_of <= month), default=None)
        expected = months[effective] if effective else first_seen.get(key, "9999-12") <= month
        cards.append({"issuer": issuer, "card": card, "expected": expected, "present": key in present})
    missing = sum(item["expected"] and not item["present"] for item in cards)
    expected = sum(item["expected"] for item in cards)
    return cards, {"expected": expected, "present": expected - missing, "complete": bool(expected) and missing == 0}


def _cover_scopes(billed, month):
    return {_scope(row) for row in billed.get(month, [])}


def _range_months(month, size):
    months = []
    for _ in range(size):
        if not month:
            break
        months.append(month)
        month = _previous_month(month)
    return months


def _bank_bill_version(schedule, month):
    stopped = schedule.get("end_month")
    if stopped and month >= stopped:
        return None
    return max((period for period in schedule["versions"] if period <= month), default=None)


def _bank_bills(schedules, month, calendar_month, card_currencies):
    rows = []
    totals = Counter()
    periods = set()
    currencies = {"ILS", "EUR", "USD", *card_currencies}
    year, number = map(int, month.split("-"))
    last_day = monthrange(year, number)[1]
    for identity, schedule in schedules.items():
        periods.update(schedule["versions"])
        if schedule.get("end_month"):
            periods.add(schedule["end_month"])
        currencies.update(version["currency"] for version in schedule["versions"].values())
        effective = _bank_bill_version(schedule, month)
        if effective is None:
            continue
        current = schedule["versions"][effective]
        due_day = current["due_day"]
        rows.append({
            **current, "id": identity, "start_month": effective,
            "due_date": date(year, number, min(due_day, last_day)).isoformat() if due_day else None,
        })
        totals[current["currency"]] += current["amount_minor"]
    if periods:
        earliest_year, earliest_month = map(int, min(periods).split("-"))
        current_year, current_month = map(int, calendar_month.split("-"))
        age = (current_year - earliest_year) * 12 + current_month - earliest_month + 1
        periods.update(_range_months(calendar_month, age))
    return {
        "bank_bills": sorted(rows, key=lambda row: (row["due_date"] is None, row["due_date"] or "", row["name"].casefold())),
        "bank_bill_totals": [{"currency": code, "amount_minor": amount} for code, amount in sorted(totals.items())],
        "bank_bill_months": sorted(periods, reverse=True),
        "bank_bill_currency_digits": {code: CURRENCY_DIGITS[code] for code in sorted(currencies)},
        "bank_bill_month": month,
    }


def _totals_by_group(rows, field):
    return _metric_rows(rows, [], (*((field,) if field else ()), "currency"), False)


def _monthly_expense_totals(card_rows, bank_bill_totals):
    reported = Counter()
    for row in card_rows:
        reported[row["currency"]] += row["amount_minor"]
    planned = {row["currency"]: row["amount_minor"] for row in bank_bill_totals}
    return [
        {
            "currency": currency,
            "card_minor": reported.get(currency),
            "bank_bill_minor": planned.get(currency),
            "amount_minor": reported[currency] + planned.get(currency, 0),
        }
        for currency in sorted(reported.keys() | planned.keys())
    ]


def _monthly_totals(current, previous, comparable):
    totals = _metric_rows(current, previous, ("currency",), comparable)
    credits = Counter()
    for row in current:
        if row["amount_minor"] < 0:
            credits[row["currency"]] += row["amount_minor"]
    for item in totals:
        item["credits_minor"] = credits[item["currency"]]
        item["purchases_minor"] = item["amount_minor"] - item["credits_minor"]
    return totals


def _drivers(current, previous):
    fields = ("category", "merchant", "currency")

    def key(row):
        return tuple(row[field] for field in fields)

    current_group = _group(current, key)
    previous_group = _group(previous, key)
    result = []
    for item in _metric_rows(current, previous, fields, True):
        if not item["change_minor"]:
            continue
        new_rows, old_rows = current_group[key(item)], previous_group[key(item)]
        current_credits = sum(row["amount_minor"] for row in new_rows if row["amount_minor"] < 0)
        previous_credits = sum(row["amount_minor"] for row in old_rows if row["amount_minor"] < 0)
        result.append({
            **item, "current_ids": [row["id"] for row in new_rows], "previous_ids": [row["id"] for row in old_rows],
            "previous_transactions": [
                {field: row[field] for field in ("id", "purchase_date", "issuer", "card", "amount_minor")}
                for row in old_rows
            ],
            "credit_change_minor": current_credits - previous_credits,
        })
    return sorted(result, key=lambda item: (item["currency"], -abs(item["change_minor"]), item["merchant"]))


def _trend(by_month, stored, settings, billed, month, periods, basis):
    period_months = _range_months(month, periods)
    # Keep gaps visible. Use one fixed set across all available periods in this chart.
    seen = [set(map(_scope, by_month[item])) for item in period_months if by_month.get(item)]
    if basis == "billing":
        seen = [_cover_scopes(billed, item) for item in period_months if billed.get(item)]
    matched = set.intersection(*seen) if seen else set()
    periods_out = []
    for item in period_months:
        rows = by_month.get(item, [])
        matched_rows = [row for row in rows if _scope(row) in matched]
        coverage = _coverage(stored, settings["cards"], item)[1]
        periods_out.append({
            "month": item, "available": bool(rows), "coverage_complete": basis == "billing" and coverage["complete"],
            "totals": _totals_by_group(rows, None), "categories": _totals_by_group(rows, "category"),
            "merchants": _totals_by_group(rows, "merchant"),
            "cards": _metric_rows(rows, [], ("issuer", "card", "currency"), False),
            "matched_totals": _totals_by_group(matched_rows, None),
            "matched_categories": _totals_by_group(matched_rows, "category"),
            "matched_merchants": _totals_by_group(matched_rows, "merchant"),
        })
    return periods_out, _card_list(matched)


def _next_date(value):
    current = date.fromisoformat(value)
    year, month = current.year + (current.month == 12), current.month % 12 + 1
    if year > 9999:
        return None
    return date(year, month, min(current.day, monthrange(year, month)[1])).isoformat()


def _subscriptions(billed, month, settings):
    if not month:
        return []
    months = _range_months(month, 6)
    monthly = {item: _group(billed.get(item, []), _series) for item in months}
    active = set()
    for item in months[:3]:
        previous = _previous_month(item)
        earlier = _previous_month(previous) if previous else None
        active.update(_series(row) for row in _recurring(billed.get(item, []), billed.get(previous, []), billed.get(earlier, [])))
    decisions = settings["subscriptions"]
    active.update(tuple(json.loads(key)) for key in decisions)
    covered = _cover_scopes(billed, month)
    prior_covered = _cover_scopes(billed, months[1]) if len(months) > 1 else set()
    result = []
    for key in active:
        decision = decisions.get(_key(key))
        # A different installment or a credit never becomes a subscription payment.
        groups = [
            [row for row in monthly[item].get(key, []) if row["kind"] in {"regular", "recurring"} and row["amount_minor"] > 0]
            for item in months
        ]
        current, *older = groups
        prior = next((rows for rows in older if rows), [])
        if not (current or prior):
            continue
        row = (current or prior)[0]
        scope = _scope(row)
        amount = sum(part["amount_minor"] for part in current) if current else None
        previous = sum(part["amount_minor"] for part in prior) if prior else None
        change = amount - previous if len(current) == len(prior) == 1 else None
        status = "steady"
        if not current:
            status = "missing" if scope in covered else "awaiting"
        elif change is not None and change > 0:
            status = "increased"
        elif not prior and scope in prior_covered:
            status = "new"
        next_date = _next_date(row["billing_date"])
        if not current and next_date and next_date[:7] < month:
            year, month_number = map(int, month.split("-"))
            day = min(date.fromisoformat(row["billing_date"]).day, monthrange(year, month_number)[1])
            next_date = date(year, month_number, day).isoformat()
        result.append({
            "merchant": row["merchant"], "issuer": row["issuer"], "card": row["card"], "currency": row["currency"],
            "amount_minor": amount, "previous_minor": previous, "change_minor": change, "status": status,
            "decision": decision, "next_date": next_date, "previous_date": prior[0]["billing_date"] if prior else None,
        })
    return sorted(result, key=lambda item: (item["decision"] == "ignored", item["merchant"].casefold(), item["card"]))


def _installments(rows, settings):
    result = []
    for row in rows:
        if row["kind"] != "installment" or row["amount_minor"] <= 0:
            continue
        manual = settings["installments"].get(row["id"])
        number, total = manual or (row.get("installment_number"), row.get("installment_total"))
        verified_amount = (
            row["original_currency"] == row["currency"] and total is not None
            and row["original_amount_minor"] == row["amount_minor"] * total
        )
        remaining = None
        if number is not None and (verified_amount or manual or total == number):
            remaining = (total - number) * row["amount_minor"]
        result.append({
            "id": row["id"], "merchant": row["merchant"], "issuer": row["issuer"], "card": row["card"],
            "currency": row["currency"], "amount_minor": row["amount_minor"], "number": number, "total": total,
            "remaining_minor": remaining, "next_date": _next_date(row["billing_date"]) if total and total > number else None,
            "source": "manual" if manual else "statement" if total else "unknown",
        })
    return result


def _details(row):
    return {field: row[field] for field in ("id", "merchant", "purchase_date", "amount_minor", "currency")}


def _eligible_refund(credit, purchase):
    return (
        credit["amount_minor"] < 0 < purchase["amount_minor"] and credit["currency"] == purchase["currency"]
        and purchase["purchase_date"] <= credit["purchase_date"] and purchase["billing_date"] <= credit["billing_date"]
    )


def _refunds(rows, settings):
    by_id = {row["id"]: row for row in rows}
    links = {}
    applied = defaultdict(list)
    for credit_id, purchase_id in settings["refunds"].items():
        credit, purchase = by_id.get(credit_id), by_id.get(purchase_id)
        if credit and purchase and _eligible_refund(credit, purchase):
            links[credit_id] = purchase_id
            applied[purchase_id].append(credit)
    amounts = {key: sum(-credit["amount_minor"] for credit in credits) for key, credits in applied.items()}
    return by_id, links, applied, amounts


def _refund_view(current, rows, settings):
    by_id, links, applied, amounts = _refunds(rows, settings)
    positives = _group((row for row in rows if row["amount_minor"] > 0), lambda row: row["currency"])
    for row in current:
        identity = row["id"]
        if row["amount_minor"] > 0 and identity in amounts:
            restored = amounts[identity]
            row["refunded_minor"] = restored
            row["net_cost_minor"] = row["amount_minor"] - restored
        if row["amount_minor"] >= 0:
            continue
        linked = links.get(identity)
        if linked:
            purchase = by_id[linked]
            row["refund_of"] = linked
            row["refund_of_details"] = _details(purchase)
            row["net_cost_minor"] = purchase["amount_minor"] - amounts[linked]
        candidates = [
            item for item in positives[row["currency"]]
            if _eligible_refund(row, item) and -row["amount_minor"] <= item["amount_minor"] - amounts.get(item["id"], 0)
        ]
        candidates.sort(key=lambda item: (
            _series(item) == _series(row), item["amount_minor"] == -row["amount_minor"], item["purchase_date"]
        ), reverse=True)
        row["refund_candidates"] = [_details(item) for item in candidates[:12]]
        direct = [item for item in candidates if _series(item) == _series(row)]
        exact = [item for item in direct if item["amount_minor"] - amounts.get(item["id"], 0) == -row["amount_minor"]]
        suggested = exact[0] if len(exact) == 1 else direct[0] if len(direct) == 1 else None
        if not linked and suggested:
            row["suggested_refund"] = _details(suggested)
            row["suggested_refund_of"] = suggested["id"]
    waiting = []
    for identity, amount in settings["expected_refunds"].items():
        if identity not in by_id:
            continue
        matches = applied.get(identity, [])
        remaining = max(0, amount - amounts.get(identity, 0))
        waiting.append({
            **_details(by_id[identity]), "amount_minor": amount, "remaining_minor": remaining,
            "matched_id": matches[-1]["id"] if matches else None,
        })
    return waiting


def _queue(current, rows):
    series = _group((row for row in rows if row["amount_minor"] > 0), _series)
    # The duplicate key includes both dates, so all peers are in the selected month
    # under either date basis. Include reviewed peers for side-by-side evidence.
    for peers in _group(current, _duplicate_key).values():
        if len(peers) > 1:
            group_id = min(row["id"] for row in peers)
            for row in peers:
                row["duplicate_group"] = group_id
    review = []
    for row in current:
        reasons = []
        if row["category"] == "uncategorized":
            reasons.append("uncategorized")
        if "duplicate_group" in row:
            reasons.append("duplicate")
        if row["amount_minor"] < 0 and not row.get("refund_of"):
            reasons.append("unmatched_credit")
        comparable = [
            item["amount_minor"] for item in series.get(_series(row), [])
            if item["purchase_date"] < row["purchase_date"] and item["billing_date"] < row["billing_date"]
        ]
        baseline = median(comparable) if len(comparable) >= 3 else None
        if baseline and row["amount_minor"] >= 2 * baseline and row["amount_minor"] > baseline:
            reasons.append("unusual")
            row["usual_amount_minor"] = baseline
            row["usual_sample_count"] = len(comparable)
        row["review_reasons"] = reasons
        if reasons and not row["reviewed"]:
            review.append({"id": row["id"], "reasons": reasons})
    return review


def _duplicate_key(row):
    return *_series(row), row["purchase_date"], row["billing_date"], row["amount_minor"]


def load_view(connect, owner, month, basis, periods):
    if month:
        _month(month)
    if basis not in {"billing", "purchase"} or periods not in {3, 6, 12}:
        raise ExpenseError("expense_review_invalid")
    with connect() as conn:
        conn.execute("begin")
        stored = _stored_reports(conn, owner)
        settings = _preferences(conn, owner)
        registry = load_registry(conn, owner, stored)
    rows = _rows(stored, settings)
    billed = _group(rows, lambda row: row["billing_date"][:7])
    by_month = billed if basis == "billing" else _group(rows, lambda row: row["purchase_date"][:7])
    months = sorted(by_month, reverse=True)
    month = month or (months[0] if months else None)
    calendar_month = datetime.now(ZoneInfo("Asia/Jerusalem")).date().isoformat()[:7]
    checklist_month = month or calendar_month
    previous_month = _previous_month(month) if month else None
    current = by_month.get(month, [])
    previous = by_month.get(previous_month, [])
    earlier = by_month.get(_previous_month(previous_month), []) if previous_month else []
    scopes = {_scope(row) for row in current}
    prior_scopes = {_scope(row) for row in previous}
    comparable = bool(scopes and scopes == prior_scopes)
    cards, coverage = _coverage(stored, settings["cards"], checklist_month)
    if basis == "purchase":
        coverage["complete"] = False
    shared = scopes & prior_scopes
    matched_now = [row for row in current if _scope(row) in shared]
    matched_before = [row for row in previous if _scope(row) in shared]
    trend, trend_cards = _trend(by_month, stored, settings, billed, month, periods, basis)
    limits = []
    for token, amount in sorted(settings["limits"].items()):
        category, currency = json.loads(token)
        used = sum(row["amount_minor"] for row in current if (row["category"], row["currency"]) == (category, currency))
        limits.append({"category": category, "currency": currency, "limit_minor": amount,
                       "amount_minor": used, "remaining_minor": amount - used})
    waiting = _refund_view(current, rows, settings)
    registered_ids = {_card(entry): entry["id"] for entry in registry["cards"] if entry["issuer"]}
    review = _queue(current, rows)
    currencies = {row[field] for row in rows for field in ("currency", "original_currency") if row[field]}
    currencies.update(item["currency"] for item in limits)
    bank_bills = _bank_bills(settings["bank_bills"], checklist_month, calendar_month, currencies)
    return {
        "months": months, "month": month, "previous_month": previous_month, "comparable": comparable,
        "basis": basis, "calendar_month": calendar_month,
        "card_registry": registry,
        "currency_digits": {code: CURRENCY_DIGITS[code] for code in sorted(currencies)},
        "totals": _monthly_totals(current, previous, comparable),
        "categories": _metric_rows(current, previous, ("category", "currency"), comparable),
        "transactions": sorted(current, key=lambda row: (row["billing_date" if basis == "billing" else "purchase_date"],
                                                         row["purchase_date"]), reverse=True),
        "recurring": _recurring(current, previous, earlier),
        "reports": [
            {"issuer": report["issuer"], "card": report["card"], "month": report["billing_month"],
             "registered_card_id": registered_ids.get(_card(report)),
             "revision": report["revision"], "can_restore": bool(report["can_restore"]), "reconciled": True,
             "transaction_count": sum(_card(row) == _card(report) for row in billed.get(month, []))}
            for report in stored if report["billing_month"] == month
        ],
        "history": [{"month": item, "totals": _totals_by_group(by_month[item], None)} for item in months],
        "features": {
            "cards": cards, "coverage": coverage, "checklist_month": checklist_month,
            "drivers": _drivers(matched_now, matched_before),
            "cohort": {
                "comparable": bool(shared), "cards": _card_list(shared),
                "totals": _metric_rows(matched_now, matched_before, ("currency",), bool(shared)),
                "categories": _metric_rows(matched_now, matched_before, ("category", "currency"), bool(shared)),
            },
            "trend": trend, "trend_cards": trend_cards, "limits": limits,
            "subscriptions": _subscriptions(billed, month, settings),
            "installments": _installments(current, settings),
            "review": review, "expected_refunds": waiting,
            "rules": [
                {"id": key, "merchant": rule["merchant"], "category": rule["category"], "apply_history": rule["apply_history"]}
                for key, rule in sorted(settings["rules"].items())
            ],
            **bank_bills,
            "monthly_expense_totals": _monthly_expense_totals(current, bank_bills["bank_bill_totals"]),
        },
    }


def _require(condition):
    if not condition:
        raise ExpenseError("expense_review_invalid")


def _lookup(rows, identity):
    _require(isinstance(identity, str) and identity in rows)
    return rows[identity]


def _category(value):
    _require(isinstance(value, str) and value in CATEGORY_KEYS)
    return value


def _positive_amount(value):
    _require(type(value) is int and 0 < value <= 10**12)
    return value


def _save_bank_bill(schedules, payload, action):
    month = _month(payload.get("month"))
    identity = payload.get("id")
    request_id = payload.get("request_id")
    if identity is not None:
        _require(isinstance(identity, str) and identity in schedules)
        schedule = schedules[identity]
        if action == "end_bank_bill" and schedule.get("end_month") == month:
            return {"id": identity}
        _require(_bank_bill_version(schedule, month) is not None)
    else:
        _require(action == "bank_bill")
        identity = uuid4().hex
        schedule = {"versions": {}}
    if action == "end_bank_bill":
        schedule["end_month"] = month
        return {"id": identity}
    name, currency, due_day = payload.get("name"), payload.get("currency"), payload.get("due_day")
    _require(isinstance(name, str) and 0 < len(name.strip()) <= 120)
    _require(isinstance(currency, str) and currency in CURRENCY_DIGITS)
    _require(due_day is None or (type(due_day) is int and 1 <= due_day <= 31))
    version = {
        "name": name.strip(), "category": _category(payload.get("category")), "currency": currency,
        "amount_minor": _positive_amount(payload.get("amount_minor")), "due_day": due_day,
    }
    if payload.get("id") is None and request_id is not None:
        _require(isinstance(request_id, str))
        try:
            identity = UUID(request_id).hex
        except ValueError:
            raise ExpenseError("expense_review_invalid") from None
        fingerprint = sha256(_key([month, version]).encode()).hexdigest()
        if existing := schedules.get(identity):
            if existing.get("create_fingerprint") == fingerprint:
                return {"id": identity}
            raise ExpenseError("expense_bank_bill_request_conflict", 409)
        schedule["create_fingerprint"] = fingerprint
    schedule["versions"][month] = version
    schedules[identity] = schedule
    return {"id": identity}


def _save_category(prefs, rows, payload, action):
    row = _lookup(rows, payload.get("id"))
    if action == "category":
        value = payload.get("category")
        if value is None:
            prefs["categories"].pop(row["id"], None)
        else:
            prefs["categories"][row["id"]] = _category(value)
        return {}
    value = _category(payload.get("category"))
    applies = payload.get("apply_history")
    _require(type(applies) is bool)
    merchant = _merchant(row["merchant"])
    matching = [item for item in rows.values() if _merchant(item["merchant"]) == merchant]
    count = sum(item["category"] != value and item["id"] not in prefs["categories"] for item in matching)
    if action == "rule":
        if "expected_history_count" in payload:
            expected = payload["expected_history_count"]
            _require(applies and type(expected) is int and expected >= 0)
            if count != expected:
                raise ExpenseError("expense_rule_preview_stale", 409)
        prefs["rules"][merchant] = {"merchant": row["merchant"], "category": value, "apply_history": applies,
                                     "skip_ids": [] if applies else [item["id"] for item in matching],
                                     "frozen": {} if applies else {
                                         item["id"]: item["category_override"] for item in matching
                                         if item["category_override"] and item["id"] not in prefs["categories"]
                                     }}
    return {"count": count if applies else 0}


def _save_refund(prefs, rows, payload, action):
    row = _lookup(rows, payload.get("id"))
    if action == "expect_refund":
        amount = payload.get("amount_minor")
        _require(row["amount_minor"] > 0)
        if amount is None:
            prefs["expected_refunds"].pop(row["id"], None)
        else:
            _require(_positive_amount(amount) <= row["amount_minor"])
            prefs["expected_refunds"][row["id"]] = amount
        return
    _require(row["amount_minor"] < 0)
    identity = payload.get("purchase_id")
    if identity is None:
        prefs["refunds"].pop(row["id"], None)
        return
    purchase = _lookup(rows, identity)
    _require(_eligible_refund(row, purchase))
    _, links, _, amounts = _refunds(rows.values(), prefs)
    previously_applied = -row["amount_minor"] if links.get(row["id"]) == identity else 0
    _require(amounts.get(identity, 0) - previously_applied - row["amount_minor"] <= purchase["amount_minor"])
    prefs["refunds"][row["id"]] = identity


def _change(prefs, rows, payload):
    action = payload.get("action")
    if action in ("category", "rule", "rule_preview"):
        return _save_category(prefs, rows, payload, action)
    if action == "remove_rule":
        key = payload.get("id")
        _require(isinstance(key, str) and key in prefs["rules"])
        del prefs["rules"][key]
    elif action == "card":
        issuer, card, expected = (payload.get(field) for field in ("issuer", "card", "expected"))
        _require(isinstance(issuer, str) and issuer in STATEMENT_ISSUERS and isinstance(card, str)
                 and bool(re.fullmatch(r"[0-9]{4}", card))
                 and type(expected) is bool)
        prefs["cards"].setdefault(_key((issuer, card)), {})[_month(payload.get("month"))] = expected
    elif action == "limit":
        category, currency = _category(payload.get("category")), payload.get("currency")
        _require(isinstance(currency, str) and currency in CURRENCY_DIGITS)
        key = _key((category, currency))
        amount = payload.get("limit_minor")
        if amount is None:
            prefs["limits"].pop(key, None)
        else:
            prefs["limits"][key] = _positive_amount(amount)
    elif action == "subscription":
        issuer, card, currency, merchant, decision = (payload.get(field) for field in
                                                      ("issuer", "card", "currency", "merchant", "decision"))
        _require(isinstance(merchant, str) and decision in (None, "confirmed", "ignored"))
        identity = issuer, card, currency, _merchant(merchant)
        _require(any(_series(row) == identity and row["kind"] in {"regular", "recurring"} and
                     row["amount_minor"] > 0 for row in rows.values()))
        if decision is None:
            prefs["subscriptions"].pop(_key(identity), None)
        else:
            prefs["subscriptions"][_key(identity)] = decision
    elif action == "installment":
        row = _lookup(rows, payload.get("id"))
        number, total = payload.get("number"), payload.get("total")
        _require(row["kind"] == "installment")
        if number is None and total is None:
            prefs["installments"].pop(row["id"], None)
        else:
            _require(type(number) is int and type(total) is int and 1 <= number <= total <= 120)
            prefs["installments"][row["id"]] = [number, total]
    elif action in ("refund", "expect_refund"):
        _save_refund(prefs, rows, payload, action)
    elif action == "review":
        ids, reviewed = payload.get("ids"), payload.get("reviewed")
        _require(isinstance(ids, list) and 1 <= len(ids) <= 1000 and type(reviewed) is bool)
        for identity in ids:
            _lookup(rows, identity)
            if reviewed:
                prefs["reviewed"][identity] = True
            else:
                prefs["reviewed"].pop(identity, None)
    else:
        raise ExpenseError("expense_review_invalid")
    return {}


def save_review(connect, owner, payload):
    with connect() as conn:
        conn.execute("begin immediate")
        settings = _preferences(conn, owner)
        action = payload.get("action")
        if action in ("bank_bill", "end_bank_bill"):
            response = _save_bank_bill(settings["bank_bills"], payload, action)
        else:
            stored = _stored_reports(conn, owner)
            rows = {row["id"]: row for row in _rows(stored, settings)}
            response = _change(settings, rows, payload)
        if payload["action"] != "rule_preview":
            conn.execute("""
                insert into credit_card_review_settings (user_id, preferences) values (?, ?)
                on conflict (user_id) do update set preferences = excluded.preferences
            """, (owner, _key(settings)))
        return {"status": "saved", **response}
