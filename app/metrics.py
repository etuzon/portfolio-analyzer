from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
from dataclasses import asdict
from datetime import date, timedelta
from decimal import Decimal
from math import isfinite
from statistics import mean
from typing import Any, NamedTuple

from .models import Holding, Ohlcv, SymbolAnalysis, Trend
from .providers import MarketDataHub


PERIODS = {
    "1m": 31,
    "6m": 183,
    "1y": 366,
    "3y": 366 * 3,
    "5y": 366 * 5,
}

CONFIRMED_BREAKOUT_RELATIVE_VOLUME = 1.5


def analyze_holding(holding: Holding, hub: MarketDataHub) -> SymbolAnalysis:
    today = date.today()
    provider_context = {
        "secondary_symbol": holding.secondary_symbol,
        "stock_market": holding.stock_market,
    }
    prices, price_status = hub.prices(
        holding.symbol,
        today - timedelta(days=PERIODS["5y"]),
        today,
        **provider_context,
    )
    fundamentals, fundamental_status = hub.fundamentals(holding.symbol, **provider_context)
    dividends, dividend_status = hub.dividends(holding.symbol, **provider_context)
    profile, profile_status = hub.profile(holding.symbol, **provider_context)

    if profile.get("name") and (not holding.name or holding.name.upper() == holding.symbol.upper()):
        holding.name = str(profile.get("name") or holding.name)
    if profile.get("sector") and not holding.sector:
        holding.sector = str(profile.get("sector") or "")
    industry = profile.get("industry") or holding.industry or holding.sector or ""
    if industry:
        holding.industry = str(industry)
    if profile.get("exchange") and not holding.stock_market:
        holding.stock_market = str(profile.get("exchange") or "")
    market_cap = profile.get("market_cap")
    if not market_cap and profile.get("shares_outstanding") and prices:
        market_cap = float(profile["shares_outstanding"]) * prices[-1].adjusted_close
    reports = _annual_reports(fundamentals)
    missing = []

    price_ranges = price_range_metrics(prices)
    if not prices:
        missing.append("price history")

    income = trend_from_reports(reports, ["totalRevenue", "revenue"], "income")
    profit = trend_from_reports(reports, ["netIncome", "net_income"], "profit")
    dividend = dividend_trend(dividends)
    profit_market_cap = profit_market_cap_trend(reports, market_cap)

    for label, trend in [("income", income), ("profit", profit), ("dividend", dividend), ("profit/market cap", profit_market_cap)]:
        if trend.state == "missing":
            missing.append(label)
    if not industry:
        missing.append("industry")

    ma_metrics = moving_averages(prices)
    level_metrics = support_resistance(prices)
    volume = volume_metrics(prices)
    return SymbolAnalysis(
        holding=holding,
        provider_status={
            **_status_group("prices", price_status),
            **_status_group("fundamentals", fundamental_status),
            **_status_group("dividends", dividend_status),
            **_status_group("profile", profile_status),
        },
        price_ranges=price_ranges,
        moving_averages=ma_metrics,
        support_resistance=level_metrics,
        volume=volume,
        income_trend=income,
        profit_trend=profit,
        dividend_trend=dividend,
        profit_market_cap_trend=profit_market_cap,
        industry=industry,
        missing=missing,
        exchange=str(profile.get("exchange") or "").strip(),
        market_cap=market_cap,
        technical_signals=technical_signals(ma_metrics, level_metrics, volume),
    )


def price_range_metrics(prices: list[Ohlcv]) -> dict[str, dict]:
    today = date.today()
    out = {}
    for label, days in PERIODS.items():
        period_start = today - timedelta(days=days)
        subset = [row for row in prices if row.date >= period_start]
        if not subset:
            out[label] = {"state": "missing", "message": "No price data"}
            continue
        high = max(subset, key=lambda row: row.high)
        low = min(subset, key=lambda row: row.low)
        current = subset[-1].adjusted_close
        oldest = subset[0].date
        grace_days = min(45, max(7, int(days * 0.1)))
        state = "partial" if oldest > period_start + timedelta(days=grace_days) else "ok"
        out[label] = {
            "state": state,
            "high": high.high,
            "high_date": high.date.isoformat(),
            "min": low.low,
            "min_date": low.date.isoformat(),
            "current": current,
            "current_close": subset[-1].close,
            "current_date": subset[-1].date.isoformat(),
            "percent_from_high": percent(current, high.high),
            "percent_from_min": percent(current, low.low),
            "message": f"Only from {oldest.isoformat()}" if state == "partial" else "",
        }
    return out


