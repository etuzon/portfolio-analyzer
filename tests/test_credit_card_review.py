"""Review a synthetic, reconciled household card history through signed-in APIs."""
from decimal import Decimal
from io import BytesIO
from uuid import uuid4

from fastapi.testclient import TestClient
from openpyxl import Workbook

from app import main
from app.auth import AuthStore
from app.local_portfolio import LocalPortfolioStore

ROOT = "/api/credit-card-expenses"


def _statement(month, card, rows, *, year=2026):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "עסקאות במועד החיוב"
    sheet.append(["כל המשתמשים"])
    sheet.append([f"{card}-max"])
    sheet.append([f"{month:02d}/{year}"])
    sheet.append(["תאריך עסקה", "שם בית העסק", "קטגוריה", "4 ספרות אחרונות של כרטיס האשראי",
                  "סוג עסקה", "סכום חיוב", "מטבע חיוב", "סכום עסקה מקורי", "מטבע עסקה מקורי",
                  "תאריך חיוב", "הערות"])
    total = Decimal(0)
    for merchant, amount, category, options in rows:
        total += Decimal(str(amount))
        sheet.append([options.get("purchase", f"01-{month:02d}-{year}"), merchant, category, card,
                      options.get("kind", "רגילה"), amount, "₪", options.get("original", amount), "₪",
                      f"02-{month:02d}-{year}", options.get("notes")])
    sheet.append(["סך הכל"])
    sheet.append([f"{total:.2f}₪"])
    body = BytesIO()
    workbook.save(body)
    return body.getvalue()


def _client(tmp_path, monkeypatch, role="Operator"):
    store = LocalPortfolioStore(tmp_path / "local-portfolio.sqlite3")
    auth = AuthStore(store.path)
    auth.initialize()
    monkeypatch.setattr(main, "local_store", store)
    monkeypatch.setattr(main, "auth_store", auth)
    password = "Synthetic-Review-2026!"
    auth.create_user({"username": "monthly-review", "email": "review@example.test", "first_name": "Test",
                      "last_name": "Reviewer", "role": role, "password": password})
    client = TestClient(main.app, base_url="https://localhost:6443")
    login = client.post("/api/auth/login", json={"username": "monthly-review", "password": password})
    assert login.status_code == 200
    change = client.post("/api/auth/change-password", headers={"X-CSRF-Token": login.json()["csrf_token"]}, json={
        "current_password": password, "new_password": password + "2", "confirm_password": password + "2",
    })
    assert change.status_code == 200
    client.headers["X-CSRF-Token"] = change.json()["csrf_token"]
    return client


