// Index one full provider report, independently of zoom, chart prices and saved alerts.
window.ChartMarkerHistory = (rows, markers) => {
  "use strict";
  const index = new Map(rows.map((row, i) => [row.date, i]));
  const groups = new Map();
  const groupKey = event => event.rule + "|" + event.direction;
  const validClose = row => Number.isFinite(row?.close) && row.close > 0;

  // Use the actual confirmation date, never the earlier candle/pivot anchor.
  // Independent shapes can confirm together. Pick the latest anchor before
  // inspecting outcomes so each rule and direction counts once per session.
  for (const event of markers) {
    const day = event.status === "observed" ? event.date : event.confirmed_on;
    if (!day || day !== event.date) continue;
    const key = groupKey(event);
    if (!groups.has(key)) groups.set(key, new Map());
    const days = groups.get(key);
    const prior = days.get(day);
    if (!prior || event.anchor > prior.anchor) days.set(day, event);
  }

  function evaluate(event, cutoff) {
    const i = index.get(event.date), start = rows[i];
    if (!validClose(start) || start.segment == null) return { outcome: "unavailable" };
    for (let step = 1; step <= 5; step++) {
      const bar = rows[i + step];
      if (!bar || bar.date > cutoff) return { outcome: "pending" };
      if (bar.segment !== start.segment || !validClose(bar)) return { outcome: "unavailable" };
      const invalidated = event.status === "failed" && event.status_date === bar.date;
      if (!invalidated && step < 5) continue;
      const move = Math.sign(bar.close - start.close);
      const outcome = invalidated ? "failed" : !move ? "flat"
        : event.direction === "neutral" ? (move > 0 ? "up" : "down")
        : (event.direction === "up") === (move > 0) ? "success" : "failed";
      return { outcome, invalidated, end: bar.date, change: 100 * (bar.close - start.close) / start.close };
    }
  }

  // Both the SVG rail and the picker can request the same comparison on redraw.
  // Never expose an eventual failure or a subsequent data break before it happened.
  const cache = new Map();
  return event => {
    if (!["up", "down", "neutral"].includes(event.direction)) return null;
    const group = groupKey(event), key = group + "|" + event.date;
    if (cache.has(key)) return cache.get(key);
    const counts = { success: 0, failed: 0, up: 0, down: 0, flat: 0, pending: 0, unavailable: 0 };
    let previous = null, total = 0;
    for (const [date, earlier] of groups.get(group) || []) {
      if (date >= event.date) continue;
      const result = evaluate(earlier, event.date);
      counts[result.outcome]++;
      total++;
      if (!previous || previous.date < date) previous = { date, ...result };
    }
    const history = { previous, counts, total };
    cache.set(key, history);
    return history;
  };
};
