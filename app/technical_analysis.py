"""Daily US equity analysis, independent of the chart's merged/adjusted display."""

from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import date, datetime, timedelta
from functools import lru_cache
from threading import Lock
from zoneinfo import ZoneInfo

import holidays
import httpx

from .chart_formations import chart_formations
from .providers import _PROVIDER_MARKET_LABELS, ProviderError, _valuation_market_key
from .technical_patterns import alert_values, chart_trends, indicators, pattern_events
from .technical_study import technical_study

NY = ZoneInfo("America/New_York")
VENUES = {"NASDAQ", "NYSE", "AMEX", "NYSEARCA"}
_LOCKS = [Lock() for _ in range(64)]


@lru_cache(maxsize=32)
def _closures(year):
    return frozenset(holidays.financial_holidays("XNYS", years=year))


def _session(day):
    return day.weekday() < 5 and day not in _closures(day.year)


def _previous(day):
    day -= timedelta(days=1)
    while not _session(day):
        day -= timedelta(days=1)
    return day


def chart_session_breaks(stock_market, dates):
    """First observed dates after omitted US sessions, including the warm-up range."""
    if _valuation_market_key(stock_market) not in VENUES | {"US"}:
        return set()
    return {day for prev, day in zip(dates, dates[1:]) if prev < _previous(day)}


def completed_session(now):
    # Conservative even on shortened sessions. Never consume a current intraday bar.
    local = now.astimezone(NY)
    if (local.hour, local.minute) >= (16, 15) and _session(local.date()):
        return local.date()
    return _previous(local.date())


def _number(value):
    if type(value) not in (str, int, float):
        raise ValueError
    n = float(value)
    if not math.isfinite(n) or abs(n) > 1e18:
        raise ValueError
    return n


@lru_cache(maxsize=32)
def _half_days(year):
    return frozenset(holidays.financial_holidays("XNYS", years=year, categories=holidays.HALF_DAY))


def _provider_cutoff(local, end):
    close_hour = 13 if local.date() in _half_days(local.year) else 16
    return min(end, local.date() if local.hour >= close_hour else _previous(local.date()))


def _alpha_cutoff(metadata, end):
    refreshed = metadata.get("3. Last Refreshed")
    if not refreshed:
        return end
    if len(refreshed) == 10:
        return min(end, date.fromisoformat(refreshed))
    instant = datetime.fromisoformat(refreshed)
    if instant.tzinfo is None:
        if metadata.get("5. Time Zone", "US/Eastern") not in ("US/Eastern", "America/New_York"):
            raise ValueError
        instant = instant.replace(tzinfo=NY)
    local = instant.astimezone(NY)
    return _provider_cutoff(local, end)


def _session_payload(provider, symbol, end, url, params):
    # Reuse one rolling cache entry per listing instead of leaving a new
    # multi-year price history in the cache on every trading day.
    key = f"technical:{provider.name}:{symbol}"
    cached = provider.cache.get(key)
    if cached is not None and provider.cache.get(key + ":session") == end.isoformat():
        return cached
    if provider.name == "yahoo_finance" and not provider._refresh_slot(symbol, f"technical-{end}"):
        if cached is None:
            raise ProviderError("Refresh pending")
        return cached
    try:
        data = provider._get_json(url, params, key, force_refresh=True)
    except httpx.HTTPError:
        if cached is None:
            raise
        return cached
    return data


def _alpha(provider, symbol, end):
    # Preserve the original action fields, which the generic OHLCV cache drops.
    overview = provider.cache.get(f"av:overview:{symbol}")
    if not overview:
        overview = provider._get_json(
            provider.base,
            {"function": "OVERVIEW", "symbol": symbol, "apikey": provider.api_key},
            f"av:overview:{symbol}",
        )
    if (
        overview.get("Symbol") != symbol
        or overview.get("Currency") != "USD"
        or overview.get("AssetType") not in ("Common Stock", "ETF", "ADR")
    ):
        raise ValueError
    data = provider.cache.get(f"av:prices:{symbol}") or {}
    use_technical_cache = (
        end.isoformat() not in data.get("Time Series (Daily)", {})
        or _alpha_cutoff(data.get("Meta Data", {}), end) < end
    )
    if use_technical_cache:
        data = _session_payload(
            provider,
            symbol,
            end,
            provider.base,
            {
                "function": "TIME_SERIES_DAILY_ADJUSTED",
                "symbol": symbol,
                "outputsize": "full",
                "apikey": provider.api_key,
            },
        )
    if data["Meta Data"]["2. Symbol"] != symbol:
        raise ValueError
    end = _alpha_cutoff(data["Meta Data"], end)
    fields = (
        "1. open",
        "2. high",
        "3. low",
        "4. close",
        "6. volume",
        "7. dividend amount",
        "8. split coefficient",
        "5. adjusted close",
    )
    return (
        _valuation_market_key(overview["Exchange"]),
        [
            (date.fromisoformat(day), [bar.get(k) for k in fields])
            for day, bar in sorted(data["Time Series (Daily)"].items())
            if day <= end.isoformat()
        ],
        use_technical_cache,
        set(),  # Alpha Vantage reports splits on the daily rows only.
    )


