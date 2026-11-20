"""Financial evidence boundaries use only isolated synthetic local stores."""
from copy import deepcopy
from datetime import date, timedelta
from types import SimpleNamespace

from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient
import pytest

from app.financial_risk import FinancialRiskInputs, MODEL, normalize_company, normalize_contract, normalize_funding
from app.local_portfolio import LocalPortfolioStore
from app.stress_risk_inputs import StressRiskInputs


@pytest.fixture
def evidence(tmp_path):
    store = LocalPortfolioStore(tmp_path / "financial.sqlite3")
    inventory = [{"security_key": "ACME|NYSE|USD", "symbol": "ACME", "stock_market": "NYSE", "currency": "USD",
                  "asset_class": "EQUITY", "issuer_name": "Acme Legal Inc", "issuer_identity_verified": True}]
    period = {"fiscal_date": "2025-12-31", "filing_date": "2026-02-15", "period_start": "2025-01-01", "currency": "USD",
              "revenue": 100, "net_income": 12, "current_assets": 50, "current_liabilities": 25, "cash": 15,
              "interest_expense": 2, "operating_income": 20, "operating_cash_flow": 18, "capital_expenditures": 5}
    fundamental = {"profile": {"name": "Acme Legal Inc", "sector": "Industrials",
        "profile_source": "https://data.sec.gov/submissions/CIK0000001234.json"}, "fundamentals_parser_version": "sec-periods-v2"}
    prices = [SimpleNamespace(date=date.today() - timedelta(days=1), close=25.0, adjusted_close=24.0, volume=1000)]
    calls = []
    class CacheOnly:
        def fundamentals(self, symbol, **kwargs):
            calls.append(("fundamentals", symbol, kwargs))
            return deepcopy(fundamental), {"sec": "cached"}
        def prices(self, symbol, start, end, **kwargs):
            calls.append(("prices", symbol, kwargs))
            return prices, {"test_provider": "cached"}
    service = FinancialRiskInputs(store=lambda: store, inventory=lambda: inventory, cached_hub=CacheOnly,
        annual_rows=lambda data, limit, as_of=None: [deepcopy(period)])
    return service, store, inventory, calls, prices


def contract(**updates):
    return {"kind": "option", "as_of": date.today().isoformat(), "notes": "Synthetic local contract terms",
        "underlying_key": "ACME|NYSE|USD", "underlying_price": 100, "multiplier": 100,
        "maturity_date": (date.today() + timedelta(days=365)).isoformat(), "option_type": "put", "strike": 90,
        "exercise_style": "european", "settlement": "cash", "implied_volatility": .25,
        "risk_free_rate": .03, "dividend_yield": .01, "premium_fully_paid": True,
        "quote_basis": "per_unit", "market_value_basis": "market_value", **updates}


def edit(service, data, **updates):
    current = service.read(service.inventory()[0])
    return service.update({"security_key": current["security_key"], "expected_identity": current["identity_token"],
        "expected_revision": current["revision"], "data": data, **updates}, {"id": "operator", "role": "Operator"})


def test_cache_only_current_company_and_opt_in_history(evidence):
    service, _, inventory, calls, _ = evidence
    item = {"holding": inventory[0], "market_cap": 1000}
    current = service.enrich([item])[0]
    assert current["financial_risk"]["model"] == MODEL
    company = current["financial_risk"]["company"]
    assert company["verification_status"] == "provider_cached"
    assert company["source_url"] == "https://data.sec.gov/api/xbrl/companyfacts/CIK0000001234.json"
    assert company["metrics"]["revenue"] == 100
    assert company["metrics"]["total_debt"] is None
    assert "history" not in current["financial_risk"]
    assert not any(call[0] == "prices" for call in calls)
    assert "financial_risk" not in item
    history = service.enrich([item], include_history=True)[0]["financial_risk"]["history"]
    assert history["basis"] == "adjusted_close"
    assert history["source"] == "cached"
    assert history["prices"][0]["adjusted_close"] == 24
    assert history["prices"][0]["volume"] == 1000
    assert history["prices"][0]["volume_date"] == history["prices"][0]["date"]
    assert history["prices"][0]["volume_source"] == "test_provider"


