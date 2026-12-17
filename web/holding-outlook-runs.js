(() => {
  "use strict";

  const endpoint = "/api/company-outlook/holdings";
  const modes = ["annual", "recent"];
  const titles = { annual: "Financial reports", recent: "Company news" };
  const frequencies = { annual: ["daily", "weekly", "monthly"], recent: ["hourly", "daily", "weekly", "monthly"] };
  const runLabels = {
    completed: "Outlook check complete.",
    partial: "Outlook check finished with incomplete results.",
    failed: "Outlook check failed.",
    interrupted: "The app restarted before the outlook check finished.",
  };
  const failureReasons = {
    owner_not_authorized: "The schedule owner no longer has editing permission. An Admin or Operator can save the schedule again.",
    worker_start_failed: "The outlook check could not start. Try again.",
    interrupted: runLabels.interrupted,
  };
  const itemLabels = {
    scored: "Score available",
    reused: "Existing score retained",
    unavailable: "Not available",
    failed: "Check failed",
  };
  const reasons = {
    annual_listing_unavailable: "This listing is outside the annual report source coverage.",
    annual_reports_unavailable: "A usable annual report is unavailable.",
    annual_filing_date_unavailable: "The annual report filing date could not be verified.",
    annual_comparison_unavailable: "Comparable annual evidence is insufficient for a forecast.",
    annual_analysis_failed: "The annual report check failed.",
    quarterly_listing_unavailable: "This listing is outside the quarterly report source coverage.",
    quarterly_reports_unavailable: "Comparable quarterly evidence is unavailable.",
    quarterly_analysis_failed: "The quarterly report check failed.",
    news_listing_unavailable: "This listing is outside the company news source coverage.",
    news_unavailable: "Official disclosure coverage is unavailable.",
    quarterly_comparison_unavailable: "Quarterly results or disclosure coverage were insufficient for the peer score.",
    check_failed: "Could not check this listing.",
  };
  const reportLabels = {
    annual_status: { scored: "Forecast saved", reused: "Existing forecast retained" },
    quarter_status: { scored: "Quarterly reports refreshed", reused: "Existing quarterly reports retained" },
  };
  const toolbar = $("holdingOutlookToolbar");
  if (!toolbar) return;
  const modal = $("holdingOutlookRunsModal");
  const runButton = $("runHoldingOutlooks");
  const manage = $("manageHoldingOutlooks");
  const title = $("holdingOutlookRunsTitle");
  const toolbarStatus = $("holdingOutlookToolbarStatus");
  const modalStatus = $("holdingOutlookRunsStatus");
  const refreshButton = $("refreshHoldingOutlookRuns");
  const panels = Object.fromEntries(modes.map(mode => [mode, modal.querySelector(`[data-holding-outlook-mode="${mode}"]`)]));
  const field = (mode, name) => panels[mode].querySelector(`[data-holding-outlook-${name}]`);
  const iso = value => `\u2066${value}\u2069`;
  const writable = () => canWrite() && !currentUser()?.must_change_password;
  const text = (key, replacements) => Object.entries(replacements)
    .reduce((label, [name, value]) => label.replaceAll(`{${name}}`, String(value)), t(key));
  const dateTime = (value, timezone) => globalThis.AIResearchFormatting?.dateTime(value, timezone) || formatBackupDateTime(value);
  let view = createView();

  function createView() {
    return {
      data: null, timer: null, reading: false, mutation: null, sequence: 0, readError: false, startUncertain: false,
      drafts: { annual: {}, recent: {} },
    };
  }

  function writeStatus(node, label) {
    if (node.textContent !== label) node.textContent = label;
    node.hidden = !label;
  }

  function runStatus(run, schedule) {
    if (!run) return t("No outlook check has run yet.");
    const count = text("{checked} of {total} listings checked", { checked: fmt(run.checked || 0, 0), total: fmt(run.total || 0, 0) });
    if (run.status === "running") return `${t("Checking…")} · ${count}`;
    const result = [t(failureReasons[run.failure_reason] || runLabels[run.status] || runLabels.failed)];
    if (run.finished_at) result.push(iso(dateTime(run.finished_at, schedule?.timezone)));
    if (run.total) result.push(count);
    else if (run.status === "completed") result.push(t("No open stock or RSU holdings to check."));
    return result.join(" · ");
  }

  function renderItems(mode, items) {
    const list = field(mode, "items");
    const html = items.map(item => {
      const identity = item.market ? `${item.symbol} · ${item.market}` : item.symbol;
      const numeric = Number.isFinite(item.score) ? ` · ${iso(outlookScoreText(item.score))}` : "";
      const date = item.date ? ` · ${iso(formatDate(item.date.slice(0, 10)))}` : "";
      const explanations = [...new Set([item.reason, item.annual_reason, item.quarter_reason])]
        .flatMap(code => reasons[code] ? [t(reasons[code])] : []);
      const reportStatus = Object.entries(reportLabels).flatMap(([name, labels]) => {
        const status = item[name];
        if (!status) return [];
        const outcome = t(labels[status] || itemLabels[status] || "Not available");
        return [text(name === "annual_status" ? "Annual forecast · {status}" : "Quarterly reports · {status}", { status: outcome })];
      });
      const outcome = reportStatus.length ? reportStatus.join(" · ") : t(itemLabels[item.status] || "Not available");
      return `<li><bdi dir="ltr">${esc(identity)}</bdi><span>${esc(outcome + numeric + date)}
        ${explanations.map(explanation => `<small>${esc(explanation)}</small>`).join("")}</span></li>`;
    }).join("");
    const draft = view.drafts[mode];
    if (draft.itemsHtml !== html) {
      list.innerHTML = html;
      draft.itemsHtml = html;
    }
    field(mode, "results").hidden = !items.length;
  }

  function render() {
    toolbar.hidden = !currentUser();
    const { runs, schedules } = view.data || {};
    const bothRunning = modes.every(mode => runs?.[mode]?.status === "running");
    runButton.disabled = !writable() || Boolean(view.mutation) || view.startUncertain || bothRunning;
    const busyRuns = modes.filter(mode => runs?.[mode]?.status === "running")
      .map(mode => `${t(titles[mode])} · ${runStatus(runs[mode], schedules?.[mode])}`);
    const checked = modes.filter(mode => runs?.[mode]?.finished_at)
      .map(mode => `${t(titles[mode])} · ${runStatus(runs[mode], schedules?.[mode])}`);
    const uncertain = view.startUncertain ? t("Could not confirm the outlook check started. Open Outlook schedules and results to check progress.") : "";
    const checking = view.mutation === "run" ? t("Starting outlook checks…") : "";
    const error = view.readError ? t("Could not load outlook progress. Select Check progress to retry.") : "";
    const loading = !view.data && view.reading ? t("Loading outlook schedules and results…") : "";
    writeStatus(toolbarStatus, [checking || uncertain || (error ? t("Open Outlook schedules and results to check progress.") : ""), ...busyRuns,
      ...(!busyRuns.length && !checking ? checked : [])].filter(Boolean).join(" · "));
    writeStatus(modalStatus, checking || error || loading);
    refreshButton.hidden = !view.readError;
    refreshButton.disabled = view.reading || Boolean(view.mutation);

    for (const mode of modes) {
      const run = runs?.[mode];
      const schedule = schedules?.[mode];
      const draft = view.drafts[mode];
      const items = run?.items || [];
      writeStatus(field(mode, "progress"), view.data ? runStatus(run, schedule) : "");
      const retry = field(mode, "retry");
      retry.hidden = !run || run.status === "running" ||
        (run.status === "completed" && !items.some(item => item.status === "unavailable" || item.status === "failed"));
      retry.disabled = !writable() || Boolean(view.mutation) || view.startUncertain;
      renderItems(mode, items);
      const panel = field(mode, "schedule");
      panel.hidden = !schedule;
      panel.querySelector("form > fieldset").disabled = !writable() || Boolean(view.mutation);
      writeStatus(field(mode, "next"), !schedule ? "" : !schedule.enabled ? t("Automatic schedule disabled")
        : schedule.next_run ? text("Next outlook check {time}", { time: iso(`${dateTime(schedule.next_run, schedule.timezone)} · ${schedule.timezone}`) })
          : t("Next run unavailable"));
      writeStatus(field(mode, "schedule-status"), draft.message ? t(draft.message) : "");
    }
  }

  function adopt(data, savedMode) {
    const previous = view.data;
    view.data = data;
    const finished = [];
    for (const mode of modes) {
      const schedule = data.schedules?.[mode];
      const draft = view.drafts[mode];
      if (schedule) {
        const key = JSON.stringify([schedule.enabled, schedule.timezone, schedule.schedule_config]);
        if (savedMode === mode || (!draft.dirty && key !== draft.settingsKey)) {
          ScheduleEditor.mount(field(mode, "editor"), schedule, { translate: t, frequencies: frequencies[mode] });
          draft.settingsKey = key;
        }
      }
      const before = previous?.runs?.[mode];
      const run = data.runs?.[mode];
      if (run?.finished_at && (run.id !== before?.id || run.finished_at !== before?.finished_at)) finished.push(mode);
    }
    if (finished.includes("annual")) void globalThis.HoldingOutlookScores?.refreshAnnual();
    if (finished.length) void globalThis.HoldingOutlookScores?.refreshRecent();
  }

  function poll() {
    clearTimeout(view.timer);
    if (!currentUser() || document.hidden || view.mutation) return;
    const runs = view.data?.runs;
    const schedules = view.data?.schedules;
    const running = modes.some(mode => runs?.[mode]?.status === "running");
    if (running || !modal.hidden || modes.some(mode => schedules?.[mode]?.enabled)) {
      view.timer = setTimeout(load, running ? 2000 : 30000);
    }
  }

  async function load() {
    const active = view;
    render();
    if (!currentUser() || currentUser()?.must_change_password || document.hidden || active.reading || active.mutation) return;
    const refreshFocused = document.activeElement === refreshButton;
    const sequence = active.sequence;
    active.reading = true;
    render();
    try {
      const data = await api(endpoint, { signal: AbortSignal.timeout(15000) });
      if (view !== active || sequence !== active.sequence) return;
      active.readError = false;
      active.startUncertain = false;
      adopt(data);
    } catch {
      if (view === active && sequence === active.sequence) active.readError = true;
    } finally {
      if (view === active) {
        active.reading = false;
        render();
        poll();
        if (refreshFocused && !modal.hidden) {
          (active.readError ? refreshButton : title).focus({ preventScroll: true });
        }
      }
    }
  }

  async function start(mode) {
    const active = view;
    if (!writable() || active.mutation || active.startUncertain) return;
    active.sequence++;
    active.mutation = "run";
    if (document.activeElement === runButton) manage.focus({ preventScroll: true });
    render();
    try {
      const data = await api(`${endpoint}/run`, {
        method: "POST", body: JSON.stringify(mode ? { mode } : {}), signal: AbortSignal.timeout(15000),
      });
      if (view !== active) return;
      active.readError = false;
      adopt(data);
    } catch {
      if (view === active) {
        active.startUncertain = true;
        active.readError = true;
      }
    } finally {
      if (view === active) {
        active.mutation = null;
        render();
        poll();
      }
    }
  }

  async function save(event, mode) {
    event.preventDefault();
    const active = view;
    if (!writable() || active.mutation) return;
    let recurrence;
    try {
      recurrence = ScheduleEditor.read(field(mode, "editor"));
    } catch {
      return;
    }
    const draft = active.drafts[mode];
    active.sequence++;
    active.mutation = mode;
    draft.message = "Saving schedule…";
    render();
    try {
      const data = await api(`${endpoint}/schedules/${mode}`, {
        method: "PUT", body: JSON.stringify(recurrence), signal: AbortSignal.timeout(15000),
      });
      if (view !== active) return;
      draft.dirty = false;
      draft.message = "Schedule saved.";
      adopt(data, mode);
    } catch {
      if (view === active) draft.message = "Could not save this outlook schedule. Your changes are still here.";
    } finally {
      if (view === active) {
        active.mutation = null;
        render();
        poll();
        const button = field(mode, "schedule").querySelector('button[type="submit"]');
        if (!modal.hidden) button.focus({ preventScroll: true });
      }
    }
  }

  function relocalize() {
    for (const mode of modes) {
      const editor = field(mode, "editor");
      const focused = document.activeElement;
      const name = editor.contains(focused) ? focused.dataset.scheduleField : "";
      const value = focused?.value;
      ScheduleEditor.relocalize(editor, t);
      if (name) [...editor.querySelectorAll("[data-schedule-field]")].find(control =>
        control.dataset.scheduleField === name && (control.type !== "checkbox" || name === "enabled" || control.value === value))
        ?.focus({ preventScroll: true });
    }
    render();
  }

  function reset() {
    clearTimeout(view.timer);
    view = createView();
    modal.hidden = true;
    for (const mode of modes) {
      field(mode, "editor").replaceChildren();
      field(mode, "results").open = false;
      field(mode, "schedule").open = false;
    }
    render();
  }

  runButton.addEventListener("click", () => void start());
  manage.addEventListener("click", () => {
    openModal(modal.id, manage, { focusId: title.id });
    void load();
  });
  refreshButton.addEventListener("click", () => {
    void load();
  });
  for (const mode of modes) {
    field(mode, "retry").addEventListener("click", () => {
      title.focus({ preventScroll: true });
      void start(mode);
    });
    const form = field(mode, "schedule").querySelector("form");
    form.addEventListener("input", () => {
      view.drafts[mode].dirty = true;
      view.drafts[mode].message = "";
      render();
    });
    form.addEventListener("submit", event => void save(event, mode));
  }
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) clearTimeout(view.timer);
    else void load();
  });

  globalThis.HoldingOutlookRuns = { open: load, reset, relocalize };
  // Session setup opens this view. Catch up only if the app started before this script loaded.
  if (state.authenticatedAppStarted) void load();
  else render();
})();
