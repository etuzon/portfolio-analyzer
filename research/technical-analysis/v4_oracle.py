"""Independent feature reconstruction for V4, using only the raw V2 audit adapter."""

from collections import defaultdict
from math import prod
from statistics import fmean

import numpy as np

import audit


def _panel(prices, sessions, guarded):
    positions = {}
    names = sorted(prices)
    daily, week, ma = np.full((3, len(names), len(sessions)), np.nan)
    for j, symbol in enumerate(names):
        for run in audit._segments(prices[symbol], sessions, guarded):
            audit._indicators(run)
            for i, bar in enumerate(run):
                positions[symbol, bar.day] = (run, i)
                d = sessions[bar.day]
                if i >= 1:
                    daily[j, d] = bar.close / run[i - 1].close - 1
                if i >= 5:
                    week[j, d] = bar.close / run[i - 5].close - 1
                if i >= 19:
                    ma[j, d] = bar.close > fmean(b.close for b in run[i - 19 : i + 1])
    return positions, names, daily, week, ma


def _context(daily, week, ma, j, d, bars, u):
    other = np.arange(len(daily)) != j
    history = daily[other, d - 19 : d + 1]
    n = np.isfinite(history).sum(0)
    market = np.nansum(history, axis=0) / np.maximum(n, 1)
    trend = volatility = short = long = None
    if min(n) >= 20:
        trend = prod(1 + market) - 1
        volatility = np.std(market)
        long = bars[u].close / bars[u - 20].close - 1 - trend
    if min(n[-5:]) >= 20:
        short = week[j, d] + 1 - prod(1 + market[-5:])
    up = sum(history[:, -1] > 0) / n[-1] if n[-1] >= 20 else None
    sma = ma[other, d]
    above = np.nanmean(sma) if np.isfinite(sma).sum() >= 20 else None
    return trend, volatility, short, long, up, above


def _peer(daily, week, j, d):
    if d < 60:
        return None, None
    window = daily[:, d - 60 : d]
    valid = np.flatnonzero(np.isfinite(window).all(1) & (np.ptp(window, axis=1) > 0))
    if len(valid) < 6 or j not in valid:
        return None, None
    peers = valid[valid != j]
    panel = window[np.r_[j, peers]]
    corr = np.corrcoef(panel)[0, 1:]
    top = sorted(range(len(peers)), key=lambda k: -corr[k])[:5]
    values = week[peers[top], d]
    return fmean(values) if np.isfinite(values).all() else None, fmean(corr[top])


def _local(bars, u):
    bar = bars[u]
    loc = (bar.close - bar.low) / (bar.high - bar.low)
    duration = 0
    for n in range(1, 21):
        window = bars[u - n : u]
        if max(b.high for b in window) - min(b.low for b in window) > 3 * bars[u - 1].atr:
            break
        duration = n
    vols = [b.volume for b in bars[u - 5 : u + 1]]
    volume = vols[-1] / fmean(vols[:5]) if all(vols) else None
    if u < 21:
        return loc, duration, volume, None, None
    tr = [
        max(bars[i].high, bars[i - 1].close) - min(bars[i].low, bars[i - 1].close) for i in range(u - 20, u)
    ]
    r = [bars[i].close / bars[i - 1].close - 1 for i in range(u - 20, u)]
    return (
        loc,
        duration,
        volume,
        fmean(tr[-5:]) / fmean(tr),
        np.std(r[-5:]) / np.std(r) if np.ptp(r) > 0 else None,
    )


def features(source, events):
    prices, sessions, _ = audit._raw(source)
    out = {}
    for mode, alerts in events.items():
        positions, names, daily, week, ma = _panel(prices, sessions, mode == "guarded")
        past = defaultdict(list)
        for a in sorted(alerts, key=lambda e: e.confirmation):
            bars, u = positions[a.ticker, a.confirmation]
            d, j = sessions[a.confirmation], names.index(a.ticker)
            mature = [r for r in past[a.ticker] if r[0] < a.confirmation][-10:]
            failures = [fmean(x[1] for x in mature), sum(x[2] for x in mature)] if mature else [None, None]
            out[mode, a.ticker, a.origin] = [
                *a.x_confirmation[:4],
                *_context(daily, week, ma, j, d, bars, u),
                *_local(bars, u),
                *_peer(daily, week, j, d),
                *failures,
            ]
            crossed = min(x.close for x in bars[u + 1 : u + 6]) <= a.level
            past[a.ticker].append((a.maturity, crossed, 1 - a.actual))
    return out
