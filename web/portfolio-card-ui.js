"use strict";

const portfolioCardPeriods = {
  last_30_days: "Last 30 days", month: "This month", last_month: "Previous month", last_365_days: "Last 365 days",
  ytd: "Year to date", last_year: "Last calendar year",
};
const portfolioCardDateChoices = {
  specific_month: "Specific month", specific_year: "Specific year", multi_year: "Multiple years", custom: "Custom dates",
};

function initialPortfolioCardState() {
  const period = "last_30_days";
  return { period, choice: period, appliedRange: null, inputs: {}, rangeError: null,
    draftChanged: false, scope: "", key: "", request: null, data: null, table: null, error: false, backfilling: false };
}
const portfolioCardState = initialPortfolioCardState();

function resetPortfolioCard() {
  portfolioCardState.request?.abort();
  Object.assign(portfolioCardState, initialPortfolioCardState());
  paintPortfolioCard();
}

function portfolioCardQuery(today = reportCalendarToday()) {
  const { period, appliedRange } = portfolioCardState;
  const params = new URLSearchParams({ period });
  if (period === "custom") {
    params.set("date_from", appliedRange.from);
    params.set("date_to", appliedRange.to > today ? today : appliedRange.to);
  }
  return params;
}

function portfolioCardScope() {
  const today = reportCalendarToday();
  return JSON.stringify([currentUser()?.id, today, portfolioCardQuery(today).toString()]);
}

function portfolioCardDraft() {
  const today = reportCalendarToday(), year = today.slice(0, 4);
  return { month: today.slice(5, 7), year, fromYear: String(Number(year) - 1), toYear: year,
    from: formatDate(portfolioCardState.data?.date_from || today.slice(0, 8) + "01"),
    to: formatDate(portfolioCardState.data?.date_to || today), ...portfolioCardState.inputs };
}

function portfolioCardRangeFields() {
  const { choice, rangeError } = portfolioCardState;
  if (!Object.hasOwn(portfolioCardDateChoices, choice)) return "";
  const draft = portfolioCardDraft();
  const attrs = (field) => `id="pc${field[0].toUpperCase() + field.slice(1)}" data-pc-field="${field}" aria-describedby="pcRangeStatus"${rangeError?.field === field ? ' aria-invalid="true"' : ""}`;
  const field = (name, label, date = false) => `<label><span>${esc(t(label))}</span><input ${attrs(name)} type="text" dir="ltr" inputmode="numeric" autocomplete="off" ${date ? 'class="date-field" placeholder="dd/mm/yyyy"' : 'class="pc-year" maxlength="4"'} value="${esc(draft[name])}"></label>`;
  let fields;
  if (choice === "specific_month") {
    const formatter = new Intl.DateTimeFormat(locale(), { month: "long", calendar: "gregory", timeZone: "UTC" });
    const months = Array.from({ length: 12 }, (_, index) => {
      const month = String(index + 1).padStart(2, "0");
      return `<option value="${month}"${month === draft.month ? " selected" : ""}>${esc(formatter.format(Date.UTC(2024, index, 1)))}</option>`;
    }).join("");
    fields = `<label><span>${esc(t("Month"))}</span><select ${attrs("month")}>${months}</select></label>` + field("year", "Year");
  } else if (choice === "specific_year") {
    fields = field("year", "Year");
  } else if (choice === "multi_year") {
    fields = field("fromYear", "From year") + field("toYear", "Through year");
  } else {
    fields = field("from", "From", true) + field("to", "To", true);
  }
  return `${fields}<button type="submit" id="pcApply" class="secondary compact-button">${esc(t("Apply"))}</button>`;
}

