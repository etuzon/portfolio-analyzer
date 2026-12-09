/* The desktop surface shares the dashboard's session, valuation, risk and alarm functions. */
const trayMotion = matchMedia("(prefers-reduced-motion: reduce)");
let trayReadAt = null;
let trayFailures = false;
let trayTimer;
let trayBusy = false;
let trayGeneration = 0;

function isDesktopTray() {
  return new URLSearchParams(location.search).get("desktop") === "tray";
}

function setDesktopTrayAuthLock(locked) {
  $("desktopTray").hidden = locked;
  if (locked) {
    clearTimeout(trayTimer);
    trayGeneration++;
    trayReadAt = null;
    trayFailures = false;
    state.portfolioReady = false;
    state.riskSnapshot = null;
    state.alarmsEventsLoaded = false;
    state.localEvents = [];
    state.localAccounts = [];
    state.localTransactions = [];
    state.items = [];
    state.allPortfolioItems = [];
    $("trayAccountsBody").replaceChildren();
    $("trayAlarmList").replaceChildren();
    $("trayValue").textContent = "—";
    $("trayRisk").replaceChildren();
    renderDesktopTrayAlarms();
  }
}

function trayAmount(amount, currency) {
  if (!Number.isFinite(amount) || !currency) return esc(t("Not available"));
  const number = new Intl.NumberFormat(locale(), {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount);
  if (state.language === "he" && currency === "ILS") {
    return `<bdi dir="rtl" data-i18n-skip><bdi dir="ltr">${esc(number)}</bdi> <span class="tray-currency">ש״ח</span></bdi>`;
  }
  // Use qualified dollar symbols such as CA$ so balances stay distinguishable.
  const currencyLabel = currencySymbol(currency, { display: "symbol", formatLocale: "en-US" });
  return `<bdi dir="ltr" data-i18n-skip>${esc(number)} <bdi class="tray-currency">${esc(currencyLabel)}</bdi></bdi>`;
}

function trayRiskMarkup(risk) {
  if (!risk) return `<small>${esc(t("Not available"))}</small>`;
  const display = stressRiskDisplay(risk);
  const score = display.current && !display.nonpositiveEquity && !display.unknownScope
    && !display.ceiling && Number.isFinite(display.rawLossPct) ? display.compatibilityScore : null;
  const status = display.statusLabel || (display.missing && score !== null ? t("Partial data") : "");
  if (score === null) return `<small>${esc(display.fullValue)}</small>${status ? `<small>${esc(status)}</small>` : ""}`;
  return `<strong><bdi dir="ltr">${esc(display.scoreValue)}<small> / 100</small></bdi></strong>
    <meter min="0" max="100" value="${score}" aria-label="${esc(t("Stress-loss score"))}"></meter>
    <small>${esc(t("Stress loss"))} <bdi dir="ltr">${esc(display.rawLossFullValue)}</bdi>${status ? ` · ${esc(status)}` : ""}</small>`;
}

function trayAccountValue(value, partial, known, currency) {
  return trayAmount(partial && !known ? null : value, currency)
    + (partial && known ? `<small>${esc(t("Known subtotal"))}</small>` : "");
}

function renderDesktopTrayAlarms() {
  if (!isDesktopTray()) return false;
  const signedIn = Boolean(currentUser() && !currentUser().must_change_password && !$("desktopTray").hidden);
  const alarms = signedIn ? displayedAlarms().sort((a, b) =>
    ALARM_PRIORITY[alarmAppearance(a).tone] - ALARM_PRIORITY[alarmAppearance(b).tone]) : [];
  const known = signedIn && state.alarmsEventsLoaded && state.alertData && state.portfolioReady;
  const incomplete = !known || trayFailures;
  const title = alarms.length ? alarmText("Alarms: {count}", { count: fmt(alarms.length, 0) })
    : t(incomplete ? "Alarms unavailable" : "No current alarms.");
  $("trayAlarmCount").textContent = title;
  $("trayAlarms").classList.toggle("tray-has-alarms", alarms.length > 0);
  $("trayAlarmList").innerHTML = alarms.map(alarm => {
    const appearance = alarmAppearance(alarm);
    return `<li><span class="tray-alarm-tone" data-tone="${esc(appearance.tone)}">${esc(t(appearance.label))}</span>
      <bdi dir="auto" data-i18n-skip>${esc(alarm.title)}</bdi></li>`;
  }).join("") || `<li>${esc(title)}</li>`;
  window.accountsTray?.report({ alarms: alarms.length, motion: !trayMotion.matches, language: state.language });
  return true;
}

function renderDesktopTray() {
  if (!isDesktopTray()) return;
  const status = trayBusy && !trayReadAt ? t("Loading portfolio analytics")
    : trayFailures ? t(trayReadAt ? "Some data could not be refreshed. Last available figures are shown." : "Could not load the portfolio summary. Try Refresh.")
      : state.portfolioRefreshPending ? t("Updating analytics in the background")
        : state.portfolioSourceState === "failed" ? t("Analytics update failed. Open the dashboard to retry analytics.") : "";
  $("trayStatus").textContent = status;
  $("trayUpdated").textContent = trayReadAt ? `${t("Last checked")} · ${formatDateTime(trayReadAt)}` : "";
  if (!state.portfolioReady || $("desktopTray").hidden) return;
  const groups = groupByAccount(state.items, { strict: true });
  const partial = groups.some(group => group.hasUnknownValue);
  const total = partial && !groups.some(group => group.knownValues) ? null : sum(groups.map(group => group.value));
  $("trayValueLabel").textContent = t(partial ? "Known subtotal" : "Portfolio value");
  $("trayValue").innerHTML = trayAmount(total, state.baseCurrency);
  $("trayRisk").innerHTML = trayRiskMarkup(state.riskSnapshot?.total);
  const investmentIds = new Set(state.localAccounts.filter(account => account.type === "Investment").map(account => String(account.id)));
  const investments = groups.filter(group => investmentIds.has(String(group.accountId)))
    .sort((a, b) => Math.abs(b.value) - Math.abs(a.value));
  const risks = new Map((state.riskSnapshot?.accounts || []).map(entry => [entry.key, entry.risk]));
  $("trayAccountsBody").innerHTML = investments.map(group => {
    const accountRisk = risks.get(String(group.accountId));
    return `<tr>
      <th scope="row"><bdi dir="auto" data-i18n-skip>${esc(group.account)}</bdi></th>
      <td>${trayAmount(group.cashLocal, group.cashCurrency)}</td>
      <td>${trayAccountValue(group.nativeValue, group.nativeHasUnknownValue, group.nativeKnownValues, group.cashCurrency)}</td>
      <td>${trayAccountValue(group.value, group.hasUnknownValue, group.knownValues, state.baseCurrency)}</td>
      <td class="tray-risk-figure">${trayRiskMarkup(accountRisk)}</td>
    </tr>`;
  }).join("") || `<tr><td colspan="5">${esc(t("No investment accounts."))}</td></tr>`;
}

async function refreshDesktopTray() {
  if (trayBusy || !currentUser() || currentUser().must_change_password) return;
  clearTimeout(trayTimer);
  trayBusy = true;
  const generation = trayGeneration;
  const fetchSaved = path => api(path, { signal: AbortSignal.timeout(12000), cache: "no-store" });
  renderDesktopTray();
  try {
    const [portfolio, alerts, events, preferences] = await Promise.allSettled([
      fetchSaved("/api/portfolio/tray"),
      fetchSaved("/api/alerts"),
      fetchSaved("/api/local/events"),
      fetchSaved("/api/settings/client-state"),
    ]);
    if (generation !== trayGeneration) return;
    trayFailures = [portfolio, alerts, events, preferences].some(result => result.status === "rejected");
    if (preferences.status === "fulfilled") {
      // Read shared alarm preferences so changes and dismissals follow the dashboard.
      const alarms = preferences.value.state?.alarms;
      state.vestingAlertDays = normalizedVestingAlertDays(alarms?.vestingLeadDays);
      state.dismissedAlarmIds = normalizedAlarmDismissals(alarms?.dismissedIds);
    }
    if (portfolio.status === "fulfilled") {
      const data = portfolio.value;
      state.localAccounts = data.accounts || [];
      state.localTransactions = data.transactions || [];
      state.allPortfolioItems = data.items || [];
      state.items = portfolioItems(state.allPortfolioItems);
      setCoreFxRates({ quotes: data.fx_quotes });
      state.riskAsOf = data.risk_as_of;
      state.riskRevision = data.risk_revision;
      state.financialRevision = data.financial_revision;
      state.financialFunding = data.financial_funding || {};
      state.portfolioRefreshPending = Boolean(data.refresh_pending);
      state.portfolioSourceState = data.refresh_state || "unknown";
      state.riskSnapshot = portfolioRiskSnapshot(state.items, { unmodeledSavingsCount: data.fund_count || 0 });
      state.portfolioReady = true;
      trayReadAt = new Date();
    }
    if (alerts.status === "fulfilled") state.alertData = alerts.value;
    if (events.status === "fulfilled") {
      state.localEvents = events.value.items || [];
      state.eventDividendSettings = events.value.dividends || {};
      state.alarmsEventsLoaded = true;
    }
  } catch {
    trayFailures = true;
  } finally {
    trayBusy = false;
    if (generation === trayGeneration) {
      renderDesktopTray();
      renderDesktopTrayAlarms();
      trayTimer = setTimeout(refreshDesktopTray, state.portfolioRefreshPending ? 15000 : 60000);
    } else if (currentUser() && !currentUser().must_change_password) {
      void refreshDesktopTray();
    }
  }
}

function initializeDesktopTray() {
  document.documentElement.classList.add("desktop-tray-mode");
  window.accountsTray?.onRefresh(refreshDesktopTray);
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && window.accountsTray) {
      event.preventDefault();
      window.accountsTray.command("hide");
    }
  });
  trayMotion.addEventListener("change", renderDesktopTrayAlarms);
  $("trayRefresh").addEventListener("click", refreshDesktopTray);
  $("trayDashboard").addEventListener("click", event => {
    if (!window.accountsTray) return;
    event.preventDefault();
    window.accountsTray.command("dashboard");
  });
  for (const [id, action] of [["trayClose", "hide"], ["trayQuit", "quit"], ["trayAuthQuit", "quit"]]) {
    $(id).hidden = !window.accountsTray;
    $(id).addEventListener("click", () => window.accountsTray?.command(action));
  }
  $("traySignOut").addEventListener("click", () => {
    signOut().catch(() => { $("trayStatus").textContent = t("Could not sign out. Try again."); });
  });
}

async function startDesktopTray() {
  try {
    const preferences = await api("/api/settings/client-state", { signal: AbortSignal.timeout(12000) });
    applyClientState(preferences.state);
    loadClientStateFromStorage();
  } catch {
    // The summary can still load when preferences are unavailable.
  }
  await refreshDesktopTray();
}
