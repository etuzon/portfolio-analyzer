/* Presentation and local evidence editor for the shared stress-loss risk model. */
function stressRiskLanguage() {
  return typeof state !== "undefined" && state.language === "he" ? "he" : "en";
}

function stressRiskText(text, values = {}) {
  const translated = window.PortfolioI18n?.translate(text, stressRiskLanguage()) || text;
  return translated.replace(/\{(\w+)\}/g, (match, key) => Object.hasOwn(values, key) ? String(values[key]) : match);
}

function stressRiskEscape(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[character]);
}

function stressRiskNumber(value, digits = 1) {
  return new Intl.NumberFormat(stressRiskLanguage() === "he" ? "he-IL" : "en-US", {
    maximumFractionDigits: digits, minimumFractionDigits: digits,
  }).format(value);
}

function stressRiskExactPercent(value) {
  if (!(typeof value === "number" && Number.isFinite(value) && value >= 0)) return "";
  if (value > 0 && value < .0001) return `<${stressRiskNumber(.0001,4)}%`;
  if (value > 100 && value < 100.005) return value < 100.00005
    ? `>${stressRiskNumber(100,0)}%` : `${stressRiskNumber(value,4)}%`;
  return `${stressRiskNumber(value, value > 0 && value < .01 ? 4 : 2)}%`;
}

function stressRiskLossPercent(risk) {
  const valid = value => typeof value === "number" && Number.isFinite(value) && value >= 0;
  const automatic = ["portfolio-risk-provisional-v2", "portfolio-risk-provisional-v3"].includes(risk?.provisional_model);
  if (automatic && !Number.isFinite(risk?.score) && !Number.isFinite(risk?.estimated_score)) {
    if (risk?.provisional_scope === "known_values" || risk?.provisional_range) return null;
    if (valid(risk?.provisional_loss_pct)) return risk.provisional_loss_pct;
    return risk?.provisional_net_equity > 0 && valid(risk?.provisional_loss)
      ? risk.provisional_loss / risk.provisional_net_equity * 100 : null;
  }
  return valid(risk?.loss_pct) ? risk.loss_pct : null;
}

function stressRiskDisplay(risk) {
  const valid = value => typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= 100;
  const current = risk?.model === "portfolio-risk-v4";
  const available = valid(risk?.score);
  const estimated = !available && valid(risk?.estimated_score);
  const automatic = !available && !estimated && ["portfolio-risk-provisional-v2", "portfolio-risk-provisional-v3"].includes(risk?.provisional_model);
  const unknownScope = Boolean(automatic && (risk?.provisional_scope === "known_values" || risk?.provisional_range));
  const range = unknownScope ? {min:valid(risk?.provisional_range?.min) ? risk.provisional_range.min : 0,
    max:valid(risk?.provisional_range?.max) ? risk.provisional_range.max : 100} : null;
  const provisional = !available && !estimated && !unknownScope && valid(risk?.provisional_score);
  const compatibilityScore = available ? risk.score : estimated ? risk.estimated_score : provisional ? risk.provisional_score : null;
  const equity = automatic ? risk?.provisional_net_equity : risk?.net_equity;
  const nonpositiveEquity = current && !unknownScope && compatibilityScore === 100
    && typeof equity === "number" && Number.isFinite(equity) && equity <= 0;
  const rawLossPct = current && compatibilityScore !== null && !unknownScope && !nonpositiveEquity ? stressRiskLossPercent(risk) : null;
  const number = current ? compatibilityScore === null ? null : rawLossPct : compatibilityScore;
  const missing = provisional || unknownScope || (Array.isArray(risk?.gaps) && risk.gaps.length > 0) || risk?.coverage?.complete === false;
  const unit = number === null ? "" : current ? "%" : "/100";
  const value = nonpositiveEquity ? `${estimated || provisional ? "~" : ""}${stressRiskText("Nonpositive equity")}`
    : range && !current ? `${stressRiskNumber(range.min,0)}–${stressRiskNumber(range.max,0)}`
      : number === null ? stressRiskText("Incomplete") : `${estimated || provisional ? "~" : ""}${stressRiskNumber(number, current ? 1 : 0)}`;
  const scoreValue = current && nonpositiveEquity ? stressRiskText("Nonpositive equity") : current && Number.isFinite(rawLossPct)
    ? stressRiskNumber(compatibilityScore,0) : value;
  const rawLossFullValue = current && Number.isFinite(rawLossPct)
    ? `${estimated || provisional ? "~" : ""}${stressRiskExactPercent(rawLossPct)}` : "";
  return { number, available, estimated, provisional, automatic, unknownScope, range, missing,
    current, legacy: !current, rawLossPct, compatibilityScore, nonpositiveEquity, unit, value, fullValue: `${value}${unit}`,
    scoreValue, rawLossFullValue, scoreLabel: stressRiskText(current ? "Stress-loss score" : "Legacy stress score"),
    metricLabel: stressRiskText(current ? "Stress loss" : "Legacy stress score"),
    ceiling: provisional && !automatic && risk.provisional_basis === "missing_valuation_ceiling",
    statusLabel: unknownScope ? stressRiskText("Uncertain scope") : (automatic && provisional || estimated) ? stressRiskText("Estimate") : provisional ? stressRiskText("Partial data") : "" };
}

function stressRiskExposureContexts(response) {
  const topics = ["business_geography", "revenue_geography", "investment_geography", "asset_geography", "currency_exposure"];
  return (Array.isArray(response?.company_facts) ? response.company_facts : []).filter(fact =>
    fact?.fact_type === "reported_exposure_context" && fact.verification_status === "provenance_verified"
    && fact.verification_scope === "quotation_only" && fact.model_eligibility === "descriptive_only"
    && fact.fact_status === "source_excerpt" && fact.basis === "literal_reported_exposure_context"
    && fact.units === "source_text" && fact.value?.scope === "source_excerpt" && topics.includes(fact.value?.topic)
    && typeof fact.evidence_quote === "string" && fact.evidence_quote.trim());
}