function readPortfolioCardRange() {
  const { choice } = portfolioCardState;
  const draft = portfolioCardDraft(), today = reportCalendarToday();
  const error = (field, message) => ({ error: { field, message } });
  let from, to;
  if (choice === "custom") {
    from = parseDateInput(draft.from);
    to = parseDateInput(draft.to);
    if (!from || !to) return error(!from ? "from" : "to", "Enter valid dates in dd/mm/yyyy format.");
    if (from > to) return error("to", "From date must be on or before To date.");
    if (to > today) return error("to", "Choose a date on or before today.");
  } else {
    const multi = choice === "multi_year";
    const first = multi ? draft.fromYear : draft.year, last = multi ? draft.toYear : first;
    const yearField = multi ? "fromYear" : "year";
    for (const [value, field] of [[first, yearField], [last, multi ? "toYear" : "year"]]) {
      if (!/^\d{4}$/.test(value) || Number(value) === 0) return error(field, "Enter a four-digit year.");
      if (value > today.slice(0, 4)) return error(field, "Choose the current year or an earlier year.");
    }
    if (first > last) return error("toYear", "The ending year must be on or after the starting year.");
    if (choice === "specific_month") {
      from = first + "-" + draft.month + "-01";
      if (from > today) return error("month", "Choose the current month or an earlier month.");
      const end = new Date(from + "T00:00:00Z");
      end.setUTCMonth(end.getUTCMonth() + 1, 0);
      to = end.toISOString().slice(0, 10);
    } else {
      from = first + "-01-01";
      to = last + "-12-31";
    }
  }
  if (from === "0001-01-01") return error(choice === "custom" ? "from" : choice === "multi_year" ? "fromYear" : "year", "Opening equity requires a date before the start.");
  const measuredEnd = to > today ? today : to;
  if ((Date.parse(measuredEnd) - Date.parse(from)) / 86400000 >= 3660) {
    return error(choice === "multi_year" ? "toYear" : "to", "Choose a range of up to 3,660 days.");
  }
  return { from, to };
}

function portfolioCardKey() {
  return portfolioCardScope() + "|" + state.portfolioLoadVersion;
}

function portfolioCardAmount(value, currency, signed = false) {
  if (!Number.isFinite(value) || !currency) return t("Not available");
  return (signed && value > 0 ? "+" : "") + money(value, currency, 2).replace(/[\u061c\u200e\u200f]/g, "");
}

