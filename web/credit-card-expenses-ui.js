const creditExpensesCategories = {
  groceries: "Groceries",
  dining: "Dining and takeaway",
  transport: "Transport and fuel",
  utilities: "Household bills",
  health: "Health and pharmacy",
  insurance: "Insurance",
  shopping: "Shopping",
  home: "Home and maintenance",
  leisure: "Leisure and travel",
  education: "Education and childcare",
  public_services: "Government and municipal services",
  transfers: "Money transfers",
  donations: "Donations",
  other: "Other spending",
  uncategorized: "Uncategorized spending",
};
const creditExpensesKinds = {
  regular: "Regular purchase",
  recurring: "Recurring charge",
  installment: "Installment",
  deferred: "Deferred charge",
  other: "Other charge",
  declared: "Marked recurring by issuer",
  fixed: "Fixed amount detected",
};
const creditExpensesIssuers = { max: "Max", cal: "Cal", yahav: "Bank Yahav" };
const creditExpensesFileLimit = 8 * 1024 * 1024;
const creditExpensesPageSize = 50;

function newCreditExpensesView() {
  return {
    data: null, generation: 0, loading: false, failed: false, busy: false, uploads: [], category: "", page: 0,
    refreshAfterLoad: false,
    section: "review", basis: "billing", period: 6, scope: "reported", trendGroup: "total",
    trendItem: "", trendCurrency: "", merchant: "", exactMerchant: false, transactionScope: null, transactionCurrency: "", transactionIds: null,
    reviewSelection: new Set(), saving: false, editor: null,
  };
}

let creditExpensesView = newCreditExpensesView();

function creditExpenseRegistryOpen() {
  return ["cards", "companies"].includes(creditExpensesView.section);
}

function closeCreditExpenseSearch() {
  const search = creditExpensesView.historySearch;
  if (!search?.open) return false;
  search.open = false;
  search.openingRow?.abort();
  search.openingRow = null;
  search.controller?.abort();
  return true;
}

function resetCreditExpenses() {
  closeCreditExpenseSearch();
  creditExpensesView = newCreditExpensesView();
  $("creditExpensesResults").replaceChildren();
  $("creditExpensesUploadList").replaceChildren();
  $("creditExpensesFiles").value = "";
  $("creditExpensesFolder").value = "";
  $("creditExpensesUploadProgress").hidden = true;
  $("creditExpensesUploadProgress").textContent = "";
  $("creditExpensesReviewUploads").hidden = true;
  $("creditExpensesUploadLog").hidden = true;
  $("creditExpensesMonth").replaceChildren();
  $("creditExpensesBasis").value = "billing";
  $("creditExpensesActionStatus").hidden = true;
  $("creditExpensesEditor").replaceChildren();
  $("creditExpensesEditor").hidden = true;
  $("creditExpensesLoadStatus").textContent = "";
}

function creditExpensesText(key, values = {}) {
  return t(key).replace(/\{(\w+)\}/g, (marker, field) => values[field] ?? marker);
}

function creditExpensesLocale() {
  return state.language === "he" ? "he-IL" : "en-GB";
}

function creditExpensesCalendarMonth() {
  return new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Asia/Jerusalem", year: "numeric", month: "2-digit",
  }).format(new Date());
}

function creditExpensesMonthName(month) {
  if (!month) return "";
  const date = new Date(`${month}-01T00:00:00Z`);
  return new Intl.DateTimeFormat(creditExpensesLocale(), { month: "long", year: "numeric", timeZone: "UTC" }).format(date);
}

function creditExpensesMoney(minor, currency, signed = false, digitsByCurrency = creditExpensesView.data?.currency_digits) {
  if (!Number.isFinite(minor)) return "—";
  const currencyDigits = digitsByCurrency?.[currency];
  const precision = Number.isInteger(currencyDigits) ? { minimumFractionDigits: currencyDigits, maximumFractionDigits: currencyDigits } : {};
  const format = new Intl.NumberFormat(creditExpensesLocale(), { style: "currency", currency, signDisplay: signed ? "exceptZero" : "auto", ...precision });
  const digits = format.resolvedOptions().maximumFractionDigits;
  return format.format(minor / 10 ** digits);
}

