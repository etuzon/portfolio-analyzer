"""Statement correction previews and undo through the signed-in API."""
from datetime import date
from io import BytesIO
import json

from fastapi.testclient import TestClient
from openpyxl import Workbook

from app.auth import AuthStore
from app.credit_card_revisions import is_schedule_enrichment, preview
from app.local_portfolio import LocalPortfolioStore


ROOT = "/api/credit-card-expenses"
RESTORE = f"{ROOT}/reports/cal/0123/2026-02/restore"


def _statement(amount, schedule=None):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["פירוט עסקאות לכרטיס ויזה עסקי המסתיים ב-0123"])
    sheet.append([])
    sheet.append([f"עסקאות לחיוב ב-02/02/2026: {amount:.2f} ₪"])
    sheet.append(["תאריך עסקה", "שם בית עסק", "סכום עסקה", "סכום חיוב", "סוג עסקה", "ענף", "הערות"])
    sheet.append([date(2026, 1, 30), "Synthetic merchant", amount, amount, "תשלומים", "שונות", schedule])
    data = BytesIO()
    workbook.save(data)
    return data.getvalue()


def _sign_in(app, auth, username, role):
    password = "Synthetic-Revision-2026!"
    auth.create_user({
        "username": username, "email": f"{username}@example.test", "first_name": "Test",
        "last_name": "Revision", "role": role, "password": password,
    })
    client = TestClient(app, base_url="https://localhost:6443")
    login = client.post("/api/auth/login", json={"username": username, "password": password})
    assert login.status_code == 200
    changed = client.post("/api/auth/change-password", headers={"X-CSRF-Token": login.json()["csrf_token"]}, json={
        "current_password": password, "new_password": password + "2", "confirm_password": password + "2",
    })
    assert changed.status_code == 200
    client.headers.update({"X-CSRF-Token": changed.json()["csrf_token"]})
    return client


def test_statement_preview_counts_duplicate_occurrences_and_currency_totals():
    retained = {"merchant": "Duplicate", "purchase_date": "2026-01-30", "currency": "ILS", "amount_minor": 500}
    original = {"merchant": "Store", "purchase_date": "2026-01-30", "currency": "ILS", "amount_minor": 2000}
    charged = {**original, "amount_minor": 2200}
    old_refund = {"merchant": "Refund", "purchase_date": "2026-01-30", "currency": "USD", "amount_minor": -35}
    new_refund = {**old_refund, "merchant": "Other", "currency": "IQD", "amount_minor": -1500}
    savings = {**retained, "installment_total": 4}
    old = json.dumps([retained, retained, original, old_refund])
    new = json.dumps([savings, charged, new_refund])
    assert preview(old, new)["changes"] == {
        "added": 1, "removed": 2, "changed": 1, "totals": [
            {"currency": "ILS", "previous_minor": 3000, "amount_minor": 2700, "change_minor": -300},
            {"currency": "IQD", "previous_minor": 0, "amount_minor": -1500, "change_minor": -1500},
            {"currency": "USD", "previous_minor": -35, "amount_minor": 0, "change_minor": 35},
        ],
        "currency_digits": {"ILS": 2, "IQD": 3, "USD": 2},
    }


def test_schedule_enrichment_preserves_existing_schedules_and_transaction_multiplicity():
    row = {"merchant": "Store", "purchase_date": "2026-01-30", "currency": "ILS", "amount_minor": 2000}
    known = {**row, "installment_number": 1, "installment_total": 6}
    different = {**known, "installment_total": 8}
    old = json.dumps([known, row])
    both_scheduled = json.dumps([known, different])
    assert is_schedule_enrichment(old, both_scheduled)
    assert not is_schedule_enrichment(old, json.dumps([different, row]))
    assert not is_schedule_enrichment(old, json.dumps([different, different]))
    assert not is_schedule_enrichment(old, json.dumps([known, different, row]))
    assert not is_schedule_enrichment(old, json.dumps([known, {**different, "amount_minor": 2100}]))
    assert preview(old, both_scheduled)["changes"]["changed"] == 0
    assert preview(json.dumps([known]), json.dumps([different]))["changes"]["changed"] == 1


def test_statement_correction_preview_and_multiple_guarded_restores(tmp_path, monkeypatch):
    from app import main

    store = LocalPortfolioStore(tmp_path / "revision.sqlite3")
    auth = AuthStore(store.path)
    auth.initialize()
    monkeypatch.setattr(main, "local_store", store)
    monkeypatch.setattr(main, "auth_store", auth)
    owner = _sign_in(main.app, auth, "revision-owner", "Operator")
    other = _sign_in(main.app, auth, "revision-other", "Operator")
    viewer = _sign_in(main.app, auth, "revision-viewer", "Viewer")

    def upload(amount, replace=False, revision="", schedule=None):
        return owner.post(f"{ROOT}/import", params={"replace": str(replace).lower(), "revision": revision},
                          headers={"Content-Type": "application/octet-stream"}, content=_statement(amount, schedule))

    def state():
        data = owner.get(ROOT).json()
        return data["reports"][0], data["totals"][0]["amount_minor"]

    assert upload(100).json()["status"] == "imported"
    initial, amount = state()
    assert amount == 10000 and initial["can_restore"] is False
    preview_response = upload(80)
    assert preview_response.status_code == 409
    detail = preview_response.json()["detail"]
    assert detail["revision"] == initial["revision"]
    assert detail["changes"] == {
        "added": 0, "removed": 0, "changed": 1, "totals": [
            {"currency": "ILS", "previous_minor": 10000, "amount_minor": 8000, "change_minor": -2000},
        ],
        "currency_digits": {"ILS": 2},
    }
    assert state()[1] == 10000
    assert upload(80, True, initial["revision"]).json()["status"] == "replaced"
    intermediate, amount = state()
    assert amount == 8000 and intermediate["can_restore"] is True
    assert upload(80, schedule="תשלום 1 מתוך 6").json()["status"] == "enriched"
    enriched, amount = state()
    assert amount == 8000 and enriched["can_restore"] is True
    assert enriched["revision"] != intermediate["revision"]
    assert upload(80, schedule="תשלום 1 מתוך 8").json()["detail"]["changes"]["changed"] == 1
    intermediate = enriched
    assert upload(60, True, intermediate["revision"]).json()["status"] == "replaced"
    latest, amount = state()
    assert amount == 6000 and latest["can_restore"] is True
    assert upload(60).json()["status"] == "unchanged"

    assert other.post(RESTORE, json={"revision": latest["revision"]}).status_code == 404
    assert viewer.post(RESTORE, json={"revision": latest["revision"]}).status_code == 403
    assert owner.post(RESTORE, json={"revision": intermediate["revision"]}).status_code == 409
    assert state()[1] == 6000
    assert owner.post(RESTORE, json={"revision": latest["revision"]}).json()["status"] == "restored"
    restored, amount = state()
    assert amount == 8000 and restored["can_restore"] is True
    assert restored["revision"] not in {intermediate["revision"], latest["revision"]}
    assert owner.get(ROOT).json()["transactions"][0]["installment_total"] == 6
    assert owner.post(RESTORE, json={"revision": restored["revision"]}).json()["status"] == "restored"
    restored_initial, amount = state()
    assert amount == 10000 and restored_initial["can_restore"] is False
    assert restored_initial["revision"] != initial["revision"]
    assert owner.post(RESTORE, json={"revision": restored_initial["revision"]}).status_code == 404
    assert upload(100).json()["status"] == "unchanged"
    assert upload(80, True, initial["revision"]).status_code == 409
    assert state()[1] == 10000
