/* Local cash activity and reconciliation. The server owns cash and ledger rules. */
const CASH_ACTIVITY = Object.freeze({
  deposit: { label: "Deposit", sign: 1, flow: true },
  withdrawal: { label: "Withdrawal", sign: -1, flow: true },
  external_in: { label: "Transfer in from an untracked account", sign: 1, flow: true },
  external_out: { label: "Transfer out to an untracked account", sign: -1, flow: true },
  transfer: { label: "Transfer to another tracked account", sign: -1, flow: true },
  dividend: { label: "Dividend received", sign: 1 },
  interest: { label: "Interest received", sign: 1 },
  fee: { label: "Fee paid", sign: -1 },
  tax: { label: "Tax paid", sign: -1 },
  tax_refund: { label: "Tax refund", sign: 1 },
  other_income: { label: "Other investment income", sign: 1 },
  investment_expense: { label: "Other investment expense", sign: -1 },
});

function accountCashUi() {
  const owner = currentUser()?.id, token = state.auth?.csrfToken;
  if (!state.accountCash || state.accountCash.owner !== owner || state.accountCash.token !== token) {
    state.accountCash = { owner, token, accountId: "", context: null, loading: false, saving: false, saved: false,
      draft: "", note: "", history: [], historyLoaded: false, historyLoading: false, historySaving: false, historyError: "", editingNote: null, editingClassification: null,
      pendingRequest: null, needsReview: false, message: "", returnFocus: null, entry: "" };
  }
  return state.accountCash;
}

function accountCashSessionActive(ui) {
  return state.accountCash === ui && currentUser()?.id === ui.owner && state.auth?.csrfToken === ui.token;
}

function accountCashSaving() {
  const ui = state.accountCash;
  return Boolean(ui && accountCashSessionActive(ui) && (ui.saving || ui.historySaving));
}

function accountCashSummaryHtml(account, { button = true, compact = false, entry = "accounts" } = {}) {
  if (!account) return "";
  const value = accountNativeCashBalance(account);
  const tone = value === null ? "unavailable" : value > 0 ? "positive" : value < 0 ? "negative" : "zero";
  const amount = value === null ? t("Not available") : money(value, account.currency, 2);
  const name = accountLabel(account);
  const label = `${esc(t("Current cash"))}:`;
  const balance = `<bdi dir="ltr">${esc(amount)}</bdi>`;
  const editable = button && canWrite();
  const content = editable
    ? `<button class="account-cash-edit ux-tooltip" type="button" data-update-account-cash="${esc(account.id)}" data-cash-entry="${esc(entry)}" aria-label="${esc(`${t("Update cash for {account}").replace("{account}", name)}. ${t("Current cash")}: ${amount}`)}" aria-haspopup="dialog" aria-controls="accountCashModal" title="" data-tooltip="${esc(t("Update cash"))}"><span class="account-cash-label">${label}</span><span class="account-cash-value">${balance}</span></button>`
    : `<span class="account-cash-readonly">${label} ${balance}</span>`;
  const history = button ? `<button class="secondary compact-button account-cash-history-link" type="button" data-account-cash-history="${esc(account.id)}" data-cash-entry="${esc(entry)}" aria-label="${esc(t("Cash update history for {account}").replace("{account}", name))}" aria-haspopup="dialog" aria-controls="accountCashModal">${esc(t("Cash history"))}</button>` : "";
  return `<span class="account-current-cash cash-${tone}${compact ? " account-current-cash-compact" : ""}">${content}${history}</span>`;
}

function renderAccountEditCash(account) {
  const root = $("editAccountCash");
  if (root) root.innerHTML = accountCashSummaryHtml(account, { entry: "edit" });
}

function accountCashReturnFocus() {
  const ui = state.accountCash;
  if (!ui) return null;
  if (ui.returnFocus?.isConnected) return ui.returnFocus;
  return [...document.querySelectorAll("[data-update-account-cash], [data-account-cash-history]")].find((button) =>
    (button.dataset.updateAccountCash || button.dataset.accountCashHistory) === ui.accountId && button.dataset.cashEntry === ui.entry && button.getClientRects().length) || null;
}