function creditExpenseCardLabels(issuer, card) {
  const registry = creditExpensesView.data?.card_registry;
  const registered = registry?.cards.find((item) => item.issuer === issuer && item.card === card);
  const company = registered ? creditExpenseCompanyName(registry, registered.company_id)
    : t(issuer === "yahav" ? "Isracard" : creditExpensesIssuers[issuer] || "Credit card");
  return { company, holder: registered?.cardholder };
}

function creditExpensesCard(issuer, card) {
  const { company, holder } = creditExpenseCardLabels(issuer, card);
  return `<bdi>${esc(company)}</bdi> <bdi dir="ltr">••${esc(card)}</bdi>${holder ? ` · <bdi>${esc(holder)}</bdi>` : ""}`;
}

function creditExpensesCategory(category) {
  return t(creditExpensesCategories[category] || creditExpensesCategories.uncategorized);
}

function creditExpensesCurrencyValues(totals, field = "amount_minor", signed = false, digitsByCurrency) {
  const items = totals.filter((row) => Number.isFinite(row[field]));
  return items.length
    ? items.map((row) => {
      const direction = signed && row[field] !== 0 ? row[field] > 0 ? " credit-expenses-more" : " credit-expenses-less" : "";
      return `<bdi class="credit-expenses-money${direction}">${esc(creditExpensesMoney(row[field], row.currency, signed, digitsByCurrency))}</bdi>`;
    }).join(" ")
    : "—";
}

function creditExpensesTable(label, headers, rows, wide = false) {
  return `<div class="table-wrap credit-expenses-table${wide ? " credit-expenses-table-wide" : ""}" role="region" tabindex="0" aria-label="${esc(t(label))}">
    <table aria-label="${esc(t(label))}"><thead><tr>${headers.map((header) => `<th scope="col">${esc(t(header))}</th>`).join("")}</tr></thead>
    <tbody>${rows.map((columns) => `<tr>${columns.map((cell, index) => index === 0
      ? `<th scope="row">${cell}</th>`
      : `<td>${cell}</td>`).join("")}</tr>`).join("")}</tbody></table>
  </div>`;
}

function creditExpensesBars(row, maxima) {
  const values = [row.amount_minor, row.previous_minor];
  const limit = maxima.get(row.currency);
  if (!limit) return "";
  return `<span class="credit-expenses-bars" aria-hidden="true">${values.filter(Number.isFinite).map((amount, index) => {
    const width = Math.abs(amount) * 50 / limit;
    const start = amount < 0 ? 50 - width : 50;
    return `<i class="${index ? "credit-expenses-prior-bar" : ""}" style="--bar-width:${width}%;--bar-start:${start}%"></i>`;
  }).join("")}</span>`;
}

function creditExpensesCategoryTable(data) {
  const maxima = new Map();
  const currentCategories = new Set(data.transactions.map((row) => row.category));
  for (const row of data.categories) {
    const maximum = Math.max(Math.abs(row.amount_minor), Math.abs(row.previous_minor ?? 0));
    maxima.set(row.currency, Math.max(maxima.get(row.currency) ?? 0, maximum));
  }
  const rows = data.categories.map((row) => [
    (currentCategories.has(row.category)
      ? `<button class="credit-expenses-text-button" type="button" data-expense-category="${esc(row.category)}">${esc(creditExpensesCategory(row.category))}</button>`
      : esc(creditExpensesCategory(row.category))) + creditExpensesBars(row, maxima),
    creditExpensesCurrencyValues([row]),
    ...(data.comparable ? [creditExpensesCurrencyValues([row], "previous_minor"), creditExpensesCurrencyValues([row], "change_minor", true)] : []),
  ]);
  return rows.length
    ? creditExpensesTable("Spending by category", ["Category", "Net billed", ...(data.comparable ? ["Previous month", "Change"] : [])], rows)
    : `<p class="credit-expenses-muted">${esc(t("No categorized spending for this month."))}</p>`;
}

