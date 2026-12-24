// Security detail and alert charts. Group only the drawing, never the history or zoom state.
window.SecurityPlot = (() => {
  const ink = { up: "#4ddebb", down: "#ff7c89", flat: "#c6d2e1", line: "#5cbaff" };
  const averages = {
    7: ["#ffbe5b", "2 3"], 10: ["#c4a2ff", "9 4"],
    15: ["#ff98cf", "9 3 2 3"], 30: ["#e5edf9", "5 4"],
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
      <path d="${path + d}" stroke="${color}" stroke-width="${dash ? 1.7 : 2.2}" stroke-dasharray="${dash || "none"}" stroke-linejoin="round" fill="none"/>${dots}`;
  }

  function layout(values, width, hasVolume, count, expandedHeight) {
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
    const padRight = 16, padTop = 18, padBottom = 34;
    const volumeHeight = hasVolume ? (width < 560 ? 52 : 66) : 0;
    const plotHeight = expandedHeight
      ? Math.max(width < 760 ? 300 : 370, expandedHeight - padTop - padBottom - (hasVolume ? volumeHeight + 22 : 0))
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

  function render({ width, points, showCandles, hasVolume, maSeries, levels, currency, expandedHeight }) {
    const maEntries = Object.entries(maSeries).filter(([, s]) => s.length);
    const values = points.flatMap(p => showCandles && p.ohlc ? [p.low, p.high] : [showCandles ? p.close ?? p.price : p.price])
      .concat(maEntries.flatMap(([, s]) => s.map(p => p.value)), levels.map(p => p.price));
    const dims = layout(values, width, hasVolume, points.length, expandedHeight);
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
    const curves = maEntries.map(([period, series]) =>
      seriesPath(series, x, y, ...averages[period])).join("");
    const maKey = maEntries.map(([period]) => {
      const [color, dash] = averages[period];
      return `<span><svg class="ma-key" viewBox="0 0 32 6" aria-hidden="true"><path d="M0 3H32" stroke="${color}" stroke-width="2.5" stroke-dasharray="${dash}"/></svg>${esc(t("Adjusted MA"))} ${esc(period)}</span>`;
    }).join("");
    const guides = levels.map(({kind, price, index}) => {
      const support = kind === "support";
      const color = support ? ink.up : ink.down;
      const py = y(price);
      const bar = index >= 0 && bars.find(b => b.start <= index && index <= b.end);
      const observed = bar && (showCandles
        ? (bar.ohlc ? bar.low === price || bar.high === price : (bar.close ?? bar.price) === price)
        : bar.price === price);
      const anchor = !observed ? "" : `<path transform="translate(${barX(bar)} ${py}) scale(1 ${support ? 1 : -1})" d="M0 0l-5 8h10Z" fill="${color}"/>`;
      return `<path d="M${padLeft} ${py}H${right}" stroke="${color}" opacity=".82" stroke-dasharray="${support ? "6 5" : "2 4"}"/>${anchor}`;
    }).join("");
    const levelKey = levels.map(l => {
      const detail = l.date && l.touches ? ` · ${esc(formatDate(l.date))} · ${esc(t("Touches"))} ${esc(l.touches)}` : "";
      return `<span class="level-${l.kind}">${l.kind === "support" ? "▲" : "▼"} ${esc(t(l.label))} ${datum(l.kind === "support" ? "Support" : "Resistance", fmt(l.price, digits))}${detail}</span>`;
    }).join("");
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
    const html = `<div class="stock-summary">
        <span>${esc(t("Adjusted close"))} <strong dir="ltr">${esc(priceText(last.price))}</strong></span>
        <span class="${change > 0 ? "positive" : change < 0 ? "negative" : ""}">${datum("Adjusted change in view", delta)}</span>${caption}
      </div>
      <div class="stock-inspector" role="status" aria-atomic="true">${readout(bars.at(-1))}</div>
      <svg viewBox="0 0 ${width} ${height}" style="height:${height}px" direction="ltr" role="group" tabindex="0" aria-describedby="securityChartZoomHelp" aria-label="${esc(t("Interactive security price history. Drag horizontally to zoom."))}">
        <defs><linearGradient id="stockArea" x1="0" y1="0" x2="0" y2="1"><stop stop-color="${ink.line}" stop-opacity=".22"/><stop offset="1" stop-color="${ink.line}" stop-opacity=".01"/></linearGradient></defs>
        ${dims.grid}${dates}${volumes}
        <path d="M${padLeft} ${priceBottom+8}h${plotWidth}" stroke="#324154"/>
        ${prices}${curves}${guides}
        <g data-security-hover-marker hidden>
          <path data-security-hover-line stroke="#acc4df" stroke-width="1" stroke-dasharray="4 4"/>
          <circle data-security-hover-point r="4" fill="#101926" stroke="#fff" stroke-width="2"/>
        </g>
        <rect data-security-zoom-selection x="${padLeft}" y="${padTop}" width="0" height="${base-padTop}" rx="3" fill="rgba(33,167,255,0.18)" stroke="#58a6ff" pointer-events="none" hidden/>
        <rect data-security-chart-hitbox x="${padLeft}" y="${padTop}" width="${plotWidth}" height="${base-padTop}" fill="transparent"/>
      </svg>`;
    return { dims, html, legend: key + maKey + levelKey, bars, barX, showCandles, readout };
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
      const room = Math.max(Math.ceil(dialog.clientHeight / 2), Math.round(dialog.getBoundingClientRect().top + dialog.clientHeight
        - svg.getBoundingClientRect().top - dialog.scrollTop
        - chart.querySelector(".security-chart-footer").offsetHeight - 12));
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

  return { render, buckets, installDialog };
})();