function accountCashReason(reason) {
  return t({
    missing_account_currency: "Set the account currency before updating cash.",
    invalid_initial_cash: "The opening cash balance is unknown. Correct it in Edit account before updating current cash.",
    invalid_cash_transaction_date: "A cash-affecting entry has an invalid date. Correct the entry before updating cash.",
    future_cash_transactions: "Future cash-affecting entries prevent a current cash adjustment. Review their dates first.",
    mixed_cash_currencies: "Cash entries in different currencies cannot establish a single-currency balance. Reconcile the entries first.",
    invalid_cash_transaction: "A cash-affecting entry has an invalid amount. Correct the entry before updating cash.",
    cash_revision_conflict: "The account cash changed. Reload current cash and review your target before saving again.",
    request_id_conflict: "This update request conflicts with an earlier request. Reload current cash and review your target.",
    invalid_target_cash: "Enter a finite cash amount. Zero and negative balances are allowed.",
    invalid_request_id: "This update request could not be validated. Reload current cash and try again.",
    invalid_cash_note: "Enter a note of up to 10,000 characters.",
    invalid_cash_action: "Choose a valid cash action.",
    invalid_cash_amount: "Enter a positive amount in the account currency.",
    invalid_cash_date: "Enter a valid date on or before today.",
    invalid_transfer_account: "Choose a different tracked account to receive the transfer.",
    invalid_transfer_amount: "Enter the positive amount received in the destination currency.",
    transfer_cash_revision_conflict: "The destination balance changed. Reload current cash and review the transfer before saving.",
    transfer_cash_unavailable: "The destination balance is unavailable. Review that account, then reload current cash.",
    invalid_cash_classification: "Choose an action that matches the direction of this cash adjustment.",
  }[reason] || "Current cash could not be established. Review the account and its cash entries, then reload.");
}

function accountCashActivityDetails(ui) {
  const action = CASH_ACTIVITY[ui.action];
  const account = (state.localAccounts || []).find((entry) => String(entry.id) === ui.destinationId);
  const destination = ui.action === "transfer" ? account : null;
  const destinationCurrency = ui.destinationContext?.currency || destination?.currency || "";
  const crossCurrency = Boolean(destinationCurrency && destinationCurrency !== ui.context?.currency);
  const raw = String(action ? ui.amountDraft : ui.draft).trim();
  const amount = raw ? Number(raw) : null;
  const received = crossCurrency ? Number(ui.receivedDraft) : amount;
  const date = action ? parseDateInput(ui.activityDate) : ui.context?.effective_date;
  const amountValid = Number.isFinite(amount) && (!action || amount > 0);
  const dateValid = Boolean(date && ui.context?.effective_date && date <= ui.context.effective_date);
  const transferReady = ui.action !== "transfer" || Boolean(destination && !ui.destinationLoading &&
    ui.destinationContext?.available === true && ui.destinationContext.cash_revision && Number.isFinite(received) && received > 0);
  return { action, destination, destinationCurrency, crossCurrency, amount, received, date, amountValid, dateValid, transferReady };
}

