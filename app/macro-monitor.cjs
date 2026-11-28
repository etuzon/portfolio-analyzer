// Deterministic evaluator. Input is supplied by the authenticated application.
const fs = require("node:fs");
const model = require("../web/scenario-model.js");
const { rules, estimates, positions, currency } = JSON.parse(fs.readFileSync(0, "utf8"));
const settings = { ...model.defaultSettings(), ...rules.assumptions, research: estimates };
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
  const required = definition.kind === "independent" ? [id] : id === "unchanged" ? ["fed", "local"] : ["fed"];
  const evidence = required.map((scope) => estimates[scope]);
  const aiAssumptions = Object.fromEntries(required.filter((scope) => estimates[scope]?.method === "ai_assumption")
    .map((scope) => [scope, estimates[scope]]));
  const result = model.calculateScenario(id, settings);
  if (evidence.some((item) => !item || model.researchExpired(item)) || result.triggerProbability === null) {
    results.push({ id, status: "unavailable", matches: [] });
    continue;
  }
  const parents = new Set(result.nodes.map((node) => node.parent));
  const strongest = {};
  for (const node of result.nodes) {
    if (parents.has(node.id) || node.direction === "mixed") continue;
    const impact = model.portfolioExposure(node, gross, positions);
    const pct = gross > 0 ? 100 * impact.estimatedImpact / gross : 0;
    const side = pct > 0 ? "upside" : "downside";
    if (!rules.sides.includes(side) || Math.abs(pct) < rules.threshold) continue;
    if (strongest[side] && Math.abs(strongest[side].pct) >= Math.abs(pct)) continue;
    strongest[side] = {
      key: `${id}:${side}`, side, scenario: id, scenario_label: definition.label, outcome: node.label,
      amount: impact.estimatedImpact, pct, currency, threshold: rules.threshold,
      probability: node.absolute, magnitude: node.impactMagnitude,
      ai_assumption_scopes: Object.keys(aiAssumptions), ai_assumptions: aiAssumptions,
      evidence: evidence.flatMap((item) => item.evidence || []).slice(0, 6),
      holdings: [...new Set(impact.holdings.map(({ holding }) => holding.symbol).filter(Boolean))],
      observed_on: evidence.map((item) => item.observed_on).sort()[0],
      horizon: evidence.map((item) => item.horizon).sort()[0],
    };
  }
  results.push({ id, status: "checked", matches: Object.values(strongest) });
}
process.stdout.write(JSON.stringify(results));
