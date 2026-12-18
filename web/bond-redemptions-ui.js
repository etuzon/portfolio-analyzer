"use strict";

function bondRedemptionPath(detail) {
  return "/api/local/bond-redemption-schedule?" + new URLSearchParams({
    symbol: detail.symbol, stock_market: detail.market,
  });
}

function activeBondRedemption(detail, editor) {
  return state.positionTransactionsDetail === detail && detail.redemptionEditor === editor
    && !$("positionTransactionsModal").hidden;
}

function redemptionPercentUnits(value) {
  const text = String(value).trim().replace(",", ".");
  if (!/^(?:\d{1,3}(?:\.\d{1,4})?|\.\d{1,4})$/.test(text)) return null;
  const units = Math.round(Number(text) * 10000);
  return units > 0 && units < 1000000 ? units : null;
}

function bondMaturityRemainder(schedule, parts) {
  const units = parts.map(row => redemptionPercentUnits(row.percent));
  if (units.includes(null)) return "";
  const remaining = 1000000 - units.reduce((sum, amount) => sum + amount, 0);
  if (remaining <= 0 || !schedule.maturity_date) return "";
  return t("{percent}% at maturity on {date}")
    .replace("{percent}", fmt(remaining / 10000, 4)).replace("{date}", formatDate(schedule.maturity_date));
}

function renderBondRedemptions(detail) {
  const editor = detail.redemptionEditor;
  if (!activeBondRedemption(detail, editor)) return;
  const content = $("bondRedemptionContent");
  $("bondRedemptionStatus").textContent = editor.message ? t(editor.message) : "";
  const schedule = editor.saved;
  if (!schedule) {
    content.innerHTML = editor.loading ? "" : `<button class="secondary compact-button" type="button" data-bond-redemption="reload">${esc(t("Retry"))}</button>`;
    return;
  }
  const summary = schedule.maturity_date ? `
    ${schedule.parts.length ? `<ul class="bond-redemption-dates">${schedule.parts.map(row => `<li><bdi>${esc(formatDate(row.date))}</bdi> · <bdi>${esc(fmt(row.percent, 4))}%</bdi></li>`).join("")}</ul>` : ""}
    <p class="section-note">${esc(bondMaturityRemainder(schedule, schedule.parts))}</p>`
    : `<p class="section-note">${esc(t("Save a bond maturity date before adding installments"))}</p>`;
  const disabled = editor.saving || editor.loading || editor.conflict ? " disabled" : "";
  const draft = editor.draft;
  const scope = `<p class="section-note">${esc(t("Applies to this bond in all accounts. Confirm repayments with your broker."))}</p>`;
  if (!draft || !canWrite()) {
    content.innerHTML = summary + scope + (canWrite() && schedule.maturity_date
      ? `<button class="secondary compact-button" type="button" data-bond-redemption="edit">${esc(t("Edit schedule"))}</button>` : "");
    return;
  }
  const rows = draft.map((row, index) => `<div class="bond-redemption-row" data-redemption-row="${index}">
    <label><span>${esc(t("Redemption date"))}</span><input id="bondRedemptionDate${index}" data-redemption-field="date" class="date-field" inputmode="numeric" dir="ltr"
      placeholder="dd/mm/yyyy" value="${esc(row.date)}"${editor.saving || editor.loading ? " disabled" : ""} aria-describedby="bondRedemptionStatus" /></label>
    <label><span>${esc(t("% of original principal"))}</span><input id="bondRedemptionPercent${index}" data-redemption-field="percent" inputmode="decimal" dir="ltr"
      value="${esc(row.percent)}"${editor.saving || editor.loading ? " disabled" : ""} aria-describedby="bondRedemptionStatus" /></label>
    <button class="secondary compact-button" type="button" data-bond-redemption="remove" data-redemption-index="${index}"${editor.saving || editor.loading ? " disabled" : ""}>${esc(t("Remove installment"))}</button>
  </div>`).join("");
  content.innerHTML = summary + scope + `<form id="bondRedemptionForm" novalidate>
    <p class="section-note">${esc(t("Enter installments before maturity. The remaining principal is due at maturity."))}</p>
    <div class="bond-redemption-rows">${rows}</div>
    <p id="bondRedemptionRemainder" class="section-note">${esc(bondMaturityRemainder(schedule, draft))}</p>
    <div class="bond-redemption-actions">
      <button class="secondary compact-button" type="button" data-bond-redemption="add"${editor.saving || editor.loading || draft.length >= 120 ? " disabled" : ""}>${esc(t("Add installment"))}</button>
      <button class="secondary compact-button" type="button" data-bond-redemption="default"${editor.saving || editor.loading || !draft.length ? " disabled" : ""}>${esc(t("Use default"))}</button>
      <button class="compact-button" type="submit"${disabled}>${esc(t("Save schedule"))}</button>
      <button class="secondary compact-button" type="button" data-bond-redemption="cancel"${editor.saving || editor.loading ? " disabled" : ""}>${esc(t("Cancel"))}</button>
      ${editor.conflict ? `<button class="secondary compact-button" type="button" data-bond-redemption="reload"${editor.loading ? " disabled" : ""}>${esc(t("Reload schedule"))}</button>` : ""}
    </div>
  </form>`;
}

