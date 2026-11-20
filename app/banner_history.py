"""Dated market ranges, separate from portfolio prices and their adjustment rules.

Only configured providers with an explicit history adapter are eligible. Saved
observations retain their source dates; retrieval time never becomes a price date.
"""
from __future__ import annotations

import hashlib
import math
import re
import threading
import time
from datetime import date, datetime, timedelta, timezone
from typing import Any
from urllib.parse import quote
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx

from .banner_catalog import catalog_item

_FETCH_SLOTS = threading.BoundedSemaphore(2)
_KEY_LOCKS = tuple(threading.Lock() for _ in range(32))
_CACHE_VERSION = "banner-history-v1"


def _number(value: Any) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _years_before(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year - years)
    except ValueError:
        return day.replace(year=day.year - years, day=28)


def validate_identity(kind: str, symbol: str) -> tuple[str, str]:
    kind, symbol = str(kind or "").lower(), str(symbol or "").strip()
    if kind not in {"fx", "index", "commodity", "quote"}:
        raise ValueError("Unsupported market instrument type")
    pattern = r"[A-Za-z]{3}/[A-Za-z]{3}" if kind == "fx" else r"[A-Za-z0-9^._=\-]{1,80}"
    if not re.fullmatch(pattern, symbol):
        raise ValueError("Invalid market instrument symbol")
    return kind, symbol


def _currency_units(raw: str, instrument_type: str) -> tuple[str, float, str]:
    currency, factor = {"ILA": ("ILS", .01), "GBp": ("GBP", .01),
                        "GBX": ("GBP", .01), "USX": ("USD", .01)}.get(raw, (raw, 1.0))
    if not re.fullmatch(r"[A-Z]{3}", currency):
        raise ValueError("History currency is unavailable")
    if instrument_type == "INDEX":
        return currency, 1.0, "index_points"
    return currency, factor, "currency_units"


def fetch_yahoo_history(provider: Any, symbol: str, kind: str, start: date, end: date) -> dict[str, Any]:
    """Strict chart parsing; legacy prices() substitutes close for absent OHLC."""
    requested = symbol.upper()
    source_symbol = requested.replace("/", "") + "=X" if kind == "fx" else requested
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + quote(source_symbol, safe="")
    # A trading-day timestamp can lie on the preceding UTC date. Fetch a
    # boundary buffer, then filter by the source's actual trading timezone.
    period1 = int(datetime.combine(start - timedelta(days=2), datetime.min.time(), timezone.utc).timestamp())
    period2 = int(datetime.combine(end + timedelta(days=2), datetime.min.time(), timezone.utc).timestamp())
    with httpx.Client(timeout=10, follow_redirects=False, headers={"User-Agent": "portfolio-analyzer/1.0"}) as client:
        response = client.get(url, params={"period1": period1, "period2": period2, "interval": "1d"})
        response.raise_for_status()
        payload = response.json()
    result = (payload.get("chart", {}).get("result") or [None])[0]
    if not isinstance(result, dict):
        raise ValueError("History source returned no instrument")
    meta = result.get("meta") or {}
    if str(meta.get("symbol") or "").upper() != source_symbol:
        raise ValueError("History instrument identity mismatch")
    instrument = str(meta.get("instrumentType") or "").upper()
    expected = {"index": "INDEX", "commodity": "FUTURE", "fx": "CURRENCY"}.get(kind)
    if expected and instrument != expected:
        raise ValueError("History instrument type mismatch")
    if kind == "quote" and instrument not in {"INDEX", "FUTURE", "EQUITY", "ETF", "MUTUALFUND", "CURRENCY", "CRYPTOCURRENCY"}:
        raise ValueError("History instrument type unavailable")
    currency, factor, quote_unit = _currency_units(str(meta.get("currency") or ""), instrument)
    if kind == "fx" and currency != requested.split("/")[1]:
        raise ValueError("History FX quotation currency mismatch")
    try:
        market_zone = ZoneInfo(str(meta.get("exchangeTimezoneName") or ""))
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("History trading timezone unavailable") from None
    indicators = (result.get("indicators", {}).get("quote") or [{}])[0]
    timestamps, rows, rejected = result.get("timestamp") or [], {}, set()
    def at(key: str, index: int):
        values = indicators.get(key) or []
        return values[index] if index < len(values) else None
    for index, timestamp in enumerate(timestamps):
        if not _number(timestamp):
            continue
        try:
            day = datetime.fromtimestamp(timestamp, market_zone).date()
        except (ValueError, OverflowError, OSError):
            continue
        if not start <= day <= end:
            continue
        high, low, close = at("high", index), at("low", index), at("close", index)
        if high is None and low is None and close is None:
            continue  # Empty source bars are not invented sessions or zero prices.
        if not (_number(high) and _number(low) and low <= high):
            rejected.add(day.isoformat())
            continue
        if (instrument != "FUTURE" and low < 0) or (instrument == "CURRENCY" and low <= 0):
            rejected.add(day.isoformat())
            continue
        normalized = {"date": day.isoformat(), "high": high * factor, "low": low * factor}
        if day in rows and rows[day] != normalized:
            raise ValueError("Conflicting daily source observations")
        rows[day] = normalized
    return {"schema_version": 1, "type": kind, "symbol": requested, "source": provider.name,
            "source_symbol": source_symbol, "source_url": str(response.url), "currency": currency,
            "quote_unit": quote_unit, "basis": "daily_high_low", "instrument_type": instrument,
            "futures_continuation": instrument == "FUTURE" and source_symbol.endswith("=F"),
            "records": [rows[day] for day in sorted(rows)], "rejected_dates": sorted(rejected),
            "retrieved_at": datetime.now(timezone.utc).isoformat()}