function renderAccountCash() {
  const ui = accountCashUi(), context = ui.context;
  const busy = ui.loading || ui.saving || ui.historySaving;
  $("accountCashTitle").textContent = t(!canWrite() || ui.returnFocus?.dataset?.accountCashHistory ? "Cash update history" : "Cash activity");
  const available = context?.available === true && Number.isFinite(context.cash) && Boolean(context.currency) && Boolean(context.cash_revision);
  const details = accountCashActivityDetails(ui);
  const disabled = !available || busy || !canWrite() || ui.needsReview || ui.saved;
  const locked = Boolean(ui.pendingRequest);
  const isTransfer = ui.action === "transfer";
  const actionSelect = $("accountCashAction");
  actionSelect.value = ui.action || "";
  actionSelect.disabled = disabled || locked;
  $("accountCashCurrent").textContent = available ? money(context.cash, context.currency, 2) : t("Not available");
  $("accountCashCurrency").value = context?.currency || "";
  const dateInput = $("accountCashDate");
  const dateText = details.action ? ui.activityDate : formatDate(context?.effective_date || "");
  if (dateInput.value !== dateText) dateInput.value = dateText;
  dateInput.disabled = disabled;
  dateInput.readOnly = !details.action || locked;
  const input = $("accountCashTarget");
  const amountDraft = details.action ? ui.amountDraft : ui.draft;
  if (input.value !== amountDraft) input.value = amountDraft;
  input.disabled = disabled;
  input.readOnly = locked;
  $("accountCashAmountLabel").textContent = t(details.action ? "Amount" : "New current cash balance");
  const hint = !details.action ? "Enter the balance in this account's currency. Zero and negative cash are allowed; only the difference is recorded locally."
    : isTransfer ? "The report removes both sides of this transfer from period profit. Record any itemized fee separately."
    : details.action.flow ? "The report removes this cash movement from period profit." : "This activity affects period profit.";
  $("accountCashHint").textContent = details.action ? t(hint) : `${t(hint)} ${t("Classify the adjustment in Cash history for period reports.")}`;
  $("accountCashTransferFields").hidden = !isTransfer;
  $("accountCashDestination").disabled = disabled || locked;
  $("accountCashReceivedField").hidden = !details.crossCurrency;
  $("accountCashReceivedLabel").textContent = t("Amount received in {currency}").replace("{currency}", details.destinationCurrency);
  const receivedInput = $("accountCashReceived");
  if (receivedInput.value !== (ui.receivedDraft || "")) receivedInput.value = ui.receivedDraft || "";
  receivedInput.disabled = disabled;
  receivedInput.readOnly = locked;
  const note = $("accountCashNote");
  if (note) {
    if (note.value !== ui.note) note.value = ui.note || "";
    note.disabled = input.disabled;
    note.readOnly = input.readOnly;
  }
  const difference = available && details.amountValid
    ? details.action ? details.amount * details.action.sign : details.amount - context.cash : null;
  $("accountCashDifference").textContent = difference !== null
    ? t("Adjustment: {amount}").replace("{amount}", `${difference > 0 ? "+" : ""}${money(difference, context.currency, 2)}`)
    : t(details.action ? "Enter a positive amount in the account currency." : "Enter the current balance you want to record.");
  $("accountCashSave").disabled = disabled || !details.amountValid || !details.dateValid || !details.transferReady;
  $("accountCashSave").textContent = t(ui.saving ? "Saving cash…" : ui.pendingRequest ? "Retry cash update" : "Save");
  $("accountCashReload").disabled = busy || Boolean(ui.action && ui.pendingRequest && !ui.needsReview);
  $("accountCashModal").querySelectorAll("button[data-close]").forEach((button) => { button.disabled = ui.saving || ui.historySaving; });
  const message = ui.loading ? t("Loading current cash…")
    : isTransfer && ui.destinationLoading ? t("Loading the destination balance…")
    : isTransfer && ui.destinationError ? t(ui.destinationError)
    : ui.message ? typeof ui.message === "object"
    ? ui.message.reason ? accountCashReason(ui.message.reason) : t(ui.message.fallback) : t(ui.message)
    : details.action && ui.activityDate && !details.dateValid ? accountCashReason("invalid_cash_date")
    : !available && context ? accountCashReason(context.reason) : !canWrite() ? t("Cash updates require editing permission.") : "";
  $("accountCashStatus").textContent = message;
  $("accountCashForm").setAttribute("aria-busy", String(busy));
  $("accountCashForm").hidden = !canWrite();
  renderAccountCashHistory();
}