async function loadBondRedemptionSchedule(detail) {
  const editor = detail.redemptionEditor;
  if (detail.assetClass !== "BOND" || !editor || editor.loading || editor.saving) return;
  editor.loading = true;
  editor.message = "Loading redemption schedule…";
  renderBondRedemptions(detail);
  try {
    const saved = await api(bondRedemptionPath(detail));
    if (!activeBondRedemption(detail, editor)) return;
    editor.saved = saved;
    editor.conflict = false;
    editor.message = editor.draft ? "Review the saved schedule before saving your edits." : "";
  } catch {
    if (activeBondRedemption(detail, editor)) editor.message = "Could not load the redemption schedule. Try again.";
  } finally {
    editor.loading = false;
    renderBondRedemptions(detail);
  }
}

function openBondRedemptions(detail) {
  const panel = $("positionBondRedemptions");
  panel.hidden = detail.assetClass !== "BOND";
  panel.open = false;
  $("bondRedemptionContent").replaceChildren();
  $("bondRedemptionStatus").textContent = "";
  if (panel.hidden) return;
  detail.redemptionEditor = { saved: null, draft: null, loading: false, saving: false, conflict: false, message: "" };
  loadBondRedemptionSchedule(detail);
}

function validateBondRedemptionDraft(editor) {
  const invalid = (index, field, message) => ({ index, field, message });
  const dates = new Set();
  let total = 0;
  const parts = [];
  for (const [index, row] of editor.draft.entries()) {
    const date = parseDateInput(row.date) || "";
    const units = redemptionPercentUnits(row.percent);
    if (!date) return invalid(index, "Date", "Enter a valid date in dd/mm/yyyy.");
    if (date >= editor.saved.maturity_date) return invalid(index, "Date", "Installment dates must be before maturity");
    if (dates.has(date)) return invalid(index, "Date", "Each installment needs a different date");
    if (units === null) return invalid(index, "Percent", "Enter a percentage above zero with up to four decimal places.");
    total += units;
    if (total >= 1000000) return invalid(index, "Percent", "Installments must leave some principal for maturity");
    dates.add(date);
    parts.push({ date, percent: units / 10000 });
  }
  return { parts };
}

