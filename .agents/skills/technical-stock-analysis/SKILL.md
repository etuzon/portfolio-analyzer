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
