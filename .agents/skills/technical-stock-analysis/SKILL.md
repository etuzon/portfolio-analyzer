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

## Accounts Manager chart and saved signals

- Open a US dollar holding → Price chart → Indicators beside the zoom controls.
  No technical request runs on chart open. Done or Escape collapses the settings
  and keeps the layers visible. Turn off indicators hides them. Checkboxes
  persist per signed-in user in browser storage. Reopen Indicators on the next
  holding to apply the saved selection. The authenticated
  viewer read `GET /api/security/technical` takes `symbol`, `stock_market`
  and `side=above|below`. Company Outlook → Show US technical signals requests
  only a summary for current results. It never changes the company model or
  its history. Explain technical evidence with AI opens an editable draft.
  Review the dates and evidence before sending through the portfolio assistant.
- `app/technical_analysis.py` checks one configured provider and listing at
  a time. Eligible USD shares and ETFs on NYSE, Nasdaq, NYSE Arca or AMEX
  need original daily bars and corporate-action evidence from Alpha Vantage
  or the explicitly enabled Yahoo Finance adapter. Never use merged chart
  rows for rule decisions. The US session cutoff is 16:15 New York time
  even on early closes. Check source, observation date and warnings. Retry
  can reuse cached responses and is subject to provider refresh windows.
- Up to ten years of provider OHLC prices are eligible. Cash ex-dates are
  tagged. Returns omit distributions, FX, tax and costs. A split, unexplained
  adjustment jump, invalid candle or missing session restarts the lookback.
  Missing volume disables relative volume. Breakout markers and alerts use
  the preceding 20 verified provider sessions. Zoom limits visible markers.
  Use the marker selector for overlapping dates and keyboard access.
- The chart range uses the highest high and lowest low of the previous 20
  available daily chart candles, excluding today. Display levels on single-price
  dots without counting them. Compute before zoom and grouping, including prior
  bars in `overlay_history`. Line scales each high and low by that day's adjusted
  close divided by close. A $90–$110 bar with $100 close and $50 adjusted close
  contributes $45–$55. Candles uses $90–$110 and restarts at splits or large
  factor changes as below. Compare factors across dots. Invalid prices reset
  the window. A calendar gap breaks the stroke only. Keep the range available
  during technical provider errors and retries. Check both bounds and the
  first visible date separately from provider events.
- Chart averages (7, 10, 15, 30, 50 and 200 sessions) and Bollinger Bands
  follow daily adjusted closes in Line and daily closes in Candles before
  grouping or zoom. Use up to 199 earlier chart closes already available.
  Count the last N available daily chart closes. Never fill or drop a price
  based on dates in the technical feed. A chart calendar gap breaks the
  price and overlay strokes once without dropping any calculated observations.
  Invalid price rows reset windows. Adjusted Line ignores corporate-action
  markers. Raw Candles restart on splits in `action_dates` or a change in the
  adjusted/close factor by a ratio below 0.8 or above 1.25. Retain known
  split dates across retries for this chart only. Cash distributions alone
  do not trigger split markers. Use the mean of the last 20 available closes
  ± twice the population standard deviation. Ten $99 closes then ten $101
  closes give $98 and $102. Deduplicate repeated periods across controls.
  Keep summaries, events, studies and alerts on verified provider data.
- Separate panels show
  Wilder RSI14, MACD(12,26,9), ATR14 in USD and volume divided by the preceding
  20-session mean. Inspect the exact daily session even on grouped candles.
  Hover or tap either plot, or use Shift+Left/Right on price. Zoom, missing
  observations and cursor dates must agree across panels. Use N/A for absent
  evidence on that date. Never substitute the closest session. Connect
  plotted sessions in one verified segment across chart-only weekend and
  holiday prices. Keep the original chart x positions. Extra provider dates
  alone do not break the line. Preserve segment changes, explicit chart
  breaks and missing readings for each line. Check both July weekends and
  a weekday holiday with `tests/test_chart_indicators.py -k panel_lines`.
- The summary compares MA50 with MA200, MACD with its signal, and shows RSI,
  ATR in USD and percent of the same close, and relative volume. Flag opposing
  nonzero directions only. Treat MACD differences within 32 machine epsilons
  of the price scale as ties for display. This is descriptive, with no votes,
  probability or trading instruction.