def fetch_frankfurter_history(provider: Any, symbol: str, kind: str, start: date, end: date) -> dict[str, Any]:
    if kind != "fx":
        return {}
    base, currency = symbol.upper().split("/")
    url = "https://api.frankfurter.dev/v2/rates"
    with httpx.Client(timeout=10, follow_redirects=False, headers={"User-Agent": "portfolio-analyzer/1.0"}) as client:
        response = client.get(url, params={"base": base, "quotes": currency, "from": start.isoformat(), "to": end.isoformat()})
        response.raise_for_status()
        payload = response.json()
    if not isinstance(payload, list):
        raise ValueError("History source returned no reference-rate series")
    rows, rejected = {}, set()
    for item in payload:
        if not isinstance(item, dict) or item.get("base") != base or item.get("quote") != currency:
            raise ValueError("History FX identity mismatch")
        try:
            day = date.fromisoformat(item.get("date") or "")
        except (ValueError, TypeError):
            continue
        if not start <= day <= end:
            continue
        rate = item.get("rate")
        if not _number(rate) or rate <= 0:
            rejected.add(day.isoformat())
            continue
        normalized = {"date": day.isoformat(), "high": rate, "low": rate}
        if day in rows and rows[day] != normalized:
            raise ValueError("Conflicting daily reference rates")
        rows[day] = normalized
    return {"schema_version": 1, "type": kind, "symbol": symbol.upper(), "source": provider.name,
            "source_symbol": symbol.upper(), "source_url": str(response.url), "currency": currency,
            "quote_unit": "currency_units", "basis": "daily_reference", "instrument_type": "CURRENCY",
            "futures_continuation": False, "records": [rows[day] for day in sorted(rows)],
            "rejected_dates": sorted(rejected), "retrieved_at": datetime.now(timezone.utc).isoformat()}


def _valid_dataset(data: Any, kind: str, symbol: str) -> bool:
    if not isinstance(data, dict) or data.get("schema_version") != 1 or data.get("type") != kind or data.get("symbol") != symbol.upper():
        return False
    if data.get("basis") not in {"daily_high_low", "daily_reference"} or data.get("quote_unit") not in {"currency_units", "index_points"}:
        return False
    if not re.fullmatch(r"[A-Z]{3}", str(data.get("currency") or "")) or not isinstance(data.get("records"), list):
        return False
    if kind == "fx" and data.get("currency") != symbol.upper().split("/")[1]:
        return False
    if kind == "index" and data.get("quote_unit") != "index_points":
        return False
    expected = {"index": "INDEX", "commodity": "FUTURE", "fx": "CURRENCY"}.get(kind)
    if expected and data.get("instrument_type") != expected:
        return False
    source = data.get("source")
    expected_symbol = symbol.upper().replace("/", "") + "=X" if source == "yahoo_finance" and kind == "fx" else symbol.upper()
    if source not in {"yahoo_finance", "frankfurter_fx"} or data.get("source_symbol") != expected_symbol:
        return False
    for row in data["records"]:
        if not isinstance(row, dict) or not (_number(row.get("low")) and _number(row.get("high")) and row["low"] <= row["high"]):
            return False
        try:
            date.fromisoformat(row.get("date") or "")
        except (ValueError, TypeError):
            return False
        if data.get("instrument_type") != "FUTURE" and row["low"] < 0:
            return False
        if kind == "fx" and row["low"] <= 0:
            return False
    return True