function portfolioCardTrend(data) {
  const points = data.trend || [], flows = data.flows || [];
  const toCents = (value) => Math.round(value * 100) / 100;
  const values = points.map((point) => point.value).filter(Number.isFinite).map(toCents);
  const low = Math.min(...values), high = Math.max(...values);
  const start = Date.parse(data.opening_date), end = Date.parse(data.date_to);
  const x = (day) => 100 * (day - start) / Math.max(86400000, end - start);
  const y = (value) => high === low ? 30 : 55 - 50 * (value - low) / (high - low);
  const paths = [];
  let segment = [], lastDay = null;
  for (const point of points) {
    const day = Date.parse(point.date);
    if (!Number.isFinite(point.value) || day - lastDay !== 86400000) {
      if (segment.length) paths.push(segment);
      segment = [];
    }
    if (Number.isFinite(point.value) && Number.isFinite(day)) segment.push([x(day) * 5, y(toCents(point.value))]);
    lastDay = day;
  }
  if (segment.length) paths.push(segment);
  const lines = paths.map((part) => {
    const [firstX, firstY] = part[0];
    const d = part.length === 1 ? `M${firstX.toFixed(2)} ${firstY.toFixed(2)}h0.1`
      : part.map(([px, py], index) => `${index ? "L" : "M"}${px.toFixed(2)} ${py.toFixed(2)}`).join("");
    return `<path class="pc-equity-line" d="${d}" vector-effect="non-scaling-stroke"/>`;
  }).join("");
  const markers = flows.map((flow) => {
    const incoming = flow.direction === "in";
    const label = `${formatDate(flow.date)} · ${t(incoming ? "External inflow" : "External outflow")} · ${portfolioCardAmount(flow.amount, flow.currency, true)}`;
    return `<span class="pc-flow ${incoming ? "pc-in" : "pc-out"}" style="left:${x(Date.parse(flow.date)).toFixed(2)}%" title="${esc(label)}" aria-hidden="true">${incoming ? "▲" : "▼"}</span>`;
  }).join("");
  const hasGaps = points.some((point, index) => !Number.isFinite(point.value)
    || (index > 0 && Date.parse(point.date) - Date.parse(points[index - 1].date) > 86400000));
  const compactLow = values.length ? compactMoney(low, data.total.currency) : "";
  const compactHigh = values.length ? compactMoney(high, data.total.currency) : "";
  const detailedScale = low !== high && compactLow === compactHigh;
  const minLabel = detailedScale ? money(low, data.total.currency, 2) : compactLow;
  const maxLabel = detailedScale ? money(high, data.total.currency, 2) : compactHigh;
  const timeAxis = `<div class="pc-time" dir="ltr"><bdi>${esc(formatDate(data.opening_date))}</bdi><bdi>${esc(formatDate(data.date_to))}</bdi></div>`;
  const graph = `<div class="pc-chart" dir="ltr">
    <div class="pc-scale${low === high ? " pc-flat" : ""}">${values.length ? `<span>${esc(maxLabel)}</span>${low !== high ? `<span>${esc(minLabel)}</span>` : ""}` : ""}</div>
    <div class="pc-plot"><svg viewBox="0 0 500 60" preserveAspectRatio="none" role="img" aria-labelledby="pcChartTitle">
      <title id="pcChartTitle">${esc(t("Daily account equity"))}</title>${lines}</svg>
      ${markers ? `<div class="pc-markers">${markers}</div>` : ""}${timeAxis}</div></div>`;
  return `<section class="pc-history"><h4>${esc(t("Daily account equity"))}${data.total.currency ? ` <small dir="auto">${esc(currencyDisplayLabel(data.total.currency))}</small>` : ""}</h4>
    ${!values.length ? `<p class="pc-note">${esc(t("No equity values available for these dates."))}</p>` : ""}
    ${values.length || markers ? graph : ""}
    ${hasGaps && values.length ? `<small class="pc-note">${esc(t("Gaps indicate missing values."))}</small>` : ""}
    ${flows.length ? `<div class="pc-legend"><span><i class="pc-in">▲</i> ${esc(t("External inflow"))}</span><span><i class="pc-out">▼</i> ${esc(t("External outflow"))}</span></div>` : ""}
    ${points.length || flows.length ? `<details id="portfolioCardChartData"><summary id="portfolioCardChartSummary">${esc(t("Chart data"))}</summary><div id="portfolioCardChartRows" data-preserve-scroll="portfolioCardChart" tabindex="0">${portfolioCardState.table?.language === state.language ? portfolioCardState.table.html : ""}</div></details>` : ""}</section>`;
}

function populatePortfolioChartRows() {
  const target = $("portfolioCardChartRows"), data = portfolioCardState.data;
  if (!target || target.hasChildNodes() || !$("portfolioCardChartData")?.open || !data) return;
  const values = new Map((data.trend || []).map((point) => [point.date, point.value]));
  const flowDays = new Map();
  for (const flow of data.flows || []) {
    if (!flowDays.has(flow.date)) flowDays.set(flow.date, []);
    flowDays.get(flow.date).push(flow);
  }
  const days = [...new Set([...values.keys(), ...flowDays.keys()])].sort();
  const rows = days.map((day) => {
    const flows = (flowDays.get(day) || []).map((flow) =>
      `<div>${esc(t(flow.direction === "in" ? "External inflow" : "External outflow"))} <bdi dir="ltr">${esc(portfolioCardAmount(flow.amount, flow.currency, true))}</bdi></div>`).join("");
    return `<tr><th scope="row"><bdi dir="ltr">${esc(formatDate(day))}</bdi></th><td><bdi dir="ltr">${esc(portfolioCardAmount(values.get(day), data.total.currency))}</bdi></td><td>${flows || "—"}</td></tr>`;
  }).join("");
  const html = `<table><thead><tr><th>${esc(t("Date"))}</th><th>${esc(t("Account equity"))}</th><th>${esc(t("External flows"))}</th></tr></thead><tbody>${rows}</tbody></table>`;
  portfolioCardState.table = { language: state.language, html };
  target.innerHTML = html;
}

