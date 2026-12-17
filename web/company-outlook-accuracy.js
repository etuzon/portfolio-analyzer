// The history endpoint supplies all-company cohorts, even for a single ticker.
// Never substitute the mixed scorecard average or an individual evaluation grade.
function companyOutlookRateText(group, field) {
  const value = group[field];
  const hits = field === "always_neutral_accuracy_percent" ? group.always_neutral_matches : group.matched_count;
  // The gate uses unrounded values. For example, 37/42 has a lower bound
  // of 74.99961%, which would otherwise be displayed as meeting the target.
  const justBelow = value === group.target_accuracy_percent && (field === "accuracy_lower_bound_percent"
    ? group.failed_reasons?.includes("confidence_bound_below_target")
    : hits * 100 < group.target_accuracy_percent * group.eligible_count);
  return (justBelow ? "<" : "") + fmt(value, 2);
}

function companyOutlookReloadButton() {
  return `<button type="button" class="secondary compact-button" data-reload-outlook-history>${esc(t("Reload forecast history"))}</button>`;
}

function companyOutlookAccuracyHTML(item, data, expanded = false) {
  if (!item || item.peerResearch || !companyOutlookHasScore(item)) return "";
  const record = item.prediction_record || item;
  const model = item.model_version || item.baseline?.model_version;
  const direction = { positive: "Positive", neutral: "Neutral", negative: "Negative" }[item.direction];
  const label = direction ? `<strong>${esc(t("Forecast direction"))} · ${esc(t(direction))}</strong>` : "";
  const note = (message, retry = false) => `<div class="outlook-track outlook-track-note">${label}<span>${esc(t(message))}</span>${retry ? companyOutlookReloadButton() : ""}</div>`;
  if (item.backtest || record.mode === "historical" || item.baseline?.batch?.id ||
      item.baseline?.validation_evidence?.mode === "historical") {
    return note("Historical backtest. This result does not count toward forecast accuracy.");
  }
  if (model !== "report-outlook-v6") return note("Forecast accuracy is unavailable for this earlier model.");
  if (!direction || record.comparison_verified !== true ||
      (item.baseline?.validation_evidence?.mode ?? record.mode) !== "prospective" ||
      (item.evaluation_contract || item.baseline?.evaluation_contract)?.version !== "peer-revenue-margin-v1") {
    return note("This forecast has no verified prospective comparison rule.");
  }
  const months = record.horizon_months;
  if (!Number.isInteger(months) || months < 3 || months > 48) return note("The saved forecast window could not be verified.");
  const summary = `<summary>${esc(t("How accuracy is measured"))}</summary>`;
  const meaning = esc(t("A match means the predicted direction agreed with the next annual report on revenue growth and net margin versus the original peers. Always neutral uses the same results."));
  if (data?.refreshing) {
    return `<section class="outlook-track" aria-busy="true">
      <div class="outlook-track-head">${label}<span>${esc(t("Updating forecast accuracy…"))}</span></div>
      <details class="outlook-track-details"${expanded ? " open" : ""}>${summary}<p>${meaning}</p></details>
    </section>`;
  }
  const gate = data?.scorecard?.quality_gate;
  const group = gate?.by_horizon?.[months];
  const count = group?.eligible_count;
  const validCount = x => Number.isSafeInteger(x) && x >= 0;
  const validRate = x => Number.isFinite(x) && x >= 0 && x <= 100;
  const validDate = day => /^\d{4}-\d{2}-\d{2}$/.test(day) && Number.isFinite(Date.parse(day))
    && new Date(day).toISOString().slice(0, 10) === day;
  if (data?.refreshFailed || !group || gate.current_model_version !== model || group.current_model_version !== model ||
      group.horizon_months !== months || group.validation_method !== "prospective" ||
      group.evaluation_contract_version !== "peer-revenue-margin-v1" ||
      group.minimum_evaluated_predictions !== 30 || group.target_accuracy_percent !== 75 ||
      group.confidence_level_percent !== 95 || typeof group.passed !== "boolean" ||
      ![count, group.matched_count, group.always_neutral_matches, group.pending_count,
        group.withheld_count, group.excluded_count].every(validCount) ||
      group.matched_count > count || group.always_neutral_matches > count ||
      (group.passed && (count < 30 || group.validation_accuracy_percent < 75 || group.accuracy_lower_bound_percent < 75)) ||
      (count && (!validRate(group.validation_accuracy_percent) || !validRate(group.accuracy_lower_bound_percent)
        || !validRate(group.always_neutral_accuracy_percent)
        || Math.abs(group.validation_accuracy_percent - 100 * group.matched_count / count) > 0.005001
        || Math.abs(group.always_neutral_accuracy_percent - 100 * group.always_neutral_matches / count) > 0.005001
        || group.accuracy_lower_bound_percent > group.validation_accuracy_percent
        || !validDate(group.evaluated_from) || !validDate(group.evaluated_to) || group.evaluated_from > group.evaluated_to))) {
    return note("Forecast accuracy unavailable. Reload forecast history to retry.", !data?.refreshFailed);
  }

  const scope = t("Annual model v6 · All companies · {months} months").replace("{months}", fmt(months, 0));
  const status = group.passed ? "Validation criteria met" : "Not validated";
  const rate = (hits, field) => `<bdi dir="ltr">${esc(fmt(hits, 0))}/${esc(fmt(count, 0))} · ${esc(companyOutlookRateText(group, field))}%</bdi>`;
  const dates = [...new Set([group.evaluated_from, group.evaluated_to])].map(day => day && formatDate(day)).join(" – ");
  const tally = (title, n) => `<span>${esc(t(title))} <bdi>${esc(fmt(n, 0))}</bdi></span>`;
  const limitation = !count ? "No eligible annual outcomes have been graded yet."
    : count < group.minimum_evaluated_predictions ? "Too few results to assess reliability."
    : group.passed ? "Past matches cannot predict the outcome for one company."
    : "The match rate or its statistical lower bound falls short of the validation target.";
  return `<section class="outlook-track" aria-label="${esc(t("Forecast accuracy"))}">
    <div class="outlook-track-head">${label}<span>${esc(scope)}</span></div>
    <div class="outlook-track-line">
      <span>${esc(t("Forecast accuracy"))} <strong>${count ? rate(group.matched_count, "validation_accuracy_percent") : esc(t("Awaiting results"))}</strong></span>
      ${count ? `<span>${esc(t("Always neutral"))} ${rate(group.always_neutral_matches, "always_neutral_accuracy_percent")}</span>` : ""}
      <span class="outlook-track-status">${esc(t(status))}</span>
    </div>
    <div class="outlook-track-line">
      ${count ? `<span>${esc(t("Evaluated"))} <bdi dir="ltr">${esc(dates)}</bdi></span>` : ""}
      <span>${esc(t(limitation))}</span>
    </div>
    <details class="outlook-track-details"${expanded ? " open" : ""}>
      ${summary}
      <div class="outlook-track-line">
        ${tally("Eligible results", count)}${tally("Pending reports", group.pending_count)}
        ${tally("Grades withheld", group.withheld_count)}${tally("Excluded forecasts", group.excluded_count)}
      </div>
      <p>${meaning}</p>
      <p>${esc(t("Only forecasts recorded before the results were known count. Pending reports and incomplete comparisons have no grade. Exclusions include backtests, repeats and unverified records."))}</p>
      ${count ? `<p>${esc(t("95% Wilson lower bound"))} <bdi dir="ltr">${esc(companyOutlookRateText(group, "accuracy_lower_bound_percent"))}%</bdi>. ${esc(t("This estimates how low the match rate could be given the sample size."))}</p>` : ""}
      <p>${esc(t("Validation requires at least 30 eligible results and both the match rate and its lower bound to reach 75%. Shared companies and industries can limit the evidence."))}</p>
      <p>${esc(t("This track record gives no probability that this forecast will be right or that the stock will rise."))}</p>
    </details>
  </section>`;
}

function renderCompanyOutlookAccuracy() {
  const host = $("companyOutlookAccuracy");
  if (!host) return;
  const item = state.companyOutlook;
  const id = item?.prediction_record?.id;
  const same = id && host.dataset?.predictionId === id;
  const focused = same && document.activeElement === host.querySelector("summary");
  const expanded = same && host.querySelector("details")?.open;
  host.innerHTML = item?.prediction_record ? companyOutlookAccuracyHTML(item, state.companyOutlookHistoryData, expanded) : "";
  host.hidden = !host.innerHTML;
  if (host.dataset) host.dataset.predictionId = id || "";
  if (focused) host.querySelector("summary")?.focus({ preventScroll: true });
}
