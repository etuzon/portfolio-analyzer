"""Current-only marks from real registered contracts; source ledgers stay intact."""
from copy import deepcopy
from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path
import subprocess
from fastapi import HTTPException

import pytest

from app.financial_risk import FinancialRiskInputs, normalize_current_derivative
from app.local_portfolio import LocalPortfolioStore


@pytest.fixture
def registered_contract(tmp_path):
    store = LocalPortfolioStore(tmp_path / "registered-derivative.sqlite")
    owner = store.save_account({"type": "Investment", "currency": "USD", "location": "USA", "initial_cash": 1000,
                               "persons": [{"name": "Synthetic owner", "birth_date": "01/01/1990"}]})
    return store, owner


def current_contract(kind="option", **extra):
    return {"kind": kind, "as_of": date.today().isoformat(), "notes": "Dated synthetic current contract evidence",
            "underlying_key": "UNDER|MANUAL|USD", "underlying_currency": "USD", "underlying_price": 100,
            "multiplier": 100 if kind == "option" else 10, "maturity_date": (date.today() + timedelta(days=365)).isoformat(),
            "option_type": "call", "strike": 100, "exercise_style": "european", "settlement": "cash",
            "implied_volatility": .2, "risk_free_rate": .03, "dividend_yield": 0,
            "premium_fully_paid": True, "quote_basis": "per_unit",
            "market_value_basis": "market_value" if kind == "option" else "unsettled_pnl", "futures_price": 100, **extra}


def create_registered(store, owner, kind="option", *, quote=5, quote_basis="per_unit", trade_date=None, **terms):
    security = store.save_manual_security({"symbol": "QAOPTION" if kind == "option" else "QAFUTURE", "name": "Synthetic " + kind,
        "stock_market": "MANUAL", "currency": "USD", "location": "USA", "instrument_type": kind.upper(),
        "option_type": "CALL", "underlying_symbol": "UNDER", "expiration_date": (date.today() + timedelta(days=365)).isoformat(),
        "strike_price": 100, "contract_multiplier": 100 if kind == "option" else 10})
    store.add_transaction({"account_db_id": owner["id"], "security_id": security["id"], "action": "ADD", "quantity": 1,
                           "price_input": quote, "trade_date": trade_date or date.today().isoformat()})
    store.save_price({"symbol": security["symbol"], "stock_market": "MANUAL", "price_input": quote,
                      "price_date": date.today().isoformat()})
    candidate = {**security, "security_key": security["symbol"] + "|MANUAL|USD", "issuer_identity_verified": False, "issuer_name": ""}
    service = FinancialRiskInputs(store=lambda: store, inventory=lambda: [candidate], cached_hub=lambda: object(), annual_rows=lambda *a, **k: [])
    state = service.read(candidate)
    data = current_contract(kind, quote_basis=quote_basis, **terms)
    service.update({"security_key": state["security_key"], "expected_identity": state["identity_token"],
                    "expected_revision": state["revision"], "data": {"contract": data}}, {"id": "fixture", "role": "Operator"})
    return service, security


@pytest.mark.parametrize("quote,basis,value", [(5, "per_unit", 500), (500, "per_contract", 500), (0, "per_unit", 0)])
def test_registered_option_current_mark_applies_quote_multiplier_once(registered_contract, quote, basis, value):
    store, owner = registered_contract
    service, _ = create_registered(store, owner, quote=quote, quote_basis=basis)
    raw = asdict(store.holdings()[0])
    ledger = deepcopy(store.list_transactions())
    source = deepcopy(raw)
    marked = service.enrich([raw])[0]
    assert marked["holding"]["market_value"] == value
    assert marked["holding"]["unrealized_profit"] is None
    assert marked["holding"]["cost_basis"] == raw["holding"]["cost_basis"]
    assert marked["holding"]["realized_profit"] == raw["holding"]["realized_profit"]
    assert marked["financial_risk"]["valuation"]["status"] == "ok"
    assert marked["financial_risk"]["valuation"]["observed_at"] == date.today().isoformat()
    assert marked["financial_risk"]["valuation"]["profit_status"] == "unavailable_recorded_cost_units"
    assert service.enrich([marked])[0]["holding"]["market_value"] == value
    assert store.list_transactions() == ledger and store.account_cash_balance(owner["id"])["cash"] == 1000
    assert raw == source


