const creditExpenseSearchErrors = {
  expense_search_amount: "Enter valid signed amounts using the billing currency’s decimal places.",
  expense_search_amount_order: "The minimum amount must be at most the maximum.",
  expense_search_currency: "Choose a billing currency for an amount range.",
  expense_search_date: "Enter valid dates as dd/mm/yyyy, with the start on or before the end.",
};

function creditExpenseSearchRowMonth(row) {
  return (creditExpensesView.basis === "purchase" ? row.purchase_date : row.billing_date).slice(0, 7);
}

function creditExpenseHistorySearchPanel(data) {
  const search = creditExpensesView.historySearch;
  const draft = search.draft;
  const cardChoices = (data.features?.cards || []).map(({ issuer, card }) => {
    const { company, holder } = creditExpenseCardLabels(issuer, card);
    return [issuer + "/" + card, [company, bidiIsolate("••" + card, "ltr"), holder].filter(Boolean).join(" · ")];
  });
  const currencies = Object.keys(data.currency_digits || {}).sort().map(code => [code, currencyDisplayLabel(code)]);
  const filter = (label, name, type, attrs) => creditExpenseField(label,
    `<input name="${name}" type="${type}" ${attrs} value="${esc(draft[name] || "")}" />`);
  const select = (label, name, choices) => creditExpenseField(label,
    `<select name="${name}">${creditExpenseSelectOptions(choices, draft[name] || "")}</select>`);
  const form = `<form data-expense-search-form class="credit-expenses-controls">
    ${filter("Find merchant", "merchant", "search", 'maxlength="256" id="creditExpenseSearchMerchant"')}
    ${select("Credit card", "card", [["", t("All cards")], ...cardChoices])}
    ${select("Billing currency", "currency", [["", t("All billing currencies")], ...currencies])}
    ${filter("Minimum billed amount", "minimum", "text", 'maxlength="24" spellcheck="false" dir="ltr" aria-describedby="creditExpenseSearchAmountHint"')}
    ${filter("Maximum billed amount", "maximum", "text", 'maxlength="24" spellcheck="false" dir="ltr" aria-describedby="creditExpenseSearchAmountHint"')}
    ${select("Filter dates by", "basis", [["billing", t("Billing date")], ["purchase", t("Purchase date")]])}
    ${filter("From", "date_from", "text", 'class="date-field" inputmode="numeric" placeholder="dd/mm/yyyy" dir="ltr"')}
    ${filter("To", "date_to", "text", 'class="date-field" inputmode="numeric" placeholder="dd/mm/yyyy" dir="ltr"')}
    <button type="submit">${esc(t("Search"))}</button>
  </form><p class="credit-expenses-muted" id="creditExpenseSearchAmountHint">${esc(t("Enter credits as negative amounts."))}</p>
  <div data-expense-search-output>${creditExpenseSearchOutput(search)}</div>`;
  return creditExpenseSection("Search all statements", form, creditExpenseButton("Back to selected month", "data-expense-search-close"));
}

function creditExpenseSearchOutput(search) {
  const status = (label) => `<p class="credit-expenses-muted" role="status">${esc(label)}</p>`;
  if (search.loading) return status(t("Searching saved statements…"));
  if (search.error) return status(t(search.error)) + (search.retry
    ? creditExpenseButton("Retry", "data-expense-search-retry") : "");
  const result = search.result;
  if (!result) return "";
  if (!result.total) return status(t("No transactions match these filters."));
  const rows = result.transactions.map((row, index) => [
    `<bdi>${esc(row.merchant)}</bdi>`, creditExpenseDate(row.purchase_date), creditExpenseDate(row.billing_date),
    creditExpensesCard(row.issuer, row.card), creditExpensesCurrencyValues([row]),
    `<button type="button" class="secondary compact-button" data-expense-search-row="${index}">${esc(
      creditExpensesText("Open {month}", { month: creditExpensesMonthName(creditExpenseSearchRowMonth(row)) })
    )}</button>`,
  ]);
  const first = result.page * result.page_size;
  let content = status(creditExpensesText("Showing {start}–{end} of {total} transactions", {
    start: fmt(first + 1, 0), end: fmt(first + rows.length, 0), total: fmt(result.total, 0),
  }));
  content += creditExpensesTable("Card transactions",
    ["Merchant", "Purchase date", "Billing date", "Credit card", "Billed amount", "Actions"], rows, true);
  if (result.total > result.page_size) {
    content += `<div class="credit-expenses-pagination">
      ${creditExpenseButton("Previous page", `data-expense-search-page="-1" ${first === 0 ? "disabled" : ""}`)}
      ${creditExpenseButton("Next page", `data-expense-search-page="1" ${first + rows.length >= result.total ? "disabled" : ""}`)}
    </div>`;
  }
  return content;
}

function updateCreditExpenseSearchOutput(search) {
  const node = document.querySelector("[data-expense-search-output]");
  if (node && search === creditExpensesView.historySearch && search.open) node.innerHTML = creditExpenseSearchOutput(search);
}