function renderAccountCashHistory() {
  const root = $("accountCashHistoryList");
  if (!root) return;
  const ui = accountCashUi();
  $("accountCashHistoryStatus").textContent = t(ui.historyLoading ? "Loading cash update history…" : ui.historyError || "");
  $("accountCashHistoryReload").disabled = ui.historyLoading || ui.historySaving || ui.saving;
  root.setAttribute("aria-busy", String(ui.historyLoading || ui.historySaving));
  root.innerHTML = ui.history.length ? ui.history.map((item) => {
    const editing = ui.editingNote?.id === item.id;
    const classifying = ui.editingClassification?.id === item.id;
    const balance = !item.action || item.action === "balance_update";
    const actionLabel = t(balance ? "Balance adjustment" : item.action === "transfer_in"
      ? "Transfer received" : CASH_ACTIVITY[item.action]?.label || "Cash activity");
    const classification = balance ? t(CASH_ACTIVITY[item.classified_action]?.label || "Unclassified") : "";
    const counterparty = (state.localAccounts || []).find((account) => account.id === item.counterparty_account_id);
    return `<article class="account-cash-history-item" data-cash-history-item="${esc(item.id)}"><div class="account-cash-history-meta"><time datetime="${esc(item.date)}">${esc(formatDate(item.date))}</time><strong dir="ltr">${esc(`${item.delta > 0 ? "+" : ""}${money(item.delta, item.currency, 2)}`)}</strong></div>
      <p class="account-cash-history-kind"><b>${esc(actionLabel)}</b>${classification || counterparty ? `<span> · ${esc(classification || accountLabel(counterparty))}</span>` : ""}</p>${editing
      ? `<label class="field"><span>${esc(t("Note"))}</span><textarea data-cash-note-input maxlength="10000" rows="3"${ui.historySaving ? " disabled" : ""}>${esc(ui.editingNote.draft)}</textarea></label><div class="account-cash-note-actions"><button type="button" class="compact-button" data-save-cash-note="${esc(item.id)}"${ui.historySaving ? " disabled" : ""}>${esc(t(ui.historySaving ? "Saving…" : "Save note"))}</button><button type="button" class="secondary compact-button" data-cancel-cash-note${ui.historySaving ? " disabled" : ""}>${esc(t("Cancel"))}</button></div>`
      : `<p class="account-cash-history-note">${esc(item.note || t("No note"))}</p>`}${classifying ? accountCashClassificationForm(item, ui) : ""}
      ${canWrite() && !editing && !classifying ? `<div class="account-cash-note-actions"><button type="button" class="secondary compact-button" data-edit-cash-note="${esc(item.id)}">${esc(t("Edit note"))}</button>${balance ? `<button type="button" class="secondary compact-button" data-classify-cash="${esc(item.id)}">${esc(t(item.classified_action ? "Change classification" : "Classify adjustment"))}</button>` : ""}</div>` : ""}</article>`;
  }).join("") : ui.historyLoaded && !ui.historyLoading && !ui.historyError ? `<p class="section-note">${esc(t("No cash updates recorded for this account."))}</p>` : "";
}

function accountCashClassificationForm(item, ui) {
  const choices = [["", "Unclassified"], ...Object.entries(CASH_ACTIVITY)
    .filter(([key, entry]) => key !== "transfer" && entry.sign === Math.sign(item.delta))
    .map(([key, entry]) => [key, entry.label])];
  const disabled = ui.historySaving ? " disabled" : "";
  return `<label class="field account-cash-kind"><span>${esc(t("Cash action for reports"))}</span><select data-cash-classification-input${disabled}>${choices.map(([key, label]) =>
    `<option value="${esc(key)}"${key === ui.editingClassification.draft ? " selected" : ""}>${esc(t(label))}</option>`).join("")}</select></label>
    <p class="section-note">${esc(t("Classification changes period profit and keeps the recorded cash balance."))}</p>
    <div class="account-cash-note-actions"><button type="button" class="compact-button" data-save-cash-classification="${esc(item.id)}"${disabled}>${esc(t(ui.historySaving ? "Saving…" : "Save classification"))}</button>
    <button type="button" class="secondary compact-button" data-cancel-cash-classification${disabled}>${esc(t("Cancel"))}</button></div>`;
}

async function loadAccountCashHistory() {
  const ui = accountCashUi(), accountId = ui.accountId;
  if (!accountId || ui.historySaving || ui.saving) return;
  const version = (ui.historyVersion || 0) + 1;
  ui.historyVersion = version; ui.historyLoading = true; ui.historyError = "";
  renderAccountCashHistory();
  try {
    const response = await api(`/api/local/accounts/${encodeURIComponent(accountId)}/cash-updates`);
    if (!accountCashSessionActive(ui) || ui.accountId !== accountId || ui.historyVersion !== version) return;
    ui.history = Array.isArray(response.items) ? response.items : []; ui.historyLoaded = true;
    ui.editingNote = null; ui.editingClassification = null;
  } catch {
    if (accountCashSessionActive(ui) && ui.accountId === accountId && ui.historyVersion === version) ui.historyError = "Cash update history could not be loaded. Use Reload history to retry.";
  } finally {
    if (accountCashSessionActive(ui) && ui.accountId === accountId && ui.historyVersion === version) { ui.historyLoading = false; renderAccountCashHistory(); }
  }
}