function stressRiskCompanyFactsHtml(response) {
  const text = stressRiskText, escape = stressRiskEscape;
  const sourceLimitation = fact => {
    const label = {narrative_without_tables:"Narrative only; report tables were not reviewed.",
      selected_table_context:"Selected report table; this source excerpt does not cover the full filing."}[fact.source_scope];
    return label ? `<p>${escape(text(label))}</p>` : "";
  };
  const date = value => /^\d{4}-\d{2}-\d{2}(?:T.*)?$/.test(String(value || ""))
    ? String(value).slice(0,10).split("-").reverse().join("/") : "";
  const types = {functional_currency:"Functional currency",reporting_currency:"Reporting currency",revenue_currency:"Revenue currencies",
    expense_currency:"Expense currencies",operating_geography:"Operating geography"};
  const scopes = {issuer_consolidated:"Consolidated company",issuer:"Issuer",specified_entities:"Specified entities",specified_segment:"Specified segment",
    specified_assets:"Specified assets",unclear:"Scope not established"};
  const qualifiers = {all:"All",majority:"Majority",primarily:"Primarily",approximately:"Approximately",substantial:"Substantial",unspecified:"Unquantified"};
  const relationships = {functional:"Functional",presentation:"Presentation",denominated_in:"Denominated in",incurred_in:"Incurred in",incurred_in_or_linked_to:"Incurred in or linked to"};
  const extents = {worldwide:"Worldwide",single_country:"Single country",multiple_countries:"Multiple countries",region:"Reported region",unspecified:"Geography not established"};
  const facts = (Array.isArray(response?.company_facts) ? response.company_facts : []).filter(fact => fact?.verification_status === "verified"
    && fact.model_eligibility === "descriptive_only" && types[fact.fact_type]);
  const rows = facts.map(fact => {
    const value = fact.value || {};
    const currencies = (Array.isArray(value.currencies) ? value.currencies : []).filter(row => /^[A-Z]{3}$/.test(row?.code || "")).map(row => {
      const name = typeof currencyDisplayLabel === "function" ? currencyDisplayLabel(row.code) : row.code;
      const percent = typeof row.fraction === "number" ? row.fraction * 100 : NaN;
      const fraction = Number.isFinite(percent) && percent >= 0 && percent <= 100
        ? ` ${stressRiskNumber(percent,Math.abs(percent - Math.round(percent)) < 1e-8 ? 0 : 2)}%` : "";
      const relationship = relationships[row.relationship] && !["functional","presentation","denominated_in"].includes(row.relationship)
        ? ` · ${text(relationships[row.relationship])}` : "";
      const qualifiedName = qualifiers[row.qualifier] && row.qualifier !== "unspecified"
        ? `${text(qualifiers[row.qualifier])}: ${name}${fraction}` : `${name}${fraction}`;
      return `${qualifiedName}${relationship}`;
    });
    const countries = (Array.isArray(value.country_codes) ? value.country_codes : []).map(code => typeof countryDisplayLabel === "function" ? countryDisplayLabel(code) : code);
    const excluded = (Array.isArray(value.excluded_currency_codes) ? value.excluded_currency_codes : []).filter(code => /^[A-Z]{3}$/.test(code))
      .map(code => typeof currencyDisplayLabel === "function" ? currencyDisplayLabel(code) : code);
    const regionLabels = {"worldwide":"Worldwide","continental u.s.":"Continental United States","contiguous u.s.":"Contiguous United States"};
    const regions = (Array.isArray(value.regions) ? value.regions : []).filter(region => typeof region === "string"
      && !(value.extent === "worldwide" && region.toLowerCase() === "worldwide"))
      .map(region => regionLabels[region.toLowerCase()] ? text(regionLabels[region.toLowerCase()]) : region);
    const denominator = {reported_revenue:"Share of reported revenue",reported_expenses:"Share of reported expenses"}[value.denominator];
    const detail = [text(scopes[value.scope] || "Scope not established"), value.qualifier && value.qualifier !== "unspecified" ? text(qualifiers[value.qualifier] || "Unquantified") : "",
      ...currencies, excluded.length ? text("Currencies other than {currencies}", {currencies:excluded.join(", ")}) : "",
      value.extent ? text(extents[value.extent] || "Geography not established") : "", ...countries, ...regions,
      denominator ? text(denominator) : ""].filter(Boolean);
    const observed = date(fact.as_of);
    const dates = [observed ? text("Observed {date}",{date:observed}) : text("Observation date not established"),
      date(fact.report_period_end) ? text("Report period ended {date}",{date:date(fact.report_period_end)}) : "",
      date(fact.published_at) ? text("Published {date}",{date:date(fact.published_at)}) : ""].filter(Boolean);
    let source = "";
    try {
      const url = new URL(fact.source_url);
      if (url.protocol === "https:" && !url.username && !url.password) source = `<a href="${escape(url.href)}" target="_blank" rel="noopener noreferrer">${escape(text("Source"))}</a>`;
    } catch (_) { /* Invalid links are never made actionable. */ }
    const limitation = sourceLimitation(fact);
    const conflict = fact.fact_status === "conflicting" ? `<p><strong>${escape(text("Conflicting reported facts; no single current value was adopted."))}</strong></p>` : "";
    const partial = value.coverage === "partial" ? `<p>${escape(text("Partial reported breakdown; remaining allocations are not established."))}</p>` : "";
    const wording = [value.scope_text, fact.evidence_quote].filter(item => typeof item === "string" && item.trim());
    return `<li><strong>${escape(text(types[fact.fact_type]))}</strong>${conflict}<p><bdi dir="auto">${escape(detail.join(" · "))}</bdi></p>${partial}<p>${escape(dates.join(" · "))}${source ? ` · ${source}` : ""}</p>${limitation}${wording.length ? `<details><summary class="section-note">${escape(text("Source wording"))}</summary>${wording.map(item => `<p><bdi dir="auto">${escape(item)}</bdi></p>`).join("")}</details>` : ""}</li>`;
  }).join("");
  const topics = {business_geography:"Business geography",revenue_geography:"Revenue geography",investment_geography:"Investment geography",
    asset_geography:"Asset or collateral geography",currency_exposure:"Currency exposure context"};
  const contextRows = stressRiskExposureContexts(response).map(fact => {
    const observed = date(fact.as_of);
    const dates = [observed ? text("Observed {date}",{date:observed}) : text("Observation date not established"),
      date(fact.report_period_end) ? text("Report period ended {date}",{date:date(fact.report_period_end)}) : "",
      date(fact.published_at) ? text("Published {date}",{date:date(fact.published_at)}) : "",
      date(fact.retrieved_at) ? text("Retrieved {date}",{date:date(fact.retrieved_at)}) : ""].filter(Boolean);
    let source = "";
    try {
      const url = new URL(fact.source_url);
      if (url.protocol === "https:" && !url.username && !url.password) source = `<a href="${escape(url.href)}" target="_blank" rel="noopener noreferrer">${escape(text("Source"))}</a>`;
    } catch (_) { /* Invalid links are never made actionable. */ }
    const limitation = sourceLimitation(fact);
    return `<li><strong>${escape(text(topics[fact.value.topic]))}</strong>${limitation}<blockquote class="stress-risk-source-passage" dir="auto">${escape(fact.evidence_quote)}</blockquote><p>${escape(dates.join(" · "))}${source ? ` · ${source}` : ""}</p></li>`;
  }).join("");
  const normalized = rows ? `<section class="stress-risk-company-facts"><h3>${escape(text("Reported company facts"))}</h3><p>${escape(text("These reported facts describe the company. They do not supply complete economic allocations or change the risk calculation."))}</p><ul>${rows}</ul></section>` : "";
  const contexts = contextRows ? `<section class="stress-risk-exposure-context"><h3>${escape(text("Reported exposure context"))}</h3><p>${escape(text("Source wording matched to the retrieved report. Only quotation provenance is verified; these passages do not establish complete economic allocations or change the risk calculation or data completeness."))}</p><ul>${contextRows}</ul></section>` : "";
  return normalized + contexts;
}

function stressRiskProvisionalExplanation(risk) {
  const display = stressRiskDisplay(risk);
  if (display.automatic) {
    return stressRiskText(risk?.provisional_scope === "known_values" || risk?.provisional_range
      ? display.current
        ? "Incomplete exposure or pricing inputs prevent a whole-portfolio percentage. Known-position estimates are shown separately."
        : "Incomplete exposure or pricing inputs prevent a whole-portfolio point estimate. The range reflects unresolved scope; known-position estimates are shown separately."
      : "This estimate uses asset-class scenarios where complete inputs are unavailable. Cash reduces market exposure, and foreign-currency cash still carries currency risk. Missing data does not add a capital-loss penalty.");
  }
  if (risk?.provisional_basis === "unmodeled_exposure_allowance") {
    return stressRiskText("This provisional score adds a precautionary allowance equal to 100% of unmodeled long exposure to supported scenario losses. No rating or bond terms are inferred.");
  }
  return stressRiskText("A precautionary ceiling is shown because valuation or payoff inputs prevent a complete loss calculation. A score of 100 here is not evidence of insolvency or certain loss.");
}

function stressRiskLossAmountText(risk) {
  if (risk?.intrinsic === true) return "";
  if (stressRiskDisplay(risk).automatic) {
    if (risk.provisional_scope === "known_values" || risk.provisional_range) return "";
    if (!(typeof risk.provisional_loss === "number" && Number.isFinite(risk.provisional_loss))) return "";
    const currency = risk?.base_currency || (typeof state !== "undefined" ? state.baseCurrency : "");
    return currency ? stressRiskText("Estimated scenario loss amount: {amount} {currency}", {
      amount:stressRiskNumber(risk.provisional_loss,2),currency}) : "";
  }
  const completeAmount = typeof risk?.stress_loss === "number" && Number.isFinite(risk.stress_loss);
  const amount = completeAmount ? risk.stress_loss : risk?.partial_stress_loss;
  if (typeof amount !== "number" || !Number.isFinite(amount)) return "";
  const currency = risk?.base_currency || (typeof state !== "undefined" ? state.baseCurrency : "");
  if (!currency) return "";
  return stressRiskText(completeAmount ? "Modeled loss amount: {amount} {currency}" : "Known partial modeled loss amount: {amount} {currency}", {
    amount: stressRiskNumber(amount, 2), currency,
  });
}

function stressRiskForwardSensitivityText(risk) {
  const sensitivity = risk?.forward_sensitivity;
  if (!(typeof sensitivity?.loss_pct === "number" && Number.isFinite(sensitivity.loss_pct))) return "";
  if (risk?.model === "portfolio-risk-v4") return stressRiskText("Negative rating sensitivity: {percent}% scenario loss", {
    percent: stressRiskNumber(sensitivity.loss_pct),
  });
  if (!(typeof sensitivity?.score === "number" && Number.isFinite(sensitivity.score))) return "";
  return stressRiskText("Negative rating sensitivity: {score}/100 · {percent}% modeled loss", {
    score: stressRiskNumber(sensitivity.score, 0), percent: stressRiskNumber(sensitivity.loss_pct),
  });
}

function stressRiskScenarioLabel(code) {
  const name = String(code || "");
  const labels = {
    recession: "Recession", inflation: "Inflation and rising rates", rally: "Market rally",
    fx_only: "Currency movement", issuer_distress: "Issuer distress", issuer_rally: "Issuer price increase",
    country_crisis: "Country crisis", sovereign_crisis: "Sovereign credit stress",
    negative_rating_sensitivity: "Negative rating sensitivity",
    nonpositive_estimated_equity: "Nonpositive estimated net equity",
  };
  const prefix = Object.keys(labels).find(key => name === key || name.startsWith(`${key}:`) || name.startsWith(`${key}_`));
  let label = stressRiskText(labels[prefix] || "Adverse scenario");
  if (prefix === "country_crisis" && name.includes(":")) {
    const country = name.split(":").slice(1).join(":");
    const display = /^generic:[A-Z]{3}$/.test(country) ? `${stressRiskText("Unspecified country")} (${country.split(":")[1]})`
      : typeof countryName === "function" && /^[A-Z]{2}$/.test(country) ? countryName(country) : country;
    if (display) label += ` · ${display}`;
  }
  if (["issuer_distress", "issuer_rally"].includes(prefix) && name.includes(":")) {
    const issuer = name.split(":").slice(1).join(":");
    if (issuer) label += ` · ${issuer}`;
  }
  if (prefix && /(?:all_foreign|[A-Z]{3})_down$/.test(name)) label += ` · ${stressRiskText("Foreign currency weakens")}`;
  if (prefix && /(?:all_foreign|[A-Z]{3})_up$/.test(name)) label += ` · ${stressRiskText("Foreign currency strengthens")}`;
  return label;
}