function creditExpensesHistoryTable(data) {
  return creditExpensesTable("Monthly history", ["Billing month", "Net billed"], data.history.map((row) => [
    row.month === data.month
      ? `<span aria-current="true">${esc(creditExpensesMonthName(row.month))}</span>`
      : `<button class="credit-expenses-text-button" type="button" data-expense-month="${esc(row.month)}">${esc(creditExpensesMonthName(row.month))}</button>`,
    creditExpensesCurrencyValues(row.totals),
  ]));
}

function creditExpensesRecurringTable(data) {
  const rows = data.recurring.map((row) => [
    `<bdi>${esc(row.merchant)}</bdi>`,
    creditExpensesCard(row.issuer, row.card),
    esc(t(creditExpensesKinds[row.kind] || "Recurring charge")),
    creditExpensesCurrencyValues([row]),
  ]);
  return rows.length
    ? creditExpensesTable("Recurring expenses", ["Merchant", "Credit card", "Frequency evidence", "Net billed"], rows)
    : `<p class="credit-expenses-muted">${esc(t("No recurring charges identified in this month."))}</p>`;
}

function renderCreditExpensesTransactions() {
  const target = $("creditExpensesTransactions");
  if (!target) return;
  const view = creditExpensesView;
  const merchant = view.merchant.trim().toLocaleLowerCase(creditExpensesLocale());
  const scope = view.transactionScope;
  const transactions = view.data.transactions.filter((row) => (
    (!view.category || row.category === view.category)
    && (!merchant || (view.exactMerchant
      ? row.merchant.toLocaleLowerCase(creditExpensesLocale()) === merchant
      : row.merchant.toLocaleLowerCase(creditExpensesLocale()).includes(merchant)))
    && (!view.transactionCurrency || row.currency === view.transactionCurrency)
    && (!view.transactionIds || view.transactionIds.has(row.id))
    && (!scope || scope.some((item) => item.issuer === row.issuer && item.card === row.card
      && (!item.currencies?.length || item.currencies.includes(row.currency))))
  ));
  const pages = Math.max(1, Math.ceil(transactions.length / creditExpensesPageSize));
  view.page = Math.min(view.page, pages - 1);
  const rows = transactions.slice(view.page * creditExpensesPageSize, (view.page + 1) * creditExpensesPageSize).map((row) => [
    `<bdi>${esc(row.merchant)}</bdi>`,
    `<bdi dir="ltr">${esc(formatDate(row.purchase_date))}</bdi>`,
    row.billing_date ? `<bdi dir="ltr">${esc(formatDate(row.billing_date))}</bdi>` : "—",
    creditExpensesCard(row.issuer, row.card),
    esc(creditExpensesCategory(row.category)),
    esc(t(creditExpensesKinds[row.kind] || "Other charge")),
    creditExpensesCurrencyValues([row]),
    Number.isFinite(row.original_amount_minor) && row.original_currency
      ? creditExpensesCurrencyValues([{ amount_minor: row.original_amount_minor, currency: row.original_currency }])
      : "—",
    Number.isFinite(row.net_cost_minor)
      ? creditExpensesCurrencyValues([{ amount_minor: row.net_cost_minor, currency: row.currency }])
      : "—",
    ...(canWrite() ? [creditExpenseTransactionActions(row)] : []),
  ]);
  target.querySelector("[data-expense-transaction-table]").innerHTML = rows.length
    ? creditExpensesTable("Card transactions", ["Merchant", "Purchase date", "Billing date", "Credit card", "Category", "Charge type", "Billed amount", "Original amount", "Net after credits", ...(canWrite() ? ["Actions"] : [])], rows, true)
    : `<p class="credit-expenses-muted">${esc(t("No transactions match these filters."))}</p>`;
  target.querySelector("[data-expense-transaction-count]").textContent = creditExpensesText("Showing {start}–{end} of {total} transactions", {
    start: fmt(transactions.length ? view.page * creditExpensesPageSize + 1 : 0, 0),
    end: fmt(Math.min((view.page + 1) * creditExpensesPageSize, transactions.length), 0),
    total: fmt(transactions.length, 0),
  });
  target.querySelector('[data-expense-page="-1"]').disabled = view.page === 0;
  target.querySelector('[data-expense-page="1"]').disabled = view.page + 1 >= pages;
  target.querySelector("[data-expense-pagination]").hidden = pages <= 1;
  target.querySelector("[data-expense-filter-note]").hidden = !view.transactionScope && !view.transactionCurrency && !view.transactionIds;
}