async function saveAccountCashHistoryNote(id) {
  const ui = accountCashUi(), edit = ui.editingNote;
  if (!canWrite() || !edit || edit.id !== id || ui.historySaving || ui.saving) return;
  ui.historySaving = true; ui.historyError = ""; renderAccountCash();
  try {
    const item = await api(`/api/local/accounts/${encodeURIComponent(ui.accountId)}/cash-updates/${encodeURIComponent(id)}/note`,
      { method: "PUT", body: JSON.stringify({ note: edit.draft, note_revision: edit.revision }) });
    if (!accountCashSessionActive(ui)) return;
    ui.history = ui.history.map((row) => row.id === id ? item : row); ui.editingNote = null;
  } catch (error) {
    if (!accountCashSessionActive(ui)) return;
    ui.historyError = error.status === 409 ? "This note changed elsewhere. Copy your draft, then reload history before editing again." : "The note could not be saved. Your draft is kept; retry Save note.";
  } finally {
    if (accountCashSessionActive(ui)) {
      ui.historySaving = false; renderAccountCash();
      if (!ui.editingNote) $("accountCashHistoryList").querySelector(`[data-edit-cash-note="${CSS.escape(id)}"]`)?.focus({ preventScroll: true });
      else $("accountCashHistoryStatus").focus({ preventScroll: true });
    }
  }
}

async function saveAccountCashClassification(id) {
  const ui = accountCashUi(), edit = ui.editingClassification;
  if (!canWrite() || !edit || edit.id !== id || ui.historySaving || ui.saving || ui.historyLoading) return;
  ui.historySaving = true; ui.historyError = ""; renderAccountCash();
  try {
    const item = await api(`/api/local/accounts/${encodeURIComponent(ui.accountId)}/cash-updates/${encodeURIComponent(id)}/classification`,
      { method: "PUT", body: JSON.stringify({ action: edit.draft || null, note_revision: edit.revision }) });
    if (!accountCashSessionActive(ui)) return;
    ui.history = ui.history.map((row) => row.id === id ? item : row);
    ui.editingClassification = null;
    loadPortfolio().catch(() => {
      if (!accountCashSessionActive(ui)) return;
      ui.historyError = "Classification saved. Use Refresh to reload account history.";
      renderAccountCashHistory();
    });
  } catch (error) {
    if (!accountCashSessionActive(ui)) return;
    ui.historyError = error.status === 409 ? "This adjustment changed elsewhere. Reload history and classify it again."
      : error.reason === "invalid_cash_classification" ? "Choose an action that matches the direction of this cash adjustment."
      : "The classification could not be saved. Your choice is kept. Try again.";
  } finally {
    if (accountCashSessionActive(ui)) {
      ui.historySaving = false; renderAccountCash();
      if (ui.historyError) $("accountCashHistoryStatus").focus({ preventScroll: true });
      else $("accountCashHistoryList").querySelector(`[data-classify-cash="${CSS.escape(id)}"]`)?.focus({ preventScroll: true });
    }
  }
}

async function loadAccountCashDestination() {
  const ui = accountCashUi(), accountId = ui.destinationId;
  const version = (ui.destinationVersion || 0) + 1;
  ui.destinationVersion = version;
  ui.destinationContext = null;
  ui.destinationError = "";
  ui.destinationLoading = Boolean(accountId && ui.action === "transfer");
  renderAccountCash();
  if (!ui.destinationLoading) return;
  const current = () => accountCashSessionActive(ui) && ui.destinationVersion === version && ui.destinationId === accountId && ui.action === "transfer" && !$("accountCashModal").hidden;
  try {
    const context = await api(`/api/local/accounts/${encodeURIComponent(accountId)}/cash-balance`);
    if (!current()) return;
    ui.destinationContext = context;
    if (!context.available) ui.destinationError = "The destination balance is unavailable. Review that account, then reload current cash.";
  } catch {
    if (current()) ui.destinationError = "The destination balance could not be loaded. Reload current cash to retry.";
  } finally {
    if (current()) { ui.destinationLoading = false; renderAccountCash(); }
  }
}

