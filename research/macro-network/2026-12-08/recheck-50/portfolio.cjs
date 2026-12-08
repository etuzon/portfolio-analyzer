// Reproduce the controlled portion with: node portfolio.cjs > portfolio.json
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const {createHash} = require("node:crypto");
const {execFileSync} = require("node:child_process");
const {isDeepStrictEqual} = require("node:util");
const root = path.resolve(__dirname, "../../../..");
const cutoff = "2026-12-08T07:57:00Z";
function pinClock(iso) {
  const NativeDate = Date;
  globalThis.Date = class extends NativeDate {
    constructor(...args) { super(...(args.length ? args : [iso])); }
    static now() { return NativeDate.parse(iso); }
  };
}
pinClock(cutoff);
const model = require(path.join(root, "web/scenario-model.js"));
const monitorPath = path.join(root, "app/macro-monitor.cjs");
const monitorScript = `(${pinClock.toString()})(${JSON.stringify(cutoff)});require(${JSON.stringify(monitorPath)})`;
const fileHash = file => createHash("sha256").update(fs.readFileSync(path.join(root, file))).digest("hex");

function security(name, asset_class, currency = "USD", country = "US", extra = {}) {
  return {holding:{name, asset_class, currency, country}, ...extra};
}
const securities = {
  CASH:security("Shekel cash balance", "CASH", "ILS", "IL"),
  OIL:security("Spot crude oil", "COMMODITY"),
  OILF:security("Crude Oil Futures ETF", "ETF"),
  GOLD:security("Physical gold bullion", "COMMODITY"),
  BULLION:security("Physical Gold Bullion Fund", "ETF"),
  MINER:security("Gold mining company", "EQUITY"),
  CEF:security("Sprott Physical Gold and Silver Trust", "CLOSED_END_FUND", "USD", "Canada"),
  BANK:security("Local bank ordinary shares", "EQUITY", "ILS", "IL"),
  TECH:security("Israeli software exporter", "EQUITY", "ILS", "IL"),
  AIRLINE:security("Passenger airline ordinary shares", "EQUITY"),
  CARGO:security("Air cargo company", "EQUITY"),
  GRID:security("Power equipment supplier", "EQUITY"),
  LINKER:security("Israeli inflation-linked government bond", "GOVERNMENT_BOND", "ILS", "IL"),
  ISGOV:security("Israeli fixed-rate government bond", "GOVERNMENT_BOND", "ILS", "IL"),
  FIX:security("Fixed rate corporate bond", "CORPORATE_BOND"),
  FRN:security("Floating rate corporate bond", "CORPORATE_BOND"),
  HIGH:security("Non-investment grade corporate bond", "CORPORATE_BOND"),
  GRADE:security("Investment grade corporate bond", "CORPORATE_BOND"),
  MMILS:security("Shekel money market fund", "MUTUALFUND", "ILS", "IL"),
  MMUSD:security("Dollar money market fund", "MUTUALFUND", "ILS", "IL"),
  UST:security("Long-Term US Treasury Bond", "GOVERNMENT_BOND"),
  CORP:security("Long-Term Fixed Rate Corporate Bond Secured by US Treasury Bonds", "CORPORATE_BOND"),
  TIPS:security("Long-Term US Treasury TIPS", "GOVERNMENT_BOND"),
  SP:security("S&P 500 Index Fund", "ETF"),
  INV:security("Inverse S&P 500 Index ETF", "ETF"),
  GILT:security("UK fixed rate government bond", "GOVERNMENT_BOND", "GBP", "UK"),
};

