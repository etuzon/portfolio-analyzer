const creditExpenseReviewReasons = {
  uncategorized: "Uncategorized",
  unusual: "Unusual amount",
  duplicate: "Possible duplicate",
  unmatched_credit: "Unmatched credit",
};

const creditExpenseSubscriptionStatuses = {
  new: "New recurring charge",
  increased: "Price increased",
  steady: "Observed recurring charge",
  missing: "Missing from statement",
  awaiting: "Waiting for statement",
};

function creditExpenseButton(label, attributes, prominent = false) {
  return `<button class="${prominent ? "" : "secondary "}compact-button" type="button" ${attributes}>${esc(t(label))}</button>`;
}

function creditExpenseBlank(label) {
  return `<p class="credit-expenses-empty">${esc(t(label))}</p>`;
}

function creditExpenseSection(title, content, extra = "") {
  return `<section class="credit-expenses-section credit-expenses-panel">
    <div class="credit-expenses-section-head"><h3>${esc(t(title))}</h3>${extra}</div>${content}
  </section>`;
}

function setCreditExpenseSection(section) {
  const view = creditExpensesView;
  if (view.section === section) return;
  const specialSections = ["cards", "companies", "standing_orders", "uploads"];
  const refreshToolbar = specialSections.includes(view.section) || specialSections.includes(section);
  closeCreditExpenseEditor();
  closeCreditExpenseSearch();
  view.section = section;
  if (refreshToolbar) {
    creditExpenseShowStatus("");
    renderCreditExpensesLoad();
    renderCreditExpensesUploads();
  }
  renderCreditExpensesResults();
}

function creditExpenseLocation(data) {
  return data.basis || creditExpensesView.basis;
}

function creditExpenseTransactionsPanel(data) {
  const view = creditExpensesView;
  if (view.historySearch?.open) return creditExpenseHistorySearchPanel(data);
  const categories = [...new Set(data.transactions.map((row) => row.category))]
    .sort((a, b) => creditExpensesCategory(a).localeCompare(creditExpensesCategory(b), creditExpensesLocale()));
  return `<section id="creditExpensesTransactions" class="credit-expenses-section credit-expenses-panel" aria-labelledby="creditExpensesTransactionsTitle">
      <div class="credit-expenses-section-head">
        <h3 id="creditExpensesTransactionsTitle">${esc(t("Card transactions"))}</h3>
        <div class="credit-expenses-controls">
          ${typeof creditExpenseHistorySearchPanel === "function" ? creditExpenseButton("Search all statements", "data-expense-search-open") : ""}
          <label class="field"><span>${esc(t("Find merchant"))}</span>
            <input id="creditExpensesMerchant" type="search" value="${esc(view.merchant)}" />
          </label>
          <label class="field"><span>${esc(t("Category"))}</span>
            <select id="creditExpensesCategory"><option value="">${esc(t("All spending categories"))}</option>
              ${categories.map((category) => `<option value="${esc(category)}"${view.category === category ? " selected" : ""}>${esc(creditExpensesCategory(category))}</option>`).join("")}
            </select>
          </label>
        </div>
      </div>
      <div class="credit-expenses-controls" data-expense-filter-note hidden>
        <span class="credit-expenses-muted">${esc(t("Showing selected transactions."))}</span>
        ${creditExpenseButton("Clear transaction selection", "data-expense-clear-scope")}
      </div>
      <p class="credit-expenses-muted" role="status" data-expense-transaction-count></p>
      <div data-expense-transaction-table></div>
      <div class="credit-expenses-pagination" data-expense-pagination>
        <button class="secondary compact-button" type="button" data-expense-page="-1">${esc(t("Previous page"))}</button>
        <button class="secondary compact-button" type="button" data-expense-page="1">${esc(t("Next page"))}</button>
      </div>
    </section>${creditExpenseRulePanel(data)}${creditExpenseExpectedRefunds(data)}`;
}

function creditExpenseTransactionActions(row) {
  if (!row.id) return "";
  return `<div class="credit-expenses-actions">
    ${creditExpenseButton("Edit category", `data-expense-edit="category" data-expense-id="${esc(row.id)}"`)}
    ${row.amount_minor === 0 ? "" : creditExpenseButton(row.amount_minor < 0 ? "Match credit" : "Track reimbursement", `data-expense-edit="${row.amount_minor < 0 ? "refund" : "expect_refund"}" data-expense-id="${esc(row.id)}"`)}
  </div>`;
}

function creditExpenseRulePanel(data) {
  const rows = (data.features?.rules || []).map((row) => [
    `<bdi>${esc(row.merchant)}</bdi>`,
    esc(creditExpensesCategory(row.category)),
    esc(t(row.apply_history ? "History and future uploads" : "Future uploads")),
    ...(canWrite() ? [creditExpenseButton("Remove rule", `data-expense-remove-rule="${esc(row.id)}"`)] : []),
  ]);
  return creditExpenseSection("Category rules", rows.length
    ? creditExpensesTable("Category rules", ["Merchant", "Category", "Applies to", ...(canWrite() ? ["Actions"] : [])], rows)
    : creditExpenseBlank("Edit a transaction category to create a rule for the merchant."));
}

function creditExpenseExpectedRefunds(data) {
  const rows = (data.features?.expected_refunds || []).map((row) => [
    `<bdi>${esc(row.merchant)}</bdi>`,
    creditExpensesCurrencyValues([row]),
    creditExpensesCurrencyValues([row], "remaining_minor"),
    esc(t(row.matched_id ? row.remaining_minor ? "Partially matched" : "Credit matched" : "Awaiting reimbursement")),
    ...(canWrite() ? [creditExpenseButton("Stop tracking", `data-expense-unexpect="${esc(row.id)}"`)] : []),
  ]);
  return creditExpenseSection("Expected reimbursements", rows.length
    ? creditExpensesTable("Expected reimbursements", ["Merchant", "Expected amount", "Still expected", "Status", ...(canWrite() ? ["Actions"] : [])], rows)
    : creditExpenseBlank("No reimbursements tracked."));
}

const creditExpenseBreakdownLabels = {
  purchases_minor: "Purchases and charges",
  credits_minor: "Posted credits",
  amount_minor: "Net spending",
};

function creditExpenseBreakdown(row) {
  if (!Number.isFinite(row.purchases_minor) || !Number.isFinite(row.credits_minor)) return "";
  const currency = row.currency;
  const currencyName = currencyDisplayLabel(currency);
  const amounts = Object.entries(creditExpenseBreakdownLabels).map(([field, label]) => {
    const money = creditExpensesCurrencyValues([row], field);
    const name = creditExpensesText("View {group} transactions in {currency}", { group: t(label), currency: currencyName });
    const amount = field === "amount_minor" || row[field] !== 0
      ? `<button type="button" class="credit-expenses-text-button" aria-label="${esc(name)}" data-expense-breakdown="${field}" data-expense-currency="${esc(currency)}">${money}</button>`
      : money;
    return `<div><dt>${esc(t(label))}</dt><dd>${amount}</dd></div>`;
  }).join("");
  return `<details class="credit-expenses-breakdown" data-breakdown-currency="${esc(currency)}"${creditExpensesView.expandedCurrencies?.has(currency) ? " open" : ""}>
    <summary>${esc(t("Purchases and credits"))} · <bdi>${esc(currencyName)}</bdi></summary>
    <dl>${amounts}</dl>
  </details>`;
}

function creditExpenseHeadlineCoverage(data) {
  const coverage = data.features?.coverage;
  if (!coverage) return "";
  const purchase = creditExpenseLocation(data) === "purchase";
  const missing = (data.features.cards || []).filter((row) => row.expected && !row.present);
  const count = coverage.expected ? creditExpensesText("{present} of {expected} expected statements reconciled", {
    present: fmt(coverage.present, 0), expected: fmt(coverage.expected, 0),
  }) : t("No monthly statements expected");
  return `${purchase ? `<small>${esc(t("Purchase months reflect charges posted in uploaded statements so far. More charges may arrive later."))}</small>` : ""}
    <small class="credit-expenses-coverage-count">${purchase ? esc(t("Billing month")) + " · " : ""}${esc(count)}</small>
    ${missing.length ? `<small>${esc(t("Missing statements"))} · ${missing.map((row) => creditExpensesCard(row.issuer, row.card)).join(" · ")}</small>` : ""}`;
}

