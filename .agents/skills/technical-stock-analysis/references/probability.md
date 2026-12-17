# Estimating technical alerts

## Choose the event before looking at outcomes

Record the timestamp, instrument universe, adjustment basis, bar interval, earliest available information, eligible setup, comparator, strict or inclusive crossing, window, reset rule and expiry. A rule that is already true is a status. A fresh crossing requires a defined prior state. For a user-set fixed dollar level, match historical opportunities by an explicitly modeled distance or other preregistered rule. Explain the approximation. Do not claim that a rolling maximum study tested that fixed dollar instruction.

The offline example uses one share class, regular completed daily candles and native price returns excluding fees, cash distributions and taxes. Defaults are illustrative choices. At origin t freeze the highest high (above) or lowest low (below) of L=20 sessions **including t**. The new observation window starts at t+1. When checking if today's close already broke yesterday's range, end the lookback at t−1 instead.

| Output | Observation | Denominator |
|---|---|---|
| intraday_breach | Any high strictly above the frozen upper level, or low strictly below the lower level, over sessions 1…H | All mature origins |
| alert | First close strictly beyond the level within H=5 sessions, at u | All mature origins |
| up | Close at t+H above close at t | All mature origins |
| post_up | Close at u+K above open at u+1, K=5 sessions including entry day | Mature origins with an alert |
| joint | An alert and a positive post-alert move | All mature origins |

For either side, **up always means a higher price**. A downside break followed by an increase can be a rebound. Zero is neither up nor down. A strict breach excludes equality. A same-day high and low cannot in general reveal which barrier was hit first. Use finer data or report ambiguous outcomes separately.

Example with invented counts for arithmetic only. In 100 complete episodes, 30 alerts and 18 subsequent gains imply 30% triggered, 60% positive conditional on triggering, and 18% joint. No multiplication of unrelated marginal rates. For an expected return use the actual mean of signed returns with costs and tail losses, never the win rate alone.

## Run the calculator

Use Python 3.10+ from the skill directory. Supply a CSV with exact header `date,open,high,low,close,volume` in ascending ISO dates. Omit the entire volume column or leave unavailable volume blank. Supply only completed bars at or before the cutoff. Provide one contiguous, verified series per file. The reader checks row shape, chronological order, OHLC geometry and finiteness. **Calendar gaps, stale data, session completeness, ticker identity and adjustments require independent checks before use.** Do not bridge missing sessions or a delisting. Report excluded windows and the reason when splitting a series.

```sh
python3 scripts/chart_study.py bars.csv --side above --lookback 20 --horizon 5 --follow 5 --audit
python3 scripts/chart_study.py bars.csv --side below --lookback 20 --horizon 5 --follow 5
```

- The first origin is the first complete lookback with 14 true ranges. Use every H+K sessions thereafter to avoid overlapping outcomes. Require the full H+K window even for early alerts and non-events, preserving the same cohort. Report deferred final grid origins separately. Audit dates are ISO and episode returns are fractions. Display dates as dd/mm/yyyy. Summary rates and return quantiles use percent.
- Compare `same_gap` with `all_origins`. At each origin compute absolute distance from close to its own frozen level divided by ATR14. Round that ratio to 12 decimal places for binning only. Bins are [0,1], (1,2], (2,∞). Price crossings use unrounded inputs. Only the bin matching the latest bar is presented as comparable. Zero or missing ATR has no bin. The baseline includes every mature origin. This matches only distance, with no control for trend, news or volatility regime. A range extreme can equal the latest close.
- Returns use C[t+H]/C[t]−1 and C[u+K]/O[u+1]−1. P10, median and P90 use linear interpolation between sorted observations at rank (n−1)q, starting with zero. They describe historical dispersion. A confidence interval for a rate answers a different question. A move observed from a closing price need not be executable at that price.
- Show hits/n. The approximate Wilson 95% reference interval assumes independent comparable Bernoulli trials. With p=k/n and z=1.96, center = (k+z²/2)/(n+z²) and half-width = z√(np(1−p)+z²/4)/(n+z²). At n=0 return unavailable. Even zero observed hits can allow considerable risk. For sparse samples lead with counts and withhold a predictive claim.

## Validate before calling a percentage predictive

1. Freeze rule, bins, horizon, source vintage, adjustment and sampling choices before evaluating. Use a dated universe including exits and delistings. Preserve selection history. Never use a later-confirmed pivot at its original timestamp. Separate training, tuning and chronological evaluation. Purge any outcome extending past the next decision cutoff.
2. The helper's expanding replay uses only earlier mature episodes. After 10 prior comparable labels it scores the past matched frequency against the expanding pooled frequency on the **same** later matched origins. For post_up both learn only from prior alerts and score realized alerts. The warm-up is a demonstration setting, not an adequacy threshold. Report the actual scored n. The latest bin selects a diagnostic slice retrospectively. This is not an untouched test.
3. Brier loss is mean((p−y)²) with p in [0,1] and outcome 0 or 1. Lower is better. Inspect forecast versus observed frequencies in fixed 20-point bins, lower inclusive and upper exclusive except 100%. Empty bins provide no evidence. Evaluate probability calibration and improvement over the baseline separately. Compare return medians against a zero-change and historical median baseline on identical origins, and check realized interval coverage and tail misses.
4. Repeat all grid offsets 0…H+K−1 as sensitivity checks. Do not select the best phase or combine overlapping phases as independent data. Check distinct eras, liquidity and announcements. Where dependence matters, resample contiguous time blocks and preserve simultaneous names and issuer clusters. Refit within each replay and report sensitivity to block length. Nonoverlap alone does not guarantee independence.
5. Before a live estimate require adequate support for the precision claimed, stable calibration on untouched relevant cases and no material data or regime mismatch. Report the base rate when conditioning adds no defensible value. If these checks fail, show historical frequencies and their limits only. No universal minimum sample guarantees calibration.

## Other predictions

- For an RSI recovery, define the initial state below 30 and the first crossing to at least 30. A moving-average crossover requires the sign change of fast minus slow. Recompute each indicator causally at each future bar. Replace the event and matching rule and rerun the validation. The fixed-level calculator covers neither rule.
- To estimate mutually exclusive up, sideways and down paths, predeclare a return band ±b and grade terminal return above b, within [−b,b] or below −b. Use identical denominators. Upper and lower touches on a path can both occur and need not sum to 100%.
- For a target before invalidation, track first passage, gap fills, unresolved within-bar ordering and expiry. For strategy claims, model spread, slippage, market impact, borrow, dividends, feasible fills and turnover. A triggered stop can execute far away from its trigger.

[Research and statistical sources](evidence.md)