def moving_averages(prices: list[Ohlcv]) -> dict[str, dict]:
    out = {}
    closes = [row.adjusted_close for row in prices]
    current = closes[-1] if closes else None
    for window in [7, 10, 15, 30]:
        if len(closes) < window:
            out[str(window)] = {"state": "missing", "message": f"Need {window} prices"}
            continue
        value = mean(closes[-window:])
        previous = mean(closes[-window - 1 : -1]) if len(closes) > window else value
        out[str(window)] = {
            "state": "ok",
            "value": value,
            "price_vs_ma_percent": percent(current, value),
            "direction": direction(value, previous),
            "slope_percent": percent(value, previous),
        }
    return out


def volume_metrics(prices: list[Ohlcv]) -> dict:
    if not prices:
        return {"state": "missing", "message": "No volume data"}
    latest = prices[-1].volume
    avg20 = mean([row.volume for row in prices[-20:]]) if len(prices) >= 20 else None
    avg90 = mean([row.volume for row in prices[-90:]]) if len(prices) >= 90 else None
    return {
        "state": "ok" if avg20 else "partial",
        "latest": latest,
        "average_20d": avg20,
        "average_90d": avg90,
        "relative_20d": latest / avg20 if avg20 else None,
        "direction": direction(avg20, avg90) if avg20 and avg90 else "missing",
    }


class _Swing(NamedTuple):
    start: int
    end: int
    price: float
    volume: float
    day: date
    kind: str


def _valid_price(value):
    return type(value) in (int, float) and isfinite(value) and value > 0


def _level_bar(row: Ohlcv, adjusted: bool):
    """Keep malformed sessions in place so pivots cannot bridge a data gap."""
    close = row.adjusted_close if adjusted else row.close
    if not all(_valid_price(v) for v in (row.low, row.high, row.open, row.close, close)):
        return None
    if not (row.low <= row.close <= row.high and row.low <= row.open <= row.high):
        return None
    low, high = row.low, row.high
    if close != row.close:
        # Decimal input arithmetic keeps exact touches equal (e.g. 110 × 50 / 100).
        target, source = Decimal(str(close)), Decimal(str(row.close))
        low = float(Decimal(str(low)) * target / source)
        high = float(Decimal(str(high)) * target / source)
    if not (_valid_price(low) and _valid_price(high)):
        return None
    volume = row.volume if _valid_price(row.volume) else 0
    return low, high, volume


def _pivots(rows, adjusted, *, close_only=False):
    if close_only:
        bars = [(r.adjusted_close, r.adjusted_close, r.volume if _valid_price(r.volume) else 0)
                if _valid_price(r.adjusted_close) else None for r in rows]
    else:
        bars = [_level_bar(row, adjusted) for row in rows]
    swings = []
    # A flat shelf needs a genuine turn on both sides. Count its last day once.
    for column, kind in enumerate(("low", "high")):
        start = 0
        for i in range(len(bars) - 2):
            if bars[i] is None:
                continue
            value = bars[i][column]
            if i == 0 or bars[i-1] is None or bars[i-1][column] != value:
                start = i
            if start < 2 or bars[i+1] is None or bars[i+1][column] == value:
                continue
            neighbors = bars[start-2:start] + bars[i+1:i+3]
            if None in neighbors:
                continue
            edge = min if kind == "low" else max
            boundary = edge(bar[column] for bar in neighbors)
            if (value < boundary if kind == "low" else value > boundary):
                swings.append(_Swing(start, i, value, bars[i][2], rows[i].date, kind))
    swings.sort(key=lambda p: p.end)
    return swings


