// A selected pattern is dated on the verified feed. Never move its prices to
// a different session, an adjusted line, or a composite candlestick.
window.ChartFormations = (() => {
  const firstDate = event => event.shape.candles?.[0] || event.shape.path[0][0];

  function draw(event, points, series, showCandles, dims, bars) {
    const { x, y, slot, padTop, plotHeight, padLeft, plotWidth } = dims;
    const { path = [], guides, candles } = event.shape;
    const indices = new Map(points.map((point, index) => [point.date, index]));
    const first = indices.get(firstDate(event)), end = indices.get(event.date);
    const ink = "#ffd479";
    const title = esc(window.technicalRuleLabel(event.rule));
    const group = content => `<g data-formation="${esc(event.rule)}" pointer-events="none" aria-hidden="true">
      <title>${title}</title>${content}</g>`;
    const span = (message) => {
      const left = x(first ?? 0) - slot / 2;
      return { note: message, html: group(`<rect data-pattern-span x="${left}" y="${padTop}"
        width="${x(end) + slot/2 - left}" height="${plotHeight}" fill="${ink}" fill-opacity=".11"
        stroke="${ink}" stroke-dasharray="4 4"/>`) };
    };
    if (first == null) return span("Show the full pattern date range to see its outline.");
    if (!showCandles) return span("Switch to Candles to see the pattern outline.");
    const start = firstDate(event);
    const dates = [...series.keys()].filter(day => start <= day && day <= event.date);
    if (dates.length !== end - first + 1 || dates.some(day => {
      const point = points[indices.get(day)], bar = series.get(day);
      return !point?.ohlc || !bar || (indices.get(day) > first && point.breakBefore) || ["open","high","low","close"].some(k =>
        Math.abs(point[k] - bar[k]) > 1e-6 * Math.abs(bar[k]));
    })) return span("Chart and provider candles differ. Only the dates are highlighted.");
    if (bars.some(b => b.count > 1 && b.start <= end && b.end >= first))
      return span("Zoom in to see individual pattern candles.");
    if (candles) {
      const subset = candles.map(day => indices.get(day));
      const high = Math.max(...subset.map(i => points[i].high));
      const low = Math.min(...subset.map(i => points[i].low));
      const margin = Math.min(12, slot * .34) + 4;
      const left = Math.max(padLeft, x(first) - margin);
      const right = Math.min(padLeft + plotWidth, x(subset.at(-1)) + margin);
      return { html: group(`<rect data-pattern-outline x="${left}" y="${y(high)-5}" width="${right-left}"
        height="${y(low)-y(high)+10}" rx="5" fill="${ink}" fill-opacity=".09" stroke="${ink}" stroke-width="2"/>`) };
    }
    const pixel = ([day, value]) => [x(indices.get(day)), y(value)];
    const line = anchors => anchors.map(p => pixel(p).join(",")).join(" ");
    const names = ["Left shoulder", "Head", "Right shoulder"];
    let labels = "";
    if (event.rule.endsWith("head_shoulders")) {
      const peaks = [path[0], path[2], path[4]].map(pixel);
      const above = event.rule === "head_shoulders";
      // At a price extreme there may be no space directly above the high
      // or below the low. Offset that label into the adjacent empty space.
      const positions = peaks.map(([cx, cy]) => {
        const py = above ? cy - 12 : cy + 20;
        return py >= padTop + 11 && py <= padTop + plotHeight - 2 ? [cx, py]
          : [cx + 58, above ? cy + 12 : cy - 5];
      });
      if (positions.every(([cx], i) => cx >= padLeft + 60 && cx <= padLeft + plotWidth - 60 &&
        (!i || cx - positions[i-1][0] >= 112))) {
        labels = positions.map(([cx,cy], i) => `<text x="${cx}" y="${cy}" text-anchor="middle"
          style="fill:${ink};font-weight:600;paint-order:stroke;stroke:#101926;stroke-width:3">${esc(t(names[i]))}</text>`).join("");
      }
    }
    const drawing = `<polyline points="${line(path)}" fill="none" stroke="${ink}" stroke-width="2.4" stroke-linejoin="round"/>
      ${guides.map(guide => `<polyline data-pattern-guide points="${line(guide)}" fill="none" stroke="#bba2ff" stroke-width="2.4" stroke-dasharray="7 4"/>`).join("")}
      ${path.map(p => { const [cx, cy] = pixel(p); return `<circle cx="${cx}" cy="${cy}" r="4" stroke="${ink}" stroke-width="2" fill="#101926"/>`; }).join("")}`;
    return { html: group(`<defs><clipPath id="formationClip"><rect x="${padLeft}" y="${padTop-5}" width="${plotWidth}" height="${plotHeight+10}"/></clipPath></defs>
      <g data-pattern-outline clip-path="url(#formationClip)">${drawing}${labels}</g>`) };
  }
  return { draw, firstDate };
})();