function creditExpenseSummary(data) {
  const cohort = data.features?.cohort;
  const matched = !data.comparable && cohort?.comparable;
  const comparison = matched ? cohort.totals : data.totals;
  const shared = matched ? cohort.cards.map((row) => {
    const currencies = row.currencies.map((code) => `<bdi>${esc(currencyDisplayLabel(code))}</bdi>`).join(", ");
    return `${creditExpensesCard(row.issuer, row.card)} (${currencies})`;
  }).join(" · ") : "";
  const noComparison = !matched && !data.comparable
    ? t(data.months.includes(data.previous_month) ? "No matching cards and currencies in the two months." : "No previous month available.")
    : "";
  return `<div class="credit-expenses-totals">
    <div><span>${esc(t("Net card spending"))}</span><strong>${creditExpensesCurrencyValues(data.totals)}</strong>
      <small>${esc(creditExpensesMonthName(data.month))}</small>${creditExpenseHeadlineCoverage(data)}${data.totals.map(creditExpenseBreakdown).join("")}</div>
    <div><span>${esc(t(matched ? "Previous month on matching cards" : "Previous month’s card spending"))}</span><strong>${creditExpensesCurrencyValues(comparison, "previous_minor")}</strong>
      <small>${esc(creditExpensesMonthName(data.previous_month))}</small></div>
    <div><span>${esc(t(matched ? "Change on matching cards" : "Change in card spending"))}</span><strong>${creditExpensesCurrencyValues(comparison, "change_minor", true)}</strong>
      ${matched ? `<small>${esc(t("This month on matching cards"))} · ${creditExpensesCurrencyValues(comparison)}</small><small>${shared}</small>` : ""}
      ${noComparison ? `<small>${esc(noComparison)}</small>` : ""}</div>
  </div>`;
}

function creditExpenseCoverage(data) {
  const purchase = creditExpenseLocation(data) === "purchase";
  const coverage = data.features?.coverage;
  const rows = (data.features?.cards || []).map((row) => {
    const label = row.present ? "Reconciled" : row.expected ? "Statement missing" : "Optional card";
    return [
      creditExpensesCard(row.issuer, row.card),
      `<span class="credit-expenses-pill${row.present ? " is-good" : row.expected ? " is-attention" : ""}">${esc(t(label))}</span>`,
      esc(t(row.expected ? "Expected" : "Optional card")),
      ...(!purchase && canWrite() ? [
        creditExpenseButton(row.expected ? "Make optional" : "Expect monthly", `data-expense-expect-card="${String(!row.expected)}" data-issuer="${esc(row.issuer)}" data-card="${esc(row.card)}"`),
      ] : []),
    ];
  });
  const content = `${purchase
    ? `<p class="credit-expenses-muted">${esc(t("This checklist uses the selected billing month. Switch to Billing month to manage expected statements."))}</p>`
    : coverage
      ? `<p class="credit-expenses-coverage-count">${esc(creditExpensesText("{present} of {expected} expected statements reconciled", { present: fmt(coverage.present, 0), expected: fmt(coverage.expected, 0) }))}</p>`
      : ""}${rows.length ? creditExpensesTable("Upload checklist", ["Credit card", "Status", "Monthly upload", ...(!purchase && canWrite() ? ["Actions"] : [])], rows) : creditExpenseBlank("Upload a statement to start the card checklist.")}`;
  return creditExpenseSection("Upload checklist", content, !purchase && canWrite()
    ? creditExpenseButton("Add expected card", 'data-expense-edit="card"')
    : "");
}

function creditExpenseDrivers(data) {
  const items = data.features?.drivers || [];
  const view = creditExpensesView;
  const detail = items.length > 7;
  const included = data.features?.cohort?.cards || [];
  const scope = !data.comparable && data.features?.cohort?.comparable
    ? `<p class="credit-expenses-muted">${esc(t("Changes use the cards and currencies present in both months."))} ${included.map((row) => creditExpensesCard(row.issuer, row.card)).join(" · ")}</p>`
    : "";
  const editable = canWrite();
  const rows = (view.showAllDrivers ? items : items.slice(0, 7)).map((item, index) => [
    `<bdi>${esc(item.merchant || creditExpensesCategory(item.category))}</bdi>`,
    esc(creditExpensesCategory(item.category)),
    creditExpenseDriverAmount(data, item, index, "amount_minor", data.month),
    creditExpenseDriverAmount(data, item, index, "previous_minor", data.previous_month),
    creditExpensesCurrencyValues([item], "change_minor", true)
      + (item.credit_change_minor ? `<small class="credit-expenses-credit-impact">${esc(t("Credit impact"))} ${creditExpensesCurrencyValues([item], "credit_change_minor", true)}</small>` : ""),
    ...(editable ? [item.current_ids?.length || item.previous_transactions?.length
      ? creditExpenseButton("Edit category", `data-expense-edit="driver_category" data-expense-driver-index="${index}" aria-label="${esc(creditExpensesText("Edit category for {merchant}", { merchant: item.merchant }))}"`)
      : "—"] : []),
  ]);
  const details = rows.length ? creditExpensesTable("What changed",
    ["Merchant", "Category", "Selected month", "Previous month", "Change", ...(editable ? ["Actions"] : [])], rows) :
    creditExpenseBlank(data.comparable || data.features?.cohort?.comparable
      ? "No meaningful changes in this comparison."
      : "Upload comparable statements for the previous month to see the spending changes.");
  return creditExpenseSection("What changed", scope + details, detail
    ? creditExpenseButton(view.showAllDrivers ? "Show largest changes" : "Show all changes", "data-expense-drivers-toggle")
    : "");
}

function creditExpenseDriverTransactions(data, item) {
  const currentIds = new Set(item.current_ids);
  const current = data.transactions.filter((row) => currentIds.has(row.id))
    .map((row) => ({ ...row, comparisonMonth: data.month }));
  const previous = (item.previous_transactions || []).map((row) => ({
    ...row, comparisonMonth: data.previous_month, merchant: item.merchant, category: item.category, currency: item.currency,
  }));
  return [...current, ...previous];
}

function creditExpenseDriverTransactionLabel(row) {
  const { company } = creditExpenseCardLabels(row.issuer, row.card);
  return [
    creditExpensesMonthName(row.comparisonMonth), bidiIsolate(formatDate(row.purchase_date), "ltr"),
    company, bidiIsolate(`••${row.card}`, "ltr"), creditExpensesMoney(row.amount_minor, row.currency),
  ].join(" · ");
}

function creditExpenseDriverAmount(data, item, index, field, month) {
  const value = creditExpensesCurrencyValues([item], field);
  const ids = field === "amount_minor" ? item.current_ids : item.previous_ids;
  const canOpen = ids ? ids.length : item[field] !== 0 || (field === "amount_minor" && data.transactions.some((row) => row.merchant === item.merchant && row.category === item.category && row.currency === item.currency));
  if (!month || !canOpen) return value;
  const name = creditExpensesText("View {merchant} in {month}", { merchant: item.merchant, month: creditExpensesMonthName(month) });
  return `<button type="button" class="credit-expenses-text-button" aria-label="${esc(name)}" data-expense-driver-index="${index}" data-expense-driver-month="${esc(month)}" data-expense-cohort="true" data-expense-currency="${esc(item.currency)}" data-expense-category="${esc(item.category)}" data-expense-merchant="${esc(item.merchant || "")}">${value}</button>`;
}

function creditExpenseDuplicateCharge(row, label) {
  return `<div class="credit-expenses-evidence-charge"><strong>${esc(t(label))}</strong><bdi>${esc(row.merchant)}</bdi>
    <dl>
      <div><dt>${esc(t("Billed amount"))}</dt><dd>${creditExpensesCurrencyValues([row])}</dd></div>
      <div><dt>${esc(t("Credit card"))}</dt><dd>${creditExpensesCard(row.issuer, row.card)}</dd></div>
      <div><dt>${esc(t("Purchase date"))}</dt><dd>${creditExpenseDate(row.purchase_date)}</dd></div>
      <div><dt>${esc(t("Billing date"))}</dt><dd>${creditExpenseDate(row.billing_date)}</dd></div>
    </dl></div>`;
}

