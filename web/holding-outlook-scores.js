(() => {
  const recent = new Map();
  const inFlight = new Map();
  const visible = new Set();
  let annual = null;
  let annualRequest = null;
  let recentRequest = null;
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
      const explanation = `${label} · \u2068${description}\u2069${date}`;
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

  function recordRecent(ticker, market, data) {
    const target = data.companies.find(company => company.symbol === ticker);
    recent.set(key(ticker, market), { score: target?.score, label: target?.score_band, date: data.as_of,
      expires: Date.now() + 30 * 60_000 });
    paint();
  }

  function fetchRecent(ticker, market) {
    const entryKey = key(ticker, market);
    const pending = inFlight.get(entryKey);
    if (pending) return pending.promise;
    const controller = new AbortController();
    const query = new URLSearchParams({ symbol: ticker, market });
    const request = { controller };
    request.promise = api(`/api/company-outlook/recent?${query}`, { signal: controller.signal })
      .then(data => {
        if (inFlight.get(entryKey) === request) recordRecent(ticker, market, data);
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
      await fetchRecent(ticker, market);
    } catch {
      if (recentRequest === request) {
        recent.set(buttonKey(button), { score: null, expires: Date.now() + 60_000 });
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
    for (const request of inFlight.values()) request.controller.abort();
    inFlight.clear();
    annualRequest = recentRequest = annual = null;
  }

  document.addEventListener("visibilitychange", loadVisible);
  globalThis.HoldingOutlookScores = { sync, reset, refreshAnnual, showsRecent, fetchRecent, annualSymbol };
  sync();
})();