async function loadAccountCash({ preserveTarget = false } = {}) {
  const ui = accountCashUi();
  if (!ui.accountId || ui.saving || ui.loading) return;
  const accountId = ui.accountId, version = (ui.loadVersion || 0) + 1;
  ui.loadVersion = version;
  ui.loading = true; ui.message = "";
  renderAccountCash();
  try {
    const context = await api(`/api/local/accounts/${encodeURIComponent(accountId)}/cash-balance`);
    if (!accountCashSessionActive(ui) || ui.loadVersion !== version || ui.accountId !== accountId || $("accountCashModal").hidden) return;
    ui.context = context;
    ui.pendingRequest = null; ui.needsReview = false; ui.saved = false;
    if (!preserveTarget || ui.draft.trim() === "") ui.draft = context.available && Number.isFinite(context.cash) ? String(context.cash) : "";
    if (!preserveTarget || !ui.activityDate) ui.activityDate = formatDate(context.effective_date);
    ui.message = preserveTarget && context.available ? ui.action
      ? "Current cash reloaded. Review the activity before saving." : "Current cash reloaded. Review the target and adjustment before saving." : "";
  } catch (error) {
    if (!accountCashSessionActive(ui) || ui.loadVersion !== version || ui.accountId !== accountId) return;
    ui.message = "Current cash could not be loaded. Reload current cash to retry.";
  } finally {
    if (accountCashSessionActive(ui) && ui.loadVersion === version && ui.accountId === accountId) { ui.loading = false; renderAccountCash(); }
  }
  if (preserveTarget && accountCashSessionActive(ui) && ui.loadVersion === version && ui.accountId === accountId && ui.action === "transfer") {
    await loadAccountCashDestination();
  }
}

async function openAccountCash(accountId, returnFocus = document.activeElement) {
  if (accountCashSaving()) return;
  const account = (state.localAccounts || []).find((entry) => String(entry.id) === String(accountId));
  if (!account) return;
  const ui = accountCashUi();
  Object.assign(ui, { accountId: String(accountId), context: null, loading: false, saving: false, saved: false,
    action: "", draft: "", amountDraft: "", activityDate: "", destinationId: "", destinationContext: null, destinationLoading: false, destinationError: "", receivedDraft: "",
    note: "", history: [], historyLoaded: false, historyLoading: false, historySaving: false, historyError: "", editingNote: null, editingClassification: null,
    pendingRequest: null, needsReview: false, message: "", returnFocus,
    entry: returnFocus?.dataset?.cashEntry || "" });
  $("accountCashAction").innerHTML = `<option value="">${esc(t("Set current balance"))}</option>`
    + Object.entries(CASH_ACTIVITY).map(([action, details]) => `<option value="${action}">${esc(t(details.label))}</option>`).join("");
  const otherAccounts = (state.localAccounts || []).filter((entry) => String(entry.id) !== ui.accountId);
  $("accountCashDestination").innerHTML = `<option value="">${esc(t(otherAccounts.length ? "Choose destination account" : "No other tracked accounts"))}</option>`
    + otherAccounts.map((entry) => `<option value="${esc(entry.id)}">${esc(accountLabel(entry))}${entry.currency ? ` · ${esc(entry.currency)}` : ""}</option>`).join("");
  $("accountCashAccount").textContent = accountLabel(account);
  $("accountCashHistory").open = false;
  const parent = returnFocus?.closest?.(".modal:not([hidden])");
  openModal("accountCashModal", returnFocus);
  if (parent && parent.id !== "accountCashModal") {
    $("accountCashModal").dataset.parentModalId = parent.id;
    parent.inert = true; parent.setAttribute("aria-hidden", "true");
  }
  renderAccountCash();
  await loadAccountCash();
  if (accountCashSessionActive(ui) && !$("accountCashModal").hidden) {
    const target = $("accountCashTarget");
    (target.disabled ? $("accountCashStatus") : target).focus({ preventScroll: true });
    if (!target.disabled) target.select();
  }
}

