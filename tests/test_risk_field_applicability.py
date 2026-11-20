"""Instrument applicability and exact currency attribution, using synthetic facts."""
import json
from pathlib import Path
import subprocess

import pytest

from app.risk_input_retrieval import missing_fields, refresh_fields
from test_stress_risk_model import run_js


ROOT = Path(__file__).resolve().parents[1]


def assess(body):
    result = subprocess.run(["node"], input="""
const assert=require('node:assert/strict');
const model=require('./web/financial-risk.js');
const stock=(symbol,value,fx={USD:1})=>({holding:{symbol,market_value:value,quantity:value<0?-1:1,currency:'USD',asset_class:'EQUITY',account_id:'broker'},
 financial_risk:{security_key:symbol+'|TEST|USD',valuation_date:'2026-11-20'},
 stress_risk:{issuer_id:symbol,issuer_identity_verified:true,currency_exposures:fx}});
const calculate=(items,extra={})=>model.calculate(items,{baseCurrency:'USD',asOf:'2026-11-20',cashAccounts:[],...extra});
""" + body, text=True, capture_output=True, cwd=ROOT)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout) if result.stdout.strip() else None


def test_stock_conflicting_bond_kind_reports_classification_instead_of_bond_requirements():
    run_js("""
const item=stock();item.stress_risk.parameters.instrument_kind='corporate_bond';
item.stress_risk.parameters.maturity_date='2030-11-20';
const result=calculate([item]);
assert.equal(result.status,'incomplete');
assert.ok(result.gaps.some(g=>g.code==='asset_class'));
assert.ok(!result.gaps.some(g=>['bond_maturity','bond_terms','credit_rating','bond_yield','country_sensitivity','current_spread','bond_cashflows'].includes(g.code)),JSON.stringify(result.gaps));
""")


@pytest.mark.parametrize("asset", ["EQUITY", "STOCK", "RSU"])
def test_refresh_stock_requests_real_evidence_but_no_stale_bond_inputs(asset):
    fields = set(refresh_fields({"parameters": {"instrument_kind": "corporate_bond"}}, {"asset_class": asset}))
    assert {"asset_class", "issuer_identity", "fx"} <= fields
    assert not {"bond_kind", "bond_terms", "bond_maturity", "bond_cashflows", "bond_yield", "credit_rating"} & fields


@pytest.mark.parametrize("subtype", ["STOCK_OPTION", "EMPLOYEE_STOCK_OPTION", "DERIVATIVE"])
def test_unsupported_derivative_subtype_never_requests_bond_inputs_or_infers_notional(subtype):
    fields = set(missing_fields({"parameters": {"instrument_kind": "corporate_bond"}}, {"asset_class": "EQUITY", "asset_sub_class": subtype}))
    assert "unsupported_instrument" in fields
    assert not {"bond_kind", "bond_terms", "bond_maturity", "bond_cashflows", "credit_rating"} & fields
    assess("""
const item=stock('EMPLOYEE',10);item.holding.asset_sub_class=SUBTYPE;
const result=calculate([item]);
assert.equal(result.securities[0].notional_status,'unknown');
assert.equal(result.gross_exposure,null);
assert.equal(result.historical.reason,'derivative_history_model');
assert.ok(result.gaps.some(g=>g.code==='notional_exposure'));
assert.deepEqual(result.exposures.currency_sources,[]);
assert.deepEqual(result.exposures.currency_unmapped,[]);
""".replace("SUBTYPE", json.dumps(subtype)))


def test_currency_sources_reconcile_signed_buckets_and_unmapped_is_actual_known_leaf():
    result = assess("""
const long=stock('LONG',200,{USD:.75,EUR:.25});
const short=stock('SHORT',-50,{EUR:1});
const missing=stock('MISSING',30,null);
const result=calculate([long,short,missing],{cashAccounts:[
 {account_id:'usd-cash',currency:'USD',value:-10},
 {account_id:'ils-cash',currency:'ILS',value:20},
 {account_id:'zero-cash',currency:'EUR',value:0}]});
console.log(JSON.stringify(result));
""")
    exposures = result["exposures"]
    # Gross securities280 plus positive cash20; short EUR offsets long EUR.
    assert exposures["denominator"] == 300
    assert {r["key"]: r["value"] for r in exposures["currencies"]} == {"USD": 140, "EUR": 0, "ILS": 20}
    sources = exposures["currency_sources"]
    for bucket in exposures["currencies"]:
        assert sum(row["value"] for row in sources if row["currency"] == bucket["key"]) == pytest.approx(bucket["value"])
    assert {r["symbol"]: r["value"] for r in sources if r["currency"] == "EUR" and r["kind"] == "security"} == {"LONG": 50, "SHORT": -50}
    assert any(r["account_id"] == "zero-cash" and r["value"] == 0 for r in sources)
    assert exposures["currency_unmapped"] == [{"symbol": "MISSING", "account_id": "broker", "security_key": "MISSING|TEST|USD", "value": 30}]