function stressRiskGapText(code,detail="") {
  if(code==="credit_rating" && detail==="no_rating_found")return stressRiskText("Rating research completed, but no suitable bond rating was found. Required credit evidence remains unavailable.");
  const labels = {
    valuation: "A holding valuation or quantity is missing.",
    valuation_stale: "The saved value is out of date. Update the price before using it for a current assessment.",
    cash: "An account's cash balance is missing.",
    cash_currency_breakdown: "The currencies of account cash and borrowing are missing.",
    fx: "A required conversion rate or complete economic currency allocation is missing.",
    asset_class: "The asset class is missing.",
    unsupported_instrument: "This instrument needs a supported pricing model.",
    issuer_identity: "The legal issuer has not been established.",
    country: "The issuer or underlying country exposure is missing.",
    country_exposure: "A complete allocation of the investments' country exposures is missing.",
    country_currency: "The currency to use in the country-crisis scenario is missing.",
    sovereign_currency_basis: "The sovereign debt's local- or foreign-currency rating basis is missing.",
    country_rating: "A country credit rating that meets the source, date and currency requirements is missing.",
    credit_rating: "A suitable credit rating for this security or its issuer is missing.",
    company_rating_research: "Check the company credit rating.",
    rating_stale: "The saved credit rating needs to be checked again to confirm it is still current.",
    rating_unverified: "The rating is a manual assumption, without verified evidence.",
    bond_kind: "Choose corporate or direct sovereign debt.",
    bond_terms: "Confirm the bond's supported payment and redemption terms.",
    bond_cashflows: "The bond's future cash flows are missing.",
    bond_yield: "The continuous discount yield is missing.",
    bond_maturity: "A supported future redemption date is missing.",
    current_spread: "The current credit spread is needed to bound tightening gains in joint scenarios.",
    country_sensitivity: "The corporate bond's country sensitivity is missing.",
    fund_lookthrough: "The fund needs underlying issuer, credit, rate, country and currency allocations; an exposure profile alone is insufficient.",
    parameters_stale: "The bond's current yield or spread evidence is older than 7 days.",
    parameters_unverified: "User-entered instrument terms require explicit assumption mode for an estimate.",
    parameters_unavailable: "Risk inputs could not be loaded.",
  };
  return stressRiskText(labels[String(code || "").split(":")[0]] || "A required risk input is missing or unsupported.");
}

function stressRiskProxyAssumptionLines(risk) {
  const names = {
    money_market_proxy:"Money-market fund proxy", money_market:"Money-market fund proxy",
    bond_duration_proxy:"Bond sensitivity estimate", unrated_credit_proxy:"Credit risk uses assumptions; no agency rating is assigned",
    bond_duration_maturity_bound:"Sensitivity proxy capped by verified remaining maturity",
    credit_tightening_omitted:"Credit-tightening gains omitted because the current spread is missing",
    bond_fund_proxy:"Bond-fund category proxy", equity_fund_proxy:"Equity-fund category proxy", sector_fund_proxy:"Sector-fund category proxy",
    country_stress_proxy:"Country-crisis impact is estimated", country_sensitivity_proxy:"The bond's sensitivity to a country crisis is assumed",
    security_key_issuer_proxy:"Security identity used as a concentration proxy",
    government_bond_proxy:"Government-bond rate and credit proxy", sovereign_bond_proxy:"Government-bond rate and credit proxy",
    corporate_bond_proxy:"Corporate-bond rate and credit proxy", bond_proxy:"Bond rate and credit proxy",
    equity_proxy:"Equity market proxy", fund_proxy:"Fund asset-allocation proxy",
    unknown_asset_proxy:"Exposure or payoff model unavailable", recovery_model_required:"Recovery and payoff model required",
    currency_proxy:"Currency exposure is estimated",
    quote_currency_proxy:"Actual currency exposure is unknown; the estimate uses the trading currency.", economic_currency_estimate:"Currency exposure uses the supplied estimates",
    exposure_profile:"Declared exposure profile", stale_valuation:"Saved price used for an estimate",
    saved_valuation:"Saved price used for an estimate", undated_valuation:"Undated saved value used for an estimate",
    missing_rating_proxy:"Credit risk uses assumptions; no agency rating is assigned",
    duration_proxy:"Bond sensitivity estimate", issuer_identity_proxy:"Issuer grouping estimate",
  };
  const dateText = value => {
    const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(value || ""));
    return match ? `${match[3]}/${match[2]}/${match[1]}` : "";
  };
  const lines = [], seen = new Set(), assumptionGroups = new Map();
  for (const assumption of Array.isArray(risk?.provisional_assumptions) ? risk.provisional_assumptions : []) {
    const code = typeof assumption === "string" ? assumption : assumption?.code;
    const label = stressRiskText(names[code] || "Additional scenario assumption");
    const symbol = typeof assumption === "object" ? assumption?.symbol || "" : "";
    const observed = dateText(typeof assumption === "object" ? assumption?.valuation_date || assumption?.as_of || assumption?.source_date : "");
    const details = [];
    if (code === "bond_duration_maturity_bound") details.push(stressRiskText("This bound does not establish actual coupon duration."));
    if (code === "country_stress_proxy" && assumption?.basis === "issuer_domicile_proxy") details.push(stressRiskText("Actual country exposure is unknown; the estimate uses the issuer's registration country."));
    if (code === "country_stress_proxy" && assumption?.basis === "generic_country_proxy") details.push(stressRiskText("Country-specific evidence is missing; a general crisis scenario is used."));
    if (typeof assumption?.loss_fraction === "number" && Number.isFinite(assumption.loss_fraction)) details.push(stressRiskText("Local adverse move: {percent}%", {percent:stressRiskNumber(Math.abs(assumption.loss_fraction)*100)}));
    if (typeof assumption?.duration_years === "number" && Number.isFinite(assumption.duration_years)) details.push(stressRiskText("Duration assumption: {years} years", {years:stressRiskNumber(assumption.duration_years)}));
    if (typeof assumption?.spread_bps === "number" && Number.isFinite(assumption.spread_bps)) details.push(stressRiskText("Spread widening assumption: {bps} basis points", {bps:stressRiskNumber(assumption.spread_bps,0)}));
    const maturity = dateText(assumption?.maturity_date);
    if (maturity) details.push(`${stressRiskText("Maturity date")}: ${maturity}`);
    const referenceRetrieved = dateText(assumption?.reference_retrieved_at);
    if (referenceRetrieved) details.push(`${stressRiskText("Reference retrieval date")}: ${referenceRetrieved}`);
    if (assumption?.currency) details.push(stressRiskText("Currency assumed for this estimate: {currency}", {currency:typeof currencyDisplayLabel === "function" ? currencyDisplayLabel(assumption.currency) : assumption.currency}));
    const currencyExposures = assumption?.currency_exposures;
    if (currencyExposures && !Array.isArray(currencyExposures) && typeof currencyExposures === "object") {
      const allocations = Object.entries(currencyExposures).filter(([currency, fraction]) => /^[A-Z]{3}$/.test(currency)
        && typeof fraction === "number" && Number.isFinite(fraction) && fraction >= 0 && fraction <= 1)
        .map(([currency, fraction]) => `${currency} ${stressRiskNumber(fraction*100)}%`);
      if (allocations.length) details.push(stressRiskText("Currency allocation assumption: {allocation}", {allocation:allocations.join(", ")}));
    }
    if (observed) details.push(`${stressRiskText(code === "stale_valuation" ? "Saved price date" : "Source observation date")}: ${observed}`);
    const row = `${symbol ? `${symbol}: ` : ""}${label}${details.length ? ` · ${details.join(" · ")}` : ""}`;
    if (!seen.has(row)) {
      seen.add(row);
      if (!assumptionGroups.has(label)) assumptionGroups.set(label, []);
      assumptionGroups.get(label).push({row, detail:[symbol, ...details].filter(Boolean).join(" · ")});
    }
  }
  for (const [label, rows] of assumptionGroups) {
    if (rows.length === 1) lines.push(`• ${rows[0].row}`);
    else {
      lines.push(`${label}:`);
      lines.push(...rows.map(row => `• ${row.detail}`));
    }
  }
  const observed = dateText(risk?.provisional_valuation_date);
  if (observed) lines.unshift(`${stressRiskText("Saved price date")}: ${observed}`);
  return lines.length ? [stressRiskText("Estimate assumptions:"), ...lines] : [];
}