function creditExpenseReviewEvidence(row, reasons, duplicates) {
  const labels = reasons.map((reason) => esc(t(creditExpenseReviewReasons[reason] || "Review suggested")));
  if (row.reviewed) labels.unshift(esc(t("Reviewed")));
  let evidence = labels.join(" · ");
  if (reasons.includes("unusual") && Number.isFinite(row.usual_amount_minor)) {
    const money = creditExpensesMoney(row.usual_amount_minor, row.currency);
    const usual = Number.isInteger(row.usual_amount_minor) ? money : creditExpensesText("About {amount}", { amount: money });
    evidence += `<span class="credit-expenses-evidence-note">${esc(t("Usual charge"))} · <bdi>${esc(usual)}</bdi></span>`;
    if (row.usual_sample_count) evidence += `<small class="credit-expenses-evidence-note">${esc(creditExpensesText("Median of {count} earlier charges", { count: fmt(row.usual_sample_count, 0) }))}</small>`;
  }
  if (reasons.includes("duplicate") && duplicates?.length > 1) {
    const other = duplicates[0].id === row.id ? duplicates[1] : duplicates[0];
    const count = creditExpensesText("{count} matching charges", { count: fmt(duplicates.length, 0) });
    evidence += `<details class="credit-expenses-duplicate" data-duplicate-charge="${esc(row.id)}"${creditExpensesView.expandedDuplicates?.has(row.id) ? " open" : ""}>
      <summary>${esc(t("Compare charges"))}</summary><div class="credit-expenses-evidence-pair">
      ${creditExpenseDuplicateCharge(row, "This charge")}${creditExpenseDuplicateCharge(other, "Other charge")}</div>
      ${duplicates.length > 2 ? `<button type="button" class="credit-expenses-text-button" data-expense-duplicates="${esc(row.duplicate_group)}">${esc(count)}</button>` : ""}</details>`;
  }
  return evidence;
}

function creditExpenseReviewQueue(data) {
  const byId = new Map(data.transactions.map((row) => [row.id, row]));
  const duplicates = new Map();
  for (const row of data.transactions) {
    if (!row.duplicate_group) continue;
    if (!duplicates.has(row.duplicate_group)) duplicates.set(row.duplicate_group, []);
    duplicates.get(row.duplicate_group).push(row);
  }
  const pending = (data.features?.review || []).filter((item) => byId.has(item.id));
  const reviewed = data.transactions.filter((item) => item.reviewed);
  const view = creditExpensesView;
  const records = view.showReviewed ? reviewed.map((row) => ({ id: row.id, reasons: row.review_reasons || [] })) : pending;
  for (const id of view.reviewSelection) {
    if (!records.some((item) => item.id === id)) view.reviewSelection.delete(id);
  }
  const pages = Math.max(1, Math.ceil(records.length / creditExpensesPageSize));
  view.reviewPage = Math.max(0, Math.min(view.reviewPage || 0, pages - 1));
  const rows = records.slice(view.reviewPage * creditExpensesPageSize, (view.reviewPage + 1) * creditExpensesPageSize).map((item) => {
    const row = byId.get(item.id);
    return [
      `<bdi>${esc(row.merchant)}</bdi>`,
      `<bdi dir="ltr">${esc(formatDate(row.purchase_date))}</bdi>`,
      creditExpensesCurrencyValues([row]),
      creditExpenseReviewEvidence(row, item.reasons, duplicates.get(row.duplicate_group)),
      ...(canWrite() ? [
        `<div class="credit-expenses-actions">
          <input type="checkbox" aria-label="${esc(creditExpensesText("Select {merchant} for review", { merchant: row.merchant }))}" data-expense-select-review="${esc(row.id)}"${view.reviewSelection.has(row.id) ? " checked" : ""} />
          ${view.showReviewed ? "" : creditExpenseTransactionActions(row)}
        </div>`,
      ] : []),
    ];
  });
  const actions = `<div class="credit-expenses-controls">
    ${creditExpenseButton(view.showReviewed ? "Show pending review" : "Show reviewed", "data-expense-reviewed-toggle")}
    ${canWrite() ? `<button type="button" class="secondary compact-button" data-expense-save-review ${view.reviewSelection.size ? "" : "disabled"}>${esc(t(view.showReviewed ? "Reopen selected" : "Mark selected reviewed"))}</button>` : ""}
  </div>`;
  const pager = pages > 1 ? `<div class="credit-expenses-pagination">
    ${creditExpenseButton("Previous page", `data-expense-review-page="-1" ${view.reviewPage === 0 ? "disabled" : ""}`)}
    ${creditExpenseButton("Next page", `data-expense-review-page="1" ${view.reviewPage + 1 === pages ? "disabled" : ""}`)}
  </div>` : "";
  return creditExpenseSection("Review queue", rows.length ? `<div class="credit-expenses-review-list">${creditExpensesTable("Review queue", ["Merchant", "Purchase date", "Net billed", "Review reason", ...(canWrite() ? ["Actions"] : [])], rows)}</div>` + pager
    : creditExpenseBlank(view.showReviewed ? "No reviewed transactions for this month." : "No transactions waiting for review."), actions);
}

function creditExpenseRevisionPreview(changes) {
  if (!changes) return "";
  const values = { added: fmt(changes.added, 0), removed: fmt(changes.removed, 0), changed: fmt(changes.changed, 0) };
  return `<div class="credit-expenses-correction">
    <p>${esc(creditExpensesText("{added} added, {removed} removed, {changed} changed", values))}</p>
    ${creditExpensesTable("Statement change", ["Current total", "Replacement total", "Change"], (changes.totals || []).map((row) => [
      creditExpensesCurrencyValues([row], "previous_minor", false, changes.currency_digits),
      creditExpensesCurrencyValues([row], "amount_minor", false, changes.currency_digits),
      creditExpensesCurrencyValues([row], "change_minor", true, changes.currency_digits),
    ]))}
  </div>`;
}

function creditExpenseRevisionPanel(data) {
  const rows = data.reports.map((row) => [
    creditExpensesCard(row.issuer, row.card), esc(creditExpensesMonthName(row.month)), esc(fmt(row.transaction_count, 0)),
    ...(canWrite() ? [row.can_restore
      ? creditExpenseButton("Restore earlier version", `data-expense-restore="${esc(row.revision)}" data-issuer="${esc(row.issuer)}" data-card="${esc(row.card)}" data-month="${esc(row.month)}"`)
      : "—"] : []),
  ]);
  if (!rows.length) return "";
  return `<details class="credit-expenses-section credit-expenses-panel"><summary>${esc(t("Saved statements"))}</summary>
    ${creditExpensesTable("Saved statements", ["Credit card", "Billing month", "Transaction count", ...(canWrite() ? ["Actions"] : [])], rows)}
  </details>`;
}

function creditExpenseMonthlyTotals(data) {
  const month = data.features?.bank_bill_month || data.month;
  const digits = data.features?.bank_bill_currency_digits;
  const rows = (data.features?.monthly_expense_totals || []).map((row) => [
    `<bdi>${esc(row.currency)}</bdi>`,
    `<strong>${creditExpensesCurrencyValues([row], "amount_minor", false, digits)}</strong>`,
    creditExpensesCurrencyValues([row], "card_minor", false, digits),
    creditExpensesCurrencyValues([row], "bank_bill_minor", false, digits),
  ]);
  return creditExpenseSection("Monthly expense total",
    `<p class="credit-expenses-muted">${esc(creditExpensesMonthName(month))}</p>`
    + (rows.length ? `<div class="credit-expenses-monthly-total-table">${creditExpensesTable("Monthly expense total",
      ["Currency", "Total tracked expenses", "Net card spending", "Planned standing orders"], rows)}</div>`
      + `<p class="credit-expenses-muted">${esc(t("Totals use uploaded card charges and planned standing orders for this month."))}</p>`
      : creditExpenseBlank("No card charges or standing orders for this month.")));
}

function creditExpenseReviewPanel(data) {
  return `${creditExpenseMonthlyTotals(data)}${creditExpenseSummary(data)}
    <div class="credit-expenses-overview-grid">${creditExpenseDrivers(data)}${creditExpenseCoverage(data)}</div>
    ${creditExpenseReviewQueue(data)}
    ${creditExpenseRevisionPanel(data)}`;
}

function creditExpenseSelectOptions(items, selected) {
  return items.map(([value, label]) => `<option value="${esc(value)}"${String(value) === String(selected) ? " selected" : ""}>${esc(label)}</option>`).join("");
}

function creditExpenseField(label, control) {
  return `<label class="field"><span>${esc(t(label))}</span>${control}</label>`;
}