function portfolioCardMovements(data) {
  const movementKinds = { dividend: "Dividend", bond_maturity: "Bond maturity", bond_redemption: "Partial bond redemption", loan_payment: "Loan repayment" };
  const bases = { estimated_gross: "Estimated gross", expected_net: "Expected net", redemption_unknown: "Redemption amount unavailable",
    projected_principal: "Estimated principal", projected_principal_after_installment: "Estimated principal · check earlier repayments",
    scheduled: "Scheduled payment" };
  const rows = (data.upcoming || []).slice(0, 3).map((item) => {
    const basis = bases[item.amount_basis];
    return `<li><div><time datetime="${esc(item.date)}" dir="ltr">${esc(formatDate(item.date))}</time>
      <strong>${esc(t(movementKinds[item.kind] || "Cash movement"))}</strong>
      <bdi class="pc-movement-amount" dir="ltr">${esc(portfolioCardAmount(item.amount, item.currency, true))}</bdi></div>
      <small><bdi data-i18n-skip>${esc(item.name)}</bdi> · <bdi data-i18n-skip>${esc(item.account_label)}</bdi>${basis ? ` · ${esc(t(basis))}` : ""}</small></li>`;
  }).join("");
  return `<section class="pc-upcoming"><h4>${esc(t("Next cash movements"))} <small>${esc(t("From {date}").replace("{date}", formatDate(data.as_of)))}</small></h4>${rows ? `<ol>${rows}</ol>` : `<p class="pc-note">${esc(t("No upcoming cash movements on record."))}</p>`}</section>`;
}

