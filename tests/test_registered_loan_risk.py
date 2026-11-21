"""Independent monetary anchors for registered liabilities, not loan forecasts."""
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BOOT = r'''
const assert=require('node:assert/strict');
const stress=require('./web/stress-risk.js'),financial=require('./web/financial-risk.js');
const loan=(value,currency='USD',extra={})=>({account_id:'a',currency,value,principal:value,accrued_interest:0,annual_interest:value*.06,loan_count:value?1:0,complete:true,...extra});
const opts={asOf:'2026-11-21',baseCurrency:'USD'};
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,`${a} != ${b}`);
const rating=scope=>({status:'rated',rating:'AAA',scope,scale:'global',term:'long_term',verified:true,stale:false,source_kind:'agency_public'});
const stock=(n,value=5)=>({holding:{symbol:'S'+n,account_id:'a',asset_class:'EQUITY',currency:'USD',quantity:1,market_value:value},stress_risk:{valuation_date:opts.asOf,issuer_id:'ISSUER'+n,country:{country_code:'US',basis:'economic_exposure'},country_rating:rating('sovereign'),currency_exposures:{USD:1},parameters:{instrument_kind:'equity',country_currency:'USD'}},financial_risk:{valuation_date:opts.asOf}});
'''


def run(body):
    result = subprocess.run(["node"], input=BOOT + body, text=True, capture_output=True, cwd=ROOT)
    assert result.returncode == 0, result.stderr


def test_positive_cash_does_not_hide_independent_loans_and_disbursement_is_equity_neutral():
    run(r'''
const items=Array.from({length:20},(_,i)=>stock(i));
const baseline=stress.calculate(items,{...opts,cashAccounts:[{account_id:'a',currency:'USD',value:0}]});
const borrowed=stress.calculate(items,{...opts,cashAccounts:[{account_id:'a',currency:'USD',value:50}],loanAccounts:[loan(50)]});
close(baseline.net_equity,100);close(borrowed.net_equity,100);
close(borrowed.stress_loss,40);close(borrowed.loss_pct,40);assert.equal(borrowed.score,40);
assert.equal(borrowed.cash_debt,0);assert.equal(borrowed.funding.recorded_loans,50);
const leveraged=stress.calculate(items,{...opts,cash:0,loanAccounts:[loan(50)]});
close(leveraged.net_equity,50);close(leveraged.stress_loss,40);close(leveraged.loss_pct,80);assert.equal(leveraged.score,80);
assert.equal(leveraged.liability_model,'registered-loans-v1');
assert.ok(!('liability_model' in baseline));
''')


def test_negative_cash_and_separate_loan_are_counted_once_each():
    run(r'''
const items=Array.from({length:20},(_,i)=>stock(i));
const result=stress.calculate(items,{...opts,cash:-20,loanAccounts:[loan(30)]});
close(result.net_equity,50);close(result.cash_debt,20);close(result.funding.recorded_loans,30);close(result.funding.total_debt,50);
close(result.loss_pct,80);
const debtOnly=stress.calculate([],{...opts,cash:0,loanAccounts:[loan(10)]});
assert.equal(debtOnly.score,100);assert.equal(debtOnly.loss_pct,null);assert.equal(debtOnly.worst_scenario,'nonpositive_equity');
''')


def test_foreign_liability_loses_on_fx_rise_and_offsets_matching_foreign_cash():
    run(r'''
const settings={...opts,cashAccounts:[{account_id:'a',currency:'USD',value:150}],loanAccounts:[loan(50,'EUR')]};
const result=stress.calculate([],settings),dimensional=financial.calculate([],settings);
close(result.net_equity,100);close(result.stress_loss,7.5);close(result.loss_pct,7.5);assert.equal(result.score,8);
close(dimensional.net_equity,100);close(dimensional.severe.loss,7.5);
const hedged={...opts,cashAccounts:[{account_id:'a',currency:'USD',value:100},{account_id:'a',currency:'EUR',value:50}],loanAccounts:[loan(50,'EUR')]};
close(stress.calculate([],hedged).stress_loss,0);close(financial.calculate([],hedged).severe.loss,0);
const fx=financial.calculate([],hedged).exposures.currencies.find(row=>row.key==='EUR');close(fx.value,0);
''')


