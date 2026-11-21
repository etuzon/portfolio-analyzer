/* Read-only analysis of saved prices. Pair and matrix views share the same evidence. */
const CORRELATION_PAGE_SIZE = 20;
let correlationView = { version: 0, status: "idle", data: null, accounts: [], selected: null, mode: "pairs", security: "", sort: "together", page: 0, scopeAccount: "" };

function resetCorrelation() {
  correlationView = { version: correlationView.version + 1, status: "idle", data: null, accounts: [], selected: null, mode: "pairs", security: "", sort: "together", page: 0, scopeAccount: "" };
  if ($("correlationAccount")) $("correlationAccount").innerHTML = `<option value="">${esc(t("All investment accounts"))}</option>`;
  $("correlationPrintFrame")?.remove();
  renderCorrelation();
}

function correlationLabel(asset) {
  return [asset.symbol, asset.name && asset.name !== asset.symbol ? asset.name : "", asset.stock_market, asset.currency ? currencyDisplayLabel(asset.currency) : ""].filter(Boolean).join(" · ");
}

function correlationShortLabel(asset, assets = correlationView.data?.assets || []) {
  return assets.filter(row => row.symbol === asset.symbol).length > 1 ? `${asset.symbol} · ${asset.stock_market}` : asset.symbol;
}

function correlationReason(cell) {
  if (cell.status === "currency_conflict") return t("Currency labels conflict for this listing. Choose one account and recalculate.");
  return t(cell.status === "constant_returns" ? "Returns do not vary." : "Fewer than 30 matching return observations.");
}

function correlationKnown(cell) { return typeof cell?.value === "number" && Number.isFinite(cell.value); }
function correlationValue(cell) { const value = Math.abs(cell?.value) < 0.005 ? 0 : cell?.value; return correlationKnown(cell) ? `${value > 0 ? "+" : ""}${fmt(value, 2)}` : t("Unavailable"); }
function correlationDates(row) { return row.from && row.to ? `${formatDate(row.from)} – ${formatDate(row.to)}` : t("No matching dates"); }
function correlationPriceSource(asset) {
  return t(({ cached: "Saved cache", local: "Local prices", merged: "Saved cache + local prices" })[asset.source] || (asset.price_count ? "Saved prices" : "No saved history"));
}

function correlationPairs(data = correlationView.data, security = "", sort = "together") {
  const pairs = [];
  for (let i = 0; i < data.assets.length; i++) {
    for (let j = i + 1; j < data.assets.length; j++) {
      if (security !== "" && i !== Number(security) && j !== Number(security)) continue;
      pairs.push({ i, j, cell: data.matrix[i][j] });
    }
  }
  return pairs.sort((left, right) => {
    const a = correlationKnown(left.cell), b = correlationKnown(right.cell);
    if (a !== b) return a ? -1 : 1;
    if (!a) return left.i - right.i || left.j - right.j;
    const difference = sort === "opposite" ? left.cell.value - right.cell.value : sort === "zero" ? Math.abs(left.cell.value) - Math.abs(right.cell.value) : right.cell.value - left.cell.value;
    return difference || left.i - right.i || left.j - right.j;
  });
}

function correlationLegend() {
  return `<div class="correlation-legend" aria-label="${esc(t("Correlation scale"))}"><span><b dir="ltr">−1</b> ${esc(t("Opposite movement"))}</span><span><b dir="ltr">0</b> ${esc(t("Little linear relationship"))}</span><span><b dir="ltr">+1</b> ${esc(t("Movement together"))}</span></div>`;
}

function correlationCoefficient(cell, bars = true) {
  if (!correlationKnown(cell)) return `<strong class="correlation-unavailable">${esc(t("Unavailable"))}</strong><small class="correlation-reason">${esc(correlationReason(cell))}</small>`;
  const value = Math.max(-1, Math.min(1, cell.value));
  const left = value < 0 ? 50 + value * 50 : 50;
  return `<strong class="correlation-number" dir="ltr">${esc(correlationValue(cell))}</strong>${bars ? `<span class="correlation-bar" dir="ltr" aria-hidden="true"><i style="left:${left}%;width:${Math.abs(value) * 50}%;background:${value < 0 ? "var(--ux-orange)" : "var(--ux-blue)"}"></i></span>` : ""}`;
}

