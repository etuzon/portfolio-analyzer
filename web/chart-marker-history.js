// Retrospective display only. Use one provider report, independent of zoom and saved alerts.
window.ChartMarkerHistory = (rows, markers, asOf) => {
  "use strict";
  const index = new Map(rows.map((row, i) => [row.date, i]));
  if (!asOf || !index.has(asOf)) return () => null;

  const groups = new Map();
  const groupKey = event => event.rule + "|" + event.direction;
  const eligible = event => event.status === "observed" || event.confirmed_on === event.date;
  const validClose = row => Number.isFinite(row?.close) && row.close > 0;
  const emptyCounts = () => ({ success: 0, failed: 0, up: 0, down: 0, flat: 0, pending: 0, unavailable: 0 });

  function evaluate(event) {
    const date = event.date, i = index.get(date), start = rows[i];
    if (!validClose(start) || start.segment == null) return { date, outcome: "unavailable" };
    for (let step = 1; step <= 5; step++) {
      const bar = rows[i + step];
      if (!bar || bar.date > asOf) return { date, outcome: "pending" };
      if (bar.segment !== start.segment || !validClose(bar)) return { date, outcome: "unavailable" };
      const invalidated = event.status === "failed" && event.status_date === bar.date;
      if (!invalidated && step < 5) continue;
      const move = Math.sign(bar.close - start.close);
      const outcome = invalidated ? "failed" : !move ? "flat"
        : event.direction === "neutral" ? (move > 0 ? "up" : "down")
        : (event.direction === "up") === (move > 0) ? "success" : "failed";
      return { date, outcome, invalidated, end: bar.date, change: 100 * (bar.close - start.close) / start.close };
    }
  }

  // Choose one anchor per confirmation day before inspecting any outcomes.
  for (const event of markers) {
    if (!event.date || event.date > asOf || !eligible(event)) continue;
    const key = groupKey(event);
    if (!groups.has(key)) groups.set(key, { days: new Map(), counts: emptyCounts() });
    const { days } = groups.get(key);
    const prior = days.get(event.date);
    if (!prior || event.anchor > prior.anchor) days.set(event.date, event);
  }
  for (const group of groups.values()) {
    group.matches = [...group.days.keys()].sort().map(day => {
      const match = evaluate(group.days.get(day));
      group.counts[match.outcome]++;
      return match;
    });
  }

  return event => {
    if (!["up", "down", "neutral"].includes(event.direction) || !event.date || event.date > asOf) return null;
    const group = groups.get(groupKey(event));
    const matches = group?.matches || [];
    // Unconfirmed setups can sit between two counted dates. Different patterns
    // confirmed together can also have different invalidation levels.
    const previous = matches.findLast(match => match.date < event.date) || null;
    const next = matches.find(match => match.date > event.date) || null;
    const current = eligible(event) ? evaluate(event) : null;
    const counted = !!current && group?.days.get(event.date)?.anchor === event.anchor;
    return { asOf, counts: group?.counts || emptyCounts(), total: matches.length, previous, current, next, counted };
  };
};