def test_full_backup_restores_registered_card_and_statement_history(tmp_path, monkeypatch):
    data_root = tmp_path / "data"
    config_path = tmp_path / "config.yaml"
    config_path.write_text("backup:\n  enabled: false\n")
    monkeypatch.setenv("DATA_DIR", str(data_root))
    monkeypatch.setenv("CONFIG_PATH", str(config_path))
    monkeypatch.setattr(main, "config", main.load_config())
    client = _client(data_root, monkeypatch, role="Admin")
    backups = "/api/local/backups"

    def post(path, **kwargs):
        response = client.post(path, **kwargs)
        assert response.status_code == 200, response.text
        return response.json()

    def view():
        response = client.get(ROOT, params={"month": "2026-01"})
        assert response.status_code == 200, response.text
        return response.json()

    def upload(amount, revision=None):
        return post(
            ROOT + "/import",
            params={"replace": "true", "revision": revision} if revision else {},
            headers={"Content-Type": "application/octet-stream"},
            content=_statement(1, "0042", [("Synthetic charge", amount, "תחבורה", {})]),
        )

    member = post("/api/local/family-members", json={
        "first_name": "Synthetic", "last_name": "Holder", "birth_date": "1990-03-05", "retire_age": 67,
    })
    company = post(ROOT + "/card-companies", json={"name": "Synthetic Cards"})
    card = post(ROOT + "/cards", json={
        "company_id": company["id"], "member_id": member["id"], "issuer": "max", "card": "0042",
    })
    upload(32)
    upload(34, view()["reports"][0]["revision"])
    saved = view()
    assert saved["reports"][0]["registered_card_id"] == card["id"]
    assert saved["reports"][0]["can_restore"] is True

    backup = post(backups)
    assert backup["contains"]["credit_cards"] and backup["contains"]["credit_card_expenses"]
    archive = client.get(f"{backups}/{backup['filename']}")
    assert archive.status_code == 200
    inspection = post(f"{backups}/inspect", content=archive.content)
    assert inspection["contains"]["credit_cards"] and inspection["contains"]["credit_card_expenses"]

    post(ROOT + "/card-companies", json={"id": company["id"], "name": "Changed Cards"})
    upload(55, saved["reports"][0]["revision"])
    assert view()["transactions"][0]["amount_minor"] == 5500
    restored = post(f"{backups}/restore", content=archive.content, headers={
        "X-Restore-Confirm": main.FULL_RESTORE_CONFIRMATION,
    })
    login = post("/api/auth/login", json={
        "username": "monthly-review", "password": "Synthetic-Review-2026!2",
    })
    client.headers["X-CSRF-Token"] = login["csrf_token"]
    assert client.get(f"{backups}/{restored['safety_backup']}").status_code == 200

    current = view()
    assert current["card_registry"] == saved["card_registry"]
    assert current["reports"] == saved["reports"]
    assert current["transactions"] == saved["transactions"]
    post(ROOT + "/reports/max/0042/2026-01/restore", json={"revision": current["reports"][0]["revision"]})
    assert view()["transactions"][0]["amount_minor"] == 3200


