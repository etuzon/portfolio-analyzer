/* A draft-only combined trading scenario. No ledger writes or broker orders. */
let tradeSimulatorRows = [];
let tradeSimulatorView = null;
let tradeSimulatorVersion = 0;
let tradeSimulatorNextId = 1;

function tradeSimulatorReason(reason) {
  return t({
    invalid_request: "Check the account, security, action and positive quantity.",
    invalid_trade: "Check the account, security, action and positive quantity.",
    invalid_quantity: "Enter a positive quantity.",
    invalid_price: "Enter a positive execution price or leave it empty for the saved quote.",
    invalid_fee: "Enter a fee of zero or more in the account currency.",
    account_missing: "Choose an existing investment account.",
    account_not_found: "Choose an existing investment account.",
    account_type: "Choose an investment account for simulated trades.",
    unknown_account: "Some holdings are not linked to an existing account. Check their account assignments.",
    unsupported_instrument: "This instrument needs dated, supported contract terms before it can be simulated.",
    unsupported_asset_class: "Simulation supports shares, including RSU shares, funds, bonds and options or futures with supported contract terms in investment accounts.",
    listing_unverified: "The security listing could not be verified. Check symbol and market.",
    ambiguous_listing: "This symbol has multiple listings. Enter its market.",
    price_unavailable: "Enter an execution price for this trade, or add a dated saved quote in Prices and retry.",
    price_missing: "A saved price and its date are required. Update Prices and retry.",
    price_stale: "Saved prices are older than 7 days. Update Prices for a current estimate.",
    fx_unavailable: "Required exchange rate unavailable. Update currencies and retry.",
    cash_unverified: "Cash cannot be verified from the account ledger. Check its currencies and transactions.",
    account_currency: "Account and security currencies must match. Currency conversion is not assumed.",
    insufficient_quantity: "Sell quantity exceeds the projected long holding in this account.",
    insufficient_holdings: "Sell quantity exceeds the projected long holding in this account.",
    sell_exceeds_holding: "Sell quantity exceeds the projected long holding in this account.",
    existing_long: "Sell the projected long holding before opening a short in this account.",
    negative_cash: "Negative cash reduces net equity. Borrowing terms remain separate.",
    future_transactions: "Future-dated trades make current holdings uncertain. Check transaction dates before simulating this account.",
    insufficient_cash: "Projected cash is negative. Broker borrowing and buying power are unverified.",
    valuation_unavailable: "Some holdings cannot be valued. Check their saved prices, currencies, asset classes and quantities.",
    holding_currency_missing: "The holding currency is missing. Set it in Securities before calculating risk.",
    holding_class_missing: "The holding asset class is missing. Set it in Securities before calculating risk.",
    collateral_unverified: "Buying power is unknown because shorts or derivatives may require collateral.",
  }[reason] || "Some inputs cannot be verified. Check this trade, account ledger and saved prices, then retry.");
}

function tradeSimulatorAccountOptions(selected = "") {
  const accounts = (state.localAccounts || []).filter((account) => String(account.type).toUpperCase() === "INVESTMENT");
  return `<option value="">${esc(t("Choose account"))}</option>` + accounts.map((account) =>
    `<option value="${esc(account.id)}"${String(account.id) === String(selected) ? " selected" : ""}>${esc(tradePlannerAccountName(account))} · ${esc(currencyDisplayLabel(account.currency))}</option>`).join("");
}

function tradeSimulatorActions(selected) {
  return ["BUY", "SELL", "SHORT"].map((action) => `<option value="${action}"${selected === action ? " selected" : ""}>${esc(t({ BUY: "Buy", SELL: "Sell", SHORT: "Short" }[action]))}</option>`).join("");
}

function invalidateTradeSimulator() {
  tradeSimulatorVersion += 1;
  if (tradeSimulatorView) tradeSimulatorView = { status: "stale" };
  renderTradeSimulatorResult();
}