def _level_clusters(swings, tolerance):
    """Classify each group as a whole so touching its mean never splits it."""
    clusters = []
    for swing in swings:
        price, volume, day = swing.price, swing.volume, swing.day
        for cluster in clusters:
            if abs(cluster["price"] - price) <= tolerance:
                cluster["kinds"].add(swing.kind)
                if day != cluster["date"]:
                    cluster["touches"] += 1
                    cluster["total"] += Decimal(str(price))
                    cluster["price"] = float(cluster["total"] / cluster["touches"])
                    cluster["volume"] += volume
                    cluster["date"] = day
                break
        else:
            clusters.append(dict(price=price, total=Decimal(str(price)), touches=1, volume=volume,
                                 date=day, kinds={swing.kind}))
    return clusters


def _ranked_level(clusters, reference):
    if not clusters:
        return None
    best = max(clusters, key=lambda c: (c["touches"], c["volume"], c["date"], -abs(c["price"] - reference)))
    return dict(price=best["price"], touches=best["touches"], date=best["date"].isoformat(),
                confidence="high" if best["touches"] >= 3 else "medium")


def _chart_evidence_start(rows, closes, adjusted):
    """Do not carry tests across gaps, invalid closes or raw split discontinuities."""
    start = 0
    last_factor = None
    for i, (bar, close) in enumerate(zip(rows, closes)):
        if i and (bar.date - rows[i-1].date).days > 7:
            start = i
        if not _valid_price(close):
            start = i + 1
            last_factor = None
            continue
        if not adjusted and _valid_price(bar.adjusted_close):
            factor = bar.adjusted_close / close
            if last_factor and not 0.8 <= factor / last_factor <= 1.25:
                start = i
            last_factor = factor
    return start


def _chart_reactions(zone, closes, reset, support):
    """Descriptive, independent historical tests of a single confirmed zone."""
    low, high = min(p.price for p in zone), max(p.price for p in zone)
    target = float(Decimal(str(high if support else low)) * Decimal("1.02" if support else "0.98"))
    boundary = low if support else high
    first = min(p.start for p in zone)
    for i in range(len(closes)-1, max(first, reset)-1, -1):
        if (closes[i] < boundary if support else closes[i] > boundary):
            first = i + 1
            break
    # Work backwards so overlapping swings cannot hide the most recent test.
    tests, reactions = [], []
    for p in sorted(zone, key=lambda p: p.end, reverse=True):
        if p.start < max(first, reset + 2) or p.end + 5 >= len(closes):
            continue
        if tests and tests[-1].end - p.end < 10:
            continue
        tests.append(p)
        follow = closes[p.end+1:p.end+6]
        if (max(follow) >= target if support else min(follow) <= target):
            reactions.append(p)
    recent = len(closes) - 1 - 63
    strength = "unproven"
    if len(tests) >= 2 and tests[0].end >= recent:
        if 3 * len(reactions) < 2 * len(tests):
            strength = "weak"
        elif reactions[0].end >= recent:
            strength = "strong" if len(reactions) >= 3 else "tested"
    return {"strength": strength, "tests": len(tests), "reactions": len(reactions),
            "zone_low": low, "zone_high": high,
            "last_reaction": reactions[0].day.isoformat() if reactions else None}