function stressRiskCompletenessLines(risk) {
  if (risk?.model !== "portfolio-risk-v4") return [];
  const evidence = risk.data_completeness;
  const validCount = value => Number.isInteger(value) && value >= 0;
  const validPercent = value => typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= 100;
  const percent = value => value > 0 && value < .1 ? `<${stressRiskNumber(.1)}`
    : value > 99.9 && value < 100 ? `>${stressRiskNumber(99.9)}` : stressRiskNumber(value);
  const caveat = stressRiskText("Data completeness, not prediction accuracy.");
  if (evidence?.model !== "risk-input-completeness-v1"
      || !validCount(evidence.missing_count) || !validCount(evidence.total_count)
      || evidence.missing_count > evidence.total_count) {
    return [stressRiskText("Risk data completeness: unavailable"), caveat];
  }
  if (evidence.empty === true) {
    return [stressRiskText("Risk data completeness: not applicable"),
      stressRiskText("No positions, cash or loans in this assessment."), caveat];
  }
  const blockers = Array.isArray(evidence.blockers) ? evidence.blockers : [];
  const lines = [validPercent(evidence.percent)
    ? stressRiskText("Risk data completeness: {percent}%", {percent:percent(evidence.percent)})
    : stressRiskText("Risk data completeness: unavailable"),
    stressRiskText("Missing input checks: {missing} of {total}", {
      missing:stressRiskNumber(evidence.missing_count,0), total:stressRiskNumber(evidence.total_count,0),
    }), stressRiskText("Applicable checks weighted by exposure."), caveat];
  const blockerText = {
    source_scope:"The source data do not cover the complete assessment scope.",
    loan_balance:"A registered loan balance or currency is missing.",
  };
  const seen = new Set(), criticalGaps = [];
  for (const blocker of blockers) {
    const code = typeof blocker?.code === "string" ? blocker.code : "";
    if (!code || seen.has(code)) continue;
    seen.add(code);
    criticalGaps.push(blockerText[code] ? stressRiskText(blockerText[code]) : stressRiskGapText(code));
    if (seen.size === 3) break;
  }
  if (criticalGaps.length) lines.push(stressRiskText("Critical gaps:"), ...criticalGaps.map(reason => `• ${reason}`));
  const labels = {valuation:"Valuation and quantities",instrument:"Instrument terms and pricing",issuer:"Issuer identity",
    currency:"Economic currency exposure",country:"Country exposure and credit",credit:"Security credit evidence",
    cash:"Cash and borrowing currencies",loan:"Registered loan evidence"};
  const groups = (Array.isArray(evidence.groups) ? evidence.groups : []).filter(group => labels[group?.code]
    && validCount(group.missing_count) && validCount(group.total_count)
    && group.missing_count > 0 && group.missing_count <= group.total_count)
    .slice().sort((a,b) => (validPercent(b.affected_value_percent) ? b.affected_value_percent : -1)
      - (validPercent(a.affected_value_percent) ? a.affected_value_percent : -1)
      || b.missing_count - a.missing_count || a.code.localeCompare(b.code));
  if (groups.length) lines.push(stressRiskText("Missing checks by category:"));
  for (const group of groups.slice(0,3)) {
    let row = stressRiskText("{group}: {missing} of {total}", {
      group:stressRiskText(labels[group.code]), missing:stressRiskNumber(group.missing_count,0),
      total:stressRiskNumber(group.total_count,0),
    });
    if (validPercent(group.affected_value_percent)) row += ` · ${stressRiskText("{percent}% of measured exposure affected", {
      percent:percent(group.affected_value_percent),
    })}`;
    lines.push(`• ${row}`);
  }
  if (groups.length > 3) lines.push(stressRiskText("Additional missing input groups: {count}", {
    count:stressRiskNumber(groups.length-3,0),
  }));
  if (validCount(evidence.assumed_count) && evidence.assumed_count > 0) {
    lines.push(stressRiskText("Assumed input checks: {count}; not counted as verified.", {
      count:stressRiskNumber(evidence.assumed_count,0),
    }));
  }
  return lines;
}

function stressRiskTooltip(risk) {
  const display = stressRiskDisplay(risk);
  const { available, estimated, provisional, automatic, unknownScope, range, missing, current } = display;
  const lines = current ? [`${display.metricLabel}: ${display.fullValue}${display.statusLabel ? ` · ${display.statusLabel}` : ""}`,
    stressRiskText(risk?.intrinsic === true
      ? "The percentage is the largest scenario loss relative to standalone instrument value, independent of position size."
      : "The percentage is the largest scenario loss relative to positive net equity."),
    stressRiskText("Fixed hypothetical shocks revalue current exposures immediately. These are assumptions, not forecasts, loss probabilities or a validated general risk rating.")]
    : [available ? `${stressRiskText("Legacy stress score")}: ${stressRiskNumber(risk.score, 0)}/100`
    : estimated ? `${stressRiskText("Estimated stress risk")}: ~${stressRiskNumber(risk.estimated_score, 0)}/100`
      : unknownScope ? `${stressRiskText("Risk range")}: ${stressRiskNumber(range.min,0)}–${stressRiskNumber(range.max,0)} · ${stressRiskText("Uncertain scope")}`
      : automatic && provisional ? `${stressRiskText("Estimated stress risk")}: ~${stressRiskNumber(risk.provisional_score, 0)}/100 · ${stressRiskText("Estimate")}`
      : provisional ? `${stressRiskText("Provisional stress risk")}: ~${stressRiskNumber(risk.provisional_score, 0)}/100 · ${stressRiskText("Partial data")}`
        : stressRiskText("Risk assessment incomplete"),
    stressRiskText("Legacy scale: twice the modeled loss percentage, capped at 100. Compare only matching model versions and currencies.")];
  if (current) lines.splice(2,0,...stressRiskCompletenessLines(risk));
  if (current && unknownScope) lines.push(stressRiskText("The whole-portfolio loss percentage is unavailable. A capped index range is not an economic loss bound; leveraged or short positions can lose more than net equity."));
  if (current && Number.isFinite(display.rawLossPct)) lines.push(stressRiskText("Rounded stress-loss score: {score} (0–100), calculated from the unrounded loss percentage. Exact scenario loss: {loss}.", {
    score:display.scoreValue, loss:display.rawLossFullValue,
  }));
  if (display.nonpositiveEquity) lines.push(stressRiskText("A loss percentage is undefined when net equity is nonpositive and exposure or borrowing remains. The saved boundary flag is not a measured 100% loss or a verified insolvency finding."));
  if (estimated) lines.push(stressRiskText("This estimate uses explicit assumptions. It is separate from a score supported by complete verified inputs."));
  if (provisional || unknownScope) {
    lines.push(stressRiskProvisionalExplanation(risk));
    const currency = risk.base_currency || (typeof state !== "undefined" ? state.baseCurrency : "");
    if (automatic) {
      if (!unknownScope && risk.provisional_score === 100 && typeof risk.provisional_net_equity === "number"
          && risk.provisional_net_equity <= 0) lines.push(stressRiskText("Reported values imply nonpositive net equity with exposure or borrowing. This is an estimate using the stated saved values, not a verified insolvency finding."));
      if (!unknownScope && risk.provisional_net_equity > 0 && typeof risk.provisional_loss === "number" && Number.isFinite(risk.provisional_loss)) {
        lines.push(stressRiskText("Largest estimated scenario loss: {percent}%", {percent:stressRiskNumber(risk.provisional_loss/risk.provisional_net_equity*100)}));
      }
      const knownScore = risk.provisional_known_score ?? (unknownScope ? risk.provisional_score : null);
      if (current && unknownScope && typeof risk.provisional_known_loss_pct === "number" && Number.isFinite(risk.provisional_known_loss_pct)) {
        lines.push(stressRiskText("Known positions only: ~{percent}% scenario loss", {percent:stressRiskNumber(risk.provisional_known_loss_pct)}));
      } else if (!current && unknownScope && typeof knownScore === "number" && Number.isFinite(knownScore)) {
        lines.push(stressRiskText("Supported known positions only: ~{score}/100", {score:stressRiskNumber(knownScore,0)}));
      }
      if (!risk.intrinsic && currency && typeof risk.provisional_proxy_gross === "number" && Number.isFinite(risk.provisional_proxy_gross)) {
        lines.push(stressRiskText("Value using asset-class proxies: {amount} {currency}", {amount:stressRiskNumber(risk.provisional_proxy_gross,2),currency}));
      }
      lines.push(...stressRiskProxyAssumptionLines(risk));
    } else if (!risk.intrinsic && currency && typeof risk.provisional_loss === "number" && Number.isFinite(risk.provisional_loss)) {
      lines.push(stressRiskText("Provisional loss including allowance: {amount} {currency}", { amount: stressRiskNumber(risk.provisional_loss, 2), currency }));
    }
    if (!automatic && !risk.intrinsic && currency && typeof risk.provisional_unmodeled_gross === "number" && Number.isFinite(risk.provisional_unmodeled_gross)) {
      lines.push(stressRiskText("Unmodeled exposure allowance: {amount} {currency}", { amount: stressRiskNumber(risk.provisional_unmodeled_gross, 2), currency }));
    }
    if (!automatic && risk.provisional_model === "portfolio-risk-provisional-v1") lines.push(stressRiskText("This saved result uses the earlier precautionary method. Current estimates use asset-class scenarios."));
  }
  if (missing) lines.push(stressRiskText("Some risk inputs are missing. Review the details below."));
  if (!automatic && typeof risk?.loss_pct === "number" && Number.isFinite(risk.loss_pct)) {
    lines.push(stressRiskText(!available && !estimated ? "Known partial modeled loss: {percent}%" : "Largest modeled loss: {percent}%", { percent: stressRiskNumber(risk.loss_pct) }));
    if (risk.worst_scenario) lines.push(`${stressRiskText("Binding scenario")}: ${stressRiskScenarioLabel(risk.worst_scenario)}`);
  }
  const amount = stressRiskLossAmountText(risk);
  if (amount) lines.push(amount);
  const sensitivity = stressRiskForwardSensitivityText(risk);
  if (sensitivity) {
    lines.push(sensitivity);
    lines.push(stressRiskText("This separate sensitivity assumes one broad rating-bucket downgrade. Published grades and the baseline score are unchanged."));
  }
  if (typeof risk?.contribution?.loss_contribution_pct === "number" && Number.isFinite(risk.contribution.loss_contribution_pct)) {
    lines.push(stressRiskText(current
      ? "Contribution to portfolio loss: {percent} percentage points of net equity"
      : "Contribution to portfolio stress loss: {percent}%", { percent: stressRiskNumber(risk.contribution.loss_contribution_pct) }));
    lines.push(stressRiskText("The holding score describes standalone instrument exposure. Its signed portfolio contribution is shown separately."));
    lines.push(stressRiskText("Contribution uses the portfolio's binding scenario; a negative value offsets modeled loss."));
  }
  if (!available && !estimated) lines.push(stressRiskText("Missing inputs do not mean zero risk. Known partial scenarios do not establish a complete score."));
  if (typeof risk?.coverage?.covered_value_percent === "number" && Number.isFinite(risk.coverage.covered_value_percent)) {
    lines.push(stressRiskText(automatic ? "Full-model input coverage: {percent}% of gross securities and positive cash" : "Input coverage: {percent}% of gross securities and positive cash", { percent: stressRiskNumber(risk.coverage.covered_value_percent) }));
  }
  if (current && !risk?.intrinsic) lines.push(stressRiskText("Employee equity and savings without underlying allocations are excluded; this is not a whole-wealth assessment."));
  else if (risk?.coverage?.whole_wealth_available === false || risk?.coverage?.unmodeled_savings_count > 0) lines.push(stressRiskText("Savings without underlying allocations are excluded; this is securities and cash risk."));
  const debt = risk?.funding?.cash_debt ?? risk?.cash_debt;
  if (typeof debt === "number" && debt > 0) {
    const currency = risk.base_currency || (typeof state !== "undefined" ? state.baseCurrency : "");
    lines.push(`${stressRiskText("Modeled borrowing")}: ${stressRiskNumber(debt, 2)} ${currency}`.trim());
    lines.push(stressRiskText("Borrowing reduces net equity. Cash in another account does not establish transferable funding."));
  }
  if (!current && risk?.net_equity <= 0 && available && risk.score === 100) lines.push(stressRiskText("Exposure or borrowing with nonpositive net equity is scored 100."));
  const seen = new Set(), gapGroups = new Map();
  for (const gap of Array.isArray(risk?.gaps) ? risk.gaps : []) {
    const reason = stressRiskGapText(gap?.code || gap,gap?.detail);
    const key = JSON.stringify([reason, gap?.symbol || ""]);
    if (seen.has(key)) continue;
    seen.add(key);
    if (!gapGroups.has(reason)) gapGroups.set(reason, []);
    gapGroups.get(reason).push(gap?.symbol || "");
  }
  for (const [reason, symbols] of gapGroups) {
    if (symbols.length === 1) lines.push(`• ${symbols[0] ? `${symbols[0]}: ` : ""}${reason}`);
    else {
      lines.push(`${reason}:`);
      lines.push(...symbols.map(symbol => `• ${symbol || stressRiskText("Scope not specified")}`));
    }
  }
  lines.push(stressRiskText(current
    ? "Scenario sizes and rating mappings are explicit assumptions. Liquidity, custody, deposit protection, purchasing power and personal suitability are assessed separately."
    : "Scenario sizes and rating mappings are explicit assumptions. Liquidity, deposit protection and personal suitability are assessed separately."));
  return lines.join("\n");
}