function resetTradeSimulator() {
  tradeSimulatorRows = [];
  tradeSimulatorView = null;
  tradeSimulatorVersion += 1;
  $("tradeSimulatorForm")?.reset();
  renderTradeSimulator();
}

function tradeSimulatorRowHtml(row, index) {
  const field = (name, label, content) => `<label class="management-field"><span>${esc(t(label))}</span>${content}</label>`;
  const input = (name, value, min, placeholder = "") => `<input data-simulation-field="${name}" type="number" min="${min}" step="any" inputmode="decimal" value="${esc(value)}"${placeholder ? ` placeholder="${esc(t(placeholder))}"` : ""} ${["quantity", "fee"].includes(name) ? "required" : ""} />`;
  return `<article class="trade-simulator-row" data-simulation-row="${esc(row.id)}" aria-label="${esc(t("Simulated trade"))} ${index + 1}">
    <div class="trade-simulator-row-heading"><b><bdi dir="ltr">${esc(row.symbol)}${row.market ? ` · ${esc(row.market)}` : ""}</bdi></b><div class="trade-simulator-row-actions">
      <button type="button" class="secondary compact-button" data-simulation-duplicate="${esc(row.id)}"${tradeSimulatorRows.length >= 100 ? " disabled" : ""}>${esc(t("Duplicate"))}</button>
      <button type="button" class="secondary compact-button" data-simulation-remove="${esc(row.id)}" aria-label="${esc(t("Remove simulated trade"))} ${index + 1}">${esc(t("Remove"))}</button></div></div>
    <div class="trade-simulator-row-fields">
      ${field("accountId", "Account", `<select data-simulation-field="accountId" required>${tradeSimulatorAccountOptions(row.accountId)}</select>`)}
      ${field("action", "Action", `<select data-simulation-field="action">${tradeSimulatorActions(row.action)}</select>`)}
      ${field("quantity", "Quantity", input("quantity", row.quantity, "0.00000001"))}
      ${field("priceInput", "Execution price (optional)", input("priceInput", row.priceInput, "0.00000001", "Saved quote"))}
      ${field("fee", "Fee in account currency", input("fee", row.fee, "0"))}
    </div><p class="trade-simulator-row-error" data-simulation-error="${esc(row.id)}" role="alert" hidden></p>
  </article>`;
}

function renderTradeSimulator() {
  if (!$("tradeSimulatorRows")) return;
  const accountSelect = $("tradeSimulatorAccount");
  const selected = accountSelect.value;
  accountSelect.innerHTML = tradeSimulatorAccountOptions(selected);
  const editor = document.activeElement?.closest?.("[data-simulation-row]");
  const editing = editor ? { id: editor.dataset.simulationRow, field: document.activeElement.dataset.simulationField } : null;
  $("tradeSimulatorRows").innerHTML = tradeSimulatorRows.length
    ? tradeSimulatorRows.map(tradeSimulatorRowHtml).join("")
    : `<p class="empty compact-empty">${esc(t("Add trades to compare account cash, value and risk together."))}</p>`;
  if (editing) [...$("tradeSimulatorRows").querySelectorAll("[data-simulation-row]")]
    .find((row) => row.dataset.simulationRow === editing.id)?.querySelector(`[data-simulation-field="${editing.field}"]`)?.focus({ preventScroll: true });
  $("tradeSimulatorCount").textContent = t("Trades in scenario: {count}").replace("{count}", tradeSimulatorRows.length);
  $("addTradeSimulatorRow").disabled = tradeSimulatorRows.length >= 100;
  $("tradeSimulatorAccountNotice").hidden = (state.localAccounts || []).some((account) => String(account.type).toUpperCase() === "INVESTMENT");
  renderTradeSimulatorResult();
}