function creditExpenseTrendBreakdown(period, group, matched, cohort) {
  if (!group) return [];
  if (group.field !== "cards") return period[matched ? `matched_${group.field}` : group.field] || [];
  return (period.cards || []).filter((row) => !matched || cohort.some((card) =>
    card.issuer === row.issuer && card.card === row.card && card.currencies.includes(row.currency)));
}

function creditExpenseChartValues(points, currency) {
  const limit = points.reduce((largest, point) => Math.max(largest, Math.abs(point?.amount_minor ?? 0)), 1);
  const maxima = new Map([[currency, limit]]);
  return points.map((point) => point ? `<span class="credit-expenses-chart-value${point.amount_minor < 0 ? " is-credit" : point.amount_minor === 0 ? " is-zero" : ""}">
    ${creditExpensesBars(point, maxima)}${creditExpensesCurrencyValues([point])}
  </span>` : "—");
}

function creditExpenseTrendTable(data) {
  const view = creditExpensesView;
  const trend = [...(data.features?.trend || data.history.slice(0, view.period))].reverse();
  const groups = {
    category: { field: "categories", name: "Category", title: "Spending by category", key: (row) => row.category, label: (row) => creditExpensesCategory(row.category) },
    merchant: { field: "merchants", name: "Merchant", title: "Spending by merchant", key: (row) => row.merchant, label: (row) => row.merchant },
    card: { field: "cards", name: "Credit card", title: "Spending by card", key: (row) => `${row.issuer}/${row.card}`, label: (row) => {
      const { company, holder } = creditExpenseCardLabels(row.issuer, row.card);
      return [company, bidiIsolate(`••${row.card}`, "ltr"), holder].filter(Boolean).join(" · ");
    } },
  };
  const group = groups[view.trendGroup];
  const cohort = data.features?.trend_cards || [];
  const matched = view.scope === "matched";
  const totalField = matched ? "matched_totals" : "totals";
  const currencies = [...new Set(trend.flatMap((period) => (period[totalField] || []).map((row) => row.currency)))].sort();
  const currency = currencies.includes(view.trendCurrency) ? view.trendCurrency : currencies.includes("ILS") ? "ILS" : currencies[0];
  const periods = trend.map((period) => ({
    ...period,
    total: period[totalField]?.find((row) => row.currency === currency),
    breakdown: creditExpenseTrendBreakdown(period, group, matched, cohort).filter((row) => row.currency === currency),
  }));
  const choices = group ? [...new Map(periods.flatMap((period) =>
    period.breakdown.map((row) => [group.key(row), group.label(row)]))).entries()]
    .sort((a, b) => a[1].localeCompare(b[1], creditExpensesLocale())) : [];
  const item = choices.some(([key]) => key === view.trendItem) ? view.trendItem : "";
  const control = (label, name, options, selected) =>
    creditExpenseField(label, `<select data-expense-trend="${name}">${creditExpenseSelectOptions(options, selected)}</select>`);
  const controls = `<div class="credit-expenses-controls">
    ${control("Trend period", "period", [3, 6, 12].map((value) => [value, creditExpensesText("{count} months", { count: fmt(value, 0) })]), view.period)}
    ${control("Group spending by", "trendGroup", [["total", t("Total")], ...Object.entries(groups).map(([key, value]) => [key, t(value.name)])], view.trendGroup)}
    ${group ? control(group.name, "trendItem", [["", t("All spending")], ...choices], item) : ""}
    ${control("Card coverage", "scope", [["matched", t("Matching cards")], ["reported", t("All reported charges")]], view.scope)}
    ${currencies.length ? control("Currency", "trendCurrency", currencies.map((code) => [code, currencyDisplayLabel(code)]), currency) : ""}
  </div>`;
  const points = periods.map((period) => {
    if (!item) return period.total;
    const value = period.breakdown.find((row) => group.key(row) === item);
    if (value || !period.total || group.field === "cards") return value;
    return { currency, amount_minor: 0 };
  });
  const values = creditExpenseChartValues(points, currency);
  const rows = periods.map((period, index) => [
    `<button type="button" class="credit-expenses-text-button" data-expense-month="${esc(period.month)}"${period.available === false ? " disabled" : ""}>${esc(creditExpensesMonthName(period.month))}</button>`,
    values[index],
    esc(t(period.available === false ? "No uploaded data" : period.coverage_complete ? "Complete" : "Partial coverage")),
  ]);
  const scopeNote = matched
    ? cohort.length
      ? `<p class="credit-expenses-muted">${esc(t("Matching cards and billing currencies across uploaded months."))} ${cohort.map((card) => creditExpensesCard(card.issuer, card.card)).join(" · ")}</p>`
      : `<p class="credit-expenses-muted">${esc(t("No matching card coverage in this period. Try All reported charges."))}</p>`
    : `<p class="credit-expenses-muted">${esc(t("Totals include every reported card. Card coverage can vary by month."))}</p>`;
  const monthly = rows.length
    ? creditExpensesTable("Monthly net spending", ["Month", "Net spending", "Statement coverage"], rows)
    : creditExpenseBlank("Upload more statements to see spending trends.");
  const selectedMonth = periods.find((period) => period.month === data.month);
  const breakdown = group && selectedMonth && [...selectedMonth.breakdown].sort((a, b) => Math.abs(b.amount_minor) - Math.abs(a.amount_minor));
  const detail = breakdown?.length ? creditExpenseSection(group.title,
    `<p class="credit-expenses-muted">${esc(creditExpensesMonthName(data.month))} · <bdi>${esc(currencyDisplayLabel(currency))}</bdi></p>`
    + creditExpensesTable(group.title, [group.name, "Net spending"], creditExpenseChartValues(breakdown, currency)
      .map((value, index) => [`<bdi>${esc(group.label(breakdown[index]))}</bdi>`, value]))) : "";
  return creditExpenseSection("Spending trends", controls + scopeNote + monthly) + detail;
}

function creditExpenseLimitPanel(data) {
  const rows = (data.features?.limits || []).map((row) => [
    esc(creditExpensesCategory(row.category)),
    creditExpensesCurrencyValues([row], "limit_minor"),
    creditExpensesCurrencyValues([row]),
    creditExpensesCurrencyValues([row], "remaining_minor"),
    ...(canWrite() ? [creditExpenseButton("Edit limit", `data-expense-edit="limit" data-category="${esc(row.category)}" data-currency="${esc(row.currency)}"`)] : []),
  ]);
  return creditExpenseSection("Category spending limits", `<p class="credit-expenses-muted">${esc(t("Limits are monthly and in the selected currency. Remaining amounts use the charges uploaded so far."))}</p>` + (rows.length
    ? creditExpensesTable("Category spending limits", ["Category", "Monthly limit", "Actual spending", "Remaining", ...(canWrite() ? ["Actions"] : [])], rows)
    : creditExpenseBlank("No category limits set.")), canWrite()
      ? creditExpenseButton("Add limit", 'data-expense-edit="limit"', true)
      : "");
}

function creditExpenseTrendsPanel(data) {
  const key = data.comparable
    ? `<ul class="credit-expenses-legend"><li>${esc(creditExpensesMonthName(data.month))}</li><li>${esc(creditExpensesMonthName(data.previous_month))}</li></ul>`
    : "";
  return `${creditExpenseTrendTable(data)}${creditExpenseLimitPanel(data)}
    <div class="credit-expenses-overview-grid">
      ${creditExpenseSection("Spending by category", key + creditExpensesCategoryTable(data))}
      ${creditExpenseSection("Monthly history", creditExpensesHistoryTable(data))}
    </div>`;
}

function creditExpenseDate(value) {
  return value ? `<bdi dir="ltr">${esc(formatDate(value))}</bdi>` : "—";
}