function stressRiskExplanationSections(risk) {
  const display = stressRiskDisplay(risk);
  // Frozen legacy observations retain their recorded scale and explanation.
  if (!display.current) return [];
  const text = stressRiskText;
  const finite = value => typeof value === "number" && Number.isFinite(value);
  const nonnegative = value => finite(value) && value >= 0;
  const score = Number.isFinite(display.compatibilityScore) ? stressRiskNumber(display.compatibilityScore, 0) : "";
  const percent = nonnegative(display.rawLossPct) ? display.rawLossFullValue || stressRiskExactPercent(display.rawLossPct) : "";
  const currency = risk?.base_currency || (typeof state !== "undefined" ? state.baseCurrency : "");
  const moneyText = value => {
    const unit = typeof currencyDisplayLabel === "function" ? currencyDisplayLabel(currency) : currency;
    const amount = value > 0 && value < .000001 ? `<${stressRiskNumber(.000001,6)}`
      : stressRiskNumber(value,value > 0 && value < .0001 ? 6 : value > 0 && value < .01 ? 4 : 2);
    return `\u2068${amount} ${unit}\u2069`;
  };
  const sections = [], why = [];
  if (display.nonpositiveEquity) {
    why.push(text("This is a funding warning, not a measured 100% loss. Net equity is zero or negative, so a loss percentage cannot be calculated."));
  } else if (display.unknownScope || !percent) {
    why.push(text("A score for the whole scope cannot be established from the available inputs. Missing values are not treated as zero."));
  } else {
    why.push(text(display.rawLossPct > 100
      ? "The badge is capped at 100, but the modeled loss is {percent}. Losses can exceed net equity."
      : "The score is {score} because the largest tested loss is {percent}, rounded to a whole number.", {score, percent}));
    if (risk?.intrinsic === true) {
      why.push(text("This is the instrument's standalone loss percentage. Holding fewer units does not change this score."));
    } else {
      const loss = display.automatic ? risk?.provisional_loss : risk?.stress_loss;
      const equity = display.automatic ? risk?.provisional_net_equity : risk?.net_equity;
      if (nonnegative(loss) && finite(equity) && equity > 0 && currency) {
        why.push(text("Modeled loss {loss} divided by net value after debt {equity} gives {percent}.", {
          loss:moneyText(loss), equity:moneyText(equity), percent,
        }));
      }
    }
  }
  why.push(text("This is a stress-test estimate, not a probability or forecast."));
  sections.push({title:score && percent && !display.nonpositiveEquity && !display.unknownScope ? text("Why is the score {score}?", {score}) : text("What does this result mean?"), lines:why});

  const scenario = !display.nonpositiveEquity && !display.unknownScope
    ? String(display.automatic ? risk?.provisional_worst_scenario || "" : risk?.worst_scenario || "") : "";
  const drivers = [];
  if (scenario && scenario !== "none") {
    drivers.push(text("The largest loss comes from: {scenario}.", {scenario:stressRiskScenarioLabel(scenario)}));
    if (scenario.startsWith("issuer_distress")) {
      drivers.push(text("For ordinary shares, this case assumes a 60% fall at the affected issuer; bonds use their own pricing terms. The exposure mix and cash determine the whole-portfolio percentage."));
    } else if (scenario.startsWith("issuer_rally")) {
      drivers.push(text("For ordinary shares, this case assumes a 100% issuer price increase, which can cause losses on shorts; bonds use their own pricing terms."));
    } else if (scenario.startsWith("country_crisis") || scenario.startsWith("sovereign_crisis")) {
      drivers.push(text("This case combines the affected country's market or credit shock with the currency movement declared by the model."));
    } else if (scenario.startsWith("inflation")) {
      drivers.push(text("This case stresses market prices, interest rates and credit spreads together."));
    } else if (scenario.startsWith("fx_only")) {
      drivers.push(text("This case changes exchange rates relative to the reporting currency."));
    } else {
      drivers.push(text("The model applies the price and currency shocks in this case together, then measures the combined loss."));
    }
    const contributions = (Array.isArray(risk?.position_contributions) ? risk.position_contributions : [])
      .filter(row => typeof row?.symbol === "string" && finite(row.pnl) && row.pnl < 0 && nonnegative(row.loss_contribution_pct))
      .slice().sort((a,b) => a.pnl-b.pnl);
    if (contributions.length && !risk.intrinsic) {
      const top = contributions[0];
      drivers.push(text("Largest holding contribution in this case: {symbol}, {percent} percentage points of net equity.", {
        symbol:top.symbol, percent:stressRiskNumber(top.loss_contribution_pct),
      }));
    }
  } else if (display.nonpositiveEquity) {
    drivers.push(text("Borrowing and liabilities must be reviewed against the assets in this scope before interpreting a loss percentage."));
  } else if (scenario === "none" && display.rawLossPct === 0) {
    drivers.push(text("The tested scenarios show no modeled loss for this scope. This does not establish that it is risk-free."));
  } else {
    drivers.push(text("The available result does not establish a main driver for the whole scope. Review the missing inputs first."));
  }
  sections.push({title:text("What drives the risk?"), lines:drivers});

  const actions = [];
  if (display.unknownScope || !percent && !display.nonpositiveEquity) {
    actions.push(text("Complete the missing valuations, exposure or instrument inputs before comparing changes to the whole portfolio."));
  } else if (display.nonpositiveEquity) {
    actions.push(text("Review recorded borrowing, loan balances, cash and asset values. A separate funding calculation is needed before comparing alternatives."));
  } else if (display.rawLossPct === 0) {
    actions.push(text("The tested scenarios already show zero modeled loss. There is no lower result to target here; other risks remain outside this measure."));
  } else {
    if (risk?.intrinsic === true) actions.push(text("To change portfolio impact, compare the amount held and other exposures. A smaller position does not lower this instrument's standalone score."));
    if (scenario.startsWith("issuer_")) actions.push(text("Test less dependence on this issuer in Explore lower risk, where supported."));
    else if (scenario.startsWith("country_") || scenario.startsWith("sovereign_")) actions.push(text("Review the country allocation and compare portfolios with different country concentrations."));
    else if (scenario.startsWith("fx_only") || /(?:all_foreign|[A-Z]{3})_(?:up|down)$/.test(scenario)) actions.push(text("Review economic currency exposure and compare portfolio alternatives with different currency exposure."));
    else if (scenario.startsWith("inflation")) actions.push(text("Review rate and credit exposure, then compare alternatives using their actual instrument terms."));
    else actions.push(text("Use Explore lower risk to compare supported portfolio alternatives without changing your holdings."));
    const debt = risk?.funding?.total_debt ?? risk?.funding?.cash_debt ?? risk?.cash_debt;
    if (finite(debt) && debt > 0) actions.push(text("Borrowing and loans reduce net value, making the same market loss a larger percentage. Review funding before comparing changes."));
    actions.push(text("Compare the money loss as well as the percentage. Recalculate alternatives: another scenario may become worse; a reduction is not guaranteed."));
  }
  sections.push({title:text("What can you compare?"), lines:actions.slice(0,4)});

  const quality = [];
  if (display.estimated || display.provisional || display.unknownScope || display.missing) {
    const completeness = risk?.data_completeness;
    if (Number.isInteger(completeness?.missing_count) && Number.isInteger(completeness?.total_count)
        && completeness.missing_count >= 0 && completeness.total_count >= completeness.missing_count) {
      quality.push(text("{missing} of {total} required input checks are missing or assumed. They do not add points to the score.", {
        missing:stressRiskNumber(completeness.missing_count,0), total:stressRiskNumber(completeness.total_count,0),
      }));
    } else quality.push(text("Some inputs are missing or assumed. Missing data does not add points to the score."));
    quality.push(text("Use Review risk inputs to replace assumptions with evidence. Better evidence can raise or lower the estimate; it does not itself reduce the investment's exposure."));
  } else quality.push(text("This calculation has the inputs required by the model. That does not establish that future losses are limited to this amount."));
  sections.push({title:text("Improve the estimate separately"), lines:quality, collapsed:true});
  sections.push({title:text("Calculation details"), lines:[], collapsed:true, technical:true});
  return sections;
}