async function saveAccountCash(event) {
  event?.preventDefault();
  const ui = accountCashUi(), context = ui.context;
  if (ui.saving || ui.historySaving || ui.loading || ui.saved || ui.needsReview || !canWrite() || !context?.available) return;
  const details = accountCashActivityDetails(ui);
  if (!details.amountValid) {
    ui.message = details.action ? "Enter a positive amount in the account currency." : !ui.draft && !$("accountCashTarget").validity.badInput
      ? "Enter a cash balance." : "Enter a finite cash amount. Zero and negative balances are allowed.";
    renderAccountCash(); $("accountCashTarget").focus({ preventScroll: true }); return;
  }
  if (!details.dateValid || !details.transferReady) return;
  if (!ui.pendingRequest) {
    ui.pendingRequest = { note: ui.note || "", cash_revision: context.cash_revision, request_id: crypto.randomUUID() };
    if (details.action) Object.assign(ui.pendingRequest, { action: ui.action, amount: details.amount, date: details.date });
    else ui.pendingRequest.target_cash = details.amount;
    if (details.destination) {
      Object.assign(ui.pendingRequest, { to_account_id: ui.destinationId, to_cash_revision: ui.destinationContext.cash_revision });
      if (details.crossCurrency) ui.pendingRequest.received_amount = details.received;
    }
  }
  ui.saving = true; ui.message = ""; renderAccountCash();
  try {
    const result = await api(`/api/local/accounts/${encodeURIComponent(ui.accountId)}/cash-balance`, { method: "POST", body: JSON.stringify(ui.pendingRequest) });
    if (!accountCashSessionActive(ui)) return;
    ui.context = result; ui.saved = true; ui.pendingRequest = null;
    const updates = await Promise.allSettled([loadLocalAccounts({ renderDashboard: false }), loadPortfolio()]);
    if (!accountCashSessionActive(ui)) return;
    const account = (state.localAccounts || []).find((entry) => String(entry.id) === ui.accountId);
    if (account && String(state.editingAccountId) === String(account.id)) renderAccountEditCash(account);
    if (updates.some((entry) => entry.status === "rejected")) {
      ui.message = "Cash was saved. Some displayed totals could not reload. Close and use Refresh to retry.";
    } else {
      ui.saving = false;
      const message = t("Cash updated for {account}.").replace("{account}", account ? accountLabel(account) : $("accountCashAccount").textContent);
      if ($("accountsStatus")) $("accountsStatus").textContent = message;
      if ($("status")) $("status").textContent = message;
      closeModal($("accountCashModal"));
    }
  } catch (error) {
    if (!accountCashSessionActive(ui)) return;
    if (error.status === 409) {
      ui.needsReview = true;
      ui.message = { reason: error.reason, fallback: "The account cash changed. Reload current cash and review your target before saving again." };
    } else if (error.status >= 400 && error.status < 500) {
      ui.pendingRequest = null;
      ui.message = { reason: error.reason, fallback: "Cash could not be updated. Check the entered amount and reload current cash." };
      if ([401, 403].includes(error.status) || error.reason && !["invalid_target_cash", "invalid_cash_amount", "invalid_cash_date", "invalid_transfer_amount", "invalid_transfer_account", "invalid_cash_note"].includes(error.reason)) ui.needsReview = true;
    } else {
      ui.message = ui.action ? "The save outcome is unknown. Retry cash update sends the same request safely. Check Cash history before entering the activity again."
        : "The save outcome is unknown. Retry cash update sends the same request safely, or reload current cash before changing the target.";
    }
  } finally {
    if (accountCashSessionActive(ui)) {
      ui.saving = false;
      if (!$("accountCashModal").hidden) { renderAccountCash(); $("accountCashStatus").focus({ preventScroll: true }); }
    }
  }
}

