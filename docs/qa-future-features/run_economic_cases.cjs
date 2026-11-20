/* Independent execution adapter. Expected formulas live in the frozen catalog.
 * No application result is used to set an expected value. */
"use strict";
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto"),zlib=require("node:zlib");
const root=path.resolve(__dirname,"../.."),api=require(path.join(root,"web/financial-risk.js"));
const catalog=JSON.parse(fs.readFileSync(path.join(__dirname,"catalog.json"),"utf8"));
const engineSha=crypto.createHash("sha256").update(fs.readFileSync(path.join(root,"web/financial-risk.js"))).digest("hex");
const clone=x=>JSON.parse(JSON.stringify(x));
const selection={threshold_pct:20,horizon_days:365,loss_definition:"drawdown"};
function prices(pattern,cutoff) {
  const end=Date.parse(cutoff+"T00:00:00Z"),n=120;
  return Array.from({length:n},(_,i)=>({date:new Date(end-(n-1-i)*86400000).toISOString().slice(0,10),close:pattern[i%pattern.length]}));
}
function wire(row,raw) {
  const fields={holding:{symbol:row.key,account_id:row.account,currency:row.currency,asset_class:row.kind.toUpperCase(),
      quantity:row.quantity,market_value:row.market_value,price:row.price,sector:row.sector},
    stress_risk:{security_key:row.key,issuer_id:row.issuer,issuer_identity_verified:Boolean(row.issuer),
      currency_exposures:{[row.currency]:1},country_code:row.country,parameters:{instrument_kind:row.kind,duration:row.duration},
      credit_rating:row.credit_rating},
    financial_risk:{security_key:row.key,company:row.company,contract:row.contract},
    price_ranges:{"1d":{current:row.price,current_date:raw.as_of}},_qa_fx:row.fx_to_base ?? 1};
  if(row.look_through) {
    fields.stress_risk.lookthrough_verified=true;
    fields.stress_risk.lookthrough=row.look_through.map((child,i)=>({weight:child.weight,item:wire({...row,...child,key:`${row.key}:L${i}`,market_value:row.market_value*child.weight,look_through:undefined},raw)}));
  }
  if(raw.history_path) fields.financial_risk.history={source:"Synthetic independent raw prices",basis:"close",prices:prices(raw.history_path,raw.as_of)};
  return fields;
}
function run(raw) {
  const items=raw.holdings.map(row=>wire(row,raw));
  const options={asOf:raw.as_of,baseCurrency:raw.base_currency,
    normalizeField:(item,field)=>typeof item.holding[field]==="number"?item.holding[field]*(item._qa_fx ?? 1):null,
    cashAccounts:raw.cash.map(c=>({account_id:c.account,currency:c.currency,value:c.value*(c.fx_to_base ?? 1)})),
    funding:raw.funding || {},selection:raw.history_path?{...selection,horizon_days:3}:selection};
  const total=api.calculate(items,options),accounts={};
  for(const account of new Set([...items.map(i=>i.holding.account_id),...raw.cash.map(c=>c.account)])) {
    accounts[account]=api.calculate(items.filter(i=>i.holding.account_id===account),{...options,cashAccounts:options.cashAccounts.filter(c=>c.account_id===account)});
  }
  return {total,accounts,security:total.securities};
}
function near(actual,expected,label,failures,tol=1e-7) {
  if(typeof actual!=="number" || !Number.isFinite(actual) || Math.abs(actual-expected)>tol*Math.max(1,Math.abs(expected)))
    failures.push(`${label}: expected ${expected}; actual ${JSON.stringify(actual)}`);
}
function insist(condition,message,failures) {if(!condition)failures.push(message);}
function exposure(output,dimension,key) {return output.exposures?.[dimension]?.find(row=>row.key===key)?.value ?? 0;}
function issuerLoss(output,issuer) {
  const row=output.severe.scenarios.find(row=>row.name===`issuer_near_total:${issuer}`);
  return row?row.loss:exposure(output,"issuers",issuer)===0?0:null;
}
function pathOracle(pattern) {
  const values=Array.from({length:120},(_,i)=>pattern[i%pattern.length]),losses=[];
  for(let i=0;i+3<values.length;i++)losses.push(Math.max(0,...values.slice(i+1,i+4).map(p=>100*(1-p/values[i]))));
  const sorted=losses.slice().sort((a,b)=>a-b),mass=sorted.length/20,whole=Math.floor(mass),desc=sorted.slice().reverse();
  return {losses,var:sorted[Math.ceil(.95*sorted.length)-1],es:(desc.slice(0,whole).reduce((a,b)=>a+b,0)+(mass-whole)*desc[whole])/mass,
    event_count:losses.filter(x=>x+1e-10>=20).length};
}
function checks(c,b,p) {
  const o=c.oracle,f=[],bt=b.total,pt=p.total,aux={};
  insist(bt.model===api.MODEL && pt.model===api.MODEL,"Live model identifier missing or inconsistent",f);
  insist(bt.as_of===c.cutoff && pt.as_of===c.cutoff,"Frozen date changed",f);
  insist(bt.historical.probability===null && pt.historical.probability===null,"Synthetic history was reported as predictive probability",f);
  const e=o.projected_equity ?? o.equity;
  if(e!==undefined)near(pt.net_equity,e,"projected total equity",f);
  if(o.baseline_equity!==undefined)near(bt.net_equity,o.baseline_equity,"baseline total equity",f);
  for(const [name,result] of [["baseline",b],["projected",p]]) {
    const raw=c[name];
    for(const [account,a] of Object.entries(result.accounts)) {
      const expected=raw.holdings.filter(x=>x.account===account).reduce((v,x)=>v+x.market_value*(x.fx_to_base ?? 1),0)
        +raw.cash.filter(x=>x.account===account).reduce((v,x)=>v+x.value*(x.fx_to_base ?? 1),0);
      near(a.net_equity,expected,`${name} account ${account} reconciled equity`,f);
    }
    for(const s of result.security) {
      const rawSecurity=raw.holdings.find(x=>x.key===s.security_key);
      insist(Boolean(rawSecurity),`${name} security identity missing ${s.security_key}`,f);
      if(rawSecurity)near(s.market_value,rawSecurity.market_value*(rawSecurity.fx_to_base ?? 1),`${name} ${s.security_key} money`,f);
      insist(!Object.hasOwn(s.company,"score"),`${name} company score invented`,f);
    }
  }
  if(o.type==="equity" || o.type==="debt") {
    if(o.baseline_issuer_loss!==undefined)near(issuerLoss(bt,o.baseline_issuer || c.baseline.holdings[0]?.issuer || o.issuer),o.baseline_issuer_loss,"baseline issuer loss",f);
    near(issuerLoss(pt,o.issuer),o.projected_issuer_loss,"projected issuer loss",f);
    if(o.projected_largest_issuer!==undefined)near(Math.max(0,...pt.exposures.issuers.map(x=>x.value)),o.projected_largest_issuer,"largest legal issuer exposure",f);
    if(o.common_market_loss!==undefined)near(pt.severe.scenarios.find(x=>x.name==="market_down")?.loss,o.common_market_loss,"joint common market loss",f);
    if(o.type==="debt") {
      const funding=pt.funding.find(x=>x.account_id==="a");
      near(funding?.negative_cash,o.debt,"visible negative ledger cash",f);
      near(funding?.confirmed_borrowing,o.debt,"confirmed borrowing",f);
      near(funding?.annual_interest,o.annual_interest,"annual borrowing interest",f);
      near(pt.severe.scenarios.find(x=>x.name===`issuer_near_total:${o.issuer}`)?.loss_pct,o.projected_issuer_loss,"uncapped loss percent on E100",f);
    }
  } else if(o.type==="exposure") {
    near(exposure(bt,o.dimension,o.key),o.baseline,"baseline supported exposure",f);
    near(exposure(pt,o.dimension,o.key),o.projected,"projected supported exposure",f);
  } else if(o.type==="ringfence") {
    near(p.accounts[o.account].net_equity,o.account_equity,"ringfenced account equity",f);
    near(pt.funding.find(x=>x.account_id===o.account)?.negative_cash,o.negative_cash,"funding deficit survives other cash",f);
    insist(pt.funding.find(x=>x.account_id===o.account)?.transferable!==true,"Transfer access invented",f);
  } else if(o.type==="fx") {
    near(exposure(pt,"currencies",o.currency),o.local_value*o.fx,"economic FX exposure",f);
    near(pt.securities[0]?.market_value,o.local_value*o.fx,"once-only FX conversion",f);
  } else if(o.type==="fund") {
    near(exposure(pt,"issuers",o.issuer),o.projected_issuer,"overlapping fund and direct issuer",f);
    near(exposure(pt,"issuers",o.manager),0,"fund manager not underlying issuer",f);
    insist(bt.gaps.some(x=>x.code==="fund_lookthrough"),"Unverified baseline fund holdings were not unknown",f);
  } else if(o.type==="instrument") {
    insist(pt.securities[0]?.kind===o.kind,"Instrument classification changed",f);
    insist(pt.severe.status==="incomplete" || pt.securities[0]?.gaps?.length>0,"Unproven bond cash flows were presented as complete",f);
  } else if(o.type==="company") {
    for(const [key,value] of Object.entries(o.expected))near(pt.securities[0]?.company?.ratios?.[key],value,`company ${key}`,f);
  } else if(o.type==="company_eligibility") {
    insist(Boolean(Object.keys(pt.securities[0]?.company?.metrics || {}).length)===o.eligible,`Publication eligibility expected ${o.eligible}`,f);
  } else if(o.type==="specialized") {
    insist(pt.securities[0]?.company?.specialized===true,`Financial-business evidence must use specialized dimensions for ${o.sector}`,f);
    insist(pt.securities[0]?.company?.status==="insufficient","Missing specialized evidence cannot imply safety",f);
  } else if(o.type==="historical_statistics") {
    const stats=api.historicalStatistics(c.projected.historical_samples,selection,100);aux.statistics=stats;
    near(stats.var,o.var,"descriptive historical VaR",f);near(stats.expected_shortfall,o.expected_shortfall,"fractional-tail ES",f);
    near(stats.sample_count,o.sample_count,"historical sample count",f);
    // Insufficient samples can withhold occurrence frequency while retaining raw
    // descriptive losses; they must never create a calibrated probability.
    insist(stats.probability===null,"Historical observations became predictive probability",f);
  } else if(o.type==="historical_path") {
    const expected=pathOracle(c.projected.history_path);aux.independent_path_oracle=expected;
    near(pt.historical.var,expected.var,"path VaR",f);near(pt.historical.expected_shortfall,expected.es,"path ES",f);
    near(pt.historical.event_count,expected.event_count,"path threshold count from initial level",f);
    near(pt.historical.sample_count,expected.losses.length,"path joint sample count",f);
    insist(pt.historical.loss_definition==="drawdown" && pt.historical.horizon_days===3,"Path event semantics were not retained",f);
  } else if(o.type==="contract") {
    const pnl=api.repriceContract(o.terms,o.quantity,o.spot,c.cutoff,o.mark);aux.contract_pnl=pnl;
    near(pnl,o.pnl,"contractual P&L",f);
    if(o.notional!==undefined)near(pt.securities[0]?.notional,o.notional,"signed futures economic notional",f);
    if(o.margin!==undefined)near(pt.securities[0]?.margin_posted,o.margin,"margin separate from notional",f);
  } else if(o.type==="hedge") {
    const option=api.repriceContract(o.terms,o.quantity,o.spot,c.cutoff,o.mark);
    aux.option_pnl=option;aux.joint_pnl=option===null?null:option+o.stock_quantity*(o.spot-o.stock_mark);
    near(aux.joint_pnl,o.expected_joint_pnl,"protective put joint P&L",f);
    near(pt.net_equity,bt.net_equity,"protective-put purchase conserves equity",f);
    if(o.spot<90)insist(aux.joint_pnl>=-1300-1e-8,"Protective put exceeded contractual downside at expiry",f);
  } else if(o.type==="spread") {
    aux.long_pnl=api.repriceContract(o.low,1,o.spot,c.cutoff,5);aux.short_pnl=api.repriceContract(o.high,-1,o.spot,c.cutoff,2);
    aux.joint_pnl=aux.long_pnl===null || aux.short_pnl===null?null:aux.long_pnl+aux.short_pnl;
    near(aux.joint_pnl,o.expected_joint_pnl,"vertical spread joint P&L",f);
    insist(aux.joint_pnl>=-300-1e-8 && aux.joint_pnl<=700+1e-8,"Spread risk exceeds contractual range",f);
    near(pt.net_equity,bt.net_equity,"short spread proceeds conserve equity",f);
  } else if(o.type==="unsupported") {
    const row=c.projected.holdings[0];aux.contract_pnl=api.repriceContract(row.contract,row.quantity,50,c.cutoff,row.price);
    insist(aux.contract_pnl===null,`Missing ${o.missing} produced a fabricated payoff`,f);
    insist(pt.securities[0]?.contract_status==="unavailable" || pt.severe.status==="incomplete",`Missing ${o.missing} was presented as supported`,f);
  }
  return {failures:f,auxiliary:aux};
}
const results=catalog.cases.map(c=>{try {
  const baseline=run(clone(c.baseline)),projected=run(clone(c.projected)),check=checks(c,baseline,projected);
  return {id:c.id,purpose:c.purpose,model:api.MODEL,cutoff:c.cutoff,units:c.units,engine_sha256:engineSha,...check,
    verdict:check.failures.length?"fail":"pass",baseline,projected};
} catch(error) {return {id:c.id,verdict:"fail",failures:[error.stack],engine_sha256:engineSha};}});
if(process.argv.includes("--retain")) {
  const artifact={catalog_sha256:crypto.createHash("sha256").update(fs.readFileSync(path.join(__dirname,"catalog.json"))).digest("hex"),engine_sha256:engineSha,results};
  fs.writeFileSync(path.join(__dirname,"economic-results.json.gz"),zlib.gzipSync(JSON.stringify(artifact),{level:9}));
  fs.writeFileSync(path.join(__dirname,"economic-summary.json"),JSON.stringify({...artifact,results:results.map(row=>({id:row.id,purpose:row.purpose,model:row.model,cutoff:row.cutoff,units:row.units,
    verdict:row.verdict,failures:row.failures,auxiliary:row.auxiliary,baseline:{net_equity:row.baseline?.total.net_equity,severe_loss:row.baseline?.total.severe.loss,severe_loss_pct:row.baseline?.total.severe.loss_pct},
    projected:{net_equity:row.projected?.total.net_equity,severe_loss:row.projected?.total.severe.loss,severe_loss_pct:row.projected?.total.severe.loss_pct}}))},null,2));
}
process.stdout.write(JSON.stringify(results));