function portfolioCardContent() {
  const { data, error, scope } = portfolioCardState;
  const active = scope === portfolioCardScope();
  const optionGroup = (name, choices) => `<optgroup label="${esc(t(name))}">${Object.entries(choices).map(([value, label]) =>
    `<option value="${value}"${portfolioCardState.choice === value ? " selected" : ""}>${esc(t(label))}</option>`).join("")}</optgroup>`;
  const options = optionGroup("Quick ranges", portfolioCardPeriods) + optionGroup("Choose dates", portfolioCardDateChoices);
  const fields = portfolioCardRangeFields();
  const { rangeError, draftChanged } = portfolioCardState;
  const rangeMessage = rangeError?.message || (draftChanged ? "Select Apply to update the figures." : "");
  const header = `<header class="pc-header"><h3 id="portfolioCardTitle">${esc(t("Investment account equity"))}</h3>
    <form id="pcRangeForm" class="pc-range" novalidate>
      <select id="portfolioCardPeriod" aria-label="${esc(t("Performance period"))}">${options}</select>
      ${fields}</form>
    ${data && active ? `<button class="pc-report" id="portfolioCardReport" type="button" data-from="${esc(data.date_from)}" data-to="${esc(data.date_to)}">${esc(t("Open investment report"))}</button>` : ""}</header>
    ${fields ? `<p class="pc-note" id="pcRangeStatus" role="status">${esc(t(rangeMessage))}</p>` : ""}`;
  const failure = active && error ? `<div role="status" class="pc-status">${esc(t(data ? "Could not refresh. Showing the last figures loaded for this period." : "Could not load account performance."))} <button type="button" class="secondary compact-button" id="portfolioCardRetry">${esc(t("Retry"))}</button></div>` : "";
  if (!active || !data) {
    return header + (failure || `<p class="pc-note" role="status">${esc(t("Loading account performance…"))}</p>`);
  }
  const total = data.total, fx = data.fx_impact;
  const colored = (value) => Number.isFinite(value) ? value > 0 ? "positive" : value < 0 ? "negative" : "" : "";
  const ret = Number.isFinite(total.return_percent) ? (total.return_percent > 0 ? "+" : "") + pct(total.return_percent) : t("Not available");
  const monthlyHint = "Period profit divided by the number of calendar months covered. Partial months count in proportion to the days included.";
  const metric = (label, value, result, hint = "") => `<div${hint ? ` title="${esc(t(hint))}"` : ""}><dt>${esc(t(label))}</dt><dd class="${colored(value)}"><bdi dir="ltr">${esc(result)}</bdi></dd></div>`;
  const reasons = total.reasons.map(reportPerformanceReason);
  if (!reasons.length && Number.isFinite(total.profit) && !Number.isFinite(fx?.amount)) {
    reasons.push(t("Historical exchange rates are missing"));
  }
  if (total.carried_cash_balance) reasons.push(t("Estimated using the last recorded cash balance and later recorded movements"));
  if (total.oldest_carried_price_date) {
    reasons.push(t("Estimated using earlier saved prices, oldest from {date}").replace("{date}", formatDate(total.oldest_carried_price_date)));
  }
  if (total.oldest_bond_purchase_price_date) {
    reasons.push(t("Estimated using bond purchase prices, oldest from {date}").replace("{date}", formatDate(total.oldest_bond_purchase_price_date)));
  }
  if (total.oldest_imported_bond_price_date) {
    reasons.push(t("Estimated using imported bond order prices, oldest from {date}").replace("{date}", formatDate(total.oldest_imported_bond_price_date)));
  }
  const lookupPending = data.historical_prices_missing || data.historical_fx_missing;
  const lookupStatus = portfolioCardState.backfilling
    ? `<p class="pc-note" role="status">${esc(t(data.historical_fx_missing ? "Looking up missing prices or exchange rates…" : "Looking up missing historical prices…"))}</p>`
    : lookupPending ? `<p class="pc-note">${esc(t(data.historical_fx_missing ? "Some historical prices or exchange rates are still missing." : "Some historical closing prices are still missing."))} <button type="button" class="secondary compact-button" id="portfolioCardRetryPrices">${esc(t(data.historical_fx_missing ? "Retry lookup" : "Retry price lookup"))}</button></p>` : "";
  const equation = [["Opening equity", total.opening_value], ["Net capital flows", total.net_flows], ["Period profit", total.profit], ["Closing equity", total.closing_value]];
  return header + failure + `<div class="pc-period"><bdi dir="ltr">${esc(formatDate(data.date_from))} – ${esc(formatDate(data.date_to))}</bdi></div>
    <dl class="pc-metrics">${metric("Period profit", total.profit, portfolioCardAmount(total.profit, total.currency, true))}
      ${metric("Average monthly profit", data.average_monthly_profit, portfolioCardAmount(data.average_monthly_profit, total.currency, true), monthlyHint)}
      ${metric("Estimated return", total.return_percent, ret)}${metric("Account currency impact (ILS)", fx?.amount, portfolioCardAmount(fx?.amount, "ILS", true))}</dl>
    ${reasons.length ? `<p class="pc-note">${esc([...new Set(reasons)].join(" · "))}</p>` : ""}${lookupStatus}
    <details id="portfolioCardCalculation" class="pc-calculation"><summary id="portfolioCardCalcSummary">${esc(t("How equity changed"))}</summary><dl>
    ${equation.map(([label, value], i) => `<div><dt>${i ? `<span aria-hidden="true">${i === 3 ? "=" : "+"}</span> ` : ""}${esc(t(label))}</dt><dd><bdi dir="ltr">${esc(portfolioCardAmount(value, total.currency))}</bdi></dd></div>`).join("")}</dl><p class="pc-note">${esc(t(monthlyHint))}</p><p class="pc-note">${esc(t("Currency impact compares profit in ILS with native-currency profit converted at the closing rate."))}</p></details>
    <div class="pc-lower">${portfolioCardTrend(data)}${portfolioCardMovements(data)}</div>`;
}