function renderCreditExpensesResults() {
  const { data, section } = creditExpensesView;
  const target = $("creditExpensesResults");
  for (const button of document.querySelectorAll("[data-expense-view]")) {
    if (button.dataset.expenseView === "uploads") button.hidden = !canWrite() && !creditExpensesView.uploads.length;
    button.setAttribute("aria-pressed", String(button.dataset.expenseView === section));
  }
  document.querySelector(".credit-expenses-nav").hidden = section === "companies" || (!data && section !== "uploads");
  target.hidden = section === "uploads";
  if (target.hidden) return;
  if (creditExpenseRegistryOpen()) {
    target.innerHTML = data?.card_registry
      ? section === "cards" ? creditExpenseCardsPanel(data.card_registry) : creditExpenseCompaniesPanel(data.card_registry)
      : "";
    return;
  }
  if (data && section === "standing_orders") {
    target.innerHTML = creditExpenseBankBills(data);
    return;
  }
  if (!data?.month) {
    const emptyCards = `<p class="credit-expenses-empty">${esc(t("No credit card statements saved yet."))}</p>`;
    target.innerHTML = !data ? "" : section === "review"
      ? creditExpenseMonthlyTotals(data) + emptyCards + creditExpenseCoverage(data)
      : section === "commitments" ? creditExpenseCommitmentsPanel(data) : emptyCards;
    return;
  }
  const sections = {
    review: creditExpenseReviewPanel,
    transactions: creditExpenseTransactionsPanel,
    trends: creditExpenseTrendsPanel,
    commitments: creditExpenseCommitmentsPanel,
  };
  target.innerHTML = sections[section](data);
  if (section === "transactions") renderCreditExpensesTransactions();
}

function renderCreditExpensesLoad() {
  const view = creditExpensesView;
  const select = $("creditExpensesMonth");
  const status = $("creditExpensesLoadStatus");
  select.disabled = !select.options.length || !view.data;
  $("creditExpensesBasis").value = view.basis;
  const registryView = creditExpenseRegistryOpen();
  const standingOrders = view.section === "standing_orders";
  const titles = { companies: "Credit Card Companies", cards: "Credit Cards", standing_orders: "Standing Orders" };
  $("creditExpensesTitle").textContent = t(titles[view.section] || "Monthly Expenses");
  select.closest("label").hidden = registryView;
  $("creditExpensesBasis").closest("label").hidden = registryView || standingOrders;
  $("creditExpensesUpload").hidden = registryView || standingOrders || !canWrite();
  if (standingOrders) {
    for (const button of $("creditExpensesResults").querySelectorAll("[data-expense-edit]")) {
      button.disabled = view.loading;
    }
  }
  $("creditExpensesReload").setAttribute("aria-disabled", String(view.loading));
  const message = registryView
    ? view.loading ? "Loading credit card details…" : view.failed ? "Could not load credit card details. Choose Reload to try again." : ""
    : view.loading
    ? view.data ? "Loading expenses. The last loaded month remains visible." : "Loading expenses…"
    : view.failed ? "Could not load expenses. Choose Reload to try again." : "";
  status.textContent = message ? t(message) : "";
  status.hidden = !message;
}