if (typeof document !== "undefined") {
  document.addEventListener("toggle", (event) => {
    if (event.target.id === "accountCashHistory" && event.target.open && !accountCashUi().historyLoaded) loadAccountCashHistory().catch(() => {});
  }, true);
  document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-update-account-cash]");
    if (button && !button.disabled) openAccountCash(button.dataset.updateAccountCash, button).catch(() => {});
    if (event.target.closest("#accountCashReload")) loadAccountCash({ preserveTarget: true }).catch(() => {});
    const history = event.target.closest("[data-account-cash-history]");
    if (history) openAccountCash(history.dataset.accountCashHistory, history).then(() => { $("accountCashHistory").open = true; $("accountCashHistory").querySelector("summary").focus(); }).catch(() => {});
    if (event.target.closest("#accountCashHistoryReload")) loadAccountCashHistory().catch(() => {});
    const edit = event.target.closest("[data-edit-cash-note]");
    if (edit && canWrite()) {
      const ui = accountCashUi(), item = ui.history.find((row) => row.id === edit.dataset.editCashNote);
      if (item && !ui.historySaving) { ui.editingClassification = null; ui.editingNote = { id: item.id, draft: item.note || "", revision: item.note_revision }; renderAccountCashHistory(); $("accountCashHistoryList").querySelector("textarea")?.focus(); }
    }
    if (event.target.closest("[data-cancel-cash-note]")) { const ui = accountCashUi(); if (!ui.historySaving) { ui.editingNote = null; renderAccountCashHistory(); } }
    const save = event.target.closest("[data-save-cash-note]");
    if (save) saveAccountCashHistoryNote(save.dataset.saveCashNote).catch(() => {});
    const classify = event.target.closest("[data-classify-cash]");
    if (classify && canWrite()) {
      const ui = accountCashUi(), item = ui.history.find((row) => row.id === classify.dataset.classifyCash);
      if (item && !ui.historySaving && !ui.saving) {
        ui.editingNote = null; ui.historyError = "";
        ui.editingClassification = { id: item.id, draft: item.classified_action || "", revision: item.note_revision };
        renderAccountCashHistory(); $("accountCashHistoryList").querySelector("[data-cash-classification-input]")?.focus();
      }
    }
    const saveClassification = event.target.closest("[data-save-cash-classification]");
    if (saveClassification) saveAccountCashClassification(saveClassification.dataset.saveCashClassification).catch(() => {});
    if (event.target.closest("[data-cancel-cash-classification]")) {
      const ui = accountCashUi(), id = ui.editingClassification?.id;
      if (id && !ui.historySaving) {
        ui.editingClassification = null; renderAccountCashHistory();
        $("accountCashHistoryList").querySelector(`[data-classify-cash="${CSS.escape(id)}"]`)?.focus({ preventScroll: true });
      }
    }
  });
  document.addEventListener("change", (event) => {
    const { target } = event;
    if (target.id === "accountCashAction" || target.id === "accountCashDestination") {
      const ui = accountCashUi();
      if (ui.pendingRequest || ui.saving) return;
      ui.message = "";
      if (target.id === "accountCashAction") ui.action = target.value;
      else { ui.destinationId = target.value; ui.receivedDraft = ""; }
      loadAccountCashDestination().catch(() => {});
    }
    if (target.matches("[data-cash-classification-input]")) {
      const ui = accountCashUi();
      if (ui.editingClassification && !ui.historySaving) ui.editingClassification.draft = target.value;
    }
    if (target.id === "accountCashDate") {
      const ui = accountCashUi();
      if (ui.action && !ui.pendingRequest && !ui.saving) {
        ui.activityDate = formatDate(target.value); renderAccountCash();
      }
    }
  });
  document.addEventListener("input", (event) => {
    if (event.target.id === "accountCashNote") { const ui = accountCashUi(); if (!ui.saving && !ui.pendingRequest) ui.note = event.target.value; return; }
    if (event.target.matches("[data-cash-note-input]")) { const ui = accountCashUi(); if (ui.editingNote && !ui.historySaving) ui.editingNote.draft = event.target.value; return; }
    if (!["accountCashTarget", "accountCashDate", "accountCashReceived"].includes(event.target.id)) return;
    const ui = accountCashUi();
    if (ui.pendingRequest || ui.saving) return;
    const field = { accountCashTarget: ui.action ? "amountDraft" : "draft", accountCashDate: "activityDate", accountCashReceived: "receivedDraft" }[event.target.id];
    ui[field] = event.target.value; ui.message = ""; renderAccountCash();
  });
  document.addEventListener("submit", (event) => {
    if (event.target.id === "accountCashForm") saveAccountCash(event).catch(() => {});
  });
}