def _ny_day(ts):
    return datetime.fromtimestamp(_number(ts), NY).date()


def _yahoo(provider, symbol, end):
    # Use only the explicitly enabled adapter. Request the complete fields, never
    # the ordinary chart fallback that substitutes a close for missing OHLC.
    start = end - timedelta(days=3660)

    def midnight(day):
        return int(datetime.combine(day, datetime.min.time(), NY).timestamp())

    data = _session_payload(
        provider,
        symbol,
        end,
        f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
        {
            "period1": midnight(start),
            "period2": midnight(end + timedelta(days=1)),
            "interval": "1d",
            "events": "div,splits,capitalGains",
        },
    )
    (result,) = data["chart"]["result"]
    meta = result["meta"]
    if (
        data["chart"].get("error")
        or meta["symbol"] != symbol
        or meta["currency"] != "USD"
        or meta["instrumentType"] not in {"EQUITY", "ETF"}
        or meta["exchangeTimezoneName"] != NY.key
        or meta["dataGranularity"] != "1d"
    ):
        raise ValueError
    if meta.get("regularMarketTime") is not None:
        last_trade = datetime.fromtimestamp(_number(meta["regularMarketTime"]), NY)
        end = _provider_cutoff(last_trade, end)
    timestamps = result["timestamp"]
    (quote,) = result["indicators"]["quote"]
    (adjusted,) = result["indicators"]["adjclose"]
    events = result.get("events", {})
    dividends = {_ny_day(e["date"]): e["amount"] for e in events.get("dividends", {}).values()}
    splits = {_ny_day(e["date"]) for e in events.get("splits", {}).values()}
    boundaries = splits | {_ny_day(e["date"]) for e in events.get("capitalGains", {}).values()}

    def at(values, i):
        return values[i] if isinstance(values, list) and i < len(values) else None

    rows = []
    for i, ts in enumerate(timestamps):
        day = _ny_day(ts)
        if day > end:
            continue
        values = [at(quote.get(k), i) for k in ("open", "high", "low", "close", "volume")]
        rows.append(
            (day, [*values, dividends.get(day, 0), 0 if day in boundaries else 1, at(adjusted["adjclose"], i)])
        )
    # Events have their own timestamps. A local chart price can exist even
    # when the provider omitted the corresponding quote entirely.
    actions = {day.isoformat() for day in splits if start <= day <= end and _session(day)}
    return _valuation_market_key(meta["exchangeName"]), rows, True, actions


def split_history(raw, end, *, action_dates=None):
    segments, reasons, run = [], set(), []
    previous = ratio = None
    for day, values in raw:
        if day > end or day < end - timedelta(days=3660):
            continue
        if previous and day <= previous:
            raise ValueError("Duplicate or out-of-order session")
        previous = day
        try:
            o, h, low, c, volume, dividend, split, adj = values
            # Retain explicit provider actions even if the candle fails OHLC
            # checks. Keep this metadata out of study inputs and their hashes.
            split = _number(split)
            if action_dates is not None and split != 1 and _session(day):
                action_dates.add(day.isoformat())
            o, h, low, c, dividend, adj = map(_number, (o, h, low, c, dividend, adj))
            if (
                not _session(day)
                or not 0 < low <= min(o, c) <= max(o, c) <= h
                or h == low
                or adj <= 0
                or dividend < 0
                or low < 1e-9
                or adj < 1e-9
            ):
                raise ValueError
        except (ValueError, TypeError, OverflowError):
            reasons.add("invalid_bar")
            run = []
            continue
        try:
            volume = _number(volume)
            if volume <= 0 or not volume.is_integer():
                raise ValueError
        except (ValueError, TypeError, OverflowError):
            volume = None
            reasons.add("missing_volume")
        if run and _previous(day).isoformat() != run[-1]["date"]:
            reasons.add("gap")
            run = []
        # A split, or an unexplained change in adjustment basis, starts a new run.
        # Cash dividends remain in raw price returns, explicitly marked on their ex-date.
        if split != 1 or (run and not dividend and not math.isclose(adj / c, ratio, rel_tol=0.001)):
            reasons.add("action")
            run = []
        if not run:
            segments.append(run)
        run.append(
            {
                "date": day.isoformat(),
                "open": o,
                "high": h,
                "low": low,
                "close": c,
                "volume": volume,
                "dividend": dividend,
                "segment": len(segments),
            }
        )
        ratio = adj / c
    return segments, reasons