function correlationPairTable(pairs, print = false) {
  const assets = correlationView.data.assets;
  return `<table class="correlation-pairs"><caption class="sr-only">${esc(t("Unique security pairs, excluding self-comparisons"))}</caption><thead><tr><th scope="col">${esc(t("Security pair"))}</th><th scope="col">${esc(t("Correlation"))} <span dir="ltr">r</span></th><th scope="col">${esc(t("Matching returns"))}</th><th scope="col">${esc(t("Actual pair dates"))}</th></tr></thead><tbody>${pairs.map(({ i, j, cell }) => {
    const identity = [i, j].map(index => print ? `<bdi>${esc(correlationShortLabel(assets[index]))}</bdi>` : `<span class="correlation-pair-security"><bdi title="${esc(correlationLabel(assets[index]))}">${esc(correlationShortLabel(assets[index]))}</bdi>${assets[index].name && assets[index].name !== assets[index].symbol ? `<small><bdi>${esc(assets[index].name)}</bdi></small>` : ""}</span>`).join('<span class="correlation-pair-separator" aria-hidden="true"> / </span>');
    return `<tr${!print && correlationView.selected?.[0] === i && correlationView.selected?.[1] === j ? ' class="is-selected"' : ""}><th scope="row">${print ? identity : `<button class="correlation-pair-button" type="button" data-correlation-pair="${i},${j}" aria-label="${esc(`${t("Pair details")}: ${correlationLabel(assets[i])} / ${correlationLabel(assets[j])}`)}">${identity}<span aria-hidden="true">↗</span></button>`}</th><td data-label="${esc(t("Correlation"))}">${correlationCoefficient(cell, !print)}</td><td data-label="${esc(t("Matching returns"))}" class="correlation-observations"><bdi>${cell.observations}</bdi></td><td data-label="${esc(t("Actual pair dates"))}" class="correlation-dates"><bdi>${esc(correlationDates(cell))}</bdi></td></tr>`;
  }).join("")}</tbody></table>`;
}

function correlationHistoryTable(print = false) {
  return `<table class="correlation-history"><caption class="sr-only">${esc(t("Price history coverage"))}</caption><thead><tr><th scope="col">${esc(t("Security"))}</th><th scope="col">${esc(t("Saved prices"))}</th><th scope="col">${esc(t("Price dates"))}</th><th scope="col">${esc(t("Price source"))}</th><th scope="col">${esc(t("Price basis"))}</th></tr></thead><tbody>${correlationView.data.assets.map(asset => `<tr><th scope="row"><bdi>${esc(print ? correlationLabel(asset) : correlationShortLabel(asset))}</bdi>${!print ? `<small><bdi>${esc([asset.name && asset.name !== asset.symbol ? asset.name : "", asset.stock_market, asset.currency ? currencyDisplayLabel(asset.currency) : ""].filter(Boolean).join(" · "))}</bdi></small>` : ""}${asset.currency_conflict ? `<small class="correlation-reason">${esc(t("Currency labels conflict for this listing. Choose one account and recalculate."))}</small>` : ""}</th><td data-label="${esc(t("Saved prices"))}"><bdi>${asset.price_count}</bdi></td><td data-label="${esc(t("Price dates"))}"><bdi>${esc(asset.from ? correlationDates(asset) : t("No saved history"))}</bdi></td><td data-label="${esc(t("Price source"))}">${esc(correlationPriceSource(asset))}</td><td data-label="${esc(t("Price basis"))}">${esc(asset.price_count ? t(asset.basis === "adjusted_close" ? "Provider adjusted close" : "Unadjusted close") : t("Unavailable"))}</td></tr>`).join("")}</tbody></table>`;
}

