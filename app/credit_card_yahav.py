"""Read the legacy Bank Yahav and modern Isracard exports for the same card."""
from collections import defaultdict, deque
from datetime import date
from io import StringIO
import json
import re
from struct import error as StructError
from unicodedata import normalize

import xlrd
from xlrd.compdoc import CompDocError

from .credit_card_expenses import (
    MAX_COLUMNS, MAX_FILE_BYTES, MAX_ROWS, ExpenseError,
    _card, _currency, _date, _minor, _reconcile, _text, _transaction,
)

ISSUER = "yahav"
ILS_SHEET = 'חיוב בש"ח'
FOREIGN_SHEETS = {"חיוב בדולר": "USD", "חיוב ביורו": "EUR"}
ILS_HEADERS = (
    "תאריך", "תיאור פעולה", "מספר זיהוי עיסקה", "הצגת כרטיס", "סכום חיוב(₪)", "מידע נוסף",
)
FOREIGN_HEADERS = (
    "תאריך", "תאריך חיוב", "תיאור פעולה", "מספר זיהוי עיסקה", "הצגת כרטיס",
    "סכום חיוב", "מטבע מקור",
)
XLSX_HEADERS = (
    "תאריך רכישה", "שם בית עסק", "סכום עסקה", "מטבע עסקה", "סכום חיוב", "מטבע חיוב",
    "מס' שובר", "פירוט נוסף",
)
HEBREW_MONTHS = (
    "ינואר", "פברואר", "מרץ", "אפריל", "מאי", "יוני", "יולי", "אוגוסט", "ספטמבר",
    "אוקטובר", "נובמבר", "דצמבר",
)
XLSX_FORMAT = "isracard_xlsx"
XLSX_TOTAL_LABEL = 'סה"כ לחיוב החודש בכרטיס'
XLSX_CURRENCY_LABELS = {'בש"ח': "ILS", "בדולר": "USD", "ביורו": "EUR"}