function renderCreditExpensesMonth() {
  const { data } = creditExpensesView;
  const choices = new Set([...(data?.months || []), ...(data?.features?.bank_bill_months || [])]);
  const selected = data?.month || data?.features?.bank_bill_month;
  if (selected) choices.add(selected);
  if (data?.calendar_month) {
    choices.add(data.calendar_month);
    const next = new Date(`${data.calendar_month}-01T00:00:00Z`);
    next.setUTCMonth(next.getUTCMonth() + 1);
    choices.add(next.toISOString().slice(0, 7));
  }
  $("creditExpensesMonth").innerHTML = choices.size
    ? [...choices].sort().reverse().map((month) => `<option value="${esc(month)}"${selected === month ? " selected" : ""}>${esc(creditExpensesMonthName(month))}</option>`).join("")
    : `<option value="">${esc(t("No saved months"))}</option>`;
}

function renderCreditExpenses() {
  const view = creditExpensesView;
  const activeLocale = creditExpensesLocale();
  if (view.locale && view.locale !== activeLocale) creditExpenseShowStatus("");
  view.locale = activeLocale;
  renderCreditExpensesLoad();
  renderCreditExpensesMonth();
  renderCreditExpensesUploads();
  renderCreditExpensesResults();
  renderCreditExpenseEditor();
}

function setCreditExpensesBasis(basis) {
  const view = creditExpensesView;
  if (view.basis === basis) return;
  closeCreditExpenseEditor();
  view.basis = basis;
  view.category = "";
  view.merchant = "";
  view.exactMerchant = false;
  view.page = 0;
  view.reviewSelection.clear();
  clearCreditExpenseComparisonFilters();
  $("creditExpensesBasis").value = basis;
}

async function loadCreditExpenses(month = creditExpensesView.data?.month || "", signal) {
  const view = creditExpensesView;
  const generation = ++view.generation;
  view.loading = true;
  view.failed = false;
  renderCreditExpensesLoad();
  try {
    const query = new URLSearchParams({ basis: view.basis, range: String(view.period) });
    if (month) query.set("month", month);
    const data = await api(`/api/credit-card-expenses?${query}`, { signal });
    if (signal?.aborted || view !== creditExpensesView || generation !== view.generation) return;
    if (view.data?.month !== data.month) {
      view.category = "";
      view.merchant = "";
      view.exactMerchant = false;
      view.transactionScope = null;
      view.transactionCurrency = "";
      view.transactionIds = null;
      view.page = 0;
      view.reviewSelection.clear();
    }
    view.data = data;
    if (view.category && !data.transactions.some((row) => row.category === view.category)) view.category = "";
    renderCreditExpensesMonth();
    renderCreditExpensesResults();
    return true;
  } catch {
    if (signal?.aborted || view !== creditExpensesView || generation !== view.generation) return;
    view.failed = true;
    renderCreditExpensesMonth();
  } finally {
    if (view === creditExpensesView && generation === view.generation) {
      view.loading = false;
      renderCreditExpensesLoad();
      if (view.refreshAfterLoad) {
        view.refreshAfterLoad = false;
        void loadCreditExpenses();
      }
    }
  }
}

const creditExpensesFileErrors = {
  expense_invalid_workbook: "This file could not be read as an Excel workbook. Download a fresh export.",
  expense_unsupported_format: "Use a Max or Cal .xlsx statement, or a Bank Yahav .xls or Isracard .xlsx statement.",
  expense_total_mismatch: "The listed transactions do not match the statement total. Download a fresh export.",
  expense_file_too_large: "This file exceeds the 8 MB upload limit.",
  expense_invalid_month: "The billing month could not be determined. Download a fresh monthly statement.",
  expense_invalid_rows: "Some statement rows could not be read. Download a fresh export.",
  expense_unsupported_currency: "This statement contains an unsupported currency.",
};