function correlationMatrix() {
  const data = correlationView.data;
  return `<p class="section-note">${esc(t("Select a value for full security names, matching dates and data limits. Scroll horizontally to compare more securities."))}</p><div class="correlation-scroll" tabindex="0" role="region" aria-label="${esc(t("Correlation Matrix"))}"><table class="correlation-table"><caption class="sr-only">${esc(t("Pearson correlation of matching percentage returns"))}</caption><thead><tr><th scope="col">${esc(t("Security"))}</th>${data.assets.map(asset => `<th scope="col"><bdi title="${esc(correlationLabel(asset))}">${esc(correlationShortLabel(asset))}</bdi></th>`).join("")}</tr></thead><tbody>${data.matrix.map((row, i) => `<tr><th scope="row"><bdi title="${esc(correlationLabel(data.assets[i]))}">${esc(correlationShortLabel(data.assets[i]))}</bdi></th>${row.map((cell, j) => {
    const known = correlationKnown(cell), description = `${correlationLabel(data.assets[i])} / ${correlationLabel(data.assets[j])}: ${correlationValue(cell)}; ${cell.observations} ${t("matching returns")}${known ? "" : `; ${correlationReason(cell)}`}`;
    const color = known ? `background:hsla(${cell.value < 0 ? 35 : 210},75%,42%,${0.06 + Math.abs(cell.value) * 0.35})` : "";
    return `<td><button type="button" class="correlation-cell${i === j ? " correlation-diagonal" : ""}" tabindex="${i === 0 && j === 0 ? "0" : "-1"}" style="${color}" data-correlation-pair="${i},${j}" aria-label="${esc(description)}" title="${esc(description)}"><b dir="ltr">${known ? esc(correlationValue(cell)) : "—"}</b></button></td>`;
  }).join("")}</tr>`).join("")}</tbody></table></div><p class="section-note">${esc(t("A dash means unavailable, not zero. Self-comparisons appear only in the matrix."))}</p>`;
}

function renderCorrelation() {
  const target = $("correlationResults");
  if (!target) return;
  const view = correlationView, account = $("correlationAccount"), chosen = account.value;
  account.innerHTML = `<option value="">${esc(t("All investment accounts"))}</option>` + view.accounts.filter(row => row.type === "Investment").map(row => `<option value="${esc(row.id)}">${esc(accountLabel(row))}</option>`).join("");
  account.value = chosen;
  target.setAttribute("aria-busy", String(view.status === "loading"));
  $("correlationRecalculate").disabled = view.status === "loading";
  if ($("correlationPrint")) $("correlationPrint").disabled = view.status !== "ready" || !view.data?.pair_count;
  $("correlationStatus").textContent = t(view.status === "loading" ? "Calculating saved-price correlations…" : view.status === "error" ? "Could not calculate correlations. Use Recalculate to retry." : "");
  if (!view.data) { target.innerHTML = ""; renderCorrelationPair(); return; }
  const data = view.data;
  if (data.status === "too_many_assets") { target.innerHTML = `<p class="correlation-empty">${esc(t("More than 60 securities. Choose one account to narrow the matrix."))}</p>`; renderCorrelationPair(); return; }
  if (data.assets.length < 2) { target.innerHTML = `<p class="correlation-empty">${esc(t("At least two held securities are needed. Choose another account or add holdings in Positions."))}</p>`; renderCorrelationPair(); return; }
  const pairs = correlationPairs(data, view.security, view.sort), pages = Math.max(1, Math.ceil(pairs.length / CORRELATION_PAGE_SIZE));
  view.page = Math.min(view.page, pages - 1);
  const first = view.page * CORRELATION_PAGE_SIZE;
  const modes = [["pairs", "Security pairs"], ["matrix", "Matrix"], ["history", "Price history coverage"]];
  target.innerHTML = `<div class="correlation-summary"><div><strong>${data.asset_count}</strong><span>${esc(t("unique securities"))}</span></div><div><strong><bdi>${data.usable_pairs} / ${data.pair_count}</bdi></strong><span>${esc(t("pairs available"))}</span></div><div><span>${esc(t("Requested period"))}</span><strong class="correlation-date-summary"><bdi>${esc(formatDate(data.from))} – ${esc(formatDate(data.to))}</bdi></strong></div></div>${correlationLegend()}<div class="correlation-view-switch" role="group" aria-label="${esc(t("Analysis view"))}">${modes.map(([mode, label]) => `<button type="button" data-correlation-mode="${mode}" aria-pressed="${view.mode === mode}" aria-controls="correlationViewContent">${esc(t(label))}</button>`).join("")}</div><div id="correlationViewContent">${view.mode === "history" ? `<p class="section-note">${esc(t("Counts show saved price observations, not trading days. Pair dates and matching returns can differ."))}</p>${correlationHistoryTable()}` : view.mode === "matrix" ? correlationMatrix() : `<div class="correlation-refine"><label class="field"><span>${esc(t("Compare security"))}</span><select id="correlationSecurity"><option value="">${esc(t("All security pairs"))}</option>${data.assets.map((asset, index) => `<option value="${index}"${view.security === String(index) ? " selected" : ""}>${esc(correlationShortLabel(asset))}${asset.name && asset.name !== asset.symbol ? ` · ${esc(asset.name)}` : ""}</option>`).join("")}</select></label><label class="field"><span>${esc(t("Sort by coefficient"))}</span><select id="correlationSort">${[["together", "Movement together"], ["opposite", "Opposite movement"], ["zero", "Closest to zero"]].map(([value, label]) => `<option value="${value}"${view.sort === value ? " selected" : ""}>${esc(t(label))}</option>`).join("")}</select></label></div><p class="section-note correlation-pair-guide">${esc(t("Select a pair for full names and data limits. Unavailable pairs stay visible with their reasons."))}</p>${correlationPairTable(pairs.slice(first, first + CORRELATION_PAGE_SIZE))}<nav class="correlation-pagination" aria-label="${esc(t("Pair pages"))}"><span><bdi>${first + 1}–${Math.min(first + CORRELATION_PAGE_SIZE, pairs.length)} / ${pairs.length}</bdi> ${esc(t("pairs"))}</span><div><button type="button" data-correlation-page-action="previous" data-correlation-page="${view.page - 1}"${view.page === 0 ? " disabled" : ""}>${esc(t("Previous"))}</button><span id="correlationPageStatus" tabindex="-1">${esc(t("Page"))} <bdi>${view.page + 1} / ${pages}</bdi></span><button type="button" data-correlation-page-action="next" data-correlation-page="${view.page + 1}"${view.page + 1 === pages ? " disabled" : ""}>${esc(t("Next"))}</button></div></nav>`}</div>`;
  renderCorrelationPair();
}

