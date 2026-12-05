"""Exercise the Bank Yahav XLS layout with synthetic XLS cell data."""
from collections import Counter
from io import BytesIO
import json

from openpyxl import Workbook
import pytest
import xlrd
from xlrd.sheet import Cell
from xlrd.xldate import xldate_from_date_tuple

from app.auth import AuthStore
from app.credit_card_expenses import OLE_WORKBOOK_MAGIC, ExpenseError, _save, parse_statement
from app.credit_card_registry import _save_card, _save_company
from app.credit_card_review import load_view, save_review
from app.credit_card_revisions import _restore
from app.credit_card_yahav import parse_yahav
from app.local_portfolio import LocalPortfolioStore


class _Sheet:
    def __init__(self, rows):
        self.rows = rows
        self.nrows = len(rows)
        self.ncols = max(map(len, rows))

    def row(self, index):
        return [
            cell if isinstance(cell, Cell) else Cell(xlrd.XL_CELL_TEXT, cell)
            for cell in self.rows[index]
        ]


class _Book:
    datemode = 0

    def __init__(self, sheets):
        self.sheets = {name: _Sheet(rows) for name, rows in sheets.items()}
        self.nsheets = len(sheets)
        self.released = False

    def sheet_names(self):
        return list(self.sheets)

    def sheet_by_name(self, name):
        return self.sheets[name]

    def release_resources(self):
        self.released = True


def _excel_date(year, month, day):
    return Cell(xlrd.XL_CELL_DATE, xldate_from_date_tuple((year, month, day), 0))


def _book(ils_total=11.25, foreign_billing="17/12/2026", usd_total=10.2):
    return _Book({
        'חיוב בש"ח': [
            ['בנק יהב לעובדי המדינה בע"מ'],
            ["פירוט חיובים קודמים"],
            ["חשבון", "synthetic"],
            ["מועד הפקת הדוח", _excel_date(2027, 1, 1)],
            ["מס' כרטיס", 123, "תאריך חיוב ", _excel_date(2026, 12, 2)],
            ["מחזיק הכרטיס", "Private synthetic record"],
            ["שם מנפיק", "בנק יהב"],
            ['רכישה בש"ח'],
            ["תאריך", "תיאור פעולה", "מספר זיהוי עיסקה", "הצגת כרטיס", "סכום חיוב(₪)", "מידע נוסף"],
            [_excel_date(2026, 11, 30), "Synthetic merchant", "reference1", "כן", 15, "תשלום 2 מתוך 5"],
            ["29/11/2026", "Synthetic refund", "reference2", "לא", -3.75, "ביטול תשלום 123"],
            ['סה"כ(₪)', "", "", "", ils_total],
        ],
        "חיוב בדולר": [
            ["רכישה בדולר ארה״ב"],
            ["תאריך", "תאריך חיוב", "תיאור פעולה", "מספר זיהוי עיסקה", "הצגת כרטיס",
             "סכום חיוב", "מטבע מקור", "סכום ב (USD)"],
            ["30/11/2026", foreign_billing, "Synthetic foreign merchant", "reference3", "לא", 8.1, "GBP", usd_total],
            ['סה"כ (USD)', "", "", "", "", "", "", usd_total],
            ["לתשומת ליבך: המידע המוצג הינו לידיעה בלבד."],
        ],
        "חיוב ביורו": [
            ["רכישה באירו"],
            ["תאריך", "תאריך חיוב", "תיאור פעולה", "מספר זיהוי עיסקה ", "הצגת כרטיס",
             "סכום חיוב", "מטבע מקור", "סכום ב (EUR)"],
            ['סה"כ(EUR)', "", "", "", "", "", "", 0],
        ],
    })


def _supply(monkeypatch, book):
    def read(*, file_contents, on_demand, ragged_rows, logfile):
        assert file_contents.startswith(OLE_WORKBOOK_MAGIC) and on_demand and ragged_rows
        return book

    monkeypatch.setattr(xlrd, "open_workbook", read)