function stressRiskSummaryHtml(risk, options = {}) {
  if (!risk) return "";
  const escape = stressRiskEscape;
  const display = stressRiskDisplay(risk);
  const unavailable = !display.available;
  const estimate = display.estimated;
  const percent = display.current ? display.rawLossPct : !display.automatic ? risk.loss_pct : null;
  const lossText = typeof percent === "number" && Number.isFinite(percent)
    ? stressRiskText(display.current
      ? risk.intrinsic ? "Standalone scenario loss: {percent}%" : "Largest scenario loss: {percent}% of net equity"
      : unavailable && !estimate ? "Known partial modeled loss: {percent}%" : "Largest modeled loss: {percent}%", { percent: stressRiskNumber(percent) })
    : display.current && display.unknownScope && typeof risk.provisional_known_loss_pct === "number" && Number.isFinite(risk.provisional_known_loss_pct)
      ? stressRiskText("Known positions only: ~{percent}% scenario loss", {percent:stressRiskNumber(risk.provisional_known_loss_pct)}) : "";
  const loss = lossText ? `<span>${escape(lossText)}</span>` : "";
  const scenarioCode = display.nonpositiveEquity ? "" : display.automatic ? risk.provisional_worst_scenario : risk.worst_scenario;
  const scenario = scenarioCode ? `<small>${escape(stressRiskScenarioLabel(scenarioCode))}</small>` : "";
  const amountText = stressRiskLossAmountText(risk);
  const amount = amountText ? `<span>${escape(amountText)}</span>` : "";
  const sensitivityText = stressRiskForwardSensitivityText(risk);
  const sensitivity = sensitivityText ? `<small>${escape(sensitivityText)}</small><small>${escape(stressRiskText("One rating-bucket downgrade assumption; baseline unchanged."))}</small>` : "";
  const provisional = display.automatic ? `<small class="stress-risk-provisional-note">${escape(stressRiskText(display.unknownScope
    ? "Incomplete exposure or pricing inputs; review missing risk data." : "Estimate using asset-class scenarios; data quality is shown separately."))}</small>`
    : display.provisional ? `<small class="stress-risk-provisional-note">${escape(stressRiskText(risk.provisional_basis === "unmodeled_exposure_allowance"
      ? "Includes a precautionary allowance for unmodeled exposure." : "Precautionary ceiling; complete inputs are still needed."))}</small>` : "";
  const incomplete = display.nonpositiveEquity ? `<span class="stress-risk-incomplete">${escape(stressRiskText("Loss percentage undefined with nonpositive equity."))}</span>`
    : unavailable && !display.provisional && !display.unknownScope ? `<span class="stress-risk-incomplete">${escape(stressRiskText(estimate ? "Estimate from explicit assumptions" : "Risk assessment incomplete"))}</span>` : "";
  const scope = risk.coverage?.whole_wealth_available === false || risk.coverage?.unmodeled_savings_count > 0
    ? `<small>${escape(stressRiskText(display.current
      ? "Employee equity and savings without underlying allocations are excluded."
      : "Savings without underlying allocations are excluded; this is securities and cash risk."))}</small>` : "";
  return `<div class="stress-risk-summary${options.compact ? " is-compact" : ""}">${incomplete}${provisional}${loss}${amount}${scenario}${sensitivity}${scope}</div>`;
}

function stressRiskGapsHtml(risk) {
  // The calculation keeps unavailable required evidence. This list contains
  // unfinished actions, so a completed negative search is shown in the rating
  // details instead of repeatedly asking the user to find the same rating.
  const required = (Array.isArray(risk?.gaps) ? risk.gaps : []).filter(gap =>
    !(gap?.code === "credit_rating" && gap?.detail === "no_rating_found"));
  const research = Array.isArray(risk?.research_tasks) ? risk.research_tasks : [];
  const gaps = [...required, ...research];
  if (!gaps.length) return "";
  const escape = stressRiskEscape;
  const seen = new Set();
  const entries = gaps.filter(gap => {
    const key = `${gap?.code || gap}:${gap?.symbol || ""}:${gap?.security_key || ""}`;
    if (seen.has(key)) return false;
    seen.add(key); return true;
  }).map(gap => {
    const key = gap?.security_key || "";
    const symbol = gap?.symbol || "";
    const code = String(gap?.code || gap).split(":")[0];
    const [listingSymbol, market = "", currency = ""] = key.split("|");
    let action = "";
    if (["valuation", "valuation_stale"].includes(code)) {
      action = `<button type="button" class="secondary compact-button" data-modal="pricesModal">${escape(stressRiskText("Review saved prices"))}</button>`;
    } else if (["cash", "cash_currency_breakdown"].includes(code)) {
      action = `<button type="button" class="secondary compact-button" data-modal="accountsModal">${escape(stressRiskText("Review accounts"))}</button>`;
    } else if (key && ["credit_rating", "company_rating_research", "country_rating", "rating_stale", "rating_unverified", "issuer_identity", "country"].includes(code)) {
      action = `<button type="button" class="secondary compact-button" data-security-detail-symbol="${escape(listingSymbol || symbol)}" data-security-detail-market-key="${escape(market)}" data-security-detail-stock-market="${escape(market)}" data-security-detail-currency="${escape(currency)}">${escape(stressRiskText("Review ratings and sources"))}</button>`;
    } else if (key && ["fx", "country_exposure"].includes(code)) {
      action = `<button type="button" class="secondary compact-button" data-stress-risk-exposure="${escape(listingSymbol || symbol)}" data-stress-risk-market="${escape(market)}">${escape(stressRiskText("Review exposure profile"))}</button>`;
    } else if (code === "fund_lookthrough") {
      action = `<button type="button" class="secondary compact-button" data-modal="xrayModal">${escape(stressRiskText("Review fund holdings"))}</button>`;
    } else if (key) {
      action = `<button type="button" class="secondary compact-button" data-risk-inputs-security-key="${escape(key)}" data-risk-inputs-symbol="${escape(symbol)}">${escape(stressRiskText("Review risk inputs"))}</button>`;
    }
    const gapKey = JSON.stringify([String(gap?.code || gap), symbol, key]);
    return `<li data-risk-gap-key="${escape(gapKey)}"><div>${symbol ? `<bdi dir="ltr">${escape(symbol)}</bdi> · ` : ""}${escape(stressRiskGapText(gap?.code || gap,gap?.detail))}</div>${action}</li>`;
  });
  const note = required.length ? `<p>${escape(stressRiskText("Add the missing information, then reload risk inputs. Results for known holdings do not describe the risk of the whole portfolio."))}</p>` : "";
  const researchNote = research.length ? `<p>${escape(stressRiskText("Company-rating checks do not change stock losses, scores or model coverage."))}</p>` : "";
  const retrieval = required.length ? `<div class="risk-retrieval-actions"><button type="button" class="secondary compact-button" data-open-risk-input-retrieval="run">${escape(stressRiskText("Find missing risk data"))}</button><button type="button" class="secondary compact-button" data-open-risk-input-retrieval="schedule">${escape(stressRiskText("Schedule risk data updates"))}</button></div>` : "";
  return `<details class="stress-risk-gaps"><summary>${escape(stressRiskText("Missing risk inputs"))}</summary>${note}${researchNote}<ul class="stress-risk-gap-list" tabindex="0" aria-label="${escape(stressRiskText("Missing risk inputs"))}">${entries.join("")}</ul>${retrieval}</details>`;
}