def test_contract_edit_restart_clear_and_unchanged_source(evidence):
    service, store, inventory, *_ = evidence
    source = deepcopy(inventory)
    before = service.revision()
    first = edit(service, {"contract": contract()})
    assert first["contract"]["verification_status"] == "user_entered"
    assert first["revision"] == 1 and service.revision() != before
    restarted = FinancialRiskInputs(store=lambda: LocalPortfolioStore(store.path), inventory=lambda: inventory,
        cached_hub=service._cached_hub, annual_rows=service._annual_rows)
    assert restarted.read(inventory[0])["contract"] == first["contract"]
    cleared = restarted.update({"security_key": first["security_key"], "expected_identity": first["identity_token"],
        "expected_revision": first["revision"]}, {"id": "operator"}, clear=True)
    assert cleared["revision"] == 2 and cleared["contract"] is None
    assert inventory == source


def test_revision_and_identity_conflict_reject_without_mutation(evidence):
    service, _, inventory, *_ = evidence
    first = edit(service, {"contract": contract()})
    with pytest.raises(HTTPException) as conflict:
        edit(service, {"contract": contract(strike=95)}, expected_revision=0)
    assert conflict.value.status_code == 409
    assert service.read(inventory[0])["contract"]["strike"] == 90
    inventory[0]["issuer_name"] = "Different Legal Issuer"
    assert service.read(inventory[0])["contract"] is None
    with pytest.raises(HTTPException) as identity:
        edit(service, {"contract": contract()}, expected_identity=first["identity_token"])
    assert identity.value.status_code == 409


@pytest.mark.parametrize("field,value", [("contract_multiplier", 50), ("underlying_symbol", "DIFFERENT"),
    ("strike_price", 95), ("expiration_date", "2028-11-20"), ("option_type", "CALL")])
def test_registered_derivative_term_edit_invalidates_old_evidence(evidence, field, value):
    service, _, inventory, *_ = evidence
    inventory[0].update(asset_class="OPTION", instrument_type="OPTION", contract_multiplier=100,
        underlying_symbol="ACME", strike_price=90, expiration_date="2027-11-20", option_type="PUT")
    saved = edit(service, {"contract": contract()})
    inventory[0][field] = value
    current = service.read(inventory[0])
    assert current["identity_token"] != saved["identity_token"]
    assert current["contract"] is None and current["revision"] == 0
    with pytest.raises(HTTPException) as stale:
        service.update({"security_key": saved["security_key"], "expected_identity": saved["identity_token"],
            "expected_revision": saved["revision"], "data": {"contract": contract()}}, {"id": "operator"})
    assert stale.value.status_code == 409


def test_direct_company_identity_keeps_existing_stress_identity(evidence):
    service, _, inventory, *_ = evidence
    before = service.identity(inventory[0])
    assert before == StressRiskInputs.identity(inventory[0])
    inventory[0]["contract_multiplier"] = 50
    assert service.identity(inventory[0]) == before


@pytest.mark.parametrize("field,value", [("multiplier", True), ("strike", -1), ("kind", "stock"),
    ("underlying_price", float("inf")), ("implied_volatility", float("nan")),
    ("premium_fully_paid", "true"), ("quote_basis", "cents"), ("as_of", "2999-01-01"),
    ("margin_in_cash", 1), ("source_url", "javascript:alert(1)"), ("kind", []),
    ("settlement", {}), ("multiplier", 10**1000), ("underlying_currency", "USDX"),
    ("unsettled_pnl", True), ("unsettled_pnl", float("inf"))])