function creditExpensesUploadContent(entry, index, busy) {
  const messages = {
    queued: "Waiting to upload",
    uploading: "Uploading statement…",
    imported: "Statement saved",
    unchanged: "Statement already saved",
    combined: "Complementary statement charges combined",
    enriched: "Statement details updated",
    replaced: "Statement replaced",
    kept: "Saved statement kept",
    conflict: "A different statement is saved for this card and month. Choose whether to replace it.",
  };
  const status = messages[entry.status] || entry.error;
  const context = entry.result?.month && entry.result?.card
    ? `<small>${creditExpensesCard(entry.result.issuer, entry.result.card)} · ${esc(creditExpensesMonthName(entry.result.month))}</small>`
    : "";
  const action = (key, label, secondary = true) => `<button class="${secondary ? "secondary " : ""}compact-button" type="button" data-expense-upload-action="${key}" data-expense-upload-index="${index}"${busy ? " disabled" : ""}>${esc(t(label))}</button>`;
  return `<li><div class="credit-expenses-file">
    <strong><bdi>${esc(entry.name)}</bdi></strong>${context}
    <span>${esc(t(status))}</span>
  </div>${entry.status === "conflict"
    ? `${creditExpenseRevisionPreview(entry.result?.changes)}<div class="credit-expenses-upload-actions">${action("replace", "Replace statement", false)}${action("keep", "Keep saved statement")}</div>`
    : entry.status === "failed" && entry.retry ? action("retry", "Retry upload") : ""}</li>`;
}

function renderCreditExpensesUploads() {
  const { uploads, busy } = creditExpensesView;
  const list = $("creditExpensesUploadList");
  const logOpen = creditExpensesView.section === "uploads";
  $("creditExpensesUploadLog").hidden = !logOpen;
  $("creditExpensesUploadEmpty").hidden = uploads.length > 0 || busy || !!creditExpensesView.uploadProgress;
  list.hidden = uploads.length === 0;
  list.setAttribute("aria-label", t("Statement upload results"));
  if (logOpen) {
    const entries = uploads.map((entry, index) => ({ entry, index }));
    if (!busy) entries.sort((a, b) => Number(creditExpenseUploadNeedsReview(b.entry)) - Number(creditExpenseUploadNeedsReview(a.entry)));
    list.innerHTML = entries.map(({ entry, index }) => creditExpensesUploadContent(entry, index, busy)).join("");
  } else {
    list.replaceChildren();
  }
  $("creditExpensesChoose").setAttribute("aria-disabled", String(busy));
  $("creditExpensesChooseFolder").hidden = !("webkitdirectory" in $("creditExpensesFolder"));
  $("creditExpensesChooseFolder").setAttribute("aria-disabled", String(busy));
  $("creditExpensesUpload").hidden = creditExpenseRegistryOpen() || !canWrite();
  renderCreditExpensesUploadProgress();
}

function creditExpenseUploadNeedsReview(entry) {
  return entry.status === "failed" || entry.status === "conflict";
}

function renderCreditExpensesUploadProgress() {
  const view = creditExpensesView;
  const progress = view.uploadProgress;
  const status = $("creditExpensesUploadProgress");
  const review = $("creditExpensesReviewUploads");
  const logOpen = view.section === "uploads";
  const visible = !creditExpenseRegistryOpen();
  const attention = view.busy ? 0 : view.uploads.filter(creditExpenseUploadNeedsReview).length;
  review.hidden = !visible || logOpen || view.busy || !attention;
  if (!review.hidden) review.textContent = creditExpensesText("Review uploads ({count})", { count: fmt(attention, 0) });
  status.hidden = !progress || !visible || (!logOpen && !view.busy && progress.total > 0);
  if (!progress) return;
  const parts = [progress.total ? creditExpensesText("{done} of {total} files processed.", {
    done: fmt(progress.done, 0), total: fmt(progress.total, 0),
  }) : t("No Excel statements found in this folder.")];
  if (progress.skipped) parts.push(creditExpensesText("Other files skipped · {count}", { count: fmt(progress.skipped, 0) }));
  if (!view.busy) {
    if (attention) parts.push(creditExpensesText("Files to review · {count}", { count: fmt(attention, 0) }));
  }
  status.innerHTML = parts.map((part) => `<span>${esc(part)}</span>`).join(" ");
}

