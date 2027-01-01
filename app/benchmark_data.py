"""Benchmark application boundary: saved inputs, statement suggestions and explicit refresh."""
from __future__ import annotations

from contextlib import nullcontext
from datetime import date, timedelta
import math

from .account_performance import _historical_rate_reader
from .investment_scope import investments
from .var_fx import load_fx_histories
from .benchmark import (
    BENCHMARKS, BenchmarkError, compute_comparison, load_index, load_portfolio,
    save_index, save_portfolio,
)

# These documented index identities are supported by the existing configured
# FMP / explicitly enabled Yahoo adapters. Never substitute an ETF for an index.
PROVIDER_SYMBOLS = {"sp500": "^GSPC", "nasdaq": "^IXIC", "dow": "^DJI"}
INDEX_PROVIDERS = {"financial_modeling_prep", "yahoo_finance"}


def catalog():
    rows = BENCHMARKS.values() if isinstance(BENCHMARKS, dict) else BENCHMARKS
    return [{**row, "can_refresh": row["id"] in PROVIDER_SYMBOLS} for row in rows]


def require_scope(store, account_id="", benchmark_id="sp500"):
    store = investments(store)
    accounts = store.list_accounts()
    if not isinstance(account_id, str) or (account_id and account_id not in {row["id"] for row in accounts}):
        raise BenchmarkError("benchmark_unknown_account")
    if not isinstance(benchmark_id, str) or benchmark_id not in {row["id"] for row in catalog()}:
        raise BenchmarkError("benchmark_unknown_index")
    return accounts


def _suggestions(store, accounts, account_id):
    currencies = {row["id"]: str(row.get("currency") or "").strip().upper()
                  for row in accounts if not account_id or row["id"] == account_id}
    if not currencies or any(len(code) != 3 or not code.isalpha() for code in currencies.values()):
        return [], "", []
    mixed = len(set(currencies.values())) > 1
    currency = "ILS" if mixed else next(iter(currencies.values()))
    snapshots = store.list_account_snapshots({"account_id": account_id} if account_id else {})
    # A generated balance loses its native unit after a foreign-currency entry.
    # Explicit statements still describe the recorded account currency.
    foreign_since = {}
    if any(str(row.get("source")).casefold() == "daily" for row in snapshots):
        for tx in store.list_transactions():
            aid = tx.get("account_db_id")
            if aid in currencies and tx.get("quantity") and str(tx.get("currency")).strip().upper() != currencies[aid]:
                day = tx["trade_date"]
                foreign_since[aid] = min(day, foreign_since.get(aid, day))

    today = date.today().isoformat()
    by_date = {}
    for row in snapshots:
        aid, day, value = row["account_db_id"], row["snapshot_date"], row.get("value")
        if aid not in currencies or day > today:
            continue
        if str(row.get("source")).casefold() == "daily" and aid in foreign_since and day >= foreign_since[aid]:
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1e15:
            continue
        by_date.setdefault(day, {})[aid] = value

    rate = _historical_rate_reader(load_fx_histories(store)) if mixed else None
    suggestions, missing_fx = [], []
    for day, values in sorted(by_date.items()):
        if values.keys() != currencies.keys():
            continue
        amounts = []
        for aid, value in values.items():
            fx = rate(currencies[aid], date.fromisoformat(day)) if mixed and value else 1.0
            if fx is None:
                missing_fx.append(day)
                break
            amounts.append(value * fx)
        else:
            total = math.fsum(amounts)
            if total <= 1e15:
                suggestions.append({"date": day, "value": total})
    return suggestions, currency if suggestions or not mixed else "", missing_fx


def benchmark_inputs(store, account_id="", benchmark_id="sp500"):
    store = investments(store)
    accounts = require_scope(store, account_id, benchmark_id)
    suggestions, currency, missing_fx = _suggestions(store, accounts, account_id)
    return {"accounts": accounts, "catalog": catalog(), "account_id": account_id,
            "benchmark_id": benchmark_id, "dataset": load_portfolio(store, account_id),
            "index_dataset": load_index(store, benchmark_id),
            "suggested_valuations": suggestions, "suggested_currency": currency,
            "missing_fx_dates": missing_fx}


