"""Actual local source through current bridge versus simulator; ADD fixture.

The original pre-bridge failure is retained in registered-derivative-reproduction.json.
This runner now checks the explicitly declared current-only normalization path.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from dataclasses import asdict

ROOT=Path(__file__).resolve().parents[2]
os.environ["CONFIG_PATH"]=str(ROOT/"config.example.yaml")
os.environ["DATA_DIR"]=tempfile.mkdtemp(prefix="portfolio-derivative-qa-")
import sys
sys.path.insert(0,str(ROOT))
from app.local_portfolio import LocalPortfolioStore
from app.financial_risk import normalize_current_derivative

with tempfile.TemporaryDirectory(prefix="portfolio-serialized-option-") as temp:
    store=LocalPortfolioStore(Path(temp)/"qa.sqlite3")
    account=store.save_account({"type":"Investment","location":"USA","currency":"USD","initial_cash":1000,
        "account_id":"Synthetic option","persons":[{"name":"Synthetic QA","birth_date":"01/01/1990"}]})
    security=store.save_manual_security({"symbol":"QAOPT","name":"Synthetic listed option","stock_market":"MANUAL",
        "instrument_type":"OPTION","option_type":"CALL","underlying_symbol":"QAUNDERLYING","expiration_date":"2027-11-20",
        "strike_price":100,"contract_multiplier":100,"currency":"USD","location":"USA"})
    store.add_transaction({"account_db_id":account["id"],"security_id":security["id"],"action":"ADD","quantity":1,
        "price_input":5,"trade_date":"2026-11-20"})
    store.save_price({"symbol":"QAOPT","stock_market":"MANUAL","price_input":5,"price_date":"2026-11-20"})
    item=asdict(store.holdings()[0])
    item["stress_risk"]={"security_key":"QAOPT|MANUAL|USD","issuer_id":"issuer:underlying","issuer_identity_verified":True,
        "currency_exposures":{"USD":1},"parameters":{"instrument_kind":"option"}}
    item["financial_risk"]={"security_key":"QAOPT|MANUAL|USD","as_of":"2026-11-20","contract":{"kind":"option","as_of":"2026-11-20",
        "notes":"Independent known per-unit premium convention","verification_status":"user_entered","underlying_key":"issuer:underlying",
        "underlying_currency":"USD","underlying_price":100,"multiplier":100,"maturity_date":"2027-11-20","option_type":"call",
        "strike":100,"exercise_style":"european","settlement":"cash","implied_volatility":.2,"risk_free_rate":.03,
        "dividend_yield":0,"premium_fully_paid":True,"quote_basis":"per_unit","market_value_basis":"market_value"}}
    original_market_value=item["holding"]["market_value"]
    normalize_current_derivative(item)
    raw={"item":item,"account":account,"transactions":store.list_transactions(),"registry":security}
    script=r'''
const fs=require('node:fs'),risk=require('./web/financial-risk.js'),sim=require('./web/trade-simulator.js');
const raw=JSON.parse(fs.readFileSync(0,'utf8')),item=raw.item,asOf='2026-11-20T12:00:00Z';
const calc=(items,options)=>({assessment:risk.calculate(items,options)});
const dashboard=calc([item],{baseCurrency:'USD',asOf,cashAccounts:[{account_id:raw.account.id,currency:'USD',value:1000}]}).assessment;
const context={accounts:[raw.account],items:[item],transactions:raw.transactions,securities:[{symbol:'QAOPT',stock_market:'MANUAL',security:item}],base_currency:'USD',fx_quotes:[],calculated_at:asOf};
const simulation=sim.simulate(context,[{id:'buy',accountId:raw.account.id,symbol:'QAOPT',market:'MANUAL',action:'BUY',quantity:1,priceInput:'',fee:0}],{risk:calc,horizon:()=>1,derivative:()=>true});
process.stdout.write(JSON.stringify({dashboard:{market_value:item.holding.market_value,net_equity:dashboard.net_equity,severe:dashboard.severe.loss,notional:dashboard.securities[0].notional},simulator:{status:simulation.status,errors:simulation.errors,before:simulation.total?.before.netValue,after:simulation.total?.after.netValue,before_assessment:simulation.total?.before.risk?.assessment.net_equity},expected:{native_premium_value:500,ledger_cash:1000,net_equity:1500},raw}));
'''
    # Node's program and raw JSON use separate input channels.
    result=subprocess.run(["node","-e",script],input=json.dumps(raw),text=True,capture_output=True,cwd=ROOT,check=True)
    observed=json.loads(result.stdout)
    observed["original_recorded_market_value"]=original_market_value
    observed["verdict"]="pass" if observed["dashboard"]["net_equity"]==observed["simulator"]["before"]==1500 else "fail"
    (Path(__file__).parent/"registered-derivative-normalized.json").write_text(json.dumps(observed,indent=2))
    print(json.dumps({key:value for key,value in observed.items() if key!="raw"}))
    assert observed["verdict"]=="pass"