function creditExpenseSearchPayload(draft) {
  const [issuer = "", card = ""] = (draft.card || "").split("/");
  const payload = { ...draft, issuer, card };
  for (const key of ["date_from", "date_to"]) {
    payload[key] = parseDateInput(draft[key]);
    if (draft[key] && !payload[key]) throw new Error("expense_search_date");
  }
  if (payload.date_from && payload.date_to && payload.date_from > payload.date_to) throw new Error("expense_search_date");
  if ((payload.minimum || payload.maximum) && !payload.currency) throw new Error("expense_search_currency");
  return payload;
}

async function runCreditExpenseSearch(search, page, payload) {
  search.controller?.abort();
  search.openingRow?.abort();
  search.openingRow = null;
  const controller = new AbortController();
  search.controller = controller;
  search.error = "";
  search.retry = false;
  search.loading = true;
  search.result = null;
  updateCreditExpenseSearchOutput(search);
  try {
    const criteria = payload || creditExpenseSearchPayload(search.draft);
    search.applied = criteria;
    search.page = page;
    const result = await api("/api/credit-card-expenses/search", {
      method: "POST", signal: controller.signal, body: JSON.stringify({ ...criteria, page }),
    });
    if (!controller.signal.aborted) search.result = result;
  } catch (error) {
    if (controller.signal.aborted) return;
    search.error = creditExpenseSearchErrors[error.detail || error.message] || "Could not search saved statements. Try again.";
    search.retry = !creditExpenseSearchErrors[error.detail || error.message] && !!search.applied;
  } finally {
    if (search.controller === controller) {
      search.loading = false;
      updateCreditExpenseSearchOutput(search);
    }
  }
}

async function openCreditExpenseSearchRow(search, row) {
  const view = creditExpensesView;
  search.openingRow?.abort();
  const operation = new AbortController();
  search.openingRow = operation;
  const loaded = await loadCreditExpenses(creditExpenseSearchRowMonth(row), operation.signal);
  if (!search.open || search.openingRow !== operation || view !== creditExpensesView || !loaded) return;
  if (!view.data.transactions.some(item => item.id === row.id)) {
    search.error = "This transaction changed. Search again.";
    search.retry = true;
    updateCreditExpenseSearchOutput(search);
    return;
  }
  closeCreditExpenseSearch();
  clearCreditExpenseComparisonFilters();
  view.merchant = "";
  view.exactMerchant = false;
  view.category = "";
  view.transactionIds = new Set([row.id]);
  view.page = 0;
  renderCreditExpensesResults();
  $("creditExpensesMerchant")?.focus({ preventScroll: true });
}

function syncCreditExpenseSearchDraft(event) {
  const form = event.target.closest("[data-expense-search-form]");
  if (form) creditExpensesView.historySearch.draft = Object.fromEntries(new FormData(form));
}
creditExpensesModal?.addEventListener("input", syncCreditExpenseSearchDraft);
creditExpensesModal?.addEventListener("change", syncCreditExpenseSearchDraft);
creditExpensesModal?.addEventListener("submit", (event) => {
  const form = event.target.closest("[data-expense-search-form]");
  if (!form) return;
  event.preventDefault();
  const search = creditExpensesView.historySearch;
  search.draft = Object.fromEntries(new FormData(form));
  void runCreditExpenseSearch(search, 0);
});

creditExpensesModal?.addEventListener("click", async (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  const view = creditExpensesView;
  if (button.hasAttribute("data-expense-search-open")) {
    closeCreditExpenseEditor();
    const search = view.historySearch ||= { draft: { basis: view.basis } };
    search.open = true;
    renderCreditExpensesResults();
    $("creditExpenseSearchMerchant")?.focus({ preventScroll: true });
    void runCreditExpenseSearch(search, 0);
    return;
  }
  const search = view.historySearch;
  if (!search?.open) return;
  if (button.hasAttribute("data-expense-search-close")) {
    closeCreditExpenseSearch();
    renderCreditExpensesResults();
    document.querySelector("[data-expense-search-open]")?.focus({ preventScroll: true });
  } else if (button.hasAttribute("data-expense-search-row")) {
    const row = search.result?.transactions[Number(button.dataset.expenseSearchRow)];
    if (row) await openCreditExpenseSearchRow(search, row);
  } else if (button.hasAttribute("data-expense-search-page")) {
    const step = Number(button.dataset.expenseSearchPage);
    await runCreditExpenseSearch(search, search.result.page + step, search.applied);
    if (search.open && document.activeElement === document.body) {
      (document.querySelector(`[data-expense-search-page="${step}"]:not(:disabled)`)
        || document.querySelector("[data-expense-search-page]:not(:disabled), [data-expense-search-retry]"))?.focus({ preventScroll: true });
    }
  } else if (button.hasAttribute("data-expense-search-retry") || button.id === "creditExpensesReload") {
    void runCreditExpenseSearch(search, search.page || 0, search.applied);
  }
});
