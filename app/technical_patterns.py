"""Causal daily technical events. A segment never crosses a split or missing session."""

from __future__ import annotations

from decimal import Decimal
from itertools import pairwise
from math import fsum, sqrt
from statistics import fmean

RULES = {
    "breakout": "Close above the previous 20-session high",
    "breakdown": "Close below the previous 20-session low",
    "engulfing_up": "Bullish engulfing",
    "engulfing_down": "Bearish engulfing",
    "hammer": "Hammer confirmation",
    "rsi_recovery": "RSI recovery through 30",
    "rsi_reversal": "RSI reversal through 70",
    "divergence_up": "Bullish RSI divergence",
    "divergence_down": "Bearish RSI divergence",
    "macd_up": "MACD crosses above signal",
    "macd_down": "MACD crosses below signal",
    "sma_up": "10-day average crosses above 30-day",
    "sma_down": "10-day average crosses below 30-day",
    "band_up": "Close crosses above upper Bollinger band",
    "band_down": "Close crosses below lower Bollinger band",
    "volume_spike": "Volume at least 1.5 times normal",
    "atr_spike": "True range at least twice prior ATR",
    "double_top": "Double top neckline break",
    "double_bottom": "Double bottom neckline break",
}


def _smooth(values, n, alpha):
    result = [None] * len(values)
    for i, value in enumerate(values):
        if value is None:
            continue
        if i and result[i - 1] is not None:
            result[i] = result[i - 1] + alpha * (value - result[i - 1])
        elif i >= n - 1 and None not in values[i - n + 1 : i + 1]:
            result[i] = fmean(values[i - n + 1 : i + 1])
    return result


def _difference(a, b):
    # Preserve quoted decimal thresholds before calculating ratios and smoothing.
    return float(Decimal(str(a)) - Decimal(str(b)))


def indicators(bars):
    closes = [bar["close"] for bar in bars]
    delta = [_difference(b, a) for a, b in pairwise(closes)]
    gains = _smooth([None] + [max(d, 0) for d in delta], 14, 1 / 14)
    losses = _smooth([None] + [max(-d, 0) for d in delta], 14, 1 / 14)
    ranges = [None] + [_difference(max(b["high"], prev), min(b["low"], prev)) for b, prev in zip(bars[1:], closes)]
    atr = _smooth(ranges, 14, 1 / 14)
    macd = [
        a - b if b is not None else None for a, b in zip(_smooth(closes, 12, 2 / 13), _smooth(closes, 26, 2 / 27))
    ]
    signal = _smooth(macd, 9, 2 / 10)
    rows = []
    for i, bar in enumerate(bars):
        upper = lower = support = resistance = relative = None
        if i >= 19:
            window = closes[i - 19 : i + 1]
            center = fmean(window)
            width = 2 * sqrt(fsum((v - center) ** 2 for v in window) / 20)
            upper, lower = center + width, center - width
        if i >= 20:
            prior = bars[i - 20 : i]
            support = min(b["low"] for b in prior)
            resistance = max(b["high"] for b in prior)
            volumes = [b.get("volume") for b in prior]
            if bar.get("volume") and all(volumes):
                relative = bar["volume"] / fmean(volumes)
        rsi = None
        if gains[i] is not None and (gains[i] or losses[i]):
            rsi = 100 * gains[i] / (gains[i] + losses[i])
        rows.append(
            dict(
                bar,
                sma10=fmean(closes[i - 9 : i + 1]) if i >= 9 else None,
                sma30=fmean(closes[i - 29 : i + 1]) if i >= 29 else None,
                upper=upper,
                lower=lower,
                support=support,
                resistance=resistance,
                macd=macd[i],
                signal=signal[i],
                rsi14=rsi,
                atr14=atr[i],
                true_range=ranges[i],
                relative_volume=relative,
            )
        )
    return rows