function creditExpenseSubscriptions(data) {
  const available = data.features?.subscriptions;
  if (!available) return creditExpenseSection("Recurring expenses", creditExpensesRecurringTable(data));
  const showIgnored = creditExpensesView.showIgnored;
  const rows = available.filter((row) => showIgnored || row.decision !== "ignored").map((row) => [
    `<bdi>${esc(row.merchant)}</bdi>`,
    creditExpensesCard(row.issuer, row.card),
    [t(creditExpenseSubscriptionStatuses[row.status] || "Recurring charge"), row.decision ? t(row.decision === "confirmed" ? "Confirmed" : "Ignored") : ""].filter(Boolean).map(esc).join(" · "),
    creditExpensesCurrencyValues([row]),
    creditExpensesCurrencyValues([row], "change_minor", true),
    creditExpenseDate(row.next_date),
    ...(canWrite() ? [`<div class="credit-expenses-actions">
      ${row.decision ? creditExpenseButton("Reset decision", `data-expense-subscription="" data-index="${available.indexOf(row)}"`) :
        creditExpenseButton("Confirm recurring", `data-expense-subscription="confirmed" data-index="${available.indexOf(row)}"`)
        + creditExpenseButton("Ignore", `data-expense-subscription="ignored" data-index="${available.indexOf(row)}"`)}
    </div>`] : []),
  ]);
  return creditExpenseSection("Recurring bills and subscriptions", `<p class="credit-expenses-muted">${esc(t("Expected dates are estimates from observed charges. Status updates when statements are uploaded."))}</p>` + (rows.length
    ? creditExpensesTable("Recurring bills and subscriptions", ["Merchant", "Credit card", "Status", "Latest amount", "Price change", "Next expected date", ...(canWrite() ? ["Actions"] : [])], rows, true)
    : creditExpenseBlank("No recurring bills or subscriptions in this view.")),
    available.some((row) => row.decision === "ignored") ? creditExpenseButton(showIgnored ? "Hide ignored" : "Show ignored", "data-expense-ignored-toggle") : "");
}

function creditExpenseInstallments(data) {
  const rows = (data.features?.installments || []).map((row) => [
    `<bdi>${esc(row.merchant)}</bdi>`,
    creditExpensesCard(row.issuer, row.card),
    row.number != null && row.total != null
      ? esc(creditExpensesText("{number} of {total}", { number: fmt(row.number, 0), total: fmt(row.total, 0) }))
      : esc(t("Schedule unknown")),
    creditExpensesCurrencyValues([row]),
    creditExpensesCurrencyValues([row], "remaining_minor"),
    creditExpenseDate(row.next_date),
    esc(t({ statement: "From statement", manual: "Confirmed manually", unknown: "Schedule unknown" }[row.source] || "Schedule unknown")),
    ...(canWrite() ? [creditExpenseButton("Set schedule", `data-expense-edit="installment" data-expense-id="${esc(row.id)}"`)] : []),
  ]);
  return creditExpenseSection("Installment commitments", `<p class="credit-expenses-muted">${esc(t("Remaining amounts use known payment schedules. Blank values mean the remaining amount is unavailable."))}</p>` + (rows.length
    ? creditExpensesTable("Installment commitments", ["Merchant", "Credit card", "Payment", "Last billed amount", "Remaining", "Next expected date", "Source", ...(canWrite() ? ["Actions"] : [])], rows, true)
    : creditExpenseBlank("No installment commitments identified.")));
}

function creditExpenseBankBills(data) {
  const bills = data.features?.bank_bills || [];
  const totals = data.features?.bank_bill_totals || [];
  const month = data.features?.bank_bill_month || data.month || data.calendar_month;
  const digits = data.features?.bank_bill_currency_digits;
  const disabled = creditExpensesView.loading ? " disabled" : "";
  const rows = bills.map((bill) => [
    `<bdi>${esc(bill.name)}</bdi>`,
    creditExpensesCurrencyValues([bill], "amount_minor", false, digits),
    esc(creditExpensesCategory(bill.category)),
    creditExpenseDate(bill.due_date),
    ...(canWrite() ? [`<div class="credit-expenses-actions">
      ${creditExpenseButton("Edit standing order", `data-expense-edit="bank_bill" data-expense-id="${esc(bill.id)}"${disabled}`)}
      ${creditExpenseButton("End standing order", `data-expense-edit="end_bank_bill" data-expense-id="${esc(bill.id)}"${disabled}`)}
    </div>`] : []),
  ]);
  const heading = `<p class="credit-expenses-muted">${esc(creditExpensesMonthName(month))}</p>
    <p class="credit-expenses-muted">${esc(t("Track planned direct debits such as rent or insurance. Leave out credit card repayments and transfers between your accounts."))}</p>`;
  const total = totals.length
    ? `<p><strong>${esc(t("Planned standing orders"))}</strong> ${creditExpensesCurrencyValues(totals, "amount_minor", false, digits)}</p>` : "";
  const content = rows.length
    ? `<div class="credit-expenses-standing-orders-table">${creditExpensesTable(
      "Standing Orders", ["Standing order", "Monthly amount", "Category", "Expected debit date", ...(canWrite() ? ["Actions"] : [])], rows,
    )}</div>`
    : creditExpenseBlank("No standing orders for this month.");
  const add = canWrite() && month ? creditExpenseButton("Add standing order", `data-expense-edit="bank_bill"${disabled}`) : "";
  return creditExpenseSection("Standing Orders", heading + total + content, add);
}

function creditExpenseCommitmentsPanel(data) {
  return creditExpenseSubscriptions(data) + creditExpenseInstallments(data);
}

const creditExpenseEditorTitles = {
  category: "Edit category", choose_driver_transaction: "Choose a transaction",
  limit: "Category spending limit", installment: "Set installment schedule",
  refund: "Match credit", expect_refund: "Track reimbursement",
  restore: "Restore earlier version", remove_rule: "Remove category rule",
  card: "Add expected card",
  registered_card: "Credit Cards", card_company: "Card company",
  bank_bill: "Monthly standing order", end_bank_bill: "End standing order",
};

function creditExpenseCategoryOptions(selected) {
  const entries = Object.keys(creditExpensesCategories).map((key) => [key, creditExpensesCategory(key)]);
  return creditExpenseSelectOptions(entries.sort((first, second) => first[1].localeCompare(second[1], creditExpensesLocale())), selected);
}

function creditExpenseMinorInput(amount, currency, digitsByCurrency = creditExpensesView.data?.currency_digits) {
  if (!Number.isInteger(amount)) return "";
  const digits = digitsByCurrency?.[currency] ?? 2;
  return (amount / 10 ** digits).toFixed(digits);
}

function creditExpenseMinorValue(input, currency, digitsByCurrency = creditExpensesView.data?.currency_digits) {
  const digits = digitsByCurrency?.[currency] ?? (currency === "ILS" ? 2 : undefined);
  const parts = String(input).trim().match(/^(\d+)(?:\.(\d+))?$/);
  if (!Number.isInteger(digits) || !parts || (parts[2]?.length ?? 0) > digits) return null;
  const minor = Number(parts[1]) * 10 ** digits + Number((parts[2] || "").padEnd(digits, "0"));
  return Number.isSafeInteger(minor) && minor > 0 ? minor : null;
}

