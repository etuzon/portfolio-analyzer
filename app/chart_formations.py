"""Chart-only pattern evidence for a single verified, uninterrupted daily run.

The swing and size limits are explicit recognition heuristics. They have no
role in portfolio alerts, the historical study, or its input fingerprint.
"""

from __future__ import annotations

from decimal import Decimal


def _pivots(rows):
    """Yield strict alternating extrema once two right-hand bars are known."""
    swings = []
    for i in range(2, len(rows) - 2):
        others = rows[i - 2 : i] + rows[i + 1 : i + 3]
        high = all(rows[i]["high"] > r["high"] for r in others)
        low = all(rows[i]["low"] < r["low"] for r in others)
        if high and low:
            swings.clear()  # Daily bars cannot establish intraday order.
        if high == low:
            continue
        field = "high" if high else "low"
        if swings and swings[-1][1] == field:
            old = rows[swings[-1][0]][field]
            stronger = rows[i][field] > old if high else rows[i][field] < old
            if not stronger:
                continue
            swings.pop()
        swings.append((i, field))
        swings = swings[-5:]
        yield swings.copy()


def _line(a, b, i):
    """Project between two (session index, decimal price) anchors."""
    return a[1] + (b[1] - a[1]) * (i - a[0]) / (b[0] - a[0])


def _event(rows, rule, direction, i, anchor, stop, level, path=(), guides=()):
    day = rows[i]["date"]

    def dated(line):
        return [[rows[j]["date"], float(y)] for j, y in line]

    result = dict(
        rule=rule,
        direction="up" if direction > 0 else "down",
        date=day,
        price=rows[i]["close"],
        anchor=rows[anchor]["date"],
        level=float(level),
        confirmed_on=day,
        status_date=day,
        status="confirmed",
        invalidation=float(stop),
        shape={"path": dated(path), "guides": [dated(line) for line in guides]},
    )
    for j in range(i + 1, min(i + 6, len(rows))):
        if direction * (rows[j]["close"] - float(stop)) < 0:
            result.update(status="failed", status_date=rows[j]["date"])
            break
        if j == i + 5:
            result.update(status="expired", status_date=rows[j]["date"])
    return result


def _shoulders(rows, swings):
    if len(swings) != 5:
        return
    sign = 1 if swings[0][1] == "low" else -1
    rule = "inverse_head_shoulders" if sign == 1 else "head_shoulders"
    points = [(j, Decimal(str(rows[j][field]))) for j, field in swings]
    (left, first), a, (center, head), b, (right, last) = points
    if not (left >= 3 and 4 <= center - left <= 40 and 4 <= right - center <= 40):
        return
    if not all(sign * (rows[j]["close"] - rows[j - 1]["close"]) < 0 for j in range(left - 2, left + 1)):
        return
    if abs(first - last) * 100 > first * 3 or any(sign * (v - head) * 100 < v * 2 for v in (first, last)):
        return
    if any(sign * (neck - v) <= 0 for neck in (a[1], b[1]) for v in (first, last)):
        return
    if sign * (_line(a, b, right) - last) <= 0:
        return
    for i in range(b[0] + 1, min(right + 8, len(rows))):
        close = Decimal(str(rows[i]["close"]))
        neck = _line(a, b, i)
        if sign * (close - last) < 0 or neck <= 0 or sign * (neck - last) <= 0:
            return
        if sign * (close - neck) > 0:
            if i >= right + 2:
                yield _event(rows, rule, sign, i, right, last, neck, [*points, (i, close)], [[a, b, (i, neck)]])
            return


def _channel(rows, swings):
    """Two touches of each boundary, checked at common trading-session indices."""
    if len(swings) < 4:
        return
    pivots = swings[-4:]
    points = [(j, Decimal(str(rows[j][key]))) for j, key in pivots]
    highs, lows = points[::2], points[1::2]
    if pivots[0][1] == "low":
        highs, lows = lows, highs
    first, last = points[0][0], points[-1][0]
    if not 6 <= last - first <= 60:
        return
    high_move = (highs[1][1] - highs[0][1]) * 100
    low_move = (lows[1][1] - lows[0][1]) * 100
    if abs(high_move) <= highs[0][1] and low_move > lows[0][1]:
        rule, sign = "ascending_triangle", 1
        ceiling = max(p for _, p in highs)
        highs = [(j, ceiling) for j, _ in highs]
    elif abs(low_move) <= lows[0][1] and high_move < -highs[0][1]:
        rule, sign = "descending_triangle", -1
        floor = min(p for _, p in lows)
        lows = [(j, floor) for j, _ in lows]
    elif high_move > highs[0][1] and low_move > lows[0][1]:
        rule, sign = "rising_wedge", -1
    elif high_move < -highs[0][1] and low_move < -lows[0][1]:
        rule, sign = "falling_wedge", 1
    else:
        return
    if rule.endswith("_wedge"):
        width = _line(*highs, first) - _line(*lows, first)
        remaining = _line(*highs, last) - _line(*lows, last)
        if remaining * 5 > width * 4:
            return
    for i in range(first, min(last + 8, len(rows))):
        top, bottom = _line(*highs, i), _line(*lows, i)
        if bottom <= 0 or top <= bottom:
            return
        close = Decimal(str(rows[i]["close"]))
        if bottom <= close <= top:
            continue
        # An earlier close outside either boundary consumes the setup.
        if i >= last + 2 and (close > top) == (sign > 0):
            guides = [[line[0], line[1], (i, _line(*line, i))] for line in (highs, lows)]
            stop = lows[-1][1] if sign > 0 else highs[-1][1]
            if sign * (close - stop) < 0:
                return
            yield _event(
                rows, rule, sign, i, last, stop, top if sign > 0 else bottom, [*points, (i, close)], guides
            )
        return