def _comparison_dates(days, history, start, end):
    # An explicit date can put all performance observations on the wrong
    # side of the period. Try eligible history before the empty-form default.
    if not start and not end and len(days) < 2:
        days = sorted(set(days).union(history))
    if not end:
        end = max((day for day in days if day > start), default=None)
        if not end:
            end = max((day for day in history if day > start), default=date.today().isoformat())
    if not start:
        start = min((day for day in days if day < end), default=None)
        if not start:
            start = min((day for day in history if day < end), default=None)
    if not start:
        try:
            start = (date.fromisoformat(end) - timedelta(days=365)).isoformat()
        except (ValueError, OverflowError) as exc:
            raise BenchmarkError("invalid_date") from exc
    return start, end


def benchmark_comparison(store, account_id="", benchmark_id="sp500", date_from="", date_to=""):
    inputs = benchmark_inputs(store, account_id, benchmark_id)
    dataset = inputs["dataset"]
    currency = dataset["currency"] if dataset else inputs["suggested_currency"]
    history = {row["date"]: row["value"] for row in inputs["suggested_valuations"]
               if inputs["suggested_currency"] == currency}
    days = [row["date"] for row in (dataset or {}).get("valuations", [])]
    start, end = _comparison_dates(days, history, date_from, date_to)

    # Only reviewed performance inputs enter return and index calculations.
    # Supply independent, exact-date balances afterwards for display.
    result = compute_comparison(dataset, inputs["index_dataset"], start, end)
    portfolio = result["portfolio"]
    for field, day in (("opening", start), ("closing", end)):
        if portfolio[field + "_value"] is not None:
            portfolio[field + "_source"] = "performance"
        elif day in history:
            portfolio[field + "_value"] = history[day]
            portfolio[field + "_source"] = "history"
            result["currency"] = currency
    return {**inputs, "date_from": start, "date_to": end, "result": result}


def save_portfolio_inputs(store, payload):
    store = investments(store)
    account_id = payload.get("account_id", "")
    require_scope(store, account_id)
    return save_portfolio(store, payload, account_id=account_id)


def save_index_inputs(store, payload):
    store = investments(store)
    benchmark_id = payload.get("benchmark_id", "")
    require_scope(store, "", benchmark_id)
    # Bind saved identity to selected catalog entry, never an untrusted id field.
    return save_index(store, benchmark_id, {**payload, "id": benchmark_id})


def refresh_index(store, market_hub, payload):
    store = investments(store)
    benchmark_id = payload.get("benchmark_id", "")
    require_scope(store, "", benchmark_id)
    if benchmark_id not in PROVIDER_SYMBOLS:
        raise BenchmarkError("benchmark_refresh_unsupported")
    try:
        start = date.fromisoformat(payload.get("date_from", ""))
        end = date.fromisoformat(payload.get("date_to", ""))
    except (TypeError, ValueError) as exc:
        raise BenchmarkError("benchmark_invalid_dates") from exc
    if start >= end or end > date.today() or (end - start).days > 36525:
        raise BenchmarkError("benchmark_invalid_dates")
    before = load_index(store, benchmark_id)
    providers = [p for p in market_hub.providers if p.name in INDEX_PROVIDERS]
    if not providers:
        raise BenchmarkError("benchmark_provider_not_configured")
    symbol = PROVIDER_SYMBOLS[benchmark_id]
    for provider in providers:
        try:
            rows = provider.prices(symbol, start - timedelta(days=7), end)
            levels = [{"date": row.date.isoformat(), "level": row.close} for row in rows
                      if start - timedelta(days=7) <= row.date <= end and math.isfinite(row.close) and row.close > 0]
            if len(levels) < 2:
                continue
            lock = getattr(store, "_sync_lock", None)
            with lock if lock is not None else nullcontext():
                if load_index(store, benchmark_id) != before:
                    raise BenchmarkError("benchmark_inputs_changed")
                entry = next(row for row in catalog() if row["id"] == benchmark_id)
                return save_index(store, benchmark_id, {
                    "id": benchmark_id, "name": entry["name"], "currency": "USD", "basis": "price",
                    "source": f"{provider.name}: {symbol}", "levels": levels,
                })
        except BenchmarkError:
            raise
        except Exception:
            # Provider credentials and response bodies never enter API errors.
            continue
    raise BenchmarkError("benchmark_refresh_failed")