def test_lookthrough_and_external_collateral_attribution_use_originating_accounts():
    result = assess("""
const fund=stock('FUND',100);fund.holding.asset_class='ETF';
const child=stock('CHILD',100,{EUR:1});delete child.holding.account_id;
fund.stress_risk={lookthrough_verified:true,lookthrough:[{weight:1,item:child}]};
const future=stock('FUTURE',0);future.holding.asset_class='FUTURE';
future.financial_risk.contract={kind:'future',as_of:'2026-11-20',notes:'Synthetic contract',underlying_key:'issuer:U',underlying_currency:'USD',
 underlying_price:10,futures_price:10,multiplier:5,maturity_date:'2027-11-20',settlement:'cash',market_value_basis:'unsettled_pnl',
 margin_posted:25,margin_in_cash:false,margin_account_id:'broker'};
console.log(JSON.stringify(calculate([fund,future])));
""")
    exposures = result["exposures"]
    assert exposures["denominator"] == 175  # fund100 + futures notional50 + external collateral25
    by_kind = {r["kind"]: r for r in exposures["currency_sources"] if r["symbol"] == "FUTURE"}
    assert by_kind["security"]["value"] == 50
    assert by_kind["collateral"]["value"] == 25
    assert by_kind["collateral"]["account_id"] == "broker"
    assert any(r["symbol"] == "CHILD" and r["account_id"] == "broker" and r["value"] == 100 and r["parent_symbol"] == "FUND" for r in exposures["currency_sources"])
    for bucket in exposures["currencies"]:
        assert sum(r["value"] for r in exposures["currency_sources"] if r["currency"] == bucket["key"]) == pytest.approx(bucket["value"])


def test_denomination_values_include_all_investments_without_economic_fx_or_lookthrough():
    result = assess("""
const share=stock('SHARE',200,{USD:1});share.holding.currency='EUR';
const fund=stock('FUND',40,null);fund.holding.asset_class='ETF';fund.holding.currency='EUR';
const bond=stock('BOND',30,null);bond.holding.asset_class='BOND';
const short=stock('SHORT',-40,null);
const before=JSON.stringify([share,fund,bond,short]);
const result=calculate([share,fund,bond,short],{cashAccounts:[{account_id:'cash',currency:'USD',value:100}],
 normalizeField:(item,field)=>item.holding[field]*(item.holding.currency==='EUR'?2:1)});
assert.equal(JSON.stringify([share,fund,bond,short]),before);
console.log(JSON.stringify(result));
""")
    rows = {row["currency"]: row for row in result["exposures"]["currency_values"]}
    assert rows["EUR"]["cash_value"] == 0
    assert rows["EUR"]["investment_value"] == 480
    assert rows["EUR"]["total_value"] == 480
    assert rows["USD"]["cash_value"] == 100
    assert rows["USD"]["investment_value"] == -10
    assert rows["USD"]["total_value"] == 90
    assert all(row["status"] == "available" for row in rows.values())
    assert sum(row["total_value"] for row in rows.values()) == result["net_equity"] == 570
    assert any(gap["code"] == "fund_lookthrough" for gap in result["gaps"])
    # Denomination and economic exposure intentionally answer different questions.
    assert {row["key"]: row["value"] for row in result["exposures"]["currencies"]} == {"USD": 530}