// The path column is an independent specification of the causal chain, in order.
// Never discover the expected path, direction, eligibility or magnitude from the implementation.
function trial(id, workflow, question, prior, steps, values, extra = {}) {
  return {id, workflow, question, prior, steps, values, kind:"qualitative", ...extra};
}
const priced = (signedShock, eligible, uncertain = []) => ({kind:"price", signedShock, eligible, uncertain});
const trials = [
  trial("S01","china_downturn","A spot oil loss reaches the physical position.",.37,
    [["chn_demand",.81],["chn_commodities",.62],["chn_oil",.73]],{OIL:58000,OILF:27000,CASH:8000},priced(-.071,["OIL"])),
  trial("S02","china_stimulus","An export-activity route has no direct share-price amount.",.28,
    [["chs_activity",.77],["chs_demand",.61],["chs_exporters",.53],["chs_israel_exports",.47]],{TECH:63500,CASH:4000}),
  trial("S03","china_trade","A zero required step closes a path with later unknown odds.",.62,
    [["cht_tariffs",.83],["cht_chips",0],["cht_ai_cost",null],["cht_israel_tech",.60]],{TECH:44000,BANK:9200}),
  trial("S04","europe_recession","A currency outcome implies no share-price amount.",.41,
    [["eur_imports",.69],["eur_ecb",.40],["eur_currency",.57]],{BANK:38600,GILT:19000}),
  trial("S05","japan_carry","Long and short physical gold positions offset in the safe-haven scenario.",.22,
    [["jpy_havens",.63]],{GOLD:73000,BULLION:-29000,MINER:12000},priced(.083,["GOLD","BULLION"])),
  trial("S06","india_asean_growth","Without trigger odds a conditional estimate can be shown, while a scheduled alert needs the root.",null,
    [["ias_manufacturing",.88],["ias_demand",.64],["ias_oil",.70]],{OIL:-36000,CASH:42000},priced(.052,["OIL"])),
  trial("S07","taiwan_conflict","An assumed gold rise benefits bullion; the miner has equity exposure.",.33,
    [["twn_chips",.72],["twn_gold",.67]],{GOLD:22500,MINER:83500},priced(.058,["GOLD"])),
  trial("S08","gulf_opec","A direct fixed-bond price stress reaches the eligible obligation.",.48,
    [["gulf_brent_jump",.57],["gulf_inflation",.69],["gulf_rates",.58],["gulf_bonds",.71]],{FIX:90000,FRN:72000,CASH:14500},priced(-.062,["FIX"])),
  trial("S09","russia_ukraine","The two-metal trust lacks a verified standalone gold weight in this fixture.",.43,
    [["ruk_supply",.78],["ruk_gold",.81]],{CEF:87000,GOLD:21000},priced(.065,["GOLD"],["CEF"])),
  trial("S10","global_credit","A negative high-yield position benefits from a high-yield price fall.",.49,
    [["gcr_spreads",.84],["gcr_downgrades",.51],["gcr_hy",.79]],{HIGH:-52000,GRADE:76500,CASH:26000},priced(-.093,["HIGH"])),
  trial("S11","trade_logistics","Freight cost and importer margins have a conditional path with an unestimated root.",null,
    [["log_freight",.72],["log_imports",.66],["log_israel_margins",.56]],{TECH:46000,AIRLINE:31000}),
  trial("S12","climate_shock","A climate-driven demand response supplies no security return.",.16,
    [["clm_supply",.82],["clm_water",.64]],{GRID:45000,CASH:15000}),
  trial("S13","regulation_shock","Additional compliance costs alone do not price a technology holding.",.46,
    [["reg_compliance",.74],["reg_tech",.69]],{TECH:70250,BANK:25600}),
  trial("S14","ai_power","The unestimated power-demand to quantum-funding arrow stays unestimated.",.55,
    [["aip_electricity",.86],["aip_quantum",null]],{GRID:53000,TECH:40200},{useDefault:["aip_quantum"],grade:0}),
  trial("S15","israel_war","Cancellations can increase a continuing airline's market share without specifying its stock return.",.31,
    [["isw_flight_cancellations",.71],["isw_airline_share",.64]],{AIRLINE:51800,CARGO:23000}),
  trial("S16","israel_fiscal","A five-month shekel yield increase applies to the shekel-mandate position.",.47,
    [["isf_deficit",.83],["isf_rating",.61],["isf_yields",.58],["isf_money_fund",.74]],{MMILS:74512,MMUSD:-37000,BANK:9000},
    {kind:"income",annualYieldChange:.00875,months:5,eligible:["MMILS"],uncertain:[]}),
  trial("S17","us_inflation_reacceleration","Treasury collateral does not turn corporate debt into US Treasury debt.",.40,
    [["uscpi_upside_surprise",.80],["uscpi_10y_up",.75],["uscpi_duration",1]],{UST:75000,CORP:95000,TIPS:12000},priced(-.08,["UST"])),
  trial("S18","israel_rate_cut","A nominal shekel government bond gains under an assumed direct price rise.",.34,
    [["ilcut_bond_yield",.68],["ilcut_matched_price",.97]],{ISGOV:68500,LINKER:50600,FRN:37000},priced(.036,["ISGOV"])),
  trial("S19","us_recession_easing","Equity repricing is independent of the two sibling probability inputs.",.32,
    [["usrec_equities",.61]],{SP:-58350,INV:77150,CASH:8300},{...priced(-.087,["SP"]),siblings:{usrec_easing:.94,usrec_spreads:.83},grade:3}),
  trial("S20","israel_mortgage_tightening","Relative consumption following a mortgage reset has no direct bank stock return.",.38,
    [["ilmort_payment",.79],["ilmort_spending",.59]],{BANK:63000,MMILS:11000},{grade:3}),
  trial("S21","israel_usd_margin","An explicit zero collateral step closes the route even if its trigger is unresolved.",null,
    [["ilmargin_call",0],["ilmargin_sales",.74]],{SP:47000,MMUSD:26000},{grade:3}),
  trial("S22","israel_deescalation","A missing FX link leaves the inflation path unknown despite a documented economic direction.",.27,
    [["ildeesc_premium",.83],["ildeesc_shekel",null],["ildeesc_inflation",.71]],{TECH:57000,BANK:18000},{grade:3}),
  trial("S23","uk_pension_liquidity","Pension gilt liquidity does not determine the price change of a given gilt.",.17,
    [["ukpension_call",.88],["ukpension_sales",.62],["ukpension_liquidity",.79]],{GILT:116000,CASH:70000},{grade:3}),
  trial("S24","pandemic_travel","Lower passenger-fleet maintenance activity has no direct price estimate for a cargo operator.",.14,
    [["pantravel_traffic",.88],["pantravel_fleet",.68],["pantravel_maintenance",.73]],{AIRLINE:62000,CARGO:49000},{grade:3}),
];