function renderCorrelationPair() {
  const view = correlationView, node = $("correlationPairDetails"), selected = view.selected;
  if (!node) return;
  if (!selected || !view.data?.matrix?.[selected[0]]?.[selected[1]]) { node.innerHTML = ""; node.textContent = ""; return; }
  const [i, j] = selected, cell = view.data.matrix[i][j];
  node.innerHTML = `<div class="correlation-detail-head"><h3>${esc(t("Pair details"))}</h3><button type="button" class="icon-button" data-correlation-dismiss aria-label="${esc(t("Close pair details"))}">×</button></div><p class="correlation-detail-identities"><bdi>${esc(correlationLabel(view.data.assets[i]))}</bdi><span aria-hidden="true"> / </span><bdi>${esc(correlationLabel(view.data.assets[j]))}</bdi></p><dl><div><dt>${esc(t("Correlation"))} <span dir="ltr">r</span></dt><dd>${correlationCoefficient(cell, false)}</dd></div><div><dt>${esc(t("Matching returns"))}</dt><dd><bdi>${cell.observations}</bdi></dd></div><div><dt>${esc(t("Actual pair dates"))}</dt><dd><bdi>${esc(correlationDates(cell))}</bdi></dd></div></dl>${i === j ? `<p class="section-note">${esc(t("This compares a security with itself; it is excluded from the pair list and pair counts."))}</p>` : ""}`;
}

function correlationMethodText() {
  return ["Compare how assets moved together using Pearson correlation of percentage returns. +1 means movement together, 0 means little linear relationship, and −1 means opposite movement.", "Uses saved prices only, in each asset's native currency, without FX conversion. Identical listings across accounts appear once. Cash and pension fund balances are excluded. Dashboard filters do not apply.", "At least 30 matching return observations are required. Both dates of each return must match; gaps longer than 7 days are excluded. Missing prices are never filled. Unchanged returns are unavailable.", "Provider adjusted closes are preferred. Local price overrides use unadjusted closes for the entire series; splits and dividends may affect results. This is asset co-movement, without position weights or short direction. Historical correlations can change and do not predict returns or guarantee diversification.", "Correlation describes a historical linear relationship, not causation or a guarantee of future behavior."];
}