async function submitCreditExpenseFile(view, entry, revision = null) {
  try {
    const params = new URLSearchParams({ replace: String(revision !== null) });
    if (revision !== null) params.set("revision", revision);
    else if (entry.folder) params.set("skip_seen", "true");
    entry.result = await api(`/api/credit-card-expenses/import?${params}`, {
      method: "POST",
      body: entry.file,
      headers: { "Content-Type": "application/octet-stream" },
    });
    entry.status = entry.result.status;
    entry.file = null;
    return entry.result.month;
  } catch (error) {
    if (view !== creditExpensesView) return "";
    const code = error.code || (typeof error.detail === "string" ? error.detail : "");
    if (error.status === 409 && code === "expense_report_conflict" && error.detail?.revision != null) {
      entry.status = "conflict";
      entry.result = error.detail;
    } else {
      entry.status = "failed";
      entry.error = creditExpensesFileErrors[code] || (error.status === 403
        ? "Your permissions do not allow uploading statements."
        : "Could not upload the statement. Try again.");
      entry.retry = !creditExpensesFileErrors[code] && error.status !== 403;
      if (!entry.retry) entry.file = null;
    }
    return "";
  }
}

async function runCreditExpenseUploads(entries, revision = null, skipped = 0) {
  const view = creditExpensesView;
  if (view.busy || !canWrite()) return;
  view.busy = true;
  const progress = view.uploadProgress = { total: entries.length, done: entries.filter((entry) => !entry.file).length, skipped };
  const indices = new Map(view.uploads.map((entry, index) => [entry, index]));
  renderCreditExpensesUploads();
  let statementSaved = false;
  for (const entry of entries) {
    if (view !== creditExpensesView) return;
    if (!entry.file) continue;
    const index = indices.get(entry);
    entry.status = "uploading";
    updateCreditExpenseUploadRow(entry, index);
    const importedMonth = await submitCreditExpenseFile(view, entry, revision);
    if (view !== creditExpensesView) return;
    if (importedMonth) statementSaved = true;
    progress.done++;
    updateCreditExpenseUploadRow(entry, index);
    renderCreditExpensesUploadProgress();
  }
  if (view !== creditExpensesView) return;
  view.busy = false;
  renderCreditExpensesUploads();
  if (statementSaved) {
    if (view.loading) view.refreshAfterLoad = true;
    else await loadCreditExpenses();
  }
}

function updateCreditExpenseUploadRow(entry, index) {
  const row = $("creditExpensesUploadList").children[index];
  if (row) row.outerHTML = creditExpensesUploadContent(entry, index, true);
}