function tradeSimulatorAssessmentHtml(assessment) {
  if (!assessment) return "";
  const amount = value => Number.isFinite(value) ? money(value, assessment.base_currency, 2) : t("Not available");
  const percent = value => Number.isFinite(value) ? `${fmt(value, 2)}%` : t("Not available");
  const severe = assessment.severe, history = assessment.historical;
  const complete = severe?.status === "ok";
  const securities = (assessment.securities || []).map(row => `<tr><td><bdi>${esc(row.symbol)}</bdi></td><td><bdi>${esc(amount(row.market_value))}</bdi></td><td><bdi>${esc(amount(row.notional))}</bdi></td><td>${esc(t(row.company?.status === "ok" ? "Reported company evidence" : "Incomplete company evidence"))}</td></tr>`).join("");
  return `<details class="trade-simulator-assessment"><summary>${esc(t("Frozen financial assessment"))}</summary><dl class="trade-simulator-facts"><div><dt>${esc(t("Severe scenario loss"))}</dt><dd><bdi>${esc(complete ? amount(severe.loss) : t("Not available"))}</bdi> · <bdi>${esc(complete ? percent(severe.loss_pct) : t("Incomplete exposure or pricing"))}</bdi></dd></div><div><dt>${esc(t("Historical expected shortfall"))}</dt><dd><bdi>${esc(history?.status === "ok" ? amount(history.expected_shortfall) : t("Not available"))}</bdi></dd></div><div><dt>${esc(t("Observed loss frequency"))}</dt><dd><bdi>${esc(history?.status === "ok" ? percent(history.event_frequency_pct) : t("Not available"))}</bdi></dd></div></dl><p class="section-note">${esc(t("Hypothetical severe losses are separate from company finances and historical loss frequency."))} ${esc(t("Historical frequency is not a future loss probability."))}</p>${history?.status === "ok" ? `<p class="section-note">${esc(t("History samples"))}: ${esc(history.sample_count)} · ${esc(t("Horizon (calendar days)"))}: ${esc(history.horizon_days)} · ${esc(t("Threshold (%)"))}: ${esc(history.threshold_pct)} · ${esc(t(history.loss_definition === "terminal" ? "Loss at period end" : "Drop at any time from starting value"))} · 95% ${esc(t("Confidence level"))}</p>` : ""}${securities ? `<div class="table-scroll"><table><thead><tr><th>${esc(t("Security"))}</th><th>${esc(t("Market value"))}</th><th>${esc(t("Economic exposure"))}</th><th>${esc(t("Company finances"))}</th></tr></thead><tbody>${securities}</tbody></table></div>` : ""}<p class="section-note"><bdi>${esc(assessment.model)}</bdi> · ${esc(assessment.as_of ? formatDate(assessment.as_of) : "")}</p></details>`;
}

