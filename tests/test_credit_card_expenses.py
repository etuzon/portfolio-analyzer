"""Exercise private statement history with synthetic Max and Cal exports."""
from datetime import date, timedelta
from io import BytesIO
import json

from fastapi.testclient import TestClient
from openpyxl import Workbook
import pytest

from app import main
from app.auth import AuthStore
from app.credit_card_expenses import ExpenseError, parse_statement
from app.local_portfolio import LocalPortfolioStore

PATH = "/api/credit-card-expenses"


def _cal_statement(billed, charge, footer=None, card="0123", immediate_header=None):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append([f"פירוט עסקאות לכרטיס ויזה עסקי המסתיים ב-{card}"])
    sheet.append([])
    sheet.append([f"עסקאות לחיוב ב-{billed:%d/%m/%Y}: {(charge if footer is None else footer):.2f} ₪"])
    if immediate_header is not None:
        sheet.append([f"עסקאות בחיוב מיידי {immediate_header:.2f} ₪"])
    sheet.append(["תאריך\nעסקה", "שם בית עסק", "סכום\nעסקה", "סכום\nחיוב", "סוג\nעסקה", "ענף", "הערות"])
    sheet.append([billed - timedelta(days=2), "Synthetic supplier", 10, charge, "הוראת קבע", "מזון ומשקאות"])
    sheet.cell(sheet.max_row, 3).number_format = "[$€] #,##0.00"
    sheet.cell(sheet.max_row, 4).number_format = "[$₪] #,##0.00"
    if immediate_header is not None:
        sheet.append([billed + timedelta(days=24), "Synthetic immediate refund", -21.20, -21.20,
                      "זיכוי", None, "חיוב מיידי"])
    body = BytesIO()
    workbook.save(body)
    return body.getvalue()


def _max_statement(missing_original_currency=False):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'עסקאות חו"ל ומט"ח'
    sheet.append(["כל המשתמשים"])
    sheet.append(["0213-max"])
    sheet.append(["02/2026"])
    sheet.append(["תאריך עסקה", "שם בית העסק", "קטגוריה", "4 ספרות אחרונות של כרטיס האשראי",
                  "סוג עסקה", "סכום חיוב", "מטבע חיוב", "סכום עסקה מקורי", "מטבע עסקה מקורי",
                  "תאריך חיוב", "הערות"])
    purchase = ["25-12-2025", "Synthetic supplier", "העברת כספים", "0213", "רגילה",
                20, "₪", 5.125, "IQD", "02-02-2026", "הוראת קבע"]
    sheet.append(purchase)
    sheet.append(purchase)
    sheet.append(["30-01-2026", "Synthetic refund", "העברת כספים", "0213", "רגילה",
                  -5.30, "₪", -5.30, None if missing_original_currency else "₪", "02-02-2026"])
    sheet.append(["סך הכל"])
    sheet.append(["34.70₪"])
    body = BytesIO()
    workbook.save(body)
    return body.getvalue()


def test_max_keeps_a_reconciled_billed_row_without_original_currency():
    _, _, month, encoded, _, count = parse_statement(_max_statement(missing_original_currency=True))
    rows = json.loads(encoded)
    credit = next(row for row in rows if row["amount_minor"] < 0)
    assert (month, count, sum(row["amount_minor"] for row in rows)) == ("2026-02", 3, 3470)
    assert credit["currency"] == "ILS"
    assert credit["original_currency"] is None and credit["original_amount_minor"] is None


def test_cal_reconciles_immediate_and_scheduled_subtotals_by_their_dates():
    cycle = date(2026, 9, 2)
    _, _, month, encoded, _, count = parse_statement(_cal_statement(cycle, 80, immediate_header=-21.20))
    rows = json.loads(encoded)
    assert (month, count, sum(row["amount_minor"] for row in rows)) == ("2026-09", 2, 5880)
    assert {row["amount_minor"]: row["billing_date"] for row in rows} == {8000: "2026-09-02", -2120: "2026-09-26"}
    # Offsetting errors cannot pass just because the net statement total is the same.
    with pytest.raises(ExpenseError, match="expense_total_mismatch"):
        parse_statement(_cal_statement(cycle, 80, footer=81, immediate_header=-22.20))