def test_yahav_xls_uses_statement_month_and_reconciles_each_billed_currency(monkeypatch):
    book = _book()
    _supply(monkeypatch, book)
    issuer, card, month, encoded, _, count = parse_statement(OLE_WORKBOOK_MAGIC)
    assert (issuer, card, month, count) == ("yahav", "0123", "2026-12", 3)
    assert book.released
    assert "Private synthetic record" not in encoded and "reference1" not in encoded
    rows = json.loads(encoded)
    assert Counter(row["purchase_date"][:7] for row in rows) == {"2026-11": 3}
    assert {row["category"] for row in rows} == {"uncategorized"}
    totals = Counter()
    for row in rows:
        totals[row["currency"]] += row["amount_minor"]
    assert totals == {"ILS": 1125, "USD": 1020}
    assert all(row.get("original_currency") is None and row.get("original_amount_minor") is None
               for row in rows if row["currency"] == "ILS")
    foreign = next(row for row in rows if row["currency"] == "USD")
    assert (foreign["original_currency"], foreign["original_amount_minor"], foreign["billing_date"]) == (
        "GBP", 810, "2026-12-17",
    )
    plan = next(row for row in rows if row["kind"] == "installment")
    assert (plan["installment_number"], plan["installment_total"]) == (2, 5)
    assert sum(row["kind"] == "installment" for row in rows) == 1


@pytest.mark.parametrize(("book", "code"), [
    (_book(ils_total=11.26), "expense_total_mismatch"),
    (_book(foreign_billing="01/01/2027"), "expense_invalid_rows"),
    (_Book({"unknown": [["text"]]}), "expense_unsupported_format"),
])
def test_yahav_xls_rejects_mismatched_totals_or_cycles(monkeypatch, book, code):
    _supply(monkeypatch, book)
    with pytest.raises(ExpenseError, match=code):
        parse_yahav(OLE_WORKBOOK_MAGIC)
    assert book.released


def test_yahav_xls_rejects_corrupt_native_workbook():
    with pytest.raises(ExpenseError, match="expense_invalid_workbook"):
        parse_statement(OLE_WORKBOOK_MAGIC + b"invalid synthetic compound document")


def _xlsx(charges=(15, -3.75), billing="לחיוב ב-02.12", total=11.25, month_title="דצמבר 2026",
          euro_total=None):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "פירוט עסקאות"
    sheet["A2"], sheet["C2"] = "פירוט עסקאות", month_title
    sheet["A5"], sheet["H6"] = "\u202bמסטרקארד\u202c - 0123", billing
    sheet["A6"] = "Private synthetic record"
    if euro_total is not None:
        sheet["H6"], sheet["H7"] = "€ 120.00", billing
    sheet[f"A{9 if euro_total is None else 10}"] = "עסקאות למועד חיוב"
    sheet.append(["תאריך רכישה", "שם בית עסק", "סכום עסקה", "מטבע עסקה", "סכום חיוב", "מטבע חיוב",
                  "מס' שובר", "פירוט נוסף"])
    sheet.append(["30.11.26", "Synthetic merchant online", charges[0], "₪", charges[0], "₪", "ref10", "תשלום 2 מתוך 5"])
    sheet.append(["29.11.26", "Synthetic refund", charges[1], "₪", charges[1], "₪", "ref20", ""])
    sheet.append(["28.11.26", "Synthetic discount", 25, "₪", 0, "₪", "ref30", "הנחה"])
    if euro_total is None:
        sheet.append([None, 'סה"כ לחיוב החודש בכרטיס בש"ח', None, None, total, "₪"])
    else:
        sheet.append(["28.11.26", "Synthetic euro bill", 125, "€", 120, "€", "ref40", ""])
        sheet.append([None, 'סה"כ לחיוב החודש בכרטיס'])
        sheet.append([None, 'בש"ח', None, None, total, "₪"])
        sheet.append([None, "ביורו", None, None, euro_total, "€"])
    sheet.append(["תנאים משפטיים\nקבוצת ישראכרט"])
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def test_yahav_xlsx_metadata_and_signed_billed_rows():
    issuer, card, month, encoded, _, count = parse_statement(_xlsx())
    assert (issuer, card, month, count) == ("yahav", "0123", "2026-12", 2)
    assert "Private synthetic record" not in encoded and "ref10" not in encoded
    rows = json.loads(encoded)
    assert sum(row["amount_minor"] for row in rows) == 1125
    assert {row["purchase_date"] for row in rows} == {"2026-11-29", "2026-11-30"}
    installment = next(row for row in rows if row["kind"] == "installment")
    assert installment["original_amount_minor"] == 1500 and installment["installment_number"] == 2
    with pytest.raises(ExpenseError, match="expense_invalid_rows"):
        parse_statement(_xlsx(billing="לחיוב ב-02.11"))
    with pytest.raises(ExpenseError, match="expense_total_mismatch"):
        parse_statement(_xlsx(total=15))