function tradeSimulatorSnapshotHtml(snapshot, currency, accountNames = new Map()) {
  const missing = (field) => {
    const reason = snapshot?.unavailableReasons?.[field] || snapshot?.reason;
    const label = { valuation_unavailable: "Incomplete holding data", fx_unavailable: "Missing exchange rate",
      cash_unverified: "Ledger cash unavailable", future_transactions: "Future-dated transactions",
      collateral_unverified: "Broker collateral unknown", unknown_account: "Unassigned holding" }[reason] || "Not available";
    return `<span class="signal-missing" title="${esc(tradeSimulatorReason(reason))}">${esc(t(label))}</span>`;
  };
  const cash = (field) => Number.isFinite(snapshot?.[field]) ? `<bdi>${esc(money(snapshot[field], currency))}</bdi>` : missing(field);
  const fact = (label, value, className = "") => `<div${className ? ` class="${className}"` : ""}><dt>${esc(t(label))}</dt><dd>${value}</dd></div>`;
  const blockers = (snapshot?.blockedAccounts || []).map((entry) => `<li><bdi>${esc(accountNames.get(String(entry.accountId)) || t("Account"))}</bdi>: ${esc(tradeSimulatorReason(entry.reason))}${entry.cashDeficit > 0 ? ` · ${esc(t("Cash deficit"))}: <bdi>${esc(money(entry.cashDeficit, entry.currency))}</bdi>` : ""}</li>`).join("");
  const issues = (snapshot?.issues || []).map((entry) => `<li><bdi>${esc(entry.symbol)}</bdi>: ${esc(tradeSimulatorReason(entry.reason))}</li>`).join("");
  const buyingPowerReason = snapshot?.availableCash === null && snapshot?.unavailableReasons?.availableCash === "collateral_unverified"
    ? `<p class="signal-missing">${esc(tradeSimulatorReason("collateral_unverified"))}</p>` : "";
  const borrowingReason = snapshot?.risk && snapshot?.cashDeficit > 0 && snapshot?.reason !== "negative_cash"
    ? `<p class="signal-missing">${esc(tradeSimulatorReason("negative_cash"))}</p>` : "";
  return `<dl class="trade-simulator-facts">
    ${fact("Stress loss", snapshot?.risk ? riskBadge(snapshot.risk) + (typeof stressRiskSummaryHtml === "function" ? stressRiskSummaryHtml(snapshot.risk,{compact:true,frozen:true}) : "") + (typeof riskDataQualityHtml === "function" ? riskDataQualityHtml(snapshot.risk) : "") : missing("risk"), "trade-simulator-risk-fact")}
    ${fact("Recorded cash", cash("cash"))}
    ${fact("Net account value", cash("netValue"))}
    ${fact("Gross security exposure", cash("grossExposure"))}
    ${fact("Economic exposure", cash("economicExposure"))}
    ${fact("Short exposure", cash("shortExposure"))}
    ${fact("Available cash estimate", cash("availableCash"))}
    ${snapshot?.cashDeficit > 0 ? fact("Modeled borrowing", `<span class="signal-missing"><bdi>${esc(money(snapshot.cashDeficit, currency))}</bdi></span>`) : ""}
  </dl>${tradeSimulatorAssessmentHtml(snapshot?.risk?.assessment)}${blockers ? `<ul class="signal-missing">${blockers}</ul>` : snapshot?.reason ? `<p class="signal-missing">${esc(tradeSimulatorReason(snapshot.reason))}</p>` : ""}${issues ? `<ul class="signal-missing">${issues}</ul>` : ""}${buyingPowerReason}${borrowingReason}`;
}

