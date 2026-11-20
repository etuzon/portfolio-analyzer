"""Contract-sized what-if cash, equity, and frozen shared assessment checks."""
from test_trade_simulator import run_simulation
from test_risk_scenarios_qa import scenario_js


SETUP = r'''
globalThis.PortfolioFinancialRisk=require('./web/financial-risk.js');
const derivative=(kind='option',q=0,mark=2,extra={})=>{
 const item=stock(kind==='future'?'FUT':'OPT',0);
 item.holding.asset_class=kind==='future'?'FUTURE':'OPTION';item.holding.quantity=q;
 item.holding.market_value=kind==='future'?mark:q*mark*100;
 for(const r of Object.values(item.price_ranges))r.current=kind==='future'?100:mark;
 item.financial_risk={model:'financial-risk-assessment-v1',security_key:item.holding.symbol+'|NASDAQ|USD',
  contract:{kind,as_of:'2026-10-29',notes:'Synthetic dated contract fixture',underlying_key:'issuer:UNDER',underlying_price:100,
   multiplier:100,maturity_date:'2026-12-31',option_type:'call',strike:100,exercise_style:'european',settlement:'cash',
   implied_volatility:.2,risk_free_rate:0,dividend_yield:0,premium_fully_paid:true,quote_basis:'per_unit',
   futures_price:100,market_value_basis:kind==='future'?'unsettled_pnl':'market_value',margin_posted:100,margin_in_cash:true,margin_account_id:'us1',...extra}};
 return item;
};
const derivativeContext=(security,held=false)=>{
 const c=simulationContext();c.accounts[0].initial_cash=1000;c.items=held?[security]:[];
 c.securities=[{symbol:security.holding.symbol,stock_market:'NASDAQ',security}];
 c.financial_funding={us1:{as_of:'2026-10-29',notes:'Synthetic financing',cash_status:'unknown'}};
 c.financial_selection={threshold_pct:20,horizon_days:365,loss_definition:'drawdown'};
 c.financial_revision='frozen-rev';return c;
};
const contractTrade=(security,extra={})=>trade({symbol:security.holding.symbol,quantity:1,...extra});
'''


def test_option_quote_basis_applies_multiplier_once_and_cash_preserves_equity():
    run_simulation(SETUP + r'''
for(const [basis,mark] of [['per_unit',2],['per_contract',200]]){
 const s=derivative('option',0,mark,{quote_basis:basis});const c=derivativeContext(s);
 const before=JSON.stringify(c),r=simulator.simulate(c,[contractTrade(s)],adapters);
 assert.equal(r.status,'ok',JSON.stringify(r));
 assert.equal(r.accounts[0].after.cash,800);assert.equal(r.accounts[0].after.netValue,1000);
 assert.equal(r.accounts[0].after.grossExposure,200);
 assert.equal(r.accounts[0].after.economicExposure,10000);
 assert.equal(r.trades[0].cashImpact,-200);assert.equal(r.trades[0].multiplier,100);
 assert.equal(r.total.after.risk.assessment.model,'financial-risk-assessment-v1');
 assert.equal(r.financialRevision,'frozen-rev');
 assert.deepEqual(r.financialSelection,c.financial_selection);
 assert.equal(JSON.stringify(c),before);
}
const s=derivative(),ctx=derivativeContext(s);
for(const quantity of [.5,1.1])assert.equal(simulator.simulate(ctx,[contractTrade(s,{quantity})],adapters).status,'invalid');
''')


def test_option_sale_short_and_cover_keep_contract_marks_and_cash_separate():
    run_simulation(SETUP + r'''
const s=derivative('option',2,2),ctx=derivativeContext(s,true);
let r=simulator.simulate(ctx,[contractTrade(s,{action:'SELL'})],adapters);
assert.equal(r.status,'ok');assert.equal(r.accounts[0].before.netValue,1400);
assert.equal(r.accounts[0].after.cash,1200);assert.equal(r.accounts[0].after.netValue,1400);
assert.equal(r.accounts[0].after.grossExposure,200);
const naked=derivative('option'),c=derivativeContext(naked);
r=simulator.simulate(c,[contractTrade(naked,{action:'SHORT',quantity:2}),contractTrade(naked,{id:'cover',quantity:1})],adapters);
assert.equal(r.status,'ok');assert.equal(r.accounts[0].after.cash,1200);
assert.equal(r.accounts[0].after.netValue,1000);assert.equal(r.accounts[0].after.shortExposure,200);
assert.equal(r.accounts[0].after.availableCash,null);
assert.equal(r.accounts[0].after.risk.assessment.securities[0].notional,-10000);
''')


def test_futures_opening_is_not_a_purchase_and_marks_execution_difference():
    run_simulation(SETUP + r'''
const s=derivative('future',0,0,{multiplier:10}),ctx=derivativeContext(s);
let r=simulator.simulate(ctx,[contractTrade(s,{quantity:2,fee:3})],adapters);
assert.equal(r.status,'ok',JSON.stringify(r));
assert.equal(r.accounts[0].after.cash,997);assert.equal(r.accounts[0].after.netValue,997);
assert.equal(r.accounts[0].after.grossExposure,0);assert.equal(r.accounts[0].after.economicExposure,2000);
assert.equal(r.trades[0].notional,2000);assert.equal(r.trades[0].cashImpact,-3);
r=simulator.simulate(ctx,[contractTrade(s,{quantity:2,priceInput:110})],adapters);
assert.equal(r.status,'ok');assert.equal(r.accounts[0].after.cash,1000);
assert.equal(r.accounts[0].after.netValue,800);
assert.equal(r.accounts[0].after.risk.assessment.net_equity,800);
''')


