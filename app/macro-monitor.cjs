// Deterministic evaluator. Input is supplied by the authenticated application.
const fs = require("node:fs");
const model = require("../web/scenario-model.js");
const { rules, estimates, positions, currency } = JSON.parse(fs.readFileSync(0, "utf8"));
const settings = model.normalizeSettings(rules.assumptions);
settings.research = estimates;
if (estimates.fed) settings.priors = estimates.fed.probabilities;
if (estimates.local) settings.localTrigger = estimates.local.method === "ai_assumption"
  ? model.assumptionValue(estimates.local, estimates.local.selected_case) : estimates.local.probabilities.local;
for (const { id } of model.TRIGGER_MODULES) {
  const estimate = estimates[id];
  if (estimate) settings.triggerPriors[id] = estimate.method === "ai_assumption"
    ? model.assumptionValue(estimate, estimate.selected_case) : estimate.probabilities[id];
}
const gross = positions.reduce((total, position) => total + Math.abs(position.value), 0);
const results = [];
for (const definition of model.WORKFLOWS) {
  const id = definition.id;
  if (rules.scope !== "all" && rules.scope !== id) continue;
  const result = model.calculateScenario(id, settings);
  if (result.conflictingTotal !== null) {
    results.push({ id, status: "invalid_assumptions", matches: [] });
    continue;
  }
  const scopes = model.researchScopesFor(id);
  // A zero hold prior rules out both hold paths even without a local shock estimate.
  const required = scopes.includes("local") && settings.priors.unchanged === 0 ? ["fed"] : scopes;
  const evidence = required.map((scope) => estimates[scope]);
  const aiAssumptions = Object.fromEntries(required.filter((scope) => estimates[scope]?.method === "ai_assumption")
    .map((scope) => [scope, estimates[scope]]));
  if (evidence.some((item) => !item || model.researchExpired(item)) || result.triggerProbability === null) {
    results.push({ id, status: "unavailable", matches: [] });
    continue;
  }
  const parents = new Set(result.nodes.map((node) => node.parent));
  const strongest = {};
  let partial = false;
  for (const node of result.nodes) {
    if (parents.has(node.id) || node.impactKind === "qualitative" || node.absolute === 0) continue;
    const impact = model.portfolioExposure(node, gross, positions);
    if (impact.coverage === "none") continue;
    if (impact.coverage !== "complete" || !Number.isFinite(impact.estimatedImpact) || node.absolute === null) {
      partial = true;
      continue;
    }
    const pct = gross > 0 ? 100 * impact.estimatedImpact / gross : 0;
    const side = pct > 0 ? "upside" : "downside";
    if (!rules.sides.includes(side) || Math.abs(pct) < rules.threshold) continue;
    if (strongest[side] && Math.abs(strongest[side].pct) >= Math.abs(pct)) continue;
    strongest[side] = {
      key: `${id}:${side}`, side, scenario: id, scenario_label: definition.label, outcome: node.label,
      amount: impact.estimatedImpact, pct, currency, threshold: rules.threshold,
      model_version: model.MODEL_VERSION, probability: node.absolute, magnitude: node.impactMagnitude,
      impact_kind: node.impactKind, income_assumption: node.incomeAssumption,
      ai_assumption_scopes: Object.keys(aiAssumptions), ai_assumptions: aiAssumptions,
      evidence: evidence.flatMap((item) => item.evidence || []).slice(0, 6),
      holdings: [...new Set(impact.holdings.map(({ holding }) => holding.symbol).filter(Boolean))],
      observed_on: evidence.map((item) => item.observed_on).sort()[0],
      horizon: evidence.map((item) => item.horizon).sort()[0],
    };
  }
  results.push({ id, status: partial ? "partial" : "checked", matches: Object.values(strongest) });
}
process.stdout.write(JSON.stringify(results));