function renderTradeSimulatorResult() {
  const panel = $("tradeSimulatorResults");
  if (!panel) return;
  const loading = tradeSimulatorView?.status === "loading";
  $("runTradeSimulator").disabled = loading || !tradeSimulatorRows.length;
  $("clearTradeSimulator").disabled = !tradeSimulatorRows.length;
  panel.setAttribute("aria-busy", String(loading));
  $("tradeSimulatorRows").querySelectorAll("[data-simulation-error]").forEach((node) => { node.hidden = true; node.textContent = ""; });
  if (!tradeSimulatorView) { panel.innerHTML = ""; return; }
  if (loading) { panel.innerHTML = `<p role="status">${esc(t("Calculating combined account cash and risk…"))}</p>`; return; }
  if (tradeSimulatorView.status === "stale") { panel.innerHTML = `<p role="status">${esc(t("Scenario changed. Simulate again to update the results."))}</p>`; return; }
  if (tradeSimulatorView.status === "error") { panel.innerHTML = `<p role="alert">${esc(t("Could not calculate the simulation. Your trades are kept. Try again."))}</p>`; return; }
  const result = tradeSimulatorView.result;
  const errors = result.errors || [];
  for (const error of errors) {
    const node = [...$("tradeSimulatorRows").querySelectorAll("[data-simulation-error]")].find((node) => node.dataset.simulationError === String(error.rowId));
    if (node) { node.hidden = false; node.textContent += `${node.textContent ? " " : ""}${tradeSimulatorReason(error.reason)}`; }
  }
  if (result.status !== "ok") { panel.innerHTML = `<p role="alert">${esc(t("Review the highlighted trades and simulate again."))}</p><ul>${errors.map((error) => `<li>${esc(tradeSimulatorReason(error.reason))}</li>`).join("")}</ul>`; return; }
  const comparison = (label, before, after, currency, total = false) => `<article class="trade-simulator-comparison${total ? " trade-simulator-total" : ""}"><h3>${esc(label)} <small>${esc(currencyDisplayLabel(currency))}</small></h3><div class="trade-simulator-before-after"><section class="trade-simulator-state trade-simulator-state-before" aria-label="${esc(t("Before simulation"))}"><header class="trade-simulator-state-heading"><h4>${esc(t("Before simulation"))}</h4></header>${tradeSimulatorSnapshotHtml(before, currency, accountNames)}</section><section class="trade-simulator-state trade-simulator-state-after" aria-label="${esc(t("After simulation"))}"><header class="trade-simulator-state-heading"><h4>${esc(t("After simulation"))}</h4></header>${tradeSimulatorSnapshotHtml(after, currency, accountNames)}</section></div></article>`;
  const warnings = (result.warnings || []).map((warning) => `<li>${warning.symbol ? `<bdi dir="ltr">${esc(warning.symbol)}</bdi>: ` : ""}${esc(tradeSimulatorReason(warning.reason))}${warning.date ? ` · <bdi>${esc(formatDate(warning.date))}</bdi>` : ""}</li>`).join("");
  const accountNames = new Map((result.accounts || []).map((entry) => [String(entry.account.id), tradePlannerAccountName(entry.account)]));
  panel.innerHTML = `<p role="status">${esc(t("Scenario calculated. Your recorded portfolio is unchanged."))}</p>
    <p class="section-note">${esc(t("This result is frozen at the captured snapshot. Later account and market updates do not change it. Press Simulate trades again to capture current data."))}</p>
    ${result.total ? comparison(t("Investment accounts total"), result.total.before, result.total.after, result.baseCurrency, true) : ""}
    ${(result.accounts || []).map((entry) => comparison(tradePlannerAccountName(entry.account), entry.before, entry.after, entry.account.currency)).join("")}
    <details class="trade-simulator-execution"><summary>${esc(t("Trade calculations"))}</summary><ol>${(result.trades || []).map((trade) => `<li><bdi dir="ltr">${esc(trade.symbol)}</bdi> · <bdi>${esc(accountNames.get(String(trade.accountId)) || t("Account"))}</bdi> · ${esc(t({ BUY: "Buy", SELL: "Sell", SHORT: "Short" }[trade.action]))} · <bdi>${esc(fmt(Number(trade.quantity), 8))}</bdi> · ${esc(t(trade.priceDate ? "Execution price" : "User-entered execution price"))}: <bdi>${esc(money(trade.price, trade.currency))}</bdi>${trade.priceDate ? ` · ${esc(t("Saved quote date"))}: <bdi>${esc(formatDate(trade.priceDate))}</bdi>` : ""} · ${esc(t("Cash change"))}: <bdi>${esc(money(trade.cashImpact, trade.currency))}</bdi></li>`).join("")}</ol></details>
    ${warnings ? `<ul class="signal-missing">${warnings}</ul>` : ""}
    ${result.refreshPending ? `<p class="signal-missing">${esc(t("Analytics are updating. Simulate again after the update for the latest saved data."))}</p>` : ""}
    <p class="trade-plan-note">${esc(t("Snapshot captured"))}: <bdi>${esc(formatDateTime(result.calculatedAt))}</bdi></p>`;
}