function buildCorrelationPrintReport() {
  const data = correlationView.data;
  if (!data?.pair_count) return "";
  const language = state.language === "he" ? "he" : "en", direction = language === "he" ? "rtl" : "ltr";
  const account = correlationView.accounts.find(row => row.id === correlationView.scopeAccount);
  const scope = account ? accountLabel(account) : t("All investment accounts");
  const period = t(({ "3m": "3 months", "1y": "1 year", "3y": "3 years" })[data.period || $("correlationPeriod").value] || "Requested period");
  return `<!doctype html><html lang="${language}" dir="${direction}"><head><meta charset="utf-8"><title>${esc(t("Security correlations"))}</title><style>
  @page{size:A4 landscape;margin:14mm 12mm}*{box-sizing:border-box}html{color-scheme:light}body{margin:0;background:#fff;color:#18202b;font:10pt Arial,"Noto Sans Hebrew",sans-serif;line-height:1.4}h1{font-size:22pt;margin:0 0 5mm}h2{font-size:14pt;margin:7mm 0 3mm;break-after:avoid}p{margin:2mm 0}header{border-bottom:2px solid #26354b;padding-bottom:4mm}.report-scope{display:grid;grid-template-columns:1fr 1fr;gap:2mm 6mm}.report-scope strong{display:block}table{border-collapse:collapse;width:100%;table-layout:fixed;font-size:9pt}thead{display:table-header-group}tr{break-inside:avoid}th,td{border-bottom:1px solid #ccd2db;padding:1.6mm 1.5mm;text-align:start;vertical-align:top;overflow-wrap:anywhere}thead th{background:#edf1f6;color:#1f2b3e;font-size:8pt}tbody th{font-weight:400}.correlation-pairs th:first-child{width:38%}.correlation-pairs th:nth-child(2){width:24%}.correlation-pairs th:nth-child(3){width:13%}.correlation-pairs th:nth-child(4){width:25%}.correlation-number{font-size:11pt;white-space:nowrap}.correlation-reason,small{display:block;font-size:8pt;margin-top:1mm}.correlation-history th:first-child{width:30%}.correlation-history th:nth-child(2){width:11%}.correlation-history th:nth-child(3){width:23%}.correlation-history th:nth-child(4){width:16%}.correlation-history th:nth-child(5){width:20%}.correlation-legend{display:flex;justify-content:space-between;gap:3mm;border:1px solid #ccd2db;padding:2mm;margin:4mm 0;font-size:8pt}.correlation-pair-separator{padding:0 1mm}.method{font-size:8pt;color:#394456}.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}bdi{unicode-bidi:isolate}.history-section{break-before:page}button{font:inherit}a{color:inherit}
  </style></head><body><header><h1>${esc(t("Security correlations"))}</h1><div class="report-scope"><div>${esc(t("Investment account"))}<strong>${esc(scope)}</strong></div><div>${esc(t("Period"))}<strong>${esc(period)}</strong></div><div>${esc(t("Requested period"))}<strong><bdi>${esc(correlationDates(data))}</bdi></strong></div><div>${esc(t("Current holdings"))}<strong>${data.asset_count} ${esc(t("unique securities"))} · <bdi>${data.usable_pairs} / ${data.pair_count}</bdi> ${esc(t("pairs available"))}</strong></div></div></header><p>${esc(t("Full report: all unique pairs and price history coverage for every security in the selected account and period. View, security and page selections do not limit this report. Compact pair labels identify each listing; full names, markets and currencies appear in Price history coverage."))}</p>${correlationLegend()}<div class="method">${correlationMethodText().map(text => `<p>${esc(t(text))}</p>`).join("")}</div><h2>${esc(t("Security pairs"))}</h2><p>${esc(t("Sorted by coefficient, highest first. Unavailable pairs follow with their exact reasons."))}</p>${correlationPairTable(correlationPairs(data), true)}<section class="history-section"><h2>${esc(t("Price history coverage"))}</h2><p>${esc(t("Counts show saved price observations, not trading days. Pair dates and matching returns can differ."))}</p>${correlationHistoryTable(true)}</section></body></html>`;
}

function printCorrelation() {
  const report = buildCorrelationPrintReport();
  if (!report) return;
  $("correlationPrintFrame")?.remove();
  const frame = document.createElement("iframe");
  frame.id = "correlationPrintFrame";
  frame.className = "correlation-print-frame";
  frame.title = t("Security correlations");
  frame.setAttribute("aria-hidden", "true");
  frame.onload = () => {
    try {
      frame.contentWindow.addEventListener("afterprint", () => frame.remove(), { once: true });
      frame.contentWindow.focus();
      frame.contentWindow.print();
    } catch (_) { $("correlationStatus").textContent = t("Could not open printing. Please try Print full report again."); }
  };
  frame.srcdoc = report;
  document.body.appendChild(frame);
}