def test_statement_history_corrections_and_permissions(tmp_path, monkeypatch):
    store = LocalPortfolioStore(tmp_path / "test.sqlite3")
    auth = AuthStore(store.path)
    auth.initialize()
    monkeypatch.setattr(main, "local_store", store)
    monkeypatch.setattr(main, "auth_store", auth)

    password = "Synthetic-Expenses-2026!"
    auth.create_user({"username": "expense-owner", "email": "owner@example.test", "first_name": "Test",
                      "last_name": "Owner", "role": "Operator", "password": password})
    auth.create_user({"username": "expense-viewer", "email": "viewer@example.test", "first_name": "Test",
                      "last_name": "Viewer", "role": "Viewer", "password": password})

    def sign_in(client, username):
        logged_in = client.post("/api/auth/login", json={"username": username, "password": password})
        assert logged_in.status_code == 200
        headers = {"X-CSRF-Token": logged_in.json()["csrf_token"]}
        changed = client.post("/api/auth/change-password", headers=headers, json={
            "current_password": password, "new_password": password + "2", "confirm_password": password + "2",
        })
        assert changed.status_code == 200
        return {"X-CSRF-Token": changed.json()["csrf_token"], "Content-Type": "application/octet-stream"}

    client = TestClient(main.app, base_url="https://localhost:6443")
    assert client.get(PATH).status_code == 401
    headers = sign_in(client, "expense-owner")
    viewer = TestClient(main.app, base_url="https://localhost:6443")
    viewer_headers = sign_in(viewer, "expense-viewer")
    portfolio_token = store.change_token()

    jan = _cal_statement(date(2026, 1, 2), 80)
    feb = _cal_statement(date(2026, 2, 2), 100)
    corrected = _cal_statement(date(2026, 2, 2), 90)
    assert viewer.post(PATH + "/import", headers=viewer_headers, content=feb).status_code == 403

    def upload(payload, **params):
        return client.post(PATH + "/import", params=params, headers=headers, content=payload)

    assert upload(feb).json()["status"] == "imported"
    assert client.get(PATH).json()["totals"][0]["change_minor"] is None
    assert upload(jan).json()["status"] == "imported"
    assert upload(feb).json()["status"] == "unchanged"
    assert client.get(PATH).json()["totals"][0]["change_minor"] == 2000
    assert upload(_cal_statement(date(2026, 2, 2), 100, footer=99)).json()["detail"] == "expense_total_mismatch"
    conflict = upload(corrected)
    assert conflict.status_code == 409
    assert upload(corrected, replace="true", revision="stale").status_code == 409
    assert upload(corrected, replace="true", revision=conflict.json()["detail"]["revision"]).json()["status"] == "replaced"

    monkeypatch.setattr(main, "local_store", LocalPortfolioStore(store.path))
    saved = client.get(PATH).json()
    assert saved["months"] == ["2026-02", "2026-01"]
    assert saved["categories"] == [{"category": "groceries", "currency": "ILS", "amount_minor": 9000,
                                    "previous_minor": 8000, "change_minor": 1000}]
    assert saved["transactions"][0]["original_currency"] == "EUR"
    assert saved["transactions"][0]["original_amount_minor"] == 1000
    assert saved["currency_digits"] == {"EUR": 2, "ILS": 2}
    assert saved["recurring"][0]["kind"] == "declared"
    assert client.get(PATH, params={"month": "2026-01"}).json()["totals"][0]["amount_minor"] == 8000
    assert viewer.get(PATH).json()["months"] == []

    assert upload(_max_statement()).json()["transaction_count"] == 3
    combined = client.get(PATH).json()
    assert combined["totals"][0]["amount_minor"] == 12470
    assert combined["totals"][0]["change_minor"] is None
    assert len(combined["transactions"]) == 4
    assert len(combined["recurring"]) == 3
    assert combined["currency_digits"]["IQD"] == 3
    assert [row["original_amount_minor"] for row in combined["transactions"] if row["original_currency"] == "IQD"] == [5125, 5125]
    search_path = PATH + "/search"
    assert TestClient(main.app).post(search_path, json={}).status_code == 401
    assert client.post(search_path, json={}).status_code == 403
    assert viewer.post(search_path, json={}, headers={"X-CSRF-Token": viewer_headers["X-CSRF-Token"]}).json()["total"] == 0
    owner_search = client.post(search_path, json={"merchant": "supplier"}, headers={"X-CSRF-Token": headers["X-CSRF-Token"]})
    assert owner_search.json()["total"] == 4
    assert client.get(search_path).status_code in {404, 405}
    assert main.local_store.change_token() == portfolio_token