@pytest.mark.parametrize("changes,reason", [
    ({"quote_date": (date.today() - timedelta(days=8)).isoformat()}, "option_current_quote"),
    ({"quote_date": (date.today() + timedelta(days=1)).isoformat()}, "option_current_quote"),
    ({"quote": None}, "option_current_quote"), ({"quote": True}, "option_current_quote"),
    ({"quote_basis": ""}, "option_mark_convention"), ({"multiplier": None}, "option_mark_convention"),
    ({"multiplier": 0}, "option_mark_convention"),
    ({"conflict": True}, "option_quote_conflict"), ({"contract": None}, "derivative_contract_kind"),
])
def test_incomplete_option_current_evidence_is_unknown_not_zero(registered_contract, changes, reason):
    store, owner = registered_contract
    service, _ = create_registered(store, owner)
    item = service.enrich([asdict(store.holdings()[0])])[0]
    c = item["financial_risk"]["contract"]
    for row in item["price_ranges"].values():
        if "quote_date" in changes: row["current_date"] = changes["quote_date"]
        if "quote" in changes: row["current"] = changes["quote"]
    if changes.get("conflict"):
        item["price_ranges"]["1m"]["current"] = 6
    for key in ("quote_basis", "multiplier"):
        if key in changes: c[key] = changes[key]
    if "contract" in changes: item["financial_risk"]["contract"] = changes["contract"]
    normalize_current_derivative(item)
    assert item["holding"]["market_value"] is None
    assert item["financial_risk"]["valuation"]["status"] == "unavailable"
    assert item["financial_risk"]["valuation"]["reason"] == reason


@pytest.mark.parametrize("basis,amount,in_cash,expected", [
    ("unsettled_pnl", 0, None, 0), ("unsettled_pnl", -25, None, -25), ("market_value", 10, None, 10),
    ("posted_margin", 100, True, 0), ("posted_margin", 100, False, 100),
])
def test_registered_future_uses_account_bound_money_not_settlement_asset(registered_contract, basis, amount, in_cash, expected):
    store, owner = registered_contract
    extra = {"market_value_basis": basis, "margin_account_id": owner["id"]}
    if basis == "posted_margin": extra.update(margin_posted=amount, margin_in_cash=in_cash)
    else: extra["unsettled_pnl"] = amount
    service, _ = create_registered(store, owner, "future", quote=100, **extra)
    raw = asdict(store.holdings()[0])
    assert raw["holding"]["market_value"] == 100
    ledger = deepcopy(store.list_transactions())
    marked = service.enrich([raw])[0]
    assert marked["holding"]["market_value"] == expected
    assert marked["financial_risk"]["valuation"]["status"] == "ok"
    assert marked["holding"]["unrealized_profit"] is None
    assert store.list_transactions() == ledger
    assert store.account_cash_balance(owner["id"])["cash"] == 1000


@pytest.mark.parametrize("terms", [{}, {"margin_account_id": "other", "unsettled_pnl": 0},
    {"market_value_basis": "posted_margin", "margin_posted": 100},
    {"market_value_basis": "posted_margin", "margin_account_id": "other", "margin_posted": 100, "margin_in_cash": True}])
