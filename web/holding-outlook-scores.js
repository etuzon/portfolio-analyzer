(() => {
  const recent = new Map();
  const inFlight = new Map();
  const visible = new Set();
  let annual = null;
  let annualRequest = null;
  let recentRequest = null;
  let snapshotRequest = null;
  let observer = null;

  const buttons = () => $("rows")?.querySelectorAll("[data-holding-outlook]") || [];
  const symbol = button => cleanSecuritySymbol(button.dataset.outlookSymbol);
  const marketAliases = { NASDAQGS: "NASDAQ", NASDAQGM: "NASDAQ", NASDAQCM: "NASDAQ", NAS: "NASDAQ", NMS: "NASDAQ",
    NYSEAMERICAN: "AMEX", NYSEMKT: "AMEX", ARCA: "NYSEARCA", OTCMKTS: "OTC", TLV: "TASE", TELAVIV: "TASE" };
  const marketKey = market => {
    const exchange = market.toUpperCase().replace(/[\s_-]/g, "");
    return marketAliases[exchange] || exchange;
  };
  const key = (ticker, market) => JSON.stringify([ticker, marketKey(market)]);
  const buttonKey = button => key(symbol(button), button.dataset.outlookMarket || "");
  const showsRecent = (ticker, market) => [...buttons()].some(button =>
    button.dataset.holdingOutlook === "recent" && buttonKey(button) === key(ticker, market));

  function annualSymbol(ticker, market) {
    const exchange = marketKey(market);
    if (exchange === "TASE") return ticker.endsWith(".TA") ? ticker : `${ticker}.TA`;
    if (!exchange || isProviderName(market) || ["MANUAL", "US", "NASDAQ", "NYSE", "AMEX", "NYSEARCA", "OTC"].includes(exchange)
      || /\.[A-Z]+$/.test(ticker)) return ticker;
    return "";
  }

  function paint() {
    for (const button of buttons()) {
      const isAnnual = button.dataset.holdingOutlook === "annual";
      const lookup = isAnnual ? annualSymbol(symbol(button), button.dataset.outlookMarket || "") : "";
      const source = isAnnual ? annual?.[lookup] : recent.get(buttonKey(button));
      const pending = isAnnual ? Boolean(lookup && !annual) : !source;
      const value = source?.score == null ? (pending ? "…" : "—") : fmt(source.score, 1);
      const label = t(isAnnual ? "Annual outlook score for {symbol}" : "Recent developments score for {symbol}")
        .replace("{symbol}", `\u2066${symbol(button)}\u2069`);
      const band = source?.label;
      const scoreText = outlookScoreText(source?.score);
      const description = source?.score == null ? t(pending ? "Loading outlook score…" : "Not available")
        : band ? `${scoreText} · ${t(band)}` : scoreText;
      const date = source?.date ? ` · ${formatDate(source.date.slice(0, 10))}` : "";
      button.querySelector("bdi").textContent = value;
      if (band) button.dataset.outlookBand = band.toLowerCase();
      else delete button.dataset.outlookBand;
      const flagged = Boolean(source?.risk_items?.length);
      button.toggleAttribute("data-outlook-risk", flagged);
      const warning = flagged ? " · " + t("Review these disclosures") + " " + source.risk_items.join(", ") : "";
      const explanation = `${label} · \u2068${description}\u2069${date}${warning}`;
      button.dataset.explanation = explanation;
      button.setAttribute("aria-label", explanation);
    }
  }

  async function refreshAnnual() {
    if (!currentUser() || !buttons().length) return;
    annualRequest?.abort();
    const request = new AbortController();
    annualRequest = request;
    try {
      const data = await api("/api/company-outlook/annual-scores", { signal: request.signal });
      if (annualRequest === request) annual = data;
    } catch {
      if (annualRequest === request && annual === null) annual = {};
    } finally {
      if (annualRequest === request) {
        annualRequest = null;
        paint();
      }
    }
  }

  function storeRecent(identity, result, started) {
    const existing = recent.get(identity);
    if (existing?.date && (existing.date > result.date || (existing.date === result.date && existing.started > started))) return;
    recent.set(identity, { ...result, started, expires: Date.now() + 30 * 60_000 });
  }

  function fetchRecent(ticker, market, { preferSaved = false, refresh = false } = {}) {
    const entryKey = key(ticker, market);
    const pending = inFlight.get(entryKey);
    if (pending?.preferSaved && refresh) {
      return pending.promise.catch(() => {}).then(() => fetchRecent(ticker, market));
    }
    if (pending) return pending.promise;
    const controller = new AbortController();
    const started = performance.now();
    const query = new URLSearchParams({ symbol: ticker, market });
    if (preferSaved) query.set("prefer_saved", "true");
    const request = { controller, preferSaved };
    request.promise = api(`/api/company-outlook/recent?${query}`, { signal: controller.signal })
      .then(data => {
        if (inFlight.get(entryKey) === request) {
          const target = data.companies.find(company => company.symbol === ticker);
          storeRecent(entryKey, { score: target?.score, label: target?.score_band, date: data.as_of, risk_items: target?.risk_items }, started);
          paint();
        }
        return data;
      }).finally(() => {
        if (inFlight.get(entryKey) === request) inFlight.delete(entryKey);
      });
    inFlight.set(entryKey, request);
    return request.promise;
  }

  async function loadVisible() {
    if (recentRequest || document.hidden || !currentUser()) return;
    const button = [...visible].find(node => node.isConnected && (recent.get(buttonKey(node))?.expires ?? 0) <= Date.now());
    if (!button) return;
    const ticker = symbol(button);
    const market = button.dataset.outlookMarket || "";
    const request = {};
    recentRequest = request;
    try {
      await fetchRecent(ticker, market, { preferSaved: true });
    } catch {
      if (recentRequest === request) {
        const identity = buttonKey(button);
        const existing = recent.get(identity) || { score: null };
        recent.set(identity, { ...existing, expires: Math.max(existing.expires ?? 0, Date.now() + 60_000) });
        paint();
      }
    } finally {
      if (recentRequest === request) {
        recentRequest = null;
        void loadVisible();
      }
    }
  }

  function sync() {
    observer?.disconnect();
    visible.clear();
    const recentButtons = [...buttons()].filter(button => button.dataset.holdingOutlook === "recent");
    if (!recentButtons.length || !currentUser()) return;
    paint();
    if (annual === null && !annualRequest) void refreshAnnual();
    if (typeof IntersectionObserver === "function") {
      observer = new IntersectionObserver(entries => {
        for (const entry of entries) {
          if (!entry.target.isConnected) continue;
          if (entry.isIntersecting) visible.add(entry.target);
          else visible.delete(entry.target);
        }
        void loadVisible();
      });
      recentButtons.forEach(button => observer.observe(button));
    } else {
      recentButtons.forEach(button => visible.add(button));
      void loadVisible();
    }
  }

  function reset() {
    observer?.disconnect();
    visible.clear();
    recent.clear();
    annualRequest?.abort();
    snapshotRequest?.abort();
    for (const request of inFlight.values()) request.controller.abort();
    inFlight.clear();
    annualRequest = recentRequest = snapshotRequest = annual = null;
  }

  async function refreshRecent() {
    if (!currentUser()) return;
    snapshotRequest?.abort();
    const request = new AbortController();
    const started = performance.now();
    snapshotRequest = request;
    try {
      const results = await api("/api/company-outlook/holdings/recent-scores", { signal: request.signal });
      if (snapshotRequest !== request) return;
      for (const { symbol: ticker, market, score, date, label, risk_items } of results) {
        storeRecent(key(ticker, market), { score, date, label, risk_items }, started);
      }
      paint();
    } catch {
      // Keep the last available dashboard values when the saved read fails.
    } finally {
      if (snapshotRequest === request) snapshotRequest = null;
    }
  }

  document.addEventListener("visibilitychange", loadVisible);
  globalThis.HoldingOutlookScores = { sync, reset, refreshAnnual, refreshRecent, showsRecent, fetchRecent, annualSymbol };
  sync();
})();
