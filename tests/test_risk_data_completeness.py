"""Input-check completeness has a separate oracle from scenario loss."""
import json

import pytest

from test_stress_risk_model import run_js


@pytest.mark.parametrize("affected,expected", [(80, 84), (20, 96)])
def test_same_currency_gap_is_weighted_by_affected_position_value(affected, expected):
    result = json.loads(run_js(f"""
const incomplete=stock('MISSING',{affected});delete incomplete.stress_risk.currency_exposures;
const complete=stock('COMPLETE',{100-affected});
console.log(JSON.stringify(calculate([incomplete,complete])));
"""))
    completeness = result["data_completeness"]
    assert completeness["model"] == "risk-input-completeness-v1"
    assert completeness["percent"] == pytest.approx(expected)
    assert completeness["missing_count"] == 1
    assert completeness["total_count"] == 10
    currency = next(row for row in completeness["groups"] if row["code"] == "currency")
    assert currency["affected_value_percent"] == pytest.approx(affected)
    assert currency["percent"] == pytest.approx(100 - affected)
    assert result["score"] is None
    assert result["coverage"]["covered_value_percent"] == pytest.approx(100 - affected)


def test_country_gap_aliases_count_one_requirement_group_and_optional_rating_is_not_required():
    run_js("""
const item=stock();delete item.stress_risk.country;delete item.stress_risk.country_rating;
delete item.stress_risk.parameters.country_currency;
const missing=calculate([item]);
assert.equal(missing.data_completeness.missing_count,1);
assert.equal(missing.data_completeness.percent,80);
assert.ok(missing.gaps.filter(g=>g.code.startsWith('country')).length>=2);
const complete=calculate([stock()]);
assert.equal(complete.data_completeness.percent,100);
assert.ok(complete.research_tasks.some(row=>row.code==='company_rating_research'));
assert.ok(!complete.data_completeness.groups.some(row=>row.code==='credit'));
const context=stock();context.stress_risk.company_facts=[{model_eligibility:'descriptive_only',fact_type:'revenue_currency',value:{USD:1}}];
assert.deepEqual(calculate([context]).data_completeness,complete.data_completeness);
""")


def test_bond_credit_and_payoff_requirements_are_applicable_and_distinct():
    run_js("""
const item=bond();delete item.stress_risk.credit_rating;
delete item.stress_risk.parameters.current_spread_bps;
const r=calculate([item]);
assert.equal(r.data_completeness.total_count,6);
assert.equal(r.data_completeness.missing_count,1);
assert.ok(Math.abs(r.data_completeness.percent-100*5/6)<1e-9);
delete item.stress_risk.parameters.maturity_date;
const two=calculate([item]);
assert.equal(two.data_completeness.missing_count,2);
assert.ok(Math.abs(two.data_completeness.percent-100*4/6)<1e-9);
assert.equal(two.score,null);
""")


@pytest.mark.parametrize("mutate,blocker", [
    ("item.holding.market_value=null", "valuation"),
    ("item.stress_risk.valuation_date='2026-01-01'", "valuation_stale"),
    ("options.cashAccounts=[{value:null,currency:'USD'}]", "cash"),
    ("options.cashAccounts=[{value:50,currency:''}]", "cash"),
    ("options.loanAccounts=[{value:null,currency:'USD',complete:false}]", "loan_balance"),
    ("options.normalizeField=()=>null", "valuation"),
    ("options.sourceIssues=['future_transactions']", "source_scope"),
])
def test_unknown_current_exposure_weights_are_unavailable_instead_of_zero(mutate, blocker):
    run_js(f"""
const item=stock(),options={{}};{mutate};
const r=calculate([item],options),c=r.data_completeness;
assert.equal(c.percent,null);
assert.equal(c.empty,false);
assert.ok(c.blockers.some(row=>row.code==={json.dumps(blocker)}),JSON.stringify(c));
assert.ok(c.groups.every(row=>row.percent===null&&row.affected_value_percent===null));
""")


