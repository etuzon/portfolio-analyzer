// From the repo root: node research/macro-network/2026-12-08/simulate.cjs
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const assert = require("node:assert/strict");
const modelPath = process.argv[2] ? path.resolve(process.argv[2]) : path.resolve(__dirname, "../../../web/scenario-model.js");
const hash = crypto.createHash("sha256").update(fs.readFileSync(modelPath)).digest("hex");
assert.equal(hash, "cc06d83a0a1930124da6cc268201a04c09f101534f620d43abd2cd3a141b9d6b",
  "Use the scenario-model.js from the audit revision. The optional first argument selects a saved copy.");
const model = require(modelPath);
const rows = [];
const inventory = [];
const checks = [];
const close = (a, b) => Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a), Math.abs(b));

function save(name, value) {
  fs.writeFileSync(path.join(__dirname, name), JSON.stringify(value, null, 2) + "\n");
}

function chainFromDefinition(workflow, id) {
  const chain = [];
  const seen = new Set();
  while (id) {
    assert(!seen.has(id));
    seen.add(id);
    const node = workflow.nodes.find(entry => entry.id === id);
    assert(node, id);
    chain.unshift(node);
    id = node.parent;
  }
  return chain;
}

function inputsFor(workflow, prior) {
  const settings = model.defaultSettings();
  if (workflow.kind === "independent") {
    settings.triggerPriors[workflow.id] = prior;
  } else {
    const [first, second] = Object.keys(settings.priors).filter(id => id !== workflow.id);
    settings.priors[workflow.id] = prior;
    settings.priors[first] = (1 - prior) * 0.4;
    settings.priors[second] = (1 - prior) * 0.6;
    settings.localTrigger = 0.25;
  }
  return settings;
}

for (const workflow of model.WORKFLOWS) {
  assert.equal(new Set(workflow.nodes.map(n => n.id)).size, workflow.nodes.length);
  const base = model.calculateScenario(workflow.id, model.defaultSettings());
  let largestDifference = 0;
  for (const node of base.nodes) {
    const chain = chainFromDefinition(workflow, node.id);
    const product = chain.reduce((p, n) => p * n.probability, 1);
    largestDifference = Math.max(largestDifference, Math.abs(node.conditional - product));
    assert(close(product, node.conditional));
    assert.equal(node.absolute, null);
    inventory.push({
      workflow: workflow.id, trigger: workflow.triggerLabel, parent: node.parent || "trigger",
      id: node.id, outcome: node.label, direction: node.direction, givenParent: node.probability,
      pathGivenTrigger: node.conditional, pathLength: chain.length, source: node.source,
      impactMagnitude: node.impactMagnitude, horizon: node.horizon, lag: node.lag,
      persistence: node.persistence, confidence: node.confidence, correlation: node.correlation,
      assumptionDate: node.asOf, headline: node.id === workflow.coreEnd,
    });
  }
  checks.push({ workflow: workflow.id, edges: base.nodes.length, missingPrior: true, largestDifference });
  const chain = chainFromDefinition(workflow, workflow.coreEnd);
  for (const prior of [0.1, 0.4, 0.8]) {
    for (const shift of [-0.1, 0, 0.1]) {
      const settings = inputsFor(workflow, prior);
      for (const n of chain) settings.overrides[n.id] = Math.max(0, Math.min(1, n.probability + shift));
      const actual = model.calculateScenario(workflow.id, settings);
      const expectedPath = chain.reduce((p, n) => p * settings.overrides[n.id], 1);
      const expectedTrigger = workflow.id === "unchanged" ? prior * 0.25 : prior;
      assert(close(actual.headline.conditional, expectedPath));
      assert(close(actual.triggerProbability, expectedTrigger));
      assert(close(actual.headline.absolute, expectedPath * expectedTrigger));
      rows.push({ family: "existing paths", workflow: workflow.id, prior, localGivenHold: workflow.id === "unchanged" ? 0.25 : null,
        shift, pathLength: chain.length, trigger: actual.triggerProbability, path: actual.headline.conditional,
        absolute: actual.headline.absolute, expectedPath, expectedAbsolute: expectedPath * expectedTrigger });
    }
  }
}

for (const hold of [0.2, 0.4, 0.6, 0.8, 1]) {
  for (const shockGivenHold of [0, 0.2, 0.5, 0.8, 1]) {
    const settings = model.defaultSettings();
    settings.priors = { increase: (1 - hold) * 0.4, decrease: (1 - hold) * 0.6, unchanged: hold };
    settings.localTrigger = shockGivenHold;
    const covered = model.SCENARIOS.reduce((mass, s) => mass + model.calculateScenario(s.id, settings).triggerProbability, 0);
    const quietHold = hold * (1 - shockGivenHold);
    assert(close(covered + quietHold, 1));
    rows.push({ family: "Fed hold coverage", hold, shockGivenHold, currentMass: covered, quietHold, fullMass: covered + quietHold });
  }
}

for (const years of [2, 5, 10]) {
  for (const benchmarkBp of [-100, -50, 0, 50]) {
    for (const spreadBp of [0, 50, 125, 250]) {
      const startingYield = 0.05;
      const finalYield = startingYield + (benchmarkBp + spreadBp) / 10000;
      const priceReturn = Math.pow((1 + startingYield) / (1 + finalYield), years) - 1;
      assert.equal(Math.sign(priceReturn), Math.sign(-(benchmarkBp + spreadBp)) || 0);
      rows.push({ family: "US credit repricing", years, startingYield, benchmarkBp, spreadBp, finalYield, priceReturn });
    }
  }
}