function dated(scope, probabilities, horizon = "2026-12-16") {
  return {scope, method:"simulation", status:"estimated", observed_on:"2026-12-08",
    calculated_on:"2026-12-08", horizon, probabilities};
}
function runMonitor(scope, rules, estimates, positions) {
  const input = {rules:{scope,sides:["upside","downside"],threshold:.01,assumptions:rules},estimates,positions,currency:"ILS"};
  return JSON.parse(execFileSync(process.execPath, ["-e",monitorScript], {input:JSON.stringify(input),encoding:"utf8"}));
}
function joint(factors) {
  if (factors.includes(0)) return 0;
  return factors.includes(null) ? null : factors.reduce((a,b) => a*b, 1);
}
function close(a,b) {
  return typeof a === "number" && typeof b === "number" ? Math.abs(a-b) <= 1e-9 * Math.max(1,Math.abs(b)) : isDeepStrictEqual(a,b);
}
function check(expected, actual) {
  return Object.keys(expected).filter(k => !close(actual[k], expected[k]));
}
function run(c) {
  const target = c.steps.at(-1)[0];
  const positions = Object.entries(c.values).map(([symbol,value]) => {
    const data = securities[symbol];
    return {item:{...data,holding:{...data.holding,symbol}},value};
  });
  const settings = model.defaultSettings();
  settings.triggerPriors[c.workflow] = c.prior;
  settings.overrides = Object.assign(Object.fromEntries(c.steps.filter(([id]) => !c.useDefault?.includes(id))), c.siblings);
  settings.impactOverrides[target] = Math.abs(c.signedShock ?? .12);
  if (c.kind === "income") settings.incomeAssumptions[target] = {annualYieldChange:c.annualYieldChange,months:c.months};
  const estimates = c.prior === null ? {} : {[c.workflow]:dated(c.workflow,{[c.workflow]:c.prior})};
  settings.research = estimates;
  const gross = Object.values(c.values).reduce((sum,v) => sum+Math.abs(v),0);
  const result = model.calculateScenario(c.workflow,settings);
  const entry = result.nodes.find(n => n.id === target);
  const exposure = model.portfolioExposure(entry,gross,positions);
  const monitor = runMonitor(c.workflow, settings, estimates, positions)[0];
  const match = monitor.matches.find(m => m.outcome === entry.label);
  const conditional = joint(c.steps.map(([,p]) => p));
  const absolute = joint([c.prior,conditional]);
  const expected = {path:c.steps.map(([id]) => id),kind:c.kind,prior:c.prior,conditional,absolute,
    basis:c.prior === null ? "Conditional" : "Absolute",amount:null,alert:null};
  const actual = {path:model.pathTo(c.workflow,target,settings).map(n=>n.id),kind:entry.impactKind,
    prior:result.triggerProbability,conditional:entry.conditional,absolute:entry.absolute,basis:exposure.probabilityBasis,
    amount:exposure.estimatedImpact,alert:match?.amount ?? null};
  if (c.grade != null) { expected.grade=c.grade; actual.grade=entry.evidence?.score ?? null; }
  if (c.kind !== "qualitative") {
    const net = c.eligible.reduce((sum,s) => sum+c.values[s],0);
    const eligibleGross = c.eligible.reduce((sum,s) => sum+Math.abs(c.values[s]),0);
    const probability = c.prior === null ? conditional : absolute;
    const move = c.kind === "income" ? c.annualYieldChange*c.months/12 : c.signedShock;
    expected.amount = probability === null ? null : net*move*probability;
    Object.assign(expected,{net,share:eligibleGross/gross,eligible:c.eligible,unclassified:c.uncertain});
    Object.assign(actual,{net:exposure.netValue,share:exposure.exposurePercent,eligible:exposure.holdings.map(r=>r.holding.symbol),
      unclassified:exposure.unclassifiedHoldings.map(r=>r.holding.symbol)});
    if (c.prior !== null && !c.uncertain.length && expected.amount !== null && 100*Math.abs(expected.amount)/gross >= .01) expected.alert=expected.amount;
  }
  const mismatches = check(expected,actual);
  return {id:c.id,workflow:c.workflow,question:c.question,inputs:c,expected,actual,monitorStatus:monitor.status,mismatches};
}