def test_held_future_never_fabricates_zero_pnl_or_cash_inclusion(registered_contract, terms):
    store, owner = registered_contract
    if terms.get("margin_account_id") == "other":
        other = store.save_account({"type": "Investment", "currency": "USD", "location": "USA", "initial_cash": 0,
            "persons": [{"name": "Other synthetic owner", "birth_date": "01/01/1990"}]})
        terms = {**terms, "margin_account_id": other["id"]}
    service, _ = create_registered(store, owner, "future", quote=100, **terms)
    marked = service.enrich([asdict(store.holdings()[0])])[0]
    assert marked["holding"]["market_value"] is None
    assert marked["financial_risk"]["valuation"]["status"] == "unavailable"


def test_current_option_quote_update_revalues_without_rewriting_cash(registered_contract):
    store, owner = registered_contract
    service, security = create_registered(store, owner)
    first = service.enrich([asdict(store.holdings()[0])])[0]
    store.save_price({"symbol": security["symbol"], "stock_market": "MANUAL", "price_input": 6,
                      "price_date": date.today().isoformat()})
    latest = service.enrich([asdict(store.holdings()[0])])[0]
    assert first["holding"]["market_value"] == 500 and latest["holding"]["market_value"] == 600
    assert store.account_cash_balance(owner["id"])["cash"] == 1000


def save_contract(service, terms, *, expected_revision=None):
    state = service.read(service.inventory()[0])
    return service.update({"security_key": state["security_key"], "expected_identity": state["identity_token"],
        "expected_revision": state["revision"] if expected_revision is None else expected_revision,
        "data": {"contract": terms}}, {"id": "fixture", "role": "Operator"})


def test_account_position_values_survive_other_account_save_restart_and_cas(registered_contract):
    store, account_a = registered_contract
    account_b = store.save_account({"type": "Investment", "currency": "USD", "location": "USA", "initial_cash": 2000,
                                   "persons": [{"name": "Second synthetic owner", "birth_date": "01/01/1990"}]})
    date_a = (date.today() - timedelta(days=2)).isoformat()
    service, security = create_registered(store, account_a, "future", quote=100, trade_date=date_a,
        margin_account_id=account_a["id"], unsettled_pnl=0, margin_posted=100, margin_in_cash=False,
        as_of=date_a, notes="Account A's dated settlement evidence")
    store.add_transaction({"account_db_id": account_b["id"], "security_id": security["id"], "action": "ADD",
                           "quantity": 1, "price_input": 100, "trade_date": date.today().isoformat()})
    first_revision = service.read(service.inventory()[0])["revision"]
    result = save_contract(service, current_contract("future", margin_account_id=account_b["id"], unsettled_pnl=-20,
        margin_posted=200, margin_in_cash=False, notes="Account B's distinct current evidence"))
    assert set(result["position_values"]) == {account_a["id"], account_b["id"]}
    assert result["position_values"][account_a["id"]]["as_of"] == date_a
    with pytest.raises(HTTPException) as conflict:
        save_contract(service, current_contract("future", margin_account_id=account_a["id"], unsettled_pnl=999),
                      expected_revision=first_revision)
    assert conflict.value.status_code == 409
    restarted = FinancialRiskInputs(store=lambda: LocalPortfolioStore(store.path), inventory=service.inventory,
        cached_hub=lambda: object(), annual_rows=lambda *a, **k: [])
    items = restarted.enrich([asdict(row) for row in store.holdings()])
    by_account = {row["holding"]["account_id"]: row for row in items}
    for account, pnl, margin, stamp, note in [(account_a, 0, 100, date_a, "Account A's dated settlement evidence"),
        (account_b, -20, 200, date.today().isoformat(), "Account B's distinct current evidence")]:
        row = by_account[account["id"]]
        assert row["holding"]["market_value"] == pnl
        assert row["financial_risk"]["contract"]["margin_posted"] == margin
        assert row["financial_risk"]["contract"]["margin_account_id"] == account["id"]
        assert row["financial_risk"]["contract"]["as_of"] == stamp
        assert row["financial_risk"]["contract"]["notes"] == note
    cleared = restarted.update({"security_key": result["security_key"], "expected_identity": result["identity_token"],
        "expected_revision": result["revision"]}, {"id": "fixture"}, clear=True)
    assert cleared["position_values"] == {} and cleared["contract"] is None


