from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict
from datetime import date, timedelta
from statistics import mean
from typing import Any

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


def support_resistance(prices: list[Ohlcv]) -> dict[str, dict]:
    today = date.today()
    out = {}
    for label, days in PERIODS.items():
        subset = [row for row in prices if row.date >= today - timedelta(days=days)]
        if len(subset) < 10:
            out[label] = {"state": "missing", "message": "Not enough price data"}
            continue
        lows = _local_extrema(subset, "low")
        highs = _local_extrema(subset, "high")
        out[label] = {
            "state": "ok",
            "support": _ranked_level(lows, subset),
            "resistance": _ranked_level(highs, subset),
            "current_price": subset[-1].adjusted_close,
            "previous_price": subset[-2].adjusted_close if len(subset) > 1 else None,
            "method": "clustered local extrema with volume weighting",
        }
    return out


def confirmed_breakout_signal(one_year: dict, ma30: dict, volume: dict) -> dict:
    """Return a deterministic resistance-breakout confirmation signal.

    The signal is confirmed only when the latest close crosses above the
    estimated one-year resistance, volume is at least 1.5 times its 20-day
    average, and price is above a rising 30-day moving average.
    """
    resistance = _number((one_year.get("resistance") or {}).get("price"))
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
            "label": "Price crossed above 1Y resistance",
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
    level = sr.get(level_kind) or {}
    level_price = _number(level.get("price"))
    current = _number(sr.get("current_price"))
    previous = _number(sr.get("previous_price"))
    if level_price is None or level_price <= 0 or current is None:
        return False

    distance = percent(current, level_price)
    if distance is None:
        return False
    direction_filter = str(criteria.get("technicalDirection") or "near").lower()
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


def _local_extrema(prices: list[Ohlcv], attr: str) -> list[tuple[float, float, date]]:
    points = []
    for idx in range(2, len(prices) - 2):
        value = getattr(prices[idx], attr)
        neighbors = [getattr(prices[idx + offset], attr) for offset in [-2, -1, 1, 2]]
        if attr == "low" and value <= min(neighbors):
            points.append((value, prices[idx].volume, prices[idx].date))
        if attr == "high" and value >= max(neighbors):
            points.append((value, prices[idx].volume, prices[idx].date))
    return points


def _ranked_level(points: list[tuple[float, float, date]], prices: list[Ohlcv]) -> dict:
    if not points:
        values = [row.low for row in prices] + [row.high for row in prices]
        return {"price": mean(values), "touches": 0, "confidence": "low", "date": prices[-1].date.isoformat()}
    tolerance = mean([row.adjusted_close for row in prices]) * 0.015
    clusters = []
    for price, volume, point_date in points:
        for cluster in clusters:
            if abs(cluster["price"] - price) <= tolerance:
                cluster["prices"].append(price)
                cluster["volume"] += volume
                cluster["points"].append({"price": price, "volume": volume, "date": point_date})
                cluster["price"] = mean(cluster["prices"])
                break
        else:
            clusters.append({"price": price, "prices": [price], "volume": volume, "points": [{"price": price, "volume": volume, "date": point_date}]})
    best = max(clusters, key=lambda item: (len(item["prices"]), item["volume"]))
    anchor = max(best["points"], key=lambda item: (item["volume"], item["date"]))
    return {
        "price": best["price"],
        "touches": len(best["prices"]),
        "confidence": "high" if len(best["prices"]) >= 3 else "medium",
        "date": anchor["date"].isoformat(),
    }