def _flags(rows):
    # A fixed five-session impulse and five-session consolidation keep the
    # window independent of where a later breakout happens.
    for i in range(11, len(rows)):
        start, peak, first, last = i - 11, i - 6, i - 5, i - 1
        base = Decimal(str(rows[start]["close"]))
        tip = Decimal(str(rows[peak]["close"]))
        if abs(tip - base) * 100 < base * 5:
            continue
        sign, rule = (1, "bull_flag") if tip > base else (-1, "bear_flag")
        if sum(sign * (rows[j]["close"] - rows[j - 1]["close"]) > 0 for j in range(start + 1, peak + 1)) < 4:
            continue
        if any(sign * (r["close"] - rows[peak]["close"]) > 0 for r in rows[start:peak]):
            continue
        channel = rows[first:i]
        if any(sign * (r["close"] - rows[peak]["close"]) >= 0 for r in channel):
            continue
        highs, lows = [[(j, Decimal(str(rows[j][key]))) for j in (first, last)] for key in ("high", "low")]
        fall, dip = (sign * (line[0][1] - line[1][1]) for line in (highs, lows))
        if min(fall, dip) <= 0 or min(fall, dip) * 4 < max(fall, dip) * 3:
            continue
        stop = min(r["low"] for r in channel) if sign > 0 else max(r["high"] for r in channel)
        if sign * (tip - Decimal(str(stop))) * 2 > abs(tip - base):
            continue
        if any(
            not _line(*lows, j) <= Decimal(str(rows[j]["close"])) <= _line(*highs, j) for j in range(first, i)
        ):
            continue
        top, bottom = _line(*highs, i), _line(*lows, i)
        close = Decimal(str(rows[i]["close"]))
        level = top if sign > 0 else bottom
        if (
            bottom <= 0
            or bottom >= top
            or sign * (close - level) <= 0
            or sign * (close - Decimal(str(stop))) < 0
        ):
            continue
        yield _event(
            rows,
            rule,
            sign,
            i,
            peak,
            stop,
            level,
            [(start, base), (peak, tip)],
            [[*highs, (i, top)], [*lows, (i, bottom)]],
        )


def _candle_event(rows, rule, sign, i, start, end, stop, level):
    result = _event(rows, rule, sign, i, start, stop, level)
    result["shape"] = {"candles": [r["date"] for r in rows[start : end + 1]], "guides": []}
    return result


def _candles(rows):
    for i, row in enumerate(rows):
        opening, high, low, close = (Decimal(str(row[k])) for k in ("open", "high", "low", "close"))
        body, span = abs(close - opening), high - low
        if span > 0 and body * 10 <= span:
            day = row["date"]
            yield dict(
                rule="doji",
                direction="neutral",
                status="observed",
                date=day,
                anchor=day,
                price=row["close"],
                status_date=day,
                confirmed_on=None,
                level=None,
                shape={"candles": [day], "guides": []},
            )
        if i < 3 or not rows[i - 3]["close"] < rows[i - 2]["close"] < rows[i - 1]["close"] or body * 10 <= span:
            continue
        upper = high - max(close, opening)
        lower = min(close, opening) - low
        if upper >= 2 * body and lower <= body:
            rule = "shooting_star"
        elif lower >= 2 * body and upper <= body:
            rule = "hanging_man"
        else:
            continue
        for j in range(i + 1, min(i + 6, len(rows))):
            if rows[j]["close"] > row["high"]:
                break
            if rows[j]["close"] < row["low"]:
                yield _candle_event(rows, rule, -1, j, i, i, high, low)
                break


def _sequences(rows):
    for i in range(5, len(rows)):
        start = i - 2
        a, b, c = [r["close"] for r in rows[i - 5 : start]]
        if a > b > c:
            sign = 1
        elif a < b < c:
            sign = -1
        else:
            continue
        triple = rows[start : i + 1]
        quotes = [tuple(Decimal(str(row[k])) for k in ("open", "high", "low", "close")) for row in triple]
        # Reflect declining signals to use the same strict gap and midpoint comparisons.
        if sign < 0:
            quotes = [(-o, -l, -h, -close) for o, h, l, close in quotes]
        (o1, h1, l1, c1), (o2, h2, l2, c2), (o3, h3, l3, c3) = quotes
        if (
            o1 < o2 < c1 < c2 < c3
            and o2 < o3 < c2
            and all((c - o) * 5 >= (h - l) * 3 and (h - c) * 5 <= h - l for o, h, l, c in quotes)
        ):
            rule = "three_white_soldiers" if sign > 0 else "three_black_crows"
            yield _candle_event(rows, rule, sign, i, start, i, sign * min(l1, l2, l3), sign * c2)
        midpoint = (o1 + c1) / 2
        if (
            c1 < sign * Decimal(str(c))
            and (o1 - c1) * 5 >= (h1 - l1) * 3
            and (c3 - o3) * 5 >= (h3 - l3) * 3
            and abs(o2 - c2) * 3 <= o1 - c1
            and max(o2, c2) < min(c1, o3)
            and c3 > midpoint
        ):
            rule = "morning_star" if sign > 0 else "evening_star"
            yield _candle_event(rows, rule, sign, i, start, i, sign * min(l1, l2, l3), sign * midpoint)


def chart_formations(rows):
    events = list(_flags(rows))
    events.extend(_candles(rows))
    events.extend(_sequences(rows))
    # Overlapping pivot windows can describe the same break. Independent
    # candles, however, can each be confirmed by the same later close.
    pivots = {}
    for swings in _pivots(rows):
        for detector in (_shoulders, _channel):
            for event in detector(rows, swings):
                pivots[event["date"], event["rule"]] = event
    events.extend(pivots.values())
    return sorted(events, key=lambda item: item["date"])
