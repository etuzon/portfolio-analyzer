"""Cross-month lookup through the real import and owner-scoped search endpoints."""
from io import BytesIO

from openpyxl import load_workbook

from test_credit_card_review import ROOT, _client, _statement


def test_search_across_statement_months_by_signed_billed_amount_card_and_date_basis(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    def upload(body):
        response = client.post(ROOT + "/import", headers={"Content-Type": "application/octet-stream"}, content=body)
        assert response.status_code == 200, response.text

    def search(**fields):
        response = client.post(ROOT + "/search", json=fields)
        assert response.status_code == 200, response.text
        return response.json()

    card = "0123"
    cafe = ("Café 100%", 15, "שונות", {})
    upload(_statement(11, card, [cafe, cafe, ("שוק", 6, "שונות", {})]))
    upload(_statement(12, card, [
        ("CAFÉ 100%", -10, "שונות", {"purchase": "30-11-2026"}),
        ("Cafe 100", 0, "שונות", {}),
    ]))
    upload(_statement(12, "0321", [cafe]))
    all_rows = search()["transactions"]
    assert len(all_rows) == len({row["id"] for row in all_rows}) == 6
    first_page = search(page_size=2)
    second_page = search(page_size=2, page=1)
    last_page = search(page_size=2, page=100)
    assert last_page["page"] == 2
    assert first_page["transactions"] + second_page["transactions"] + last_page["transactions"] == all_rows

    assert search(merchant=" café 100% ")["total"] == 4
    assert search(merchant="שוק")["total"] == 1
    assert search(merchant="%")["total"] == 4
    rows = search(merchant="é", issuer="max", card=card, currency="ILS", minimum="15", maximum="15.00")["transactions"]
    assert len(rows) == 2 and all(row["amount_minor"] == 1500 for row in rows)
    assert search(issuer="cal", card=card)["total"] == 0
    assert search(currency="ILS", minimum="0", maximum="0")["total"] == 1
    bounds = {"currency": "ILS", "minimum": "-10.00", "maximum": "-10", "date_from": "2026-11-30", "date_to": "2026-11-30"}
    assert search(basis="billing", **bounds)["total"] == 0
    credit, = search(basis="purchase", **bounds)["transactions"]
    assert (credit["purchase_date"], credit["billing_date"], credit["amount_minor"]) == ("2026-11-30", "2026-12-02", -1000)
    monthly = client.get(ROOT, params={"month": "2026-12"}).json()["transactions"]
    assert credit["id"] in {row["id"] for row in monthly}

    # Expense currency differs from original currency. Search uses the billed KWD precision.
    workbook = load_workbook(BytesIO(_statement(10, card, [("Precision", 1.234, "שונות", {})])))
    sheet = workbook.active
    sheet["G5"] = "KWD"
    sheet["A7"] = "1.234KWD"
    sheet["H5"] = 10
    body = BytesIO()
    workbook.save(body)
    upload(body.getvalue())
    assert search(currency="KWD", minimum="1.234", maximum="1.234")["transactions"][0]["amount_minor"] == 1234
    assert search(currency="ILS", minimum="10", maximum="10")["total"] == 0

    for fields in [
        {"minimum": "0"}, {"currency": "ILS", "minimum": "1.001"}, {"currency": "JPY", "maximum": "1.0"},
        {"currency": "KWD", "maximum": "1,234"}, {"currency": "USD", "minimum": "1e2"},
        {"currency": "USD", "minimum": "5", "maximum": "-1"}, {"currency": "???"}, {"card": card},
        {"issuer": "max", "card": "123"}, {"basis": "whenever"}, {"date_from": "2026-02-30"},
        {"date_from": "2026-11-01", "date_to": "2026-10-01"}, {"page_size": 101}, {"page": -1},
        {"owner": "someone-else"},
    ]:
        assert client.post(ROOT + "/search", json=fields).status_code == 422, fields


def test_cancelling_cross_month_drilldown_rejects_late_results():
    import subprocess
    from pathlib import Path

    # Hold a response even after abort to exercise the consumer-side publication guard.
    script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs'), vm = require('node:vm');
global.document = {getElementById: () => null, querySelector: () => null};
for (const name of ['ui', 'review', 'search']) {
  vm.runInThisContext(fs.readFileSync('web/credit-card-expenses-' + name + '.js', 'utf8'));
}
renderCreditExpensesLoad = () => {};
renderCreditExpensesMonth = () => {};
renderCreditExpensesResults = () => {};
closeCreditExpenseEditor = () => {};
let resolveMonth;
global.api = () => new Promise(resolve => { resolveMonth = resolve; });
const recent = {month: '2026-12', transactions: []};
const older = {month: '2026-10', transactions: [{id:'older-row'}]};
(async () => {
  for (const leave of [() => closeCreditExpenseSearch(), () => setCreditExpenseSection('review')]) {
    const view = creditExpensesView = newCreditExpensesView();
    view.data = recent;
    view.section = 'transactions';
    const search = view.historySearch = {open: true};
    const open = openCreditExpenseSearchRow(search, {id:'older-row', billing_date:'2026-10-14'});
    assert.equal(view.loading, true);
    leave();
    resolveMonth(older);
    await open;
    assert.equal(view.data, recent);
    assert.equal(view.loading, false);
    assert.equal(view.transactionIds, null);
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    subprocess.run(["node", "-e", script], cwd=Path(__file__).resolve().parents[1], check=True)
