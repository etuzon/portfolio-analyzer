// Security detail and alert charts. Group only the drawing, never the history or zoom state.
window.SecurityPlot = (() => {
  const ink = { up: "#4ddebb", down: "#ff7c89", flat: "#c6d2e1", line: "#5cbaff" };
  const averageColors = {
    7: "#b5e564", 10: "#83e8f7", 15: "#ff9261",
    30: "#e5edf9", 50: "#ff98bd", 200: "#c6a0ff",
  };
  const coord = n => n.toFixed(2);
  const datum = (label, value) => `<span>${esc(t(label))} <bdi dir="ltr">${esc(value)}</bdi></span>`;

  function buckets(points, size) {
    const result = [];
    for (let i = 0; i < points.length;) {
      const first = points[i];
      let end = i;
      let high = first.high, low = first.low, volume = first.volume;
      while (first.ohlc && end + 1 < Math.min(i + size, points.length)) {
        const next = points[end + 1];
        if (!next.ohlc || next.breakBefore) break;
        end++;
        high = Math.max(high, next.high);
        low = Math.min(low, next.low);
        volume = volume == null || next.volume == null ? null : volume + next.volume;
      }
      const last = points[end];
      result.push({ ...first, high, low, volume, close: last.close, price: last.price,
        start: i, end, endDate: last.date, count: end - i + 1 });
      i = end + 1;
    }
    return result;
  }

  function candle(bar, x, y, width) {
    const closeY = y(bar.close ?? bar.price);
    if (!bar.ohlc) return `<circle class="single-price" cx="${x}" cy="${closeY}" r="2.2" fill="${ink.flat}"/>`;
    const up = bar.close > bar.open, flat = bar.close === bar.open;
    const color = flat ? ink.flat : up ? ink.up : ink.down;
    const openY = y(bar.open);
    const half = width / 2;
    const top = Math.min(openY, closeY), bottom = Math.max(openY, closeY);
    const wick = `M0 ${coord(y(bar.high))}V${coord(top)} M0 ${coord(bottom)}V${coord(y(bar.low))}`;
    const body = flat
      ? `<path d="M-${half} ${coord(closeY)}h${width}" stroke-width="2"/>`
      : `<rect x="-${half}" y="${coord(top)}" width="${width}" height="${coord(Math.max(.01, bottom-top))}" fill="${up ? "none" : color}"/>`;
    return `<g class="price-candle ${flat ? "flat" : up ? "up" : "down"}" transform="translate(${coord(x)} 0)" stroke="${color}" stroke-width="1.4"><path d="${wick}"/>${body}</g>`;
  }

  function seriesPath(series, x, y, color, dash = "", areaBase = null) {
    let d = "", areas = "", dots = "", start = 0, end = 0, previous = null;
    const finish = () => {
      if (!d) return;
      if (start === end) dots += `<circle cx="${start}" cy="${y(previous.value)}" r="3" fill="${color}"/>`;
      if (areaBase !== null) areas += `${d}L${end} ${areaBase}H${start}Z`;
    };
    let path = "";
    for (const point of series) {
      if (previous && (point.breakBefore || point.index !== previous.index + 1)) {
        finish();
        path += d;
        d = "";
      }
      end = coord(x(point.index));
      if (!d) start = end;
      d += `${d ? "L" : "M"}${end} ${coord(y(point.value))}`;
      previous = point;
    }
    finish();
    return `${areas ? `<path d="${areas}" fill="url(#stockArea)"/>` : ""}
      <path d="${path + d}" stroke="${color}" stroke-width="${areaBase === null ? 1.6 : 2.2}" stroke-dasharray="${dash || "none"}" stroke-linejoin="round" fill="none"/>${dots}`;
  }

  function layout(values, width, hasVolume, count, expandedHeight, hasMarkers = false, tagWidth = 0, hasPanels = false) {
    let min = Math.min(...values), max = Math.max(...values);
    if (max === min) {
      const margin = Math.abs(min) * .01 || 1;
      min -= margin;
      max += margin;
    }
    const span = max - min;
    const unit = 10 ** Math.floor(Math.log10(span / 4));
    const step = [1, 2, 2.5, 5, 10].map(n => n * unit).find(n => n >= span / 5) || unit * 10;
    const ticks = [];
    for (let n = Math.ceil(min / step); n <= Math.floor(max / step) && ticks.length < 7; n++) ticks.push(n * step);
    const digits = Math.min(12, Math.max(2, 1 - Math.floor(Math.log10(step))));
    const labels = ticks.map(n => fmt(n, digits));
    const padLeft = Math.max(64, 16 + 7.6 * Math.max(...labels.map(label => label.length)));
    const padRight = 16 + tagWidth, padTop = hasMarkers ? 38 : 18, padBottom = 34;
    const volumeHeight = hasVolume ? (hasPanels ? 42 : width < 560 ? 52 : 66) : 0;
    const plotHeight = expandedHeight
      ? Math.max(width < 760 || hasPanels ? 196 : 270, expandedHeight - padTop - padBottom - (hasVolume ? volumeHeight + 22 : 0))
      : Math.max(220, Math.min(350, Math.round(width * .245)));
    const plotWidth = width - padLeft - padRight;
    const priceBottom = padTop + plotHeight;
    const volumeTop = priceBottom + (hasVolume ? 22 : 0);
    const base = volumeTop + volumeHeight;
    const height = base + padBottom;
    const slot = plotWidth / count;
    const x = i => padLeft + (i + .5) * slot;
    const y = price => padTop + (max - price) / span * plotHeight;
    const grid = ticks.map((n, i) => `<path d="M${padLeft} ${coord(y(n))}h${plotWidth}" stroke="#2c394a"/>
      <text x="${padLeft - 10}" y="${coord(y(n)+4)}" text-anchor="end">${esc(labels[i])}</text>`).join("");
    return { width, height, padTop, padLeft, padRight, padBottom, plotWidth, plotHeight, priceBottom,
      volumeTop, volumeHeight, base, slot, x, y, grid, digits: Math.max(digits, 4) };
  }

  // Overlapping lookbacks often name the same zone. Keep their individual
  // evidence and never add the same observation to a combined touch count.
  function chartLevels(levels, more = false) {
    return ["support", "resistance"].flatMap(kind => {
      const order = kind === "support" ? -1 : 1;
      const zones = [];
      const candidates = levels.filter(l => l.kind === kind && !l.extra).sort((a,b) => order * (a.price - b.price));
      const sameZone = (a,b) => Math.max(a.price, b.price) <= (1.01 + Number.EPSILON) * Math.min(a.price, b.price);
      const matches = (zone,l) => zone.evidence.every(e => e.period !== l.period && sameZone(e,l));
      const priority = l => ({strong: 3, tested: 2, weak: 1})[l.strength] || 0;
      const merge = (zone,l) => {
        zone.evidence.push(l);
        // Keep the exact price, date and marker from the qualifying window.
        if (priority(l) > priority(zone)) Object.assign(zone,l);
      };
      for (const l of candidates) {
        const prev = zones.at(-1);
        if (prev && matches(prev,l)) merge(prev,l);
        else zones.push({ ...l, evidence: [l] });
      }
      const rest = levels.filter(l => l.kind === kind && l.extra);
      if (zones.length > 3) {
        const near = zones[0].price, far = zones.at(-1).price;
        const interior = zone => Math.min(Math.abs(zone.price-near), Math.abs(zone.price-far)) >= Math.abs(far-near)/4;
        const tier = zone => Math.min(...zone.evidence.map(l => l.rank));
        const count = zone => Math.max(...zone.evidence.map(l => l.touches || 0));
        const middle = zones.slice(1, -1).sort((a,b) =>
          Number(b.strength === "strong") - Number(a.strength === "strong") ||
          Number(interior(b)) - Number(interior(a)) || tier(a) - tier(b) || count(b) - count(a))[0];
        for (const zone of zones.splice(1, zones.length - 2, middle)) {
          if (zone !== middle) rest.push(...zone.evidence);
        }
      }
      if (more) {
        for (const l of rest.sort((a,b) => Number(b.strength === "strong") - Number(a.strength === "strong") || a.rank-b.rank)) {
          const match = zones.find(z => matches(z,l));
          if (match) merge(match,l);
          else if (zones.length < 5) zones.push({...l, evidence:[l]});
        }
      }
      return zones.sort((a,b) => order * (a.price - b.price));
    });
  }

  const levelPrice = (price, digits) => price.toLocaleString(locale(), {
    minimumFractionDigits: 2, maximumFractionDigits: digits,
  });

  function strengthLabel(l) {
    if (state.language === "he" && l.strength === "strong") return t("Strong level");
    if (state.language === "he" && l.strength === "weak") return t("Weak level");
    return t(({strong:"Strong", tested:"Tested", weak:"Weak"})[l.strength] || "Unproven");
  }

  function levelLegend(levels, digits, allUnproven) {
    if (!levels.length) return "";
    const groups = ["support", "resistance"].map(kind => {
      const side = levels.filter(l => l.kind === kind);
      if (!side.length) return "";
      const title = kind === "support" ? "Support" : "Resistance";
      const prices = side.map(l => `<span class="level-quote ${l.strength === "strong" ? "is-strong" : ""}">
        <bdi dir="ltr" class="${l.visible ? "" : "outside"}">${esc(levelPrice(l.price, digits))}</bdi>
        ${allUnproven ? "" : `<small>${esc(strengthLabel(l))}</small>`}</span>`).join("");
      return `<span class="level-${kind}"><strong>${kind === "support" ? "▲" : "▼"} ${esc(t(title))}</strong>${prices}</span>`;
    }).join("");
    const details = levels.flatMap(l => l.evidence.map(e => {
      const label = e.kind === "support" ? "Support" : "Resistance";
      const turn = e.date ? `<bdi dir="ltr">${esc(formatDate(e.date))}</bdi>` : "";
      const zone = e.zoneHigh > e.zoneLow ? datum("Price zone", `${levelPrice(e.zoneLow, digits)} – ${levelPrice(e.zoneHigh, digits)}`) : "";
      const count = e.touches ? datum("Touches", e.touches) : "";
      const reactions = Number.isInteger(e.tests) ? datum("Reactions / tests", `${e.reactions} / ${e.tests}`) : "";
      const last = e.lastReaction ? datum("Last qualifying turn", formatDate(e.lastReaction)) : "";
      return `<div><span class="level-${e.kind}">${esc(t(label))} · ${esc(t(e.label))}</span>
        <bdi dir="ltr">${esc(levelPrice(e.price, digits))}</bdi><strong>${esc(strengthLabel(e))}</strong>
        ${turn}${zone}${count}${reactions}${last}${l.visible ? "" : esc(t("Outside view"))}</div>`;
    })).join("");
    const note = allUnproven ? `<span class="level-status">${esc(t("Strength unproven for all shown levels"))}</span>` : "";
    return `<details class="stock-levels"><summary>${groups}${note}<span class="level-more">${esc(t("Level details"))}</span></summary>
      <p>${esc(t("A Strong level requires a reaction of at least 2% on two thirds or more of its tests, with at least three reactions including a recent one. Past reactions do not guarantee a hold."))}</p>
      <div class="level-evidence">${details}</div></details>`;
  }

  function render({ width, points, showCandles, hasVolume, maSeries, levels, currency, expandedHeight, technical, moreLevels = false }) {
    const maEntries = Object.entries(maSeries).filter(([, s]) => s.length);
    const overlays = technical?.overlays || [];
    const values = points.flatMap(p => showCandles && p.ohlc ? [p.low, p.high] : [showCandles ? p.close ?? p.price : p.price])
      .concat(maEntries.flatMap(([, s]) => s.map(p => p.value)), overlays.flatMap(line => line.series.map(p => p.value)));
    const main = chartLevels(levels);
    const expanded = chartLevels(levels, true);
    const selected = moreLevels ? expanded : main;
    const moreButton = expanded.length > main.length
      ? `<button type="button" class="secondary compact-button" data-more-levels aria-pressed="${!!moreLevels}">${esc(t(moreLevels ? "Fewer levels" : "More levels"))}</button>` : "";
    const allUnproven = selected.every(l => !l.strength || l.strength === "unproven");
    const lo = Math.min(...values), hi = Math.max(...values);
    const margin = (hi - lo) * .06;
    for (const l of selected) l.visible = l.price >= lo - margin && l.price <= hi + margin;
    const visible = selected.filter(l => l.visible);
    const tagWidth = width >= 640 && visible.length ? (width >= 850 && !allUnproven ? 154 : 84) : 0;
    const dims = layout(values.concat(visible.map(l => l.price)), width, hasVolume, points.length,
      expandedHeight, Boolean(technical?.drawMarkers), tagWidth, technical?.hasPanels);
    const { x, y, height, padLeft, padTop, plotWidth, priceBottom, volumeTop, volumeHeight, base, slot, digits } = dims;
    const bars = buckets(points, showCandles ? Math.ceil(8 / slot) : 1);
    const grouped = bars.some(b => b.count > 1);
    const barX = b => x((b.start + b.end) / 2);
    const right = padLeft + plotWidth;
    const first = points[0], last = points.at(-1);
    const tickCount = Math.min(points.length, Math.max(1, Math.floor(plotWidth / 100)), 8);
    const dates = Array.from({ length: tickCount }, (_, i) => {
      const index = tickCount === 1 ? Math.floor(points.length / 2) : Math.round(i * (points.length - 1) / (tickCount - 1));
      const px = tickCount === 1 ? (right + padLeft) / 2 : i === 0 ? padLeft : i === tickCount-1 ? right : x(index);
      const anchor = tickCount === 1 ? "middle" : !i ? "start" : i === tickCount-1 ? "end" : "middle";
      return `<path d="M${px} ${padTop}V${base}" stroke="#24303f" stroke-dasharray="2 5"/>
        <text x="${px}" y="${base+22}" text-anchor="${anchor}">${esc(formatDate(points[index].date))}</text>`;
    }).join("");
    const prices = showCandles
      ? bars.map(b => candle(b, barX(b), y, Math.min(24, slot * b.count * .68))).join("")
      : seriesPath(points.map((p, index) => ({ index, value: p.price, breakBefore: p.breakBefore })), x, y, ink.line, "", priceBottom)
        + `<circle cx="${x(points.length - 1)}" cy="${y(last.price)}" r="4" fill="${ink.line}" stroke="#0e1621" stroke-width="1.5"/>`;
    const maxVolume = Math.max(...bars.map(b => b.volume || 0));
    const volumes = !hasVolume ? "" : `<path d="M${padLeft} ${volumeTop}h${plotWidth}M${padLeft} ${base}h${plotWidth}" stroke="#324154"/>
      <text x="${padLeft-10}" y="${volumeTop+12}" text-anchor="end">${esc(t("Volume"))}</text>
      <text x="${padLeft-10}" y="${base}" text-anchor="end">0</text>` + bars.map((b, i) => {
        if (!(b.volume > 0)) return "";
        const h = volumeHeight * (b.volume / maxVolume);
        const w = Math.min(24, slot * b.count * .74);
        const prev = bars[i-1]?.close;
        const direction = !prev || !b.close || b.close === prev ? "flat" : b.close > prev ? "up" : "down";
        const color = ink[direction];
        return `<rect class="stock-volume ${direction}" x="${barX(b)-w/2}" y="${base-h}" width="${w}" height="${h}" fill="${color}" fill-opacity="${direction === "up" ? .36 : .8}" stroke="${color}" stroke-width="${Math.min(.8, w/4, h/2)}"/>`;
      }).join("");
    const legend = showCandles
      ? [["up", "Up candle"], ["down", "Down candle"], ["flat", "Flat"]]
      : [["line", "Adjusted close"]];
    if (showCandles && bars.some(b => !b.ohlc)) legend.push(["single", "Single price"]);
    if (hasVolume) legend.push(["volume-up", "Volume · higher close"], ["volume-down", "Volume · lower close"], ["volume-flat", "Volume · unchanged or no comparison"]);
    const key = legend.map(([style, name]) => `<span><i class="key-${style}"></i>${esc(t(name))}</span>`).join("");
    const curves = maEntries.map(([period, series]) => seriesPath(series, x, y, averageColors[period])).join("") +
      overlays.map(({ series, color, dash }) => seriesPath(series, x, y, color, dash)).join("");
    const maKey = maEntries.map(([period]) => {
      return `<span><svg class="ma-key" viewBox="0 0 32 6" aria-hidden="true"><path d="M0 3H32" stroke="${averageColors[period]}" stroke-width="2.5"/></svg>${esc(t(showCandles ? "Closing MA" : "Adjusted MA"))} ${esc(period)}</span>`;
    }).join("");
    // Keep the price geometry exact. Only move the gutter labels, with
    // short leaders where adjacent levels are closer than a label height.
    visible.sort((a,b) => b.price - a.price);
    const rows = visible.map(l => y(l.price));
    const rowGap = Math.min(23, dims.plotHeight / Math.max(1, rows.length - 1));
    for (let i = 1; i < rows.length; i++) rows[i] = Math.max(rows[i], rows[i-1] + rowGap);
    for (let i = rows.length-1; i >= 0; i--) rows[i] = Math.min(rows[i], i === rows.length-1 ? priceBottom : rows[i+1] - rowGap);
    const guides = visible.map((level, i) => {
      const {kind, price, index, strength} = level;
      const strong = strength === "strong";
      const support = kind === "support";
      const color = support ? ink.up : ink.down;
      const py = y(price);
      const bar = index >= 0 && bars.find(b => b.start <= index && index <= b.end);
      const observed = bar && (showCandles
        ? (bar.ohlc ? (support ? bar.low : bar.high) === price : (bar.close ?? bar.price) === price)
        : bar.price === price);
      const anchor = !observed ? "" : `<path transform="translate(${barX(bar)} ${py}) scale(1 ${support ? 1 : -1})" d="M0 0l-4.5 7h9Z" fill="${color}"/>`;
      const text = levelPrice(price, digits);
      const row = rows[i];
      const tag = !tagWidth || text.length > 8 ? "" : `<g class="stock-level-tag" aria-hidden="true">
        <path d="M${right} ${py}L${right+12} ${row}" stroke="${color}" opacity=".65"/>
        <rect x="${right+12}" y="${row-10}" width="${tagWidth-6}" height="20" rx="4" fill="${color}" fill-opacity="${strong ? .25 : .1}"/>
        <text x="${right+51}" y="${row+4}" text-anchor="middle" style="fill:${color}">${support ? "▲" : "▼"} ${esc(text)}</text>
        ${tagWidth > 100 ? `<text x="${right+123}" y="${row+4}" text-anchor="middle" style="fill:${strong ? color : "#c4d0dd"}">${esc(strengthLabel(level))}</text>` : ""}</g>`;
      return `<g class="stock-guide ${kind}" data-strength="${esc(strength || "unproven")}" data-price="${price}">
        <path d="M${padLeft} ${py}H${right}" stroke="${color}" opacity="${strong ? 1 : .75}" stroke-width="${strong ? 2.5 : strength === "tested" ? 1.65 : 1}" stroke-dasharray="${support ? "6 5" : "2 4"}"/>${anchor}${tag}</g>`;
    }).join("");
    const levelKey = levelLegend(selected, digits, allUnproven);
    const overlayKey = overlays.map(({ label, color, dash }) => `<span><svg class="ma-key" viewBox="0 0 32 6" aria-hidden="true"><path d="M0 3H32" stroke="${color}" stroke-width="2.5" stroke-dasharray="${dash || "none"}"/></svg>${esc(t(label))}</span>`).join("");
    const change = last.price - first.price;
    const priceText = value => `${currencySymbol(currency)}${fmt(Math.abs(value), digits)}`;
    const delta = `${change > 0 ? "+" : change < 0 ? "−" : ""}${priceText(change)} · ${change > 0 ? "+" : ""}${(100*change/first.price).toFixed(2)}%`;
    const caption = grouped ? `<span class="stock-grouped">${esc(t("Grouped candles · Zoom for individual dates"))}</span>` : "";
    const readout = bar => {
      const range = bar.count > 1 ? `${formatDate(bar.date)} – ${formatDate(bar.endDate)}` : formatDate(bar.date);
      const number = value => fmt(value, digits);
      const fields = bar.ohlc ? [["Opening", bar.open], ["High", bar.high], ["Low", bar.low], ["Close", bar.close]] : [];
      return `<bdi dir="ltr">${esc(range)}</bdi>
        ${grouped ? datum("Observations", bar.count) : ""}
        ${fields.map(([name, value]) => datum(name, number(value))).join("")}
        ${datum("Adjusted close", number(bar.price))}
        ${hasVolume ? datum(bar.count > 1 ? "Total volume" : "Volume", bar.volume == null ? t("N/A") : fmt(bar.volume, 0)) : ""}`;
    };
    const formation = technical?.drawFormation?.(dims, bars);
    if (formation) technical.formationNote = formation.note;
    const html = `<div class="stock-summary">
        <span>${esc(t("Adjusted close"))} <strong dir="ltr">${esc(priceText(last.price))}</strong></span>
        <span class="${change > 0 ? "positive" : change < 0 ? "negative" : ""}">${datum("Adjusted change in view", delta)}</span>${caption}${moreButton}
      </div>
      <div class="stock-inspector" role="status" aria-atomic="true">${readout(bars.at(-1))}</div>
      <svg viewBox="0 0 ${width} ${height}" style="height:${height}px" direction="ltr" role="group" tabindex="0" aria-describedby="securityChartZoomHelp" aria-label="${esc(t("Interactive security price history. Drag horizontally to zoom."))}">
        <defs><linearGradient id="stockArea" x1="0" y1="0" x2="0" y2="1"><stop stop-color="${ink.line}" stop-opacity=".22"/><stop offset="1" stop-color="${ink.line}" stop-opacity=".01"/></linearGradient></defs>
        ${dims.grid}${dates}${volumes}
        <path d="M${padLeft} ${priceBottom+8}h${plotWidth}" stroke="#324154"/>
        ${prices}${curves}${guides}${formation?.html || ""}
        <g data-security-hover-marker hidden>
          <path data-security-hover-line stroke="#acc4df" stroke-width="1" stroke-dasharray="4 4"/>
          <circle data-security-hover-point r="4" fill="#101926" stroke="#fff" stroke-width="2"/>
        </g>
        <rect data-security-zoom-selection x="${padLeft}" y="${padTop}" width="0" height="${base-padTop}" rx="3" fill="rgba(33,167,255,0.18)" stroke="#58a6ff" pointer-events="none" hidden/>
        <rect data-security-chart-hitbox x="${padLeft}" y="${padTop}" width="${plotWidth}" height="${base-padTop}" fill="transparent"/>
        ${technical?.drawMarkers?.(dims) || ""}
      </svg>`;
    return { dims, html, legend: key + maKey + overlayKey, levelKey, bars, barX, showCandles, readout, dailyInspection: !!technical };
  }
  function installDialog() {
    const dialog = $("expandedChart");
    const panel = $("securityChartPanel");
    const opener = $("expandSecurityChart");
    const toggle = $("toggleChartControls");
    const parent = $("securityDetailModal");
    const placeholder = document.createElement("div");
    const controls = $("securityChartControls");
    const heading = controls.parentElement;
    const setControls = visible => {
      heading.hidden = !visible;
      toggle.setAttribute("aria-expanded", String(visible));
    };
    // Fit the actual SVG drawing to the space between the menus and the legend.
    // Measure the surrounding boxes, never scale the price and date labels.
    const fit = () => {
      if (!dialog.open) return;
      const chart = $("securityDetailChart");
      const svg = chart.querySelector("svg");
      if (!svg) return;
      const panels = $("technicalIndicators");
      const reserve = panels?.offsetHeight || 0;
      const minimum = reserve || chart.querySelector(".stock-levels") ? (chart.clientWidth < 760 ? 250 : 328) : Math.ceil(dialog.clientHeight / 2);
      const room = Math.max(minimum, Math.round(dialog.getBoundingClientRect().top + dialog.clientHeight
        - svg.getBoundingClientRect().top - dialog.scrollTop
        - chart.querySelector(".security-chart-footer").offsetHeight - reserve - 12));
      if (chart.expandedHeight !== room) {
        chart.expandedHeight = room;
        renderSecurityChart();
      }
    };
    let pendingFit;
    const observer = new ResizeObserver(() => {
      cancelAnimationFrame(pendingFit);
      pendingFit = requestAnimationFrame(fit);
    });
    const close = () => {
      if (!placeholder.isConnected) return;
      observer.disconnect();
      cancelAnimationFrame(pendingFit);
      if (dialog.open) dialog.close();
      const picker = dialog.querySelector("#nativeDatePicker");
      if (picker) document.body.appendChild(picker);
      placeholder.replaceWith(panel);
      setControls(true);
      delete $("securityDetailChart").expandedHeight;
      if (!parent.hidden) {
        renderSecurityChart();
        opener.focus({ preventScroll: true });
      }
    };
    opener.addEventListener("click", () => {
      if (dialog.open) return;
      placeholder.style.height = panel.offsetHeight + "px";
      placeholder.style.marginTop = getComputedStyle(panel).marginTop;
      panel.replaceWith(placeholder);
      dialog.append(panel);
      $("expandedChartSymbol").textContent = state.securityDetail?.symbol || "";
      $("expandedChartTitle").textContent = $("securityChartTitle").textContent;
      setControls(!matchMedia("(max-width: 760px), (max-height: 560px)").matches);
      dialog.showModal();
      dialog.scrollTop = 0;
      renderSecurityChart();
      fit();
      for (const el of [dialog, panel, heading, $("securityDetailChart")]) observer.observe(el);
    });
    toggle.addEventListener("click", () => {
      setControls(heading.hidden);
      dialog.scrollTop = 0;
      fit();
    });
    $("closeExpandedChart").addEventListener("click", close);
    dialog.addEventListener("cancel", event => { event.preventDefault(); close(); });
    dialog.addEventListener("close", () => { if (!dialog.open) close(); });
    dialog.addEventListener("keydown", event => {
      // Let the native dialog own its keyboard loop instead of the parent modal.
      if (event.key === "Tab" || event.key === "Escape") event.stopPropagation();
    });
    new MutationObserver(() => { if (parent.hidden) close(); })
      .observe(parent, { attributes: true, attributeFilter: ["hidden"] });
  }

  return { render, buckets, installDialog, averageColors };
})();