function portfolioCardSection() {
  if (state.dashboard?.edit) return "";
  const previous = $("portfolioCardInsights");
  // At a calendar rollover the old figures no longer match the new scope.
  // Preserve the card's footprint while the replacement dashboard is packed.
  const replacingScope = portfolioCardState.scope && portfolioCardState.scope !== portfolioCardScope();
  const height = previous && (replacingScope || previous.style.minHeight) ? previous.getBoundingClientRect().height : 0;
  return `<section id="portfolioCardInsights" class="portfolio-card-insights" aria-labelledby="portfolioCardTitle"${height ? ` style="min-height:${height}px"` : ""}${portfolioCardState.request && !portfolioCardState.backfilling ? ' aria-busy="true"' : ""}>${portfolioCardContent()}</section>`;
}

function paintPortfolioCard() {
  const root = $("portfolioCardInsights");
  if (!root) return;
  // Repacking the dashboard can move a holdings row even when it retains
  // focus. Anchor the current reading position across this independent update.
  const active = document.activeElement;
  const focusedRow = active?.closest("[data-portfolio-position]") || active;
  const bounds = focusedRow?.getBoundingClientRect();
  const candidate = focusedRow?.closest(".workspace") && bounds.bottom > 0 && bounds.top < innerHeight
    ? focusedRow : document.elementFromPoint(innerWidth / 2, innerHeight / 2);
  const anchor = candidate?.closest(".workspace") && !root.contains(candidate) ? candidate : null;
  const anchorTop = anchor?.getBoundingClientRect().top;
  const scroll = dashboardScrollPositions(root);
  const restore = preserveRenderedInteraction(root);
  const loading = portfolioCardState.request && !portfolioCardState.data && !portfolioCardState.error;
  root.style.minHeight = loading ? `${root.getBoundingClientRect().height}px` : "";
  root.innerHTML = portfolioCardContent();
  restore();
  populatePortfolioChartRows();
  restoreDashboardScrollPositions(root, scroll);
  const board = root.closest("#analyticsBoard");
  if (board) layoutDashboardCards(board);
  if (anchor?.isConnected) {
    const delta = anchor.getBoundingClientRect().top - anchorTop;
    if (Math.abs(delta) >= 0.5) window.scrollBy({ top: delta, behavior: "instant" });
  }
}

function validPortfolioCard(data, period) {
  const dated = (row) => row && validIsoDate(row.date);
  const amount = (value) => value === null || Number.isFinite(value);
  return data?.period === period && [data.as_of, data.opening_date, data.date_from, data.date_to].every(validIsoDate)
    && data.total && typeof data.total.currency === "string" && Array.isArray(data.total.reasons)
    && ["opening_value", "closing_value", "net_flows", "profit", "return_percent"].every((field) => amount(data.total[field]))
    && data.fx_impact?.currency === "ILS" && amount(data.fx_impact.amount)
    && Array.isArray(data.trend) && data.trend.every((point) => dated(point) && amount(point.value))
    && Array.isArray(data.flows) && data.flows.every((flow) => dated(flow) && ["in", "out"].includes(flow.direction) && amount(flow.amount))
    && Array.isArray(data.upcoming) && data.upcoming.every((row) => dated(row) && typeof row.kind === "string" && amount(row.amount));
}

async function syncPortfolioCard() {
  if (!$("portfolioCardInsights") || !currentUser()) return;
  const key = portfolioCardKey();
  if (portfolioCardState.key === key) return;
  portfolioCardState.request?.abort();
  const request = new AbortController();
  const scope = portfolioCardScope();
  const changedScope = scope !== portfolioCardState.scope;
  if (changedScope) Object.assign(portfolioCardState, { scope, data: null, table: null, error: false });
  Object.assign(portfolioCardState, { request, key, backfilling: false });
  if (changedScope) paintPortfolioCard();
  $("portfolioCardInsights").setAttribute("aria-busy", "true");
  const params = portfolioCardQuery();
  const load = () => api(`/api/local/portfolio-card?${params}`, { signal: request.signal }).catch(() => null);
  const matches = (data) => validPortfolioCard(data, portfolioCardState.period) && (portfolioCardState.period !== "custom"
      || (data.date_from === params.get("date_from") && data.date_to === params.get("date_to")));
  let data = await load();
  if (portfolioCardState.request !== request) return;
  if (portfolioCardKey() === key && matches(data) && (data.historical_prices_missing || data.historical_fx_missing)) {
    Object.assign(portfolioCardState, { data, table: null, error: false, backfilling: true });
    $("portfolioCardInsights")?.removeAttribute("aria-busy");
    paintPortfolioCard();
    params.set("backfill", "true");
    const updated = await load();
    if (matches(updated)) data = updated;
  }
  if (portfolioCardState.request !== request) return;
  Object.assign(portfolioCardState, { request: null, backfilling: false });
  $("portfolioCardInsights")?.removeAttribute("aria-busy");
  if (portfolioCardKey() !== key) return;
  if (matches(data)) {
    Object.assign(portfolioCardState, { data, table: null, error: false });
  } else portfolioCardState.error = true;
  paintPortfolioCard();
}