def summarize_history(data: dict[str, Any] | None, kind: str, symbol: str, as_of: date, *, saved: bool = False, reason: str | None = None) -> dict[str, Any]:
    catalog = catalog_item(symbol.upper(), kind) or {}
    records = (data or {}).get("records") or []
    rows = sorted((row for row in records if row["date"] <= as_of.isoformat()), key=lambda row: row["date"])
    windows = []
    for years in (1, 3, 5):
        start = _years_before(as_of, years)
        selected = [row for row in rows if start.isoformat() <= row["date"]]
        dates = [date.fromisoformat(row["date"]) for row in selected]
        gap = max(((right - left).days for left, right in zip(dates, dates[1:])), default=0)
        rejected = any(start.isoformat() <= day <= as_of.isoformat() for day in (data or {}).get("rejected_dates", []))
        partial = bool(dates) and (len(dates) < 2 or dates[0] > start + timedelta(days=7)
                                  or dates[-1] < as_of - timedelta(days=7) or gap > 14 or rejected)
        low = min(selected, key=lambda row: row["low"]) if selected else None
        high = max(selected, key=lambda row: row["high"]) if selected else None
        windows.append({"years": years, "start": start.isoformat(), "end": as_of.isoformat(),
                        "status": "partial" if partial else "ready" if dates else "unavailable",
                        "low": low["low"] if low else None, "high": high["high"] if high else None,
                        "low_date": low["date"] if low else None, "high_date": high["date"] if high else None,
                        "observed_start": dates[0].isoformat() if dates else None,
                        "observed_end": dates[-1].isoformat() if dates else None,
                        "observations": len(dates), "max_gap_days": gap})
    statuses = [window["status"] for window in windows]
    return {"symbol": symbol, "type": kind, "as_of": as_of.isoformat(),
            "status": "unavailable" if all(status == "unavailable" for status in statuses) else "ready" if all(status == "ready" for status in statuses) else "partial",
            "data_status": "saved" if saved and rows else "ready", "reason": reason,
            "source": (data or {}).get("source"), "source_symbol": (data or {}).get("source_symbol"),
            "source_url": (data or {}).get("source_url"), "currency": (data or {}).get("currency"),
            "quote_unit": (data or {}).get("quote_unit"), "unit": catalog.get("unit"), "unit_he": catalog.get("unit_he"),
            "basis": (data or {}).get("basis"), "futures_continuation": bool((data or {}).get("futures_continuation")),
            "latest_observation": rows[-1]["date"] if rows else None,
            "observed_start": rows[0]["date"] if rows else None, "observed_end": rows[-1]["date"] if rows else None,
            "retrieved_at": (data or {}).get("retrieved_at"), "windows": windows}


def resolve_banner_history(hub: Any, kind: str, symbol: str, *, as_of: date | None = None) -> dict[str, Any]:
    kind, symbol = validate_identity(kind, symbol)
    as_of = as_of or date.today()
    canonical = symbol.upper()
    eligible = []
    for provider in hub.providers:
        if (provider.name == "yahoo_finance" or (kind == "fx" and provider.name == "frankfurter_fx")) and not any(
                existing.name == provider.name for existing in eligible):
            eligible.append(provider)
    source_policy = ",".join(provider.name for provider in eligible)
    cache_key = f"{_CACHE_VERSION}:{source_policy}:{kind}:{canonical}:{as_of.isoformat()}"
    lock = _KEY_LOCKS[int(hashlib.sha256(cache_key.encode()).hexdigest(), 16) % len(_KEY_LOCKS)]
    def cached():
        value = hub.cache.get(cache_key, require_fresh=True)
        if isinstance(value, dict) and time.time() - value.get("checked_at", 0) < value.get("ttl", 0):
            return value.get("result")
        return None
    result = cached()
    if result is not None:
        return {**result, "symbol": symbol}
    with lock:
        result = cached()
        if result is not None:
            return {**result, "symbol": symbol}
        if not _FETCH_SLOTS.acquire(timeout=.1):
            return summarize_history(None, kind, symbol, as_of, reason="busy")
        saved_data = None
        supported = False
        try:
            for provider in eligible:
                supported = True
                snapshot_symbol = f"{kind}:{canonical}"
                old = hub.cache.get_security_snapshot(provider.name, snapshot_symbol, _CACHE_VERSION)
                if _valid_dataset(old, kind, canonical) and old.get("source") == provider.name and old["records"]:
                    saved_data = saved_data or old
                try:
                    data = provider.banner_history(canonical, kind, _years_before(as_of, 5), as_of)
                    if _valid_dataset(data, kind, canonical) and data.get("source") == provider.name and data["records"]:
                        hub.cache.set_security_snapshot(provider.name, snapshot_symbol, _CACHE_VERSION, data)
                        result = summarize_history(data, kind, symbol, as_of)
                        break
                except Exception:
                    # Provider errors are represented safely, without URLs/keys or
                    # fabricated extrema. Eligible later providers may still work.
                    continue
            else:
                result = summarize_history(saved_data, kind, symbol, as_of, saved=bool(saved_data),
                                           reason="source_unavailable" if supported else "no_history_provider")
        finally:
            _FETCH_SLOTS.release()
        ttl = min(getattr(hub.cache, "ttl_seconds", 86400), 86400) if result["status"] != "unavailable" else 60
        if result["data_status"] == "saved":
            ttl = min(ttl, 60)
        hub.cache.set(cache_key, {"checked_at": time.time(), "ttl": ttl, "result": result})
        return result