async function calculateTradeSimulation() {
  if (!tradeSimulatorRows.length || tradeSimulatorView?.status === "loading") return;
  const version = ++tradeSimulatorVersion;
  const trades = tradeSimulatorRows.map((row) => ({ ...row }));
  tradeSimulatorView = { status: "loading" };
  renderTradeSimulatorResult();
  try {
    const context = await api("/api/trade-simulator/context", { method: "POST", body: JSON.stringify({ securities: trades.map((row) => ({ symbol: row.symbol, stock_market: row.market })) }) });
    if (version !== tradeSimulatorVersion) return;
    if (typeof financialRiskSelection === "function") context.financial_selection = {...financialRiskSelection()};
    const result = window.PortfolioTradeSimulator.simulate(context, trades, { risk: riskScoreForItems, horizon: accountHorizonYears, derivative: derivativeHolding });
    tradeSimulatorView = { status: "ready", result };
  } catch {
    if (version !== tradeSimulatorVersion) return;
    tradeSimulatorView = { status: "error" };
  }
  renderTradeSimulatorResult();
}

document.addEventListener("submit", (event) => {
  if (event.target.id !== "tradeSimulatorForm") return;
  event.preventDefault();
  if (!event.target.reportValidity()) return;
  if (tradeSimulatorRows.length >= 100) return;
  tradeSimulatorRows.push({ id: String(tradeSimulatorNextId++), accountId: $("tradeSimulatorAccount").value,
    symbol: $("tradeSimulatorSymbol").value.trim().toUpperCase(), market: $("tradeSimulatorMarket").value.trim().toUpperCase(),
    action: $("tradeSimulatorAction").value, quantity: $("tradeSimulatorQuantity").value,
    priceInput: $("tradeSimulatorPrice").value, fee: $("tradeSimulatorFee").value });
  invalidateTradeSimulator();
  renderTradeSimulator();
  $("tradeSimulatorSymbol").focus();
});
document.addEventListener("input", (event) => {
  const rowNode = event.target.closest?.("[data-simulation-row]");
  if (!rowNode || !event.target.dataset.simulationField) return;
  const row = tradeSimulatorRows.find((row) => row.id === rowNode.dataset.simulationRow);
  if (!row) return;
  row[event.target.dataset.simulationField] = event.target.value;
  invalidateTradeSimulator();
});
document.addEventListener("change", (event) => {
  const rowNode = event.target.closest?.("[data-simulation-row]");
  if (!rowNode || !event.target.dataset.simulationField) return;
  const row = tradeSimulatorRows.find((row) => row.id === rowNode.dataset.simulationRow);
  if (!row) return;
  row[event.target.dataset.simulationField] = event.target.value;
  invalidateTradeSimulator();
});
document.addEventListener("click", (event) => {
  if (event.target.closest?.("#runTradeSimulator")) calculateTradeSimulation();
  if (event.target.closest?.("#clearTradeSimulator")) { resetTradeSimulator(); $("tradeSimulatorSymbol")?.focus(); }
  const remove = event.target.closest?.("[data-simulation-remove]");
  const duplicate = event.target.closest?.("[data-simulation-duplicate]");
  if (!remove && !duplicate) return;
  if (remove) tradeSimulatorRows = tradeSimulatorRows.filter((row) => row.id !== remove.dataset.simulationRemove);
  let duplicatedId = null;
  if (duplicate && tradeSimulatorRows.length < 100) { const row = tradeSimulatorRows.find((row) => row.id === duplicate.dataset.simulationDuplicate); if (row) { duplicatedId = String(tradeSimulatorNextId++); tradeSimulatorRows.push({ ...row, id: duplicatedId }); } }
  invalidateTradeSimulator();
  renderTradeSimulator();
  if (duplicatedId) [...$("tradeSimulatorRows").querySelectorAll("[data-simulation-row]")].find((row) => row.dataset.simulationRow === duplicatedId)?.querySelector('[data-simulation-field="accountId"]')?.focus();
  else $("runTradeSimulator")?.focus();
});