def test_accrued_interest_is_a_liability_and_payment_does_not_reduce_equity_twice():
    run(r'''
const before={...opts,cashAccounts:[{account_id:'a',currency:'USD',value:1000}],loanAccounts:[loan(110,'USD',{principal:100,accrued_interest:10,annual_interest:6})]};
const after={...opts,cashAccounts:[{account_id:'a',currency:'USD',value:950}],loanAccounts:[loan(60,'USD',{principal:60,accrued_interest:0,annual_interest:3.6})]};
close(financial.calculate([],before).net_equity,890);close(financial.calculate([],after).net_equity,890);
close(stress.calculate([],before).net_equity,890);close(stress.calculate([],after).net_equity,890);
const f=financial.calculate([],before).funding[0];
close(f.recorded_loans,110);close(f.loan_principal,100);close(f.loan_interest,10);close(f.loan_annual_interest,6);
assert.equal(f.annual_interest_status,'available');
''')


def test_authoritative_no_loans_and_no_futures_are_not_missing_inputs():
    run(r'''
const result=financial.calculate([],{...opts,cashAccounts:[{account_id:'a',currency:'USD',value:100}],loanAccounts:[loan(0,'USD',{annual_interest:null})]});
const f=result.funding[0];assert.equal(f.recorded_loans,0);assert.equal(f.loan_annual_interest,null);
assert.equal(f.annual_interest_status,'not_applicable');assert.equal(f.margin_call,null);assert.equal(f.margin_call_status,'not_applicable');
assert.equal(f.variation_margin_status,'not_applicable');
''')


def test_unknown_loan_balance_never_becomes_zero_or_a_finite_proxy_equity():
    run(r'''
const settings={...opts,cash:100,loanAccounts:[loan(null,'EUR',{complete:false})]};
const result=stress.calculate([stock(1)],settings),dimensional=financial.calculate([],settings);
assert.equal(result.net_equity,null);assert.equal(result.score,null);assert.equal(result.provisional_net_equity,null);assert.equal(result.provisional_score,null);assert.equal(result.provisional_loss,null);
assert.equal(dimensional.net_equity,null);assert.equal(dimensional.severe.loss,null);
assert.ok(result.gaps.some(g=>g.code==='loan_balance'));assert.ok(dimensional.gaps.some(g=>g.code==='loan_balance'));
''')


def test_historical_fx_paths_include_fixed_liability_without_scheduled_payments_or_future_interest():
    run(r'''
const rates=Array.from({length:320},(_,i)=>({date:new Date(Date.UTC(2026,0,1+i)).toISOString().slice(0,10),rate:1+i/320}));
const settings={...opts,baseCurrency:'ILS',asOf:rates.at(-1).date,cashAccounts:[{account_id:'a',currency:'ILS',value:100},{account_id:'a',currency:'USD',value:100}],loanAccounts:[loan(100,'USD')],fxHistory:{USD:{rates}},selection:{threshold_pct:20,horizon_days:1,loss_definition:'drawdown'}};
const original=JSON.stringify(settings);const result=financial.calculate([],settings);
assert.equal(result.historical.status,'ok');close(result.historical.var,0);close(result.historical.expected_shortfall,0);
assert.equal(JSON.stringify(settings),original);
settings.cashAccounts=settings.cashAccounts.filter(row=>row.currency==='ILS');settings.cashAccounts[0].value=200;
const exposed=financial.calculate([],settings);assert.ok(exposed.historical.var>0,'foreign debt must lose value when its currency rises');
''')