def test_bad_contract_inputs_rejected_atomically(evidence, field, value):
    service, *_ = evidence
    before = service.revision()
    with pytest.raises(HTTPException) as invalid:
        edit(service, {"contract": contract(**{field: value})})
    assert invalid.value.status_code == 422
    assert service.revision() == before


def test_user_cannot_upgrade_evidence_verification():
    with pytest.raises(ValueError):
        normalize_contract(contract(verification_status="verified"))
    with pytest.raises(ValueError):
        normalize_company({"as_of": date.today().isoformat(), "notes": "fixture", "metrics": {"cash": True}})
    with pytest.raises(ValueError):
        normalize_funding({"as_of": date.today().isoformat(), "notes": "fixture", "annual_rate": -.02})


def test_explicit_futures_unsettled_pnl_retains_sign_and_zero_without_default():
    for amount in (-25, 0, 10):
        terms = normalize_contract(contract(kind="future", unsettled_pnl=amount, margin_account_id="A"))
        assert terms["unsettled_pnl"] == amount
        assert terms["margin_account_id"] == "A"
    assert "unsettled_pnl" not in normalize_contract(contract(kind="future"))


def test_fund_or_unproved_issuer_does_not_inherit_manager_company(evidence):
    service, _, inventory, calls, _ = evidence
    inventory[0]["asset_class"] = "ETF"
    assert service.read(inventory[0])["company"] is None
    inventory[0]["asset_class"] = "EQUITY"
    inventory[0]["issuer_identity_verified"] = False
    assert service.read(inventory[0])["company"] is None
    assert calls == []


def test_cached_company_source_url_is_sanitized(evidence):
    service, _, inventory, *_ = evidence
    original = service._cached_hub()
    data, status = original.fundamentals("ACME")
    data["profile"]["profile_source"] = "javascript:alert(1)"
    data["source_url"] = "javascript:alert(1)"
    service._cached_hub = lambda: SimpleNamespace(fundamentals=lambda *args, **kwargs: (data, status))
    company = service.read(inventory[0])["company"]
    assert company["source_url"] == "" and company["verification_status"] == "provider_cached"


@pytest.mark.parametrize("asset", ["ETF", "MUTUALFUND", "OPTION", "FUTURE"])
def test_company_override_cannot_turn_manager_or_derivative_into_operating_company(evidence, asset):
    service, _, inventory, *_ = evidence
    inventory[0]["asset_class"] = asset
    before = service.revision()
    with pytest.raises(HTTPException) as wrong_model:
        edit(service, {"company": {"as_of": date.today().isoformat(), "notes": "Synthetic manager report", "metrics": {"cash": 100}}})
    assert wrong_model.value.status_code == 422
    assert service.revision() == before
    assert service.read(inventory[0])["company_applicable"] is False
    edit(service, {"company": {}})  # Clearing an old override remains available.


def test_sovereign_kind_does_not_use_industrial_company_report(evidence):
    service, store, inventory, *_ = evidence
    inventory[0]["asset_class"] = "BOND"
    store.set_preference(StressRiskInputs.preference_key(inventory[0]), {"identity_token": service.identity(inventory[0]),
        "parameters": {"instrument_kind": "sovereign_bond"}, "revision": 1})
    assert service.read(inventory[0])["company"] is None
    assert service.read(inventory[0])["company_applicable"] is False


def test_only_committed_changes_publish_update_notification(evidence):
    service, *_ = evidence
    called = []
    service._changed = lambda: called.append(True)
    edit(service, {"contract": contract()})
    assert called == [True]
    with pytest.raises(HTTPException):
        edit(service, {"contract": contract(multiplier=True)})
    assert called == [True]


