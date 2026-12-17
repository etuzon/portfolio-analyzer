# Reading price, participation and risk

## From broad structure to a testable level

Start with the benchmark and sector, then weekly structure and the requested interval. Aggregate open first, high maximum, low minimum, close last and volume sum. Exclude unfinished weeks from confirmed weekly signals. Label regular versus extended hours. Use log price for proportional moves over broad ranges, linear price for absolute gaps. Sloping lines can change when the scale changes.

- **Structure.** An operational swing high exceeds the highs of two bars on each side, with the low rule reversed. This illustrative pivot becomes known two bars later. Declare tie handling. Rising confirmed highs and lows support an uptrend, falling pairs a downtrend. Mixed swings warrant a range or transition reading. Avoid a trendline drawn through inconvenient breaks.
- **Levels.** Mark prior reactions with dates. Use a zone between repeated wick extremes and body edges when the exact boundary varies. Give the numerical bounds and the latest price distance in percent and ATR units. A zone is a hypothesis. State which edge and closing interval count. After a break, test whether the old ceiling holds as a floor. A close back through the zone can invalidate that test.
- **Pattern discipline.** Two similar highs after an advance are a potential double top until the intervening low breaks. A head-and-shoulders candidate needs the preceding trend, three identifiable peaks and a neckline through dated reaction lows. Project a sloping neckline using only known anchors. For a triangle look for converging swings. For a flag look for an impulse followed by a controlled retracement. Name a continuation or reversal only after the chosen boundary breaks. Pattern height is a scenario scale with no built-in probability.
- **Candles.** Body = |C−O|, upper wick = H−max(O,C), lower wick = min(O,C)−L. A small body with a long lower wick near support after a decline is a candidate rejection. The same shape after a rally has different context. Document the next close relative to the candle high and low. A doji alone gives little direction. Distinguish an opening gap from a full gap where adjacent trading ranges do not overlap. Check ex-dates, earnings, halts and stale prints first.

Example. Prior ceiling 100, high 103, close 99 means an excursion without a closing breakout. A close at 102 clears the ceiling by 2%. If the rule calls for a retest, specify how long to wait, the acceptable zone and the close that cancels it. Do not move those boundaries after seeing the result.

## Select measurements by question

| Question | Calculation and interpretation | Failure mode |
|---|---|---|
| Where is the trend? | Simple moving average (SMA) = mean of last n closes. Compare price, slope and swing direction. An EMA uses α=2/(n+1) after an n-close SMA seed. | 20, 50 and 200 bars describe different horizons. Multiple averages share inputs. Crossovers can repeatedly reverse in ranges. |
| Is momentum changing? | RSI14 = 100G/(G+D). Seed G and D with mean positive and absolute negative changes over 14 changes, using zero on opposite days. Update each as (13×prior + latest)/14. | 100 with only gains, 0 with only losses, undefined when both vanish. Strong trends can persist beyond 70 or 30. Compare divergence at corresponding confirmed pivots and wait for a price test. |
| How fast is the trend changing? | MACD = EMA12 − EMA26. Signal = EMA9 of valid MACD values. Histogram = MACD − signal. | An improving negative histogram can still accompany falling prices. Absolute MACD depends on price scale. RSI, MACD and SMA agreement does not provide three independent votes. |
| How large is normal movement? | True range = max(H−L, abs(H−prior C), abs(L−prior C)). ATR14 starts with 14 true ranges from 15 bars then uses Wilder smoothing. ATR% = 100×ATR/C. | Previous close 100, high 107, low 104 gives range 3 and true range 7. Prior ATR 3 becomes 3.286. Volatility gives no direction or guaranteed loss limit. |
| Is volatility compressed? | Bollinger bands use SMA20 ± twice the population standard deviation of 20 closes here. Compare width divided by midline with its own preceding history. | A squeeze leaves direction open. A band touch need not reverse. These are not 95% probability bounds. |
| Did volume expand? | Relative volume = completed shares divided by mean of preceding 20 comparable sessions. 1.8m/1.2m = 1.5×. Use a matching clock-time cumulative baseline intraday. | Treat absent or zero denominator as unknown. Flag auctions, shortened days, earnings, index rebalances and thin markets. Volume alone cannot identify buyers' motives. |
| Is it leading? | Divide the stock by the benchmark on common timestamps, then rebase the ratio to 100. A stock losing 3% versus a market losing 5% improves by 0.97/0.95−1 ≈ 2.11% relatively. | Relative strength versus an index differs from RSI. Match currency, session and price or total-return conventions. |
| Where did volume trade? | Trade VWAP = Σ(price×shares)/Σshares. Intraday bar approximation uses (H+L+C)/3 weighted by volume. Reset by session or explicitly anchor to a known event. | Daily candles cannot recover exact trade VWAP, intraday sequence or volume at each price. State the anchor and data resolution. |

A 2-for-1 split maps a historical price of 100 and volume of 1m into 50 and 2m in new share units. Verify which fields were already adjusted. Never combine raw highs with dividend-adjusted closes. Compare warm-up, smoothing, price basis, venue and extended-hours settings before explaining disagreements between platforms.

## Draw the evidence

Prefer aligned price candles and zero-based share volume panels. Use hollow versus filled bodies plus color and a clear legend. Show symbol, exchange, quote unit, observation cutoff, adjustment basis, session spacing and scale. Label only the levels in the thesis. Start a frozen threshold at its decision time, indicate when a pivot became known, and shade future or replay periods distinctly. Show missing sessions explicitly. Put a benchmark ratio in a separate panel. Avoid presenting a hypothetical path as observed candles. Provide a text alternative with key dates, prices and conditions.

[Sources and further reading](evidence.md) · [Worked chart](apple.md)
