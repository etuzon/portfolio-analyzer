(function exposeScenarioModel(root, factory) {
  const evidence = typeof module === "object" && module.exports ? require("./macro-evidence.js") : root.PortfolioMacroEvidence;
  const model = factory(evidence);
  if (typeof module === "object" && module.exports) module.exports = model;
  if (root) root.PortfolioScenarioModel = Object.freeze(model);
})(typeof globalThis === "object" ? globalThis : this, (evidenceCatalog) => {
  "use strict";

  const MODEL_VERSION = "macro-network-2";
  // Version 1 saved conditional inputs against different parent events.
  const redefinedConditions = new Set([
    "inc_oil", "inc_uranium", "inc_ai", "inc_quantum", "dec_ai",
    "flat_oil", "flat_gold", "flat_uranium", "flat_electricity", "flat_defense",
    "uscpi_duration", "uscpi_dollar", "gulf_inflation", "gulf_swf",
  ]);
  const FED_PRIORS = Object.freeze(["increase", "decrease", "unchanged"]);
  const isHoldBranch = (id) => id === "unchanged" || id === "quiet_hold";
  const statementWindow = { horizon: "30-minute statement window", lag: "At the announcement" };
  const nearTerm = { horizon: "One month after the decision", lag: "Days to weeks" };
  const scenario = (id, label, triggerLabel, coreEnd, nodes, exclusiveOutcomes = []) => ({
    id, label, triggerLabel, coreEnd, nodes, exclusiveOutcomes, kind: "fed", category: "United States and Israel",
  });
  const independentScenario = (id, label, triggerLabel, category, coreEnd, nodes) => ({
    id, label, triggerLabel, category, coreEnd, nodes, kind: "independent",
  });
  const tagsFor = (tags = {}) => ({
    countries: Array.isArray(tags.countries) ? tags.countries : [],
    sectors: Array.isArray(tags.sectors) ? tags.sectors : [],
    currencies: Array.isArray(tags.currencies) ? tags.currencies : [],
    assetClasses: Array.isArray(tags.assetClasses) ? tags.assetClasses : [],
    keywords: Array.isArray(tags.keywords) ? tags.keywords : [],
  });
  const inferredTags = (group, label) => {
    const text = `${group} ${label}`.toLowerCase();
    const assetClasses = [];
    const currencies = [];
    const keywords = [group];
    if (text.includes("bond") || text.includes("credit rating")) {
      assetClasses.push("BOND");
      keywords.push("government bond", "corporate bond", "fixed income", "treasury");
    }
    if (text.includes("fund")) assetClasses.push("MUTUALFUND", "ETF");
    if (text.includes("shekel")) currencies.push("ILS");
    if (text.includes("gold")) keywords.push("gold", "precious metal");
    if (text.includes("uranium")) keywords.push("uranium", "nuclear");
    return { sectors: [group], assetClasses, currencies, keywords };
  };
  const node = (id, parent, group, label, probability, direction, source = "assumption", metadata = {}) => ({
    id,
    parent,
    group,
    label,
    probability,
    direction,
    source,
    impactMagnitude: metadata.impactMagnitude ?? (source === "unestimated" ? null : direction === "mixed" ? 0.02 : 0.05),
    horizon: metadata.horizon || "3–12 months",
    lag: metadata.lag ?? (source === "unestimated" ? null : "1–3 months"),
    persistence: metadata.persistence ?? null,
    asOf: metadata.asOf || (source === "unestimated" ? "08/12/2026" : "05/09/2026"),
    tags: tagsFor(metadata.tags || inferredTags(group, label)),
    impactKind: metadata.impactKind,
    evidence: evidenceCatalog.existingEdges[id] || null,
  });
  const unestimated = (id, parent, group, label, direction, metadata = {}) =>
    node(id, parent, group, label, null, direction, "unestimated", metadata);

  const SCENARIOS = Object.freeze([
    scenario("increase", "US interest rates increase", "Federal Reserve raises interest rates", "inc_housing", [
      unestimated("inc_target_surprise", "", "Interest rates", "Fed target surprise is at least 1 bp above futures pricing", "mixed", statementWindow),
      unestimated("inc_guidance_up", "", "Interest rates", "One-year expected US policy rates reprice upward", "mixed", statementWindow),
      unestimated("inc_2y_up", "inc_target_surprise", "Government bonds", "Two-year US Treasury yield rises during the statement window", "negative", statementWindow),
      unestimated("inc_10y_up", "inc_guidance_up", "Government bonds", "Ten-year US Treasury yield rises during the statement window", "negative", statementWindow),
      unestimated("inc_nasdaq_repricing", "inc_target_surprise", "US equities", "Nasdaq Composite falls following the tightening surprise", "negative", nearTerm),
      unestimated("inc_usd_repricing", "inc_guidance_up", "Currencies", "US dollar strengthens after a higher expected policy path", "mixed", nearTerm),
      unestimated("inc_tech_funding", "inc_nasdaq_repricing", "High-tech", "Israeli high-tech funding contracts", "negative"),
      unestimated("inc_fx_hedges", "inc_nasdaq_repricing", "Currencies", "Israeli institutions buy foreign currency to rebalance hedges", "mixed", nearTerm),
      unestimated("inc_ils_depreciates", "inc_fx_hedges", "Currencies", "Shekel weakens against the dollar", "mixed", nearTerm),
      node("inc_cpi", "inc_ils_depreciates", "Core transmission", "Israeli CPI rises", 0.75, "negative", "provided"),
      node("inc_boi", "inc_cpi", "Core transmission", "Bank of Israel raises interest rates", 0.85, "negative", "provided"),
      node("inc_housing", "inc_boi", "Real estate and construction", "Housing activity and prices freeze or fall", 0.70, "negative", "provided"),
      unestimated("inc_bank_interest_income", "inc_boi", "Banks", "Banks earn more interest when assets reprice ahead of deposits", "positive", {impactKind: "qualitative"}),
      unestimated("inc_bank_credit_cost", "inc_boi", "Banks", "Higher debt service increases credit-loss provisions", "negative", {impactKind: "qualitative"}),
      node("inc_cards", "inc_boi", "Credit-card companies", "Funding costs and delinquencies pressure card-company earnings", 0.72, "negative"),
      node("inc_nonbank", "inc_boi", "Non-bank lenders", "Funding costs and borrower risk pressure non-bank lenders", 0.78, "negative"),
      node("inc_discretionary", "inc_boi", "Consumer discretionary", "Discretionary demand weakens", 0.68, "negative"),
      node("inc_staples", "inc_cpi", "Consumer staples", "Staples remain relatively defensive despite input inflation", 0.62, "mixed"),
      node("inc_exporters", "inc_ils_depreciates", "Exporters", "A weaker shekel supports exporters' shekel revenue", 0.66, "positive"),
      node("inc_importers", "inc_ils_depreciates", "Importers and retail", "Imported costs compress importer and retail margins", 0.75, "negative"),
      node("inc_industrials", "inc_boi", "Industrials", "Financing costs and softer demand slow industrial activity", 0.64, "negative"),
      node("inc_energy", "inc_cpi", "Energy and materials", "Currency and input-cost volatility increases", 0.60, "mixed"),
      node("inc_healthcare", "inc_boi", "Healthcare", "Defensive demand offsets financing pressure", 0.58, "mixed"),
      node("inc_utilities", "inc_boi", "Utilities and telecom", "Debt-heavy utilities and telecom face valuation pressure", 0.72, "negative"),
      node("inc_insurers", "inc_boi", "Insurance", "Higher reinvestment income is offset by asset and credit risk", 0.63, "mixed"),
      unestimated("inc_oil", "inc_usd_repricing", "Oil", "A stronger dollar and weaker growth pressure oil unless war disrupts supply", "mixed"),
      unestimated("inc_gold_real", "inc_guidance_up", "Gold", "Higher real yields pressure gold while geopolitical demand provides support", "mixed"),
      unestimated("inc_uranium", "inc_nasdaq_repricing", "Uranium", "Structural nuclear demand offsets tighter financing conditions", "mixed"),
      unestimated("inc_ai", "inc_nasdaq_repricing", "Artificial intelligence", "AI valuations and startup funding compress", "negative"),
      node("inc_electricity", "inc_ai", "Electricity and power infrastructure", "AI power demand supports electricity investment despite financing pressure", 0.70, "mixed"),
      unestimated("inc_quantum", "inc_nasdaq_repricing", "Quantum computing", "Early-stage quantum funding and valuations contract", "negative"),
      node("inc_gov_bond", "inc_boi", "Government bonds", "Shekel government-bond prices fall as yields rise", 0.82, "negative"),
      node("inc_corp_spread", "inc_boi", "Corporate bonds", "Corporate credit spreads widen", 0.70, "negative"),
      node("inc_ig_bond", "inc_corp_spread", "Corporate bonds", "Investment-grade corporate-bond prices fall", 0.75, "negative"),
      node("inc_hy_bond", "inc_corp_spread", "Corporate bonds", "High-yield corporate-bond prices fall", 0.82, "negative"),
      node("inc_money_fund", "inc_boi", "Shekel money-market funds", "Shekel money-market fund yield rises", 0.90, "positive"),
      node("inc_bond_fund", "inc_gov_bond", "Shekel bond mutual funds", "Shekel bond-fund net asset value comes under pressure", 0.78, "negative"),
      node("inc_corp_rating", "inc_corp_spread", "Corporate credit ratings", "Corporate downgrade and negative-outlook risk rises", 0.62, "negative"),
      node("inc_sovereign_rating", "inc_cpi", "Sovereign credit rating", "Sovereign rating pressure rises if inflation and fiscal stress persist", 0.45, "negative"),
    ]),
    scenario("decrease", "US interest rates decrease", "Federal Reserve cuts interest rates", "dec_ta125", [
      unestimated("dec_target_surprise", "", "Interest rates", "Fed target surprise is at least 1 bp below futures pricing", "mixed", statementWindow),
      unestimated("dec_guidance_down", "", "Interest rates", "One-year expected US policy rates reprice downward", "mixed", statementWindow),
      unestimated("dec_2y_down", "dec_target_surprise", "Government bonds", "Two-year US Treasury yield falls during the statement window", "positive", statementWindow),
      unestimated("dec_10y_down", "dec_guidance_down", "Government bonds", "Ten-year US Treasury yield falls during the statement window", "positive", statementWindow),
      unestimated("dec_equity_repricing", "dec_target_surprise", "US equities", "Nasdaq Composite rises following the easing surprise", "positive", nearTerm),
      unestimated("dec_risk_on", "", "Core transmission", "Global risk-on sentiment increases", "positive", nearTerm),
      unestimated("dec_tech_funding", "dec_risk_on", "High-tech", "Israeli high-tech funding and M&A surge", "positive"),
      unestimated("dec_ils_appreciates", "dec_risk_on", "Currencies", "Shekel strengthens against the dollar", "mixed", nearTerm),
      node("dec_boi", "dec_ils_appreciates", "Core transmission", "Bank of Israel cuts interest rates", 0.80, "positive", "provided"),
      node("dec_ta125", "dec_boi", "Israeli equities", "TA-125 rallies", 0.70, "positive", "provided"),
      node("dec_banks", "dec_boi", "Banks", "Lower credit losses offset pressure on bank interest margins", 0.65, "mixed"),
      node("dec_cards", "dec_boi", "Credit-card companies", "Cheaper funding and stronger spending support card companies", 0.72, "positive"),
      node("dec_nonbank", "dec_boi", "Non-bank lenders", "Refinancing conditions improve for non-bank lenders", 0.75, "positive"),
      node("dec_realestate", "dec_boi", "Real estate and construction", "Housing and construction activity recovers", 0.68, "positive"),
      node("dec_discretionary", "dec_boi", "Consumer discretionary", "Discretionary demand strengthens", 0.70, "positive"),
      node("dec_staples", "dec_ils_appreciates", "Consumer staples", "Lower imported costs support staple-company margins", 0.65, "positive"),
      node("dec_exporters", "dec_ils_appreciates", "Exporters", "A stronger shekel pressures exporters' translated revenue", 0.65, "negative"),
      node("dec_importers", "dec_ils_appreciates", "Importers and retail", "A stronger shekel improves importer and retail margins", 0.74, "positive"),
      node("dec_industrials", "dec_boi", "Industrials", "Cheaper finance supports industrial investment", 0.62, "positive"),
      node("dec_energy", "dec_ils_appreciates", "Energy and materials", "Currency relief is offset by global-cycle uncertainty", 0.58, "mixed"),
      node("dec_healthcare", "dec_boi", "Healthcare", "Lower financing costs modestly support healthcare", 0.60, "positive"),
      node("dec_utilities", "dec_boi", "Utilities and telecom", "Financing relief supports debt-heavy utilities and telecom", 0.78, "positive"),
      node("dec_insurers", "dec_boi", "Insurance", "Bond gains are offset by lower reinvestment yields", 0.65, "mixed"),
      node("dec_oil", "dec_risk_on", "Oil", "A weaker dollar and stronger demand support oil prices", 0.68, "positive"),
      unestimated("dec_gold_real", "dec_guidance_down", "Gold", "Lower real yields and a softer dollar support gold", "positive"),
      node("dec_uranium", "dec_risk_on", "Uranium", "Risk-on capital and nuclear investment support uranium", 0.65, "positive"),
      unestimated("dec_ai", "dec_equity_repricing", "Artificial intelligence", "AI funding and valuation multiples expand", "positive"),
      node("dec_electricity", "dec_ai", "Electricity and power infrastructure", "Cheaper capital and AI demand accelerate power investment", 0.75, "positive"),
      node("dec_quantum", "dec_risk_on", "Quantum computing", "Early-stage quantum funding expands", 0.78, "positive"),
      node("dec_gov_bond", "dec_boi", "Government bonds", "Shekel government-bond prices rise as yields fall", 0.82, "positive"),
      node("dec_corp_spread", "dec_boi", "Corporate bonds", "Corporate credit spreads tighten", 0.72, "positive"),
      node("dec_ig_bond", "dec_corp_spread", "Corporate bonds", "Investment-grade corporate-bond prices rise", 0.80, "positive"),
      node("dec_hy_bond", "dec_corp_spread", "Corporate bonds", "High-yield corporate-bond prices rise", 0.75, "positive"),
      node("dec_money_fund", "dec_boi", "Shekel money-market funds", "Shekel money-market fund yield falls", 0.90, "negative"),
      node("dec_bond_fund", "dec_gov_bond", "Shekel bond mutual funds", "Shekel bond-fund net asset value rises", 0.80, "positive"),
      node("dec_corp_rating", "dec_corp_spread", "Corporate credit ratings", "Corporate rating outlooks improve", 0.55, "positive"),
      node("dec_sovereign_rating", "dec_ils_appreciates", "Sovereign credit rating", "Sovereign rating pressure eases if domestic risk also recedes", 0.50, "positive"),
    ]),
    scenario("unchanged", "Fed hold with an Israeli shock", "Fed unchanged plus Israeli war, geopolitical, or fiscal shock", "flat_gov_yield", [
      node("flat_rating", "", "Core transmission", "Israeli sovereign credit-rating risk rises", 0.65, "negative", "provided"),
      node("flat_gov_yield", "flat_rating", "Government bonds", "Government-bond yields spike independently of the US", 0.70, "negative", "provided"),
      node("flat_shekel", "flat_rating", "Core transmission", "Domestic risk premium weakens the shekel", 0.75, "negative"),
      node("flat_boi", "flat_shekel", "Core transmission", "Bank of Israel keeps policy restrictive or raises rates", 0.68, "negative"),
      node("flat_tech", "flat_rating", "High-tech", "Geopolitical risk reduces high-tech funding and exits", 0.75, "negative"),
      node("flat_banks", "flat_gov_yield", "Banks", "Credit losses and funding volatility pressure banks", 0.70, "negative"),
      node("flat_cards", "flat_boi", "Credit-card companies", "Household stress raises card delinquencies", 0.72, "negative"),
      node("flat_nonbank", "flat_boi", "Non-bank lenders", "Funding and borrower risk pressure non-bank lenders", 0.80, "negative"),
      node("flat_realestate", "flat_boi", "Real estate and construction", "Financing and demand weaken in real estate and construction", 0.78, "negative"),
      node("flat_discretionary", "flat_boi", "Consumer discretionary", "Domestic uncertainty weakens discretionary demand", 0.75, "negative"),
      node("flat_staples", "flat_shekel", "Consumer staples", "Imported inflation pressures staple-company margins", 0.66, "negative"),
      node("flat_exporters", "flat_shekel", "Exporters", "Currency support is offset by country-risk disruption", 0.62, "mixed"),
      node("flat_importers", "flat_shekel", "Importers and retail", "Currency weakness sharply raises imported costs", 0.82, "negative"),
      node("flat_industrials", "flat_boi", "Industrials", "Risk, labor constraints, and finance costs slow industry", 0.72, "negative"),
      node("flat_energy", "flat_shekel", "Energy and materials", "Supply and currency volatility pressure energy and materials", 0.68, "negative"),
      node("flat_healthcare", "flat_rating", "Healthcare", "Operational and fiscal pressure affects healthcare providers", 0.62, "negative"),
      node("flat_utilities", "flat_gov_yield", "Utilities and telecom", "Higher sovereign yields raise financing costs", 0.70, "negative"),
      node("flat_insurers", "flat_gov_yield", "Insurance", "Bond repricing and credit risk pressure insurers' assets", 0.70, "negative"),
      unestimated("flat_security", "", "War and operations", "The specified domestic shock includes a regional war", "mixed"),
      unestimated("flat_oil", "flat_security", "Oil", "Regional war adds a supply-risk premium to oil", "positive"),
      unestimated("flat_gold", "flat_security", "Gold", "War increases safe-haven demand for gold", "positive"),
      unestimated("flat_uranium", "flat_security", "Uranium", "Energy-security demand supports uranium amid supply uncertainty", "mixed"),
      node("flat_ai", "flat_tech", "Artificial intelligence", "Israeli AI funding, valuations, and operating continuity weaken", 0.80, "negative"),
      unestimated("flat_electricity", "flat_security", "Electricity and power infrastructure", "War raises electricity infrastructure and operating risk", "negative"),
      node("flat_quantum", "flat_tech", "Quantum computing", "Israeli quantum research and early-stage funding weaken", 0.72, "negative"),
      unestimated("flat_defense", "flat_security", "Defense and security", "War increases demand for defense and security companies", "positive"),
      node("flat_corp_spread", "flat_rating", "Corporate bonds", "Corporate credit spreads widen", 0.78, "negative"),
      node("flat_ig_bond", "flat_corp_spread", "Corporate bonds", "Investment-grade corporate-bond prices fall", 0.74, "negative"),
      node("flat_hy_bond", "flat_corp_spread", "Corporate bonds", "High-yield corporate-bond prices fall sharply", 0.85, "negative"),
      node("flat_money_fund", "flat_boi", "Shekel money-market funds", "Shekel money-market fund yield stays high or rises", 0.80, "positive"),
      node("flat_bond_fund", "flat_gov_yield", "Shekel bond mutual funds", "Shekel bond-fund net asset value falls", 0.82, "negative"),
      node("flat_corp_rating", "flat_corp_spread", "Corporate credit ratings", "Corporate downgrade and negative-outlook risk rises", 0.78, "negative"),
    ]),
    scenario("quiet_hold", "Fed hold without an Israeli shock", "Fed holds with no specified Israeli shock", null, [
      unestimated("quiet_guidance_up", "", "Interest rates", "One-year expected US policy rates reprice upward", "mixed", statementWindow),
      unestimated("quiet_guidance_down", "", "Interest rates", "One-year expected US policy rates reprice downward", "mixed", statementWindow),
    ], ["quiet_guidance_up", "quiet_guidance_down"]),
  ]);

  const TRIGGER_MODULES = Object.freeze([
    independentScenario("china_downturn", "China property and demand downturn", "China property and debt stress intensifies", "China", "chn_israel_exports", [
      node("chn_demand", "", "China demand", "Chinese domestic demand weakens", 0.75, "negative", "assumption", { impactMagnitude: 0.06, confidence: "High", tags: { countries: ["China"], sectors: ["China"], keywords: ["China", "Chinese"] } }),
      node("chn_commodities", "chn_demand", "Commodities", "China commodity imports contract", 0.70, "negative", "assumption", { impactMagnitude: 0.08, tags: { sectors: ["Materials", "Energy", "Mining"], keywords: ["commodity", "mining", "copper", "iron", "steel"] } }),
      node("chn_metals", "chn_commodities", "Metals and mining", "Industrial metal prices weaken", 0.75, "negative", "assumption", { impactMagnitude: 0.10, tags: { sectors: ["Materials", "Mining"], keywords: ["copper", "iron", "steel", "metals", "mining"] } }),
      node("chn_oil", "chn_commodities", "Oil", "Oil demand and prices weaken", 0.60, "negative", "assumption", { impactMagnitude: 0.08, tags: { sectors: ["Energy", "Oil & Gas"], keywords: ["oil", "petroleum", "energy"] } }),
      node("chn_exporters", "chn_commodities", "Global exporters", "Global industrial exporters lose demand", 0.65, "negative", "assumption", { impactMagnitude: 0.07, tags: { sectors: ["Industrials", "Materials"], keywords: ["industrial", "export", "manufacturing"] } }),
      node("chn_israel_exports", "chn_exporters", "Israeli exporters", "Israeli industrial, water, agritech, and chip exports weaken", 0.55, "negative", "assumption", { impactMagnitude: 0.06, horizon: "6–18 months", tags: { countries: ["Israel"], sectors: ["Industrials", "Technology"], keywords: ["water", "agritech", "semiconductor", "industrial"] } }),
      node("chn_cny", "chn_demand", "Currencies", "Renminbi weakens and Asian currencies face pressure", 0.72, "mixed", "assumption", { impactMagnitude: 0.05, tags: { currencies: ["CNY", "CNH"], keywords: ["China", "Asia"] } }),
    ]),
    independentScenario("china_stimulus", "China stimulus and demand recovery", "China launches effective fiscal and property stimulus", "China", "chs_israel_exports", [
      node("chs_activity", "", "China demand", "Infrastructure and household activity recover", 0.70, "positive", "assumption", { impactMagnitude: 0.06, tags: { countries: ["China"], keywords: ["China", "Chinese"] } }),
      node("chs_demand", "chs_activity", "Commodities and technology", "Commodity and technology demand rises", 0.75, "positive", "assumption", { impactMagnitude: 0.08, tags: { sectors: ["Materials", "Energy", "Technology"], keywords: ["commodity", "mining", "semiconductor", "technology"] } }),
      node("chs_exporters", "chs_demand", "Global exporters", "Global exporters and Asian supply chains strengthen", 0.65, "positive", "assumption", { impactMagnitude: 0.07, tags: { sectors: ["Industrials", "Technology", "Materials"], keywords: ["industrial", "export", "manufacturing"] } }),
      node("chs_israel_exports", "chs_exporters", "Israeli exporters", "Israeli technology, water, and industrial exports strengthen", 0.55, "positive", "assumption", { impactMagnitude: 0.06, horizon: "6–18 months", tags: { countries: ["Israel"], sectors: ["Industrials", "Technology"], keywords: ["water", "agritech", "semiconductor", "industrial"] } }),
      node("chs_metals", "chs_demand", "Metals and mining", "Industrial metals and uranium gain demand support", 0.72, "positive", "assumption", { impactMagnitude: 0.09, tags: { sectors: ["Materials", "Mining"], keywords: ["uranium", "copper", "iron", "metals", "mining"] } }),
    ]),
    independentScenario("china_trade", "US–China trade and technology escalation", "US–China tariffs and export controls escalate", "China", "cht_israel_tech", [
      node("cht_tariffs", "", "Global trade", "Tariffs and export controls broaden", 0.80, "negative", "assumption", { impactMagnitude: 0.05, tags: { countries: ["China", "United States"], sectors: ["Industrials"], keywords: ["trade", "export", "manufacturing"] } }),
      node("cht_chips", "cht_tariffs", "Semiconductors", "Semiconductor and critical-mineral supply is disrupted", 0.70, "negative", "assumption", { impactMagnitude: 0.10, tags: { sectors: ["Semiconductors", "Technology", "Materials"], keywords: ["semiconductor", "chip", "rare earth", "critical mineral"] } }),
      node("cht_ai_cost", "cht_chips", "Artificial intelligence", "AI and electronics costs rise", 0.75, "negative", "assumption", { impactMagnitude: 0.08, tags: { sectors: ["Technology", "Semiconductors"], keywords: ["AI", "artificial intelligence", "electronics", "chip"] } }),
      node("cht_israel_tech", "cht_ai_cost", "Israeli high-tech", "Israeli high-tech margins, funding, and exports weaken", 0.65, "negative", "assumption", { impactMagnitude: 0.08, tags: { countries: ["Israel"], sectors: ["Technology", "Semiconductors"], keywords: ["software", "cyber", "AI", "semiconductor"] } }),
      node("cht_minerals", "cht_chips", "Critical minerals", "Strategic-mineral prices and substitution investment rise", 0.72, "positive", "assumption", { impactMagnitude: 0.12, tags: { sectors: ["Materials", "Mining"], keywords: ["rare earth", "critical mineral", "uranium", "lithium"] } }),
    ]),
    independentScenario("europe_recession", "Eurozone recession and ECB response", "Eurozone demand contracts materially", "Europe", "eur_israel_exports", [
      node("eur_imports", "", "European demand", "European import demand falls", 0.75, "negative", "assumption", { impactMagnitude: 0.06, tags: { countries: ["Europe"], keywords: ["Europe", "European", "Eurozone"] } }),
      node("eur_industry", "eur_imports", "Industrials", "European industry and discretionary activity weaken", 0.65, "negative", "assumption", { impactMagnitude: 0.08, tags: { sectors: ["Industrials", "Consumer Cyclical"], keywords: ["industrial", "automotive", "consumer discretionary"] } }),
      node("eur_israel_exports", "eur_industry", "Israeli exporters", "Israeli exports, tourism, and business services to Europe weaken", 0.60, "negative", "assumption", { impactMagnitude: 0.06, tags: { countries: ["Israel"], sectors: ["Industrials", "Technology", "Travel"], keywords: ["export", "tourism", "software", "industrial"] } }),
      node("eur_ecb", "eur_imports", "Interest rates", "ECB easing lowers euro bond yields", 0.70, "positive", "assumption", { impactMagnitude: 0.05, tags: { currencies: ["EUR"], assetClasses: ["BOND"], keywords: ["European bond", "euro bond"] } }),
      node("eur_currency", "eur_ecb", "Currencies", "Euro weakens against the dollar", 0.65, "mixed", "assumption", { impactMagnitude: 0.05, tags: { currencies: ["EUR"], keywords: ["euro"] } }),
    ]),
    independentScenario("japan_carry", "Japan rate shock and carry-trade unwind", "Bank of Japan tightening triggers a yen carry unwind", "Japan", "jpy_risk_assets", [
      node("jpy_selloff", "", "Global equities", "Global risk assets sell off", 0.70, "negative", "assumption", { impactMagnitude: 0.10, lag: "Days to weeks", tags: { assetClasses: ["EQUITY", "ETF", "MUTUALFUND"], keywords: ["equity", "stock", "growth"] } }),
      node("jpy_risk_assets", "jpy_selloff", "Israeli high-tech", "Israeli technology valuations and funding come under pressure", 0.65, "negative", "assumption", { impactMagnitude: 0.08, tags: { countries: ["Israel"], sectors: ["Technology"], keywords: ["software", "cyber", "AI", "technology"] } }),
      node("jpy_havens", "", "Gold and government bonds", "Safe-haven demand supports gold and high-quality government bonds", 0.60, "positive", "assumption", { impactMagnitude: 0.05, tags: { assetClasses: ["BOND"], keywords: ["gold", "government bond", "treasury"] } }),
    ]),
    independentScenario("india_asean_growth", "India and ASEAN growth acceleration", "India and ASEAN manufacturing growth accelerates", "Asia", "ias_israel_exports", [
      node("ias_manufacturing", "", "Asian manufacturing", "Manufacturing and infrastructure investment rises", 0.70, "positive", "assumption", { impactMagnitude: 0.06, horizon: "6–18 months", tags: { countries: ["India", "Singapore", "Vietnam", "Indonesia"], sectors: ["Industrials"], keywords: ["India", "ASEAN", "manufacturing"] } }),
      node("ias_demand", "ias_manufacturing", "Energy and materials", "Energy and raw-material demand rises", 0.65, "positive", "assumption", { impactMagnitude: 0.07, tags: { sectors: ["Energy", "Materials"], keywords: ["oil", "gas", "commodity", "materials"] } }),
      node("ias_oil", "ias_demand", "Oil", "Structural Asian demand supports oil prices", 0.60, "positive", "assumption", { impactMagnitude: 0.07, tags: { sectors: ["Energy", "Oil & Gas"], keywords: ["oil", "petroleum", "energy"] } }),
      node("ias_israel_exports", "ias_manufacturing", "Israeli exporters", "Demand for Israeli water, agritech, cyber, and defense solutions rises", 0.60, "positive", "assumption", { impactMagnitude: 0.07, horizon: "6–24 months", tags: { countries: ["Israel"], sectors: ["Technology", "Industrials", "Defense"], keywords: ["water", "agritech", "cyber", "defense"] } }),
    ]),
    independentScenario("taiwan_conflict", "Taiwan Strait semiconductor disruption", "A Taiwan Strait blockade or conflict disrupts trade", "Asia", "twn_israel_tech", [
      node("twn_chips", "", "Semiconductors", "Advanced semiconductor supply is disrupted", 0.90, "negative", "assumption", { impactMagnitude: 0.18, lag: "Days to weeks", tags: { countries: ["Taiwan"], sectors: ["Semiconductors", "Technology"], keywords: ["semiconductor", "chip", "electronics"] } }),
      node("twn_costs", "twn_chips", "Artificial intelligence", "AI, data-center, automotive, and electronics costs spike", 0.80, "negative", "assumption", { impactMagnitude: 0.12, tags: { sectors: ["Technology", "Semiconductors", "Automotive"], keywords: ["AI", "data center", "chip", "electronics"] } }),
      node("twn_equities", "twn_costs", "Global equities", "Global equities reprice growth and supply-chain risk", 0.75, "negative", "assumption", { impactMagnitude: 0.15, tags: { assetClasses: ["EQUITY", "ETF", "MUTUALFUND"], keywords: ["equity", "stock", "growth"] } }),
      node("twn_israel_tech", "twn_equities", "Israeli high-tech", "Israeli chip, AI, and hardware companies face valuation and supply pressure", 0.65, "negative", "assumption", { impactMagnitude: 0.12, tags: { countries: ["Israel"], sectors: ["Technology", "Semiconductors"], keywords: ["AI", "chip", "hardware", "semiconductor"] } }),
      node("twn_gold", "twn_chips", "Gold", "Geopolitical safe-haven demand supports gold", 0.78, "positive", "assumption", { impactMagnitude: 0.10, tags: { keywords: ["gold", "precious metal"] } }),
    ]),
    independentScenario("gulf_opec", "Gulf and OPEC oil-supply shock", "OPEC supply restraint or Gulf disruption lifts oil", "Middle East", "gulf_bonds", [
      unestimated("gulf_brent_jump", "", "Oil", "Front-month Brent closes at least 10% above its pre-event close within five trading days", "positive", {horizon: "Five trading days", lag: "Days to weeks"}),
      unestimated("gulf_inflation", "gulf_brent_jump", "Global inflation", "Transport, manufacturing, and food inflation rises", "negative"),
      node("gulf_rates", "gulf_inflation", "Interest rates", "Central banks keep rates higher for longer", 0.65, "negative", "assumption", { impactMagnitude: 0.05, tags: { sectors: ["Real Estate", "Financial Services"], keywords: ["real estate", "mortgage", "lender"] } }),
      node("gulf_bonds", "gulf_rates", "Government and corporate bonds", "Bond prices fall and refinancing pressure rises", 0.70, "negative", "assumption", { impactMagnitude: 0.07, tags: { assetClasses: ["BOND"], keywords: ["bond", "fixed income"] } }),
      unestimated("gulf_swf", "gulf_brent_jump", "Gulf investment", "Higher Gulf revenue supports sovereign investment and regional projects", "positive", {horizon: "6–24 months"}),
    ]),
    independentScenario("russia_ukraine", "Russia–Ukraine war escalation", "Russia–Ukraine war disrupts energy, grain, and fertilizer supply", "Europe", "ruk_israel_imports", [
      node("ruk_supply", "", "Energy and agriculture", "Energy, grain, and fertilizer prices rise", 0.75, "negative", "assumption", { impactMagnitude: 0.12, tags: { sectors: ["Energy", "Agriculture", "Materials"], keywords: ["oil", "gas", "grain", "fertilizer"] } }),
      node("ruk_eu_cpi", "ruk_supply", "European inflation", "European inflation and industrial costs rise", 0.70, "negative", "assumption", { impactMagnitude: 0.07, tags: { countries: ["Europe"], sectors: ["Industrials"], keywords: ["Europe", "industrial", "manufacturing"] } }),
      node("ruk_israel_imports", "ruk_eu_cpi", "Israeli importers", "Israeli food, agriculture, and industrial import costs rise", 0.60, "negative", "assumption", { impactMagnitude: 0.07, tags: { countries: ["Israel"], sectors: ["Consumer Defensive", "Industrials", "Agriculture"], keywords: ["food", "agriculture", "industrial", "import"] } }),
      node("ruk_defense", "ruk_supply", "Defense and security", "European and global defense spending rises", 0.80, "positive", "assumption", { impactMagnitude: 0.10, horizon: "6–24 months", tags: { sectors: ["Defense", "Aerospace"], keywords: ["defense", "aerospace", "security"] } }),
      node("ruk_gold", "ruk_supply", "Gold", "War-risk hedging supports gold", 0.70, "positive", "assumption", { impactMagnitude: 0.08, tags: { keywords: ["gold", "precious metal"] } }),
    ]),
    independentScenario("global_credit", "Global credit and refinancing shock", "A major borrower, bank, or fund triggers a global credit event", "Global finance", "gcr_lenders", [
      node("gcr_spreads", "", "Credit markets", "Global credit spreads widen", 0.85, "negative", "assumption", { impactMagnitude: 0.08, lag: "Days to weeks", tags: { assetClasses: ["BOND"], keywords: ["credit", "corporate bond", "high yield"] } }),
      node("gcr_downgrades", "gcr_spreads", "Corporate credit ratings", "Corporate downgrades and refinancing failures rise", 0.70, "negative", "assumption", { impactMagnitude: 0.10, tags: { assetClasses: ["BOND"], keywords: ["corporate bond", "credit", "debt"] } }),
      node("gcr_lenders", "gcr_downgrades", "Banks and non-bank lenders", "Loan losses and funding pressure hit banks, card companies, and non-bank lenders", 0.75, "negative", "assumption", { impactMagnitude: 0.12, tags: { sectors: ["Financial Services", "Banks", "Credit Services"], keywords: ["bank", "credit", "card", "lender", "finance"] } }),
      node("gcr_hy", "gcr_downgrades", "Corporate bonds", "High-yield and lower-rated corporate bonds fall sharply", 0.82, "negative", "assumption", { impactMagnitude: 0.14, tags: { assetClasses: ["BOND"], keywords: ["high yield", "corporate bond", "credit"] } }),
      node("gcr_gold", "gcr_spreads", "Gold and government bonds", "Liquidity and safe-haven flows support gold and top-rated sovereign bonds", 0.62, "positive", "assumption", { impactMagnitude: 0.06, tags: { assetClasses: ["BOND"], keywords: ["gold", "treasury", "government bond"] } }),
    ]),
    independentScenario("trade_logistics", "Trade, shipping, and logistics disruption", "Tariffs, Red Sea risk, or Suez disruption restricts trade", "Global trade", "log_israel_margins", [
      node("log_freight", "", "Shipping and logistics", "Freight, delay, and insurance costs rise", 0.80, "negative", "assumption", { impactMagnitude: 0.10, lag: "Days to weeks", tags: { sectors: ["Transportation", "Industrials"], keywords: ["shipping", "logistics", "freight", "airline"] } }),
      node("log_imports", "log_freight", "Importers and retail", "Imported input and inventory costs rise", 0.75, "negative", "assumption", { impactMagnitude: 0.07, tags: { sectors: ["Consumer Cyclical", "Consumer Defensive", "Industrials"], keywords: ["retail", "import", "consumer", "industrial"] } }),
      node("log_israel_margins", "log_imports", "Israeli economy", "Israeli CPI rises and importer margins contract", 0.70, "negative", "assumption", { impactMagnitude: 0.06, tags: { countries: ["Israel"], sectors: ["Consumer Cyclical", "Industrials"], keywords: ["retail", "import", "shipping", "industrial"] } }),
      node("log_defense", "log_freight", "Defense and cyber", "Maritime defense and logistics-cyber demand rises", 0.65, "positive", "assumption", { impactMagnitude: 0.07, tags: { sectors: ["Defense", "Technology"], keywords: ["defense", "cyber", "security"] } }),
    ]),
    independentScenario("climate_shock", "Climate and extreme-weather shock", "Heat, drought, flood, or wildfire disrupts production", "Climate", "clm_israel_costs", [
      node("clm_supply", "", "Food, power, and insurance", "Food supply, electricity systems, and insured assets come under pressure", 0.75, "negative", "assumption", { impactMagnitude: 0.09, horizon: "3–24 months", tags: { sectors: ["Agriculture", "Utilities", "Insurance"], keywords: ["food", "agriculture", "utility", "insurance"] } }),
      node("clm_prices", "clm_supply", "Inflation", "Food and electricity inflation rises", 0.70, "negative", "assumption", { impactMagnitude: 0.06, tags: { sectors: ["Consumer Defensive", "Utilities"], keywords: ["food", "electricity", "utility"] } }),
      node("clm_israel_costs", "clm_prices", "Israeli economy", "Israeli households, agriculture, and insurers face higher costs", 0.65, "negative", "assumption", { impactMagnitude: 0.07, tags: { countries: ["Israel"], sectors: ["Agriculture", "Insurance", "Utilities"], keywords: ["food", "agriculture", "insurance", "utility"] } }),
      node("clm_water", "clm_supply", "Water and adaptation", "Water, grid, cooling, and climate-adaptation investment rises", 0.72, "positive", "assumption", { impactMagnitude: 0.09, horizon: "6–36 months", tags: { sectors: ["Industrials", "Utilities", "Technology"], keywords: ["water", "grid", "cooling", "climate"] } }),
    ]),
    independentScenario("regulation_shock", "Technology, finance, and tax regulation shock", "Major AI, banking, pharmaceutical, or tax rules tighten", "Regulation", "reg_tech", [
      node("reg_compliance", "", "Regulation", "Compliance costs and business-model constraints rise", 0.70, "negative", "assumption", { impactMagnitude: 0.05, horizon: "6–24 months", tags: { keywords: ["regulated", "platform", "technology", "finance", "pharma"] } }),
      node("reg_tech", "reg_compliance", "Artificial intelligence and technology", "AI and platform margins and valuations come under pressure", 0.65, "negative", "assumption", { impactMagnitude: 0.09, tags: { sectors: ["Technology"], keywords: ["AI", "software", "platform", "technology"] } }),
      node("reg_finance", "reg_compliance", "Banks and lenders", "Capital, consumer-credit, and reporting rules pressure financial firms", 0.65, "negative", "assumption", { impactMagnitude: 0.07, tags: { sectors: ["Financial Services", "Banks", "Credit Services"], keywords: ["bank", "credit", "card", "lender", "finance"] } }),
      node("reg_pharma", "reg_compliance", "Healthcare and pharmaceuticals", "Drug-pricing and approval changes reprice healthcare earnings", 0.60, "mixed", "assumption", { impactMagnitude: 0.08, tags: { sectors: ["Healthcare"], keywords: ["pharma", "drug", "biotech", "health"] } }),
    ]),
    independentScenario("ai_power", "AI, electricity, nuclear, and uranium boom", "AI data-center investment accelerates", "Technology and energy", "aip_suppliers", [
      node("aip_electricity", "", "Electricity and data centers", "Data-center electricity demand rises rapidly", 0.85, "positive", "assumption", { impactMagnitude: 0.10, horizon: "1–5 years", tags: { sectors: ["Utilities", "Technology"], keywords: ["data center", "electricity", "power", "AI"] } }),
      node("aip_grid", "aip_electricity", "Grid, nuclear, and uranium", "Grid, gas, nuclear, and uranium investment rises", 0.70, "positive", "assumption", { impactMagnitude: 0.12, horizon: "1–5 years", tags: { sectors: ["Utilities", "Energy", "Industrials"], keywords: ["grid", "power", "nuclear", "uranium", "gas"] } }),
      node("aip_suppliers", "aip_grid", "Power infrastructure", "Power-equipment, utility, and uranium suppliers gain demand", 0.75, "positive", "assumption", { impactMagnitude: 0.14, horizon: "1–5 years", tags: { sectors: ["Utilities", "Industrials", "Energy"], keywords: ["grid", "power", "electrical", "nuclear", "uranium"] } }),
      node("aip_inflation", "aip_electricity", "Power prices", "Grid bottlenecks lift local electricity prices", 0.65, "negative", "assumption", { impactMagnitude: 0.06, tags: { sectors: ["Utilities", "Industrials"], keywords: ["electricity", "power", "data center"] } }),
      unestimated("aip_quantum", "aip_electricity", "Quantum computing", "AI infrastructure spillovers support quantum research and funding", "positive", { horizon: "2–7 years", impactKind: "qualitative" }),
    ]),
    independentScenario("israel_war", "Israel regional-war escalation", "A regional war materially escalates", "Israel", "isw_rating", [
      unestimated("isw_flight_cancellations", "", "Tourism and aviation", "Foreign airlines suspend flights to Israel on security grounds", "negative", {horizon: "Days to weeks", impactKind: "qualitative"}),
      unestimated("isw_airline_share", "isw_flight_cancellations", "Tourism and aviation", "Israeli airlines that continue operating gain passenger market share", "positive", {horizon: "Weeks to months", impactKind: "qualitative"}),
      node("isw_disruption", "", "War and operations", "Reserve duty, labor, aviation, and shipping disruption rises", 0.80, "negative", "assumption", { impactMagnitude: 0.10, lag: "Days to weeks", tags: { countries: ["Israel"], sectors: ["Industrials", "Travel"], keywords: ["airline", "shipping", "tourism", "industrial"] } }),
      node("isw_macro", "isw_disruption", "Israeli economy", "Israeli GDP weakens while inflation pressure rises", 0.75, "negative", "assumption", { impactMagnitude: 0.08, tags: { countries: ["Israel"], keywords: ["Israel", "Israeli"] } }),
      node("isw_risk", "isw_macro", "Sovereign risk", "Shekel and sovereign risk premium deteriorate", 0.70, "negative", "assumption", { impactMagnitude: 0.09, tags: { countries: ["Israel"], currencies: ["ILS"], assetClasses: ["BOND"], keywords: ["Israel bond", "shekel"] } }),
      node("isw_rating", "isw_risk", "Sovereign credit rating", "Government rating pressure and bond yields rise", 0.75, "negative", "assumption", { impactMagnitude: 0.10, tags: { countries: ["Israel"], currencies: ["ILS"], assetClasses: ["BOND"], keywords: ["government bond", "sovereign", "Israel bond"] } }),
      node("isw_defense", "isw_disruption", "Defense and cyber", "Demand for defense, cyber, and resilient infrastructure rises", 0.85, "positive", "assumption", { impactMagnitude: 0.12, tags: { sectors: ["Defense", "Technology"], keywords: ["defense", "cyber", "security"] } }),
      node("isw_gold_oil", "isw_disruption", "Oil and gold", "Oil risk premium and gold safe-haven demand rise", 0.72, "positive", "assumption", { impactMagnitude: 0.10, tags: { sectors: ["Energy"], keywords: ["oil", "gold", "energy", "precious metal"] } }),
    ]),
    independentScenario("israel_fiscal", "Israel fiscal and sovereign-debt shock", "Israel's deficit and debt path deteriorates", "Israel", "isf_finance", [
      node("isf_deficit", "", "Fiscal policy", "Government borrowing needs rise", 0.80, "negative", "assumption", { impactMagnitude: 0.05, tags: { countries: ["Israel"], assetClasses: ["BOND"], keywords: ["government bond", "sovereign", "Israel bond"] } }),
      node("isf_rating", "isf_deficit", "Sovereign credit rating", "Sovereign downgrade or negative-outlook risk rises", 0.70, "negative", "assumption", { impactMagnitude: 0.08, tags: { countries: ["Israel"], assetClasses: ["BOND"], keywords: ["government bond", "sovereign", "Israel bond"] } }),
      node("isf_yields", "isf_rating", "Government and corporate bonds", "Government yields and corporate spreads rise", 0.75, "negative", "assumption", { impactMagnitude: 0.09, tags: { countries: ["Israel"], currencies: ["ILS"], assetClasses: ["BOND"], keywords: ["bond", "fixed income"] } }),
      node("isf_finance", "isf_yields", "Banks and non-bank lenders", "Funding costs, credit losses, and housing pressure rise", 0.70, "negative", "assumption", { impactMagnitude: 0.09, tags: { countries: ["Israel"], sectors: ["Financial Services", "Banks", "Credit Services", "Real Estate"], keywords: ["bank", "credit", "card", "lender", "real estate"] } }),
      node("isf_money_fund", "isf_yields", "Shekel money-market funds", "Shekel money-market fund yields rise", 0.85, "positive", "assumption", { impactMagnitude: 0.04, tags: { currencies: ["ILS"], assetClasses: ["MUTUALFUND"], keywords: ["money market", "shekel fund", "cash fund"] } }),
    ]),
    independentScenario("us_inflation_reacceleration", "US inflation reacceleration", "US headline CPI reaches 4% year over year in the next release", "United States", "uscpi_duration", [
      unestimated("uscpi_upside_surprise", "", "Inflation", "Released US headline inflation exceeds the pre-release consensus", "mixed", {horizon: "At the CPI release"}),
      unestimated("uscpi_10y_up", "uscpi_upside_surprise", "Interest rates", "Ten-year US Treasury yield rises on the CPI release day", "negative", {horizon: "Release day"}),
      unestimated("uscpi_duration", "uscpi_10y_up", "Government bonds", "Long-duration US Treasury prices fall", "negative", {horizon: "Release day", tags: { countries: ["United States"], keywords: ["long treasury", "long-term treasury", "20+ year"] } }),
      unestimated("uscpi_dollar", "uscpi_upside_surprise", "Currencies", "A stronger dollar raises Israeli import costs", "negative", {impactKind: "qualitative"}),
    ]),
    independentScenario("israel_rate_cut", "Bank of Israel rate cut", "Bank of Israel lowers its policy rate at the next decision", "Israel", "ilcut_matched_price", [
      node("ilcut_yields", "", "Interest rates", "Israeli short-term market yields fall", 0.75, "positive", "assumption", { impactMagnitude: 0.02, tags: { countries: ["Israel"], assetClasses: ["BOND"], keywords: ["short-term bond"] } }),
      unestimated("ilcut_bond_yield", "", "Government bonds", "Yields fall on the fixed-rate shekel government bonds being modeled", "positive", {horizon: "Decision day", impactKind: "qualitative"}),
      unestimated("ilcut_matched_price", "ilcut_bond_yield", "Government bonds", "Those bonds rise in price with their own cash flows held fixed", "positive", {horizon: "Decision day", impactKind: "price", tags: {countries: ["Israel"], keywords: ["government bond", "fixed rate", "שחר", "ממשל שקלית"]}}),
    ]),
    ...evidenceCatalog.workflows,
  ]);

  const WORKFLOWS = Object.freeze([...SCENARIOS, ...TRIGGER_MODULES]);
  const entriesById = new Map(WORKFLOWS.flatMap(workflow => workflow.nodes.map(entry => [entry.id, entry])));
  function researchScopesFor(id) {
    if (isHoldBranch(id)) return ["fed", "local"];
    return FED_PRIORS.includes(id) ? ["fed"] : [id];
  }
  const translations = Object.freeze({
    ...evidenceCatalog.translations,
    "The specified domestic shock includes a regional war": "הזעזוע המקומי שהוגדר כולל מלחמה אזורית",
    "War increases safe-haven demand for gold": "מלחמה מגבירה את הביקוש לזהב כנכס מקלט",
    "Fed target surprise is at least 1 bp above futures pricing": "הפתעת הריבית של הפד גבוהה בנקודת בסיס אחת לפחות מהתמחור בחוזים",
    "Fed target surprise is at least 1 bp below futures pricing": "הפתעת הריבית של הפד נמוכה בנקודת בסיס אחת לפחות מהתמחור בחוזים",
    "One-year expected US policy rates reprice upward": "ציפיות הריבית בארה״ב לשנה הקרובה עולות",
    "One-year expected US policy rates reprice downward": "ציפיות הריבית בארה״ב לשנה הקרובה יורדות",
    "Two-year US Treasury yield rises during the statement window": "תשואת אג״ח ממשלת ארה״ב לשנתיים עולה סביב ההודעה",
    "Two-year US Treasury yield falls during the statement window": "תשואת אג״ח ממשלת ארה״ב לשנתיים יורדת סביב ההודעה",
    "Ten-year US Treasury yield rises during the statement window": "תשואת אג״ח ממשלת ארה״ב לעשר שנים עולה סביב ההודעה",
    "Ten-year US Treasury yield falls during the statement window": "תשואת אג״ח ממשלת ארה״ב לעשר שנים יורדת סביב ההודעה",
    "Nasdaq Composite falls following the tightening surprise": "מדד נאסד״ק המשולב יורד לאחר הפתעת ההידוק המוניטרי",
    "Nasdaq Composite rises following the easing surprise": "מדד נאסד״ק המשולב עולה לאחר הפתעת ההקלה המוניטרית",
    "US dollar strengthens after a higher expected policy path": "הדולר מתחזק בעקבות עלייה בציפיות הריבית",
    "Israeli institutions buy foreign currency to rebalance hedges": "גופים מוסדיים בישראל קונים מט״ח כדי להתאים את הגידור",
    "Banks earn more interest when assets reprice ahead of deposits": "הכנסות הריבית של הבנקים עולות כאשר הריבית על נכסיהם מתעדכנת לפני הריבית על הפיקדונות",
    "Higher debt service increases credit-loss provisions": "עלייה בתשלומי החוב מגדילה את ההפרשות להפסדי אשראי",
    "Fed hold with an Israeli shock": "ריבית הפד ללא שינוי עם זעזוע בישראל",
    "Fed hold without an Israeli shock": "ריבית הפד ללא שינוי וללא זעזוע בישראל",
    "Fed holds with no specified Israeli shock": "הפד משאיר את הריבית ללא שינוי והזעזוע שהוגדר בישראל אינו מתרחש",
    "Foreign airlines suspend flights to Israel on security grounds": "חברות תעופה זרות משעות טיסות לישראל מטעמי ביטחון",
    "Israeli airlines that continue operating gain passenger market share": "חלקן של החברות הישראליות שממשיכות לפעול בשוק טיסות הנוסעים גדל",
    "Front-month Brent closes at least 10% above its pre-event close within five trading days": "מחיר הסגירה של חוזה ברנט הקרוב גבוה ב־10% לפחות ממחירו ערב האירוע בתוך חמישה ימי מסחר",
    "Released US headline inflation exceeds the pre-release consensus": "האינפלציה הכללית שפורסמה בארה״ב גבוהה מתחזית הקונצנזוס לפני הפרסום",
    "Ten-year US Treasury yield rises on the CPI release day": "תשואת אג״ח ממשלת ארה״ב לעשר שנים עולה ביום פרסום מדד המחירים",
    "Yields fall on the fixed-rate shekel government bonds being modeled": "התשואות של איגרות החוב הממשלתיות השקליות בריבית קבועה הכלולות בתרחיש יורדות",
    "Those bonds rise in price with their own cash flows held fixed": "מחירי האיגרות האלה עולים בהנחה שתזרימי המזומנים של כל אחת מהן קבועים",
    "30-minute statement window": "חלון של 30 דקות סביב ההודעה",
    "At the announcement": "במועד ההודעה",
    "One month after the decision": "חודש לאחר ההחלטה",
    "US equities": "מניות בארה״ב",
    "Five trading days": "חמישה ימי מסחר",
    "Weeks to months": "שבועות עד חודשים",
    "At the CPI release": "במועד פרסום מדד המחירים",
    "Release day": "יום הפרסום",
    "Decision day": "יום ההחלטה",
  });
  const researchClock = new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Jerusalem", year: "numeric", month: "2-digit", day: "2-digit" });

  function researchExpired(evidence) {
    return Boolean(evidence?.horizon && evidence.horizon <= researchClock.format(new Date()));
  }

  function finiteProbability(value) {
    if (typeof value !== "number" && (typeof value !== "string" || value.trim() === "")) return null;
    const number = Number(value);
    return Number.isFinite(number) && number >= 0 && number <= 1 ? number : null;
  }

  function defaultSettings() {
    return {
      modelVersion: MODEL_VERSION,
      selected: "increase",
      aiCase: "central",
      priors: { increase: null, decrease: null, unchanged: null },
      localTrigger: null,
      triggerPriors: Object.fromEntries(TRIGGER_MODULES.map((item) => [item.id, null])),
      overrides: {},
      impactOverrides: {},
      incomeAssumptions: {},
      research: {},
    };
  }

  function assumptionValue(estimate, selectedCase = "central") {
    if (selectedCase === "low" || selectedCase === "high") return finiteProbability(estimate.range?.[selectedCase]);
    return finiteProbability(estimate.probabilities?.[estimate.scope]);
  }

  function setAssumptionCase(settings, selectedCase) {
    if (!["low", "central", "high"].includes(selectedCase)) return;
    settings.aiCase = selectedCase;
    for (const [scope, estimate] of Object.entries(settings.research)) {
      if (estimate.method !== "ai_assumption") continue;
      const probability = assumptionValue(estimate, selectedCase);
      if (scope === "local") settings.localTrigger = probability;
      else settings.triggerPriors[scope] = probability;
    }
  }

  function normalizeSettings(value) {
    const defaults = defaultSettings();
    const input = value && typeof value === "object" ? value : {};
    const aiCase = ["low", "central", "high"].includes(input.aiCase) ? input.aiCase : defaults.aiCase;
    const selected = WORKFLOWS.some((item) => item.id === input.selected) ? input.selected : defaults.selected;
    const priors = Object.fromEntries(FED_PRIORS.map(id => [id, finiteProbability(input.priors?.[id])]));
    const triggerPriors = Object.fromEntries(TRIGGER_MODULES.map((item) => [item.id, finiteProbability(input.triggerPriors?.[item.id])]));
    const overrides = {};
    Object.entries(input.overrides || {}).forEach(([id, probability]) => {
      if (input.modelVersion !== MODEL_VERSION && redefinedConditions.has(id)) return;
      const normalized = finiteProbability(probability);
      if (entriesById.has(id) && (probability === null || normalized !== null)) overrides[id] = normalized;
    });
    const impactOverrides = {};
    Object.entries(input.impactOverrides || {}).forEach(([id, magnitude]) => {
      if (input.modelVersion !== MODEL_VERSION && redefinedConditions.has(id)) return;
      const normalized = finiteProbability(magnitude);
      const entry = entriesById.get(id);
      if (entry && impactKindFor(entry) === "price" && (magnitude === null || normalized !== null)) impactOverrides[id] = normalized;
    });
    const incomeAssumptions = {};
    for (const [id, value] of Object.entries(input.incomeAssumptions || {})) {
      const entry = entriesById.get(id);
      if (!entry || impactKindFor(entry) !== "income" || !value) continue;
      const {annualYieldChange, months} = value;
      const income = {};
      if (Number.isFinite(annualYieldChange) && Math.abs(annualYieldChange) <= 1) income.annualYieldChange = annualYieldChange;
      if (Number.isSafeInteger(months) && months > 0) income.months = months;
      if (Object.keys(income).length) incomeAssumptions[id] = income;
    }
    const localTrigger = finiteProbability(input.localTrigger);
    const activeProbabilities = { ...priors, ...triggerPriors, local: localTrigger };
    const scopes = new Set(["fed", "local", ...Object.keys(triggerPriors)]);
    const research = {};
    for (const [scope, evidence] of Object.entries(input.research || {})) {
      if (!scopes.has(scope) || !evidence || evidence.scope !== scope) continue;
      if (evidence.method === "ai_assumption") {
        const low = assumptionValue(evidence, "low");
        const base = assumptionValue(evidence);
        const high = assumptionValue(evidence, "high");
        if (scope === "fed" || [low, base, high].includes(null) || !(low < base && base < high)) continue;
      }
      const keys = scope === "fed" ? Object.keys(priors) : [scope];
      const dates = [evidence.calculated_on, evidence.observed_on, evidence.horizon];
      if (!dates.every((day) => /^\d{4}-\d{2}-\d{2}$/.test(day || ""))) continue;
      const matchesValue = (key) => {
        const expected = evidence.method === "ai_assumption"
          ? assumptionValue(evidence, evidence.selected_case || aiCase) : evidence.probabilities?.[key];
        return activeProbabilities[key] !== null && activeProbabilities[key] === expected;
      };
      if (keys.every(matchesValue)) {
        research[scope] = evidence;
      }
    }
    return { modelVersion: MODEL_VERSION, selected, aiCase, priors, localTrigger, triggerPriors, overrides, impactOverrides, incomeAssumptions, research };
  }

  function scenarioById(id) {
    return WORKFLOWS.find((item) => item.id === id) || SCENARIOS[0];
  }

  function probabilityFor(entry, settings) {
    return Object.prototype.hasOwnProperty.call(settings.overrides, entry.id)
      ? settings.overrides[entry.id]
      : entry.probability;
  }

  function triggerProbability(definition, settings) {
    if (definition.kind === "independent") {
      return researchExpired(settings.research[definition.id]) ? null : settings.triggerPriors[definition.id];
    }
    const fed = settings.research.fed;
    if (researchExpired(fed)) return null;
    const fedPriors = FED_PRIORS.map(id => settings.priors[id]);
    if (fedPriors.some((value) => value === null)
      || Math.abs(fedPriors.reduce((sum, value) => sum + value, 0) - 1) >= 0.0001) return null;
    const fedPrior = settings.priors[isHoldBranch(definition.id) ? "unchanged" : definition.id];
    if (!isHoldBranch(definition.id)) return fedPrior;
    if (fedPrior === 0) return 0;
    const local = settings.research.local;
    if (researchExpired(local) || (local && fed && local.horizon !== fed.horizon)) return null;
    if (settings.localTrigger === null) return null;
    return fedPrior * (definition.id === "quiet_hold" ? 1 - settings.localTrigger : settings.localTrigger);
  }

  // A known impossible event has zero joint probability even if another factor is unavailable.
  function jointProbability(first, second) {
    if (first === 0 || second === 0) return 0;
    return first === null || second === null ? null : first * second;
  }

  function calculateScenario(id, rawSettings) {
    const definition = scenarioById(id);
    const settings = normalizeSettings(rawSettings);
    const entries = new Map(definition.nodes.map((entry) => {
      const probability = probabilityFor(entry, settings);
      const probabilitySource = probability === null ? "unestimated" : Object.hasOwn(settings.overrides, entry.id) ? "manual" : entry.source;
      return [entry.id, {...entry, inputProbability: probability, probability, probabilitySource}];
    }));
    const exclusive = definition.exclusiveOutcomes || [];
    const directions = exclusive.map(nodeId => entries.get(nodeId).inputProbability);
    const total = directions.reduce((sum, chance) => sum + (chance ?? 0), 0);
    // An explicit certainty excludes even a positive chance too small to affect the rounded sum.
    const certainWithAlternative = directions.includes(1) && directions.filter(chance => chance > 0).length > 1;
    // Otherwise allow one unit of floating-point roundoff at 1. Unassigned mass can mean no change.
    const conflictingTotal = certainWithAlternative || total > 1 + Number.EPSILON ? total : null;
    for (const nodeId of exclusive) {
      const entry = entries.get(nodeId);
      if (conflictingTotal !== null) {
        entry.probability = null;
        entry.probabilitySource = "conflict";
      } else if (entry.inputProbability === null && total === 1) {
        entry.probability = 0;
        entry.probabilitySource = "implied";
      }
    }
    const memo = new Map();
    function conditionalFor(nodeId, trail = new Set()) {
      if (memo.has(nodeId)) return memo.get(nodeId);
      if (trail.has(nodeId)) throw new Error(`Scenario cycle detected at ${nodeId}`);
      const entry = entries.get(nodeId);
      if (!entry) throw new Error(`Unknown scenario node ${nodeId}`);
      const nextTrail = new Set(trail).add(nodeId);
      const parentProbability = entry.parent ? conditionalFor(entry.parent, nextTrail) : 1;
      const result = jointProbability(parentProbability, entry.probability);
      memo.set(nodeId, result);
      return result;
    }
    const trigger = triggerProbability(definition, settings);
    const nodes = Array.from(entries.values(), (entry) => {
      const conditional = conditionalFor(entry.id);
      const impactKind = impactKindFor(entry);
      const rateSensitive = bondRateOutcomes.has(entry.id);
      const priceShockProvided = impactKind === "price" && Number.isFinite(settings.impactOverrides[entry.id]);
      return {
        ...entry,
        evidence: entry.evidence || null,
        impactKind, rateSensitive, priceShockProvided,
        incomeAssumption: settings.incomeAssumptions[entry.id] ?? null,
        impactMagnitude: impactKind === "price" ? (Object.hasOwn(settings.impactOverrides, entry.id)
          ? settings.impactOverrides[entry.id] : rateSensitive ? null : entry.impactMagnitude) : null,
        conditional,
        probabilityBasis: trigger === null ? "Conditional" : "Absolute",
        absolute: jointProbability(trigger, conditional),
      };
    });
    return {
      ...definition,
      modelVersion: MODEL_VERSION,
      evidenceScore: definition.evidenceScore ?? null,
      triggerProbability: trigger,
      conflictingTotal,
      nodes,
      headline: nodes.find((entry) => entry.id === definition.coreEnd) ?? null,
    };
  }

  function pathTo(scenarioId, nodeId, rawSettings) {
    const result = calculateScenario(scenarioId, rawSettings);
    const entries = new Map(result.nodes.map((entry) => [entry.id, entry]));
    const path = [];
    let current = entries.get(nodeId);
    while (current) {
      path.unshift(current);
      current = current.parent ? entries.get(current.parent) : null;
    }
    return path;
  }

  function priorStatus(rawSettings) {
    const settings = normalizeSettings(rawSettings);
    const values = FED_PRIORS.map(id => settings.priors[id]);
    const complete = values.every((value) => value !== null);
    const total = complete ? values.reduce((sum, value) => sum + value, 0) : null;
    return { complete, total, valid: complete && Math.abs(total - 1) < 0.0001 };
  }

  // A selector names the financial exposure to the outcome. Descriptive industry
  // tags still identify related businesses for the qualitative rows.
  const bondRateOutcomes = new Set(["inc_gov_bond", "dec_gov_bond", "ilcut_matched_price", "uscpi_duration", "gulf_bonds",
    "inc_bond_fund", "dec_bond_fund", "flat_bond_fund", "inc_ig_bond", "dec_ig_bond", "flat_ig_bond",
    "inc_hy_bond", "dec_hy_bond", "flat_hy_bond"]);
  const instrumentOutcomes = {
    inc_money_fund: "shekelMoneyFund", dec_money_fund: "shekelMoneyFund",
    flat_money_fund: "shekelMoneyFund", isf_money_fund: "shekelMoneyFund",
    inc_bond_fund: "shekelBondFund", dec_bond_fund: "shekelBondFund", flat_bond_fund: "shekelBondFund",
    inc_gov_bond: "israeliFixedBond", dec_gov_bond: "israeliFixedBond", ilcut_matched_price: "israeliFixedBond",
    inc_ig_bond: "israeliInvestmentGrade", dec_ig_bond: "israeliInvestmentGrade", flat_ig_bond: "israeliInvestmentGrade",
    inc_hy_bond: "israeliHighYield", dec_hy_bond: "israeliHighYield", flat_hy_bond: "israeliHighYield", gcr_hy: "highYield",
    uscpi_duration: "longTreasury", gulf_bonds: "fixedBond",
    gcr_gold: "goldOrTopSovereign", jpy_havens: "goldOrHighGradeSovereign",
    dec_gold_real: "gold", twn_gold: "gold", ruk_gold: "gold",
    chn_oil: "oil", dec_oil: "oil", ias_oil: "oil", chn_metals: "industrialMetals",
    inc_nasdaq_repricing: "nasdaq", dec_equity_repricing: "nasdaq", dec_ta125: "ta125",
  };
  const relatedInstruments = {
    inc_corp_spread: "israeliCorporate", dec_corp_spread: "israeliCorporate", flat_corp_spread: "israeliCorporate",
    inc_corp_rating: "israeliCorporate", dec_corp_rating: "israeliCorporate", flat_corp_rating: "israeliCorporate", gcr_spreads: "corporate",
    gcr_downgrades: "corporate", ilcut_bond_yield: "israeliFixedBond",
    inc_gold_real: "gold", flat_gold: "gold", inc_oil: "oil",
    inc_sovereign_rating: "israeliSovereign", dec_sovereign_rating: "israeliSovereign",
    flat_rating: "israeliSovereign", flat_gov_yield: "israeliSovereign", isf_rating: "israeliSovereign",
  };

  function impactKindFor(entry) {
    if (entry.impactKind) return entry.impactKind;
    if (instrumentOutcomes[entry.id] === "shekelMoneyFund") return "income";
    if (entry.direction === "mixed") return "qualitative";
    return (instrumentOutcomes[entry.id] || entry.exposureType) ? "price" : "qualitative";
  }

  const words = value => String(value || "").normalize("NFKC").toLowerCase()
    .replace(/×/gu, "x").replace(/['"׳״’]/gu, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  const tokenText = value => ` ${words(value)} `;
  const hasTerm = (text, term) => Boolean(words(term)) && text.includes(tokenText(term));
  const equalsKnown = (value, target) => value == null ? null : value === target;
  // Three-valued tests distinguish a known mismatch from unavailable evidence.
  const requireAll = (...facts) => facts.includes(false) ? false : facts.includes(null) ? null : true;
  const either = (a, b) => a === true || b === true ? true : a === null || b === null ? null : false;
  const fundClasses = new Set(["ETF", "FUND", "MUTUALFUND", "MUTUAL_FUND", "CLOSED_END_FUND",
    "INDEX_FUND", "BOND_FUND", "EQUITY_FUND", "MONEY_MARKET_FUND"]);
  const bondClasses = new Set(["BOND", "GOVERNMENT_BOND", "SOVEREIGN_BOND", "CORPORATE_BOND"]);
  const fixedWords = /\bfixed (?:interest|coupon|rate)\b|ריבית קבועה|ממשל שקלית|\bnominal treasury\b|\bzero coupon\b/u;
  const shaharSeries = /^\s*שחר \d{3,6}\s*$/u;
  const floatingOrIndexed = /\bfloating\b|\bfloater\b|\bfrn\b|\btips\b|\binflation (?:protected|linked)\b|ריבית משתנה|ממשל משתנה|צמוד(?:ת|ה)? מדד/u;
  const treasuryWords = /\bu ?s (?:treasury|treasuries)\b|\bunited states (?:department of the )?treasury\b|אוצר ארהב/u;
  const treasuryReferenceTerms = /\b(?:collateral(?:ized|ised)?|secured|backed|benchmark(?:ed)?|reference(?:d)?|linked|repurchase)\b|(?:בטוח(?:ה|ות)|מגובה|מגוב[הי]ם|שעבוד|משועבד|ערבות)/u;
  const treasuryIssuerNames = new Set(["united states department of the treasury", "united states treasury",
    "department of the treasury of the united states", "u s department of the treasury", "us department of the treasury",
    "united states of america", "u s treasury", "us treasury", "משרד האוצר האמריקאי", "משרד האוצר של ארצות הברית"]);
  const benchmarkNames = {
    usEquityIndex: /\bs ?p ?500\b|\b(?:us|u s|united states) (?:total|broad) (?:stock |equity )?(?:market|index)\b/u,
    nasdaq: /\bnasdaq composite\b|נאסדק קומפוזיט/u,
    ta125: /\bta ?125\b|תא ?125|תל אביב ?125|\btel aviv ?125\b/u,
  };
  // Only the benchmark and plain fund/share-class terms establish a full-index
  // mandate. An unfamiliar modifier can describe a different index or payoff.
  const fundWrapperTerms = /\b(?:vanguard|ishares|core|spdr|state street|fidelity|schwab|invesco|amundi|xtrackers|etfs?|index|tracker|tracking|funds?|trust|exchange traded|ucits|shares?|usd|gbp|eur|ils|acc|dist|accumulating|distributing)\b|קרן|מחקה|עוקבת|מדד|סל|קסם|תכלית|הראל|מגדל/gu;
  const subindexTerms = /\b(?:vix|sector|industry|select|ex|esg|value|growth|factor|tilt|tilted|momentum|quality|dividend|dividends|equal weight|equal weighted|minimum variance|low volatility|top|shariah?|screened|buyback|capped)\b|סקטור|דיבידנד|משקל שווה|צמיחה|מניות ערך/u;

  function complexFund(name) {
    // A short holding term describes maturity, while a short mandate points
    // in the opposite direction. Neither a leveraged nor an options payoff
    // can use the unleveraged underlying's scenario price move.
    const strategy = /\b(?:inverse|leveraged|geared|short(?! (?:term|duration|maturity))|bear(?:ish)?|bull(?:ish)?|ultra(?:short|pro|long)?|[1-9]\d* ?[x×]|[x×] ?[1-9]\d*|vix|volatility|futures?|forwards?|swaps?|options?|calls?|puts?|putwrite|buywrite|buy write|buffer(?:ed)?|defined (?:outcome|protection)|collar|protected|market neutral|structured|autocallable)\b/u;
    return strategy.test(name) || /שורט|בחסר|הפו(?:ך|כה)|הפכי|ממונ(?:ף|פת)|מינוף|כפליים|פי (?:[2-9]|שניים|שלושה)|תנודתיות|מדד הפחד|ויקס|חוז(?:ה|ים) עתידי|אופצי(?:ה|ות)|הגנת ירידות|הגנ[הת] הון|באפר|קולר/u.test(name);
  }

  function corporateHighYield(f) {
    const ungraded = /\b(?:unrated|ungraded|not rated|non rated|no rating|without a rating|formerly|previously|withdrawn)\b|ללא דירוג|לא מדורג|אינו מדורג/u.test(f.name);
    // Remove the full below-grade phrase before looking for investment grade.
    const belowGrade = /\b(?:non ?|sub ?|below |not )(?:investment grade|ig)\b|מתחת ל?דירוג (?:ה)?השקעה|שאינ[והםן] (?:ב)?דירוג (?:ה)?השקעה|לא (?:ב)?דירוג (?:ה)?השקעה/gu;
    const remainder = f.name.replace(belowGrade, " ");
    const speculative = remainder !== f.name || /\b(?:high yield|speculative grade|junk)\b|תשואה גבוהה|דירוג ספקולטיבי/u.test(remainder);
    const investment = /\binvestment grade\b|דירוג (?:ה)?השקעה/u.test(remainder);
    if (ungraded || speculative && investment || /\b(?:non ?|not )high yield\b|לא בתשואה גבוהה/u.test(f.name)) return null;
    const named = speculative ? true : investment ? false : null;
    const graded = f.issueBucket ? ["BB", "B", "CCC"].includes(f.issueBucket) : null;
    if (graded !== null && named !== null && named !== graded) return null;
    return f.risk.credit_rating ? graded : named;
  }

  function countryKey(value) {
    const name = words(value);
    if (["usa", "us", "u s", "u s a", "united states", "united states of america", "ארהב", "ארצות הברית"].includes(name)) return "us";
    if (["israel", "il", "state of israel", "ישראל"].includes(name)) return "il";
    return name && !["unknown", "not available", "na"].includes(name) ? name : null;
  }

  function gradeBucket(rating, allowedScopes) {
    if (rating?.status !== "rated" || rating.verified !== true || rating.eligible !== true
        || rating.stale || rating.conflicting || rating.scale !== "global" || rating.term !== "long_term"
        || !allowedScopes.includes(rating.scope)) return null;
    return ["AAA", "AA", "A", "BBB", "BB", "B", "CCC"].includes(rating.bucket) ? rating.bucket : null;
  }

  function paymentCurrency(risk, name, quoteCurrency) {
    const declarations = (risk.source_evidence || []).filter(row => row?.field === "currency_exposures"
      && row.basis === "contractual_cashflow_currency" && row.verification_status === "verified");
    if (declarations.length) {
      const currencies = declarations.map(row => Object.entries(row.value || {}))
        .map(weights => weights.length === 1 && weights[0][1] === 1 ? weights[0][0] : null);
      return currencies[0] && currencies.every(code => code === currencies[0]) ? currencies[0] : null;
    }
    const declared = name.match(/\b([a-z]{3}) denominated\b|\bdenominated in ([a-z]{3})\b/u);
    return declared ? (declared[1] || declared[2]).toUpperCase() : quoteCurrency;
  }

  function identityFor(item, asOf) {
    const h = item.holding || {};
    const risk = item.stress_risk || {};
    const profile = item.exposure_profile || {};
    const p = risk.parameters_verification === "user_entered"
      ? risk.researched_parameters || {} : risk.parameters || {};
    const codes = [h.asset_class, h.asset_sub_class, h.instrument_type].map(value => String(value || "").trim().toUpperCase());
    const name = tokenText(h.name || h.company_name);
    const kind = p.instrument_kind;
    const fund = codes.some(code => fundClasses.has(code));
    const unsupported = codes.some(code => ["OPTION", "FUTURE", "DERIVATIVE", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION", "ETN"].includes(code))
      || profile.asset_focus === "derivative"
      || Boolean(profile.leverage_type && !["none", "unleveraged"].includes(profile.leverage_type))
      || (fund || ["fund", "money_market"].includes(kind)) && complexFund(name);
    const directEquity = !fund && codes.some(code => ["EQUITY", "STOCK", "RSU", "PRIVATE_STOCK"].includes(code));
    const directBond = !fund && !directEquity && (codes.some(code => bondClasses.has(code))
      || ["bond", "corporate_bond", "sovereign_bond"].includes(kind));
    let instrument = null;
    if (unsupported) instrument = "unsupported";
    else if (fund || !directBond && !directEquity && ["money_market", "fund"].includes(kind)) instrument = "fund";
    else if (directEquity || kind === "equity") instrument = "equity";
    else if (directBond) instrument = "bond";
    else if (codes.some(code => ["CASH", "COMMODITY"].includes(code))) instrument = codes.includes("CASH") ? "cash" : "commodity";
    const referenceReader = item.market_data && (typeof module === "object" && module.exports
      ? require("./stress-risk-estimate.js") : globalThis.PortfolioStressEstimate);
    const reference = directBond && referenceReader?.treasuryReference?.(item, asOf);
    if (reference?.maturity_date && reference.maturity_date <= asOf) instrument = "unsupported";
    const payoffName = name.replace(/\b(?:non|not) callable\b/gu, " ");
    const structuredBond = /\b(?:callable|convertible|puttable|putable|contingent capital|perpetual|structured note|equity linked|step up)\b|אגח להמרה|מותנה הון|הון מותנה/u.test(payoffName);
    if (directBond && (risk.unsupported_bond || structuredBond)) instrument = "unsupported";
    const verifiedIssuer = risk.issuer_identity_verified === true ? words(risk.issuer_name) : "";
    const verifiedTreasury = directBond && verifiedIssuer ? treasuryIssuerNames.has(verifiedIssuer) : null;
    const negatesSovereign = /\b(?:non ?|not (?:a )?)(?:government|sovereign)\b|לא ממשלתי|שאינו ממשלתי/u.test(name);
    const negatesCorporate = /\b(?:non ?|not (?:a )?)corporate\b|לא קונצרני|שאינו קונצרני/u.test(name);
    const corpText = !negatesCorporate && /\bcorporate (?:bond|note|credit)\b|קונצרני/u.test(name);
    // An issuer, a collateral pledge and a reference benchmark describe different risks.
    const referenceOnly = treasuryWords.test(name) && treasuryReferenceTerms.test(name);
    const treasuryLabel = treasuryWords.test(name) && !referenceOnly && !corpText && !negatesSovereign;
    const sovereignText = !negatesSovereign && !referenceOnly && (treasuryLabel || /\b(?:government|sovereign) bonds?\b|\btreasury (?:bonds?|notes?|bills?)\b|\bgilts?\b|ממשלתי|ממשלת ישראל|ממשל שקלית|ממשל משתנה|אגח מדינה/u.test(name) || shaharSeries.test(name));
    let issuerType = null;
    if (reference || kind === "sovereign_bond" || codes.some(code => ["GOVERNMENT_BOND", "SOVEREIGN_BOND"].includes(code))) issuerType = "sovereign";
    else if (kind === "corporate_bond" || codes.includes("CORPORATE_BOND")) issuerType = "corporate";
    else if (verifiedTreasury === true || sovereignText && !corpText && (!treasuryLabel || verifiedTreasury !== false)) issuerType = "sovereign";
    else if (corpText && !sovereignText) issuerType = "corporate";
    if (issuerType === "sovereign" && negatesSovereign || issuerType === "corporate" && negatesCorporate) issuerType = null;
    const declaredCountry = countryKey((p.country_basis !== "economic_exposure" && p.country_code) || h.country);
    const nationalIssuer = (kind === "sovereign_bond" || codes.includes("SOVEREIGN_BOND")) && !referenceOnly;
    let usTreasury = null;
    if (reference) usTreasury = verifiedTreasury === false ? null : true;
    else if (verifiedTreasury !== null) usTreasury = verifiedTreasury;
    else if (issuerType === "corporate") usTreasury = false;
    else if (treasuryLabel) usTreasury = true;
    else if (issuerType === "sovereign" && nationalIssuer && declaredCountry) usTreasury = declaredCountry === "us";
    const country = usTreasury ? "us"
      : /\bisraeli\b|ממשל שקלית|ממשל משתנה|ממשלת ישראל/u.test(name) || shaharSeries.test(name) ? "il"
      : declaredCountry;
    const issueBucket = gradeBucket(risk.credit_rating, ["issue"]);
    const couponType = risk.unsupported_bond || reference?.unsupported_payoff || p.plain_nominal_noncallable === false || floatingOrIndexed.test(name)
      || /\b(?:non ?|not )fixed\b|ריבית לא קבועה/u.test(name) ? false
      : reference?.plain_nominal_supported || p.plain_nominal_noncallable === true || fixedWords.test(name) || shaharSeries.test(name) ? true : null;
    const quoteCurrency = String(h.currency || "").trim().toUpperCase() || null;
    const currency = directBond ? paymentCurrency(risk, name, quoteCurrency) : quoteCurrency;
    return {h, risk, p, profile, codes, name, instrument, country, issuerType, issueBucket, couponType, currency, usTreasury};
  }

  function fundFocus(f) {
    const moneyLabel = /\bmoney market\b|כספית/u.test(f.name);
    if (/\b(?:non ?|not (?:a )?)money market\b|\bmoney market alternatives?\b|אינה כספית|שאינה כספית/u.test(f.name)) return "other";
    if (moneyLabel && /\bbond funds?\b|\bequity funds?\b|\bfund of funds\b|קרן אגח|קרן מניות|קרן של קרנות/u.test(f.name)) return "multi_asset";
    if (f.profile.asset_focus) return f.profile.asset_focus;
    if (f.codes.includes("MONEY_MARKET_FUND") || f.p.instrument_kind === "money_market"
        || moneyLabel) return "money_market";
    if (f.codes.includes("BOND_FUND") || /\bbonds?\b|אגח|איגרות חוב/u.test(f.name)) return "bond";
    if (f.codes.includes("EQUITY_FUND") || /\b(?:equity|stocks?)\b|מניות/u.test(f.name)) return "equity";
    if (/\b(?:s p 500|nasdaq composite|nasdaq 100|ftse 100|ta 125)\b/u.test(f.name)) return "broad_equity";
    if (/\b(?:physical|spot) (?:gold|silver|crude oil|copper)\b|\bgold bullion\b/u.test(f.name)) return "commodity";
    return null;
  }

  function shekelMandate(f) {
    // A listing currency or FX hedge alone cannot establish which local rates
    // drive a foreign fund's income. An explicit foreign mandate takes priority.
    const foreign = /\b(?:dollars?|usd|euros?|eur|sterling|gbp|yen|jpy|francs?|chf|cad|aud|cny|cnh|hkd|sgd|nzd|inr|sek|nok|dkk)\b|דולר|אירו|יורו|לישט|שטרלינג|ין יפני|פרנק שווייצרי/u.test(f.name);
    const local = /\b(?:shekels?|ils|nis)\b|שקלי/u.test(f.name);
    if (local && foreign) return null;
    if (/\b(?:hedged?|share class)\b|מנוטרל|מגודר/u.test(f.name)) return null;
    if (foreign) return false;
    if (/\b(?:shekel|ils|nis) (?:short (?:term|duration) )?(?:money market|cash|government|corporate|bond|fund)\b|\bmoney market (?:fund )?(?:in )?(?:shekels?|ils|nis)\b|שקלי/u.test(f.name)) return true;
    return null;
  }

  const commodityNames = ["gold", "זהב", "silver", "כסף", "oil", "petroleum", "נפט", "natural gas", "גז טבעי",
    "copper", "נחושת", "industrial metals", "industrial metal", "מתכות תעשייתיות",
    "platinum", "פלטינה", "palladium", "פלדיום", "wheat", "חיטה"];

  function commodityTerm(name, term) {
    return hasTerm(name, term) || /^\p{Script=Hebrew}/u.test(term)
      && ["ו", "ה", "וה", "ב", "וב"].some(prefix => hasTerm(name, prefix + term));
  }

  function commodity(f, terms) {
    const eligible = f.instrument === null ? null : ["fund", "commodity"].includes(f.instrument);
    const focus = fundFocus(f);
    if (eligible === false || focus && focus !== "commodity"
        || /\b(?:miners?|mining|producers?|equities|equity|services|exploration|companies|stocks?|sector)\b|מניות|כרייה/u.test(f.name)) return false;
    const targetNamed = terms.some(term => commodityTerm(f.name, term));
    const otherCommodity = commodityNames.some(term => !terms.includes(term) && commodityTerm(f.name, term));
    const broadMandate = /\b(?:commodit(?:y|ies)|precious metals)\b|מתכות יקרות|סחורות/u.test(f.name);
    if (broadMandate && (/\b(?:broad|basket|diversified|other|including)\b|מגוון|תמהיל|אחר(?:ות|ים)|לרבות/u.test(f.name)
        || !targetNamed && /\bindex\b|מדד/u.test(f.name))) return null;
    if (targetNamed) {
      const tracker = /\b(?:physical(?:ly)?|bullion|spot)\b|פיזי|מטילי/u.test(f.name);
      const single = !otherCommodity && !/\b(?:futures?|basket|and|covered call|hedged)\b|סחורות|מגודר/u.test(f.name);
      return requireAll(eligible, single && (f.instrument === "commodity" || tracker) ? true : null);
    }
    const otherUnderlying = otherCommodity || /\b(?:treasury|index)\b/u.test(f.name);
    return otherUnderlying ? false : null;
  }

  function instrumentEligibility(f, type) {
    const fund = equalsKnown(f.instrument, "fund");
    const bond = equalsKnown(f.instrument, "bond");
    const focus = fundFocus(f);
    const sovereign = equalsKnown(f.issuerType, "sovereign");
    const localShekel = requireAll(equalsKnown(f.country, "il"), equalsKnown(f.currency, "ILS"));
    if (type === "corporate" || type === "israeliCorporate")
      return requireAll(bond, equalsKnown(f.issuerType, "corporate"), type === "corporate" || localShekel);
    if (type === "israeliSovereign") return requireAll(bond, sovereign, equalsKnown(f.country, "il"));
    if (type === "shekelMoneyFund" || type === "shekelBondFund") {
      const expected = type === "shekelMoneyFund" ? ["money_market"]
        : ["bond", "government_bond", "investment_grade_bond", "high_yield_bond"];
      return requireAll(fund, focus ? expected.includes(focus) : null, shekelMandate(f));
    }
    if (["israeliInvestmentGrade", "israeliHighYield", "highYield"].includes(type)) {
      const corporate = equalsKnown(f.issuerType, "corporate");
      if (f.risk.requires_recovery_model) return false;
      return requireAll(bond, corporate, type === "highYield" || localShekel,
        equalsKnown(corporateHighYield(f), type !== "israeliInvestmentGrade"));
    }
    if (type === "fixedBond") return requireAll(bond, f.couponType);
    if (type === "israeliFixedBond") return requireAll(bond, sovereign, equalsKnown(f.country, "il"), equalsKnown(f.currency, "ILS"), f.couponType);
    if (type === "longTreasury") {
      if (/\b(?:non ?|ex |excluding |except )(?:u ?s|united states)\b|ללא ארהב|למעט ארהב/u.test(f.name)) return false;
      const explicitLong = /\blong (?:duration|term)\b|מחמ ארוך|לטווח ארוך/u.test(f.name)
        || f.instrument === "fund" && /\b(?:20|25|30) year (?:treasury|us treasury|u s treasury)\b/u.test(f.name);
      const short = /\bshort (?:term|duration)\b|\btreasury bills?\b|\b[12] year\b|מחמ קצר/u.test(f.name);
      const eligibleInstrument = f.instrument == null ? null : ["fund", "bond"].includes(f.instrument);
      const directIssuer = sovereign === false ? false : f.usTreasury ?? (f.country && f.country !== "us" ? false : null);
      let eligibleMandate = true;
      if (f.instrument === "fund") {
        // A named Treasury sleeve does not establish the weight of that sleeve.
        const remainder = f.name.replace(treasuryWords, " ").replace(fundWrapperTerms, " ")
          .replace(/\b(?:long|term|duration|years?|over|fixed|rate|nominal|bonds?|notes?|\d+)\b|מחמ|ארוך|לטווח|אגח/gu, " ").trim();
        if (remainder || f.profile.asset_focus && !["bond", "government_bond"].includes(f.profile.asset_focus))
          eligibleMandate = null;
      }
      const target = f.instrument === "fund" ? (treasuryWords.test(f.name) ? true : null) : directIssuer;
      const nominal = f.couponType ?? (target && /\btreasury bonds?\b/u.test(f.name) ? true : null);
      return requireAll(eligibleInstrument, equalsKnown(f.currency, "USD"), target, eligibleMandate,
        nominal, short ? false : explicitLong ? true : null);
    }
    if (["gold", "goldOrTopSovereign", "goldOrHighGradeSovereign"].includes(type)) {
      const gold = commodity(f, ["gold", "זהב"]);
      if (type === "gold") return gold;
      const sovereignRating = f.risk.sovereign_rating;
      const grade = f.issueBucket || (f.p.sovereign_currency_basis && sovereignRating?.currency_basis === f.p.sovereign_currency_basis
        ? gradeBucket(sovereignRating, ["sovereign"]) : null);
      const allowed = type === "goldOrTopSovereign" ? ["AAA"] : ["AAA", "AA"];
      return either(gold, requireAll(bond, sovereign, grade ? allowed.includes(grade) : null));
    }
    if (type === "oil") return commodity(f, ["oil", "petroleum", "נפט"]);
    if (type === "industrialMetals") return commodity(f, ["industrial metals", "copper", "industrial metal", "מתכות תעשייתיות", "נחושת"]);
    const benchmark = benchmarkNames[type];
    if (benchmark) {
      if (focus && !["broad_equity", "single_country_equity", "equity"].includes(focus)
          || subindexTerms.test(f.name)) return false;
      if (benchmark.test(f.name)) {
        const modifier = f.name.replace(benchmark, " ").replace(fundWrapperTerms, " ").trim();
        return requireAll(fund, modifier ? null : true);
      }
      const differentMandate = Boolean(focus) || /\b(?:nasdaq|index|s p 500|ftse|msci|treasury|gold|crude oil)\b/u.test(f.name);
      return requireAll(fund, differentMandate ? false : null);
    }
    return null;
  }

  function relatedHolding(f, item, tags = {}) {
    const sectors = [f.h.sector, f.h.industry, item.sector, item.industry, f.profile.sector_exposure];
    const descriptive = tokenText([...sectors, f.h.name, f.h.company_name].filter(Boolean).join(" "));
    const terms = [...(tags.sectors || []), ...(tags.keywords || [])];
    const country = f.instrument === "fund" ? countryKey(f.profile.geography) : f.country;
    const region = tags.countries?.length ? country ? tags.countries.some(place => countryKey(place) === country) : null : true;
    if (f.instrument === "unsupported" || f.instrument === "cash") return false;
    const related = terms.some(term => hasTerm(descriptive, term));
    if (related) return requireAll(region, true);
    if (f.instrument === "bond" || ["money_market", "government_bond", "investment_grade_bond", "high_yield_bond"].includes(fundFocus(f))) return false;
    return requireAll(region, !sectors.some(Boolean) && !f.h.name ? null : false);
  }

  function portfolioExposure(entry, totalPortfolioValue, positions) {
    const holdings = [];
    const unclassifiedHoldings = [];
    const missingDurationHoldings = [];
    let exposedValue = 0;
    let netValue = 0;
    const selector = entry.exposureType || instrumentOutcomes[entry.id] || relatedInstruments[entry.id];
    const rateSensitive = bondRateOutcomes.has(entry.id);
    const durationModel = rateSensitive && (typeof module === "object" && module.exports
      ? require("./financial-risk.js") : globalThis.PortfolioFinancialRisk);
    const asOf = new Date().toISOString().slice(0, 10);
    for (const {item, value} of positions) {
      if (value === 0) continue;
      const facts = identityFor(item, asOf);
      const eligible = selector ? instrumentEligibility(facts, selector) : relatedHolding(facts, item, entry.tags);
      if (eligible === null || (eligible === true && !Number.isFinite(value))) unclassifiedHoldings.push(item);
      else if (eligible) {
        holdings.push(item);
        if (rateSensitive && (facts.instrument !== "bond" || !Number.isFinite(durationModel?.nominalBondDuration?.(facts.p, asOf)))) {
          missingDurationHoldings.push(item);
        }
        exposedValue += Math.abs(value);
        netValue += value;
      }
    }
    const absolute = entry.probabilityBasis ? entry.probabilityBasis === "Absolute" : Number.isFinite(entry.absolute);
    const pathProbability = absolute ? entry.absolute : entry.conditional;
    const probability = Number.isFinite(pathProbability) ? pathProbability : null;
    const kind = impactKindFor(entry);
    const coverage = unclassifiedHoldings.length ? holdings.length ? "partial" : "unknown" : holdings.length ? "complete" : "none";
    const durationCoverage = !rateSensitive || !holdings.length ? "none" : !missingDurationHoldings.length ? "complete"
      : holdings.length === missingDurationHoldings.length ? "unknown" : "partial";
    let impactReason = null;
    let change = null;
    if (kind === "qualitative" || !["positive", "negative"].includes(entry.direction)) impactReason = "qualitative";
    else if (!holdings.length) impactReason = unclassifiedHoldings.length ? "unknown_eligibility" : "no_exposure";
    else if (kind === "income") {
      const {annualYieldChange, months} = entry.incomeAssumption || {};
      if (!Number.isFinite(annualYieldChange) || Math.abs(annualYieldChange) > 1 || !Number.isSafeInteger(months) || months <= 0) impactReason = "missing_income_inputs";
      else if (entry.direction === "positive" && annualYieldChange < 0 || entry.direction === "negative" && annualYieldChange > 0) impactReason = "income_direction";
      else if (probability === null) impactReason = "missing_probability";
      else change = annualYieldChange * months / 12;
    } else if (probability === null) impactReason = "missing_probability";
    else if (rateSensitive && entry.priceShockProvided !== true) impactReason = missingDurationHoldings.length ? "missing_duration" : "missing_magnitude";
    else if (!Number.isFinite(entry.impactMagnitude)) impactReason = "missing_magnitude";
    else change = entry.impactMagnitude * (entry.direction === "positive" ? 1 : -1);
    const weightedImpact = change === null ? null : netValue * probability * change;
    return {entry, holdings, unclassifiedHoldings, coverage, durationCoverage, missingDurationHoldings, exposedValue, netValue,
      exposurePercent: totalPortfolioValue > 0 ? exposedValue / totalPortfolioValue : null,
      probability, probabilityBasis: absolute ? "Absolute" : "Conditional", impactReason,
      estimatedImpact: weightedImpact === 0 ? 0 : weightedImpact};
  }

  return { MODEL_VERSION, SCENARIOS, TRIGGER_MODULES, WORKFLOWS, translations, defaultSettings, normalizeSettings, assumptionValue, setAssumptionCase, calculateScenario, pathTo, priorStatus, researchExpired, researchScopesFor, impactKindFor, portfolioExposure };
});