def _display_text(value):
    return re.sub(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", _text(value))


def _xlsx_billing_date(rows, header):
    heading = re.fullmatch(r"([^\d]+?)\s+([0-9]{4})", _display_text(rows[2][2]))
    billing_dates = [
        match for index, row in rows.items() if 5 < index < header
        if (match := re.fullmatch(r"לחיוב ב[-־]?\s*([0-9]{1,2})\.([0-9]{1,2})", _display_text(row[7])))
    ]
    if not heading or heading[1] not in HEBREW_MONTHS or len(billing_dates) != 1:
        raise ExpenseError("expense_invalid_rows")
    billing = billing_dates[0]
    month = int(billing[2])
    if month != HEBREW_MONTHS.index(heading[1]) + 1:
        raise ExpenseError("expense_invalid_rows")
    try:
        return date(int(heading[2]), month, int(billing[1]))
    except ValueError:
        raise ExpenseError("expense_invalid_rows") from None


def _xlsx_purchase(value, billed):
    dotted = re.fullmatch(r"([0-9]{1,2})\.([0-9]{1,2})\.([0-9]{2}|[0-9]{4})", _display_text(value))
    if not dotted:
        return _date(value)
    year = int(dotted[3])
    if len(dotted[3]) == 2:
        year += billed.year // 100 * 100
        if year > billed.year:
            year -= 100
    try:
        return date(year, int(dotted[2]), int(dotted[1]))
    except ValueError:
        raise ExpenseError("expense_invalid_rows") from None


def yahav_xlsx_header(rows):
    legal_footer = any(
        _text(row[0]).startswith("תנאים משפטיים") and "ישראכרט" in _text(row[0]) for row in rows.values()
    )
    if not legal_footer or not {2, 5} <= rows.keys() or _text(rows[2][0]) != "פירוט עסקאות":
        return None
    return next((index for index, row in rows.items()
                 if _text(rows.get(index - 1, (None,))[0]) == "עסקאות למועד חיוב"
                 and tuple(map(_text, row[:8])) == XLSX_HEADERS), None)


def parse_yahav_xlsx(rows, header):
    billed = _xlsx_billing_date(rows, header)
    card_match = re.search(r"[-־]\s*([0-9]{4})$", _display_text(rows[5][0]))
    if not card_match:
        raise ExpenseError("expense_invalid_rows")
    card = _card(card_match[1])
    transactions = []
    expected = {}
    currency_breakdown = False
    for index, row in rows.items():
        if index <= header:
            continue
        if _text(row[0]).startswith("תנאים משפטיים") and not any(_text(value) for value in row[1:]):
            continue
        label = _display_text(row[1])
        summary_row = not any(_text(value) for column, value in enumerate(row) if column not in (1, 4, 5))
        if summary_row and not expected and not currency_breakdown and label == XLSX_TOTAL_LABEL:
            if row[4] is None and row[5] is None:
                currency_breakdown = True
                continue
        if summary_row and (currency_breakdown or label.startswith(XLSX_TOTAL_LABEL)):
            currency_label = label if currency_breakdown else label.removeprefix(XLSX_TOTAL_LABEL).strip()
            currency = _currency(row[5])
            if XLSX_CURRENCY_LABELS.get(currency_label) != currency or currency in expected:
                raise ExpenseError("expense_invalid_rows")
            expected[currency] = _minor(row[4], currency)
            continue
        if expected or currency_breakdown or any(_text(value) for value in row[8:]):
            raise ExpenseError("expense_invalid_rows")
        purchased, merchant, original, original_currency, charge, currency, _reference, notes = row[:8]
        notes = _text(notes)
        kind = _kind_from_notes(notes)
        transaction = _transaction(
            _xlsx_purchase(purchased, billed), merchant, "", kind, notes, charge, _currency(currency),
            original, _currency(original_currency), billed, card, ISSUER,
        )
        # A fully discounted item is an informational line, with no posted charge.
        if transaction["amount_minor"] or "הנחה" not in notes:
            transaction["export_format"] = XLSX_FORMAT
            transactions.append(transaction)
    _reconcile(transactions, expected)
    return transactions


def _kind_from_notes(notes):
    if re.search(r"\bתשלומים\b|(?:תשלום\s*)?\d{1,3}\s*(?:מתוך|מ[-־])\s*\d{1,3}", notes):
        return "תשלומים"
    return "הוראת קבע" if "הוראת קבע" in notes else "רגילה"


def export_source(encoded):
    rows = json.loads(encoded)
    return XLSX_FORMAT if rows[0].get("export_format") == XLSX_FORMAT else "bank_xls"


def _merchant_key(name):
    return "".join(char for char in normalize("NFKC", name).casefold() if char.isalnum())


def merchant_alias_key(name):
    # A channel suffix appears in some descriptions for the same merchant.
    label = " ".join(normalize("NFKC", name).casefold().split())
    prefix, _, suffix = label.rpartition(" ")
    return _merchant_key(prefix if prefix and suffix in {"online", "אונליין"} else label)


def _same_merchant(left, right):
    first, second = _merchant_key(left["merchant"]), _merchant_key(right["merchant"])
    if first == second:
        return True
    return merchant_alias_key(left["merchant"]) == merchant_alias_key(right["merchant"])


def _match_exports(old_rows, new_rows):
    def group(rows):
        groups = defaultdict(list)
        for row in rows:
            # Legacy foreign sheets can carry the individual debit day;
            # the issuer export uses the cycle's statement day for every row.
            day = row["billing_date"] if row["currency"] == "ILS" else row["billing_date"][:7]
            groups[(row["purchase_date"], day, row["currency"], row["amount_minor"])].append(row)
        return groups

    old, new = group(old_rows), group(new_rows)
    matches = []
    for key in old.keys() & new.keys():
        left, right = old[key], new[key]
        if len(left) == len(right) == 1 and _same_merchant(left[0], right[0]):
            matches.append((left[0], right[0]))
            continue
        by_name = defaultdict(list)
        for row in reversed(right):
            by_name[_merchant_key(row["merchant"])].append(row)
        for row in left:
            peers = by_name[_merchant_key(row["merchant"])]
            if peers:
                matches.append((row, peers.pop()))
    left_ids = {id(row) for row, _ in matches}
    right_ids = {id(row) for _, row in matches}
    return (matches, [row for row in old_rows if id(row) not in left_ids],
            [row for row in new_rows if id(row) not in right_ids])


def combine_exports(saved, incoming):
    """Keep saved matching rows and add complementary charges from the other export."""
    _, unmatched_old, additions = _match_exports(saved, incoming)
    # A different amount for the same merchant/day or a different merchant
    # for the same amount/day may be a correction. Let the user review it.
    def possible_corrections(rows):
        return {(row["currency"], row["purchase_date"], value)
                for row in rows for value in (_merchant_key(row["merchant"]), row["amount_minor"])}

    if possible_corrections(unmatched_old) & possible_corrections(additions):
        return None
    return saved + additions


def correct_combined_export(prior_source, active_rows, incoming):
    """Keep the saved representation of shared charges the correction leaves intact."""
    matches, missing_from_active, supplement = _match_exports(prior_source, active_rows)
    # A correction from the other layout may already have changed the amount.
    # Only align a leftover charge if the merchant and purchase day identify it
    # on both sides. A repeated charge may have multiple plausible counterparts.
    def group_by_purchase(rows):
        groups = defaultdict(list)
        for row in rows:
            groups[(row["currency"], row["purchase_date"])].append(row)
        return groups

    old_by_purchase = group_by_purchase(missing_from_active)
    active_by_purchase = group_by_purchase(supplement)
    aligned_old, aligned_active = set(), set()
    for key in old_by_purchase.keys() & active_by_purchase.keys():
        old, active = old_by_purchase[key], active_by_purchase[key]
        if len(old) == len(active) == 1 and _same_merchant(old[0], active[0]):
            matches.append((old[0], active[0]))
            aligned_old.add(id(old[0]))
            aligned_active.add(id(active[0]))
    saved_unchanged = defaultdict(deque)
    for prior, active in matches:
        saved_unchanged[tuple(sorted(prior.items()))].append(active)
    for prior in missing_from_active:
        if id(prior) not in aligned_old:
            saved_unchanged[tuple(sorted(prior.items()))].append(None)
    corrected = []
    for row in incoming:
        originals = saved_unchanged[tuple(sorted(row.items()))]
        kept = originals.popleft() if originals else row
        if kept is not None:
            corrected.append(kept)
    return combine_exports(corrected, [row for row in supplement if id(row) not in aligned_active])


def _row(sheet, index, datemode):
    result = []
    for cell in sheet.row(index):
        if cell.ctype == xlrd.XL_CELL_ERROR:
            raise ExpenseError("expense_invalid_rows")
        value = cell.value
        if cell.ctype == xlrd.XL_CELL_DATE:
            try:
                value = xlrd.xldate_as_datetime(value, datemode).date()
            except (ValueError, OverflowError):
                raise ExpenseError("expense_invalid_rows") from None
        result.append(value)
    return result + [""] * (8 - len(result))


def _metadata(sheet, datemode):
    if sheet.nrows < 10:
        raise ExpenseError("expense_unsupported_format")
    title = _text(_row(sheet, 1, datemode)[0])
    issuer = _row(sheet, 6, datemode)
    if title != "פירוט חיובים קודמים" or tuple(map(_text, issuer[:2])) != ("שם מנפיק", "בנק יהב"):
        raise ExpenseError("expense_unsupported_format")
    row = _row(sheet, 4, datemode)
    if _text(row[0]) != "מס' כרטיס" or _text(row[2]) != "תאריך חיוב":
        raise ExpenseError("expense_invalid_rows")
    card = row[1]
    if isinstance(card, (int, float)) and 0 <= card <= 9999 and card == int(card):
        card = f"{int(card):04d}"
    return _card(card), _date(row[3])


def _transactions(sheet, datemode, first_row, billed_column, currency, card, statement_date):
    transactions = []
    expected = None
    total_label = f'סה"כ({"₪" if currency == "ILS" else currency})'
    for index in range(first_row, sheet.nrows):
        row = _row(sheet, index, datemode)
        if not any(_text(value) for value in row):
            continue
        first = _text(row[0])
        if first.replace(" ", "").replace("״", '"') == total_label and expected is None:
            if any(_text(value) for j, value in enumerate(row) if j not in (0, billed_column)):
                raise ExpenseError("expense_invalid_rows")
            expected = _minor(row[billed_column], currency)
            continue
        if expected is not None:
            if first.startswith("לתשומת ליבך:") and not any(_text(value) for value in row[1:]):
                continue
            raise ExpenseError("expense_invalid_rows")

        purchase, charge = row[0], row[billed_column]
        if currency == "ILS":
            merchant, original, original_currency = row[1], None, None
            billed, notes = statement_date, _text(row[5])
        else:
            billed, merchant = _date(row[1]), row[2]
            if (billed.year, billed.month) != (statement_date.year, statement_date.month):
                raise ExpenseError("expense_invalid_rows")
            original = row[5] if _text(row[5]) and _text(row[6]) else None
            original_currency = _currency(row[6]) if original is not None else None
            notes = ""
        if notes.casefold() == "null":
            notes = ""
        schedule = re.fullmatch(r"(?:תשלום\s*)?\d{1,3}\s*(?:מתוך|מ[-־])\s*\d{1,3}", notes)
        kind = "תשלומים" if schedule or re.search(r"\bתשלומים\b", notes) else "רגילה"
        transactions.append(_transaction(purchase, merchant, "", kind, notes, charge, currency,
                                         original, original_currency, billed, card, ISSUER))
    if expected is None:
        raise ExpenseError("expense_invalid_rows")
    _reconcile(transactions, {currency: expected})
    return transactions


def _parse_book(book):
    names = set(book.sheet_names())
    if book.nsheets != len(names) or ILS_SHEET not in names or names - {ILS_SHEET, *FOREIGN_SHEETS}:
        raise ExpenseError("expense_unsupported_format")
    sheets = {}
    for name in book.sheet_names():
        sheet = book.sheet_by_name(name)
        if sheet.nrows > MAX_ROWS or sheet.ncols > MAX_COLUMNS:
            raise ExpenseError("expense_file_too_large", 413)
        sheets[name] = sheet
    main = sheets[ILS_SHEET]
    datemode = book.datemode
    card, statement_date = _metadata(main, datemode)
    if tuple(map(_text, _row(main, 8, datemode)[:6])) != ILS_HEADERS:
        raise ExpenseError("expense_unsupported_format")
    rows = _transactions(main, datemode, 9, 4, "ILS", card, statement_date)
    for name, currency in FOREIGN_SHEETS.items():
        if name not in sheets:
            continue
        sheet = sheets[name]
        headers = FOREIGN_HEADERS + (f"סכום ב ({currency})",)
        if sheet.nrows < 3 or tuple(map(_text, _row(sheet, 1, datemode)[:8])) != headers:
            raise ExpenseError("expense_unsupported_format")
        rows.extend(_transactions(sheet, datemode, 2, 7, currency, card, statement_date))
    return rows


def parse_yahav(payload):
    if len(payload) > MAX_FILE_BYTES:
        raise ExpenseError("expense_file_too_large", 413)
    try:
        # Read stored cell results only. This does not execute workbook formulas,
        # macros, or external links. Reader diagnostics stay out of app logs.
        book = xlrd.open_workbook(file_contents=payload, on_demand=True, ragged_rows=True,
                                  logfile=StringIO())
        try:
            return _parse_book(book)
        finally:
            book.release_resources()
    except ExpenseError:
        raise
    except (xlrd.XLRDError, CompDocError, StructError, IndexError, KeyError, TypeError, ValueError,
            OSError, OverflowError, AssertionError):
        raise ExpenseError("expense_invalid_workbook") from None