const creditExpensesModal = document.getElementById("creditCardExpensesModal");
creditExpensesModal?.addEventListener("change", (event) => {
  if (event.target.id === "creditExpensesFiles" || event.target.id === "creditExpensesFolder") {
    const folder = event.target.id === "creditExpensesFolder";
    const files = [...event.target.files];
    event.target.value = "";
    if ((!files.length && !folder) || creditExpensesView.busy || !canWrite()) return;
    const selected = folder ? files.filter((file) => /\.xlsx?$/i.test(file.name) && !file.name.startsWith("~$")) : files;
    const entries = selected.map((file) => {
      const code = file.size > creditExpensesFileLimit ? "expense_file_too_large"
        : !/\.xlsx?$/i.test(file.name) ? "expense_unsupported_format" : "";
      const name = (folder && file.webkitRelativePath) || file.name;
      return code
        ? { name, status: "failed", error: creditExpensesFileErrors[code] }
        : { name, file, folder, status: "queued" };
    });
    creditExpensesView.uploads = [...creditExpensesView.uploads.filter((entry) => entry.file), ...entries];
    void runCreditExpenseUploads(entries, null, files.length - selected.length);
  }
  if (event.target.id === "creditExpensesMonth") {
    if (closeCreditExpenseSearch()) renderCreditExpensesResults();
    closeCreditExpenseEditor();
    void loadCreditExpenses(event.target.value);
  }
  if (event.target.id === "creditExpensesBasis") {
    if (closeCreditExpenseSearch()) renderCreditExpensesResults();
    setCreditExpensesBasis(event.target.value);
    void loadCreditExpenses($("creditExpensesMonth").value);
  }
  if (event.target.id === "creditExpensesCategory") {
    creditExpensesView.category = event.target.value;
    creditExpensesView.page = 0;
    clearCreditExpenseComparisonFilters();
    renderCreditExpensesTransactions();
  }
});
creditExpensesModal?.addEventListener("click", async (event) => {
  if (event.target.closest("#creditExpensesReviewUploads")) {
    setCreditExpenseSection("uploads");
    document.querySelector('[data-expense-view="uploads"]').focus({ preventScroll: true });
  }
  if (event.target.closest("#creditExpensesChoose") && !creditExpensesView.busy && canWrite()) $("creditExpensesFiles").click();
  if (event.target.closest("#creditExpensesChooseFolder") && !creditExpensesView.busy && canWrite()) $("creditExpensesFolder").click();
  if (event.target.closest("#creditExpensesReload") && !creditExpensesView.loading) void loadCreditExpenses();
  const month = event.target.closest("[data-expense-month]");
  if (month) {
    closeCreditExpenseEditor();
    $("creditExpensesMonth").value = month.dataset.expenseMonth;
    $("creditExpensesMonth").focus({ preventScroll: true });
    void loadCreditExpenses(month.dataset.expenseMonth);
  }
  const category = event.target.closest("[data-expense-category]");
  if (category) {
    const filters = category.dataset;
    const view = creditExpensesView;
    closeCreditExpenseSearch();
    const cohort = filters.expenseCohort === "true" ? view.data.features?.cohort?.cards ?? null : null;
    const driver = view.data.features?.drivers?.[Number(filters.expenseDriverIndex)];
    const ids = filters.expenseDriverMonth === view.data.month ? driver?.current_ids : driver?.previous_ids;
    if (filters.expenseDriverMonth && filters.expenseDriverMonth !== view.data.month) {
      if (!await loadCreditExpenses(filters.expenseDriverMonth) || view !== creditExpensesView) return;
    }
    view.category = filters.expenseCategory;
    view.merchant = filters.expenseMerchant || "";
    view.exactMerchant = Boolean(filters.expenseMerchant);
    view.transactionScope = cohort;
    view.transactionCurrency = filters.expenseCurrency || "";
    view.transactionIds = ids ? new Set(ids) : null;
    view.page = 0;
    if (view.section === "transactions") renderCreditExpensesResults();
    else setCreditExpenseSection("transactions");
    $("creditExpensesCategory").focus();
    $("creditExpensesTransactions").scrollIntoView({ block: "nearest" });
  }
  const page = event.target.closest("[data-expense-page]");
  if (page) {
    creditExpensesView.page += Number(page.dataset.expensePage);
    renderCreditExpensesTransactions();
    if (page.disabled) $("creditExpensesTransactions").querySelector("[data-expense-page]:not(:disabled)")?.focus();
  }
  const action = event.target.closest("[data-expense-upload-action]");
  if (!action || creditExpensesView.busy || !canWrite()) return;
  const entry = creditExpensesView.uploads[Number(action.dataset.expenseUploadIndex)];
  if (!entry?.file) return;
  document.querySelector('[data-expense-view="uploads"]').focus({ preventScroll: true });
  if (action.dataset.expenseUploadAction === "keep") {
    entry.status = "kept";
    entry.file = null;
    renderCreditExpensesUploads();
  } else {
    const revision = action.dataset.expenseUploadAction === "replace" ? entry.result.revision : null;
    void runCreditExpenseUploads([entry], revision);
  }
});
