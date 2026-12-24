---
name: technical-stock-analysis
description: Analyze stock price charts, candlesticks, OHLCV, trends, breakouts, support and resistance, momentum and volume. Estimate technical alert probabilities and forward price outcomes from historical evidence. Use for stock graphs or screenshots, not fundamental valuation, live monitoring or order execution.
---

# Technical stock analysis

Lead with the chart's current structure, the next test and what would invalidate the reading. Separate observations, assumptions, historical percentages and predictions. Answer in the user's language.

## Establish what was observable

- Identify the share class, exchange, quote unit, time zone, session, interval, last complete bar and forecast horizon. Verify material current financial facts on the web. Cite the data source, timestamp, retrieval date, adjustment policy, coverage and delays. Never imply live access from a historical file.
- For a screenshot, inspect the axes, legend, overlays, candle type and visible dates. Use approximate zones where appropriate. Recover history independently for exact calculations. With a cropped scale or unknown ticker, explain only visible structure and identify the missing input. A picture alone cannot support a percentage.
- For daily bars, check the exchange calendar, suspensions, stale repeats and actions. Use one price basis throughout. Adjust historical share volume inversely for splits where appropriate. Distinguish ex-dividend gaps from selling pressure. Verify the instrument's native units, including agorot versus shekels. Never use synthetic candles as executable prices.
- Use approved public or user-supplied data. For Accounts Manager information use only explicitly allowlisted, authenticated and authorized REST endpoints. Never access application databases, backups or exports, or write to an external source.

## Read the chart

1. Respect the requested timeframe. Otherwise use completed weekly bars for context and daily bars for the setup. Classify trend, range or transition from dated swing highs and lows. Identify contrary evidence. A daily rally inside a weekly decline can be a countertrend move.
2. Mark nearby support and resistance with dated anchors, scale and width. Freeze the relevant threshold before testing it. Distinguish a touch, intraday breach, closing break, retest and failure. State the confirmation rule, expiry and invalidation level.
3. Check participation, volatility and benchmark-relative performance. Use only indicators that can change the interpretation. Consult [chart methods](references/charts.md) for pattern tests, candles, indicator definitions, intraday data and visualization.
4. Describe the upside, sideways and downside paths with what would distinguish them. Include earnings, gap, liquidity and execution risks when relevant. A price scenario is separate from a valuation or a recommendation.

## Estimate the alert and other outcomes

Include percentages when supportable. Read [probability protocol](references/probability.md) before estimating odds. For a general daily example use a close strictly above the high of the latest 20 sessions within the next five sessions, then measure five sessions after the first alert. State these choices and replace them with the user's rule when specified.

- Show the alert rate, the rate of finishing higher by the horizon, the rate of a positive move given an alert, and the joint rate with their distinct denominators. Report forward median and downside/upside percentiles. Give comparable base rates, sample sizes, uncertainty and evaluation dates.
- Use [the offline calculator](scripts/chart_study.py) for fixed high/low levels. For other rules define the exact event and test it separately. Never substitute a different alert silently. Distinguish historical frequency from a validated probability for this setup. If support fails, say why and give the best conditional reading possible.
- For a concrete demonstration see [the Apple study](references/apple.md). For claims about predictive power, consult [research evidence](references/evidence.md). Prediction, portfolio suitability and profitability require separate evidence.

Keep a short answer short. Report decisive levels, a compact outcome table when useful, the strongest counterexample and what to check next. Do not set alerts, place orders or change the application as part of analysis.

## Price chart support and resistance

Use the authenticated read-only `GET /api/security/history` response and
`app/metrics.py::support_resistance` for the horizontal guides in Chart controls.
For 1M, 6M, 1Y, 3Y and 5Y require ten daily rows. Line and candle fallback use
`line_support_resistance` from adjusted closing turns alone. Candles use
`candle_support_resistance` from reported highs and lows. Holdings and signals
retain `support_resistance` using highs/lows scaled by adjusted close / close.
Local single prices can supply turns. Keep the rolling 20-session study separate.

- Presets update the chart and default guide period together (MAX uses 5Y
  guides). Manually selected lookbacks remain independent, including when all
  are cleared. Use 31/183 days, calendar years and MAX from 01/01/1970. Retain
  the account floor for local valuations. Request missing coverage through
  configured providers, preserving refresh limits, saved fallback and dated
  overrides. Show actual dates, counts and partial coverage.
- Require two observations on both sides of a swing. A flat shelf contributes
  its final date once. For charts only, group confirmed lows strictly below
  the latest close and highs strictly above it separately. Bound each zone to
  a 1% spread from its minimum. Never turn a broken low into a red peak or
  fill missing levels. Use the dated member nearest the mean (recent tie)
  and the actual extreme for a distinct outermost zone. Include the nearest
  zone, outermost and an interior zone when available. Prefer a Strong
  interior zone, then the middle half of the interval, reaction count,
  touches, volume, recency and separation.
- Rate historical reactions separately for each chart period and price basis.
  Work backwards from the newest confirmed turn with five later observations.
  Space test dates at least ten observations apart. Count a reaction if a
  close in those five reaches 102% of the support zone high or falls to 98%
  of the resistance zone low. Reset evidence after a close through the other
  edge, an invalid close, a gap over seven days or a raw candle adjustment
  factor ratio outside 0.8–1.25. Require two prior observations after a reset.
- Strong requires three or more reactions and Tested requires two. Both need
  reactions on at least two thirds of tests and a qualifying turn within 63
  observations of the latest price, inclusive. Weak requires two or more
  tests, one that recent, and reactions on fewer than two thirds. Otherwise
  use Unproven. These labels describe past behavior only. Never imply odds
  of holding. Use thicker guides and explicit labels for Strong levels.
- Chart arrays `support_levels` and `resistance_levels` are nearest first.
  Show up to three per side. More levels adds up to two per side, favoring
  Strong zones and wider spacing. Merge different lookbacks only within
  1% across the entire group. Keep the price and marker of the best available
  rating (Strong, Tested, Weak, Unproven). Preserve dates, zone bounds,
  reactions, tests and touches per period in Level details. Never add counts
  across lookbacks. Keep the full-series close fixed when zooming.
  Omit off-scale lines, and show triangles only on visible turns, including
  wick checks after candle grouping. Verify sparse and asymmetric ranges,
  repeated periods, dense labels, keyboard and narrow Hebrew layouts.
- Holdings and alerts retain the separate 1.5% mean-close grouping across
  both swing kinds, reclassification by group mean, and strength ranking.
- Use prior-only adjusted thresholds for crosses and confirmed breakouts.
  At equality with a group mean, use the most recent distinct close in the
  prior window. A touch
  from below keeps resistance, a touch from above keeps support. Unknown
  approach leaves equality unclassified. The latest close must exceed
  that level, with the existing relative volume and rising MA30 confirmations.
  For reverse crosses use prior swing lows overhead or prior swing highs below.
  Above-resistance and below-support filters refer to the previous thresholds.
  Near uses current levels. Keep browser and server filtering aligned.
- Verify `./.venv/bin/python -m pytest -q tests/test_price_levels.py tests/test_security_plot.py`.
  Include exact equality, unavailable sides, role changes, volume and recency ties,
  mismatched price bases, zoom, and off-screen anchors.