def _chart_levels(swings, current, kind, closes, reset):
    """Choose actual turns near the close, within the range and at its outer edge."""
    support = kind == "low"
    turns = sorted((p for p in swings if p.kind == kind and
                    (p.price < current if support else p.price > current)),
                   key=lambda p: p.price, reverse=support)
    # Bound the entire price spread of each zone. Successive nearby prices
    # must not chain together into a single broad band.
    zones = []
    for p in turns:
        price = Decimal(str(p.price))
        if zones:
            edge = Decimal(str(zones[-1][0].price))
            if max(edge, price) <= min(edge, price) * Decimal("1.01"):
                zones[-1].append(p)
                continue
        zones.append([p])

    def representative(zone):
        center = sum(Decimal(str(p.price)) for p in zone) / len(zone)
        return min(zone, key=lambda p: (abs(Decimal(str(p.price)) - center), -p.end))

    def anchor(zone):
        if len(zones) > 1 and zone is zones[-1]:
            return max(zone, key=lambda p: (abs(p.price - current), p.end))
        return representative(zone)

    levels = []
    for zone in zones:
        point = anchor(zone)
        evidence = _chart_reactions(zone, closes, reset, support)
        levels.append(dict(price=point.price, date=point.day.isoformat(), touches=len(zone),
                           confidence="high" if evidence["strength"] == "strong" else "medium",
                           **evidence))
    if len(levels) <= 3:
        return levels, []

    near, far = levels[0]["price"], levels[-1]["price"]

    def interior_rank(i):
        level = levels[i]
        separation = min(abs(level["price"] - near), abs(level["price"] - far))
        return (level["strength"] == "strong", separation >= abs(far - near) / 4,
                level["reactions"], level["touches"], sum(p.volume for p in zones[i]),
                max(p.end for p in zones[i]), separation)

    middle = max(range(1, len(levels) - 1), key=interior_rank)
    selected = [0, middle, len(levels) - 1]
    # Keep the default anchors stable. Fill the expanded view with distinct
    # prices, preferring additional strong zones and then the widest gaps.
    remaining = set(range(len(levels))) - set(selected)
    for _ in range(min(2, len(remaining))):
        def extra_rank(i):
            spacing = min(abs(levels[i]["price"] - levels[j]["price"]) for j in selected)
            return (levels[i]["strength"] == "strong", spacing, levels[i]["touches"], -i)
        extra = max(remaining, key=extra_rank)
        selected.append(extra)
        remaining.remove(extra)
    return [levels[i] for i in selected[:3]], [levels[i] for i in selected[3:]]


def chart_period_start(period: str, today: date) -> date:
    if period == "max":
        return date(1970, 1, 1)
    if period in ("1m", "6m"):
        return today - timedelta(days=PERIODS[period])
    year = today.year - {"3y": 3, "5y": 5}.get(period, 1)
    try:
        return today.replace(year=year)
    except ValueError:  # Leap day
        return date(year, 2, 28)


def support_resistance(prices: list[Ohlcv], *, adjusted: bool = True, chart: bool = False) -> dict[str, dict]:
    """Current chart levels and independently frozen thresholds for the last price move."""
    today = date.today()
    by_date = {row.date: row for row in prices if row.date <= today}
    days = sorted(by_date)
    rows = [by_date[d] for d in days]
    closes = [r.adjusted_close if adjusted else r.close for r in rows]
    swings = _pivots(rows, adjusted, close_only=chart and adjusted)
    if chart:
        reset = _chart_evidence_start(rows, closes, adjusted)
    out = {}
    for label, length in PERIODS.items():
        start = bisect_left(days, chart_period_start(label, today) if chart else today - timedelta(days=length))
        if len(rows) - start < 10 or not _valid_price(closes[-1]):
            out[label] = {"state": "missing", "message": "Not enough price data"}
            continue
        current = closes[-1]
        previous = closes[-2] if _valid_price(closes[-2]) else None
        turns = [p for p in swings if p.start >= start + 2]
        if chart:
            floors, extra_floors = _chart_levels(turns, current, "low", closes, reset)
            ceilings, extra_ceilings = _chart_levels(turns, current, "high", closes, reset)
            out[label] = {
                "state": "ok", "current_price": current, "previous_price": previous,
                "basis": "adjusted_close" if adjusted else "close",
                "support": floors[0] if floors else None, "resistance": ceilings[0] if ceilings else None,
                "support_levels": floors, "resistance_levels": ceilings,
                "extra_support_levels": extra_floors, "extra_resistance_levels": extra_ceilings,
                "method": "confirmed troughs below and peaks above the latest close",
            }
            continue
        tolerance = mean(v for v in closes[start:] if _valid_price(v)) * 0.015
        active = _level_clusters(turns, tolerance)
        support = _ranked_level([c for c in active if c["price"] < current], current)
        resistance = _ranked_level([c for c in active if c["price"] > current], current)

        # A crossing can invalidate the line it crossed. Exclude the latest bar
        # from pivot confirmation, clustering, volume and the prior window.
        prior_support = prior_resistance = reclaimed_support = rejected_resistance = None
        prior_start = bisect_left(days, days[-2] - timedelta(days=length))
        if adjusted and previous is not None and len(rows) - 1 - prior_start >= 10:
            prior = [p for p in swings if p.start >= prior_start + 2 and p.end < len(rows) - 3]
            band = mean(v for v in closes[prior_start:-1] if _valid_price(v)) * 0.015
            # Keep a touched level on its approach side through repeated equal
            # closes. A bounce from a floor must not become a ceiling breakout.
            approach = next((closes[i] for i in range(len(rows)-3, prior_start-1, -1)
                             if closes[i] != previous), None)
            from_above = _valid_price(approach) and approach > previous
            from_below = _valid_price(approach) and approach < previous
            groups = _level_clusters(prior, band)
            floors = [c for c in groups if c["price"] < previous or (c["price"] == previous and from_above)]
            ceilings = [c for c in groups if c["price"] > previous or (c["price"] == previous and from_below)]
            prior_support = _ranked_level(floors, previous)
            prior_resistance = _ranked_level(ceilings, previous)
            # Reverse crossings refer to a former low overhead or high below.
            reclaimed_support = _ranked_level([c for c in ceilings if "low" in c["kinds"]], previous)
            rejected_resistance = _ranked_level([c for c in floors if "high" in c["kinds"]], previous)
        out[label] = {
            "state": "ok", "support": support, "resistance": resistance,
            "current_price": current, "previous_price": previous,
            "basis": "adjusted_close" if adjusted else "close",
            "method": "confirmed swings ranked by touches, volume and recency",
        }
        if adjusted:
            out[label].update(previous_support=prior_support, previous_resistance=prior_resistance,
                              reclaimed_support=reclaimed_support, rejected_resistance=rejected_resistance)
    return out