def test_missing_account_never_inherits_shared_position_values(registered_contract):
    store, account_a = registered_contract
    service, _ = create_registered(store, account_a, "future", quote=100,
        margin_account_id=account_a["id"], unsettled_pnl=0, margin_posted=100, margin_in_cash=False)
    raw = asdict(store.holdings()[0])
    raw["holding"]["account_id"] = "different-account-with-no-evidence"
    marked = service.enrich([raw])[0]
    assert marked["holding"]["market_value"] is None
    assert marked["financial_risk"]["valuation"]["status"] == "unavailable"
    for field in ("unsettled_pnl", "margin_posted", "margin_in_cash", "margin_account_id", "premium_fully_paid"):
        assert field not in marked["financial_risk"]["contract"]


def test_option_paid_status_is_bound_to_its_position(registered_contract):
    store, account_a = registered_contract
    service, _ = create_registered(store, account_a, margin_account_id=account_a["id"], premium_fully_paid=True)
    raw = asdict(store.holdings()[0])
    owned = service.enrich([raw])[0]
    assert owned["financial_risk"]["contract"]["premium_fully_paid"] is True
    raw["holding"]["account_id"] = "other"
    other = service.enrich([raw])[0]
    assert "premium_fully_paid" not in other["financial_risk"]["contract"]
    assert other["holding"]["market_value"] == 500


def test_invalid_internal_position_map_is_not_exposed_or_applied(registered_contract):
    from app.financial_risk import PREFIX, _digest
    store, owner = registered_contract
    service, _ = create_registered(store, owner, "future", quote=100, margin_account_id=owner["id"], unsettled_pnl=0)
    key = PREFIX + _digest(service.inventory()[0]["security_key"])
    def corrupt(saved):
        saved["position_values"][owner["id"]]["unsettled_pnl"] = True
        saved["position_values"]["injected"] = {"margin_account_id": "injected", "unsettled_pnl": 1, "unexpected": "unsafe"}
        return saved
    store.update_preference(key, corrupt)
    assert service.read(service.inventory()[0])["position_values"] == {}
    assert service.enrich([asdict(store.holdings()[0])])[0]["holding"]["market_value"] is None