function updatePortfolioCardDraft(input) {
  const name = input.dataset.pcField;
  if (!name) return;
  portfolioCardState.inputs[name] = input.value;
  portfolioCardState.draftChanged = true;
  portfolioCardState.rangeError = null;
  $("pcRangeForm")?.querySelector("[aria-invalid]")?.removeAttribute("aria-invalid");
  $("pcRangeStatus").textContent = t("Select Apply to update the figures.");
}

document.addEventListener("input", (event) => updatePortfolioCardDraft(event.target));
document.addEventListener("change", (event) => {
  const choice = event.target.value;
  if (event.target.dataset.pcField) return updatePortfolioCardDraft(event.target);
  if (event.target.id !== "portfolioCardPeriod") return;
  portfolioCardState.choice = choice;
  portfolioCardState.rangeError = null;
  if (Object.hasOwn(portfolioCardDateChoices, choice)) {
    portfolioCardState.inputs = portfolioCardDraft();
    portfolioCardState.draftChanged = true;
    paintPortfolioCard();
  } else if (Object.hasOwn(portfolioCardPeriods, choice)) {
    portfolioCardState.period = choice;
    portfolioCardState.appliedRange = null;
    portfolioCardState.draftChanged = false;
    if (portfolioCardKey() === portfolioCardState.key) paintPortfolioCard();
    else syncPortfolioCard();
  }
});
document.addEventListener("submit", (event) => {
  if (event.target.id !== "pcRangeForm") return;
  event.preventDefault();
  if (!Object.hasOwn(portfolioCardDateChoices, portfolioCardState.choice)) return;
  // Read current controls as well as input events, including autofill.
  for (const element of event.target.elements) {
    if (element.dataset.pcField) portfolioCardState.inputs[element.dataset.pcField] = element.value;
  }
  const range = readPortfolioCardRange();
  portfolioCardState.rangeError = range.error || null;
  if (range.error) {
    paintPortfolioCard();
    focusWithoutDatePicker($("pcRangeForm").querySelector('[aria-invalid="true"]'));
    return;
  }
  portfolioCardState.period = "custom";
  portfolioCardState.appliedRange = range;
  portfolioCardState.draftChanged = false;
  if (portfolioCardKey() === portfolioCardState.key) paintPortfolioCard();
  else syncPortfolioCard();
});
document.addEventListener("toggle", (event) => {
  if (event.target.id === "portfolioCardChartData" && event.target.open) populatePortfolioChartRows();
}, true);
document.addEventListener("click", (event) => {
  const button = event.target.closest?.("button");
  if (button?.id === "portfolioCardRetry" && !portfolioCardState.request) {
    portfolioCardState.key = "";
    syncPortfolioCard();
    $("portfolioCardPeriod")?.focus({ preventScroll: true });
  }
  if (button?.id === "portfolioCardRetryPrices" && !portfolioCardState.request) {
    portfolioCardState.key = "";
    syncPortfolioCard();
    $("portfolioCardPeriod")?.focus({ preventScroll: true });
  }
  if (button?.id === "portfolioCardReport" && currentUser()) {
    openModal("reportsModal", button, { portfolioCardPeriod: { date_from: button.dataset.from, date_to: button.dataset.to } });
  }
});