function renderCreditExpenseEditor(focus = false) {
  const target = $("creditExpensesEditor");
  const editor = creditExpensesView.editor;
  if (!editor) {
    target.replaceChildren();
    target.hidden = true;
    return;
  }
  const before = target.querySelector("form");
  const saved = before ? Object.fromEntries(new FormData(before)) : {};
  const { type, record } = editor;
  const currencyOptions = Object.keys(creditExpensesView.data.currency_digits || {}).sort();
  let fields = "";
  let actions = "";
  const submit = (label, value, secondary = false, disabled = false) =>
    `<button class="${secondary ? "secondary " : ""}compact-button" type="submit" value="${value}"${disabled ? " disabled" : ""}>${esc(t(label))}</button>`;
  if (type === "category") {
    fields = `${creditExpenseField("Category", `<select name="category">${creditExpenseCategoryOptions(saved.category || record.category)}</select>`)}
      <label class="credit-expenses-check"><input type="checkbox" name="apply_history"${saved.apply_history ? " checked" : ""} />${esc(t("Apply the merchant rule to matching history"))}</label>`;
    actions = submit("Save this transaction", "category") + submit("Save merchant rule", "rule");
  }
  if (type === "choose_driver_transaction") {
    const options = [["", t("Choose a transaction")], ...record.transactions.map((row) => [row.id, creditExpenseDriverTransactionLabel(row)])];
    fields = creditExpenseField("Transaction", `<select name="driver_transaction" required>${creditExpenseSelectOptions(options, saved.driver_transaction || "")}</select>`);
    actions = submit("Edit category", "choose_driver_transaction");
  }
  if (type === "limit") {
    const currency = saved.currency || record.currency || (currencyOptions.includes("ILS") ? "ILS" : currencyOptions[0] || "ILS");
    const scope = record.limit_minor ? `<span>${esc(creditExpensesCategory(record.category))} · <bdi>${esc(currency)}</bdi></span><input type="hidden" name="category" value="${esc(record.category)}" /><input type="hidden" name="currency" value="${esc(currency)}" />`
      : `${creditExpenseField("Category", `<select name="category">${creditExpenseCategoryOptions(saved.category || "groceries")}</select>`)}
        ${creditExpenseField("Currency", `<select name="currency">${creditExpenseSelectOptions([...new Set([...currencyOptions, currency])].map((code) => [code, code]), currency)}</select>`)}`;
    fields = `${scope}
      ${creditExpenseField("Monthly limit", `<input name="amount" type="text" inputmode="decimal" value="${esc(saved.amount ?? creditExpenseMinorInput(record.limit_minor, currency))}" />`)}`;
    actions = submit("Save limit", "limit") + (record.limit_minor ? submit("Remove limit", "remove_limit", true) : "");
  }
  if (type === "card") {
    fields = `${creditExpenseField("Statement source", `<select name="issuer">${creditExpenseSelectOptions(Object.keys(creditExpensesIssuers).map((key) => [key, creditExpenseReportSource(key)]), saved.issuer || "max")}</select>`)}
      ${creditExpenseField("Last four digits", `<input name="card" type="text" inputmode="numeric" pattern="[0-9]{4}" maxlength="4" value="${esc(saved.card || "")}" required dir="ltr" />`)}`;
    actions = submit("Expect monthly", "card");
  }
  if (type === "registered_card") {
    fields = creditExpenseRegistryFields(record, saved);
    actions = submit("Save credit card", "registered_card", false, !creditExpensesView.data.card_registry.people.length);
  }
  if (type === "card_company") {
    fields = creditExpenseField("Card company name", `<input name="name" maxlength="100" dir="auto" value="${esc(saved.name ?? record.name ?? "")}" required />`);
    actions = submit("Save card company", "card_company");
  }
  if (type === "bank_bill") {
    const currency = saved.currency || record.currency || "ILS";
    const digits = creditExpensesView.data.features?.bank_bill_currency_digits;
    const codes = [...new Set([...Object.keys(digits || { ILS: 2 }), currency])];
    fields = `${creditExpenseField("Standing order name", `<input type="text" name="name" maxlength="120" dir="auto" value="${esc(saved.name ?? record.name ?? "")}" required />`)}
      ${creditExpenseField("Category", `<select name="category">${creditExpenseCategoryOptions(saved.category || record.category || "utilities")}</select>`)}
      ${creditExpenseField("Currency", `<select name="currency">${creditExpenseSelectOptions(codes.map((code) => [code, code]), currency)}</select>`)}
      ${creditExpenseField("Monthly amount", `<input name="amount" type="text" inputmode="decimal" dir="ltr" value="${esc(saved.amount ?? creditExpenseMinorInput(record.amount_minor, currency, digits))}" required />`)}
      ${creditExpenseField("Day of month (optional)", `<input type="number" name="due_day" min="1" max="31" step="1" value="${esc(saved.due_day ?? record.due_day ?? "")}" />`)}
      <p class="credit-expenses-muted">${esc(t("If the month is shorter, the expected debit date is its last day."))}</p>`;
    actions = submit("Save standing order", "bank_bill");
  }
  if (type === "end_bank_bill") {
    fields = `<p>${esc(t("End this standing order from the selected month? Earlier months will keep their saved amounts."))}</p>`;
    actions = submit("End standing order", "end_bank_bill");
  }
  if (type === "installment") {
    fields = `${creditExpenseField("Payment number", `<input type="number" name="number" min="1" max="120" step="1" value="${esc(saved.number ?? record.number ?? "")}" required />`)}
      ${creditExpenseField("Total payments", `<input type="number" name="total" min="1" max="120" step="1" value="${esc(saved.total ?? record.total ?? "")}" required />`)}
      <p class="credit-expenses-muted">${esc(t("For a manual schedule, remaining payments are estimated at the last billed amount."))}</p>`;
    actions = submit("Save schedule", "installment") + (record.source === "manual" ? submit("Reset to statement", "reset_installment", true) : "");
  }
  if (type === "expect_refund") {
    const expected = (creditExpensesView.data.features?.expected_refunds || []).find((row) => row.id === record.id);
    fields = creditExpenseField("Expected amount", `<input name="amount" type="text" inputmode="decimal" value="${esc(saved.amount ?? creditExpenseMinorInput(expected?.amount_minor ?? record.amount_minor, record.currency))}" />`);
    actions = submit("Save expected reimbursement", "expect_refund");
  }
  if (type === "refund") {
    const candidates = new Map((record.refund_candidates || []).map((item) => [item.id, item]));
    for (const detail of [record.suggested_refund, record.refund_of_details]) if (detail) candidates.set(detail.id, detail);
    const options = [["", t("Choose a purchase")], ...[...candidates.values()].map((item) => [
      item.id,
      `${item.merchant} · ${formatDate(item.purchase_date)} · ${creditExpensesMoney(item.amount_minor, item.currency)}${item.id === record.suggested_refund_of ? ` · ${t("Suggested match")}` : ""}`,
    ])];
    fields = creditExpenseField("Original purchase", `<select name="purchase_id"${options.length === 1 ? " disabled" : ""}>${creditExpenseSelectOptions(options, saved.purchase_id || record.refund_of || record.suggested_refund_of || "")}</select>`);
    if (options.length === 1) fields += `<p class="credit-expenses-muted">${esc(t("No eligible purchase found in saved history."))}</p>`;
    actions = submit("Match credit", "refund", false, options.length === 1) + (record.refund_of ? submit("Remove match", "remove_refund", true) : "");
  }
  if (type === "restore") {
    fields = `<p>${esc(t("Restore the previous revision for this card and billing month?"))}</p>`;
    actions = submit("Restore earlier version", "restore");
  }
  if (type === "remove_rule") {
    fields = `<p>${esc(t("Remove this merchant rule? Category totals may change."))}</p>`;
    actions = submit("Remove rule", "remove_rule");
  }
  const bankEditor = type === "bank_bill" || type === "end_bank_bill";
  const description = bankEditor
    ? `${record.name ? `<bdi>${esc(record.name)}</bdi>` : ""}
      <p class="credit-expenses-muted">${esc(creditExpensesText("Effective from {month}", { month: creditExpensesMonthName(record.month) }))}</p>`
    : record.merchant ? `<bdi>${esc(record.merchant)}</bdi>${record.comparisonMonth
      ? `<p class="credit-expenses-muted"><bdi>${esc(creditExpenseDriverTransactionLabel(record))}</bdi></p>` : ""}` : type === "restore"
    ? `${creditExpensesCard(record.issuer, record.card)} · ${esc(creditExpensesMonthName(record.month))}` : "";
  target.innerHTML = `<section class="credit-expenses-editor" aria-labelledby="creditExpensesEditorTitle">
    <div><h3 id="creditExpensesEditorTitle" tabindex="-1">${esc(t(creditExpenseEditorTitles[type]))}</h3>${description}</div>
    <form data-expense-form>
      <div class="credit-expenses-editor-fields">${fields}</div>
      ${type === "category" ? '<p class="credit-expenses-muted" data-expense-rule-preview role="status" hidden></p>' : ""}
      <p class="status-line" data-expense-form-status role="status" hidden></p>
      <div class="credit-expenses-actions">${actions}${creditExpenseButton("Cancel", "data-expense-edit-close")}</div>
    </form>
  </section>`;
  target.hidden = false;
  if (type === "category") updateCreditExpenseRuleAction(target.querySelector("form"));
  if (focus) {
    target.scrollIntoView({ block: "nearest" });
    $("creditExpensesEditorTitle").focus({ preventScroll: true });
  }
}

function closeCreditExpenseEditor(restoreFocus = false) {
  const origin = creditExpensesView.editor?.origin;
  creditExpensesView.editor = null;
  renderCreditExpenseEditor();
  if (restoreFocus) {
    if (origin?.isConnected) origin.focus({ preventScroll: true });
    else creditExpenseFocusSection();
  }
}

function creditExpenseFocusSection() {
  (document.querySelector(`[data-expense-view="${creditExpensesView.section}"]`) || $("creditExpensesTitle"))?.focus({ preventScroll: true });
}

function openCreditExpenseEditor(type, record, origin) {
  if (!record || !canWrite() || creditExpensesView.saving) return;
  if (type === "bank_bill" && !record.id) record = { ...record, requestId: crypto.randomUUID() };
  creditExpensesView.editor = { type, record, origin, preview: null };
  // Clear the previous draft before the new editor takes its initial values.
  $("creditExpensesEditor").replaceChildren();
  renderCreditExpenseEditor(true);
}