def test_future_closing_realizes_pnl_once_and_flip_uses_signed_contracts():
    run_simulation(SETUP + r'''
const s=derivative('future',2,50,{multiplier:10}),ctx=derivativeContext(s,true);
let r=simulator.simulate(ctx,[contractTrade(s,{action:'SELL',priceInput:110})],adapters);
assert.equal(r.status,'ok',JSON.stringify(r));assert.equal(r.accounts[0].before.netValue,1050);
assert.equal(r.accounts[0].after.cash,1125);assert.equal(r.accounts[0].after.netValue,1150);
assert.equal(r.trades[0].cashImpact,125);
const short=derivative('future',-2,50,{multiplier:10}),c=derivativeContext(short,true);
r=simulator.simulate(c,[contractTrade(short,{quantity:3,priceInput:90})],adapters);
assert.equal(r.status,'ok');assert.equal(r.trades[0].quantityAfter,1);
assert.equal(r.accounts[0].after.cash,1250);assert.equal(r.accounts[0].after.netValue,1350);
''')


def test_future_margin_is_not_a_loss_limit_or_an_invented_cash_asset():
    run_simulation(SETUP + r'''
const s=derivative('future',1,100,{multiplier:10,market_value_basis:'posted_margin',margin_posted:100,margin_in_cash:true});
let ctx=derivativeContext(s,true),r=simulator.simulate(ctx,[contractTrade(s)],adapters);
assert.equal(r.status,'ok',JSON.stringify(r));
assert.equal(r.accounts[0].before.netValue,1000);assert.equal(r.accounts[0].after.netValue,1000);
assert.equal(r.accounts[0].after.economicExposure,2000);
delete s.financial_risk.contract.margin_in_cash;
ctx=derivativeContext(s,true);r=simulator.simulate(ctx,[contractTrade(s)],adapters);
assert.equal(r.accounts[0].before.netValue,null);assert.equal(r.accounts[0].after.netValue,null);
s.financial_risk.contract.margin_in_cash=false;
ctx=derivativeContext(s,true);r=simulator.simulate(ctx,[contractTrade(s)],adapters);
assert.equal(r.accounts[0].before.netValue,1100);assert.equal(r.accounts[0].after.netValue,1100);
const close=simulator.simulate(ctx,[contractTrade(s,{action:'SELL'})],adapters);
assert.equal(close.status,'invalid');assert.equal(close.errors[0].reason,'collateral_unverified');
''')


def test_paid_option_sale_alternatives_use_whole_contracts_and_new_severity():
    scenario_js(r'''
globalThis.PortfolioFinancialRisk=require('./web/financial-risk.js');
const item=structuredClone(raw.items[0]);item.holding={...item.holding,symbol:'OPT',asset_class:'OPTION',quantity:4,market_value:800};
item.price_ranges={'1y':{current:2,current_date:'2026-11-12'}};
item.financial_risk={security_key:'OPT|NASDAQ|USD',contract:{kind:'option',as_of:'2026-11-12',notes:'Synthetic dated contract fixture',
 underlying_key:'issuer:UNDER',underlying_price:100,multiplier:100,maturity_date:'2027-01-31',option_type:'call',strike:100,
 exercise_style:'european',settlement:'cash',implied_volatility:.2,risk_free_rate:0,dividend_yield:0,premium_fully_paid:true,quote_basis:'per_unit',market_value_basis:'market_value'}};
raw.items=[item];
const original=JSON.stringify(raw),r=await engine.generate(raw,{calculate});
assert.equal(r.baseline.total.score,null,'legacy stress remains unavailable for options');
assert.equal(r.scenarios.length,1,JSON.stringify(r));
const s=r.scenarios[0];assert.equal(s.contractCount,true);assert.equal(s.unitPrice,200);assert.equal(s.quantity,2);
assert.equal(s.amount,400);assert.equal(s.cashAfter,400);
assert.equal(s.accountBefore.assessment.net_equity,800);assert.equal(s.accountAfter.assessment.net_equity,800);
assert.equal(s.accountBefore.assessment.severe.loss_pct,100);assert.equal(s.accountAfter.assessment.severe.loss_pct,50);
assert.ok(s.totalAfter.assessment.severe.loss_pct<s.totalBefore.assessment.severe.loss_pct);
assert.throws(()=>engine.project(raw,s,100,{calculate}),/invalid_contract_quantity/);
assert.equal(engine.project(raw,s,200,{calculate}).quantity,1);
assert.equal(engine.project(raw,s,0,{calculate}).improves,false);
assert.equal(JSON.stringify(raw),original);
''')


def test_cross_currency_derivatives_do_not_open_without_a_supported_quanto_model():
    run_simulation(SETUP + r'''
for(const kind of ['option','future']){
 const security=derivative(kind,0,kind==='future'?0:2,{underlying_currency:'EUR'});
 const ctx=derivativeContext(security),before=JSON.stringify(ctx);
 const result=simulator.simulate(ctx,[contractTrade(security)],adapters);
 assert.equal(result.status,'invalid');assert.equal(result.errors[0].reason,'unsupported_instrument');
 assert.equal(result.total,null);assert.equal(result.accounts.length,0);
 assert.equal(JSON.stringify(ctx),before);
}
''')