def test_currency_value_unknown_component_preserves_known_cash_and_zero_other_currency():
    result = assess("""
const known=stock('KNOWN',100),missing=stock('MISSING',null);missing.holding.currency='USD';
console.log(JSON.stringify(calculate([known,missing],{cashAccounts:[
 {account_id:'usd',currency:'USD',value:50},{account_id:'eur-zero',currency:'EUR',value:0}]})));
""")
    rows = {row["currency"]: row for row in result["exposures"]["currency_values"]}
    assert rows["USD"]["cash_value"] == 50
    assert rows["USD"]["investment_value"] is None
    assert rows["USD"]["total_value"] is None
    assert rows["USD"]["status"] == "unknown"
    assert rows["EUR"]["total_value"] == 0
    assert rows["EUR"]["status"] == "available"
    assert result["exposures"]["currency_values_status"] == "incomplete"
    missing = next(row for row in result["exposures"]["currency_value_sources"] if row["symbol"] == "MISSING")
    assert missing["value"] is None


@pytest.mark.parametrize("basis,in_cash,mark,expected_investment,expected_total", [
    ("posted_margin", True, 100, 0, 1000),
    ("posted_margin", False, 100, 100, 1100),
    ("unsettled_pnl", False, 50, 150, 1150),
])
def test_future_value_view_preserves_existing_cash_and_external_collateral_once(basis, in_cash, mark, expected_investment, expected_total):
    result = assess("""
const future=stock('FUT',MARK);future.holding.asset_class='FUTURE';
future.financial_risk.contract={kind:'future',as_of:'2026-11-20',notes:'Synthetic future',underlying_key:'issuer:U',underlying_currency:'USD',
 underlying_price:100,futures_price:100,multiplier:10,maturity_date:'2027-11-20',settlement:'cash',market_value_basis:BASIS,
 margin_posted:100,margin_in_cash:IN_CASH,margin_account_id:'broker'};
console.log(JSON.stringify(calculate([future],{cashAccounts:[{account_id:'broker',currency:'USD',value:1000}]})));
""".replace("MARK", str(mark)).replace("BASIS", json.dumps(basis)).replace("IN_CASH", json.dumps(in_cash)))
    row = result["exposures"]["currency_values"][0]
    assert row["cash_value"] == 1000
    assert row["investment_value"] == expected_investment
    assert row["total_value"] == expected_total == result["net_equity"]
    assert row["total_value"] != 1000 + abs(result["securities"][0]["notional"])


def test_option_value_view_uses_position_mark_not_underlying_notional():
    result = assess("""
const option=stock('OPT',200);option.holding.asset_class='OPTION';
option.financial_risk.contract={kind:'option',as_of:'2026-11-20',notes:'Synthetic option',multiplier:100,
 underlying_price:100,maturity_date:'2027-11-20',underlying_currency:'USD'};
console.log(JSON.stringify(calculate([option])));
""")
    assert result["securities"][0]["notional"] == 10000
    assert result["exposures"]["currency_values"][0]["investment_value"] == 200
    assert result["exposures"]["currency_values"][0]["total_value"] == 200


def test_currency_value_source_issues_missing_currency_and_missing_cash_remain_explicit():
    result = assess("""
const share=stock('SHARE',100);
const unknown=stock('UNASSIGNED',50);unknown.holding.currency='';
console.log(JSON.stringify(calculate([share,unknown],{sourceIssues:['future_transactions'],cashAccounts:[
 {account_id:'usd',currency:'USD',value:30},{account_id:'eur',currency:'EUR',value:null}]})));
""")
    rows = {row["currency"]: row for row in result["exposures"]["currency_values"]}
    assert rows["USD"]["cash_value"] == 30
    assert rows["USD"]["investment_value"] is None
    assert rows["USD"]["total_value"] is None
    assert rows[""]["status"] == "unknown"
    assert rows[""]["total_value"] is None
    assert rows["EUR"]["cash_value"] is None
    assert rows["EUR"]["investment_value"] is None
    assert rows["EUR"]["total_value"] is None
    assert result["exposures"]["currency_values_source_unknown"] is True
    assert result["exposures"]["currency_values_status"] == "incomplete"


def test_unknown_positions_never_present_cash_only_currency_as_zero_investments():
    result = assess("""
console.log(JSON.stringify(calculate([],{sourceIssues:['future_transactions'],cashAccounts:[
 {account_id:'usd',currency:'USD',value:100}]})));
""")
    row = result["exposures"]["currency_values"][0]
    assert row["cash_value"] == 100
    assert row["investment_value"] is None
    assert row["total_value"] is None
    assert row["status"] == "unknown"