function creditExpenseShowStatus(text, target) {
  const node = target || $("creditExpensesActionStatus");
  if (!node) return;
  node.textContent = text;
  node.hidden = !text;
}

function updateCreditExpenseRuleAction(form) {
  const preview = creditExpensesView.editor.preview;
  const label = preview ? "Confirm merchant rule"
    : form.elements.apply_history.checked ? "Review history changes" : "Save merchant rule";
  form.querySelector('[value="rule"]').textContent = t(label);
  creditExpenseShowStatus(preview ? creditExpensesText(
    "{count} matching saved transactions will change category. Confirm to apply the rule to past and future transactions.",
    { count: fmt(preview.count, 0) },
  ) : "", form.querySelector("[data-expense-rule-preview]"));
}

function creditExpenseErrorMessage(error) {
  const code = error.code || error.detail;
  const registryErrors = {
    expense_company_invalid: "Enter a card company name.",
    expense_company_exists: "A card company with this name already exists.",
    expense_company_missing: "This card company is unavailable. Choose Reload and try again.",
    expense_yahav_statement_source: "Bank Yahav supplies statements for Isracard. Choose Isracard as the card company.",
    expense_yahav_isracard_company: "Choose Isracard for Bank Yahav or Isracard statements.",
    expense_cardholder_missing: "This cardholder is unavailable. Choose Reload and select a family member.",
    expense_card_suffix_invalid: "Enter exactly four digits.",
    expense_registered_card_exists: "These card details are already registered. Open the saved card to check them.",
  };
  if (registryErrors[code]) return t(registryErrors[code]);
  if (code === "expense_bank_bill_request_conflict") {
    return t("This standing order was already saved. Close this form and reload to edit it.");
  }
  if (code === "expense_rule_preview_stale") return t("Saved transactions changed. Review the history changes again.");
  if (["expense_restore_conflict", "expense_no_revision"].includes(code)) {
    return t("The saved report changed. Choose Reload and try again.");
  }
  if (error.status === 403) return t("Your permissions do not allow this change.");
  if (error.status === 404) return t("The saved item changed. Choose Reload and try again.");
  return t("Could not save the change. Check the values and try again.");
}

function clearCreditExpenseComparisonFilters() {
  creditExpensesView.transactionScope = null;
  creditExpensesView.transactionCurrency = "";
  creditExpensesView.transactionIds = null;
}

async function saveCreditExpenseAction(payload, options = {}) {
  const view = creditExpensesView;
  if (view.saving || !canWrite()) return null;
  view.saving = true;
  options.origin?.setAttribute("aria-disabled", "true");
  const status = options.form?.querySelector("[data-expense-form-status]") || $("creditExpensesActionStatus");
  creditExpenseShowStatus(t(options.preview ? "Checking matching transactions…" : "Saving change…"), status);
  try {
    const result = await api(options.path || "/api/credit-card-expenses/review", { method: "POST", body: JSON.stringify(payload) });
    if (view !== creditExpensesView) return null;
    creditExpenseShowStatus("", status);
    if (!options.preview) {
      const hadEditor = !!view.editor;
      if (options.form) closeCreditExpenseEditor();
      if (payload.action === "review") view.reviewSelection.clear();
      await loadCreditExpenses(view.data?.month || payload.month || "");
      if (view !== creditExpensesView) return null;
      creditExpenseShowStatus(t("Change saved."));
      if (hadEditor) creditExpenseFocusSection();
    }
    return result;
  } catch (error) {
    if (view === creditExpensesView) {
      if ((error.code || error.detail) === "expense_rule_preview_stale" && options.form?.isConnected) {
        view.editor.preview = null;
        updateCreditExpenseRuleAction(options.form);
      }
      creditExpenseShowStatus(creditExpenseErrorMessage(error), status);
    }
    return null;
  } finally {
    view.saving = false;
    options.origin?.setAttribute("aria-disabled", "false");
  }
}

function creditExpenseEditorPayload(action, record, values) {
  switch (action) {
    case "category":
      return { action, id: record.id, category: values.category };
    case "rule":
      return { action, id: record.id, category: values.category, apply_history: Boolean(values.apply_history) };
    case "remove_rule":
      return { action, id: record.id };
    case "remove_limit":
      return { action: "limit", category: record.category, currency: record.currency, limit_minor: null };
    case "limit": {
      const limit = creditExpenseMinorValue(values.amount, values.currency);
      return limit === null ? null : { action, category: values.category, currency: values.currency, limit_minor: limit };
    }
    case "installment": {
      const number = Number(values.number);
      const total = Number(values.total);
      return Number.isInteger(number) && Number.isInteger(total) && number >= 1 && number <= total ? { action, id: record.id, number, total } : null;
    }
    case "reset_installment":
      return { action: "installment", id: record.id, number: null, total: null };
    case "card":
      return { action, issuer: values.issuer, card: values.card, month: record.month, expected: true };
    case "registered_card":
      return { id: record.id, company_id: values.company_id, member_id: values.member_id, issuer: values.issuer || null, card: values.card };
    case "card_company":
      return { id: record.id, name: values.name };
    case "bank_bill": {
      const amount = creditExpenseMinorValue(values.amount, values.currency, creditExpensesView.data.features?.bank_bill_currency_digits);
      const dueDay = values.due_day === "" ? null : Number(values.due_day);
      const name = values.name.trim();
      if (!name || amount === null || (dueDay !== null && (!Number.isInteger(dueDay) || dueDay < 1 || dueDay > 31))) return null;
      return { action, id: record.id, request_id: record.requestId, month: record.month, name, category: values.category,
        currency: values.currency, amount_minor: amount, due_day: dueDay };
    }
    case "end_bank_bill":
      return { action, id: record.id, month: record.month };
    case "expect_refund": {
      const amount = creditExpenseMinorValue(values.amount, record.currency);
      return amount === null ? null : { action, id: record.id, amount_minor: amount };
    }
    case "refund":
      return values.purchase_id ? { action, id: record.id, purchase_id: values.purchase_id } : null;
    case "remove_refund":
      return { action: "refund", id: record.id, purchase_id: null };
    case "restore":
      return { revision: record.revision };
    default:
      return null;
  }
}

creditExpensesModal?.addEventListener("submit", async (event) => {
  const form = event.target.closest("[data-expense-form]");
  if (!form) return;
  event.preventDefault();
  const editor = creditExpensesView.editor;
  const view = creditExpensesView;
  if (!editor || view.saving) return;
  const action = event.submitter?.value;
  if (!action) return;
  const values = Object.fromEntries(new FormData(form));
  if (action === "choose_driver_transaction") {
    const row = editor.record.transactions.find((item) => item.id === values.driver_transaction);
    if (row) openCreditExpenseEditor("category", row, editor.origin);
    return;
  }
  const payload = creditExpenseEditorPayload(action, editor.record, values);
  if (!payload) {
    const message = action === "installment" ? "Enter a payment number between 1 and the total payments."
      : action === "refund" ? "Choose the purchase to match."
      : action === "bank_bill" && !values.name.trim() ? "Enter a standing order name."
      : "Enter a positive amount with the currency’s supported decimal places.";
    creditExpenseShowStatus(t(message), form.querySelector("[data-expense-form-status]"));
    return;
  }
  const preview = action === "rule" && payload.apply_history && !editor.preview;
  if (preview) payload.action = "rule_preview";
  else if (action === "rule" && payload.apply_history) payload.expected_history_count = editor.preview.count;
  const options = { form, origin: event.submitter, preview };
  if (action === "registered_card") options.path = "/api/credit-card-expenses/cards";
  if (action === "card_company") options.path = "/api/credit-card-expenses/card-companies";
  if (action === "restore") {
    const { issuer, card, month } = editor.record;
    options.path = `/api/credit-card-expenses/reports/${encodeURIComponent(issuer)}/${encodeURIComponent(card)}/${encodeURIComponent(month)}/restore`;
  }
  const result = await saveCreditExpenseAction(payload, options);
  if (!result || !options.preview || view.editor !== editor || !form.isConnected) return;
  const current = Object.fromEntries(new FormData(form));
  if (current.category !== values.category || current.apply_history !== values.apply_history) return;
  editor.preview = result;
  updateCreditExpenseRuleAction(form);
});