def confirmed_breakout_signal(one_year: dict, ma30: dict, volume: dict) -> dict:
    """Return a deterministic resistance-breakout confirmation signal.

    The signal is confirmed only when the latest close crosses above the
    estimated one-year resistance, volume is at least 1.5 times its 20-day
    average, and price is above a rising 30-day moving average.
    """
    resistance = _number((one_year.get("previous_resistance", one_year.get("resistance")) or {}).get("price"))
    current = _number(one_year.get("current_price"))
    previous = _number(one_year.get("previous_price"))
    relative_volume = _number(volume.get("relative_20d"))
    ma_value = _number(ma30.get("value"))
    ma_slope = _number(ma30.get("slope_percent"))
    required = {
        "resistance": resistance,
        "current price": current,
        "previous price": previous,
        "20-day relative volume": relative_volume,
        "MA30": ma_value,
        "MA30 slope": ma_slope,
    }
    missing = [label for label, value in required.items() if value is None]
    if one_year.get("state") != "ok" and "one-year support/resistance" not in missing:
        missing.append("one-year support/resistance")
    if ma30.get("state") != "ok" and "MA30" not in missing:
        missing.append("MA30")
    if volume.get("state") not in {"ok", "partial"} and "volume" not in missing:
        missing.append("volume")

    condition_specs = {
        "resistance_breakout": {
            "label": "Price crossed above prior 1Y resistance",
            "met": None if resistance is None or current is None or previous is None else previous <= resistance < current,
            "resistance": resistance,
            "previous_price": previous,
            "current_price": current,
        },
        "relative_volume": {
            "label": "Volume is at least 1.5× its 20D average",
            "met": None if relative_volume is None else relative_volume >= CONFIRMED_BREAKOUT_RELATIVE_VOLUME,
            "value": relative_volume,
            "minimum": CONFIRMED_BREAKOUT_RELATIVE_VOLUME,
        },
        "above_ma30": {
            "label": "Price is above MA30",
            "met": None if current is None or ma_value is None else current > ma_value,
            "current_price": current,
            "ma30": ma_value,
        },
        "rising_ma30": {
            "label": "MA30 is rising",
            "met": None if ma_slope is None else ma_slope > 0,
            "slope_percent": ma_slope,
        },
    }
    met_count = sum(condition["met"] is True for condition in condition_specs.values())
    if missing:
        return {
            "state": "missing",
            "signal": "missing",
            "triggered": False,
            "conditions": condition_specs,
            "score_met": met_count,
            "score_total": len(condition_specs),
            "missing": missing,
            "message": f"Missing {', '.join(missing)}",
        }
    triggered = met_count == len(condition_specs)
    return {
        "state": "ok",
        "signal": "confirmed_breakout" if triggered else "watch",
        "triggered": triggered,
        "conditions": condition_specs,
        "score_met": met_count,
        "score_total": len(condition_specs),
        "missing": [],
        "message": "All four confirmation conditions are met" if triggered else f"{met_count} of {len(condition_specs)} confirmation conditions are met",
    }