def chart_trends(rows):
    """Enrich a single uninterrupted provider run without changing study inputs."""
    totals = {50: Decimal(0), 200: Decimal(0)}
    closes, series, events = [], [], []
    previous = None
    for index, row in enumerate(rows):
        closes.append(Decimal(str(row["close"])))
        point = row.copy()
        for period in totals:
            totals[period] += closes[-1]
            if index >= period:
                totals[period] -= closes[index - period]
            point[f"sma{period}"] = float(totals[period] / period) if index + 1 >= period else None
        series.append(point)
        if index < 199:
            continue
        # Compare the sums at a common denominator before rounding for display.
        difference = 4 * totals[50] - totals[200]
        if previous is not None and (previous <= 0 < difference or previous >= 0 > difference):
            rising = difference > 0
            events.append(dict(
                rule="golden_cross" if rising else "death_cross",
                direction="up" if rising else "down", status="observed",
                date=row["date"], anchor=row["date"], status_date=row["date"],
                price=row["close"], value=point["sma50"], reference=point["sma200"],
            ))
        previous = difference
    return series, events


def pattern_events(rows, *, chart=False):
    """Return the history as known at the cutoff, retaining each original confirmation."""
    events, active, pending = [], [], []
    pivots = {}
    for i, row in enumerate(rows):
        day, close = row["date"], row["close"]
        prev = rows[i - 1] if i else None

        def emit(rule, direction, level, value, reference, *, wait=False, anchor=None, stop=None, index=i):
            row = rows[index]
            day, close = row["date"], row["close"]
            if stop is None and direction:
                stop = row["low" if direction == 1 else "high"]
            event = {
                "rule": rule,
                "direction": {1: "up", -1: "down", 0: "neutral"}[direction],
                "date": day,
                "anchor": anchor or day,
                "price": close,
                "level": level,
                "invalidation": stop,
                "value": value,
                "reference": reference,
                "confirmed_on": None if wait else day,
                "status_date": day,
                "status": "developing" if wait else "confirmed",
            }
            if chart and rule in ("engulfing_up", "engulfing_down"):
                event["shape"] = {"candles": [event["anchor"], day], "guides": []}
            if chart and rule == "hammer":
                event["shape"] = {"candles": [event["anchor"]], "guides": []}
            events.append(event)
            (pending if wait else active).append((index, direction, event))

        for collection in (active, pending):
            for item in collection.copy():
                start, sign, event = item
                if sign and sign * (close - event["invalidation"]) < 0:
                    event.update(status="failed", status_date=day)
                elif collection is pending and sign * (close - event["level"]) > 0:
                    event.update(date=day, confirmed_on=day, status_date=day, status="confirmed", price=close)
                    active.append((i, sign, event))
                elif i - start >= 5:
                    event.update(status="expired", status_date=day)
                else:
                    continue
                collection.remove(item)

        if not prev:
            continue
        for sign, field, rule in ((1, "resistance", "breakout"), (-1, "support", "breakdown")):
            level = row[field]
            if level is not None and sign * (close - level) > 0:
                emit(rule, sign, level, close, level, stop=level)
        for key, other, up, down in (
            ("sma10", "sma30", "sma_up", "sma_down"),
            ("macd", "signal", "macd_up", "macd_down"),
        ):
            if prev[other] is not None:
                if prev[key] <= prev[other] and row[key] > row[other]:
                    emit(up, 1, close, row[key], row[other])
                if prev[key] >= prev[other] and row[key] < row[other]:
                    emit(down, -1, close, row[key], row[other])
        if None not in (prev["rsi14"], row["rsi14"]):
            if prev["rsi14"] < 30 <= row["rsi14"]:
                emit("rsi_recovery", 1, close, row["rsi14"], 30)
            if prev["rsi14"] > 70 >= row["rsi14"]:
                emit("rsi_reversal", -1, close, row["rsi14"], 70)
        if prev["upper"] is not None:
            if prev["close"] <= prev["upper"] and close > row["upper"]:
                emit("band_up", 1, row["upper"], close, row["upper"], stop=row["upper"])
            if prev["close"] >= prev["lower"] and close < row["lower"]:
                emit("band_down", -1, row["lower"], close, row["lower"], stop=row["lower"])
        if (row["relative_volume"] or 0) >= 1.5:
            emit("volume_spike", 0, None, row["relative_volume"], 1.5)
        if prev["atr14"] and row["true_range"] >= 2 * prev["atr14"]:
            emit("atr_spike", 0, None, row["true_range"], 2 * prev["atr14"])

        opening = row["open"]
        if close > opening and prev["open"] > prev["close"] and opening <= prev["close"] and close > prev["open"]:
            emit("engulfing_up", 1, prev["open"], close, prev["open"], anchor=prev["date"])
        if close < opening and prev["open"] < prev["close"] and opening >= prev["close"] and close < prev["open"]:
            emit("engulfing_down", -1, prev["open"], close, prev["open"], anchor=prev["date"])
        body = abs(_difference(close, opening))
        wick = _difference(min(opening, close), row["low"])
        if (
            i >= 3
            and rows[i - 3]["close"] > rows[i - 2]["close"] > prev["close"]
            and body
            and wick >= 2 * body
            and _difference(row["high"], max(opening, close)) <= body
        ):
            emit("hammer", 1, row["high"], wick, 2 * body, wait=True)

        # Two right-hand observations must already exist. Never plot on the pivot itself.
        if i < 4:
            continue
        j = i - 2
        pivot = rows[j]
        for sign, key, opposite, shape, divergence in (
            (1, "low", "high", "double_bottom", "divergence_up"),
            (-1, "high", "low", "double_top", "divergence_down"),
        ):
            if any(sign * (b[key] - pivot[key]) <= 0 for b in rows[j - 2 : j] + rows[j + 1 : i + 1]):
                continue
            k = pivots.get(key)
            pivots[key] = j
            if k is None or not 4 <= j - k <= 40:
                continue
            first = rows[k]
            if (
                None not in (first["rsi14"], pivot["rsi14"])
                and sign * (pivot[key] - first[key]) < 0
                and sign * (pivot["rsi14"] - first["rsi14"]) > 0
            ):
                level = pivot[opposite]
                emit(
                    divergence,
                    sign,
                    level,
                    pivot["rsi14"],
                    first["rsi14"],
                    anchor=pivot["date"],
                    stop=pivot[key],
                    wait=sign * (close - level) <= 0,
                )
            if (
                k >= 3
                and abs(_difference(pivot[key], first[key])) <= float(Decimal(str(first[key])) / 100)
                and all(sign * (rows[n]["close"] - rows[n - 1]["close"]) < 0 for n in range(k - 2, k + 1))
            ):
                neck = (max if sign == 1 else min)(b[opposite] for b in rows[k + 1 : j])
                stop = (min if sign == 1 else max)(pivot[key], first[key])
                emit(
                    shape,
                    sign,
                    neck,
                    pivot[key],
                    first[key],
                    anchor=pivot["date"],
                    stop=stop,
                    wait=sign * (close - neck) <= 0,
                )
                if chart:
                    middle = next(b for b in rows[k + 1 : j] if b[opposite] == neck)
                    events[-1]["shape"] = {
                        "path": [[first["date"], first[key]], [middle["date"], neck], [pivot["date"], pivot[key]]],
                        "guides": [[[first["date"], neck]]],
                    }
    if chart:
        # The final marker date may move from recognition to confirmation.
        for event in events:
            if event["rule"] in ("double_top", "double_bottom"):
                event["shape"]["guides"][0].append([event["date"], event["level"]])
                if event["confirmed_on"]:
                    event["shape"]["path"].append([event["date"], event["price"]])
    return sorted(events, key=lambda item: item["date"])


def alert_values(series, markers):
    """Missing inputs must never satisfy even an equality-to-zero condition."""
    if not series:
        return {}
    last = series[-1]
    hits = {event["rule"] for event in markers if event["confirmed_on"] == last["date"]}
    minimum = {
        "breakout": 21,
        "breakdown": 21,
        "sma_up": 31,
        "sma_down": 31,
        "macd_up": 35,
        "macd_down": 35,
        "band_up": 21,
        "band_down": 21,
        "atr_spike": 16,
        "volume_spike": 21,
        "hammer": 5,
        "double_top": 10,
        "double_bottom": 10,
        "divergence_up": 21,
        "divergence_down": 21,
    }
    result = {}
    for name in RULES:
        if len(series) < minimum.get(name, 2):
            continue
        if name == "volume_spike" and last["relative_volume"] is None:
            continue
        if name == "atr_spike" and not series[-2]["atr14"]:
            continue
        if name.startswith("rsi_") and None in (last["rsi14"], series[-2]["rsi14"]):
            continue
        if name.startswith("divergence_") and last["rsi14"] is None:
            continue
        result["technical_" + name] = int(name in hits)
    return result
