"""Causal confirmation features for the offline five-session upper-break replay."""

from collections import defaultdict
from pathlib import Path
from statistics import fmean, pstdev

import numpy as np

import engine

GROUPS = {
    "regime": ["market_return", "market_volatility"],
    "relative": ["relative_5", "relative_20"],
    "breadth": ["advance_share", "above_average"],
    "quality": ["close_location", "consolidation", "volume_surge"],
    "compression": ["range_ratio", "vol_ratio"],
    "peers": ["peer_return", "peer_correlation"],
    "failures": ["failure_rate", "failure_count"],
}
FEATURES = (*tuple(engine.FEATURES)[:4], *(name for names in GROUPS.values() for name in names))
DEFINITIONS = {
    **{name: engine.FEATURES[name] for name in FEATURES[:4]},
    "market_return": "Compound the 20 daily equal-weight mean simple returns through u of at least 20 "
    "valid other names each day.",
    "market_volatility": "Population SD of those 20 daily basket returns, unannualized.",
    "relative_5": "C[u]/C[u-5]-1 minus the compounded last 5 daily basket returns through u.",
    "relative_20": "C[u]/C[u-20]-1 minus market_return.",
    "advance_share": "Share of at least 20 valid other names with C[u] > C[u-1].",
    "above_average": "Share of at least 20 valid other names with C[u] > mean of their 20 closes through u.",
    "close_location": "(close-low)/(high-low) at u.",
    "consolidation": "Longest suffix of the prior 20 bars with max high minus min low <= 3 * ATR14[u-1].",
    "volume_surge": "Volume at u divided by mean prior 5 volumes, requiring all six positive.",
    "range_ratio": "Mean true range over 5 / 20 sessions, both ending u-1.",
    "vol_ratio": "Population SD of daily simple returns over 5 / 20 sessions, both ending u-1.",
    "peer_return": "Mean C[u]/C[u-5]-1 of the five previously selected peers, requiring all five.",
    "peer_correlation": "Mean of five highest Pearson correlations with other names on 60 aligned daily "
    "simple returns ending u-1. Require complete nonconstant series. Ties by ascending ticker.",
    "failure_rate": "Fraction of last 10 same-policy ticker alerts with maturity < u whose close returned "
    "to or below their frozen level on any of the next five sessions after confirmation. Null if empty.",
    "failure_count": "Count of non-gains versus next open among the same up to 10 matured alerts, "
    "including across resets. Null if empty.",
}


def _quality(bars, u):
    bar = bars[u]
    location = (bar["close"] - bar["low"]) / (bar["high"] - bar["low"])
    prior = bars[u - 20 : u]
    atr = prior[-1]["atr14"]
    low, high, duration = float("inf"), float("-inf"), 0
    for previous in reversed(prior):
        low, high = min(low, previous["low"]), max(high, previous["high"])
        if high - low > 3 * atr:
            break
        duration += 1
    volumes = [b["volume"] for b in bars[u - 5 : u + 1]]
    surge = volumes[-1] / fmean(volumes[:-1]) if all(volumes) else None

    # The first valid confirmation can have 20 prior closes but only 19 prior returns.
    range_ratio = vol_ratio = None
    if u >= 21:
        ranges = [b["true_range"] for b in prior]
        returns = [bars[i]["close"] / bars[i - 1]["close"] - 1 for i in range(u - 20, u)]
        range_ratio = fmean(ranges[-5:]) / fmean(ranges)
        sd = pstdev(returns)
        vol_ratio = pstdev(returns[-5:]) / sd if sd else None
    return location, float(duration), surge, range_ratio, vol_ratio


def _peers(returns, five, day, own):
    if day < 60:
        return None, None
    # Freeze selection before inspecting any confirmation-day peer observations.
    window = returns[day - 60 : day]
    valid = np.flatnonzero(np.isfinite(window).all(axis=0) & (np.ptp(window, axis=0) > 0))
    if own not in valid or len(valid) < 6:
        return None, None
    indices = valid[valid != own]
    x = window[:, own] - window[:, own].mean()
    y = window[:, indices]
    y -= y.mean(axis=0)
    corr = np.sum(x[:, None] * y, axis=0) / (np.linalg.norm(x) * np.linalg.norm(y, axis=0))
    corr = np.clip(corr, -1, 1)
    top = np.argsort(-corr, kind="stable")[:5]
    selected = five[day, indices[top]]
    return (float(selected.mean()) if np.isfinite(selected).all() else None), float(corr[top].mean())