function payment(balance, rate, years) {
  const monthly = rate / 12;
  return balance * monthly / -Math.expm1(-12 * years * Math.log1p(monthly));
}
for (const years of [10, 20, 30]) {
  for (const variableShare of [0, 0.25, 0.5, 0.75, 1]) {
    for (const resetBp of [0, 50, 100, 200]) {
      const balanceILS = 1000000;
      const rate = 0.04;
      const variableBalance = balanceILS * variableShare;
      const newRate = rate + resetBp / 10000;
      const newVariablePayment = payment(variableBalance, newRate, years);
      const monthlyIncreaseILS = newVariablePayment - payment(variableBalance, rate, years);
      let remaining = variableBalance;
      for (let month = 0; month < 12 * years; month++) remaining = remaining * (1 + newRate / 12) - newVariablePayment;
      assert(Math.abs(remaining) < 0.001);
      assert.equal(monthlyIncreaseILS > 0, resetBp > 0 && variableShare > 0);
      rows.push({ family: "Israel mortgage reset", balanceILS, years, rate, variableShare, resetBp, monthlyIncreaseILS });
    }
  }
}

for (const notionalUSD of [500000, 1000000, 2000000]) {
  for (const equityDecline of [0.05, 0.1, 0.2, 0.3]) {
    for (const bufferShare of [0, 0.05, 0.15, 0.3]) {
      const callUSD = notionalUSD * equityDecline;
      const cashUSD = notionalUSD * bufferShare;
      const fundingGapUSD = Math.max(0, callUSD - cashUSD);
      assert.equal(fundingGapUSD > 0, equityDecline > bufferShare);
      rows.push({ family: "Israel USD collateral", notionalUSD, equityDecline, bufferShare, callUSD, cashUSD, fundingGapUSD });
    }
  }
}

for (const fxChange of [-0.1, -0.05, 0, 0.05]) {
  for (const hedgedShare of [0, 0.25, 0.5, 0.75, 1]) {
    const invoiceUSD = 100000;
    const startingILSperUSD = 3.6;
    const endingILSperUSD = startingILSperUSD * (1 + fxChange);
    const costChangeILS = invoiceUSD * (1 - hedgedShare) * (endingILSperUSD - startingILSperUSD);
    assert(close(costChangeILS, invoiceUSD * startingILSperUSD * fxChange * (1 - hedgedShare)));
    rows.push({ family: "Israel FX import cost", invoiceUSD, startingILSperUSD, endingILSperUSD, fxChange, hedgedShare, costChangeILS });
  }
}

for (const lossGBPPerBp of [10000, 25000, 50000]) {
  for (const riseBp of [25, 50, 100, 150]) {
    for (const cashGBP of [0, 500000, 2000000, 5000000]) {
      const callGBP = lossGBPPerBp * riseBp;
      const fundingGapGBP = Math.max(0, callGBP - cashGBP);
      assert.equal(fundingGapGBP > 0, riseBp > cashGBP / lossGBPPerBp);
      rows.push({ family: "UK pension collateral", lossGBPPerBp, riseBp, cashGBP, callGBP, fundingGapGBP });
    }
  }
}

for (const fleet of [50, 100, 200]) {
  for (const parkedShare of [0.1, 0.25, 0.5, 0.75]) {
    for (const baselineMonthlyHours of [150, 250]) {
      const lostMonthlyFlightHours = fleet * parkedShare * baselineMonthlyHours;
      assert(close(lostMonthlyFlightHours + fleet * (1 - parkedShare) * baselineMonthlyHours, fleet * baselineMonthlyHours));
      rows.push({ family: "US aviation hours", fleet, parkedShare, baselineMonthlyHours, lostMonthlyFlightHours });
    }
  }
}

const exposureControls = [];
for (const [workflow, id, holding] of [
  ["increase", "inc_money_fund", {symbol: "SYNILS", name: "Local ordinary share", asset_class: "EQUITY", currency: "ILS", country: "Israel"}],
  ["global_credit", "gcr_hy", {symbol: "SYNUST", name: "US Treasury note", asset_class: "BOND", currency: "USD", country: "United States"}],
  ["global_credit", "gcr_hy", {symbol: "SYNHY", name: "High yield corporate bond", asset_class: "BOND", currency: "USD", country: "United States"}],
]) {
  const definition = model.WORKFLOWS.find(w => w.id === workflow);
  const node = model.calculateScenario(workflow, inputsFor(definition, 1)).nodes.find(n => n.id === id);
  const value = 100000;
  const matched = model.portfolioExposure(node, value, [{item: {holding}, value}]);
  exposureControls.push({workflow, id, holding, baseCurrencyValue: value, trigger: 1, pathProbability: node.conditional,
    magnitude: node.impactMagnitude, matched: matched.holdings.length, weightedAmountInBaseCurrency: matched.estimatedImpact});
}
const count = list => list.reduce((counts, name) => { counts[name] = (counts[name] || 0) + 1; return counts; }, {});
save("network.json", inventory);
fs.writeFileSync(path.join(__dirname, "simulation-cases.jsonl"), rows.map(r => JSON.stringify(r)).join("\n") + "\n");
const summary = {modelSHA256: hash, workflowCount: model.WORKFLOWS.length, arrows: inventory.length,
  provenance: count(inventory.map(n => n.source)), dates: count(inventory.map(n => n.assumptionDate)),
  horizons: count(inventory.map(n => n.horizon)), confidence: count(inventory.map(n => n.confidence)),
  correlations: count(inventory.map(n => n.correlation)), controls: checks, exposureControls,
  simulations: rows.length, casesPerFamily: count(rows.map(r => r.family))};
save("simulation-summary.json", summary);
console.log(JSON.stringify({simulations: rows.length, groups: summary.casesPerFamily, exposureControls}, null, 2));