async function loadCorrelation() {
  const version = ++correlationView.version;
  correlationView.status = "loading";
  correlationView.data = null;
  correlationView.selected = null;
  correlationView.security = "";
  correlationView.page = 0;
  const params = new URLSearchParams({ period: $("correlationPeriod").value, account_id: $("correlationAccount").value });
  renderCorrelation();
  try {
    const data = await api(`/api/portfolio/correlation?${params}`);
    if (version !== correlationView.version) return;
    correlationView.data = data;
    correlationView.accounts = (data.accounts || []).filter(row => row.type === "Investment");
    correlationView.scopeAccount = params.get("account_id") || "";
    correlationView.status = "ready";
  } catch (error) {
    if (version !== correlationView.version) return;
    if (params.get("account_id") && (error?.code || error?.message) === "unknown_account") { $("correlationAccount").value = ""; correlationView.accounts = []; correlationView.data = null; return loadCorrelation(); }
    correlationView.status = "error";
  }
  if (version === correlationView.version) renderCorrelation();
}

function correlationRenderKeepingFocus(id, selector = "") {
  renderCorrelation();
  const control = id ? $(id) : document.querySelector(selector);
  control?.focus?.({ preventScroll: true });
}

document.addEventListener("change", event => {
  if (["correlationAccount", "correlationPeriod"].includes(event.target.id)) loadCorrelation();
  if (event.target.id === "correlationSecurity") { correlationView.security = event.target.value; correlationView.page = 0; correlationView.selected = null; correlationRenderKeepingFocus("correlationSecurity"); }
  if (event.target.id === "correlationSort") { correlationView.sort = event.target.value; correlationView.page = 0; correlationRenderKeepingFocus("correlationSort"); }
});
document.addEventListener("click", event => {
  if (event.target.closest("#correlationRecalculate")) loadCorrelation();
  if (event.target.closest("#correlationPrint")) printCorrelation();
  const mode = event.target.closest("[data-correlation-mode]");
  if (mode) { correlationView.mode = mode.dataset.correlationMode; correlationRenderKeepingFocus("", `[data-correlation-mode="${correlationView.mode}"]`); }
  const page = event.target.closest("[data-correlation-page]");
  if (page && !page.disabled) {
    correlationView.page = Number(page.dataset.correlationPage);
    const action = page.dataset.correlationPageAction;
    renderCorrelation();
    const returnTo = document.querySelector(`[data-correlation-page-action="${action}"]:not(:disabled)`) || $("correlationPageStatus");
    returnTo?.focus?.({ preventScroll: true });
    returnTo?.scrollIntoView?.({ block: "nearest" });
  }
  const pair = event.target.closest("[data-correlation-pair]");
  if (pair) { correlationView.selected = pair.dataset.correlationPair.split(",").map(Number); renderCorrelationPair(); $("correlationPairDetails")?.focus?.({ preventScroll: true }); $("correlationPairDetails")?.scrollIntoView?.({ block: "nearest" }); }
  if (event.target.closest("[data-correlation-dismiss]")) {
    const selected = correlationView.selected;
    correlationView.selected = null;
    renderCorrelationPair();
    const returnTo = document.querySelector(`[data-correlation-pair="${selected?.join(",")}"]`) || document.querySelector(`[data-correlation-mode="${correlationView.mode}"]`);
    returnTo?.focus?.({ preventScroll: true });
    returnTo?.scrollIntoView?.({ block: "nearest" });
  }
});

// One Tab stop enters the matrix; arrow keys navigate its dense data grid.
document.addEventListener("keydown", event => {
  const button = event.target.closest?.(".correlation-cell");
  if (!button || !["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home", "End"].includes(event.key)) return;
  const [row, column] = button.dataset.correlationPair.split(",").map(Number);
  const count = correlationView.data.assets.length, rtl = document.documentElement.dir === "rtl";
  let nextRow = row, nextColumn = column;
  if (event.key === "ArrowUp") nextRow--;
  if (event.key === "ArrowDown") nextRow++;
  if (event.key === "ArrowLeft") nextColumn += rtl ? 1 : -1;
  if (event.key === "ArrowRight") nextColumn += rtl ? -1 : 1;
  if (event.key === "Home") { nextColumn = 0; if (event.ctrlKey) nextRow = 0; }
  if (event.key === "End") { nextColumn = count - 1; if (event.ctrlKey) nextRow = count - 1; }
  nextRow = Math.max(0, Math.min(count - 1, nextRow));
  nextColumn = Math.max(0, Math.min(count - 1, nextColumn));
  const next = document.querySelector(`.correlation-cell[data-correlation-pair="${nextRow},${nextColumn}"]`);
  if (next) { event.preventDefault(); button.tabIndex = -1; next.tabIndex = 0; next.focus(); }
});
