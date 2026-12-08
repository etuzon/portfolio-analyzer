/* Dimensional financial assessment. Scenario assumptions are not probabilities.
 * Pure calculations shared by the dashboard and frozen what-if projections.
 */
(function (root, factory) {
  const api = Object.freeze(factory());
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.PortfolioFinancialRisk = api;
})(typeof globalThis === "object" ? globalThis : this, function () {
  "use strict";
  const MODEL = "financial-risk-assessment-v1";
  const DEFAULT_SELECTION = Object.freeze({threshold_pct:20,horizon_days:365,loss_definition:"drawdown"});
  const finite = value => typeof value === "number" && Number.isFinite(value);
  const sum = values => values.reduce((a,b) => a+b,0);
  const upper = value => String(value || "").trim().toUpperCase();
  const day = value => {
    if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}(?:T.*)?$/.test(value)) return null;
    const number = Date.parse(value.slice(0,10)+"T00:00:00Z");
    return Number.isFinite(number) && new Date(number).toISOString().slice(0,10) === value.slice(0,10) ? number/86400000 : null;
  };
  const eligible = (evidence,asOf,maxAge=550) => {
    const stamp=day(evidence?.as_of), cutoff=day(asOf);
    return stamp!==null && cutoff!==null && stamp<=cutoff && cutoff-stamp<=maxAge
      && Boolean(evidence.source_url || evidence.notes || evidence.source);
  };
  function nominalBondDuration(parameters, asOf) {
    if (parameters.plain_nominal_noncallable !== true) return null;
    const valuationDay = day(asOf);
    if (valuationDay === null) return null;
    if (parameters.pricing_model === "zero_coupon_continuous" && parameters.zero_coupon_confirmed === true) {
      const maturity = day(parameters.maturity_date);
      return maturity !== null && maturity > valuationDay ? (maturity - valuationDay) / 365.25 : null;
    }
    if (parameters.pricing_model !== "cashflows_continuous" || !Array.isArray(parameters.cashflows)
        || !finite(parameters.continuous_yield) || !eligible({as_of:parameters.as_of, notes:"dated yield"}, asOf, 7)) return null;
    const flows = parameters.cashflows.map(flow => ({time:(day(flow.date) - valuationDay) / 365.25, amount:flow.amount}));
    if (!flows.length || flows.some(flow => !finite(flow.time) || flow.time <= 0 || !finite(flow.amount) || flow.amount <= 0)) return null;
    const discounted = flows.map(flow => flow.amount * Math.exp(-parameters.continuous_yield * flow.time));
    const pv = sum(discounted);
    return pv > 0 && finite(pv) ? sum(flows.map((flow, index) => flow.time * discounted[index])) / pv : null;
  }
  function companyAssessment(company,asOf) {
    const c=company || {}, m=c.metrics || {}, gaps=[], ratios={};
    const fiscal=day(c.fiscal_date), filing=day(c.filing_date), start=day(c.period_start), cutoff=day(asOf);
    const valid=eligible(c,asOf) && fiscal!==null && filing!==null && start!==null && cutoff!==null
      && filing<=cutoff && fiscal<=filing && fiscal>=start && fiscal-start+1>=335 && fiscal-start+1<=395
      && cutoff-fiscal<=550 && /^[A-Z]{3}$/.test(c.currency || "");
    if (!valid) gaps.push("company_report");
    if(![c.sector,c.industry].some(value=>typeof value==="string" && value.trim() && !/^(unknown|n\/?a|not available)$/i.test(value.trim())))gaps.push("company_classification");
    const specialized=/bank|insur|financial|capital markets|consumer finance|reit|real estate investment trust/i.test(`${c.sector || ""} ${c.industry || ""}`);
    if (valid && !specialized) {
      const calc=(key,fields,fn) => {
        if (fields.every(field=>finite(m[field]))) {
          const value=fn(); ratios[key]=finite(value)?value:null;
        } else ratios[key]=null;
        if (ratios[key]===null) gaps.push(key);
      };
      calc("interest_coverage",["operating_income","interest_expense"],()=>m.interest_expense>0?m.operating_income/m.interest_expense:null);
      calc("current_ratio",["current_assets","current_liabilities"],()=>m.current_assets>=0 && m.current_liabilities>0?m.current_assets/m.current_liabilities:null);
      calc("free_cash_flow",["operating_cash_flow","capital_expenditures"],()=>m.operating_cash_flow-Math.abs(m.capital_expenditures));
      calc("net_margin_pct",["net_income","revenue"],()=>m.revenue>0?100*m.net_income/m.revenue:null);
      ratios.fcf_margin_pct=finite(ratios.free_cash_flow) && finite(m.revenue) && m.revenue>0?100*ratios.free_cash_flow/m.revenue:null;
      calc("net_debt",["total_debt","cash"],()=>m.total_debt>=0 && m.cash>=0?m.total_debt-m.cash:null);
      calc("refinancing_gap",["debt_due_12m","cash","committed_facilities"],()=>[m.debt_due_12m,m.cash,m.committed_facilities].every(x=>x>=0)?Math.max(0,m.debt_due_12m-m.cash-m.committed_facilities):null);
    }
    if (specialized) {
      const required=/bank/i.test(`${c.sector || ""} ${c.industry || ""}`)?["cet1_ratio","liquidity_coverage_ratio","nonperforming_assets_ratio","net_interest_margin"]
        :/insur/i.test(`${c.sector || ""} ${c.industry || ""}`)?["solvency_ratio","combined_ratio","regulated_capital","technical_reserves"]
        :/reit|real estate investment trust/i.test(`${c.sector || ""} ${c.industry || ""}`)?["ffo","debt_to_ebitda","occupancy_rate","unencumbered_assets"]:[];
      if (!valid || !required.length || required.some(key=>!finite(c.specialized?.[key]))) gaps.push("specialized_financial_model");
    }
    const disclosures=valid && Array.isArray(c.business_exposures)?c.business_exposures.filter(row=>row && row.key && row.dimension && finite(row.weight) && row.weight>=0 && row.weight<=1):[];
    if (!disclosures.length) gaps.push("business_concentration");
    return {status:!gaps.length?"ok":"insufficient",specialized,ratios,metrics:valid?{...m}:{},
      business_exposures:disclosures,specialized_metrics:valid && specialized?c.specialized || {}:{},
      fiscal_date:c.fiscal_date || null,filing_date:c.filing_date || null,currency:c.currency || null,
      source_url:c.source_url || null,as_of:c.as_of || null,verification_status:c.verification_status || "unknown",gaps};
  }
  function normalCdf(x) {
    const z=Math.abs(x),t=1/(1+.2316419*z);
    const tail=.3989422804014327*Math.exp(-z*z/2)*t*(.319381530+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))));
    return x>=0?1-tail:tail;
  }
  function optionPrice(c,spot,asOf,volatility=c.implied_volatility) {
    if (!finite(spot) || spot<0 || !finite(c.strike) || c.strike<0 || !["call","put"].includes(c.option_type)) return null;
    const maturity=day(c.maturity_date),now=day(asOf);
    if (maturity===null || now===null) return null;
    const sign=c.option_type==="call"?1:-1;
    const intrinsic=s=>Math.max(0,sign*(s-c.strike));
    if (maturity<now) return null;
    if (maturity===now) return intrinsic(spot);
    if (!finite(volatility) || volatility<0 || !finite(c.risk_free_rate) || !finite(c.dividend_yield)
      || !["european","american"].includes(c.exercise_style)) return null;
    const time=(maturity-now)/365.25,r=c.risk_free_rate,q=c.dividend_yield;
    if (spot===0) return c.option_type==="call"?0:c.strike*Math.max(c.exercise_style==="american"?1:0,Math.exp(-r*time));
    if (volatility===0) return c.exercise_style==="american"?null:Math.max(0,sign*(spot*Math.exp(-q*time)-c.strike*Math.exp(-r*time)));
    if (c.exercise_style==="european") {
      if (c.strike===0) return c.option_type==="call"?spot*Math.exp(-q*time):0;
      const st=volatility*Math.sqrt(time),d1=(Math.log(spot/c.strike)+(r-q+volatility*volatility/2)*time)/st,d2=d1-st;
      return Math.max(0,sign*(spot*Math.exp(-q*time)*normalCdf(sign*d1)-c.strike*Math.exp(-r*time)*normalCdf(sign*d2)));
    }
    // Cox-Ross-Rubinstein tree, including early exercise, with fixed 160 steps.
    const steps=160,dt=time/steps,u=Math.exp(volatility*Math.sqrt(dt)),d=1/u,p=(Math.exp((r-q)*dt)-d)/(u-d);
    if (!(p>=0 && p<=1)) return null;
    const discount=Math.exp(-r*dt),values=Array.from({length:steps+1},(_,j)=>intrinsic(spot*u**j*d**(steps-j)));
    for(let n=steps-1;n>=0;n--) for(let j=0;j<=n;j++) values[j]=Math.max(intrinsic(spot*u**j*d**(n-j)),discount*(p*values[j+1]+(1-p)*values[j]));
    return finite(values[0])?values[0]:null;
  }
  function repriceContract(contract,quantity,shockedUnderlying,asOf,mark=null,volatility=contract?.implied_volatility) {
    const c=contract || {};
    if (!finite(quantity) || !finite(c.multiplier) || c.multiplier<=0 || !finite(c.underlying_price) || c.underlying_price<=0
        || !finite(shockedUnderlying) || shockedUnderlying<0 || !c.underlying_key || !["cash","physical"].includes(c.settlement)) return null;
    if (c.kind==="future") {
      if (!finite(c.futures_price) || c.futures_price<=0 || day(c.maturity_date)===null || day(c.maturity_date)<day(asOf) || !["market_value","unsettled_pnl","posted_margin"].includes(c.market_value_basis)) return null;
      return quantity*c.multiplier*(c.futures_price*(shockedUnderlying/c.underlying_price)-c.futures_price);
    }
    if (c.kind!=="option" || !["call","put"].includes(c.option_type) || !["european","american"].includes(c.exercise_style)
      || !["per_unit","per_contract"].includes(c.quote_basis) || c.market_value_basis!=="market_value") return null;
    const price=optionPrice(c,shockedUnderlying,asOf,volatility);
    if (price===null || !finite(mark) || mark<0) return null;
    if(day(c.maturity_date)===day(asOf))return quantity*c.multiplier*(price-mark);
    const baseline=optionPrice(c,c.underlying_price,asOf,c.implied_volatility);
    if(baseline===null)return null;
    return quantity*c.multiplier*(Math.max(0,mark+price-baseline)-mark);
  }
  function historicalStatistics(samples,selection=DEFAULT_SELECTION,equity=null) {
    const config=selection || {},base={status:"unavailable",reason:"history_missing",confidence:.95,
      horizon_days:config.horizon_days,loss_definition:config.loss_definition,threshold_pct:config.threshold_pct,
      sample_count:0,from:null,to:null,var:null,expected_shortfall:null,var_pct:null,expected_shortfall_pct:null,
      event_frequency_pct:null,event_count:null,probability:null,gaps:[],overlapping:true};
    if (!Number.isInteger(config.horizon_days) || config.horizon_days<1 || config.horizon_days>1827
        || !finite(config.threshold_pct) || config.threshold_pct<=0 || !["terminal","drawdown"].includes(config.loss_definition)) return {...base,reason:"selection_required"};
    if (!Array.isArray(samples) || samples.some(row=>!finite(typeof row==="number"?row:row?.loss))) return {...base,reason:"invalid_history"};
    base.sample_count=samples.length;
    if (!samples.length) return {...base,reason:"insufficient_history"};
    const ordered=samples.map(row=>typeof row==="number"?row:row.loss).sort((a,b)=>a-b),n=ordered.length;
    const rawVar=ordered[Math.ceil(.95*n)-1],tail=n/20,whole=Math.floor(tail),desc=ordered.slice().reverse();
    const rawEs=(sum(desc.slice(0,whole))+(tail-whole)*(desc[whole] || 0))/tail;
    const events=equity>0?ordered.filter(loss=>loss/equity*100+1e-10>=config.threshold_pct).length:null;
    return {...base,status:n>=100?"ok":"insufficient",reason:n>=100?null:"insufficient_history",raw_var:rawVar,raw_expected_shortfall:rawEs,var:Math.max(0,rawVar),expected_shortfall:Math.max(0,rawEs),
      var_pct:equity>0?100*Math.max(0,rawVar)/equity:null,expected_shortfall_pct:equity>0?100*Math.max(0,rawEs)/equity:null,
      event_count:n>=100?events:null,event_frequency_pct:n<100 || events===null?null:100*events/n,
      from:samples[0]?.from || null,to:samples[n-1]?.to || null};
  }
  const DERIVATIVE_SUBTYPES=["OPTION","FUTURE","STOCK_OPTION","EMPLOYEE_STOCK_OPTION","DERIVATIVE"];
  const derivativeSubtype=item=>DERIVATIVE_SUBTYPES.includes(upper(item?.holding?.asset_sub_class));
  const ordinaryShares=item=>["EQUITY","STOCK","RSU"].includes(upper(item?.holding?.asset_class)) && !derivativeSubtype(item);
  function instrumentKind(item) {
    const asset=upper(item?.holding?.asset_class),subtype=upper(item?.holding?.asset_sub_class);
    // Stale modelling metadata must not turn an ordinary share into a bond.
    // Explicit derivative registrations retain their separate applicability.
    if(ordinaryShares(item))return "equity";
    if(["STOCK_OPTION","EMPLOYEE_STOCK_OPTION"].includes(subtype))return "unknown";
    const declared=item?.financial_risk?.contract?.kind || item?.stress_risk?.parameters?.instrument_kind || item?.stress_risk?.instrument_kind;
    if(derivativeSubtype(item))return ["option","future"].includes(declared)?declared:({OPTION:"option",FUTURE:"future"}[subtype] || "unknown");
    return declared || ({ETF:"fund",MUTUALFUND:"fund",BOND:"bond",OPTION:"option",FUTURE:"future"}[asset] || "unknown");
  }
  function fieldStatus(kind,field,value,item) {
    if(ordinaryShares(item) || upper(item?.holding?.asset_class)==="PRIVATE_STOCK" && !derivativeSubtype(item))return "not_applicable";
    if(derivativeSubtype(item) && field==="duration")return "not_applicable";
    const applies=field==="notional"?["option","future"].includes(kind):["bond","corporate_bond","sovereign_bond"].includes(kind);
    if(applies)return finite(value)?"available":"unknown";
    if(derivativeSubtype(item))return "unknown";
    const known=field==="notional"?["equity","fund","bond","corporate_bond","sovereign_bond","cash_like"]:["equity","cash_like","option","future"];
    return known.includes(kind)?"not_applicable":"unknown";
  }
  function creditResearch(item,kind,asOf) {
    const saved=item?.stress_risk?.credit_research || {},cutoff=day(asOf);
    const known=new Set(["not_checked","completed_no_rating","partial","unavailable","rated","unrated","withdrawn","conflicting","stale","wrong_scope"]);
    const agencies=["moodys","sp","fitch"].map(agency=>{
      const original=(Array.isArray(saved.agencies)?saved.agencies:[]).find(row=>row?.agency===agency) || {};
      const checked=day(original.checked_at),dated=checked!==null && cutoff!==null && checked<=cutoff;
      const status=typeof original.status==="string"?original.status:"not_checked";
      const completion=dated && original.research_status==="completed_no_rating" && original.reason_code==="no_rating_found"
        && ["unavailable","not_found"].includes(status);
      return {...original,agency,status,research_status:completion?"completed_no_rating":dated && ["completed","unavailable"].includes(original.research_status)?original.research_status:"not_checked",
        checked_at:dated?original.checked_at:null,research_stale:original.research_stale===true};
    });
    let status=known.has(saved.status)?saved.status:"not_checked";
    const negative=agencies.every(row=>row.research_status==="completed_no_rating" && !row.research_stale);
    if(status==="completed_no_rating" && !negative)status=agencies.some(row=>row.checked_at)?"partial":"not_checked";
    const dates=agencies.map(row=>row.checked_at).filter(Boolean).sort();
    return {status,checked_at:dates.at(-1) || null,agencies,
      research_stale:agencies.some(row=>row.research_stale),
      applicability:["bond","corporate_bond","sovereign_bond"].includes(kind)?"required":kind==="equity"?"optional":kind==="fund"?"lookthrough_required":"not_modeled"};
  }
  function calculate(items,options={}) {
    const asOf=String(options.asOf || new Date().toISOString()).slice(0,10),base=upper(options.baseCurrency || options.base_currency);
    const sourceUnknown=Array.isArray(options.sourceIssues) && options.sourceIssues.length>0;
    const normalize=options.normalizeField || ((item,name)=>item.holding?.[name]),gaps=[],securities=[],leaves=[],valuationStates=new Map(),collateralAssets=[];
    const cash=Array.isArray(options.cashAccounts)?options.cashAccounts:[{account_id:"",currency:options.cashCurrency || base,value:options.cash ?? 0}];
    // Independent registered liabilities are not a second copy of negative cash.
    // All supplied amounts are reporting-currency values; currency tags retain
    // the obligation's native denomination for joint FX shocks/history.
    const loanAccounts=Array.isArray(options.loanAccounts)?options.loanAccounts:[];
    const loansKnown=loanAccounts.every(row=>row.complete===true && finite(row.value) && row.value>=0
      && (row.value===0 || /^[A-Z]{3}$/.test(row.currency || "")));
    const recordedLoans=loansKnown?sum(loanAccounts.map(row=>row.value)):null;
    const loanCash=loanAccounts.filter(row=>row.complete===true && finite(row.value) && row.value>=0)
      .map(row=>({...row,value:-row.value}));
    const gap=(code,item)=>{const row={code,security_key:item?.financial_risk?.security_key || item?.stress_risk?.security_key || "",symbol:item?.holding?.symbol || ""};if(!gaps.some(g=>g.code===row.code && g.security_key===row.security_key && g.symbol===row.symbol))gaps.push(row);};
    const kinds=instrumentKind;
    function economicFx(item,kind,contract) {
      const h=item.holding || {},m=item.stress_risk || {};
      if(["bond","corporate_bond","sovereign_bond","cash_like"].includes(kind))return h.currency?{[h.currency]:1}:null;
      let raw=m.currency_exposures || m.parameters?.currency_exposures || item.exposure_profile?.currency_exposures;
      if(Array.isArray(raw)) {
        const mapped={};for(const row of raw){const weight=row.weight ?? (finite(row.percent)?row.percent/100:null);if(!row.currency || !finite(weight) || weight<0 || weight>1)return null;mapped[row.currency]=(mapped[row.currency] || 0)+weight;}raw=mapped;
      }
      const valid=raw && typeof raw==="object" && Object.keys(raw).length && Object.values(raw).every(w=>finite(w) && w>=0 && w<=1) && Math.abs(sum(Object.values(raw))-1)<1e-8;
      if(["option","future"].includes(kind)) {
        if(contract.underlying_currency && contract.underlying_currency!==h.currency)return null;
        if(valid && (Object.keys(raw).length!==1 || raw[h.currency]!==1))return null;
        return contract.underlying_currency===h.currency || valid?{[h.currency]:1}:null;
      }
      return valid?raw:null;
    }
    const identityItems=[],strongByName=new Map(),jurisdictions=new Map();
    function collectIdentity(item,depth=0) {
      if(depth>3)return;identityItems.push(item);
      const m=item.stress_risk || {},id=String(m.issuer_id || ""),name=m.issuer_name_key;
      if(m.issuer_identity_verified===true && name) {
        if(!strongByName.has(name))strongByName.set(name,new Set());
        if(/^sec:\d+$/.test(id))strongByName.get(name).add(`sec:${id.slice(4).replace(/^0+(?=\d)/,"")}`);
        if(!jurisdictions.has(name))jurisdictions.set(name,new Set());
        if(m.issuer_legal_jurisdiction)jurisdictions.get(name).add(upper(m.issuer_legal_jurisdiction));
      }
      for(const c of m.lookthrough || m.fund_components || m.parameters?.fund_components || [])if(c && typeof c==="object")collectIdentity(c.item || {stress_risk:c.stress_risk || c},depth+1);
    }
    for(const item of items || [])collectIdentity(item);
    function canonicalIssuer(item) {
      const m=item.stress_risk || {};if(m.issuer_identity_verified!==true || !m.issuer_id)return null;
      const id=String(m.issuer_id),name=m.issuer_name_key;
      if(/^sec:\d+$/.test(id))return `sec:${id.slice(4).replace(/^0+(?=\d)/,"")}`;
      if(name && [name,`issuer:${name}`].includes(id)) {
        const ids=strongByName.get(name),places=jurisdictions.get(name);
        if(ids?.size>1 || places?.size>1)return null;
        return ids?.size===1?[...ids][0]:name;
      }
      return id;
    }
    const issuerBySecurity=new Map(identityItems.map(i=>[i.financial_risk?.security_key || i.stress_risk?.security_key,canonicalIssuer(i)]).filter(([key,id])=>key && id));
    function addLeaf(item,value,parent,depth=0) {
      const h=item.holding || {},m=item.stress_risk || {},e=item.financial_risk || {},kind=kinds(item),contract=e.contract || {};
      if (kind==="fund") {
        const children=m.lookthrough || m.fund_components || m.parameters?.fund_components;
        if (depth>3 || m.lookthrough_verified!==true || !Array.isArray(children) || !children.length
            || children.some(c=>!finite(c.weight ?? (finite(c.share_pct)?c.share_pct/100:null)) || (c.weight ?? c.share_pct/100)<0)
            || Math.abs(sum(children.map(c=>c.weight ?? c.share_pct/100))-1)>1e-8) {gap("fund_lookthrough",parent);leaves.push({item,parent,value,kind,issuer:null});return;}
        for (const child of children) {
          const childItem=child.item || {holding:{...h,symbol:child.symbol,asset_class:child.asset_class,currency:child.currency || h.currency},stress_risk:child.stress_risk || child,financial_risk:child.financial_risk};
          addLeaf(childItem,value*(child.weight ?? child.share_pct/100),parent,depth+1);
        }
        return;
      }
      const issuer=canonicalIssuer(item);
      const underlying=["option","future"].includes(kind)?issuerBySecurity.get(contract.underlying_key)
        || (/^sec:\d+$/.test(contract.underlying_key || "")?`sec:${contract.underlying_key.slice(4).replace(/^0+(?=\d)/,"")}`:contract.underlying_key):issuer;
      if (!underlying && kind!=="cash_like") gap("issuer_identity",parent);
      leaves.push({item,parent,value,kind,issuer,underlying,contract,fx:economicFx(item,kind,contract)});
    }
    let equityKnown=!sourceUnknown && /^[A-Z]{3}$/.test(base) && day(asOf)!==null;
    if(sourceUnknown)gap("source_positions_unknown",null);
    for(const item of Array.isArray(items)?items:[]) {
      const h=item.holding || {},rawValue=normalize(item,"market_value"),e=item.financial_risk || {},kind=kinds(item),contract=e.contract || {};
      let value=rawValue;
      if(sourceUnknown)value=null;
      if(!sourceUnknown && kind==="future" && contract.market_value_basis==="posted_margin" && contract.margin_in_cash===true)value=0;
      const marginMatched=String(contract.margin_account_id || "")===String(h.account_id || "") && Boolean(h.account_id);
      if(kind==="future" && marginMatched && eligible(contract,asOf,7) && contract.margin_in_cash===false && finite(contract.margin_posted) && contract.margin_posted>=0) {
        const collateral=normalize({...item,holding:{...h,market_value:contract.margin_posted}},"market_value");
        if(finite(collateral))collateralAssets.push({currency:h.currency,value:collateral,item});
      }
      if(kind==="future" && contract.market_value_basis!=="posted_margin" && marginMatched && contract.margin_in_cash===false && finite(contract.margin_posted)) {
        const collateral=normalize({...item,holding:{...h,market_value:contract.margin_posted}},"market_value");
        value=finite(value) && finite(collateral)?value+collateral:null;
      }
      if (h.quantity===0 && value===0) continue;
      if (kind!=="future" && finite(value) && finite(h.quantity) && (h.quantity===0 && value!==0 || value*h.quantity<0)) {value=null;gap("valuation",item);}
      if (!finite(value) || !finite(h.quantity)) {gap("valuation",item);equityKnown=false;}
      if (!/^[A-Z]{3}$/.test(base) || !/^[A-Z]{3}$/.test(h.currency || "")) {gap("fx",item);equityKnown=false;}
      const company=companyAssessment(e.company,asOf);
      const markDates=(e.valuation ? [e.valuation.observed_at] : [e.valuation_date,item.valuation_date,...Object.values(item.price_ranges || {}).map(p=>p?.current_date)])
        .filter(date=>day(date)!==null && day(date)<=day(asOf)).sort();
      const markDate=markDates.at(-1),markCurrent=Boolean(markDate && day(asOf)-day(markDate)<=7);
      valuationStates.set(item,markCurrent);
      if(!markCurrent)gap(markDate?"valuation_stale":"valuation_date",item);
      const security={security_key:e.security_key || item.stress_risk?.security_key || "",symbol:h.symbol || "",account_id:String(h.account_id || ""),currency:upper(h.currency),kind,market_value:finite(value)?value:null,
        notional:null,margin_posted:finite(contract.margin_posted)?contract.margin_posted:null,company,contract_status:"not_applicable",valuation_date:markDate || null,valuation_status:markCurrent?"current":"unavailable",gaps:markCurrent?[]:["valuation_date"]};
      const declared=item.financial_risk?.contract?.kind || item.stress_risk?.parameters?.instrument_kind || item.stress_risk?.instrument_kind;
      if(ordinaryShares(item) && declared && declared!=="equity") {security.gaps.push("asset_class");gap("asset_class",item);}
      const metadata=item.stress_risk || {},p=metadata.parameters || {};
      const rows=value=>Array.isArray(value)?value:value?[value]:[];
      const suitable=r=>r.status==="rated" && r.scale==="global" && r.term==="long_term"
        && r.stale!==true && r.conflicting!==true && r.eligible!==false
        && [r.rating_date,r.observed_at,r.fetched_at,r.updated_at].every(date=>!date || day(date)!==null && day(date)<=day(asOf));
      const creditScopes=["bond","corporate_bond"].includes(kind)?["issue","issuer"]:kind==="equity"?["issuer"]:[];
      const issueOpinions=rows(metadata.credit_rating).filter(r=>suitable(r) && r.scope==="issue"
        && (!r.currency_basis || r.currency_basis===p.sovereign_currency_basis));
      const opinions=kind==="sovereign_bond"?(issueOpinions.length?issueOpinions:rows(metadata.sovereign_rating).filter(r=>suitable(r)
        && r.scope==="sovereign" && ["local_currency","foreign_currency"].includes(p.sovereign_currency_basis)
        && r.currency_basis===p.sovereign_currency_basis))
        :rows(metadata.credit_rating).filter(r=>suitable(r) && creditScopes.includes(r.scope));
      const research=creditResearch(item,kind,asOf);
      const creditState=research.status==="completed_no_rating"?"completed_no_rating":["unrated","withdrawn","conflicting","stale","wrong_scope"].includes(research.status)?research.status:"unknown";
      security.credit={status:kind==="fund"?"lookthrough_required":opinions.length?"evidence":creditState,opinions:kind==="fund"?[]:opinions,
        research,required:research.applicability==="required",applicability:research.applicability,
        calculation_status:research.applicability==="required"?(opinions.length?"available":"unavailable"):research.applicability==="optional"?"not_required":"not_modeled"};
      if(research.applicability==="required" && !opinions.length){security.gaps.push("credit_rating");gap("credit_rating",item);}
      security.duration_years=["bond","corporate_bond","sovereign_bond"].includes(kind) ? nominalBondDuration(p,asOf) : null;
      const volumeRows=(e.history?.prices || []).filter(row=>day(row.date)!==null && day(row.date)<=day(asOf) && day(asOf)-day(row.date)<=40 && finite(row.volume) && row.volume>=0).sort((a,b)=>a.date.localeCompare(b.date)).slice(-20);
      const volumeEligible=["EQUITY","STOCK","RSU","ETF"].includes(upper(h.asset_class)) && volumeRows.length===20 && day(asOf)-day(volumeRows.at(-1).date)<=7;
      const averageVolume=volumeEligible && sum(volumeRows.map(row=>row.volume))>0?sum(volumeRows.map(row=>row.volume))/20:null;
      security.liquidity={status:averageVolume===null?"unknown":"partial",average_daily_volume_20d:averageVolume,
        observation_date:averageVolume!==null?volumeRows.at(-1).date:null,
        position_share_of_daily_volume_pct:averageVolume!==null && finite(h.quantity)?100*Math.abs(h.quantity)/averageVolume:null,spread:null,executable_depth:null};
      if (["option","future"].includes(kind)) {
        const ok=eligible(contract,asOf,7) && finite(h.quantity) && finite(contract.multiplier) && contract.multiplier>0 && finite(contract.underlying_price) && contract.underlying_price>0;
        security.contract_status=ok?"estimate":"unavailable";
        const sameCurrency=!contract.underlying_currency || contract.underlying_currency===h.currency;
        const active=day(contract.maturity_date)!==null && day(contract.maturity_date)>=day(asOf);
        const nativeNotional=!sourceUnknown && ok && sameCurrency && active?h.quantity*contract.multiplier*(kind==="future"?contract.futures_price:contract.underlying_price):null;
        security.notional=nativeNotional===null?null:normalize({...item,holding:{...h,market_value:nativeNotional}},"market_value");
        const mark=kind==="option" && h.quantity!==0 && finite(h.market_value)?Math.abs(h.market_value/(h.quantity*contract.multiplier)):0;
        const priceable=ok && sameCurrency && repriceContract(contract,h.quantity,contract.underlying_price,asOf,mark)!==null;
        security.contract_status=priceable?"estimate":"unavailable";
        if(kind==="option" && priceable && day(contract.maturity_date)>day(asOf))security.calibration_gap=optionPrice(contract,contract.underlying_price,asOf)-mark;
        if (!priceable) {security.gaps.push("contract_terms");gap("contract_terms",item);}
        if (kind==="future" && (contract.market_value_basis==="posted_margin" && (typeof contract.margin_in_cash!=="boolean" || !marginMatched)
          || contract.margin_posted>0 && (!marginMatched || typeof contract.margin_in_cash!=="boolean"))) {equityKnown=false;gap("margin_equity_basis",item);}
      }
      security.duration_status=fieldStatus(kind,"duration",security.duration_years,item);
      security.notional_status=fieldStatus(kind,"notional",security.notional,item);
      if(security.duration_status==="not_applicable")security.duration_years=null;
      if(security.notional_status==="not_applicable")security.notional=null;
      security.requires_notional=["option","future"].includes(kind) || derivativeSubtype(item);
      if(derivativeSubtype(item) && kind==="unknown") {security.contract_status="unavailable";security.gaps.push("unsupported_instrument");gap("unsupported_instrument",item);}
      securities.push(security);
      addLeaf(item,value,item);
    }
    if (cash.some(row=>!finite(row.value) || !row.currency && row.value!==0)) {equityKnown=false;gap("cash",null);}
    if(!loansKnown)gap("loan_balance",null);
    const netEquity=equityKnown && loansKnown?sum(securities.map(s=>s.market_value))+sum(cash.map(c=>c.value))-recordedLoans:null;
    const gross=!sourceUnknown && securities.every(s=>s.market_value!==null && (!s.requires_notional || finite(s.notional)))?sum(securities.map(s=>Math.abs(s.notional ?? s.market_value))):null;
    const buckets={issuers:new Map(),sectors:new Map(),countries:new Map(),currencies:new Map()};
    const currencySources=[],currencyUnmapped=[];
    const sourceIdentity=(item,parent=item)=>({symbol:item?.holding?.symbol || "",account_id:String(item?.holding?.account_id || parent?.holding?.account_id || ""),
      security_key:item?.financial_risk?.security_key || item?.stress_risk?.security_key || parent?.financial_risk?.security_key || parent?.stress_risk?.security_key || "",
      ...(parent!==item?{parent_symbol:parent?.holding?.symbol || "",parent_security_key:parent?.financial_risk?.security_key || parent?.stress_risk?.security_key || ""}:{})});
    let unresolved=0;
    for(const row of leaves) {
      const m=row.item.stress_risk || {},c=row.item.financial_risk?.company || {},h=row.item.holding || {};
      if(!finite(row.value)) continue;
      const contract=row.contract || {};
      const nativeNotional=["option","future"].includes(row.kind) && day(contract.maturity_date)!==null && day(contract.maturity_date)>=day(asOf)
        && (!contract.underlying_currency || contract.underlying_currency===h.currency) && finite(h.quantity) && finite(contract.multiplier)
        ?h.quantity*contract.multiplier*(row.kind==="future"?contract.futures_price:contract.underlying_price):null;
      const exposureValue=["option","future"].includes(row.kind)?finite(nativeNotional)?normalize({...row.item,holding:{...h,market_value:nativeNotional}},"market_value"):null:derivativeSubtype(row.item)?null:row.value;
      if(!finite(exposureValue)){gap("notional_exposure",row.parent);continue;}
      const values={issuers:row.underlying || row.issuer,sectors:c.sector || h.sector || row.item.sector,countries:m.country?.country_code || m.country_code,currencies:null};
      if(!values.issuers) unresolved+=Math.abs(exposureValue);
      for(const name of ["issuers","sectors","countries"]) if(values[name]) buckets[name].set(values[name],(buckets[name].get(values[name]) || 0)+exposureValue);
      const fx=row.fx;
      if(fx) for(const [cur,w] of Object.entries(fx)) {
        const value=exposureValue*w;
        buckets.currencies.set(cur,(buckets.currencies.get(cur)||0)+value);
        currencySources.push({currency:cur,kind:"security",...sourceIdentity(row.item,row.parent),value});
      }
      else {gap("economic_fx",row.parent);currencyUnmapped.push({...sourceIdentity(row.item,row.parent),value:exposureValue});}
    }
    const denominator=equityKnown && finite(gross)?gross+sum(cash.filter(c=>finite(c.value)).map(c=>Math.max(0,c.value)))+sum(collateralAssets.map(c=>c.value)):null;
    for(const c of cash) if(finite(c.value)) {
      buckets.currencies.set(c.currency,(buckets.currencies.get(c.currency)||0)+c.value);
      currencySources.push({currency:c.currency,kind:"cash",symbol:"",account_id:String(c.account_id || ""),security_key:"",value:c.value});
    }
    for(const c of collateralAssets) {
      buckets.currencies.set(c.currency,(buckets.currencies.get(c.currency)||0)+c.value);
      currencySources.push({currency:c.currency,kind:"collateral",...sourceIdentity(c.item),value:c.value});
    }
    for(const c of loanCash) if(c.value!==0) {
      buckets.currencies.set(c.currency,(buckets.currencies.get(c.currency)||0)+c.value);
      currencySources.push({currency:c.currency,kind:"loan",symbol:"",account_id:String(c.account_id || ""),security_key:"",value:c.value});
    }
    const exposures=Object.fromEntries(Object.entries(buckets).map(([name,rows])=>[name,[...rows].map(([key,value])=>({key,value,weight_pct:denominator>0?Math.abs(value)/denominator*100:null})).sort((a,b)=>Math.abs(b.value)-Math.abs(a.value))]));
    exposures.unresolved_value=gross===null?null:unresolved;
    exposures.basis="signed_market_value_or_underlying_notional";
    exposures.denominator=denominator;
    exposures.external_collateral=sum(collateralAssets.map(c=>c.value));
    exposures.currency_sources=currencySources;
    exposures.currency_unmapped=currencyUnmapped;
    // This value view groups every top-level holding by its denomination. It
    // intentionally uses recorded asset/account values, not economic FX or
    // underlying derivative notional. Existing market_value already includes
    // external futures collateral where the account model requires it.
    const currencyValues=new Map(),currencyValueSources=[];
    const addCurrencyValue=(currency,component,value,identity,valuationStatus=null)=>{
      const key=/^[A-Z]{3}$/.test(upper(currency))?upper(currency):"";
      if(!currencyValues.has(key))currencyValues.set(key,{currency:key,cash_value:0,investment_value:0,cash_unknown:false,investment_unknown:false,
        cash_count:0,investment_count:0,stale_valuation_count:0});
      const row=currencyValues.get(key);
      row[`${component}_count`]++;
      if(!finite(value) || !/^[A-Z]{3}$/.test(base))row[`${component}_unknown`]=true;
      else row[`${component}_value`]+=value;
      if(component==="investment" && valuationStatus!=="current")row.stale_valuation_count++;
      currencyValueSources.push({currency:key,kind:component==="cash"?"cash":"security",...identity,value:finite(value)?value:null,
        ...(valuationStatus?{valuation_status:valuationStatus}:{})});
    };
    for(const security of securities)addCurrencyValue(security.currency,"investment",security.market_value,
      {symbol:security.symbol,account_id:security.account_id,security_key:security.security_key},security.valuation_status);
    for(const account of cash)addCurrencyValue(account.currency,"cash",account.value,
      {symbol:"",account_id:String(account.account_id || ""),security_key:""});
    exposures.currency_values=[...currencyValues.values()].map(row=>{
      const cashValue=row.cash_unknown?null:row.cash_value,investmentValue=row.investment_unknown || sourceUnknown?null:row.investment_value;
      const available=Boolean(row.currency) && finite(cashValue) && finite(investmentValue);
      return {currency:row.currency,cash_value:cashValue,investment_value:investmentValue,total_value:available?cashValue+investmentValue:null,
        status:available?"available":"unknown",cash_count:row.cash_count,investment_count:row.investment_count,stale_valuation_count:row.stale_valuation_count};
    }).sort((a,b)=>Math.abs(b.total_value ?? 0)-Math.abs(a.total_value ?? 0) || a.currency.localeCompare(b.currency));
    exposures.currency_value_sources=currencyValueSources;
    exposures.currency_values_status=sourceUnknown || exposures.currency_values.some(row=>row.status!=="available")?"incomplete":"complete";
    exposures.currency_values_source_unknown=sourceUnknown;
    exposures.currency_values_include_external_collateral=exposures.external_collateral>0;
    const scenarios=[];
    const currencies=[...new Set([...leaves.flatMap(r=>r.fx?Object.keys(r.fx):[r.item.holding?.currency]),...cash.map(c=>c.currency),...loanCash.map(c=>c.currency)].filter(c=>c && c!==base))];
    const paths=[{name:"fixed",fx:{}}];
    for(const direction of [-1,1]) paths.push({name:direction<0?"fx_down":"fx_up",fx:Object.fromEntries(currencies.map(c=>[c,direction*.15]))});
    const shocks=[{name:"market_down",move:-.4},{name:"market_up",move:.4}];
    const sectorKeys=new Set(),countryKeys=new Set();
    for(const row of leaves) {
      const c=row.item.financial_risk?.company;
      if(!eligible(c,asOf))continue;
      if(c.sector)sectorKeys.add(c.sector);
      for(const e of c.business_exposures || [])if(e.dimension==="country" && finite(e.weight) && e.weight>0)countryKeys.add(e.key);
    }
    for(const sector of sectorKeys)shocks.push({name:`sector_down:${sector}`,sector,move:-.5});
    for(const country of countryKeys)shocks.push({name:`economic_country_down:${country}`,country,move:-.5});
    for(const issuer of [...new Set(leaves.filter(r=>r.kind==="equity" || ["option","future"].includes(r.kind)).map(r=>r.underlying).filter(Boolean))]) {
      shocks.push({name:`issuer_near_total:${issuer}`,issuer,move:-.99},{name:`issuer_jump:${issuer}`,issuer,move:2});
    }
    function leafPnl(row,shock,fx) {
      const {item,value,kind,issuer,underlying,contract}=row,h=item.holding || {};
      if(!finite(value) || valuationStates.get(row.parent)!==true) return null;
      if(["option","future"].includes(kind) && contract.underlying_currency && contract.underlying_currency!==h.currency)return null;
      const affected=!shock.issuer || underlying===shock.issuer;
      let move=affected?shock.move:0;
      if(shock.sector || shock.country) {
        const c=item.financial_risk?.company;
        if(["option","future"].includes(kind))return null;
        if(kind==="equity") {
          if(!eligible(c,asOf))return null;
          if(shock.sector) {if(!c.sector)return null;move=c.sector===shock.sector?shock.move:0;}
          else {
            const allocations=(c.business_exposures || []).filter(e=>e.dimension==="country");
            if(allocations.some(e=>!finite(e.weight) || e.weight<0) || Math.abs(sum(allocations.map(e=>e.weight))-1)>1e-8)return null;
            move=shock.move*sum(allocations.filter(e=>e.key===shock.country).map(e=>e.weight));
          }
        } else return null;
      }
      let local=0;
      if(kind==="equity") {if(!issuer)return null;local=value*move;}
      else if(kind==="cash_like") local=0;
      else if(["option","future"].includes(kind)) {
        if(!eligible(contract,asOf,7))return null;
        const nativeValue=h.market_value,mark=kind==="option" && h.quantity!==0 && finite(nativeValue)?Math.abs(nativeValue/(h.quantity*contract.multiplier)):null;
        const raw=repriceContract(contract,h.quantity,contract.underlying_price*(1+move),asOf,mark,
          finite(contract.implied_volatility)?Math.max(0,contract.implied_volatility+(shock.vol || 0)):null);
        if(raw===null)return null;
        local=normalize({...item,holding:{...h,market_value:raw}},"market_value");
      } else if(shock.issuer) {
        // Unrelated direct bonds are unchanged in this isolated equity event;
        // unknown/fund identities cannot establish lack of shared exposure.
        if(!issuer || kind==="fund")return null;
        if(issuer===shock.issuer)return null;
      } else if (["bond","corporate_bond","sovereign_bond"].includes(kind)) {
        const p=item.stress_risk?.parameters || {};
        if (p.plain_nominal_noncallable!==true || !eligible({as_of:p.as_of,notes:"dated pricing"},asOf,7))return null;
        const delta=shock.name==="market_down"?.02:shock.name==="market_up"?-.01:0;
        if(p.pricing_model==="zero_coupon_continuous" && p.zero_coupon_confirmed===true && day(p.maturity_date)>day(asOf)) {
          local=value*Math.expm1(-(day(p.maturity_date)-day(asOf))/365.25*delta);
        } else if(p.pricing_model==="cashflows_continuous" && Array.isArray(p.cashflows) && finite(p.continuous_yield)) {
          const flows=p.cashflows.filter(f=>day(f.date)>day(asOf) && finite(f.amount) && f.amount>0);
          if(!flows.length || flows.length!==p.cashflows.length)return null;
          const pv=yieldRate=>sum(flows.map(f=>f.amount*Math.exp(-yieldRate*(day(f.date)-day(asOf))/365.25)));
          const before=pv(p.continuous_yield);if(!(before>0))return null;
          local=value*(pv(p.continuous_yield+delta)/before-1);
        } else return null;
      } else return null;
      if(!finite(local))return null;
      if(!row.fx && Object.values(fx).some(value=>value!==0))return null;
      const fxMove=row.fx?sum(Object.entries(row.fx).map(([currency,weight])=>weight*(fx[currency] || 0))):0;
      if(kind==="future") {
        if(contract.margin_posted>0 && (String(contract.margin_account_id || "")!==String(h.account_id || "") || typeof contract.margin_in_cash!=="boolean"))return null;
        return local*(1+fxMove)+value*fxMove;
      }
      return local+(value+local)*fxMove;
    }
    shocks.push({name:"volatility_up",move:0,vol:.1},{name:"volatility_down",move:0,vol:-.1});
    for(const shock of shocks) for(const path of paths) {
      const contributions=leaves.map(row=>({security_key:row.parent.financial_risk?.security_key || row.parent.stress_risk?.security_key || "",account_id:String(row.parent.holding?.account_id || ""),kind:row.kind,pnl:leafPnl(row,shock,path.fx)}));
      const complete=!sourceUnknown && loansKnown && contributions.every(c=>finite(c.pnl)) && cash.every(c=>finite(c.value));
      const pnl=complete?sum(contributions.map(c=>c.pnl))+sum([...cash,...loanCash].map(c=>c.value*(path.fx[c.currency] || 0))):null;
      scenarios.push({name:shock.name+(path.name==="fixed"?"":":"+path.name),pnl,loss:pnl===null?null:Math.max(0,-pnl),loss_pct:pnl!==null && netEquity>0?100*Math.max(0,-pnl)/netEquity:null,complete,contributions});
    }
    const supported=scenarios.filter(s=>s.complete && finite(s.loss));
    const worst=supported.reduce((a,b)=>!a || b.loss>a.loss?b:a,null);
    const scenarioComplete=scenarios.every(s=>s.complete) && !gaps.some(g=>["asset_class","economic_fx","fund_lookthrough","issuer_identity","contract_terms","margin_equity_basis","valuation_stale","valuation_date"].includes(g.code));
    const severe={status:scenarioComplete?"ok":"incomplete",loss:worst?.loss ?? null,loss_pct:netEquity>0 && worst?100*worst.loss/netEquity:null,
      worst_scenario:worst?.name || null,scenarios,gaps:scenarioComplete?[]:["scenario_coverage"],maximum_loss:null};
    const funding=cash.map(c=>{
      const f=options.funding?.[String(c.account_id)] || {},current=eligible(f,asOf,31),negative=finite(c.value)?Math.max(0,-c.value):null;
      const confirmed=current && f.cash_status==="confirmed_borrowing"?negative:null;
      const annual=current && confirmed!==null && finite(f.annual_rate) && f.annual_rate>=0?confirmed*f.annual_rate:null;
      const hasFuture=securities.some(s=>s.account_id===String(c.account_id) && s.kind==="future");
      const accountLoans=loanAccounts.filter(row=>String(row.account_id)===String(c.account_id));
      const loanKnown=accountLoans.every(row=>row.complete===true && finite(row.value) && row.value>=0);
      const loanCount=accountLoans.reduce((n,row)=>n+(Number.isInteger(row.loan_count)?row.loan_count:0),0);
      const loanAmount=field=>loanKnown && accountLoans.every(row=>finite(row[field]) && row[field]>=0)?sum(accountLoans.map(row=>row[field])):null;
      const loanAnnual=loanCount===0 && loanKnown?null:loanAmount("annual_interest");
      const money=value=>!finite(value)?null:typeof options.convertAmount==="function"?options.convertAmount(value,c.currency):c.currency===base?value:null;
      const collateral=current?money(f.eligible_collateral):null,maintenance=current?money(f.maintenance_requirement):null;
      const marginCall=collateral!==null && maintenance!==null?Math.max(0,maintenance-collateral):null;
      const futures=scenarios.map(s=>s.contributions.filter(p=>p.account_id===String(c.account_id) && p.kind==="future"));
      const variation=futures.some(rows=>rows.some(r=>!finite(r.pnl)))?null:Math.max(0,...futures.map(rows=>-sum(rows.map(r=>r.pnl))));
      return {account_id:String(c.account_id || ""),currency:base,account_currency:c.currency,signed_cash:c.value,negative_cash:negative,confirmed_borrowing:confirmed,
        cash_status:current?f.cash_status || "unknown":"unknown",annual_interest:annual,repayment_date:current?f.repayment_date || null:null,
        margin_call:hasFuture?marginCall:null,variation_margin:hasFuture?(sourceUnknown?null:variation):null,
        margin_call_status:hasFuture?(marginCall!==null?"available":"unknown"):"not_applicable",
        variation_margin_status:hasFuture?(sourceUnknown || variation===null?"unknown":"available"):"not_applicable",
        recorded_loans:loanAmount("value"),loan_principal:loanAmount("principal"),loan_interest:loanAmount("accrued_interest"),loan_count:loanCount,
        loan_balance_status:loanKnown?"available":"unknown",loan_annual_interest:loanAnnual,
        annual_interest_status:!loanKnown?"unknown":loanCount===0?"not_applicable":finite(loanAnnual)?"available":"unknown",
        collateral_status:hasFuture?(marginCall!==null?"user_entered":"unknown"):"not_applicable",transferable:current && f.transferable===true,
        available_cash:current?money(f.available_cash):null,
        gaps:sourceUnknown?["source_positions_unknown"]:!loanKnown?["loan_balance"]:(negative>0 && annual===null || hasFuture && marginCall===null)?["funding_terms"]:[]};
    });
    const historical=sourceUnknown?{...historicalStatistics([],options.selection===undefined?DEFAULT_SELECTION:options.selection,netEquity),reason:"source_positions_unknown",gaps:["source_positions_unknown"]}:securities.some(s=>s.valuation_status!=="current")
      ?{...historicalStatistics([],options.selection===undefined?DEFAULT_SELECTION:options.selection,netEquity),reason:"valuation_stale",gaps:["valuation_stale"]}
      :!loansKnown?{...historicalStatistics([],options.selection===undefined?DEFAULT_SELECTION:options.selection,netEquity),reason:"loan_balance",gaps:["loan_balance"]}
      :historyFor(items || [],[...cash,...loanCash],normalize,base,asOf,netEquity,options);
    const creditCoverage={scope:"direct_security_credit",required:securities.filter(row=>row.credit.applicability==="required").length,
      required_missing:securities.filter(row=>row.credit.applicability==="required" && row.credit.calculation_status!=="available").length,
      optional:securities.filter(row=>row.credit.applicability==="optional").length,
      completed_no_rating:securities.filter(row=>row.credit.research.status==="completed_no_rating").length,
      not_checked:securities.filter(row=>row.credit.research.status==="not_checked").length,
      partial:securities.filter(row=>row.credit.research.status==="partial").length,
      unavailable:securities.filter(row=>row.credit.research.status==="unavailable").length};
    creditCoverage.status=!creditCoverage.required?"not_required":creditCoverage.required_missing?"incomplete":"available";
    creditCoverage.current_completed_no_rating=securities.filter(row=>row.credit.research.status==="completed_no_rating" && !row.credit.research.research_stale).length;
    creditCoverage.stale_research=securities.filter(row=>row.credit.research.research_stale).length;
    return {model:MODEL,as_of:asOf,base_currency:base,source_revision:options.sourceRevision || "",net_equity:netEquity,gross_exposure:gross,
      leverage:netEquity>0 && gross!==null?gross/netEquity:null,exposures,companies:securities.map(s=>({security_key:s.security_key,symbol:s.symbol,...s.company})),
      securities,funding,severe,historical,gaps,credit_coverage:creditCoverage,recorded_loans:recordedLoans,
      ...(Array.isArray(options.loanAccounts)?{liability_model:"registered-loans-v1"}: {})};
  }
  function historyFor(items,cash,normalize,base,asOf,equity,options) {
    const selection=options.selection===undefined?DEFAULT_SELECTION:options.selection;
    let result=historicalStatistics([],selection,equity);
    const fail=reason=>({...result,reason,gaps:[reason]});
    if(result.reason==="selection_required")return result;
    if(!(equity>0))return fail("nonpositive_equity");
    const fxHistory=options.fxHistory || {},series=[];
    function fxSeries(currency) {
      if(currency===base)return null;
      const native=fxHistory[currency],baseRows=base==="ILS"?null:fxHistory[base];
      if(!native && currency!=="ILS" || base!=="ILS" && !baseRows)return false;
      const map=row=>new Map((row?.rates || []).filter(r=>day(r.date)!==null && finite(r.rate) && r.rate>0 && day(r.date)<=day(asOf)).map(r=>[r.date,r.rate]));
      const source=currency==="ILS"?null:map(native),target=baseRows?map(baseRows):null;
      const dates=source?[...source.keys()]:target?[...target.keys()]:[];
      return new Map(dates.filter(date=>(!source || source.has(date)) && (!target || target.has(date))).map(date=>[date,(source?source.get(date):1)/(target?target.get(date):1)]));
    }
    const commonAdjusted=items.filter(i=>i.holding?.quantity!==0).every(item=>item.financial_risk?.history?.basis==="adjusted_close");
    for(const item of items) {
      if(item.holding?.quantity===0)continue;
      if(["option","future"].includes(instrumentKind(item)) || derivativeSubtype(item))return fail("derivative_history_model");
      const h=item.financial_risk?.history,value=normalize(item,"market_value"),currency=item.holding?.currency;
      if(!h?.source || !Array.isArray(h.prices) || !finite(value))return fail("price_history");
      const useAdjusted=commonAdjusted;
      const observations=h.prices.filter(p=>day(p.date)!==null && day(p.date)<=day(asOf));
      const seen=new Map();
      for(const p of observations){const value=useAdjusted?p.adjusted_close:p.close;if(seen.has(p.date) && seen.get(p.date)!==value)return fail("invalid_history");seen.set(p.date,value);}
      const prices=new Map(h.prices.filter(p=>day(p.date)!==null && day(p.date)<=day(asOf) && finite(useAdjusted?p.adjusted_close:p.close) && (useAdjusted?p.adjusted_close:p.close)>0).map(p=>[p.date,useAdjusted?p.adjusted_close:p.close]));
      const fx=fxSeries(currency);if(fx===false)return fail("fx_history");
      series.push({value,prices,fx});
    }
    for(const c of cash) {
      if(!finite(c.value))return fail("cash");
      if(c.value===0 || c.currency===base)continue;
      const fx=fxSeries(c.currency);if(fx===false)return fail("fx_history");
      series.push({value:c.value,prices:null,fx});
    }
    const maps=series.flatMap(s=>[s.prices,s.fx].filter(Boolean));
    if(!maps.length)return items.length?fail("history_missing"):{...result,status:"nominal_cash",reason:null,var:0,expected_shortfall:0,var_pct:0,expected_shortfall_pct:0,basis:"nominal_cash",sample_count:0};
    const dates=[...maps[0].keys()].filter(date=>maps.every(map=>map.has(date))).sort();
    if(!dates.length || day(asOf)-day(dates.at(-1))>14)return fail("stale_history");
    const samples=[],horizon=selection.horizon_days;
    for(let i=0;i<dates.length;i++) {
      const target=day(dates[i])+horizon;
      let end=i+1;while(end<dates.length && day(dates[end])<target)end++;
      if(end>=dates.length || day(dates[end])-target>7)continue;
      if(selection.loss_definition==="drawdown" && dates.slice(i+1,end+1).some((date,j)=>day(date)-day(dates[i+j])>7))continue;
      const lossAt=index=>-sum(series.map(s=>s.value*((s.prices?s.prices.get(dates[index])/s.prices.get(dates[i]):1)*(s.fx?s.fx.get(dates[index])/s.fx.get(dates[i]):1)-1)));
      let loss=lossAt(end);
      if(selection.loss_definition==="drawdown") {loss=0;for(let k=i+1;k<=end;k++)loss=Math.max(loss,lossAt(k));}
      samples.push({from:dates[i],to:dates[end],loss});
    }
    result=historicalStatistics(samples,selection,equity);
    return {...result,basis:commonAdjusted?"adjusted_close":"close",warnings:commonAdjusted?[]:["unadjusted_prices"],sample_basis:"current_exposures_joint_historical_paths",predictive:false};
  }
  return {MODEL,DEFAULT_SELECTION,calculate,companyAssessment,repriceContract,optionPrice,historicalStatistics,nominalBondDuration};
});