def test_yahav_xlsx_handles_shifted_header_and_separate_currency_totals():
    _, _, month, encoded, _, count = parse_statement(_xlsx(euro_total=120))
    totals = Counter()
    for row in json.loads(encoded):
        totals[row["currency"]] += row["amount_minor"]
    assert (month, count, totals) == ("2026-12", 3, {"ILS": 1125, "EUR": 12000})
    with pytest.raises(ExpenseError, match="expense_total_mismatch"):
        parse_statement(_xlsx(euro_total=121))


@pytest.mark.parametrize("first_xlsx", [False, True])
def test_yahav_format_switch_keeps_one_report_and_saved_reviews(tmp_path, monkeypatch, first_xlsx):
    legacy = _book().sheets['חיוב בש"ח'].rows
    _supply(monkeypatch, _Book({'חיוב בש"ח': legacy}))
    store = LocalPortfolioStore(tmp_path / "expenses.sqlite")
    auth = AuthStore(store.path)
    owner = auth.create_user({"username": "review-test", "email": "review@example.test", "first_name": "Test",
                              "last_name": "Reviewer", "role": "Operator", "password": "Synthetic-Test-123!"})["id"]
    member = store.save_family_member({"name": "Synthetic Cardholder", "birth_date": "1990-03-05"})
    with store._connect() as conn:
        # Both forms of the legacy assignment resolve to one issuer in the directory.
        if first_xlsx:
            conn.execute("insert into credit_card_companies values (?, ?, ?, ?)",
                         (owner, "legacy-manual", "בנק יהב", "בנק יהב"))
        company = "legacy-manual" if first_xlsx else "yahav"
        conn.execute("insert into registered_credit_cards values (?, ?, ?, ?, ?, ?)",
                     (owner, "legacy-card", company, member["id"], "yahav", "0123"))
        with pytest.raises(ExpenseError, match="expense_yahav_statement_source"):
            _save_company(conn, owner, {"name": "בנק יהב"})
        with pytest.raises(ExpenseError, match="expense_yahav_isracard_company"):
            _save_card(conn, owner, {"company_id": "max", "member_id": member["id"], "issuer": "yahav", "card": "0123"})
    first, second = (_xlsx(), OLE_WORKBOOK_MAGIC) if first_xlsx else (OLE_WORKBOOK_MAGIC, _xlsx())
    assert _save(store._connect, owner, first, False, "")["status"] == "imported"
    data = load_view(store._connect, owner, "", "billing", 6)
    saved_id = data["transactions"][0]["id"]
    save_review(store._connect, owner, {"action": "category", "id": saved_id, "category": "shopping"})
    assert _save(store._connect, owner, second, False, "")["status"] == "unchanged"
    data = load_view(store._connect, owner, "", "billing", 6)
    assert len(data["reports"]) == 1 and data["reports"][0]["transaction_count"] == 2
    assert data["reports"][0]["registered_card_id"] == "legacy-card"
    registry = data["card_registry"]
    assert [company["id"] for company in registry["companies"]] == ["max", "cal", "isracard"]
    assert len(registry["cards"]) == 1
    assert registry["cards"][0]["company_id"] == "isracard" and registry["cards"][0]["statement_count"] == 1
    assert data["totals"][0]["amount_minor"] == 1125
    assert data["transactions"][0]["id"] == saved_id and data["transactions"][0]["category"] == "shopping"

    # The same grand total does not make a changed set of billed rows a duplicate.
    with pytest.raises(ExpenseError) as conflict:
        _save(store._connect, owner, _xlsx(charges=(16, -4.75)), False, "")
    assert conflict.value.status == 409 and conflict.value.detail["changes"]["totals"][0]["change_minor"] == 0

    january = _xlsx(billing="לחיוב ב-02.01", month_title="ינואר 2027")
    assert _save(store._connect, owner, january, False, "")["month"] == "2027-01"
    data = load_view(store._connect, owner, "", "billing", 6)
    assert data["months"] == ["2027-01", "2026-12"] and data["comparable"]
    assert data["features"]["coverage"] == {"expected": 1, "present": 1, "complete": True}