def test_signed_cash_loans_and_short_values_have_nonnegative_data_weights():
    run_js("""
const item=stock('MISSING',80);delete item.stress_risk.currency_exposures;
for(const cash of [50,-50]){
 const r=calculate([item,stock('COMPLETE',20)],{cashAccounts:[{value:cash,currency:'USD'}],loanAccounts:[{value:50,currency:'USD',complete:true}]});
 // 84 units of supported position checks plus 100 cash/loan units / 200.
 assert.equal(r.data_completeness.percent,92);
 assert.equal(r.data_completeness.total_count,12);
 assert.equal(r.data_completeness.missing_count,1);
}
const long=calculate([stock('MISSING',100)]).data_completeness;
const short=calculate([stock('MISSING',-100)],{cash:0}).data_completeness;
assert.deepEqual(short,long);
const empty=calculate([]).data_completeness;
assert.equal(empty.empty,true);assert.equal(empty.percent,null);assert.equal(empty.total_count,0);
const insolvent=calculate([stock()],{cash:-200});
assert.equal(insolvent.loss_pct,null);assert.equal(insolvent.score,100);
assert.equal(insolvent.data_completeness.percent,100);
""")


def test_manual_or_proxy_inputs_remain_unsupported_and_never_upgrade_descriptive_facts():
    run_js("""
const item=stock();delete item.stress_risk.currency_exposures;
item.stress_risk.parameters.assumptions_enabled=true;
const r=calculate([item]);
assert.equal(r.data_completeness.percent,80);assert.equal(r.data_completeness.assumed_count,1);
assert.equal(r.status,'estimate');assert.equal(r.score,null);
const manual=stock();manual.stress_risk.parameters.assumptions_enabled=true;
manual.stress_risk.parameters_verification='user_entered';
const broad=calculate([manual]).data_completeness;
assert.equal(broad.percent,80);assert.equal(broad.assumed_count,1);
manual.stress_risk.local_parameters={country_currency:'USD'};
assert.equal(calculate([manual]).data_completeness.percent,60);
const domicile=stock();domicile.stress_risk.parameters.assumptions_enabled=true;
domicile.stress_risk.country.basis='issuer_domicile_proxy';
assert.equal(calculate([domicile]).data_completeness.percent,80);
const ratingItem=stock();ratingItem.stress_risk.parameters.assumptions_enabled=true;
ratingItem.stress_risk.country_rating.source_kind='manual';
const ratingCompleteness=calculate([ratingItem]).data_completeness;
assert.equal(ratingCompleteness.percent,80);assert.equal(ratingCompleteness.assumed_count,1);
""")


def test_incomplete_or_unsupported_lookthrough_never_receives_unassessed_check_credit():
    run_js("""
const fund=stock('FUND');fund.holding.asset_class='ETF';fund.stress_risk.parameters.instrument_kind='fund';
let r=calculate([fund]);
assert.equal(r.data_completeness.percent,0);assert.equal(r.data_completeness.missing_count,5);
assert.ok(r.data_completeness.blockers.some(row=>row.code==='fund_lookthrough'));
fund.stress_risk.lookthrough_verified=true;
fund.stress_risk.lookthrough=[{weight:1,item:stock('CHILD')}];
assert.equal(calculate([fund]).data_completeness.percent,100);
delete fund.stress_risk.lookthrough[0].item.stress_risk.currency_exposures;
assert.equal(calculate([fund]).data_completeness.percent,0);
const derivative=stock('OPTION');derivative.holding.asset_sub_class='OPTION';
const unsupported=calculate([derivative]).data_completeness;
assert.equal(unsupported.percent,0);
assert.ok(unsupported.blockers.some(row=>row.code==='unsupported_instrument'));
""")


def test_same_ticker_in_different_accounts_keeps_each_captured_position_scope():
    run_js("""
const complete=stock('SAME',20),missing=stock('SAME',80);
missing.holding.account_id='other';delete missing.stress_risk.currency_exposures;
const before=JSON.stringify([complete,missing]);
assert.equal(calculate([complete,missing]).data_completeness.percent,84);
assert.equal(JSON.stringify([complete,missing]),before);
assert.equal(calculate([complete]).data_completeness.percent,100);
assert.equal(calculate([missing]).data_completeness.percent,80);
""")