creditExpensesModal?.addEventListener("input", (event) => {
  if (event.target.id === "creditExpensesMerchant") {
    creditExpensesView.merchant = event.target.value;
    creditExpensesView.exactMerchant = false;
    clearCreditExpenseComparisonFilters();
    creditExpensesView.page = 0;
    renderCreditExpensesTransactions();
  }
});

creditExpensesModal?.addEventListener("change", (event) => {
  const view = creditExpensesView;
  const form = event.target.closest("[data-expense-form]");
  if (form && view.editor?.type === "category") {
    view.editor.preview = null;
    updateCreditExpenseRuleAction(form);
  }
  const company = event.target;
  if (view.editor?.type === "registered_card" && company.matches('[name="company_id"]')) {
    const source = company.form.elements.issuer;
    const issuer = company.value === "isracard" ? "yahav" : company.value;
    if (!source.value || source.value === view.editor.suggestedIssuer || source.value === "yahav") {
      source.value = Object.hasOwn(creditExpensesIssuers, issuer) ? issuer : "";
      view.editor.suggestedIssuer = source.value;
    }
  } else if (view.editor?.type === "registered_card" && company.matches('[name="issuer"]')) {
    if (company.value === "yahav") company.form.elements.company_id.value = "isracard";
    view.editor.suggestedIssuer = null;
  }
  const trend = event.target.dataset.expenseTrend;
  if (trend) {
    if (trend === "period") {
      view.period = Number(event.target.value);
      void loadCreditExpenses();
    } else {
      view[trend] = event.target.value;
      if (trend === "trendGroup") view.trendItem = "";
      renderCreditExpensesResults();
      document.querySelector(`[data-expense-trend="${trend}"]`)?.focus({ preventScroll: true });
    }
  }
  const selected = event.target.dataset.expenseSelectReview;
  if (selected) {
    if (event.target.checked) view.reviewSelection.add(selected);
    else view.reviewSelection.delete(selected);
    document.querySelector("[data-expense-save-review]").disabled = !view.reviewSelection.size;
  }
});

creditExpensesModal?.addEventListener("toggle", (event) => {
  const detail = event.target;
  const isCurrency = detail.hasAttribute("data-breakdown-currency");
  if (!isCurrency && !detail.hasAttribute("data-duplicate-charge")) return;
  const key = isCurrency ? detail.dataset.breakdownCurrency : detail.dataset.duplicateCharge;
  const stateKey = isCurrency ? "expandedCurrencies" : "expandedDuplicates";
  const expanded = creditExpensesView[stateKey] ??= new Set();
  if (detail.open) expanded.add(key);
  else expanded.delete(key);
}, true);

function creditExpenseOpenReviewTransactions(button) {
  const { expenseBreakdown: field, expenseCurrency: currency, expenseDuplicates: group } = button.dataset;
  const view = creditExpensesView;
  const rows = view.data.transactions.filter((row) => {
    if (group) return row.duplicate_group === group;
    if (row.currency !== currency) return false;
    if (field === "purchases_minor") return row.amount_minor > 0;
    if (field === "credits_minor") return row.amount_minor < 0;
    return field === "amount_minor";
  });
  closeCreditExpenseSearch();
  clearCreditExpenseComparisonFilters();
  view.transactionIds = new Set(rows.map((row) => row.id));
  view.category = "";
  view.merchant = "";
  view.exactMerchant = false;
  view.page = 0;
  setCreditExpenseSection("transactions");
  $("creditExpensesMerchant")?.focus();
}

creditExpensesModal?.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  const view = creditExpensesView;
  if (!button || view.saving) return;
  if (button.matches("[data-expense-breakdown], [data-expense-duplicates]")) {
    creditExpenseOpenReviewTransactions(button);
    return;
  }
  if (button.hasAttribute("data-expense-view")) setCreditExpenseSection(button.dataset.expenseView);
  if (button.hasAttribute("data-expense-edit-close")) closeCreditExpenseEditor(true);
  if (button.hasAttribute("data-expense-clear-scope")) {
    clearCreditExpenseComparisonFilters();
    view.page = 0;
    renderCreditExpensesResults();
    $("creditExpensesMerchant")?.focus({ preventScroll: true });
  }
  if (button.hasAttribute("data-expense-reviewed-toggle")) {
    view.showReviewed = !view.showReviewed;
    view.reviewPage = 0;
    view.reviewSelection.clear();
    renderCreditExpensesResults();
    document.querySelector("[data-expense-reviewed-toggle]")?.focus({ preventScroll: true });
  }
  if (button.hasAttribute("data-expense-drivers-toggle")) {
    view.showAllDrivers = !view.showAllDrivers;
    renderCreditExpensesResults();
    document.querySelector("[data-expense-drivers-toggle]")?.focus({ preventScroll: true });
  }
  if (button.hasAttribute("data-expense-ignored-toggle")) {
    view.showIgnored = !view.showIgnored;
    renderCreditExpensesResults();
    document.querySelector("[data-expense-ignored-toggle]")?.focus({ preventScroll: true });
  }
  if (button.hasAttribute("data-expense-review-page")) {
    view.reviewPage += Number(button.dataset.expenseReviewPage);
    renderCreditExpensesResults();
    document.querySelector("[data-expense-review-page]:not(:disabled)")?.focus({ preventScroll: true });
  }
  if (!canWrite() || !view.data) return;
  const features = view.data.features || {};
  const { expenseEdit: edit, expenseId: id, issuer, card, category, currency } = button.dataset;
  if (edit === "driver_category") {
    const item = features.drivers?.[Number(button.dataset.expenseDriverIndex)];
    const transactions = item ? creditExpenseDriverTransactions(view.data, item) : [];
    if (transactions.length === 1) openCreditExpenseEditor("category", transactions[0], button);
    if (transactions.length > 1) openCreditExpenseEditor("choose_driver_transaction", { merchant: item.merchant, transactions }, button);
  } else if (edit === "card") {
    openCreditExpenseEditor(edit, { month: features.checklist_month || view.data.month || view.data.calendar_month }, button);
  } else if (edit === "registered_card") {
    const record = id ? view.data.card_registry.cards.find((item) => item.id === id)
      : { issuer, card, company_id: creditExpenseDefaultCompany(issuer) };
    openCreditExpenseEditor(edit, record, button);
  } else if (edit === "card_company") {
    const record = id ? view.data.card_registry.companies.find((item) => item.id === id) : {};
    openCreditExpenseEditor(edit, record, button);
  } else if (edit === "bank_bill" || edit === "end_bank_bill") {
    if (view.loading) return;
    const record = id ? features.bank_bills?.find((item) => item.id === id) : {};
    if (record) openCreditExpenseEditor(edit, { ...record, month: features.bank_bill_month || view.data.month || view.data.calendar_month }, button);
  } else if (edit === "limit") {
    const record = features.limits?.find((item) => item.category === category && item.currency === currency) || {};
    openCreditExpenseEditor(edit, record, button);
  } else if (edit) {
    const records = edit === "installment" ? features.installments : view.data.transactions;
    openCreditExpenseEditor(edit, records?.find((item) => item.id === id), button);
  }
  if (button.hasAttribute("data-expense-restore")) {
    const record = { issuer, card, month: button.dataset.month, revision: button.dataset.expenseRestore };
    openCreditExpenseEditor("restore", record, button);
  }
  if (button.hasAttribute("data-expense-remove-rule")) {
    openCreditExpenseEditor("remove_rule", features.rules?.find((row) => row.id === button.dataset.expenseRemoveRule), button);
  }
  const options = { origin: button };
  if (button.hasAttribute("data-expense-expect-card")) {
    void saveCreditExpenseAction({ action: "card", issuer, card, month: features.checklist_month || view.data.month, expected: button.dataset.expenseExpectCard === "true" }, options);
  }
  if (button.hasAttribute("data-expense-save-review") && view.reviewSelection.size) {
    void saveCreditExpenseAction({ action: "review", ids: [...view.reviewSelection], reviewed: !view.showReviewed }, options);
  }
  if (button.hasAttribute("data-expense-unexpect")) {
    void saveCreditExpenseAction({ action: "expect_refund", id: button.dataset.expenseUnexpect, amount_minor: null }, options);
  }
  if (button.hasAttribute("data-expense-subscription")) {
    const subscription = features.subscriptions?.[Number(button.dataset.index)];
    if (subscription) {
      const { issuer, card, merchant, currency } = subscription;
      void saveCreditExpenseAction({ action: "subscription", issuer, card, merchant, currency, decision: button.dataset.expenseSubscription || null }, options);
    }
  }
});