function mismatchedHorizons() {
  const settings=model.defaultSettings();
  const priors={increase:.18,decrease:.31,unchanged:.51};
  settings.priors=priors;
  settings.localTrigger=.37;
  settings.research={fed:dated("fed",priors),local:dated("local",{local:.37},"2026-12-17")};
  const expected={increase:.18,decrease:.31,unchanged:null,quiet_hold:null,monitored:"unavailable"};
  const actual=Object.fromEntries(Object.keys(expected).filter(id=>id!=="monitored")
    .map(id=>[id,model.calculateScenario(id,settings).triggerProbability]));
  actual.monitored=runMonitor("quiet_hold",settings,settings.research,[])[0].status;
  return {id:"S25",workflow:"Fed partition",question:"Can a dated local shock split a hold on a different date?",
    inputs:{priors,localGivenHold:.37,research:settings.research},expected,actual,mismatches:check(expected,actual)};
}

if (!isDeepStrictEqual([...new Set(trials.map(c=>c.workflow))].sort(), model.TRIGGER_MODULES.map(w=>w.id).sort())) throw Error("Workflow coverage changed");
const results=[...trials.map(run),mismatchedHorizons()];
if (new Set(results.map(row=>row.id)).size !== 25) throw Error("Expected exactly 25 distinct controlled cases");
const files=["web/scenario-model.js","web/macro-evidence.js","web/financial-risk.js","web/stress-risk-estimate.js","app/macro-monitor.cjs"];
const report={cutoff,modelVersion:model.MODEL_VERSION,sha256:Object.fromEntries(files.map(file=>[file,fileHash(file)])),
  currency:"ILS",securities,passed:results.filter(row=>!row.mismatches.length).length,cases:results};
process.stdout.write(JSON.stringify(report,null,2)+"\n");
if (report.passed !== results.length) process.exitCode=1;