def _panel(histories):
    """Align by date, keeping missing observations and every reset in each policy."""
    days = sorted({bar["date"] for segments in histories.values() for bars in segments for bar in bars})
    dates = {day: i for i, day in enumerate(days)}
    tickers = {ticker: j for j, ticker in enumerate(sorted(histories))}
    returns, five, above = np.full((3, len(days), len(tickers)), np.nan)
    for ticker, j in tickers.items():
        for bars in histories[ticker]:
            ii = [dates[b["date"]] for b in bars]
            closes = np.array([b["close"] for b in bars])
            returns[ii[1:], j] = closes[1:] / closes[:-1] - 1
            five[ii[5:], j] = closes[5:] / closes[:-5] - 1
            for k in range(19, len(bars)):
                above[ii[k], j] = closes[k] > fmean(closes[k - 19 : k + 1])
    return dates, tickers, returns, five, above


def _market(returns, above, day, own, bars, u):
    daily = returns[day - 19 : day + 1].copy()
    daily[:, own] = np.nan
    valid = np.isfinite(daily)
    counts = valid.sum(axis=1)
    # Reduce only observed values so future-only columns cannot affect floating-point sums.
    means = np.array([daily[i, valid[i]].mean() if n >= 20 else np.nan for i, n in enumerate(counts)])
    market = volatility = relative_5 = relative_20 = None
    if np.isfinite(means).all():
        market = float(np.prod(1 + means) - 1)
        volatility = float(means.std())
        relative_20 = bars[u]["close"] / bars[u - 20]["close"] - 1 - market
    if np.isfinite(means[-5:]).all():
        relative_5 = bars[u]["close"] / bars[u - 5]["close"] - float(np.prod(1 + means[-5:]))
    advance = float((daily[-1, valid[-1]] > 0).mean()) if counts[-1] >= 20 else None
    breadth = above[day].copy()
    breadth[own] = np.nan
    above_sma = float(np.nanmean(breadth)) if np.isfinite(breadth).sum() >= 20 else None
    return market, volatility, relative_5, relative_20, advance, above_sma


def _failures(previous, positions):
    if not previous:
        return None, None
    reversals = losses = 0
    for event in previous:
        bars, u = positions[event["confirmation"]]
        if u + 5 >= len(bars) or bars[u + 5]["date"] > event["maturity"]:
            raise ValueError("Incomplete matured alert")
        reversals += any(b["close"] <= event["level"] for b in bars[u + 1 : u + 6])
        losses += event["actual"] == 0
    return reversals / len(previous), float(losses)


def augment(source: Path, samples: dict[str, list[dict]]) -> None:
    """Replace V3 feature vectors only. Preserve all cases, their order, labels and controls."""
    policies = engine._histories(engine._read(source))
    for mode, rows in samples.items():
        histories = policies[mode]
        dates, tickers, returns, five, above = _panel(histories)
        grouped = defaultdict(list)
        for row in rows:
            grouped[row["ticker"]].append(row)
        for ticker, events in grouped.items():
            own = tickers[ticker]
            positions = {b["date"]: (bars, i) for bars in histories[ticker] for i, b in enumerate(bars)}
            ordered = sorted(events, key=lambda r: r["maturity"])
            for row in events:
                cutoff = row["confirmation"]
                bars, u = positions[cutoff]
                if u < 20:
                    raise ValueError("Upper alert lacks a complete lookback")
                day = dates[cutoff]
                previous = [r for r in ordered if r["maturity"] < cutoff][-10:]
                row["x"] = [
                    *row["x_u"][:4],
                    *_market(returns, above, day, own, bars, u),
                    *_quality(bars, u),
                    *_peers(returns, five, day, own),
                    *_failures(previous, positions),
                ]