def technical_signals(moving_average_metrics: dict, level_metrics: dict, volume: dict) -> dict[str, dict]:
    return {
        "confirmed_breakout": confirmed_breakout_signal(
            level_metrics.get("1y") or {},
            moving_average_metrics.get("30") or {},
            volume,
        )
    }


def trend_from_reports(reports: list[dict[str, Any]], keys: list[str], label: str) -> Trend:
    series = []
    for report in reports:
        value = next((_number(report.get(key)) for key in keys if _number(report.get(key)) is not None), None)
        fiscal_date = report.get("fiscalDateEnding") or report.get("date") or report.get("calendarYear")
        if value is not None and fiscal_date:
            series.append({"date": str(fiscal_date), "value": value})
    series = sorted(series, key=lambda row: row["date"])
    if len(series) < 2:
        return Trend(state="missing", message=f"No {label} trend data", series=series)
    current = series[-1]["value"]
    previous = series[-2]["value"]
    return Trend(state="ok", direction=direction(current, previous), current=current, previous=previous, percent_change=percent(current, previous), series=series)


def dividend_trend(dividends: list[dict[str, Any]]) -> Trend:
    by_year = defaultdict(float)
    for item in dividends:
        if not item.get("date"):
            continue
        by_year[str(item["date"])[:4]] += float(item.get("amount") or 0)
    series = [{"date": year, "value": amount} for year, amount in sorted(by_year.items()) if amount > 0]
    if len(series) < 2:
        return Trend(state="missing", message="No dividend trend data", series=series)
    current = series[-1]["value"]
    previous = series[-2]["value"]
    return Trend(state="ok", direction=direction(current, previous), current=current, previous=previous, percent_change=percent(current, previous), series=series)


def profit_market_cap_trend(reports: list[dict[str, Any]], market_cap: float | None) -> Trend:
    if not market_cap:
        return Trend(state="missing", message="No market cap data")
    trend = trend_from_reports(reports, ["netIncome", "net_income"], "profit/market cap")
    if trend.state != "ok":
        return trend
    series = [{"date": row["date"], "value": row["value"] / market_cap} for row in trend.series]
    current = series[-1]["value"]
    previous = series[-2]["value"]
    return Trend(state="ok", direction=direction(current, previous), current=current, previous=previous, percent_change=percent(current, previous), series=series)


def screen(items: list[SymbolAnalysis], criteria: dict[str, Any]) -> list[SymbolAnalysis]:
    results = []
    for item in items:
        h = item.holding
        text = (criteria.get("query") or "").lower()
        if text and text not in h.symbol.lower() and text not in h.secondary_symbol.lower() and text not in h.name.lower():
            continue
        if criteria.get("industry") and criteria["industry"].lower() not in item.industry.lower():
            continue
        if criteria.get("sector") and criteria["sector"].lower() not in h.sector.lower():
            continue
        if criteria.get("account") and criteria["account"].lower() not in h.account.lower():
            continue
        if criteria.get("accountType") and criteria["accountType"].lower() != h.account_type.lower():
            continue
        if criteria.get("location") and criteria["location"].lower() != h.location.lower():
            continue
        if criteria.get("platform") and criteria["platform"].lower() not in h.platform.lower():
            continue
        if criteria.get("currency") and criteria["currency"].upper() != h.currency.upper():
            continue
        if criteria.get("country") and criteria["country"].upper() != h.country.upper():
            continue
        if criteria.get("assetClass") and criteria["assetClass"].upper() != h.asset_class.upper():
            continue
        if criteria.get("trend"):
            requested = criteria["trend"]
            if requested not in {item.income_trend.direction, item.profit_trend.direction, item.dividend_trend.direction, item.profit_market_cap_trend.direction}:
                continue
        if criteria.get("dividendTrend") and criteria["dividendTrend"] != item.dividend_trend.direction:
            continue
        if criteria.get("profitTrend") and criteria["profitTrend"] != item.profit_trend.direction:
            continue
        min_value = _number(criteria.get("minHoldingValue"))
        if min_value is not None and h.market_value < min_value:
            continue
        max_value = _number(criteria.get("maxHoldingValue"))
        if max_value is not None and h.market_value > max_value:
            continue
        min_unrealized_profit = _number(criteria.get("minUnrealizedProfit"))
        if min_unrealized_profit is not None and h.unrealized_profit < min_unrealized_profit:
            continue
        min_income = _number(criteria.get("minIncomeGrowth"))
        if min_income is not None and (item.income_trend.percent_change is None or item.income_trend.percent_change < min_income):
            continue
        min_profit = _number(criteria.get("minProfitGrowth"))
        if min_profit is not None and (item.profit_trend.percent_change is None or item.profit_trend.percent_change < min_profit):
            continue
        min_dividend = _number(criteria.get("minDividendGrowth"))
        if min_dividend is not None and (item.dividend_trend.percent_change is None or item.dividend_trend.percent_change < min_dividend):
            continue
        min_profit_market_cap = _number(criteria.get("minProfitMarketCap"))
        if min_profit_market_cap is not None and (item.profit_market_cap_trend.current is None or item.profit_market_cap_trend.current < min_profit_market_cap):
            continue
        if not _passes_technical_level_filter(item, criteria):
            continue
        if not criteria.get("includeMissing", True) and item.missing:
            continue
        results.append(item)
    return results


