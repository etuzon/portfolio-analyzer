# How often did Apple's breakout alert trigger?

**Historical exercise ending 16/02/2017.** Apple common shares (AAPL, Nasdaq, USD). In 13 earlier setups within one average true range of a 20-session high, **8 closed above it within five sessions**. That 61.5% frequency is too uncertain to use as a current forecast.

![Daily AAPL candles. A high above the threshold on 02/11/2015 preceded a closing breakout on 03/11/2015. The price fell 5.17% from the next open to the fifth close.](failed-breakout.svg)

## What the chart shows

On 30/10/2015 the 20-session high was $121.22. On 02/11/2015 the high was $121.36 but the close was $121.18. Only an intraday rule fired. The 03/11/2015 close of $122.57 triggered the closing rule. By 05/11/2015 the close was back under the level. From the 04/11/2015 open of $123.13 to the 10/11/2015 close of $116.77, the price return was −5.17%. This is one deliberately selected failure. It shows why a correctly triggered alert can precede a loss.

At the **end of the full sample** the latest close was $135.35, above the 20-, 50- and 200-session averages of $127.64, $120.96 and $109.13. After the 01/02/2017 gap, the stock made higher highs into 15/02/2017. RSI14 was 88.7 while the final day's volume was 0.67× its preceding 20-session mean. Those observations support a strong advance with lighter final-day activity. They cannot time a reversal.

The new threshold was $136.27, 0.58 ATR above the last close, with ATR14 of $1.58. A close above that high in the next five sessions would confirm this rule. An intraday breach alone would leave it pending. A later close back below the breakout level would challenge continuation. Losing the 15–16 February lows around $134.62–134.84 would weaken the short-term structure. No outcome beyond the cutoff is assumed.

## Results available at that cutoff

The comparison matches **only** the 0–1 ATR distance category. Each historical date has its own fixed 20-session high. The baseline is the full grid, which includes the matches. Returns are price changes excluding dividends and costs.

| Event | Same distance | All sampled dates |
|---|---:|---:|
| High exceeded the level during the next five sessions | 10/13 (76.9%) | 13/48 (27.1%) |
| Close exceeded the level during the next five sessions | 8/13 (61.5%) | 10/48 (20.8%) |
| Fifth close higher than starting close | 9/13 (69.2%) | 28/48 (58.3%) |
| Positive move from the open after confirmation to the fifth close after confirmation, given an alert | 7/8 (87.5%) | 9/10 (90.0%) |
| Both alert and positive subsequent move | 7/13 (53.8%) | 9/48 (18.8%) |

The comparable five-session return median was **+1.31%**. The 10th and 90th percentiles were **−1.04% and +5.23%**, historical observations that do not bound a future loss. The baseline median was +0.61%. Eight of thirteen alerts give an approximate 95% Wilson interval of 35.5%–82.3% under independence. Shared regimes may make this optimistic.

## Why the percentage stays historical

- Moving the ten-session grid through all ten starting offsets changes the matched closing rate from 50.0% to 64.3% and the post-alert positive rate from 42.9% to 87.5%. The grids overlap. Do not add their counts.
- After ten prior matched cases, only **three** subsequent cases could be scored. Closing-alert Brier loss was 0.247 versus 0.456 for the expanding base rate. For a higher fifth close the losses were 0.244 versus 0.235, slightly worse than the base rate. There were **zero** scored conditional post-alert predictions. The sample cannot establish calibration or a trading advantage.
- Proximity makes a threshold easier to cross. It does not by itself establish a directional edge. This is a retrospective single-stock example with no independent prospective test.

## Reproduce the calculation

Use [Plotly's historical file](https://github.com/plotly/datasets/blob/master/finance-charts-apple.csv) ([CSV](https://raw.githubusercontent.com/plotly/datasets/master/finance-charts-apple.csv)), retrieved 17/12/2026 UTC. Original SHA-256 was `24c7604edfd5afe862ddb9f9535e2fd7351f43711bfc442bca52055e15e37bcd`. This teaching file lacks a full vendor revision history. The 506 daily dates span 17/02/2015–16/02/2017 and align with US equity sessions. Use the first six columns in order, renamed to `date,open,high,low,close,volume`. Exclude Adjusted and the precomputed overlays. [Apple's split history](https://investor.apple.com/faq/default.aspx) shows no split within that window. [Cash distributions](https://investor.apple.com/dividend-history/) also affect interpretation of ex-dividend moves.

Run the [calculator](../scripts/chart_study.py) with the [default protocol](probability.md) and `--audit`. The first grid origin is 16/03/2015. With H=K=5 there are 48 complete episodes and the last scheduled origin, 08/02/2017, lacks the full ten-session window. Change `--offset` from 0 to 9 for sensitivity. Preserve full price precision for comparisons, rounding only for display.