def test_legacy_unlinked_aliases_keep_existing_records_and_reject_new_duplicates(tmp_path):
    store = LocalPortfolioStore(tmp_path / "expenses.sqlite")
    owner = AuthStore(store.path).create_user({
        "username": "legacy-cards", "email": "legacy@example.test", "first_name": "Test",
        "last_name": "User", "role": "Operator", "password": "Synthetic-Test-123!",
    })["id"]
    member = store.save_family_member({"name": "Synthetic Holder", "birth_date": "1990-01-01"})["id"]
    with store._connect() as conn:
        for company in ("yahav", "isracard"):
            conn.execute("insert into registered_credit_cards values (?, ?, ?, ?, ?, ?)",
                         (owner, company, company, member, None, "0042"))
        card = {"company_id": "isracard", "member_id": member, "card": "0042"}
        # A no-op from the editor succeeds even if two historical records resolve to Isracard.
        assert _save_card(conn, owner, {**card, "id": "yahav"}) == {"id": "yahav"}
        with pytest.raises(ExpenseError, match="expense_registered_card_exists"):
            _save_card(conn, owner, card)
    cards = load_view(store._connect, owner, "", "billing", 6)["card_registry"]["cards"]
    assert {card["id"]: card["company_id"] for card in cards} == {"yahav": "isracard", "isracard": "isracard"}


@pytest.mark.parametrize("first_xlsx", [False, True])
def test_yahav_complementary_exports_retry_correction_and_restore(tmp_path, monkeypatch, first_xlsx):
    _supply(monkeypatch, _book())
    store = LocalPortfolioStore(tmp_path / "expenses.sqlite")
    owner = AuthStore(store.path).create_user({
        "username": "complementary", "email": "complementary@example.test", "first_name": "Test",
        "last_name": "Reviewer", "role": "Operator", "password": "Synthetic-Test-123!",
    })["id"]

    def save(payload, revision="", folder=False):
        return _save(store._connect, owner, payload, bool(revision), revision, folder)

    def view():
        return load_view(store._connect, owner, "2026-12", "billing", 6)

    def totals():
        return {row["currency"]: row["amount_minor"] for row in view()["totals"]}

    card = _xlsx(euro_total=120)
    bank = OLE_WORKBOOK_MAGIC
    first, second = (card, bank) if first_xlsx else (bank, card)
    assert save(first)["status"] == "imported"
    saved_ids = {row["id"] for row in view()["transactions"]}
    assert save(second)["status"] == "combined"
    assert len(view()["reports"]) == 1
    assert {row["id"] for row in view()["transactions"]} >= saved_ids
    assert totals() == {"ILS": 1125, "USD": 1020, "EUR": 12000}
    assert save(first, folder=True)["status"] == save(second, folder=True)["status"] == "unchanged"
    refund_id = next(row["id"] for row in view()["transactions"] if row["amount_minor"] == -375)
    save_review(store._connect, owner, {"action": "category", "id": refund_id, "category": "groceries"})

    correction = _xlsx(charges=(16, -3.75), total=12.25, euro_total=120)
    with pytest.raises(ExpenseError, match="expense_report_conflict") as conflict:
        save(correction, folder=True)
    assert conflict.value.detail["changes"]["added"] == conflict.value.detail["changes"]["removed"] == 0
    assert conflict.value.detail["changes"]["changed"] == 1
    assert save(correction, conflict.value.detail["revision"])["status"] == "replaced"
    assert totals() == {"ILS": 1225, "USD": 1020, "EUR": 12000}
    assert save(card, folder=True)["status"] == "unchanged"
    assert totals()["ILS"] == 1225

    _supply(monkeypatch, _book(usd_total=11.2))
    with pytest.raises(ExpenseError, match="expense_report_conflict") as conflict:
        save(bank, folder=True)
    assert {row["currency"]: row["change_minor"] for row in conflict.value.detail["changes"]["totals"]} == {
        "EUR": 0, "ILS": 0, "USD": 100,
    }
    assert save(bank, conflict.value.detail["revision"])["status"] == "replaced"
    assert totals() == {"ILS": 1225, "USD": 1120, "EUR": 12000}
    refund = next(row for row in view()["transactions"] if row["id"] == refund_id)
    assert refund["category"] == "groceries"
    _restore(store._connect, (owner, "yahav", "0123", "2026-12"), view()["reports"][0]["revision"])
    assert totals() == {"ILS": 1225, "USD": 1020, "EUR": 12000}
    _restore(store._connect, (owner, "yahav", "0123", "2026-12"), view()["reports"][0]["revision"])
    assert totals() == {"ILS": 1125, "USD": 1020, "EUR": 12000}
    _supply(monkeypatch, _book())
    assert save(bank)["status"] == save(card)["status"] == "unchanged"