def to_dict(item: SymbolAnalysis) -> dict:
    return asdict(item)


def _status_group(group: str, status: dict[str, str]) -> dict[str, str]:
    return {f"{group}.{provider}": value for provider, value in (status or {}).items()}


def percent(current: float | None, previous: float | None) -> float | None:
    if current is None or previous in (None, 0):
        return None
    return ((current - previous) / abs(previous)) * 100


def direction(current: float | None, previous: float | None) -> str:
    change = percent(current, previous)
    if change is None:
        return "missing"
    if abs(change) < 0.25:
        return "flat"
    return "up" if change > 0 else "down"


def _annual_reports(fundamentals: dict[str, Any]) -> list[dict[str, Any]]:
    income = fundamentals.get("income_statement", {})
    if isinstance(income, dict):
        return income.get("annualReports") or []
    if isinstance(income, list):
        return income
    return []


def _number(value: Any) -> float | None:
    try:
        if value in (None, "", "None"):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _passes_technical_level_filter(item: SymbolAnalysis, criteria: dict[str, Any]) -> bool:
    level_kind = str(criteria.get("technicalLevel") or "").lower().strip()
    distance_limit = _number(criteria.get("technicalDistancePct"))
    if not level_kind and distance_limit is None:
        return True
    if level_kind not in {"support", "resistance"} or distance_limit is None:
        return True

    period = str(criteria.get("technicalPeriod") or "1y").lower()
    sr = item.support_resistance.get(period) or {}
    if sr.get("state") != "ok":
        return False
    direction_filter = str(criteria.get("technicalDirection") or "near").lower()
    field = {
        ("support", "cross_up"): "reclaimed_support",
        ("resistance", "cross_down"): "rejected_resistance",
        ("support", "cross_down"): "previous_support",
        ("resistance", "cross_up"): "previous_resistance",
        ("support", "down"): "previous_support",
        ("resistance", "up"): "previous_resistance",
    }.get((level_kind, direction_filter), level_kind)
    level = sr.get(field, sr.get(level_kind)) or {}
    level_price = _number(level.get("price"))
    current = _number(sr.get("current_price"))
    previous = _number(sr.get("previous_price"))
    if level_price is None or level_price <= 0 or current is None:
        return False

    distance = percent(current, level_price)
    if distance is None:
        return False
    limit = abs(distance_limit)

    if direction_filter == "up":
        return 0 <= distance <= limit
    if direction_filter == "down":
        return -limit <= distance <= 0
    if direction_filter == "cross_up":
        return previous is not None and previous <= level_price < current and 0 <= distance <= limit
    if direction_filter == "cross_down":
        return previous is not None and previous >= level_price > current and -limit <= distance <= 0
    return abs(distance) <= limit