def test_history_excludes_future_bad_values_and_is_bounded(evidence):
    service, _, inventory, _, prices = evidence
    prices[:] = [SimpleNamespace(date=date.today() - timedelta(days=i), close=10, adjusted_close=None, volume=10)
                 for i in range(5100)]
    prices.extend([SimpleNamespace(date=date.today() + timedelta(days=1), close=20),
                   SimpleNamespace(date=date.today(), close=True)])
    history = service.read(inventory[0], include_history=True)["history"]
    assert len(history["prices"]) == 5000 and history["basis"] == "close"
    assert history["to"] == date.today().isoformat()


def test_local_history_overrides_exact_listing_without_splicing_adjustments(evidence):
    service, store, inventory, _, prices = evidence
    stamp = prices[0].date.isoformat()
    store.save_price({"symbol": "ACME", "stock_market": "NYSE", "currency": "USD", "asset_class": "EQUITY",
        "location": "USA", "price_date": stamp, "price_input": 30})
    history = service.read(inventory[0], include_history=True)["history"]
    assert history["source"] == "merged" and history["basis"] == "close"
    assert history["prices"][0]["close"] == 30 and history["prices"][0]["adjusted_close"] is None
    inventory[0]["currency"] = "EUR"
    inventory[0]["security_key"] = "ACME|NYSE|EUR"
    unrelated = service.read(inventory[0], include_history=True)["history"]
    assert unrelated["prices"] == [] and unrelated["history_identity"] == "local_only"


def test_evidence_router_authentication_and_read_only_roles(evidence):
    service, *_ = evidence
    app = FastAPI()
    role = {"value": None}
    @app.middleware("http")
    async def actor(request: Request, call_next):
        if role["value"]:
            request.state.auth_user = {"id": "test", "role": role["value"]}
        return await call_next(request)
    app.include_router(service.router())
    client = TestClient(app)
    path = "/api/financial-risk/inputs?security_key=ACME%7CNYSE%7CUSD"
    assert client.get(path).status_code == 401
    role["value"] = "Viewer"
    current = client.get(path)
    assert current.status_code == 200
    payload = {"security_key": "ACME|NYSE|USD", "expected_identity": current.json()["identity_token"],
               "expected_revision": 0, "data": {"contract": contract()}}
    assert client.put("/api/financial-risk/inputs", json=payload).status_code == 403
    role["value"] = "Operator"
    assert client.put("/api/financial-risk/inputs", json=payload).status_code == 200
    assert client.put("/api/financial-risk/inputs", json=payload).status_code == 409


def test_funding_is_account_bound_and_keeps_cash_ledger_unchanged(evidence):
    service, store, *_ = evidence
    account = store.save_account({"type": "Investment", "location": "USA", "currency": "USD",
        "initial_cash": -100, "account_id": "funding-test",
        "persons": [{"name": "Synthetic Owner", "birth_date": "01/01/1990"}]})
    before = store.account_cash_balance(account["id"])
    current = service.read_funding(account)
    payload = {"account_id": account["id"], "expected_identity": current["identity_token"],
        "expected_revision": current["revision"], "data": {"as_of": date.today().isoformat(),
        "notes": "Synthetic broker terms", "cash_status": "confirmed_borrowing", "annual_rate": .05,
        "eligible_collateral": 200, "maintenance_requirement": 50, "available_cash": 0,
        "currency": "USD", "transferable": False}}
    saved = service.update_funding(payload, {"id": "operator"})
    assert saved["revision"] == 1
    assert service.funding()[account["id"]]["annual_rate"] == .05
    assert service.funding()[account["id"]]["verification_status"] == "user_entered"
    assert store.account_cash_balance(account["id"])["cash"] == before["cash"]
    with pytest.raises(HTTPException) as conflict:
        service.update_funding(payload, {"id": "operator"})
    assert conflict.value.status_code == 409
    changed = {**account, "currency": "ILS"}
    assert service.read_funding(changed)["data"] == {}
    payload["expected_revision"] = 1
    cleared = service.update_funding({key: value for key, value in payload.items() if key != "data"},
        {"id": "operator"}, clear=True)
    assert cleared["revision"] == 2 and cleared["data"] == {}
