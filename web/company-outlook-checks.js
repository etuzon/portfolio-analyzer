/* Global checks of saved forecasts and their optional recurring schedule. */
(() => {
  "use strict";

  const endpoint = "/api/company-outlook/report-checks";
  const frequencies = ["daily", "weekly", "monthly"];
  const labels = {
    completed: "Report check complete.",
    partial: "Report check finished with incomplete results.",
    failed: "Report check failed.",
    interrupted: "The app restarted before the report check finished.",
    skipped: "Scheduled report check skipped.",
  };
  const failureReasons = {
    owner_not_authorized: "The schedule owner no longer has editing permission. An Admin or Operator can save the schedule again.",
    interrupted: labels.interrupted,
    worker_start_failed: "The report check could not start. Try again.",
    check_failed: "The report check could not finish. Try again.",
  };
  let view = createView();

  function createView() {
    return { data: null, timer: null, version: 0, loading: false, starting: false, saving: false, dirty: false, readError: false, startUncertain: false, message: "", scheduleMessage: "" };
  }

  function writable() {
    return canWrite() && !currentUser()?.must_change_password;
  }

  function visible() {
    return Boolean(currentUser() && !document.hidden && $("researchModal")?.hidden === false && $("researchOutlookPanel")?.hidden === false);
  }

  function text(key, values = {}) {
    return Object.entries(values).reduce((label, [name, value]) => label.replaceAll(`{${name}}`, String(value)), t(key));
  }

  function dateTime(value, timezone) {
    return globalThis.AIResearchFormatting?.dateTime(value, timezone) || formatBackupDateTime(value);
  }

  const isolateLtr = (value) => `\u2066${value}\u2069`;

  function running() {
    return view.starting || view.data?.run?.status === "running";
  }

  function resultText(run) {
    if (!run) return "";
    const totals = { checked: run.checked || 0, total: run.total || 0, evaluated: run.evaluated || 0,
      pending: run.pending || 0, inconclusive: run.inconclusive || 0, failed: run.failed || 0 };
    if (run.status === "running") return text("Checking reports for saved forecasts. {checked} of {total} checked.", totals);
    const summary = [t(run.trigger === "scheduled" ? "Scheduled report check" : "Manual report check")];
    if (run.finished_at) summary.push(isolateLtr(dateTime(run.finished_at, view.data?.schedule?.timezone)));
    summary.push(t(failureReasons[run.failure_reason] || labels[run.status] || labels.failed));
    if (totals.total) {
      summary.push(text("{checked} of {total} forecasts checked.", totals));
      summary.push(text("{evaluated} evaluated · {pending} awaiting report · {inconclusive} inconclusive · {failed} failed", totals));
    } else if (run.status === "completed") {
      summary.push(t("No pending forecasts to check."));
    }
    if (run.failed_symbols?.length) summary.push(text("Checks failed for {companies}.", { companies: isolateLtr(run.failed_symbols.join(", ")) }));
    if (run.alerts) summary.push(text("Report alarms added ({count}).", { count: run.alerts }));
    return summary.join(" ");
  }

  function render() {
    const button = $("checkAllCompanyReports");
    if (!button) return;
    const schedule = view.data?.schedule;
    button.disabled = !writable() || !schedule || view.saving || running();
    button.textContent = t(running() ? "Checking…" : "Check all company reports");
    $("refreshCompanyReportCheck").hidden = !view.readError && !view.startUncertain;
    $("refreshCompanyReportCheck").disabled = view.loading;
    const status = $("companyOutlookReportCheckStatus");
    const statusText = [
      view.message ? t(view.message) : "", resultText(view.data?.run),
      view.readError ? t("Could not check progress. Select Check progress to retry.") : "",
      view.loading && !schedule ? t("Loading report checks…") : "",
    ].filter(Boolean).join(" ");
    if (status.textContent !== statusText) status.textContent = statusText;
    $("companyOutlookReportScheduleForm").hidden = !schedule;
    $("companyOutlookReportScheduleForm").querySelector("fieldset").disabled = !writable() || view.saving || view.starting;
    $("companyOutlookReportScheduleStatus").textContent = view.scheduleMessage ? t(view.scheduleMessage) : "";
    $("companyOutlookReportNextRun").textContent = !schedule ? "" : !schedule.enabled ? t("Automatic schedule disabled")
      : schedule.next_run ? text("Next report check {time}", { time: isolateLtr(`${dateTime(schedule.next_run, schedule.timezone)} · ${schedule.timezone}`) })
        : t("Next run unavailable");
    for (const control of $("companyOutlookHistory")?.querySelectorAll("[data-evaluate-company-outlook]") || []) {
      const checking = state.companyOutlookEvaluationUi?.[control.dataset.evaluateCompanyOutlook]?.status === "checking";
      control.disabled = !writable() || running() || checking;
    }
  }

  function mountSchedule(schedule) {
    ScheduleEditor.mount($("companyOutlookReportScheduleEditor"), schedule, { translate: t, editable: writable(), frequencies });
    $("companyOutlookReportAlerts").checked = schedule.alerts_enabled !== false;
  }

  function adopt(data, replaceSchedule = false) {
    const previous = view.data;
    view.data = data;
    const formValues = (schedule = {}) => [schedule.enabled, schedule.alerts_enabled, schedule.timezone, schedule.schedule_config];
    if (data.schedule && (!previous || replaceSchedule || !view.dirty && JSON.stringify(formValues(previous.schedule)) !== JSON.stringify(formValues(data.schedule)))) {
      mountSchedule(data.schedule);
    }
    const run = data.run;
    if (run?.finished_at && run.finished_at !== previous?.run?.finished_at) {
      const current = view;
      loadCompanyOutlookHistory(state.companyOutlookHistorySymbol || "").catch(() => {
        if (view !== current || view.data?.run?.finished_at !== run.finished_at) return;
        view.message = "The check finished, but the history totals could not be refreshed.";
        render();
      });
      if (run.alerts) loadAlerts().catch(() => {});
    }
  }

  function schedulePoll() {
    clearTimeout(view.timer);
    if (!visible()) return;
    const interval = running() ? 2000 : view.data?.schedule?.enabled ? 30000 : 0;
    if (interval) view.timer = setTimeout(load, interval);
  }

  async function load() {
    const active = view;
    if (!visible() || active.loading || active.saving || active.starting) return;
    const version = active.version;
    active.loading = true;
    render();
    try {
      const result = await api(endpoint, { signal: AbortSignal.timeout(15000) });
      if (view !== active || version !== active.version) return;
      const progressFocused = document.activeElement === $("refreshCompanyReportCheck");
      active.readError = false;
      if (active.startUncertain) {
        active.startUncertain = false;
        active.message = result.run?.status === "running" ? "" : "No report check is running. You can start a check now.";
      }
      adopt(result);
      if (progressFocused) $("companyOutlookReportCheckStatus").focus({ preventScroll: true });
    } catch {
      if (view === active && version === active.version) active.readError = true;
    } finally {
      if (view === active) {
        active.loading = false;
        render();
        schedulePoll();
      }
    }
  }

  async function start() {
    const active = view;
    if (!writable() || !active.data || active.saving || running()) return;
    active.version++;
    active.starting = true;
    active.startUncertain = false;
    active.message = "";
    render();
    try {
      const result = await api(endpoint, { method: "POST", body: "{}", signal: AbortSignal.timeout(30000) });
      if (view !== active) return;
      active.readError = false;
      adopt(result);
    } catch (error) {
      if (view !== active) return;
      active.message = error.status === 409 ? "Another company report check is active. Try again after it finishes."
        : "Could not start the report check. Check progress before retrying.";
      active.startUncertain = error.status !== 409;
    } finally {
      if (view === active) {
        active.starting = false;
        render();
        schedulePoll();
      }
    }
  }

  async function save(event) {
    event.preventDefault();
    const active = view;
    if (!writable() || !active.data || active.saving || active.starting) return;
    let recurrence;
    try {
      recurrence = ScheduleEditor.read($("companyOutlookReportScheduleEditor"));
    } catch {
      return; // The shared editor identifies and focuses the invalid input.
    }
    active.version++;
    active.saving = true;
    active.scheduleMessage = "Saving schedule…";
    render();
    try {
      const data = await api(`${endpoint}/schedule`, { method: "PUT", signal: AbortSignal.timeout(30000), body: JSON.stringify({
        ...recurrence, alerts_enabled: $("companyOutlookReportAlerts").checked,
      }) });
      if (view !== active) return;
      active.dirty = false;
      active.scheduleMessage = "Schedule saved.";
      adopt(data, true);
      loadAlerts().catch(() => {});
    } catch {
      if (view === active) active.scheduleMessage = "Could not save the report schedule. Your changes are still here. Try again.";
    } finally {
      if (view === active) {
        active.saving = false;
        render();
        schedulePoll();
      }
    }
  }

  function relocalize() {
    const editor = $("companyOutlookReportScheduleEditor");
    if (editor && view.data?.schedule) {
      const focused = document.activeElement;
      const field = editor.contains(focused) ? focused.dataset.scheduleField : "";
      const value = focused?.value;
      ScheduleEditor.relocalize(editor, t);
      if (field) {
        [...editor.querySelectorAll("[data-schedule-field]")].find((control) =>
          control.dataset.scheduleField === field && (control.type !== "checkbox" || field === "enabled" || control.value === value))?.focus({ preventScroll: true });
      }
    }
    render();
  }

  function reset() {
    clearTimeout(view.timer);
    view = createView();
    const panel = $("companyOutlookReportSchedule");
    if (panel) panel.open = false;
    $("companyOutlookReportScheduleEditor")?.replaceChildren();
    render();
  }

  document.addEventListener("visibilitychange", () => {
    if (visible()) load();
    else clearTimeout(view.timer);
  });
  document.addEventListener("click", (event) => {
    if (event.target.closest("#checkAllCompanyReports")) start();
    if (event.target.closest("#refreshCompanyReportCheck")) load();
  });
  const form = document.getElementById("companyOutlookReportScheduleForm");
  function changeDraft() {
    view.dirty = true;
    view.scheduleMessage = "";
    render();
  }
  form?.addEventListener("input", changeDraft);
  form?.addEventListener("change", changeDraft);
  form?.addEventListener("submit", save);

  globalThis.CompanyOutlookReportChecks = { open: load, pause: () => clearTimeout(view.timer), render, relocalize, reset, running };
})();