def test_card_registry_links_saved_and_future_statements_by_source_and_suffix(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    def upload(month, card):
        response = client.post(ROOT + "/import", headers={"Content-Type": "application/octet-stream"},
                               content=_statement(month, card, [("Synthetic charge", 32, "תחבורה", {})]))
        assert response.status_code == 200, response.text

    def view(month):
        return client.get(ROOT, params={"month": f"2026-{month:02d}"}).json()

    upload(1, "0042")
    upload(1, "0420")
    first = view(1)
    assert [item["card"] for item in first["card_registry"]["unlinked"]] == ["0042", "0420"]
    member = client.post("/api/local/family-members", json={
        "first_name": "Synthetic", "last_name": "Holder", "birth_date": "1990-03-05", "retire_age": 67,
    })
    assert member.status_code == 200
    company = client.post(ROOT + "/card-companies", json={"name": "Synthetic Cards"})
    assert company.status_code == 200
    card = {"company_id": company.json()["id"], "member_id": member.json()["id"], "issuer": "max", "card": "0042"}
    assert client.post(ROOT + "/cards", json={**card, "cvc": "999"}).status_code == 422
    assert client.post(ROOT + "/cards", json={**card, "card": "0000000000000042"}).status_code == 422
    saved = client.post(ROOT + "/cards", json=card)
    assert saved.status_code == 200
    card_id = saved.json()["id"]
    assert client.post(ROOT + "/cards", json=card).status_code == 409
    assert client.post(ROOT + "/cards", json={**card, "company_id": "cal", "issuer": "cal"}).status_code == 200
    assert {report["card"]: report["registered_card_id"] for report in view(1)["reports"]} == {
        "0042": card_id, "0420": None,
    }
    assert view(1)["totals"] == first["totals"]

    upload(2, "0042")
    second = view(2)
    assert second["reports"][0]["registered_card_id"] == card_id
    registered = next(row for row in second["card_registry"]["cards"] if row["id"] == card_id)
    assert (registered["card"], registered["cardholder"], registered["statement_count"]) == ("0042", "Synthetic Holder", 2)
    assert client.delete("/api/local/family-members/" + member.json()["id"]).status_code == 200
    after = next(row for row in view(2)["card_registry"]["cards"] if row["id"] == card_id)
    assert after["cardholder"] is None and after["statement_count"] == 2


def test_monthly_review_dual_basis_and_live_preferences(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    def upload(month, card, rows):
        response = client.post(ROOT + "/import", headers={"Content-Type": "application/octet-stream"},
                               content=_statement(month, card, rows))
        assert response.status_code == 200, response.text

    def action(name, **fields):
        response = client.post(ROOT + "/review", json={"action": name, **fields})
        assert response.status_code == 200, response.text
        return response.json()

    def view(**params):
        response = client.get(ROOT, params=params)
        assert response.status_code == 200, response.text
        return response.json()

    card = "0123"
    bill = ("Synthetic phone plan", 50, "שירותי תקשורת", {"notes": "הוראת קבע"})
    grocery = ("Synthetic grocery", 15, "שונות", {})
    trip = ("Synthetic travel", 100, "פנאי, בידור וספורט", {})
    upload(9, card, [bill, grocery])
    upload(10, card, [bill, grocery])
    upload(11, card, [bill, grocery, trip])
    upload(11, "0546", [("Synthetic second card", 500, "שונות", {})])
    duplicate = ("Synthetic duplicate", 10, None, {})
    upload(12, card, [
        (bill[0], 55, bill[2], bill[3]), (grocery[0], 120, grocery[2], {}),
        duplicate, duplicate, ("Synthetic travel", -25, None, {}),
        ("Synthetic installment", 99, "עיצוב הבית", {
            "kind": "תשלומים", "notes": "תשלום 27 מתוך 36", "original": 3564, "purchase": "24-09-2024",
        }),
    ])

    data = view(range=3)
    features = data["features"]
    assert features["coverage"] == {"expected": 2, "present": 1, "complete": False}
    assert data["totals"] == [{"currency": "ILS", "amount_minor": 26900, "previous_minor": None,
                               "change_minor": None, "purchases_minor": 29400, "credits_minor": -2500}]
    assert features["cohort"]["totals"][0]["change_minor"] == 10400
    assert [item["card"] for item in features["trend_cards"]] == [card]
    assert [item["month"] for item in features["trend"]] == ["2026-12", "2026-11", "2026-10"]
    card_totals = [
        {(row["issuer"], row["card"], row["currency"]): row["amount_minor"] for row in period["cards"]}
        for period in features["trend"]
    ]
    assert card_totals == [
        {("max", card, "ILS"): 26900},
        {("max", card, "ILS"): 16500, ("max", "0546", "ILS"): 50000},
        {("max", card, "ILS"): 6500},
    ]
    assert sum(item["change_minor"] for item in features["drivers"]) == 10400
    assert sum(item["credit_change_minor"] for item in features["drivers"]) == -2500
    assert all(item["merchant"] != "Synthetic second card" for item in features["drivers"])
    prior_rows = {row["id"]: row for row in view(month="2026-11")["transactions"]}
    prior_only = next(item for item in features["drivers"] if item["previous_ids"] and not item["current_ids"])
    assert prior_only["previous_transactions"] == [
        {field: prior_rows[identity][field] for field in ("id", "purchase_date", "issuer", "card", "amount_minor")}
        for identity in prior_only["previous_ids"]
    ]
    phone = next(item for item in features["subscriptions"] if item["merchant"] == bill[0])
    assert phone["status"] == "increased"
    assert phone["change_minor"] == 500
    assert features["installments"][0]["remaining_minor"] == 89100
    assert features["installments"][0]["next_date"] == "2027-01-02"
    assert features["installments"][0]["source"] == "statement"

    current = {row["merchant"]: row for row in data["transactions"]}
    grocery_id = current[grocery[0]]["id"]
    credit = current[trip[0]]
    purchase_id = credit["suggested_refund_of"]
    assert credit["suggested_refund"]["amount_minor"] == 10000
    assert {"unusual"} <= set(current[grocery[0]]["review_reasons"])
    assert (current[grocery[0]]["usual_amount_minor"], current[grocery[0]]["usual_sample_count"]) == (1500, 3)
    duplicates = [row for row in data["transactions"] if "duplicate" in row["review_reasons"]]
    assert len({row["duplicate_group"] for row in duplicates}) == 1
    duplicate_ids = [row["id"] for row in duplicates]
    assert len(set(duplicate_ids)) == 2

    action("card", issuer="max", card="0546", month="2026-12", expected=False)
    action("category", id=grocery_id, category="groceries")
    assert action("rule_preview", id=grocery_id, category="groceries", apply_history=True)["count"] == 3
    stale = client.post(ROOT + "/review", json={
        "action": "rule", "id": grocery_id, "category": "groceries",
        "apply_history": True, "expected_history_count": 2,
    })
    assert stale.status_code == 409 and stale.json()["detail"] == "expense_rule_preview_stale"
    assert not view()["features"]["rules"]
    action("rule", id=grocery_id, category="groceries", apply_history=True, expected_history_count=3)
    action("limit", category="groceries", currency="ILS", limit_minor=10000)
    action("subscription", issuer="max", card=card, merchant=bill[0], currency="ILS", decision="confirmed")
    action("installment", id=features["installments"][0]["id"], number=28, total=36)
    action("expect_refund", id=purchase_id, amount_minor=3000)
    action("refund", id=credit["id"], purchase_id=purchase_id)
    action("review", ids=duplicate_ids, reviewed=True)
    refreshed = view()
    assert refreshed["features"]["coverage"]["complete"]
    assert refreshed["features"]["limits"][0]["remaining_minor"] == -2000
    assert next(item for item in refreshed["features"]["subscriptions"] if item["merchant"] == bill[0])["decision"] == "confirmed"
    assert refreshed["features"]["installments"][0]["remaining_minor"] == 79200
    assert refreshed["features"]["expected_refunds"][0]["remaining_minor"] == 500
    duplicate_ids = set(duplicate_ids)
    assert all(item["id"] not in duplicate_ids for item in refreshed["features"]["review"])
    linked = next(row for row in refreshed["transactions"] if row["id"] == credit["id"])
    assert linked["net_cost_minor"] == 7500 and linked["category"] == "leisure"
    assert refreshed["totals"] == data["totals"]
    assert all(row["duplicate_group"] == duplicates[0]["duplicate_group"]
               for row in refreshed["transactions"] if row["id"] in duplicate_ids)

    purchase_view = view(month="2024-09", basis="purchase")
    assert purchase_view["transactions"][0]["billing_date"] == "2026-12-02"
    assert purchase_view["totals"][0]["purchases_minor"] == purchase_view["totals"][0]["amount_minor"] == 9900
    assert purchase_view["totals"][0]["credits_minor"] == 0
    assert not purchase_view["features"]["coverage"]["complete"]
    missing = view(month="2027-01")
    assert missing["features"]["coverage"] == {"expected": 1, "present": 0, "complete": False}
    assert missing["features"]["trend"][0]["available"] is False
    assert missing["features"]["trend"][0]["totals"] == []
    assert missing["totals"] == []


def test_standing_orders_contribute_to_monthly_expenses_in_their_own_currency(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    response = client.post(ROOT + "/import", headers={"Content-Type": "application/octet-stream"},
                           content=_statement(12, "0123", [("Synthetic card charge", 17, "שונות", {})]))
    assert response.status_code == 200

    def post(action, **fields):
        return client.post(ROOT + "/review", json={"action": action, **fields})

    def add(name, amount_minor, currency="ILS", due_day=None, **extra):
        payload = {"month": "2027-02", "name": name, "amount_minor": amount_minor, "category": "home",
                   "currency": currency, "due_day": due_day, **extra}
        response = post("bank_bill", **payload)
        assert response.status_code == 200, response.text
        return response.json()["id"]

    def load(month, basis="billing"):
        return client.get(ROOT, params={"month": month, "basis": basis}).json()

    request_id = str(uuid4())
    rent = add("Synthetic direct rent", 100000, due_day=31, request_id=request_id)
    assert add("Synthetic direct rent", 100000, due_day=31, request_id=request_id) == rent
    add("Synthetic direct insurance", 5000)
    add("Synthetic USD debit", 2500, "USD")
    baseline = load("2027-02")
    data = baseline["features"]
    assert data["bank_bill_totals"] == [{"currency": "ILS", "amount_minor": 105000},
                                        {"currency": "USD", "amount_minor": 2500}]
    rent_row = next(row for row in data["bank_bills"] if row["id"] == rent)
    assert rent_row["due_date"] == "2027-02-28" and rent_row["start_month"] == "2027-02"
    assert all(row["due_date"] is None for row in data["bank_bills"] if row["id"] != rent)
    assert baseline["totals"] == [] and baseline["transactions"] == []
    assert baseline["months"] == ["2026-12"] and "2027-02" in data["bank_bill_months"]
    assert data["monthly_expense_totals"] == [
        {"currency": "ILS", "bank_bill_minor": 105000, "card_minor": None, "amount_minor": 105000},
        {"currency": "USD", "bank_bill_minor": 2500, "card_minor": None, "amount_minor": 2500},
    ]
    assert load("2027-02", "purchase")["features"]["monthly_expense_totals"] == data["monthly_expense_totals"]
    assert load("2026-12")["totals"][0]["amount_minor"] == 1700
    assert not load("2026-12")["features"]["bank_bills"]
    assert load("2026-12")["features"]["monthly_expense_totals"] == [
        {"currency": "ILS", "bank_bill_minor": None, "card_minor": 1700, "amount_minor": 1700},
    ]

    response = client.post(ROOT + "/import", headers={"Content-Type": "application/octet-stream"},
                           content=_statement(3, "0123", [
                               ("Synthetic card purchase", 200, "שונות", {"purchase": "28-02-2027"}),
                               ("Synthetic card credit", -30, "שונות", {}),
                           ], year=2027))
    assert response.status_code == 200, response.text

    assert add("Synthetic direct rent", 120000, month="2027-04", id=rent) == rent
    assert add("Synthetic direct rent", 110000, month="2027-03", id=rent) == rent
    for month, local_total in (("2027-02", 105000), ("2027-03", 115000), ("2027-04", 125000)):
        assert load(month)["features"]["bank_bill_totals"][0]["amount_minor"] == local_total
    march = load("2027-03")
    assert march["totals"][0]["amount_minor"] == 17000
    assert march["features"]["monthly_expense_totals"] == [
        {"currency": "ILS", "bank_bill_minor": 115000, "card_minor": 17000, "amount_minor": 132000},
        {"currency": "USD", "bank_bill_minor": 2500, "card_minor": None, "amount_minor": 2500},
    ]
    february_by_purchase = load("2027-02", "purchase")["features"]["monthly_expense_totals"]
    assert february_by_purchase[0] == {
        "currency": "ILS", "bank_bill_minor": 105000, "card_minor": 20000, "amount_minor": 125000,
    }

    assert post("end_bank_bill", id=rent, month="2027-03").status_code == 200
    assert post("end_bank_bill", id=rent, month="2027-03").status_code == 200
    assert load("2027-02")["features"]["bank_bill_totals"][0]["amount_minor"] == 105000
    assert load("2027-04")["features"]["bank_bill_totals"][0]["amount_minor"] == 5000
    assert load("2027-03")["features"]["monthly_expense_totals"][0]["amount_minor"] == 22000
    assert add("Synthetic direct rent", 100000, due_day=31, request_id=request_id) == rent
    assert load("2027-04")["features"]["bank_bill_totals"][0]["amount_minor"] == 5000
    conflict = post("bank_bill", request_id=request_id, month="2027-02", name="Synthetic direct rent",
                    category="home", currency="ILS", amount_minor=100001, due_day=31)
    assert conflict.status_code == 409 and conflict.json()["detail"] == "expense_bank_bill_request_conflict"
    assert add("Synthetic direct rent", 100000, due_day=31, request_id=str(uuid4())) != rent
    invalid = {"month": "2027-02", "name": "Synthetic", "category": "home", "currency": "ILS", "amount_minor": 1}
    assert post("bank_bill", **invalid, due_day=32).status_code == 422
    assert post("bank_bill", **{**invalid, "amount_minor": -1}).status_code == 422
