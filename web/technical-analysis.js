/* Optional technical research for the selected security's price chart. */
window.SecurityTechnical = (() => {
  "use strict";

  const patternLabels = {
    three_black_crows: "Three Black Crows",
    three_white_soldiers: "Three White Soldiers",
    evening_star: "Evening Star",
    morning_star: "Morning Star",
    hanging_man: "Hanging Man",
    shooting_star: "Shooting Star",
    doji: "Doji",
    engulfing_down: "Bearish engulfing",
    engulfing_up: "Bullish engulfing",
    hammer: "Hammer confirmation",
    bear_flag: "Bear Flag",
    bull_flag: "Bull Flag",
    falling_wedge: "Falling Wedge",
    rising_wedge: "Rising Wedge",
    descending_triangle: "Descending Triangle",
    ascending_triangle: "Ascending Triangle",
    double_bottom: "Double bottom neckline break",
    double_top: "Double top neckline break",
    inverse_head_shoulders: "Inverse Head and Shoulders",
    head_shoulders: "Head and Shoulders",
  };
  const ruleLabels = {
    ...patternLabels,
    golden_cross: "Golden cross",
    death_cross: "Death cross",
    breakout: "Close above the previous 20-session high",
    breakdown: "Close below the previous 20-session low",
    rsi_recovery: "RSI recovery through 30",
    rsi_reversal: "RSI reversal through 70",
    divergence_up: "Bullish RSI divergence",
    divergence_down: "Bearish RSI divergence",
    macd_up: "MACD crosses above signal",
    macd_down: "MACD crosses below signal",
    sma_up: "10-day average crosses above 30-day",
    sma_down: "10-day average crosses below 30-day",
    band_up: "Close crosses above upper Bollinger band",
    band_down: "Close crosses below lower Bollinger band",
    volume_spike: "Volume at least 1.5 times normal",
    atr_spike: "True range at least twice prior ATR",
  };
  const ruleNotes = {
    three_black_crows: "After a rise, three long falling candles close progressively lower near their lows. The last two open inside the previous body.",
    three_white_soldiers: "After a decline, three long rising candles close progressively higher near their highs. The last two open inside the previous body.",
    evening_star: "After a rise, a long rising body is followed by a small body gapped above it. A long falling candle opens below the small body and closes below the midpoint of the first body.",
    morning_star: "After a decline, a long falling body is followed by a small body gapped below it. A long rising candle opens above the small body and closes above the midpoint of the first body.",
    hanging_man: "After three rising closes, a small body has a lower wick at least twice its size and an upper wick no longer than its body. A close below the low within five sessions confirms.",
    shooting_star: "After three rising closes, a small body has an upper wick at least twice its size and a lower wick no longer than its body. A close below the low within five sessions confirms.",
    doji: "The candle body is at most 10% of its high–low range. This is a neutral observation.",
    bear_flag: "A five-session loss of at least 5% is followed by five sessions in a rising channel. The rebound recovers at most half the drop. A close below the channel confirms the break.",
    bull_flag: "A five-session gain of at least 5% is followed by five sessions in a descending channel. The pullback gives back at most half the gain. A close above the channel confirms the break.",
    falling_wedge: "Both highs and lows fall by more than 1%. The price channel narrows by at least 20% before a close above the upper boundary.",
    rising_wedge: "Both highs and lows rise by more than 1%. The price channel narrows by at least 20% before a close below the lower boundary.",
    descending_triangle: "Two lows within 1% form a floor. The second high is more than 1% lower. A close below both lows confirms the break.",
    ascending_triangle: "Two highs within 1% form a ceiling. The second low is more than 1% higher. A close above both highs confirms the break.",
    inverse_head_shoulders: "After a decline, the head is at least 2% below both shoulders. The shoulders differ by at most 3%. A close above the line through the two highs confirms the pattern.",
    head_shoulders: "After a rise, the head is at least 2% above both shoulders. The shoulders differ by at most 3%. A close below the line through the two lows confirms the pattern.",
    golden_cross: "The 50-session average crossed above the 200-session average.",
    death_cross: "The 50-session average crossed below the 200-session average.",
    breakout: "The close exceeds the highest high of the preceding 20 completed sessions.",
    breakdown: "The close falls below the lowest low of the preceding 20 completed sessions.",
    engulfing_up: "The rising candle body engulfs the prior falling body and closes above its opening price.",
    engulfing_down: "The falling candle body engulfs the prior rising body and closes below its opening price.",
    hammer: "After three declining closes, the candle has a lower wick at least twice its body and an upper wick no larger than its body. Confirmation requires a close above its high.",
    rsi_recovery: "The 14-session RSI rises from below 30 to 30 or higher.",
    rsi_reversal: "The 14-session RSI falls from above 70 to 70 or lower.",
    divergence_up: "Price makes a lower pivot low while RSI makes a higher low. A pivot needs two bars on either side. Confirmation requires a close above the second pivot candle’s high.",
    divergence_down: "Price makes a higher pivot high while RSI makes a lower high. A pivot needs two bars on either side. Confirmation requires a close below the second pivot candle’s low.",
    macd_up: "The 12-session minus 26-session exponential average crosses above its 9-session signal average.",
    macd_down: "The 12-session minus 26-session exponential average crosses below its 9-session signal average.",
    sma_up: "The 10-session simple average crosses above the 30-session simple average.",
    sma_down: "The 10-session simple average crosses below the 30-session simple average.",
    band_up: "The close crosses above the 20-session mean plus two population standard deviations.",
    band_down: "The close crosses below the 20-session mean minus two population standard deviations.",
    volume_spike: "Traded share volume reaches at least 1.5 times the mean of the preceding 20 sessions.",
    atr_spike: "The completed session’s true range reaches at least twice the preceding 14-session average true range.",
    double_top: "Two strict pivot highs are within 1% and 4–40 sessions apart after rising prices. Confirmation requires a close below their intervening low.",
    double_bottom: "Two strict pivot lows are within 1% and 4–40 sessions apart after falling prices. Confirmation requires a close above their intervening high.",
  };
  const reasons = {
    unsupported_market: "This listing is outside the supported US stock markets.",
    no_history: "No eligible completed daily history is available.",
    unverified: "The available history lacks verified listing, candle or corporate-action evidence.",
    invalid_bar: "Invalid candle data interrupted the history.",
    gap: "Missing sessions interrupted the history.",
    action: "Corporate actions interrupted the history.",
    partial: "The current trading session is incomplete.",
    stale: "The latest completed session is missing. Results show earlier observations.",
    sparse: "There are too few verified observations for some calculations.",
    missing_volume: "Missing share volume limits volume-based rules.",
  };
  const statuses = { observed: "Observed", confirmed: "Confirmed", developing: "Developing", expired: "Expired", failed: "Failed" };
  const outcomes = {
    alert: "Closing alert triggered",
    intraday_breach: "Level breached intraday",
    up: "Closed higher",
    flat: "Closed unchanged",
    down: "Closed lower",
    post_up: "Gain after an alert",
    joint: "Alert and subsequent gain",
    target_up: "Touched the 5% upside target",
    target_down: "Touched the 5% downside threshold",
  };
  const overlayLayers = {
    sma50: [[50, "MA 50"]],
    sma200: [[200, "MA 200"]],
    sma: [[10, "MA 10"], [30, "MA 30"]],
    bands: [["upper", "Upper Bollinger band", "#fdbb65"], ["lower", "Lower Bollinger band", "#fdbb65"]],
    levels: [["support", "Low of previous 20 daily candles", "#62e7be", "6 4"], ["resistance", "High of previous 20 daily candles", "#ffa5a8", "6 4"]],
  };
  const indicators = {
    rsi: { title: "RSI (14)", lines: [["rsi14", "RSI", "#dfb8ff"]], domain: [0, 100], refs: [30, 70] },
    macd: { title: "MACD (12, 26, 9) · USD", lines: [["macd", "MACD", "#88c8ff"], ["signal", "Signal average", "#fdbb65"]], refs: [0] },
    atr: { title: "ATR (14) · USD", lines: [["atr14", "ATR", "#dfb8ff"]], refs: [0] },
    volume: { title: "Relative volume · multiple of 20-session average", lines: [["relative_volume", "Relative volume", "#62e7be"]], refs: [0, 1.5] },
  };

  const local = label => esc(t(label));
  const value = (number, digits = 2) => Number.isFinite(number) ? fmt(number, digits) : t("N/A");
  const numeric = text => `<bdi dir="ltr">${esc(text)}</bdi>`;
  const price = number => numeric(Number.isFinite(number) ? `$${fmt(number, 4)}` : t("N/A"));
  const percent = number => Number.isFinite(number) ? `${fmt(number, 1)}%` : t("N/A");
  const date = day => numeric(day ? formatDate(day) : t("N/A"));
  const numberField = (label, html) => `<div><dt>${local(label)}</dt><dd>${html}</dd></div>`;
  const marketOf = selected => {
    const venue = String(selected?.stock_market || "").toUpperCase();
    return ["US", "NYSE", "NASDAQ", "AMEX", "NYSEARCA", "NYSE AMERICAN", "NYSE ARCA"].includes(venue) ? venue : String(selected?.market_key || venue);
  };
  const sources = { alpha_vantage: "Alpha Vantage", yahoo_finance: "Yahoo Finance" };
  const markerLabel = event => {
    const parts = [t(ruleLabels[event.rule]), formatDate(event.date), t(statuses[event.status] || "N/A")];
    if (event.sharedDate) parts.push(t("Pattern anchor date") + " " + formatDate(event.anchor));
    return parts.join(" · ");
  };

  let viewDetail, expanded = false, series = new Map(), markers = [], data = null, side = "above";
  let markerHistory;
  let actionDays = [];
  let loading = false, error = false, controller = null, archiveStatus = "", archiveBusy = false, selectedMarker = "";
  let chartContext = null, studyContext = null, requestVersion = 0;
  const eventLayer = rule => Object.hasOwn(patternLabels, rule) ? "patterns"
    : ["golden_cross", "death_cross"].includes(rule) ? "cross"
    : rule.startsWith("divergence_") ? "divergence" : "markers";
  const layers = new Set();
  let menuOpen = false, owner, activePoints = [], activeDims, pinnedDay;
  const storageKey = () => "portfolioAnalyzer.indicators.v1." + owner;

  function readLayers() {
    const saved = owner ? readLocalJson(storageKey()) : null;
    const selected = Array.isArray(saved) ? saved : ["markers", "cross", "divergence"];
    layers.clear();
    for (const box of $("technicalLayers").querySelectorAll("input")) {
      box.checked = selected.includes(box.value);
      if (box.checked) layers.add(box.value);
    }
  }

  function setMenu(open, focus = false) {
    menuOpen = open;
    $("technicalLayers").hidden = !open;
    $("technicalToggle").setAttribute("aria-expanded", String(open));
    if (focus) $("technicalToggle").focus({ preventScroll: true });
  }

  function resetForDetail() {
    const user = state.auth?.user?.id;
    if (viewDetail === state.securityDetail && owner === user) return;
    owner = user;
    readLayers();
    setMenu(false);
    activePoints = [];
    activeDims = null;
    pinnedDay = null;
    controller?.abort();
    requestVersion++;
    viewDetail = state.securityDetail;
    expanded = loading = error = archiveBusy = false;
    archiveStatus = selectedMarker = "";
    chartContext = studyContext = data = null;
    series = new Map();
    actionDays = [];
    markers = [];
    markerHistory = null;
    side = "above";
    $("technicalSide").value = side;
    $("technicalHorizon").value = "5";
    $("technicalCalibration").open = false;
  }

  function query() {
    return new URLSearchParams({ symbol: viewDetail.symbol, stock_market: marketOf(viewDetail), side });
  }

  async function load() {
    resetForDetail();
    if (!viewDetail || !expanded) return;
    controller?.abort();
    const request = ++requestVersion;
    const requestController = controller = new AbortController();
    const timeout = setTimeout(() => requestController.abort(), 30000);
    const target = viewDetail;
    const isCurrent = () => request === requestVersion && target === state.securityDetail && expanded;
    loading = true;
    error = false;
    archiveBusy = false;
    archiveStatus = "";
    renderStatus();
    renderStudy();
    try {
      const result = await api(`/api/security/technical?${query()}`, { signal: requestController.signal });
      if (!isCurrent()) return;
      data = result;
      series = new Map((result.series || []).map(row => [row.date, row]));
      // A partial retry must not lose a known split on the raw candle scale.
      actionDays = [...new Set([...actionDays, ...(result.action_dates || [])])].sort();
      markers = (result.markers || []).filter(event => Object.hasOwn(ruleLabels, event.rule))
        .map(event => ({ ...event, id: String(event.id ?? [event.rule, event.date, event.anchor].join("|")) }));
      markerHistory = ChartMarkerHistory(result.series || [], markers, result.as_of);
      const sameDay = new Map();
      for (const item of markers) {
        if (!item.shape) continue;
        const key = item.rule + "|" + item.date;
        const prior = sameDay.get(key);
        if (prior) item.sharedDate = prior.sharedDate = true;
        sameDay.set(key, item);
      }
      chartContext = null;
    } catch {
      if (!isCurrent()) return;
      error = true;
    } finally {
      clearTimeout(timeout);
      if (isCurrent()) {
        loading = false;
        controller = null;
        renderSecurityChart();
      }
    }
  }

  function previousRange(history, { start, end, showCandles }) {
    const samples = [], candles = [];
    // Three divisions can put an exact split threshold a few ulps outside its boundary.
    const tolerance = 4 * Number.EPSILON;
    let lastFactor;
    for (let i = 0; i < end; i++) {
      const point = history[i];
      // Single-price dots have no intraday range or reliable adjustment factor.
      const factor = point.ohlc ? point.price / point.close : null;
      const ratio = showCandles && lastFactor && factor ? factor / lastFactor : 1;
      if (point.resetWindow || ratio < .8 - tolerance || ratio > 1.25 + tolerance) {
        candles.length = 0;
        lastFactor = null;
      }
      // Today's extremes cannot move the levels against which today is measured.
      if (i >= start && candles.length === 20) {
        samples.push({ index: i - start, breakBefore: point.breakBefore,
          support: Math.min(...candles.map(bar => bar.low)),
          resistance: Math.max(...candles.map(bar => bar.high)) });
      }
      if (!point.ohlc) continue;
      const scale = showCandles ? 1 : factor;
      candles.push({ low: point.low * scale, high: point.high * scale });
      if (candles.length > 20) candles.shift();
      lastFactor = factor;
    }
    return samples;
  }

  function enabledLayers(keys) {
    return keys.filter(key => layers.has(key));
  }

  function inView(points) {
    if (!enabledLayers(["markers", "cross", "divergence", "patterns"]).length) return [];
    const dates = new Map(points.map((point, index) => [point.date, index]));
    return markers.filter(event => layers.has(eventLayer(event.rule)) && dates.has(event.date)).map(event => ({ ...event, index: dates.get(event.date) }));
  }

  // Count only observations in the displayed price history. Extra dates in
  // the technical feed must never erase chart values. Adjusted prices already
  // account for splits, while raw candles need a fresh window after a split.
  function chartSessions(history, showCandles) {
    resetForDetail();
    if (!showCandles || !actionDays.length) return history;
    let action = 0;
    return history.map((point, i) => {
      if (!i) return point;
      while (action < actionDays.length && actionDays[action] <= history[i - 1].date) action++;
      return action < actionDays.length && actionDays[action] <= point.date
        ? { ...point, resetWindow: true } : point;
    });
  }

  function plot(points, history, range) {
    if (!expanded) return null;
    const annotations = inView(points);
    const patterns = annotations.filter(item => item.shape);
    const chosen = annotations.find(item => item.id === selectedMarker) || patterns.at(-1) || annotations.at(-1);
    const selected = enabledLayers(Object.keys(overlayLayers));
    const bands = layers.has("bands") ? movingAverageSeries(history, 20, { ...range, bands: true }) : [];
    const levels = layers.has("levels") ? previousRange(history, range) : [];
    const overlays = [];
    let short = false;
    for (const layer of selected) {
      for (const [key, label, color, dash = ""] of overlayLayers[layer]) {
        const paired = layer === "levels" ? levels : layer === "bands" ? bands : null;
        const samples = paired
          ? paired.map(sample => ({ index: sample.index, value: sample[key], breakBefore: sample.breakBefore }))
          : movingAverageSeries(history, key, range);
        if (samples.length) overlays.push({ label, color: color || window.SecurityPlot.averageColors[key],
          dash, period: key, series: samples });
        else if (layer !== "levels") short = true;
      }
    }
    return {
      overlays, short, rangeUnavailable: layers.has("levels") && !levels.length,
      hasPanels: series.size > 0 && enabledLayers(Object.keys(indicators)).length > 0,
      patterns, chosen,
      drawFormation: chosen?.shape ? (dims, bars) =>
        ChartFormations.draw(chosen, points, series, range.showCandles, dims, bars) : null,
      drawMarkers: annotations.length ? dims => markerRail(annotations, dims, chosen?.id) : null,
    };
  }

  function markerRail(events, dims, activeId) {
    const groups = [];
    for (const event of [...events].sort((a, b) => a.index - b.index)) {
      const at = dims.x(event.index);
      const last = groups.at(-1);
      if (last && at - last.at < 30) last.events.push(event);
      else groups.push({ at, events: [event] });
    }

    return groups.map(group => {
      const { events: items, at } = group;
      const event = items.find(item => item.id === activeId) || items.filter(item => item.shape).at(-1) || items.at(-1);
      const cluster = items.length > 1;
      const label = cluster
        ? `${fmt(items.length, 0)} ${t("nearby chart markers")} · ${markerLabel(event)}`
        : markerLabel(event);
      const info = markerInterpretation(event);
      const score = state.language === "he" ? bidiIsolate(info.score, "ltr") : info.score;
      const title = [label, [t("Original direction score"), score, t(info.label)].join(" · "), t(info.meaning),
        info.statusDate && t("Current status date") + " " + formatDate(info.statusDate),
        t(info.status), ...info.warnings, ...historyLines(event)].filter(Boolean).join("\n");
      const direction = event.direction === "up" ? "up" : event.direction === "down" ? "down" : "neutral";
      const icon = cluster ? fmt(items.length, 0) : event.status === "failed" ? "×" :
        event.status === "developing" ? "◇" : { up: "▲", down: "▼", neutral: "◆" }[direction];
      return `<g class="technical-plot-marker ${cluster ? "cluster" : direction} ${cluster ? "" : esc(event.status)}" transform="translate(${at.toFixed(2)} 16)"
          data-technical-marker="${esc(event.id)}" data-technical-marker-group="${esc(JSON.stringify(items.map(item => item.id)))}"
          role="button" tabindex="0" aria-label="${esc(title)}" aria-controls="technicalEvidence"
          aria-pressed="${items.some(item => item.id === activeId)}">
          <title>${esc(title)}</title>
          <rect class="technical-marker-hit" x="-15" y="-15" width="30" height="31" rx="5"/>
          <path class="technical-marker-stem" d="M0 12v10"/>
          <rect class="technical-marker-swatch" x="-13" y="-11" width="26" height="22" rx="5"/>
          <text x="0" y="4" text-anchor="middle" aria-hidden="true">${esc(icon)}</text>
        </g>`;
    }).join("");
  }

  function indicatorSamples(points) {
    // Saved prices can fall on closed dates. Compare the two plotted sessions:
    // split_history starts a new segment on missing sessions, bad bars and splits.
    const samples = [], sessions = data.series;
    let next = 0, interrupted = false;
    points.forEach((point, index) => {
      if (point.breakBefore) interrupted = true;
      const previous = sessions[next - 1];
      const row = series.get(point.date);
      if (!row) {
        if (previous?.segment == null) interrupted = true;
        return;
      }
      // Both histories are chronological. Walk the report once, carrying
      // missing readings on provider-only dates without adding chart slots.
      const position = sessions.indexOf(row, next);
      const breakBefore = interrupted || row.segment !== previous?.segment;
      const skipped = previous && position > next ? sessions.slice(next, position) : null;
      samples.push({ index, row, breakBefore, skipped });
      next = position + 1;
      interrupted = false;
    });
    return samples;
  }

  function indicatorPanel(config, samples, dims) {
    const { lines, refs } = config;
    const figures = samples.flatMap(({ row }) => lines.map(([key]) => row[key]).filter(Number.isFinite));
    if (!figures.length) return `<figure class="technical-indicator"><figcaption>${local(config.title)}</figcaption><p class="section-note">${local("No verified values in this chart range.")}</p></figure>`;
    const [lower, upper] = config.domain || [Math.min(...figures, ...refs), Math.max(...figures, ...refs)];
    const y = figure => 8 + (upper === lower ? 28 : 56 * (upper - figure) / (upper - lower));
    const coord = number => number.toFixed(2);
    // Keep reference levels, suppress nearby tick labels on short scales.
    const ticks = [];
    const grid = [...new Set([...refs, lower, upper])].filter(n => {
      if (ticks.some(tick => Math.abs(y(tick) - y(n)) < 12)) return false;
      ticks.push(n);
      return true;
    }).map(n =>
      `<text x="${dims.padLeft - 7}" y="${coord(y(n) + 4)}" text-anchor="end">${esc(value(n))}</text>
      <path class="technical-indicator-grid" d="M${dims.padLeft} ${coord(y(n))}h${dims.plotWidth}"/>`).join("");
    const curves = lines.map(([key, , color], i) => {
      let d = "", dots = "", gap = true, last = null, runLength = 0;
      function finishRun() {
        if (runLength === 1 && last) {
          dots += `<circle cx="${last[0]}" cy="${last[1]}" r="2.5" fill="${color}"/>`;
        }
        runLength = 0;
      }
      samples.forEach(({ row, index, breakBefore, skipped }) => {
        if (breakBefore || skipped?.some(session => !Number.isFinite(session[key]))) {
          finishRun();
          gap = true;
        }
        if (Number.isFinite(row[key])) {
          last = [coord(dims.x(index)), coord(y(row[key]))];
          d += `${gap ? "M" : "L"}${last.join(" ")}`;
          runLength++;
          gap = false;
        } else {
          finishRun();
          gap = true;
        }
      });
      finishRun();
      return `<path d="${d}" stroke="${color}" stroke-width="1.8"${i ? ' stroke-dasharray="5 3"' : ""} fill="none"/>${dots}`;
    }).join("");
    const legend = lines.map(([key, label, color], i) =>
      `<span><i style="--technical-ink:${color}"${i ? ' class="technical-dashed"' : ""} aria-hidden="true"></i>
        ${local(label)} <bdi dir="ltr" data-indicator-value="${key}"></bdi></span>`).join("");
    return `<figure class="technical-indicator"><figcaption>${local(config.title)}
      <span class="technical-indicator-key">${legend}</span><bdi dir="ltr" data-indicator-date></bdi></figcaption>
      <svg viewBox="0 0 ${dims.width} 73" direction="ltr" aria-hidden="true">${grid}${curves}
      <path class="technical-indicator-cursor"/></svg></figure>`;
  }

  function summary(row, day) {
    const compare = (first, second, tolerance = 0) => {
      if (!Number.isFinite(first) || !Number.isFinite(second)) return null;
      return Math.abs(first - second) <= tolerance ? 0 : Math.sign(first - second);
    };
    const trend = compare(row?.sma50, row?.sma200);
    // EMA subtraction can leave machine noise even for a constant slope.
    const noise = 32 * Number.EPSILON * Math.max(row?.close || 0, Math.abs(row?.macd || 0), Math.abs(row?.signal || 0));
    const momentum = compare(row?.macd, row?.signal, noise);
    const conflict = trend * momentum < 0;
    const direction = trend === null ? local("N/A") :
      local(trend > 0 ? "MA 50 above MA 200" : trend < 0 ? "MA 50 below MA 200" : "MA 50 equals MA 200");
    const field = (name, text) => `<div><span>${local(name)}</span><strong>${text}</strong></div>`;
    const atr = Number.isFinite(row?.atr14) && row.close > 0
      ? numeric("$" + value(row.atr14) + " · " + percent(100 * row.atr14 / row.close)) : local("N/A");
    const volume = Number.isFinite(row?.relative_volume) ? numeric(value(row.relative_volume) + "×") : local("N/A");
    const macd = momentum === null ? local("N/A") : local(momentum > 0 ? "Above signal" : momentum < 0 ? "Below signal" : "At signal");
    return field("Technical summary", date(day)) +
      field("Trend", direction) +
      field("Momentum", local("RSI") + " " + numeric(value(row?.rsi14)) + " · " + local("MACD") + " " + macd) +
      field("Volatility (ATR)", atr) + field("Relative volume", volume) +
      `<span class="technical-conflict">${conflict ? local("Trend and momentum disagree") : ""}</span>`;
  }

  function inspect(index, reset = false) {
    if (reset) pinnedDay = null;
    if (!expanded || !activeDims || !activePoints[index] || !series.size) return;
    const day = activePoints[index].date;
    const row = series.get(day);
    $("technicalSummary").innerHTML = summary(row, day);
    const panels = $("technicalIndicators");
    for (const label of panels.querySelectorAll("[data-indicator-date]")) label.textContent = formatDate(day);
    for (const field of panels.querySelectorAll("[data-indicator-value]")) {
      field.textContent = value(row?.[field.dataset.indicatorValue], 4);
    }
    for (const cursor of panels.querySelectorAll(".technical-indicator-cursor")) {
      cursor.setAttribute("d", `M${activeDims.x(index).toFixed(2)} 8v56`);
    }
  }

  // A press on either plot can dismiss the layer controls and trigger a
  // resize. Keep the chosen date across that redraw, until the next hover.
  function inspectPointer(index, event) {
    if (!activePoints[index]) return;
    pinnedDay = event.type === "pointerdown" ? activePoints[index].date : null;
    $("securityDetailChart").inspectSession?.(index);
  }

  function leavePointer(event) {
    if (event.pointerType === "mouse" && !pinnedDay) $("securityDetailChart").resetInspection?.();
  }

  // Direction describes the selected dated rule, independently of whether
  // it subsequently confirmed, failed, expired or lost follow-up.
  const directions = {
    up: ["+1", "Positive (bullish)"],
    down: ["−1", "Negative (bearish)"],
    neutral: ["0", "Neutral"],
  };
  const statusMeaning = {
    confirmed: "The rule was met. Follow-up lasts up to five more trading sessions.",
    developing: "The setup is waiting for a confirming close within five trading sessions.",
    failed: "The price closed beyond the invalidation level against the original direction.",
    observed: "This is a dated observation. The five-session expiry rule does not apply.",
  };

  function markerInterpretation(event) {
    const direction = Object.hasOwn(directions, event.direction) ? event.direction : "unknown";
    const [score, label] = directions[direction] || [t("N/A"), "Direction unavailable"];
    const status = event.status === "expired"
      ? (event.confirmed_on ? "Five trading sessions passed after confirmation. The signal is no longer active."
        : "Five trading sessions passed without confirmation. The setup is no longer active.")
      : statusMeaning[event.status] || "Status unavailable";
    const meaning = event.rule === "macd_up" ? "MACD crossed above its signal line. This is a bullish crossover even when both lines are below zero."
      : event.rule === "macd_down" ? "MACD crossed below its signal line. This is a bearish crossover even when both lines are above zero."
      : ruleNotes[event.rule];
    const statusDate = event.status_date || (event.status === "confirmed" ? event.confirmed_on : null);
    const warnings = [];
    if (event.interrupted) warnings.push(t("A break in verified history ended follow-up for this marker."));
    if (error || data?.state === "stale") {
      const warning = ["confirmed", "developing"].includes(event.status)
        ? "Historical data only. Current status is unknown." : "Historical data only.";
      warnings.push(t(warning) + (data?.as_of ? " " + formatDate(data.as_of) : ""));
    }
    return { direction, score, label, status, meaning, statusDate, warnings };
  }

  const resultLabels = {
    success: "Succeeded", failed: "Failed", up: "Up", down: "Down", flat: "Flat",
    pending: "Active", unavailable: "Unavailable", unconfirmed: "Unconfirmed · excluded",
  };

  function priceChange(change) {
    if (change && Math.abs(change) < .01) return (change < 0 ? "↓" : "↑") + " <" + fmt(.01) + "%";
    const sign = change < 0 ? "−" : change > 0 ? "+" : "";
    return sign + fmt(Math.abs(change), 2) + "%";
  }

  // Keep the chart's plain-text title and the picker aligned, including the
  // actual sign of the price change on successful bearish signals.
  function historyView(event) {
    const history = markerHistory(event);
    if (!history) return null;
    const { previous, current, next, counts, total, asOf, counted } = history;
    const neutral = event.direction === "neutral";
    const keys = neutral ? ["up", "down", "flat"] : ["success", "failed", "flat"];
    if (counts.pending) keys.push("pending");
    if (counts.unavailable) keys.push("unavailable");
    const results = keys.map(key => ({ key, label: t(resultLabels[key]), value: fmt(counts[key], 0) }));
    const rows = [];
    function add(label, match, selected = false) {
      if (!match) return;
      const result = match.invalidated ? "Failed (invalidated)" : resultLabels[match.outcome];
      rows.push({
        label: t(label), selected, date: formatDate(match.date), outcome: match.outcome, result: t(result),
        end: match.end && formatDate(match.end), change: match.end && priceChange(match.change),
      });
    }
    add("Previous", previous);
    add("Selected", current || { date: event.date, outcome: "unconfirmed" }, true);
    add("Next", next);
    const note = current && !counted ? t("Only the latest pattern anchor on this date counts.") : "";
    const method = neutral ? "Price change after five sessions. Neutral signals have no success or failure."
      : event.status === "observed" ? "Success means the fifth close moved in the indicated direction."
      : event.direction === "up" ? "Success requires a higher close after five trading sessions without invalidation."
      : "Success requires a lower close after five trading sessions without invalidation.";
    return {
      heading: t("Same signal and direction") + " · " + fmt(total, 0),
      through: t("Through") + " " + formatDate(asOf), results, rows, note, method: total ? t(method) : "",
    };
  }

  function historyLines(event) {
    const view = historyView(event);
    if (!view) return [];
    return [
      view.heading + " · " + view.through,
      view.results.map(item => item.label + " " + item.value).join(" · "),
      ...view.rows.map(row => [row.label + " " + row.date, row.result, row.end,
        row.change && t("Price change") + " " + bidiIsolate(row.change, "ltr")].filter(Boolean).join(" · ")),
      view.note, view.method,
    ];
  }

  function historyContent(event) {
    const view = historyView(event);
    if (!view) return "";
    return `<div class="marker-history">
      <div class="marker-history-head"><strong>${esc(view.heading)}</strong><span>${esc(view.through)}</span></div>
      <div class="marker-counts">${view.results.map(item =>
        `<span data-outcome="${item.key}">${esc(item.label)} <b>${numeric(item.value)}</b></span>`).join("")}</div>
      <div class="marker-matches" role="table" aria-label="${esc(view.heading)}">
        <div class="marker-match" role="row">
          <span role="columnheader">${local("Signal")}</span>
          <span role="columnheader">${local("Outcome")}</span>
          <span role="columnheader">${local("Price change")}</span>
        </div>
        ${view.rows.map(row => `<div class="marker-match${row.selected ? " marker-selected" : ""}" role="row">
          <span role="cell">${esc(row.label)} ${numeric(row.date)}</span>
          <span role="cell"><b data-outcome="${row.outcome}">${esc(row.result)}</b> ${row.end ? numeric(row.end) : ""}</span>
          <span role="cell">${row.change ? numeric(row.change) : "—"}</span>
        </div>`).join("")}
      </div>
      ${view.note ? `<small>${esc(view.note)}</small>` : ""}
      ${view.method ? `<small>${esc(view.method)}</small>` : ""}
    </div>`;
  }

  function markerTipContent(event) {
    const { direction, score, label, status, meaning, statusDate, warnings } = markerInterpretation(event);
    const earlier = event.confirmed_on && event.confirmed_on !== statusDate;
    return `<strong>${local(ruleLabels[event.rule])} · ${date(event.date)}</strong>
      <div class="marker-direction" data-direction="${direction}">${local("Original direction score")} ${numeric(score)} · ${local(label)}</div>
      <div>${local(meaning)}</div>
      <div class="marker-status"><strong>${local(statuses[event.status] || "N/A")}${statusDate ? " · " + date(statusDate) : ""}</strong>
      ${earlier ? `<span> · ${local("Confirmed on")} ${date(event.confirmed_on)}</span>` : ""}
      <div>${local(status)}</div></div>
      ${warnings.map(text => `<div class="marker-warning">${esc(text)}</div>`).join("")}
      ${historyContent(event)}
      <small>${local("The score shows direction only. It gives no strength or probability estimate.")}</small>`;
  }

  function connectMarkerTip() {
    const field = $("technicalMarkerField"), select = $("technicalMarker");
    const button = $("technicalMarkerHelp"), tip = $("technicalMarkerTip");
    // The expanded chart can refit after the picker has received focus,
    // moving the field without a window resize or a scroll event.
    const layout = new ResizeObserver(position);
    let pinned = false, timer;
    function hide() {
      clearTimeout(timer);
      layout.disconnect();
      pinned = false;
      tip.hidden = true;
      button.setAttribute("aria-expanded", "false");
    }
    function position() {
      if (tip.hidden) return;
      const rect = field.getBoundingClientRect();
      if (!rect.width || rect.bottom <= 0 || rect.top >= innerHeight) return hide();
      const above = rect.top - 16, below = innerHeight - rect.bottom - 16;
      tip.style.maxHeight = Math.max(above, below, 0) + "px";
      const { width, height } = tip.getBoundingClientRect();
      tip.tabIndex = tip.scrollHeight > tip.clientHeight ? 0 : -1;
      const start = state.language === "he" ? rect.right - width : rect.left;
      tip.style.left = Math.max(8, Math.min(start, document.documentElement.clientWidth - width - 8)) + "px";
      tip.style.top = (height <= below || below >= above ? rect.bottom + 8 : rect.top - height - 8) + "px";
    }
    function show() {
      clearTimeout(timer);
      if (select.disabled || !tip.hasChildNodes()) return;
      if (tip.hidden) {
        for (const id of ["securityDetailChart", "technicalControls", "technicalIndicators"]) layout.observe($(id));
      }
      tip.hidden = false;
      button.setAttribute("aria-expanded", "true");
      position();
    }
    field.addEventListener("pointerenter", e => { if (e.pointerType !== "touch") show(); });
    field.addEventListener("pointerleave", () => {
      timer = setTimeout(() => {
        if (!pinned && !field.matches(":hover, :focus-within")) hide();
      }, 160);
    });
    tip.addEventListener("pointerenter", () => clearTimeout(timer));
    field.addEventListener("focusin", show);
    field.addEventListener("focusout", e => { if (!field.contains(e.relatedTarget)) hide(); });
    button.addEventListener("click", () => {
      if (pinned) return hide();
      pinned = true;
      show();
    });
    select.addEventListener("pointerdown", hide);
    select.addEventListener("change", show);
    document.addEventListener("pointerdown", e => {
      if (!tip.hidden && !field.contains(e.target)) hide();
    }, true);
    document.addEventListener("keydown", e => {
      if (e.key !== "Escape" || tip.hidden) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      // A short viewport can put keyboard focus inside the scrollable explanation.
      if (tip.contains(document.activeElement)) select.focus({ preventScroll: true });
      hide();
    }, true);
    document.addEventListener("scroll", position, true);
    window.addEventListener("resize", position);
    return event => {
      if (!event) hide();
      tip.innerHTML = event ? markerTipContent(event) : "";
      tip.scrollTop = 0;
      position();
    };
  }

  let updateMarkerTip;

  function markerEvidence(event) {
    if (!event) return `<p class="section-note">${local("No pattern markers in this chart range.")}</p>`;
    const dividend = series.get(event.date)?.dividend;
    let dividendNote = dividend > 0 ? `<p class="section-note">${local("This session was an ex-dividend date. The distribution may affect the price move.")} ${price(dividend)}</p>` : "";
    if (event.shape) {
      const start = ChartFormations.firstDate(event);
      const dates = [...series.values()].filter(b => b.dividend > 0 && b.date >= start && b.date < event.date);
      if (dates.length) dividendNote += `<p class="section-note">${local("Earlier ex-dividend dates in this pattern may affect price comparisons.")}
        ${dates.map(b => date(b.date)).join(", ")}</p>`;
    }
    if (event.rule === "doji") {
      return `<div class="technical-evidence-summary"><strong>${local(ruleLabels[event.rule])}</strong>
        · ${date(event.date)} · ${local("Provider close at marker")} ${price(event.price)}
        <p class="section-note">${local(ruleNotes[event.rule])}</p>${dividendNote}</div>`;
    }
    if (eventLayer(event.rule) === "cross") {
      return `<div class="technical-evidence-summary"><strong>${local(ruleLabels[event.rule])}</strong>
        · ${date(event.date)} · ${local("MA 50")} ${price(event.value)} · ${local("MA 200")} ${price(event.reference)}
        <p class="section-note">${local(ruleNotes[event.rule])}</p>${dividendNote}</div>`;
    }
    return `<div class="technical-evidence-summary">
      <strong>${local(ruleLabels[event.rule])}</strong> <span class="badge neutral">${local(statuses[event.status] || "N/A")}</span>
      <p class="section-note">${local(ruleNotes[event.rule])}</p>
      ${event.interrupted ? `<p class="section-note">${local("A break in verified history ended follow-up for this marker.")}</p>` : ""}
      ${dividendNote}
      </div>
      <dl class="technical-facts">
        ${event.shape ? numberField("Pattern start", date(ChartFormations.firstDate(event))) : ""}
        ${numberField("Pattern anchor date", date(event.anchor))}
        ${numberField("Chart marker date", date(event.date))}
        ${numberField("Confirmed on", date(event.confirmed_on))}
        ${numberField("Current status date", date(event.status_date))}
        ${numberField("Provider close at marker", price(event.price))}
        ${Number.isFinite(event.level) ? numberField("Rule price level", price(event.level)) : ""}
        ${Number.isFinite(event.invalidation) ? numberField("Invalidation level", price(event.invalidation)) : ""}
        ${Number.isFinite(event.value) ? numberField("Observed measure", numeric(value(event.value, 4))) : ""}
        ${Number.isFinite(event.reference) ? numberField("Reference measure", numeric(value(event.reference, 4))) : ""}
      </dl>
      <p class="section-note">${local("An unconfirmed setup expires after five sessions. Confirmed markers remain active for up to five subsequent sessions. An opposite close beyond the invalidation level ends the signal early.")}</p>`;
  }

  function renderStatus() {
    const toggle = $("technicalToggle");
    toggle.hidden = !viewDetail || viewDetail.currency !== "USD" || /^BOND|FUTURE|OPTION/.test(String(viewDetail.asset_class || "").toUpperCase());
    setMenu(menuOpen && expanded);
    toggle.classList.toggle("active", expanded);
    $("technicalCount").hidden = !expanded;
    $("technicalCount").textContent = String(layers.size);
    $("technicalControls").hidden = !expanded;
    $("technicalResults").hidden = !expanded;
    if (!expanded) updateMarkerTip?.(null);
    $("technicalControls").setAttribute("aria-busy", String(loading));
    $("technicalRetry").hidden = loading || !expanded || !(error || ["missing", "stale"].includes(data?.state));
    $("technicalSummary").hidden = !expanded || !series.size || !activePoints.length;
    const notices = [];
    if (loading) notices.push(t("Loading technical analysis…"));
    else if (error) notices.push(t("Could not load technical analysis. Retry to check the history again."));
    if (data?.as_of) {
      const provenance = [sources[data.source], formatDate(data.as_of), t("Provider session prices · USD")].filter(Boolean);
      notices.push(provenance.join(" · "));
    }
    if (data) notices.push(...[...new Set((data.reasons || []).filter(code => reasons[code]).map(code => t(reasons[code])))]);
    if (!notices.length && data?.state === "missing") notices.push(t(reasons.no_history));
    const status = $("technicalStatus");
    const content = notices.join(" ");
    if (status.textContent !== content) status.textContent = content;
  }

  function renderFormationTools(plot) {
    const patterns = plot?.patterns || [];
    const enabled = layers.has("patterns") && series.size && activePoints.length;
    $("formationTools").hidden = !enabled;
    if (!enabled) return;
    const choice = $("formationChoice");
    choice.hidden = choice.labels[0].hidden = !patterns.length;
    choice.innerHTML = '<option value="" disabled>' + local("Detected pattern") + '</option>' +
      [...patterns].reverse().map(item => `<option value="${esc(item.id)}">${esc(markerLabel(item))}</option>`).join("");
    choice.value = plot?.chosen?.shape ? plot.chosen.id : "";
    $("formationZoom").hidden = !choice.value ||
      !state.securityHistory.some(p => p.date === ChartFormations.firstDate(plot.chosen));
    $("formationNote").textContent = !patterns.length ? t("No chart or candlestick patterns in view.")
      : plot.formationNote ? t(plot.formationNote) : "";
  }

  function renderMarkers(points, dims, plot) {
    const events = inView(points).reverse();
    const select = $("technicalMarker");
    const event = plot?.chosen || events[0];
    renderFormationTools(plot);
    $("technicalPatterns").hidden = !enabledLayers(["markers", "cross", "divergence", "patterns"]).length || !data?.series?.length;
    select.innerHTML = events.map(item => `<option value="${esc(item.id)}">${esc(markerLabel(item))}</option>`).join("");
    select.disabled = !event;
    select.value = event?.id ?? "";
    $("technicalMarkerField").hidden = !event;
    updateMarkerTip(event);
    $("technicalEvidence").innerHTML = event ? `<p class="section-note">${local("Choose a dated marker to inspect it. Numbered markers group nearby dates.")}</p>${markerEvidence(event)}` : markerEvidence(event);
    $("securityDetailChart").querySelectorAll("[data-technical-marker]").forEach(mark => {
      const group = JSON.parse(mark.dataset.technicalMarkerGroup);
      mark.setAttribute("aria-pressed", String(group.includes(event?.id)));
    });
    const panels = dims && series.size ? enabledLayers(Object.keys(indicators)) : [];
    const samples = panels.length ? indicatorSamples(points) : [];
    $("technicalIndicators").innerHTML = panels.map(layer => indicatorPanel(indicators[layer], samples, dims)).join("");
  }

  const rateCell = rate => rate?.n ? `<strong>${numeric(percent(rate.historical_pct))}</strong>
    <span class="technical-count">${numeric(`${fmt(rate.hits, 0)} / ${fmt(rate.n, 0)}`)}</span>
    ${Array.isArray(rate.wilson95_iid_pct) ? `<small>${numeric(rate.wilson95_iid_pct.map(percent).join(" – "))}</small>` : ""}`
    : `<span class="technical-count">${local("No observations")}</span>`;
  const rangeCell = range => Array.isArray(range) ? numeric(range.map(percent).join(" / ")) : local("N/A");

  function studyTable(horizon, setup) {
    const definitions = [
      numberField("Frozen alert level", price(setup?.level)),
      numberField("Distance in ATR units", numeric(value(setup?.gap_atr))),
      numberField("Comparable distance range", numeric({ "0-1": "0–1", "(1,2]": ">1–2", ">2": ">2" }[setup?.group] || t("N/A"))),
      numberField("5% upside target", price(setup?.target_up)),
      numberField("5% downside threshold", price(setup?.target_down)),
    ];
    if (!horizon.all_origins?.alert?.n) return `<dl class="technical-facts">${definitions.join("")}</dl>
      <p class="section-note">${local("No verified starts have enough completed sessions for this study window.")}</p>`;
    const rows = Object.entries(outcomes).map(([key, label]) =>
      `<tr><th scope="row">${local(label)}</th><td>${rateCell(horizon.same_gap?.[key])}</td><td>${rateCell(horizon.all_origins?.[key])}</td></tr>`).join("");
    return `<dl class="technical-facts">${definitions.join("")}</dl>
      <p class="section-note">${local("The study freezes the latest 20-session level at each starting date. A closing alert must cross that level. Chart markers and saved technical rules check the rolling level on each session.")}</p>
      <p class="section-note">${local("Forward returns compare closing prices. Post-alert returns run from the next session’s open through the same number of sessions after the alert. Both exclude fees, distributions, and currency effects.")}</p>
      <p class="section-note">${local("Comparable starts are grouped by distance to the frozen level in ATR units. A case can touch both price targets.")}</p>
      <table class="technical-table">
        <caption>${local("Historical rates · hits / observations · 95% Wilson reference interval")}</caption>
        <thead><tr><th scope="col">${local("Outcome")}</th><th scope="col">${local("Similar distance")}</th><th scope="col">${local("All starts")}</th></tr></thead>
        <tbody>${rows}
          <tr><th scope="row">${local("Forward return · P10 / median / P90")}</th>
            <td>${rangeCell(horizon.same_gap?.forward_p10_p50_p90_pct)}</td><td>${rangeCell(horizon.all_origins?.forward_p10_p50_p90_pct)}</td></tr>
          <tr><th scope="row">${local("Post-alert return · P10 / median / P90")}</th>
            <td>${rangeCell(horizon.same_gap?.post_p10_p50_p90_pct)}</td><td>${rangeCell(horizon.all_origins?.post_p10_p50_p90_pct)}</td></tr>
        </tbody>
      </table>
      <div class="technical-study-meta">
        ${horizon.first_origin ? `<span>${local("Evaluated interval")} ${numeric(`${formatDate(horizon.first_origin)} – ${formatDate(horizon.last_end)}`)}</span>` : ""}
        <span>${local("Starts awaiting full follow-up")} ${numeric(value(horizon.pending, 0))}</span>
      </div>
      <p class="section-note">${local("The Wilson range assumes independent observations. The return percentiles describe the historical spread. Small samples carry substantial uncertainty.")}</p>`;
  }

  function renderCalibration(horizon) {
    const select = $("technicalCalibrationEvent");
    const event = select.value || "alert";
    select.innerHTML = Object.entries(outcomes).map(([key, label]) =>
      `<option value="${key}">${local(label)}</option>`).join("");
    select.value = event;
    const diagnosis = horizon?.diagnostics?.[event];
    const calibration = diagnosis?.calibration || [];
    const rows = calibration.map(bin =>
      `<tr><th scope="row">${numeric(`${percent(bin.lower_pct)} – ${percent(bin.lower_pct + 20)}`)}</th>
        <td>${numeric(percent(bin.mean_forecast_pct))}</td><td>${rateCell(bin.observed)}</td></tr>`).join("");
    const returnDiagnostic = horizon?.return_diagnostic;
    $("technicalCalibrationContent").innerHTML = `<p class="section-note">${local("Each replay uses only outcomes available by its historical start date. The baseline uses all prior starts. Both methods are scored on the same later cases.")}</p>
      ${diagnosis?.n ? `<dl class="technical-facts">
        ${numberField("Scored cases", numeric(value(diagnosis.n, 0)))}
        ${numberField("Similar-distance Brier loss", numeric(value(diagnosis.matched_brier, 4)))}
        ${numberField("Baseline Brier loss", numeric(value(diagnosis.base_brier, 4)))}
      </dl><p class="section-note">${local("Lower Brier loss indicates smaller probability errors in this replay.")}</p>
      ${rows ? `<table class="technical-table"><thead><tr><th scope="col">${local("Probability band")}</th><th scope="col">${local("Mean replay probability")}</th><th scope="col">${local("Observed frequency")}</th></tr></thead><tbody>${rows}</tbody></table>` : ""}`
      : `<p class="section-note">${local("Too few completed cases for calibration in this group.")}</p>`}
      ${returnDiagnostic?.n ? `<dl class="technical-facts">
        ${numberField("Inside historical return range", numeric(`${returnDiagnostic.covered} / ${returnDiagnostic.n}`))}
        ${numberField("Below range", numeric(value(returnDiagnostic.below, 0)))}
        ${numberField("Above range", numeric(value(returnDiagnostic.above, 0)))}
        ${numberField("Median return error", numeric(percent(returnDiagnostic.matched_mae_pct)))}
        ${numberField("Baseline median error", numeric(percent(returnDiagnostic.base_mae_pct)))}
        ${numberField("Zero-return baseline error", numeric(percent(returnDiagnostic.zero_mae_pct)))}
      </dl>` : ""}`;
  }

  function currentHorizon() {
    return data?.study?.horizons?.find(row => row.horizon === Number($("technicalHorizon").value));
  }

  function renderStudy() {
    $("technicalStudy").hidden = !data?.study;
    if (!data?.study) return;
    const selected = currentHorizon();
    const current = selected && !loading && !error && data.study.side === side ? selected : null;
    const content = $("technicalStudyContent");
    content.setAttribute("aria-busy", String(loading));
    const nextContext = [data, state.language, current, loading, error];
    if (!studyContext || nextContext.some((item, i) => item !== studyContext[i])) {
      content.innerHTML = `<p class="technical-forecast-state">${local("Live forecast unavailable. Historical results are shown when enough verified sessions are available.")}</p>
        ${current ? studyTable(current, data.study.setup) : `<p class="section-note">${local(loading ? "Loading historical study…" : "Study unavailable for this alert condition.")}</p>`}`;
      $("technicalCalibration").hidden = !current;
      if (current) renderCalibration(current);
      studyContext = nextContext;
    }
    const predictionCount = data.study.horizons?.reduce((sum, row) => sum + (row.prediction_count || 0), 0);
    $("technicalArchive").hidden = !current || !canWrite() || !data.snapshot || !predictionCount;
    $("technicalArchive").setAttribute("aria-disabled", String(archiveBusy));
    const archiveMessage = archiveStatus ? t(archiveStatus) : "";
    if ($("technicalArchiveStatus").textContent !== archiveMessage) $("technicalArchiveStatus").textContent = archiveMessage;
    $("technicalExplain").hidden = !current || typeof window.explainTechnicalAnalysis !== "function";
  }

  function render(points, dims, focusedMarker, plotLayers) {
    resetForDetail();
    if (!expanded || points[0]?.date !== activePoints[0]?.date || points.at(-1)?.date !== activePoints.at(-1)?.date) {
      pinnedDay = null;
    }
    activePoints = points;
    activeDims = dims;
    renderStatus();
    if (!expanded) return;
    renderStudy();
    const context = [data, state.language, points[0]?.date, points.at(-1)?.date, points.length, dims?.width, dims?.padLeft, dims?.plotWidth, state.securityHistory, state.securityChartMode, plotLayers?.formationNote, error];
    if (!chartContext || context.some((item, i) => item !== chartContext[i])) {
      renderMarkers(points, dims, plotLayers);
      chartContext = context;
    }
    const selected = plotLayers?.chosen?.shape || plotLayers?.chosen?.id === selectedMarker ? plotLayers.chosen : null;
    const index = points.findIndex(point => point.date === (pinnedDay || selected?.date));
    if (index >= 0) $("securityDetailChart").inspectSession?.(index);
    else inspect(points.length - 1);
    const note = $("technicalLayerNote");
    const { rangeUnavailable, short } = plotLayers || {};
    note.hidden = !(rangeUnavailable || short);
    note.textContent = [rangeUnavailable && t("The range needs 20 earlier daily candles. Single prices are skipped."),
      short && t("Some overlays need more daily prices. Try a longer chart period.")].filter(Boolean).join(" ");
    if (focusedMarker !== undefined) {
      const marks = $("securityDetailChart").querySelectorAll("[data-technical-marker]");
      const match = [...marks].find(mark => JSON.parse(mark.dataset.technicalMarkerGroup).includes(focusedMarker));
      const fallback = !$("technicalMarker").disabled && !$("technicalPatterns").hidden
        ? $("technicalMarker") : $("securityDetailChart").querySelector("svg");
      (match || fallback)?.focus({ preventScroll: true });
    }
  }

  function selectMarker(id, moveFocus = false) {
    if (!markers.some(event => event.id === id)) return;
    pinnedDay = null;
    selectedMarker = id;
    chartContext = null;
    renderSecurityChart();
    if (moveFocus) $("technicalMarker").focus();
  }

  async function saveReplay() {
    if ($("technicalArchive").hidden || archiveBusy || !data?.snapshot || !canWrite()) return;
    const params = query();
    params.set("snapshot", data.snapshot);
    const owner = viewDetail;
    const version = requestVersion;
    const current = () => version === requestVersion && owner === state.securityDetail && expanded;
    archiveBusy = true;
    archiveStatus = "Saving replay…";
    renderStudy();
    try {
      const result = await api(`/api/security/technical/archive?${params}`, { method: "POST" });
      if (current()) archiveStatus = result.created ? "Replay saved." : "This replay is already saved.";
    } catch (failure) {
      if (!current()) return;
      if (failure.status === 409) {
        const reload = load();
        const reloadVersion = requestVersion;
        await reload;
        if (reloadVersion === requestVersion && owner === state.securityDetail && expanded) {
          archiveStatus = error ? "History changed. Retry technical analysis before saving."
            : "History changed. Review the refreshed study before saving.";
          renderStudy();
        }
      } else {
        archiveStatus = failure.status === 403 ? "Saving a replay requires an administrator or operator." : "Could not save replay. Try again.";
      }
    } finally {
      if (current()) {
        archiveBusy = false;
        renderStudy();
      }
    }
  }

  function connect() {
    if (!$("technicalToggle")) return;
    updateMarkerTip = connectMarkerTip();
    $("technicalToggle").addEventListener("click", () => {
      resetForDetail();
      if (expanded) return setMenu(!menuOpen);
      expanded = true;
      setMenu(true);
      renderSecurityChart();
      if (!data || error || data.side !== side) load();
    });
    $("technicalDone").addEventListener("click", () => setMenu(false, true));
    $("technicalOff").addEventListener("click", () => {
      setMenu(false, true);
      expanded = loading = archiveBusy = false;
      controller?.abort();
      requestVersion++;
      chartContext = null;
      selectedMarker = "";
      renderSecurityChart();
    });
    document.addEventListener("click", event => {
      if (menuOpen && !event.target.closest("#technicalControls, #technicalToggle")) setMenu(false);
    });
    document.addEventListener("keydown", event => {
      if (menuOpen && event.key === "Escape") {
        event.stopPropagation();
        event.preventDefault();
        setMenu(false, true);
      }
    }, true);
    const seek = event => {
      if (!activeDims || !event.target.closest(".technical-indicator svg")) return;
      // Avoid a compatibility mousedown blurring the price chart and resetting
      // the date immediately after the first touch. Vertical panning stays native.
      if (event.type === "pointerdown") event.preventDefault();
      const rect = event.target.closest("svg").getBoundingClientRect();
      const x = (event.clientX - rect.left) * activeDims.width / rect.width;
      const index = Math.floor((x - activeDims.padLeft) / activeDims.slot);
      inspectPointer(index, event);
    };
    $("technicalIndicators").addEventListener("pointermove", seek);
    $("technicalIndicators").addEventListener("pointerdown", seek);
    $("technicalIndicators").addEventListener("pointerleave", leavePointer);
    $("technicalRetry").addEventListener("click", () => {
      $("technicalToggle").focus({ preventScroll: true });
      load();
    });
    $("technicalLayers").addEventListener("change", event => {
      const box = event.target.closest("input[type=checkbox]");
      if (!box) return;
      if (box.value === "patterns") {
        if (box.checked || markers.some(m => m.id === selectedMarker && m.shape)) {
          selectedMarker = "";
          pinnedDay = null;
        }
      }
      if (box.checked) layers.add(box.value);
      else layers.delete(box.value);
      try {
        if (owner) localStorage.setItem(storageKey(), JSON.stringify([...layers]));
      } catch { /* This view still works when browser storage is disabled. */ }
      chartContext = null;
      renderSecurityChart();
    });
    $("formationChoice").addEventListener("change", event => selectMarker(event.target.value));
    $("formationZoom").addEventListener("click", () => {
      const item = markers.find(m => m.id === $("formationChoice").value);
      if (!item?.shape) return;
      const points = securityChartPoints();
      const first = points.findIndex(p => p.date === ChartFormations.firstDate(item));
      const last = points.findIndex(p => p.date === item.date);
      if (first < 0 || last < 0) return;
      selectedMarker = item.id;
      pinnedDay = null;
      chartContext = null;
      setSecurityChartZoom(first - 4, last + 3, points.length, { focusChart: true });
    });
    $("technicalMarker").addEventListener("change", event => selectMarker(event.target.value));
    $("securityDetailChart").addEventListener("click", event => {
      const mark = event.target.closest("[data-technical-marker]");
      if (mark) selectMarker(mark.dataset.technicalMarker, true);
    });
    $("securityDetailChart").addEventListener("keydown", event => {
      const mark = event.target.closest("[data-technical-marker]");
      if (mark && [" ", "Enter"].includes(event.key)) {
        event.preventDefault();
        selectMarker(mark.dataset.technicalMarker, true);
      }
    });
    $("technicalHorizon").addEventListener("change", renderStudy);
    $("technicalSide").addEventListener("change", event => { side = event.target.value; load(); });
    $("technicalCalibrationEvent").addEventListener("change", () => renderCalibration(currentHorizon()));
    $("technicalArchive").addEventListener("click", saveReplay);
    $("technicalExplain").addEventListener("click", () => {
      if (!$("technicalExplain").hidden) {
        const visible = markers.filter(event => layers.has(eventLayer(event.rule)));
        window.explainTechnicalAnalysis({ ...data, markers: visible }, visible.find(event => event.id === $("technicalMarker").value));
      }
    });
  }

  window.technicalRuleLabel = rule => t(ruleLabels[String(rule).replace(/^technical_/, "")] || "N/A");
  window.technicalStatusLabel = status => t(statuses[status] || "N/A");
  document.addEventListener("DOMContentLoaded", connect, { once: true });
  return { chartSessions, plot, render, inspect, inspectPointer, leavePointer };
})();
