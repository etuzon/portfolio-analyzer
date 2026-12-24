// Shared SVG renderer for dated account, fund and benchmark series.
// Callers supply values in the selected units and explicit nulls for gaps.
const PortfolioCharts = (() => {
  const dashes = ["", "9 5", "2 5", "12 4 2 4", "5 4", "2 4 2 4 9 4", "16 6"];
  const dash = index => dashes[index % dashes.length];

  function swatch(color, index) {
    return `<svg class="plot-key" aria-hidden="true" viewBox="0 0 36 8"><line x1="1" y1="4" x2="35" y2="4" stroke-width="2.8" stroke-linecap="round" style="stroke:${esc(color)};stroke-dasharray:${dash(index) || "none"}"/></svg>`;
  }

  function valueText(model, line, index) {
    const value = line.values[index];
    if (!Number.isFinite(value)) return t("Not available");
    if (model.kind === "index") return benchmarkNumber(value);
    if (model.kind === "percent") return pct(value);
    const local = line.local?.[index];
    return money(value, model.currency, 2) + (local ? ` (${local})` : "");
  }

  function geometry(model, width) {
    const { dates, low, high, currency, kind } = model;
    const height = model.noValues ? 72 : width < 480 ? 218 : 270;
    const bottom = height - 44, top = 22;
    const ticks = Array.from({length: 5}, (_, i) => low + (high - low) * i / 4);
    const labels = ticks.map(value => kind === "index" ? benchmarkNumber(value, 2)
      : kind === "percent" ? pct(value) : compactMoney(value, currency));
    if (new Set(labels).size < labels.length) {
      ticks.forEach((value, i) => {
        labels[i] = currency ? money(value, currency, 2) : fmt(value, 6) + (kind === "percent" ? "%" : "");
      });
    }
    // Currency formatters can insert several zero-width directional marks.
    const left = model.noValues ? 20 : Math.max(width < 480 ? 54 : 100, ...labels.map(label =>
      14 + label.replace(/[\u061c\u200e\u200f\u2066-\u2069]/g, "").length * 7.5));
    const right = width - (width < 480 ? (model.flows ? 20 : 10) : 40);
    const first = Date.parse(dates[0]), last = Date.parse(dates.at(-1));
    const xs = dates.map(date => last === first ? (left + right) / 2
      : left + (Date.parse(date) - first) / (last - first) * (right - left));
    const y = value => bottom - (value - low) / (high - low) * (bottom - top);
    return { width, height, top, left, bottom, right, xs, y, ticks, labels };
  }

  function drawing(model, frame) {
    const { width, height, top, left, bottom, right, xs, y, ticks, labels } = frame;
    const { dates, series } = model;
    const grid = ticks.map((tick, i) => `
      <line class="plot-grid" x1="${left}" y1="${y(tick)}" x2="${right}" y2="${y(tick)}"/>
      <text x="${left-10}" y="${y(tick)+4}" text-anchor="end">${esc(labels[i])}</text>`).join("");
    const zero = model.low < 0 && model.high > 0
      ? `<line class="plot-zero" x1="${left}" y1="${y(0)}" x2="${right}" y2="${y(0)}"/>` : "";
    const selected = [0];
    // Keep labels at actual observations, omitting crowded intermediate dates.
    const step = (right-left) / Math.max(1, Math.floor((right-left)/114));
    for (let i = 1; i < dates.length-1; i++) {
      if (xs[i] - xs[selected.at(-1)] >= step-1 && right - xs[i] >= 114) selected.push(i);
    }
    if (dates.length > 1 && width > 178) selected.push(dates.length-1);
    const axis = selected.map(i => {
      const anchor = dates.length === 1 ? "middle" : i === 0 ? "start" : i === dates.length-1 ? "end" : "middle";
      const x = i === 0 && dates.length > 1 ? Math.min(xs[i], right-155) : xs[i];
      return `<text x="${x}" y="${height-13}" text-anchor="${anchor}">${esc(formatDate(dates[i]))}</text>`;
    }).join("");
    const paths = series.map((line, index) => {
      const path = historyLinePath(line.values.map(value => ({value})), (_, i) => xs[i], y);
      if (!path) return "";
      const color = esc(line.color);
      const markers = line.values.map((value, i, values) => {
        if (!Number.isFinite(value)) return "";
        const isolated = !Number.isFinite(values[i-1]) && !Number.isFinite(values[i+1]);
        if (!isolated && (line.context || dates.length > (right-left)/18)) return "";
        const title = esc(`${line.label} · ${formatDate(dates[i])} · ${valueText(model,line,i)}`);
        const point = `<circle cx="${xs[i]}" cy="${y(value)}" r="3.5" fill="${color}"><title>${title}</title></circle>`;
        return line.context ? point : `<g tabindex="-1" role="img" aria-label="${title}">${point}</g>`;
      }).join("");
      return `<g class="${line.context ? "plot-secondary" : "plot-primary"}"><path d="${path}" fill="none" stroke="${color}" stroke-dasharray="${dash(index)}"/>${markers}</g>`;
    });
    return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(model.label)}">
      ${model.noValues ? "" : grid + zero}${axis}${paths.reverse().join("")}
      <g class="plot-cursor" visibility="hidden" aria-hidden="true">
        <line y1="${top}" y2="${bottom}"/>${series.map(line => `<circle r="4.5" fill="${esc(line.color)}"/>`).join("")}
      </g></svg>`;
  }

  function withMovements(model) {
    if (!model.movements?.length) return model;
    // Movement dates may predate computed history. Never assign them a made-up valuation.
    const {movements, ...chart} = model;
    const byDate = new Map();
    for (const row of movements) {
      if (!byDate.has(row.date)) byDate.set(row.date, []);
      byDate.get(row.date).push(row);
    }
    const dates = [...new Set([...model.dates, ...byDate.keys()])].sort();
    const indices = new Map(model.dates.map((date, i) => [date, i]));
    const align = values => dates.map(date => values[indices.get(date)] ?? null);
    const series = model.series.map(line => ({ ...line, values: align(line.values), local: line.local && align(line.local) }));
    const flows = {};
    dates.forEach((date, i) => { if (byDate.has(date)) flows[i] = byDate.get(date); });
    return { ...chart, series, dates, flows, noValues: !series.some(line => line.values.some(Number.isFinite)) };
  }

  function movementText(row) {
    const type = t(row.action === "transfer_in" ? "Transfer received" : CASH_ACTIVITY[row.action]?.label || "Cash activity");
    const positive = row.amount > 0;
    const direction = t(positive ? "Inflow" : "Outflow");
    const precision = Math.abs(row.amount) < 1e-6
      ? {notation: "scientific", maximumSignificantDigits: 6}
      : {minimumFractionDigits: 2, maximumFractionDigits: 6};
    const amount = row.amount.toLocaleString(locale(), {...precision, signDisplay: "always"});
    return {type, direction, amount: amount + " " + row.currency, positive};
  }

  function movementControls(model) {
    if (!model.flows) return "";
    const options = Object.entries(model.flows).map(([i, rows]) =>
      `<option dir="ltr" value="${i}">${esc(formatDate(model.dates[i]))} (${rows.length})</option>`).join("");
    return `<div class="plot-flow-track" dir="ltr"></div>
      <div class="plot-flow-controls">
        <label>${esc(t("Cash movements"))}<select id="${esc(model.id)}CashDate" class="plot-flow-picker">
          <option value="">${esc(t("Select date"))}</option>${options}</select></label>
        <span class="plot-flow-key"><span class="plot-flow-in">▲ ${esc(t("Inflow"))}</span>
          <span class="plot-flow-out">▼ ${esc(t("Outflow"))}</span></span>
      </div><div class="plot-flow-details" role="status" aria-live="polite" aria-atomic="true"></div>`;
  }

  function movementMarkers(model, frame) {
    const indices = Object.keys(model.flows).map(Number);
    return indices.map((i, n) => {
      const rows = model.flows[i], x = frame.xs[i];
      const space = Math.min(x - (frame.xs[indices[n-1]] ?? -Infinity),
        (frame.xs[indices[n+1]] ?? Infinity) - x, (frame.width-x)*2);
      const incoming = rows.some(row => row.amount > 0), outgoing = rows.some(row => row.amount < 0);
      const label = [formatDate(model.dates[i]), incoming && t("Inflow"), outgoing && t("Outflow")].filter(Boolean).join(" · ");
      return `<button type="button" tabindex="-1" class="plot-flow-marker${space < 15 ? " dense" : ""}"
        data-flow-index="${i}" style="left:${x}px;width:${Math.max(2, Math.min(38, space))}px"
        aria-label="${esc(label)}" title="${esc(label)}">
        ${incoming ? '<span class="plot-flow-in">▲</span>' : ""}
        ${outgoing ? '<span class="plot-flow-out">▼</span>' : ""}</button>`;
    }).join("");
  }

  function plot(model) {
    model = withMovements(model);
    const last = model.dates.length - 1;
    const readout = model.series.map((line, i) => `<div class="${model.report ? "report-trend-account" : "plot-series"}" title="${esc(line.label)}">${swatch(line.color, i)}<bdi>${esc(line.label)}</bdi><bdi class="plot-amount">${esc(valueText(model, line, last))}</bdi></div>`).join("");
    return `<portfolio-plot data-plot="${esc(JSON.stringify(model))}" data-i18n-skip>
      ${model.noValues ? `<p class="section-note">${esc(t("No comparable history values are available in this currency view."))}</p>` : ""}
      <div id="${esc(model.id)}" class="plot-surface${model.noValues ? " plot-dates-only" : ""}" role="slider" tabindex="0" aria-label="${esc(model.label)}" aria-valuemin="0" aria-valuemax="${last}" aria-valuenow="${last}">
        ${drawing(model, geometry(model, 920))}
      </div>
      ${movementControls(model)}
      <div class="plot-readout"><time dir="ltr">${esc(formatDate(model.dates[last]))}</time><div>${readout}</div></div>
    </portfolio-plot>`;
  }

  if (globalThis.customElements) {
    customElements.define("portfolio-plot", class extends HTMLElement {
      connectedCallback() {
        this.model = JSON.parse(this.dataset.plot);
        this.surface = this.querySelector(".plot-surface");
        this.amounts = this.querySelectorAll(".plot-amount");
        this.index = this.model.dates.length - 1;
        this.frame = geometry(this.model, 920);
        this.picker = this.querySelector(".plot-flow-picker");
        this.pinned = null;
        if (this.picker) {
          this.track = this.querySelector(".plot-flow-track");
          this.details = this.querySelector(".plot-flow-details");
          this.track.innerHTML = movementMarkers(this.model, this.frame);
          this.track.onclick = event => {
            const button = event.target.closest("[data-flow-index]");
            if (!button) return;
            this.picker.focus({preventScroll:true});
            this.chooseMovement(Number(button.dataset.flowIndex));
          };
          this.picker.onchange = () => this.picker.value === "" ? this.reset() : this.chooseMovement(Number(this.picker.value));
          this.picker.onkeydown = event => {
            if (event.key === "Escape" && this.active) {
              event.stopPropagation();
              this.reset();
            }
          };
        }
        this.observer = new ResizeObserver(([entry]) => {
          const width = Math.floor(entry.contentRect.width);
          cancelAnimationFrame(this.resizeFrame);
          if (!width || width === this.frame.width) return;
          // Defer DOM writes until after the dashboard masonry observer has run.
          this.resizeFrame = requestAnimationFrame(() => {
            this.frame = geometry(this.model, width);
            this.surface.innerHTML = drawing(this.model, this.frame);
            if (this.picker) this.track.innerHTML = movementMarkers(this.model, this.frame);
            this.inspect(this.index, this.active);
          });
        });
        this.observer.observe(this.surface);
        this.surface.onkeydown = event => {
          if (event.altKey || event.metaKey || event.ctrlKey) return;
          const next = { ArrowLeft:this.index-1, ArrowRight:this.index+1, Home:0, End:this.model.dates.length-1 };
          if (event.key === "Escape" && this.active) this.reset();
          else if (Object.hasOwn(next, event.key)) this.inspect(next[event.key], true);
          else return;
          event.preventDefault();
          event.stopPropagation();
        };
        this.surface.onpointerdown = event => {
          this.pinned = null;
          this.surface.focus({preventScroll:true});
          this.point(event);
        };
        this.surface.onpointermove = event => { if (this.pinned === null) this.point(event); };
        this.surface.onpointerleave = event => {
          if (this.pinned === null && event.pointerType !== "touch" && !this.surface.matches(":focus-visible")) this.reset();
        };
        this.surface.onfocus = () => { this.pinned = null; this.inspect(this.index, true); };
        this.surface.onblur = event => { if (!this.track?.contains(event.relatedTarget)) this.reset(); };
        this.reset();
      }

      disconnectedCallback() {
        cancelAnimationFrame(this.resizeFrame);
        this.observer?.disconnect();
      }

      chooseMovement(index) {
        this.pinned = index;
        this.inspect(index, true);
      }

      reset() {
        this.pinned = null;
        this.inspect(this.model.dates.length - 1, false);
      }

      showMovements(index, date, summary) {
        const rows = this.active && this.model.flows[index];
        this.picker.value = rows ? String(index) : "";
        this.track.querySelector('[aria-pressed="true"]')?.setAttribute("aria-pressed", "false");
        if (rows) this.track.querySelector(`[data-flow-index="${index}"]`).setAttribute("aria-pressed", "true");
        this.details.innerHTML = (rows || []).map(row => {
          const {type, direction, amount, positive} = movementText(row);
          summary.push(`${type} · ${direction} · ${amount}`);
          return `<div class="plot-flow-row"><bdi dir="ltr">${esc(date)}</bdi><span>${esc(type)}</span>
            <strong class="plot-flow-${positive ? "in" : "out"}">${esc(direction)} <bdi dir="ltr">${esc(amount)}</bdi></strong></div>`;
        }).join("");
      }

      point(event) {
        const { xs } = this.frame;
        const x = event.clientX - this.surface.getBoundingClientRect().left;
        let low = 0, high = xs.length-1;
        while (low < high) {
          const mid = Math.floor((low+high)/2);
          if (x > (xs[mid]+xs[mid+1])/2) low = mid+1;
          else high = mid;
        }
        if (low !== this.index || !this.active) this.inspect(low, true);
      }

      inspect(index, active) {
        const { dates, series } = this.model;
        const i = this.index = Math.max(0, Math.min(index, dates.length-1));
        const cursor = this.surface.querySelector(".plot-cursor");
        this.active = active;
        cursor.setAttribute("visibility", active ? "visible" : "hidden");
        cursor.setAttribute("transform", `translate(${this.frame.xs[i]} 0)`);
        const date = formatDate(dates[i]);
        this.querySelector("time").textContent = date;
        const summary = [date];
        const markers = cursor.querySelectorAll("circle");
        series.forEach((line, n) => {
          const amount = valueText(this.model, line, i);
          this.amounts[n].textContent = amount;
          summary.push(`${line.label} ${amount}`);
          const value = line.values[i];
          markers[n].style.display = Number.isFinite(value) ? "" : "none";
          if (Number.isFinite(value)) markers[n].setAttribute("cy", this.frame.y(value));
        });
        if (this.picker) this.showMovements(i, date, summary);
        this.surface.setAttribute("aria-valuenow", String(i));
        this.surface.setAttribute("aria-valuetext", summary.join(" · "));
      }
    });
  }
  return { plot };
})();