def _history(hub, symbol, market, end):
    failure = "no_history"
    best = None
    for provider in hub.providers:
        reader = {"alpha_vantage": _alpha, "yahoo_finance": _yahoo}.get(provider.name)
        if not reader:
            continue
        try:
            with _LOCKS[hash(symbol) % len(_LOCKS)]:
                venue, raw, use_technical_cache, action_dates = reader(provider, symbol, end)
                if venue not in VENUES or (market in VENUES and market != venue):
                    raise ValueError
                # Yahoo supplies split dates separately. Its strict study also
                # treats capital gains as boundaries, unlike raw chart prices.
                segments, reasons = split_history(raw, end, action_dates=action_dates if reader is _alpha else None)
                # Publish freshness only after checking the final timestamp and candle.
                if use_technical_cache and segments and segments[-1][-1]["date"] == end.isoformat():
                    stamp = f"technical:{provider.name}:{symbol}:session"
                    if provider.cache.get(stamp) != end.isoformat():
                        provider.cache.set(stamp, end.isoformat())
            if segments:
                last = segments[-1][-1]["date"]
                if not best or last > best[0]:
                    best = (last, provider.name, venue, segments, reasons, action_dates)
                if last == end.isoformat():
                    break
        except (
            ValueError,
            TypeError,
            AttributeError,
            KeyError,
            IndexError,
            OSError,
            OverflowError,
            httpx.HTTPError,
            ProviderError,
        ):
            failure = "unverified"
    return best[1:] if best else (None, market, [], {failure}, [])


def analyze(hub, symbol, stock_market, side="above", *, summary=False, alerts=False, now=None):
    market = _valuation_market_key(stock_market)
    end = completed_session(now or datetime.now(NY))
    if market not in VENUES | {"US"} | _PROVIDER_MARKET_LABELS or not re.fullmatch(
        r"[A-Z]{1,6}(?:[.-][AB])?", symbol
    ):
        source, venue, segments, reasons, action_dates = None, market, [], {"unsupported_market"}, []
    else:
        source, venue, segments, reasons, action_dates = _history(hub, symbol, market, end)
    as_of = segments[-1][-1]["date"] if segments else None
    state = "missing" if not segments else "ok" if as_of == end.isoformat() else "stale"
    if state == "stale":
        reasons.add("stale")
    if alerts:
        if state != "ok":
            return {}
        series = indicators(segments[-1])
        return alert_values(series, pattern_events(series))
    runs = [indicators(segment) for segment in (segments[-1:] if summary else segments)]
    markers = []
    for group in runs:
        for event in pattern_events(group, chart=not summary):
            if group is not runs[-1] and event["status"] in ("developing", "confirmed"):
                # No evidence of either failure or expiry beyond a discontinuity.
                event["interrupted"] = True
            markers.append(event)
    series = [row for group in runs for row in group]
    if runs and len(runs[-1]) < 35:
        reasons.add("sparse")
    result = {
        "symbol": symbol,
        "stock_market": venue,
        "currency": "USD" if venue in VENUES else None,
        "source": source,
        "as_of": as_of,
        "state": state,
        "reasons": sorted(reasons),
        "side": side,
        "series": series[-1:] if summary else series,
        "markers": [event for event in markers if event["date"] == as_of] if summary else markers,
    }
    if not summary and runs:
        study = technical_study(runs, side)
        signature = [symbol, venue, side, source, state, study["version"], study["input_sha256"]]
        result.update(study=study, snapshot=hashlib.sha256(json.dumps(signature).encode()).hexdigest())
        # Crossovers are chart observations only. Keep saved rules, company
        # summaries and the historical study's input fingerprint unchanged.
        result["action_dates"] = sorted(action_dates)
        result["series"] = []
        for group in runs:
            points, crosses = chart_trends(group)
            result["series"].extend(points)
            markers.extend(crosses)
            for event in chart_formations(group):
                if group is not runs[-1] and event["status"] == "confirmed":
                    event["interrupted"] = True
                markers.append(event)
        markers.sort(key=lambda event: event["date"])
    return result


def technical_alerts(provider_hub, symbol, stock_market):
    return analyze(provider_hub, symbol, stock_market, alerts=True)