- `chart_trends` works separately on each verified run, after study hashing.
  The first 200-session mean is available at session 200. A golden cross needs
  prior MA50 ≤ MA200 then MA50 > MA200, with reversed inequalities for a death
  cross. Two hundred $100 closes followed by $110 yield $100.20 vs $100.05.
  These dated observations never enter saved rules or the study. Select them,
  RSI divergence or other chart events independently. Check ex-dividend warnings.
  Verify daily examples and English/Hebrew chart interaction with
  `./.venv/bin/python -m pytest -q tests/test_chart_indicators.py tests/test_technical_chart.py`.
- Price chart → Indicators → Chart events → Chart and candlestick patterns
  is one opt-in layer remembered per browser user. Select one visible match
  in Detected pattern, or use the shared Chart marker picker. Zoom to pattern
  frames the dates in loaded history. With a partial window, grouped candles,
  Line or a mismatched source, show the dates only. Retrieve the same verified
  report as other technical indicators and use its retry control. See
  [the recognition rules](references/charts.md#dashboard-patterns). Simulate
  one detector at a time with `tests/test_chart_formations.py`. Check the
  positive, near miss, first eligible date, rendered path and toggle before
  moving to the next detector.
- The Chart marker tooltip (hover, keyboard focus or info button) explains
  the selected event in the current language. Its original direction score
  v1 is a display-only encoding of `event.direction`. Up is +1, neutral 0,
  down −1 and unknown unavailable. Keep it unchanged on failure or expiry.
  It conveys neither strength nor probability. A bearish confirmation still
  has alert-match value 1 in Portfolio Signals. For MACD, crossing up from
  −0.60 versus −0.50 to −0.30 versus −0.46 gives +1 despite both being
  negative. Distinguish five sessions without confirmation from expiry five
  sessions after `confirmed_on`. Use the event's `status_date` for the
  status and flag interrupted or stale follow-up. Test the picker in both
  modal and expanded chart using `tests/test_chart_marker_tooltip.py`.
- The tooltip and chart marker title summarize the selected listing's
  full available provider report through `as_of`. For each rule and
  original direction, keep identical counts across dates and zoom levels.
  Include eligible earlier, selected and later matches. Show the nearest
  previous and next eligible dates and the selected event's own outcome.
  Count confirmed signals or dated observations only, using the latest
  anchor once per date. Label excluded setups and other same-day anchors.
  These are retrospective results. Never use them as information available
  on the selected date or as inputs to alerts or forecasts.
  In `web/chart-marker-history.js`, success requires a strict directional
  move from the provider close to the fifth later session in one segment.
  A recorded invalidation through that session takes precedence. Report
  the actual price change through invalidation or the fifth close. A rise
  from $100 to $103 succeeds for an up signal unless invalidated, e.g. a
  $98 close through a $99 stop on session two reports failure and −2%.
  Equality is flat. Display `pending` as “Active” (פעיל)
  until the fifth close or earlier invalidation. Keep interrupted samples
  separate. Neutral events show up, down or flat without grading.
  Counts may overlap and do not estimate probabilities or trading returns.
  Test the date cutoff and aggregation with `tests/test_chart_marker_history.py`.
- Portfolio Signals → Technical patterns uses the same confirmation as
  `app/technical_patterns.py`. Admins and Operators can save a condition
  fixed at 1. Only the last eligible completed session can fire. Exclude
  stale series and ambiguous holdings. A 20-session high of 101 followed
  by a high of 103 and close of 101 does not trigger. A close of 102 does.
  On range and band breaks the crossed boundary is the stop. Other
  directional patterns use the opposing extreme. Strict pivots need two
  later sessions. Developing shapes get five further sessions to confirm.
  After confirmation a close through the stop fails the pattern, otherwise
  it expires after five sessions. Volume and range spikes have no direction.
- The in-app study uses the [probability protocol](references/probability.md)
  with K=H for 5, 10, 20 and 60 sessions. Freeze the 20-session extreme
  through each origin. This differs from the rolling level used by saved
  rules. Both ±5% intraday targets may be touched. Compare the latest ATR
  distance group with all mature origins. Calibration after ten matching
  labels is a chronological replay diagnostic only. No live forecast or
  model promotion is enabled. Prospective validation requires untouched data.
- Save replay sends an authenticated, CSRF-protected Operator or Admin
  POST to `/api/security/technical/archive`. The server reproduces the
  selected snapshot and archives the dated replay locally once. On a 409
  review the new study before retrying. Never send a browser-computed
  probability or use archive files as an AI data source. Run
  `./.venv/bin/python -m pytest -q tests/test_technical*.py` with isolated data.

## F-014 offline research

Use the [standalone runner](../../../research/technical-analysis/README.md) for the V2 CSV study.
From the project root run `./.venv/bin/python research/technical-analysis/run.py compare`
to inspect progress or `./.venv/bin/python research/technical-analysis/run.py serve --port 8714 --open`
to open the bilingual controls. Preserve the journal and stop limits. Use offline mode by
default. External Codex review of aggregates requires explicit opt-in. Never upload raw rows.

Keep the predeclared five-session upper gain separate from lower rebounds, other
horizons and the likelihood of triggering. Compare V1, ticker frequency and prior
candidates on the same mature events. Check the origin model separately for the
incremental value of waiting. Report calibration, paired uncertainty, sparse coverage
and failures. A passed audit or better historical loss cannot authorize live use.

### V3 calibrated research

Open the [V3 dashboard and operating guide](../../../research/technical-analysis/v3.md)
with `./.venv/bin/python research/technical-analysis/v3.py serve --port 8714 --open`.
Run `compare` for matched and all-eligible scores, or `reproduce` for a full refit
and independent replay. Require the original pinned CSV and a finished V2
journal with all three verified archives. Preserve both V2 files and the
separate sealed `.work/v3/` checkpoints. Stop pauses after a checkpoint,
Resume continues the same protocol. Never reset a closed run to seek a better score.

V3 fixes the five-session upper gain, uses chronological inner selection and
calibration, and compares every candidate with all V2 models, origins and
simple controls. Check both grid policies and unmatched coverage. All dates
through 21/12/2026 were previously examined. The 0.15 Brier target requires
unseen outcomes under a prospectively frozen test. A reproduced development
score provides no such evidence and cannot activate predictions.

### V4 feature comparisons

Use the [V4 study and operating guide](../../../research/technical-analysis/v4.md)
and `./.venv/bin/python research/technical-analysis/v4.py serve --port 8715 --open`.
Require the same verified V2 evidence, finished V3 checks and separate
`.work/v4-libs/` learner dependencies. Preserve all previous journals.
Use `compare` to read results or `reproduce` for a temporary refit and audit.
Stop and Resume preserve the frozen protocol and completed folds.

Read V3 calibration diagnostics before interpreting V4. Label reconstructed
raw V3 controls as retrospective. Check seven feature families separately
against V2 cycle 3 and all 16 candidates against every matched control.
Report full eligible coverage, paired intervals and guarded sensitivity.
Never pool overlapping policies or discard events with missing inputs.
No V4 candidate passed the historical gates. Require an independently
reviewed prospective freeze before testing on genuinely new observations.

### V5 prior filings and market volatility

Use [V5 results and local setup](../../../research/technical-analysis/v5.md)
and `./.venv/bin/python research/technical-analysis/v5.py serve --port 8716 --open`.
Verify V2–V4 and the pinned public snapshots. Only `fetch` retrieves sources.
Preserve `.work/v5-sources/` and the separate `.work/v5/` journal. Use
`compare` for the historical ranking and `reproduce` for a temporary refit.

Treat original Item 2.02 filings as a proxy for past earnings news. Use
the later of filing and public availability dates, 1–120 calendar days
before the alert. Exclude amended and ambiguous records. The GOOG alert on
25/10/2022 uses 26/07/2022 even though another filing arrived that day.
Require the exact previous VIX close and five-session change in points.
Keep every eligible event and report source coverage. Compare all three
additions to V4 compression against all 34 controls, checking both policies,
missing-input strata and sensitivity to omitted years. No V5 candidate
qualified. Keep the original prospective requirement and live predictions off.