(() => {
  const session = { target: null, response: null, generation: 0, pending: false, actor: "", touched: new Set() };
  const element = id => document.getElementById(id);
  const actor = () => typeof currentUser === "function" ? String(currentUser()?.id || currentUser()?.username || "") : "";
  const writable = () => typeof canWrite === "function" && canWrite();
  const text = stressRiskText;
  const setStatus = value => { if (element("stressRiskInputsStatus")) element("stressRiskInputsStatus").textContent = value; };
  const fields = ["InstrumentKind", "PricingModel", "Maturity", "ZeroConfirmed", "Cashflows", "Yield", "Spread", "CountrySensitivity", "SovereignBasis", "CountryCode", "CountryCurrency", "CountryBasis", "PlainBond", "Assumptions", "AsOf", "Source", "Notes"];
  const input = name => element(`stressRisk${name}`);
  const value = name => input(name)?.value.trim() || "";
  const assign = (name, next) => { if (input(name)) input(name).value = next ?? ""; };
  const date = raw => typeof parseDateInput === "function" ? parseDateInput(raw) : /^\d{4}-\d{2}-\d{2}$/.test(raw) ? raw : "";
  const displayedDate = raw => typeof formatDate === "function" ? formatDate(raw) : raw || "";
  function refreshControls() {
    const isBond = ["corporate_bond", "sovereign_bond"].includes(value("InstrumentKind"));
    const government = value("InstrumentKind") === "sovereign_bond";
    if (element("stressRiskFundNote")) element("stressRiskFundNote").hidden = value("InstrumentKind") !== "fund";
    if (element("stressRiskBondFields")) element("stressRiskBondFields").hidden = !isBond;
    if (element("stressRiskZeroFields")) element("stressRiskZeroFields").hidden = value("PricingModel") !== "zero_coupon_continuous";
    if (element("stressRiskCashflowFields")) element("stressRiskCashflowFields").hidden = value("PricingModel") !== "cashflows_continuous";
    if (element("stressRiskSovereignFields")) element("stressRiskSovereignFields").hidden = !government;
    if (element("stressRiskCorporateFields")) element("stressRiskCorporateFields").hidden = !isBond || government;
    fields.forEach(name => { if (input(name)) input(name).disabled = session.pending || !writable(); });
    const save = element("saveStressRiskInputs");
    const clear = element("clearStressRiskInputs");
    if (save) save.disabled = session.pending || !session.response || !writable();
    if (clear) { clear.disabled = session.pending || !session.response || !writable(); clear.hidden = !Object.keys(session.response?.local_parameters ?? session.response?.parameters ?? {}).length; }
    if (element("reloadStressRiskInputs")) element("reloadStressRiskInputs").disabled = session.pending;
    if (element("stressRiskViewerNote")) element("stressRiskViewerNote").hidden = writable();
    element("stressRiskInputsModal")?.querySelector(".modal-card")?.setAttribute("aria-busy", String(session.pending));
  }
  function fill(response) {
    // Public facts remain read-only context; a manual save must never copy them
    // into a fresh user-entered parameter bag or replace their observation date.
    const p = response.local_parameters ?? response.parameters ?? {};
    session.touched.clear();
    assign("InstrumentKind", p.instrument_kind);
    assign("PricingModel", p.pricing_model);
    assign("Maturity", displayedDate(p.maturity_date));
    assign("Cashflows", (p.cashflows || []).map(row => `${displayedDate(row.date)}, ${row.amount}`).join("\n"));
    assign("Yield", typeof p.continuous_yield === "number" ? p.continuous_yield * 100 : "");
    assign("Spread", p.current_spread_bps);
    assign("CountrySensitivity", p.country_sensitivity);
    assign("SovereignBasis", p.sovereign_currency_basis);
    assign("CountryCode", p.country_code);
    assign("CountryCurrency", p.country_currency);
    assign("CountryBasis", p.country_basis);
    if (input("PlainBond")) input("PlainBond").checked = p.plain_nominal_noncallable === true;
    if (input("ZeroConfirmed")) input("ZeroConfirmed").checked = p.zero_coupon_confirmed === true;
    if (input("Assumptions")) input("Assumptions").checked = p.assumptions_enabled === true;
    assign("AsOf", displayedDate(p.as_of));
    assign("Source", p.source_url); assign("Notes", p.notes);
    const sources = element("stressRiskRatingSources");
    if (sources) sources.textContent = text("Agency ratings are read from saved verified evidence. This editor does not create or verify an agency rating.");
    const research = element("stressRiskResearchedInputs");
    if (research) {
      const labels = {instrument_kind:"Instrument type for risk",pricing_model:"Bond pricing model",maturity_date:"Contractual redemption date",cashflows:"Future bond payments",
        continuous_yield:"Continuous discount yield (%)",current_spread_bps:"Current credit spread (basis points)",country_sensitivity:"Country spread sensitivity (0–1)",
        sovereign_currency_basis:"Sovereign rating currency basis",country_code:"Country",country_currency:"Country crisis currency",country_basis:"Country exposure basis",
        plain_nominal_noncallable:"Plain nominal noncallable bond",zero_coupon_confirmed:"Confirmed zero coupon",as_of:"Information date"};
      const names = {equity:"Equity",fund:"Fund",corporate_bond:"Corporate bond",sovereign_bond:"Direct sovereign bond",
        zero_coupon_continuous:"Confirmed zero-coupon redemption",cashflows_continuous:"Explicit future payment schedule",local_currency:"Local-currency debt",foreign_currency:"Foreign-currency debt",
        economic_exposure:"Reported economic exposure",issuer_domicile_proxy:"Issuer domicile proxy"};
      const show = (key, value) => {
        if (typeof value === "boolean") return text(value ? "Yes" : "No");
        if (["maturity_date","as_of"].includes(key)) return displayedDate(value);
        if (key === "cashflows") return (value || []).map(row=>`${displayedDate(row.date)}, ${stressRiskNumber(row.amount,2)}`).join("; ");
        if (key === "continuous_yield") return `${stressRiskNumber(value * 100,2)}%`;
        if (key === "country_code" && typeof countryDisplayLabel === "function") return countryDisplayLabel(value);
        if (key === "country_currency" && typeof currencyDisplayLabel === "function") return currencyDisplayLabel(value);
        if (typeof value === "number") return stressRiskNumber(value,2);
        return text(names[value] || String(value));
      };
      const rows = Object.entries(response.researched_parameters || {}).filter(([key])=>labels[key]);
      const companyFacts = stressRiskCompanyFactsHtml(response);
      research.hidden = !rows.length && !companyFacts;
      const seen = new Set();
      const links = (response.source_evidence || []).filter(row => {
        if (!row?.source_url || seen.has(row.source_url)) return false;
        seen.add(row.source_url); return true;
      }).map((row,index) => {
        try {
          const url = new URL(row.source_url);
          if (!["https:","http:"].includes(url.protocol) || url.username || url.password) return "";
          const reference = row.basis === "iso4217_country_reference";
          const referenceDate = row.reference_published_at || row.as_of;
          const dateText = reference ? referenceDate ? text("Reference list published {date}",{date:displayedDate(referenceDate)}) : ""
            : row.as_of ? `${text("Information date")}: ${displayedDate(row.as_of)}` : "";
          const retrieved = reference && row.retrieved_at ? text("Retrieved {date}",{date:typeof formatDateTime === "function" ? formatDateTime(row.retrieved_at) : displayedDate(row.retrieved_at)}) : "";
          const saved = reference && row.reference_cache_status === "refresh_failed_using_saved" ? text("Reference refresh failed; using saved list.") : "";
          return `<li><a href="${stressRiskEscape(url.href)}" target="_blank" rel="noopener noreferrer">${stressRiskEscape(text("Source {number}",{number:index+1}))}</a>${[dateText,retrieved,saved].filter(Boolean).map(value=>` · ${stressRiskEscape(value)}`).join("")}</li>`;
        } catch { return ""; }
      }).filter(Boolean);
      research.innerHTML = companyFacts + (rows.length ? `<h3>${stressRiskEscape(text("Researched risk evidence"))}</h3><p>${stressRiskEscape(text("These read-only researched values keep their source dates. The editable fields below contain local overrides only."))}</p><dl>${rows.map(([key,value])=>`<div><dt>${stressRiskEscape(text(labels[key]))}</dt><dd>${stressRiskEscape(show(key,value))}</dd></div>`).join("")}</dl>${links.length ? `<ul>${links.join("")}</ul>` : ""}` : "");
    }
    refreshControls();
  }
  async function reload() {
    if (!session.target) return;
    const generation = ++session.generation;
    const target = { ...session.target };
    const user = actor();
    session.pending = true; setStatus(text("Loading saved risk inputs")); refreshControls();
    try {
      const query = new URLSearchParams({ symbol: target.symbol || "", stock_market: target.stock_market || "", currency: target.currency || "" });
      if (target.security_key) query.set("security_key", target.security_key);
      const response = await api(`/api/securities/risk-inputs?${query}`);
      if (generation !== session.generation || user !== actor()) return;
      session.response = response;
      session.target = { ...target, security_key: response.security_key || target.security_key };
      fill(response); setStatus("");
    } catch (_) {
      if (generation !== session.generation || user !== actor()) return;
      setStatus(text("Could not load risk inputs. The current draft is retained; use Reload saved inputs to retry."));
    } finally {
      if (generation === session.generation) { session.pending = false; refreshControls(); }
    }
  }
  function parameters() {
    const p = { instrument_kind: value("InstrumentKind") };
    const local = session.response?.local_parameters ?? session.response?.parameters ?? {};
    const supplied = (name, key) => session.touched.has(name) || Object.hasOwn(local, key);
    const fail = (message, name) => { input(name)?.focus(); throw Error(text(message)); };
    if (!p.instrument_kind) fail("Choose the instrument type.", "InstrumentKind");
    const optionalNumber = (name, key, scale = 1) => {
      if (!value(name)) return;
      const number = Number(value(name));
      if (!Number.isFinite(number)) fail("Enter a finite number.", name);
      p[key] = number * scale;
    };
    const isBond = ["corporate_bond", "sovereign_bond"].includes(p.instrument_kind);
    if (isBond) {
      if (supplied("PlainBond", "plain_nominal_noncallable")) p.plain_nominal_noncallable = input("PlainBond")?.checked === true;
      if (value("PricingModel")) p.pricing_model = value("PricingModel");
      if (p.pricing_model === "zero_coupon_continuous" && supplied("ZeroConfirmed", "zero_coupon_confirmed")) p.zero_coupon_confirmed = input("ZeroConfirmed")?.checked === true;
      if (p.pricing_model === "zero_coupon_continuous" && value("Maturity")) {
        p.maturity_date = date(value("Maturity"));
        if (!p.maturity_date) fail("Enter a valid date as dd/mm/yyyy.", "Maturity");
      }
      if (p.pricing_model === "cashflows_continuous" && value("Cashflows")) {
        p.cashflows = value("Cashflows").split(/\n+/).filter(line => line.trim()).map(line => {
          const parts = line.split(",");
          const paymentDate = date(parts[0]?.trim() || "");
          const amount = parts[1]?.trim() ? Number(parts[1].trim()) : NaN;
          if (parts.length !== 2 || !paymentDate || !Number.isFinite(amount) || amount <= 0) fail("Enter one cash flow per line: dd/mm/yyyy, positive amount.", "Cashflows");
          return { date: paymentDate, amount };
        });
      }
      if (p.pricing_model === "cashflows_continuous") optionalNumber("Yield", "continuous_yield", .01);
      optionalNumber("Spread", "current_spread_bps");
      if (p.instrument_kind === "corporate_bond") optionalNumber("CountrySensitivity", "country_sensitivity");
      if (p.instrument_kind === "sovereign_bond" && value("SovereignBasis")) p.sovereign_currency_basis = value("SovereignBasis");
    }
    if (value("CountryCode")) p.country_code = value("CountryCode").toUpperCase();
    if (value("CountryCurrency")) p.country_currency = value("CountryCurrency").toUpperCase();
    if (value("CountryBasis")) p.country_basis = value("CountryBasis");
    if (supplied("Assumptions", "assumptions_enabled")) p.assumptions_enabled = input("Assumptions")?.checked === true;
    if (p.current_spread_bps < 0) fail("Credit spread must be zero or positive.", "Spread");
    if (p.country_sensitivity < 0 || p.country_sensitivity > 1) fail("Country sensitivity must be between 0 and 1.", "CountrySensitivity");
    if (p.country_code && !/^[A-Z]{2}$/.test(p.country_code)) fail("Use a two-letter country ISO code.", "CountryCode");
    if (p.country_currency && !/^[A-Z]{3}$/.test(p.country_currency)) fail("Use a three-letter currency code.", "CountryCurrency");
    p.as_of = date(value("AsOf"));
    if (!p.as_of) fail("Enter the information date as dd/mm/yyyy.", "AsOf");
    p.source_url = value("Source"); p.notes = value("Notes");
    if (!p.source_url && !p.notes) fail("Add a source URL or a note describing these assumptions.", "Source");
    return p;
  }
  async function mutate(remove = false) {
    if (!writable() || session.pending || !session.response || session.actor !== actor()) return;
    let p;
    try { if (!remove) p = parameters(); } catch (error) { setStatus(error.message); return; }
    const response = session.response;
    const generation = session.generation;
    const user = actor();
    session.pending = true; setStatus(text(remove ? "Clearing local risk inputs" : "Saving risk inputs")); refreshControls();
    try {
      const body = { security_key: response.security_key, expected_identity: response.identity_token, expected_revision: response.revision };
      if (!remove) body.parameters = p;
      const saved = await api("/api/securities/risk-inputs", { method: remove ? "DELETE" : "PUT", body: JSON.stringify(body) });
      if (generation !== session.generation || user !== actor()) return;
      session.response = saved; fill(saved);
      setStatus(text(remove ? "Local risk inputs cleared." : "Risk inputs saved. Scores reload from the updated evidence."));
      document.dispatchEvent(new CustomEvent("stress-risk-inputs-changed", { detail: { security_key: saved.security_key || response.security_key } }));
    } catch (error) {
      if (generation !== session.generation || user !== actor()) return;
      setStatus(text(error?.status === 409
        ? "These risk inputs changed elsewhere. Your draft is retained; reload saved inputs before saving again."
        : "Could not save risk inputs. Your draft is retained; correct the inputs or retry."));
    } finally {
      if (generation === session.generation) { session.pending = false; refreshControls(); }
    }
  }
  window.openStressRiskInputs = async (target, returnFocus = document.activeElement) => {
    const next = typeof target === "string" ? { security_key: target } : { ...target };
    if (!next.security_key && !next.symbol) return;
    // Security keys encode listing identity; explicit fields supplied by callers win.
    const parts = String(next.security_key || "").split("|");
    if (!next.symbol) next.symbol = parts[0] || "";
    if (!next.stock_market) next.stock_market = parts[1] || "";
    if (!next.currency) next.currency = parts[2] || "";
    session.target = next; session.response = null; session.actor = actor(); session.generation++;
    element("stressRiskInputsSecurity").textContent = next.symbol || next.security_key;
    fill({ parameters: {} });
    openModal("stressRiskInputsModal", returnFocus);
    await reload();
    if (!element("stressRiskInputsModal").hidden) element("stressRiskInputsTitle")?.focus({ preventScroll: true });
  };
  document.addEventListener("click", event => {
    const exposure = event.target.closest?.("[data-stress-risk-exposure]");
    if (exposure && typeof openSecurityExposure === "function") {
      event.preventDefault();
      openSecurityExposure(exposure.dataset.stressRiskExposure, exposure.dataset.stressRiskMarket || "", exposure);
    }
    const entry = event.target.closest?.("[data-risk-inputs-security-key]");
    if (entry) {
      event.preventDefault();
      window.openStressRiskInputs({ security_key: entry.dataset.riskInputsSecurityKey, symbol: entry.dataset.riskInputsSymbol,
        stock_market: entry.dataset.riskInputsMarket, currency: entry.dataset.riskInputsCurrency }, entry);
    }
    if (event.target.closest?.("#saveStressRiskInputs")) mutate(false);
    if (event.target.closest?.("#clearStressRiskInputs")) mutate(true);
    if (event.target.closest?.("#reloadStressRiskInputs")) reload();
  });
  document.addEventListener("change", event => {
    const name = String(event.target.id || "").replace(/^stressRisk/, "");
    if (fields.includes(name) && event.target.closest?.("#stressRiskInputsForm")) session.touched.add(name);
    if (["stressRiskInstrumentKind", "stressRiskPricingModel"].includes(event.target.id)) refreshControls();
  });
  document.addEventListener("input", event => {
    const name = String(event.target.id || "").replace(/^stressRisk/, "");
    if (fields.includes(name) && event.target.closest?.("#stressRiskInputsForm")) session.touched.add(name);
  });
  document.addEventListener("submit", event => {
    if (event.target.id !== "stressRiskInputsForm") return;
    event.preventDefault();
    mutate(false);
  });
})();