def test_position_account_ui_restores_its_source_and_amounts_or_blanks():
    source = (Path(__file__).resolve().parents[1] / "web/financial-risk-ui.js").read_text()
    start = source.index("function financialRiskPositionContract(")
    end = source.index("async function loadFinancialRiskEvidence(", start)
    script = source[start:end] + r'''
const assert=require('node:assert/strict');
const evidence={local_data:{contract:{kind:'future',underlying_price:100,multiplier:10,market_value_basis:'unsettled_pnl',
 as_of:'2026-11-20',notes:'Last shared B',margin_account_id:'B',unsettled_pnl:-20,margin_posted:200,premium_fully_paid:false}},
 position_values:{A:{margin_account_id:'A',unsettled_pnl:0,margin_posted:100,margin_in_cash:false,
 as_of:'2026-11-18',notes:'Exact source A',premium_fully_paid:true,market_value_basis:'unsettled_pnl',binding_status:'unavailable'},
 B:{margin_account_id:'B',unsettled_pnl:-20,margin_posted:200,margin_in_cash:false,
 as_of:'2026-11-20',notes:'Exact source B',premium_fully_paid:false,market_value_basis:'unsettled_pnl'}}};
const original=JSON.stringify(evidence),fields={};
for(const key of ['as_of','source_url','notes','unsettled_pnl','margin_posted','margin_in_cash','premium_fully_paid','market_value_basis'])
 fields['contract.'+key]={value:'unsaved',removeAttribute(){}};
fields['contract.underlying_price']={value:'123'};
const form={elements:{namedItem:name=>fields[name]}};
const $=()=>form,financialRiskView={evidence};
const t=value=>value;
const formatDate=value=>value.split('-').reverse().join('/');
let applyCount=0;const applyFinancialContractFields=()=>applyCount++;
loadFinancialRiskPositionFields('A');
assert.equal(fields['contract.unsettled_pnl'].value,'0');assert.equal(fields['contract.margin_posted'].value,'100');
assert.equal(fields['contract.as_of'].value,'18/11/2026');assert.equal(fields['contract.notes'].value,'Exact source A');
assert.equal(fields['contract.premium_fully_paid'].value,'true');
assert.ok(form.textContent.startsWith('Position trades changed'));
loadFinancialRiskPositionFields('B');
assert.equal(fields['contract.unsettled_pnl'].value,'-20');assert.equal(fields['contract.margin_posted'].value,'200');
assert.equal(fields['contract.as_of'].value,'20/11/2026');assert.equal(fields['contract.notes'].value,'Exact source B');
assert.equal(fields['contract.premium_fully_paid'].value,'false');
assert.equal(form.textContent,'');
for(const account of ['C','']){
 loadFinancialRiskPositionFields(account);
 for(const key of ['as_of','source_url','notes','unsettled_pnl','margin_posted','margin_in_cash','premium_fully_paid'])
  assert.equal(fields['contract.'+key].value,'',account+' must not inherit '+key);
}
assert.equal(fields['contract.underlying_price'].value,'123');assert.equal(JSON.stringify(evidence),original);
assert.equal(applyCount,4);
'''
    result = subprocess.run(["node"], input=script, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr


def test_future_ledger_roundtrip_invalidates_old_amounts_until_explicit_resave(registered_contract):
    store, owner = registered_contract
    service, security = create_registered(store, owner, "future", quote=100,
        margin_account_id=owner["id"], unsettled_pnl=0, margin_posted=100, margin_in_cash=False)
    frozen = service.enrich([asdict(store.holdings()[0])])[0]
    for action in ("BUY", "SELL"):
        store.add_transaction({"account_db_id": owner["id"], "security_id": security["id"], "action": action,
            "quantity": 1, "price_input": 100, "trade_date": date.today().isoformat()})
    current = service.enrich([asdict(store.holdings()[0])])[0]
    assert current["holding"]["quantity"] == frozen["holding"]["quantity"] == 1
    assert current["holding"]["market_value"] is None
    assert current["financial_risk"]["valuation"]["reason"] == "position_trades_changed"
    assert "unsettled_pnl" not in current["financial_risk"]["contract"]
    assert current["financial_risk"]["position_values"][owner["id"]]["unsettled_pnl"] == 0
    assert current["financial_risk"]["position_values"][owner["id"]]["binding_status"] == "unavailable"
    assert frozen["holding"]["market_value"] == 0
    assert frozen["financial_risk"]["contract"]["margin_posted"] == 100
    save_contract(service, current_contract("future", margin_account_id=owner["id"], unsettled_pnl=-10,
        margin_posted=100, margin_in_cash=False))
    refreshed = service.enrich([asdict(store.holdings()[0])])[0]
    assert refreshed["holding"]["market_value"] == -10
    assert refreshed["financial_risk"]["valuation"]["status"] == "ok"


@pytest.mark.parametrize("change", [{"quantity": 2}, {"price_input": 101},
                                   {"trade_date": (date.today() - timedelta(days=1)).isoformat()}])
def test_same_day_and_retrospective_financial_edits_invalidate_position_binding(registered_contract, change):
    store, owner = registered_contract
    service, _ = create_registered(store, owner, "future", quote=100, margin_account_id=owner["id"], unsettled_pnl=0)
    transaction = store.list_transactions()[0]
    store.update_transaction(transaction["id"], change)
    current = service.enrich([asdict(store.holdings()[0])])[0]
    assert current["holding"]["market_value"] is None
    assert current["financial_risk"]["valuation"]["reason"] == "position_trades_changed"


def test_note_only_trade_edit_does_not_invalidate_position_evidence(registered_contract):
    store, owner = registered_contract
    service, _ = create_registered(store, owner, "future", quote=100, margin_account_id=owner["id"], unsettled_pnl=0)
    before = service.read(service.inventory()[0])["position_values"][owner["id"]]["position_signature"]
    store.update_transaction(store.list_transactions()[0]["id"], {"comments": "Note-only correction"})
    current = service.enrich([asdict(store.holdings()[0])])[0]
    assert current["holding"]["market_value"] == 0
    assert current["financial_risk"]["position_values"][owner["id"]]["position_signature"] == before


def test_scoped_trade_change_invalidates_only_its_account(registered_contract):
    store, account_a = registered_contract
    service, security = create_registered(store, account_a, "future", quote=100,
        margin_account_id=account_a["id"], unsettled_pnl=0, margin_posted=100, margin_in_cash=False)
    account_b = store.save_account({"type": "Investment", "currency": "USD", "location": "USA", "initial_cash": 1000,
        "persons": [{"name": "Other synthetic owner", "birth_date": "01/01/1990"}]})
    store.add_transaction({"account_db_id": account_b["id"], "security_id": security["id"], "action": "ADD",
        "quantity": 1, "price_input": 100, "trade_date": date.today().isoformat()})
    save_contract(service, current_contract("future", margin_account_id=account_b["id"], unsettled_pnl=-20,
        margin_posted=200, margin_in_cash=False))
    store.add_transaction({"account_db_id": account_a["id"], "security_id": security["id"], "action": "ADD",
        "quantity": 1, "price_input": 100, "trade_date": date.today().isoformat()})
    current = {item["holding"]["account_id"]: item for item in service.enrich([asdict(row) for row in store.holdings()])}
    assert current[account_a["id"]]["holding"]["market_value"] is None
    assert current[account_b["id"]]["holding"]["market_value"] == -20
    assert current[account_b["id"]]["financial_risk"]["contract"]["margin_posted"] == 200


def test_observation_cannot_predate_latest_scoped_trade_including_future_booking(registered_contract):
    store, owner = registered_contract
    service, security = create_registered(store, owner, "future", quote=100, margin_account_id=owner["id"], unsettled_pnl=0)
    original = service.read(service.inventory()[0])
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    with pytest.raises(HTTPException) as failure:
        save_contract(service, current_contract("future", margin_account_id=owner["id"], unsettled_pnl=0, as_of=yesterday))
    assert failure.value.status_code == 422 and failure.value.detail == "financial_risk_position_observation_predates_trade"
    assert service.read(service.inventory()[0])["revision"] == original["revision"]
    store.add_transaction({"account_db_id": owner["id"], "security_id": security["id"], "action": "ADD", "quantity": 1,
        "price_input": 100, "trade_date": (date.today() + timedelta(days=1)).isoformat()})
    with pytest.raises(HTTPException) as failure:
        save_contract(service, current_contract("future", margin_account_id=owner["id"], unsettled_pnl=0))
    assert failure.value.detail == "financial_risk_position_observation_predates_trade"
    assert service.read(service.inventory()[0])["position_values"][owner["id"]]["binding_status"] == "unavailable"


def test_stale_option_paid_status_is_unknown_but_current_quote_mark_remains(registered_contract):
    store, owner = registered_contract
    service, security = create_registered(store, owner, margin_account_id=owner["id"], premium_fully_paid=True)
    store.add_transaction({"account_db_id": owner["id"], "security_id": security["id"], "action": "ADD", "quantity": 1,
        "price_input": 5, "trade_date": date.today().isoformat()})
    current = service.enrich([asdict(store.holdings()[0])])[0]
    assert current["holding"]["market_value"] == 1000
    assert current["financial_risk"]["valuation"]["status"] == "ok"
    assert "premium_fully_paid" not in current["financial_risk"]["contract"]
    assert current["financial_risk"]["position_valuation"]["reason"] == "position_trades_changed"
