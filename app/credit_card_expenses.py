"""Import billed card statements and summarize private, saved spending history."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import BytesIO
import json
import re
from zipfile import BadZipFile, ZipFile

from defusedxml.common import DefusedXmlException
from fastapi import APIRouter, HTTPException, Request
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from starlette.concurrency import run_in_threadpool
from xml.etree.ElementTree import ParseError
from zlib import error as CompressionError

from .currency_units import CURRENCY_DIGITS
from . import credit_card_revisions as revisions

MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_UNPACKED_BYTES = 32 * 1024 * 1024
MAX_ROWS = 10_000
MAX_COLUMNS = 32
MAX_SHEETS = 8
STATEMENT_ISSUERS = {"max", "cal", "yahav"}
OLE_WORKBOOK_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"

MAX_HEADERS = (
    "תאריך עסקה", "שם בית העסק", "קטגוריה", "4 ספרות אחרונות של כרטיס האשראי",
    "סוג עסקה", "סכום חיוב", "מטבע חיוב", "סכום עסקה מקורי", "מטבע עסקה מקורי", "תאריך חיוב",
)
CAL_HEADERS = ("תאריך עסקה", "שם בית עסק", "סכום עסקה", "סכום חיוב", "סוג עסקה", "ענף", "הערות")
MAX_SHEETS_BY_NAME = {'עסקאות במועד החיוב', 'עסקאות חו"ל ומט"ח'}
CURRENCY_SIGNS = {"₪": "ILS", '$': 'USD', '€': 'EUR', '£': 'GBP', 'ש"ח': 'ILS', 'ש״ח': 'ILS'}
CATEGORIES = {
    "מזון וצריכה": "groceries", "מזון ומשקאות": "groceries",
    "מסעדות, קפה וברים": "dining",
    "תחבורה ורכבים": "transport", "תחבורה": "transport",
    "דלק, חשמל וגז": "utilities", "אנרגיה": "utilities", "שירותי תקשורת": "utilities",
    "רפואה ובתי מרקחת": "health", "ביטוח": "insurance",
    "אופנה": "shopping", "קוסמטיקה וטיפוח": "shopping", "חשמל ומחשבים": "shopping",
    "עיצוב הבית": "home", "ריהוט ובית": "home",
    "פנאי, בידור וספורט": "leisure", "פנאי בילוי": "leisure",
    "חינוך": "education", "ספרים ודפוס": "education",
    "עירייה וממשלה": "public_services", "מוסדות": "other",
    "העברת כספים": "transfers", "עמותות ותרומות": "donations", "שונות": "other",
}


class ExpenseError(ValueError):
    def __init__(self, code, status=422, detail=None):
        super().__init__(code)
        self.status = status
        self.detail = code if detail is None else {"code": code, **detail}


def _text(value):
    return " ".join(str(value if value is not None else "").split())


def _currency(value):
    name = _text(value).upper()
    code = CURRENCY_SIGNS.get(name, name)
    if code in CURRENCY_DIGITS:
        return code
    raise ExpenseError("expense_unsupported_currency")


def _minor(value, currency):
    if isinstance(value, bool) or value is None:
        raise ExpenseError("expense_invalid_rows")
    try:
        amount = Decimal(_text(value).replace(",", ""))
        scaled = amount.scaleb(CURRENCY_DIGITS[currency])
        if scaled.is_finite() and abs(scaled) <= 10**12 and scaled == scaled.to_integral_value():
            return int(scaled)
    except InvalidOperation:
        pass
    raise ExpenseError("expense_invalid_rows")


def _date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = _text(value)
    for pattern in ("%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            continue
    raise ExpenseError("expense_invalid_rows")


def _card(value):
    text = _text(value)
    if not re.fullmatch(r"[0-9]{4}", text):
        raise ExpenseError("expense_invalid_rows")
    return text


def _kind(value, notes):
    if "תשלו" in value:
        return "installment"
    if re.search(r"הוראת\s+קבע", value) or notes == "הוראת קבע":
        return "recurring"
    if "דחוי" in value:
        return "deferred"
    return "regular" if value == "רגילה" else "other"


def _transaction(purchase, merchant, category, kind, notes, amount, currency, original, original_currency, billed, card, issuer):
    merchant, category, kind, notes = map(_text, (merchant, category, kind, notes))
    if not merchant or len(merchant) > 256 or len(category) > 128:
        raise ExpenseError("expense_invalid_rows")
    row = {
        "purchase_date": _date(purchase).isoformat(), "billing_date": billed.isoformat(),
        "merchant": merchant, "source_category": category,
        "category": CATEGORIES.get(category, "other" if category else "uncategorized"),
        "kind": _kind(kind, notes), "currency": currency, "amount_minor": _minor(amount, currency),
        "original_currency": original_currency,
        "original_amount_minor": _minor(original, original_currency) if original_currency else None,
        "card": card, "issuer": issuer,
    }
    if row["kind"] == "installment":
        schedule = re.search(r"(?:תשלום\s*)?(\d{1,3})\s*(?:מתוך|מ[-־])\s*(\d{1,3})", notes)
        if schedule and 1 <= int(schedule[1]) <= int(schedule[2]) <= 120:
            row["installment_number"] = int(schedule[1])
            row["installment_total"] = int(schedule[2])
    return row


def _sheet_rows(sheet, number_formats):
    if (sheet.max_row or 0) > MAX_ROWS or (sheet.max_column or 0) > MAX_COLUMNS:
        raise ExpenseError("expense_file_too_large", 413)
    # Read one extra row to catch workbooks whose recorded dimensions are absent or stale.
    for index, cells in enumerate(sheet.iter_rows(max_row=MAX_ROWS + 1, max_col=MAX_COLUMNS), 1):
        row = tuple(cell.value for cell in cells)
        if not any(value is not None for value in row):
            continue
        if index > MAX_ROWS:
            raise ExpenseError("expense_file_too_large", 413)
        number_formats[index] = (cells[2].number_format, cells[3].number_format)
        yield index, row


def _totals(rows, fields):
    totals = defaultdict(int)
    for row in rows:
        totals[tuple(row[field] for field in fields)] += row["amount_minor"]
    return totals


def _reconcile(transactions, expected):
    actual = _totals(transactions, ("currency",))
    expected = {(currency,): amount for currency, amount in expected.items()}
    if not actual.keys() <= expected.keys() or any(actual.get(key, 0) != total for key, total in expected.items()):
        raise ExpenseError("expense_total_mismatch")


def _max_report(sheets):
    transactions = []
    for rows in sheets.values():
        banner = dict(rows[:3])
        month_match = re.fullmatch(r"(0[1-9]|1[0-2])/([0-9]{4})", _text(banner.get(3, (None,))[0]))
        if not month_match:
            raise ExpenseError("expense_invalid_rows")
        month = f"{month_match[2]}-{month_match[1]}"
        card = _card(_text(banner.get(2, (None,))[0]).split("-", 1)[0])
        current = []
        expected = {}
        footer = False
        for index, row in rows:
            if index <= 4:
                continue
            first = _text(row[0])
            if first == "סך הכל" and not any(value is not None for value in row[1:]) and not footer:
                footer = True
                continue
            if footer:
                match = re.fullmatch(r"([+-]?[0-9][0-9,.]*)\s*(₪|\$|€|£|[A-Z]{3}|ש[\"״]ח)", first)
                if not match or any(value is not None for value in row[1:]):
                    raise ExpenseError("expense_invalid_rows")
                currency = _currency(match[2])
                if currency in expected:
                    raise ExpenseError("expense_invalid_rows")
                expected[currency] = _minor(match[1], currency)
                continue
            purchase, merchant, category, row_card, kind, charge, currency, original, original_currency, billing, notes = row[:11]
            billed = _date(billing)
            if _card(row_card) != card or billed.isoformat()[:7] != month:
                raise ExpenseError("expense_invalid_rows")
            current.append(_transaction(purchase, merchant, category, kind, notes, charge, _currency(currency),
                                        original, _currency(original_currency) if _text(original_currency) else None,
                                        billed, card, "max"))
        if current or expected:
            _reconcile(current, expected)
        transactions.extend(current)
    return transactions


def _cal_currency(number_format):
    number_format = re.sub(r"\[\$-[^\]]+\]", "", number_format or "")
    currency = re.search(r"\[\$([^\]-]+)(?:-[^\]]+)?\]", number_format)
    if currency:
        return _currency(currency[1])
    for symbol in ("₪", "$", "€", "£"):
        if symbol in number_format:
            return _currency(symbol)
    return "ILS"


def _cal_header(rows):
    return next((index for index, row in rows if index in (4, 5)
                 and tuple(map(_text, row[:len(CAL_HEADERS)])) == CAL_HEADERS), None)


def _cal_report(rows, number_formats, header):
    banner = dict(rows[:3])
    card_match = re.search(r"המסתיים ב[-־]\s*([0-9]{4})(?![0-9])", _text(banner.get(1, (None,))[0]))
    billing = re.fullmatch(r'עסקאות לחיוב ב[-־]\s*([0-9/]+):\s*([+-]?[0-9][0-9,.]*)\s*₪',
                           _text(banner.get(3, (None,))[0]))
    if not card_match or not billing:
        raise ExpenseError("expense_invalid_rows")
    card = card_match[1]
    date_billed = _date(billing[1])
    immediate_total = None
    if header == 5:
        summary = dict(rows).get(4, ())
        label = re.fullmatch(r'עסקאות בחיוב מיידי\s*([+-]?[0-9][0-9,.]*)\s*₪', _text(summary[0])) if summary else None
        if not label or any(value is not None for value in summary[1:]):
            raise ExpenseError("expense_invalid_rows")
        immediate_total = _minor(label[1], "ILS")
    scheduled, immediate = [], []
    for index, row in rows:
        if index <= header:
            continue
        if _text(row[0]).startswith("את המידע המלא על כל עסקה") and not any(value is not None for value in row[1:]):
            continue
        if any(value is not None for value in row[7:]):
            raise ExpenseError("expense_invalid_rows")
        purchase, merchant, original, charge, kind, category, notes = row[:7]
        original_format, charge_format = number_formats[index]
        if _cal_currency(charge_format) != "ILS":
            raise ExpenseError("expense_unsupported_currency")
        is_immediate = immediate_total is not None and "מיידי" in _text(notes)
        billed = _date(purchase) if is_immediate else date_billed
        if billed.isoformat()[:7] != date_billed.isoformat()[:7]:
            raise ExpenseError("expense_invalid_rows")
        transaction = _transaction(purchase, merchant, category, kind, notes, charge, "ILS",
                                   original, _cal_currency(original_format), billed, card, "cal")
        (immediate if is_immediate else scheduled).append(transaction)
    _reconcile(scheduled, {"ILS": _minor(billing[2], "ILS")})
    if immediate_total is not None:
        _reconcile(immediate, {"ILS": immediate_total})
    return scheduled + immediate


def _parse_xlsx(payload):
    try:
        with ZipFile(BytesIO(payload)) as archive:
            members = archive.infolist()
            if len(members) > 256 or sum(item.file_size for item in members) > MAX_UNPACKED_BYTES:
                raise ExpenseError("expense_file_too_large", 413)
            if any(item.flag_bits & 1 or item.filename.lower().endswith("vbaproject.bin") for item in members):
                raise ExpenseError("expense_invalid_workbook")
        # Refuse formula inputs by reading formula text rather than cached numbers.
        workbook = load_workbook(BytesIO(payload), read_only=True, data_only=False, keep_links=False)
        try:
            if not 1 <= len(workbook.worksheets) <= MAX_SHEETS:
                raise ExpenseError("expense_unsupported_format")
            sheets = {}
            number_formats = {}
            for sheet in workbook.worksheets:
                number_formats[sheet.title] = {}
                sheets[sheet.title] = list(_sheet_rows(sheet, number_formats[sheet.title]))
        finally:
            workbook.close()
    except ExpenseError:
        raise
    except (BadZipFile, InvalidFileException, ParseError, DefusedXmlException, CompressionError,
            ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, OverflowError,
            NotImplementedError):
        raise ExpenseError("expense_invalid_workbook") from None

    signatures = {name: tuple(map(_text, dict(rows[:4]).get(4, ()))) for name, rows in sheets.items()}
    if (set(sheets).issubset(MAX_SHEETS_BY_NAME)
            and all(header[:len(MAX_HEADERS)] == MAX_HEADERS for header in signatures.values())):
        return _max_report(sheets)
    if len(sheets) == 1:
        from .credit_card_yahav import parse_yahav_xlsx, yahav_xlsx_header

        name, rows = next(iter(sheets.items()))
        if header := _cal_header(rows):
            return _cal_report(rows, number_formats[name], header)
        indexed_rows = dict(rows)
        if header := yahav_xlsx_header(indexed_rows):
            return parse_yahav_xlsx(indexed_rows, header)
    raise ExpenseError("expense_unsupported_format")


def parse_statement(payload):
    if len(payload) > MAX_FILE_BYTES:
        raise ExpenseError("expense_file_too_large", 413)
    if payload.startswith(OLE_WORKBOOK_MAGIC):
        from .credit_card_yahav import parse_yahav

        transactions = parse_yahav(payload)
    else:
        transactions = _parse_xlsx(payload)
    identity = {(row["issuer"], row["card"], row["billing_date"][:7]) for row in transactions}
    if len(identity) != 1:
        raise ExpenseError("expense_invalid_rows")
    issuer, card, month = identity.pop()
    encoded = _encode_statement(transactions)
    return issuer, card, month, encoded, sha256(encoded.encode()).hexdigest(), len(transactions)


def _encode_statement(transactions):
    # Sorting makes a reordered export idempotent while retaining every occurrence.
    rows = sorted(transactions, key=lambda row: json.dumps(row, sort_keys=True))
    return json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _yahav_update(conn, key, saved, encoded):
    from .credit_card_yahav import combine_exports, correct_combined_export, export_source

    current = saved["transactions"]
    sources = revisions.load_sources(conn, key, saved["revision"])
    if not sources:
        sources = {export_source(current): current}
    source = export_source(encoded)
    if sources.get(source) == encoded:
        return current, {}, True
    active = json.loads(current)
    incoming = json.loads(encoded)
    if source not in sources:
        combined = combine_exports(active, incoming)
        if combined is not None:
            return _encode_statement(combined), {**sources, source: encoded}, True
    elif len(sources) > 1:
        combined = correct_combined_export(json.loads(sources[source]), active, incoming)
        if combined is not None:
            return _encode_statement(combined), {**sources, source: encoded}, False
    return encoded, {source: encoded}, False


def initialize_schema(conn):
    from .credit_card_review import initialize_review_schema
    from .credit_card_registry import initialize_registry_schema

    conn.execute("""
        create table if not exists credit_card_reports (
            user_id text not null references app_users(id) on delete cascade,
            issuer text not null,
            card text not null,
            billing_month text not null,
            revision text not null,
            transactions text not null,
            primary key (user_id, issuer, card, billing_month)
        )
    """)
    revisions.initialize_schema(conn)
    initialize_review_schema(conn)
    initialize_registry_schema(conn)


def _save(connect, user_id, payload, replace, expected_revision, skip_seen=False):
    issuer, card, month, encoded, revision, count = parse_statement(payload)
    key = (user_id, issuer, card, month)
    result = {"issuer": issuer, "card": card, "month": month, "transaction_count": count}
    with connect() as conn:
        conn.execute("begin immediate")
        saved = conn.execute("""
            select revision, transactions from credit_card_reports
            where user_id = ? and issuer = ? and card = ? and billing_month = ?
        """, key).fetchone()
        if saved and skip_seen and not replace and revisions.seen_statement(conn, key, encoded):
            return {"status": "unchanged", **result}
        sources = {}
        auto_combine = False
        if saved and issuer == "yahav":
            encoded, sources, auto_combine = _yahav_update(conn, key, saved, encoded)
            result["transaction_count"] = len(json.loads(encoded))
        if saved and saved["transactions"] == encoded:
            if sources:
                revisions.save_sources(conn, key, saved["revision"], sources)
            return {"status": "unchanged", **result}
        if saved and revisions.is_schedule_enrichment(saved["transactions"], encoded):
            revision = revisions.archive_enrichment(conn, key, saved, encoded)
            conn.execute("""
                update credit_card_reports set revision = ?, transactions = ?
                where user_id = ? and issuer = ? and card = ? and billing_month = ?
            """, (revision, encoded, *key))
            if sources:
                revisions.save_sources(conn, key, revision, sources)
            return {"status": "enriched", **result}
        if saved and (replace and expected_revision != saved["revision"]
                      or not replace and not auto_combine):
            merchant_key = str.casefold
            if issuer == "yahav":
                from .credit_card_yahav import merchant_alias_key

                merchant_key = merchant_alias_key
            raise ExpenseError("expense_report_conflict", 409, {
                **result, "revision": saved["revision"],
                **revisions.preview(saved["transactions"], encoded, merchant_key),
            })
        if saved:
            revision = revisions.archive_replacement(conn, key, saved, encoded)
        conn.execute("""
            insert into credit_card_reports (user_id, issuer, card, billing_month, revision, transactions)
            values (?, ?, ?, ?, ?, ?)
            on conflict (user_id, issuer, card, billing_month) do update set
              revision = excluded.revision, transactions = excluded.transactions
        """, (*key, revision, encoded))
        if sources:
            revisions.save_sources(conn, key, revision, sources)
        status = ("combined" if auto_combine else "replaced") if saved else "imported"
        return {"status": status, **result}


def _metric_rows(current, previous, fields, comparable):
    totals = _totals(current, fields)
    baseline = _totals(previous, fields)
    keys = set(totals)
    if comparable:
        keys.update(baseline)
    return [
        {
            **dict(zip(fields, key)),
            "amount_minor": totals.get(key, 0),
            "previous_minor": baseline.get(key, 0) if comparable else None,
            "change_minor": totals.get(key, 0) - baseline.get(key, 0) if comparable else None,
        }
        for key in sorted(keys)
    ]


def _previous_month(month):
    first_day = date.fromisoformat(f"{month}-01")
    return (first_day - timedelta(days=1)).isoformat()[:7] if first_day.year > 1 or first_day.month > 1 else None


def _merchant_groups(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["issuer"], row["card"], row["currency"], row["merchant"].casefold())].append(row)
    return groups


def _recurring(current, previous, earlier):
    first, second = _merchant_groups(previous), _merchant_groups(earlier)
    entries = []
    for key, rows in _merchant_groups(current).items():
        declared = [row for row in rows if row["kind"] == "recurring" and row["amount_minor"] > 0]
        if declared:
            entries.extend({**row, "kind": "declared"} for row in declared)
            continue
        if len(rows) != 1 or len(first[key]) != 1:
            continue
        row, past = rows[0], first[key][0]
        if row["category"] in {"groceries", "dining", "transfers"} or not _monthly_pair(row, past):
            continue
        if row["amount_minor"] == past["amount_minor"]:
            entries.append({**row, "kind": "fixed"})
        elif len(second[key]) == 1 and _monthly_pair(past, second[key][0]):
            entries.append({**row, "kind": "recurring"})
    return sorted(entries, key=lambda row: (row["currency"], -row["amount_minor"], row["merchant"]))


def _monthly_pair(current, prior):
    if any(row["kind"] != "regular" or row["amount_minor"] <= 0 for row in (current, prior)):
        return False
    gap = (date.fromisoformat(current["purchase_date"]) - date.fromisoformat(prior["purchase_date"])).days
    return 24 <= gap <= 38


def expense_router(connect):
    from .credit_card_review import load_view, save_review
    from .credit_card_search import add_search_route
    from .credit_card_registry import add_registry_routes

    router = APIRouter(prefix="/api/credit-card-expenses")

    @router.get("")
    def view(request: Request, month: str = "", basis: str = "billing", range: int = 6):
        try:
            return load_view(connect, request.state.auth_user["id"], month, basis, range)
        except ExpenseError as exc:
            raise HTTPException(exc.status, detail=exc.detail) from None

    @router.post("/review")
    def review(request: Request, payload: dict):
        try:
            return save_review(connect, request.state.auth_user["id"], payload)
        except ExpenseError as exc:
            raise HTTPException(exc.status, detail=exc.detail) from None

    @router.post("/import")
    async def import_file(request: Request, replace: bool = False, revision: str = "", skip_seen: bool = False):
        try:
            if request.headers.get("content-type", "").split(";", 1)[0] != "application/octet-stream":
                raise ExpenseError("expense_invalid_workbook")
            payload = bytearray()
            async for chunk in request.stream():
                if len(payload) + len(chunk) > MAX_FILE_BYTES:
                    raise ExpenseError("expense_file_too_large", 413)
                payload.extend(chunk)
            return await run_in_threadpool(_save, connect, request.state.auth_user["id"],
                                           bytes(payload), replace, revision, skip_seen)
        except ExpenseError as exc:
            raise HTTPException(exc.status, detail=exc.detail) from None

    add_search_route(router, connect)
    add_registry_routes(router, connect)
    revisions.add_routes(router, connect)
    return router