async function saveBondRedemptionSchedule(detail) {
  const editor = detail.redemptionEditor;
  if (!canWrite() || !editor?.draft || editor.saving || editor.loading || editor.conflict) return;
  const { parts, index, field, message } = validateBondRedemptionDraft(editor);
  if (!parts) {
    editor.message = message;
    $("bondRedemptionStatus").textContent = t(message);
    const input = $(`bondRedemption${field}${index}`);
    input?.setAttribute("aria-invalid", "true");
    if (field === "Date") focusWithoutDatePicker(input);
    else input?.focus();
    return;
  }
  editor.saving = true;
  editor.message = "Saving redemption schedule…";
  renderBondRedemptions(detail);
  try {
    const saved = await api(bondRedemptionPath(detail), {
      method: "PUT", body: JSON.stringify({ expected_revision: editor.saved.revision, parts }),
    });
    portfolioCardState.key = "";
    syncPortfolioCard();
    if (!activeBondRedemption(detail, editor)) return;
    editor.saved = saved;
    editor.draft = null;
    editor.message = "Redemption schedule saved.";
  } catch (error) {
    if (!activeBondRedemption(detail, editor)) return;
    editor.conflict = error.status === 409;
    editor.message = editor.conflict ? "Redemption schedule changed. Reload it and try again."
      : "Could not save the redemption schedule. Try again.";
  } finally {
    editor.saving = false;
    renderBondRedemptions(detail);
    if (activeBondRedemption(detail, editor)) {
      const selector = editor.conflict ? '[data-bond-redemption="reload"]'
        : editor.draft ? "#bondRedemptionForm button[type='submit']" : '[data-bond-redemption="edit"]';
      $("bondRedemptionContent").querySelector(selector)?.focus();
    }
  }
}

document.addEventListener("input", event => {
  const field = event.target.dataset.redemptionField;
  const detail = state.positionTransactionsDetail;
  const editor = detail?.redemptionEditor;
  if (!field || !editor?.draft) return;
  const index = Number(event.target.closest("[data-redemption-row]").dataset.redemptionRow);
  editor.draft[index][field] = event.target.value;
  event.target.removeAttribute("aria-invalid");
  $("bondRedemptionRemainder").textContent = bondMaturityRemainder(editor.saved, editor.draft);
});

document.addEventListener("click", event => {
  const button = event.target.closest("[data-bond-redemption]");
  const detail = state.positionTransactionsDetail;
  const editor = detail?.redemptionEditor;
  if (!button || !editor || editor.loading || editor.saving) return;
  const action = button.dataset.bondRedemption;
  if (action === "reload") {
    loadBondRedemptionSchedule(detail);
    return;
  }
  if (!canWrite()) return;
  editor.message = "";
  let focus = "";
  if (action === "edit") {
    editor.draft = editor.saved.parts.map(row => ({ date: formatDate(row.date), percent: String(row.percent) }));
    focus = editor.draft.length ? "#bondRedemptionDate0" : '[data-bond-redemption="add"]';
  } else if (action === "cancel") {
    editor.draft = null;
    editor.conflict = false;
    focus = '[data-bond-redemption="edit"]';
  } else if (action === "add") {
    editor.draft.push({ date: "", percent: "" });
    focus = `#bondRedemptionDate${editor.draft.length - 1}`;
  } else if (action === "remove") {
    const index = Number(button.dataset.redemptionIndex);
    editor.draft.splice(index, 1);
    focus = editor.draft.length ? `#bondRedemptionDate${Math.min(index, editor.draft.length - 1)}` : '[data-bond-redemption="add"]';
  } else if (action === "default") {
    editor.draft = [];
    focus = '[data-bond-redemption="add"]';
  }
  renderBondRedemptions(detail);
  if (focus) {
    const target = $("bondRedemptionContent").querySelector(focus);
    if (target?.classList.contains("date-field")) focusWithoutDatePicker(target);
    else target?.focus();
  }
});

document.addEventListener("submit", event => {
  if (event.target.id !== "bondRedemptionForm") return;
  event.preventDefault();
  const detail = state.positionTransactionsDetail;
  if (detail) saveBondRedemptionSchedule(detail);
});
