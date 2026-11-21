"""Loan liabilities remain separate from cash in current and frozen client views."""
from test_trade_simulator import run_simulation
from test_shared_cash_risk_qa import app_functions
from test_trade_planner import run_planner_js


def test_simulation_subtracts_captured_debt_without_changing_trade_cash():
    run_simulation(r'''
const ctx=simulationContext();
ctx.accounts[0].loan_summary={currency:'USD',as_of:'2026-10-29',complete:true,loan_count:2,
 principal:30000,accrued_interest:30,total_due:30030,annual_interest_estimate:1500};
const original=JSON.stringify(ctx);
const result=simulator.simulate(ctx,[trade()],adapters);
assert.equal(result.status,'ok',JSON.stringify(result));
assert.equal(result.accounts[0].before.cash,100000);
assert.equal(result.accounts[0].before.netValue,69970);
assert.equal(result.accounts[0].after.cash,99000);
assert.equal(result.accounts[0].after.netValue,69970);
assert.equal(result.total.after.netValue,69970);
assert.equal(result.total.after.risk.net_equity,69970);
assert.equal(result.total.after.risk.funding.recorded_loans,30030);
assert.equal(result.total.after.risk.cash_debt,0);
assert.equal(result.total.after.risk.liability_model,'registered-loans-v1');
assert.equal(JSON.stringify(ctx),original);
''')


def test_unavailable_captured_loan_balance_never_disappears_from_net_value():
    run_simulation(r'''
for(const loan_summary of [null,{currency:'USD',complete:false,total_due:30},
 {currency:'ILS',complete:true,total_due:30},{currency:'USD',complete:true,total_due:null}]) {
 const ctx=simulationContext();ctx.accounts[0].loan_summary=loan_summary;
 const result=simulator.simulate(ctx,[trade()],adapters);
 assert.equal(result.accounts[0].before.netValue,null);
 assert.equal(result.accounts[0].after.netValue,null);
 assert.equal(result.total.after.netValue,null);
 assert.equal(result.accounts[0].after.risk,null);
}
''')


def test_account_liability_conversion_keeps_actual_cash_and_unknown_fx_separate():
    helpers=app_functions('accountLoanValue','riskLoanAccounts')
    run_planner_js(helpers+r'''
const a=account('loan','USA',1000);
a.loan_summary={currency:'USD',complete:true,loan_count:1,principal:500,
 accrued_interest:5,total_due:505,annual_interest_estimate:25};
assert.equal(accountLoanValue(a),505);
state.baseCurrency='ILS';state.fxRates={'USD/ILS':4};
let row=riskLoanAccounts([a],'ILS')[0];
assert.equal(row.value,2020);assert.equal(row.principal,2000);
assert.equal(row.accrued_interest,20);assert.equal(row.annual_interest,100);
assert.equal(a.initial_cash,1000);
state.fxRates={};row=riskLoanAccounts([a],'ILS')[0];
assert.equal(row.value,null);assert.equal(row.principal,null);
delete a.loan_summary;assert.equal(accountLoanValue(a),0);
assert.deepEqual(riskLoanAccounts([a]),[]);
''')


def test_debt_only_account_stays_in_account_risk_and_history_scope():
    helpers=app_functions('accountLoanValue','riskLoanAccounts','portfolioRiskSnapshot','cleanSourceLabel')
    run_planner_js(helpers+r'''
const portfolioAccounts=()=>state.localAccounts;
const accountHorizonYears=()=>20;
const riskAllocationForItems=()=>({});
state.localFunds=[];
state.localAccounts=[account('loan-only','USA',0)];
state.localAccounts[0].loan_summary={currency:'USD',complete:true,loan_count:1,principal:100,
 accrued_interest:0,total_due:100,annual_interest_estimate:5};
const result=portfolioRiskSnapshot([]);
assert.equal(result.accounts.length,1);
assert.equal(result.accounts[0].key,'loan-only');
assert.equal(result.accounts[0].risk.net_equity,-100);
assert.equal(result.total.net_equity,-100);
assert.equal(result.total.score,100);
state.localAccounts[0].loan_summary.complete=false;
const missing=portfolioRiskSnapshot([]);
assert.equal(missing.accounts.length,1);
assert.equal(missing.total.net_equity,null);
assert.equal(missing.total.score,null);
''')


def test_planner_sizes_against_net_equity_after_captured_loans():
    run_planner_js(r'''
const ctx=context();
ctx.accounts[0].loan_summary={currency:'USD',complete:true,loan_count:1,principal:90000,
 accrued_interest:0,total_due:90000,annual_interest_estimate:4500};
const before=JSON.stringify(ctx);
const result=planner.plan(ctx,request,adapters);
assert.equal(result.status,'ok',JSON.stringify(result));
assert(result.recommendation.amount>0);
assert(result.recommendation.amount<=200,'Sizing must use 10000 net equity, not 100000 cash');
assert.equal(JSON.stringify(ctx),before);
ctx.accounts[0].loan_summary.total_due=null;
assert.equal(planner.plan(ctx,request,adapters).status,'unavailable');
''')
