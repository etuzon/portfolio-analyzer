"""Benchmark application boundary: saved inputs, statement suggestions and explicit refresh."""
from __future__ import annotations

from contextlib import nullcontext
from datetime import date, timedelta
from fractions import Fraction
from functools import cache
from itertools import chain
import json
import math

from .benchmark_market import BenchmarkMarket, PROVIDER_SYMBOLS, eligible_providers, index_basis, index_prices
from .investment_scope import investments
from .var_fx import load_fx_histories
from .benchmark import (
    BENCHMARKS, BenchmarkError, add_benchmark, load_index, load_portfolio,
    portfolio_comparison, simulate_benchmark,
    normalize_cash_flows, portfolio_returns, save_index, save_portfolio,
)
from .local_portfolio import (
    CAPITAL_CASH_ACTIONS, CASH_ACTIVITY_ACTIONS, CASH_ACTIVITY_SOURCE,
    CASH_ADJUSTMENT_SOURCE, LOAN_TRANSACTION_SOURCE, _cash_delta,
)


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


def _suggestions(store, accounts, account_id, market):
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

    suggestions, missing_fx = [], []
    for day, values in sorted(by_date.items()):
        if values.keys() != currencies.keys():
            continue
        amounts = []
        for aid, value in values.items():
            fx = market.rate(currencies[aid], date.fromisoformat(day)) if mixed and value else 1.0
            if fx is None:
                missing_fx.append(day)
                break
            amounts.append(value * fx)
        else:
            total = math.fsum(amounts)
            if total <= 1e15:
                suggestions.append({"date": day, "value": total})
    return suggestions, currency if suggestions or not mixed else "", missing_fx


def benchmark_inputs(store, account_id="", benchmark_id="sp500", *, market=None):
    store = investments(store)
    accounts = require_scope(store, account_id, benchmark_id)
    market = market or BenchmarkMarket(None, lambda: load_fx_histories(store))
    suggestions, currency, missing_fx = _suggestions(store, accounts, account_id, market)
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


def _recorded_cash_flow_preview(transactions, accounts, account_id, start, end, currency, market):
    """Return the public summary and its dated external flows for internal calculations."""
    scoped = {row["id"]: str(row.get("currency") or "").strip().upper()
              for row in accounts if not account_id or row["id"] == account_id}
    if not scoped:
        return None, None
    currencies = set(scoped.values())
    native_currency = next(iter(currencies)) if len(currencies) == 1 else "ILS"
    currency = currency or native_currency

    def unavailable(status):
        return {"amount": None, "currency": currency, "status": status}, None

    if currency != native_currency:
        return unavailable("currency_mismatch")
    movements = []
    internal = []
    for tx in transactions:
        day, aid = tx["trade_date"], tx["account_db_id"]
        if (aid not in scoped or not start < day <= end or tx["action"] not in CAPITAL_CASH_ACTIONS
                or tx["source"] == LOAN_TRANSACTION_SOURCE):
            continue
        try:
            # Invalid metadata must stay distinct from a valid, unclassified correction.
            raw = tx["comments"]
            metadata = raw if isinstance(raw, dict) else json.loads(raw)
            amount = _cash_delta(tx)
            parsed_day = date.fromisoformat(day)
        except (ValueError, TypeError, OverflowError):
            return unavailable("unclassified")
        if (not isinstance(metadata, dict) or tx["currency"] != scoped[aid]
                or parsed_day.isoformat() != day or tx["price"] != 1 or not math.isfinite(amount) or not amount
                or (amount > 0) != (tx["action"] == "CASH_IN")):
            return unavailable("unclassified")
        if tx["source"] == CASH_ADJUSTMENT_SOURCE:
            kind = metadata.get("classified_action")
            if kind is None and "cash_action" not in metadata:
                # A change to the recorded balance alone is not an external flow.
                continue
        else:
            kind = metadata.get("cash_action") if tx["source"] == CASH_ACTIVITY_SOURCE else None
        if not isinstance(kind, str) or CASH_ACTIVITY_ACTIONS.get(kind) != tx["action"]:
            return unavailable("unclassified")
        if kind in {"transfer", "transfer_in"}:
            counterparty = metadata.get("counterparty_account_id")
            if (tx["source"] != CASH_ACTIVITY_SOURCE or not isinstance(counterparty, str)
                    or not counterparty or counterparty == aid):
                return unavailable("unclassified")
            if counterparty in scoped:
                internal.append((tx, kind, metadata, amount))
                continue
        movements.append((parsed_day, tx["currency"], amount))
    sent = {}
    received = {}
    for tx, kind, metadata, amount in internal:
        if kind == "transfer":
            counterparty = metadata["counterparty_account_id"]
            expected = metadata.get("received_amount")
            if (tx["id"] in sent or isinstance(expected, bool)
                    or (tx["currency"] == scoped[counterparty] and expected != -amount)):
                return unavailable("unclassified")
            sent[tx["id"]] = (tx["account_db_id"], counterparty, tx["trade_date"], expected)
        else:
            transfer_id = metadata.get("transfer_id")
            if not isinstance(transfer_id, str) or transfer_id in received:
                return unavailable("unclassified")
            received[transfer_id] = (metadata["counterparty_account_id"], tx["account_db_id"],
                                     tx["trade_date"], amount)
    if sent != received:
        return unavailable("unclassified")
    if not movements and not sent:
        return unavailable("no_records")
    if any(native != currency for _, native, _ in movements):
        quotes = [market.rate(native, day) for day, native, _ in movements]
        if any(quote is None for quote in quotes):
            return unavailable("missing_fx")
    else:
        quotes = [1.0] * len(movements)
    try:
        # Multiply the decimal currency amounts and rates before converting
        # to floats so opposite legs cancel exactly, including across currencies.
        dated = [{"date": day.isoformat(), "amount": Fraction(str(amount)) * Fraction(str(quote))}
                 for (day, _, amount), quote in zip(movements, quotes)]
        total = float(sum(row["amount"] for row in dated))
    except (OverflowError, ValueError):
        total = math.nan
    if not math.isfinite(total):
        return unavailable("unclassified")
    return {"amount": total, "currency": currency, "status": "recorded"}, dated


def _estimated_gain(portfolio, currency):
    """Use the comparison's exact balances and signed flows for display only."""
    opening, closing = portfolio["opening_value"], portfolio["closing_value"]
    if portfolio["gain"] is not None or not currency or opening is None or closing is None:
        return None
    net = portfolio["net_flows"]
    if net is None:
        ledger = portfolio.get("recorded_cash_flows")
        if not ledger or ledger["status"] != "recorded" or ledger["currency"] != currency:
            return None
        net = ledger["amount"]
    if net is None:
        return None
    estimate = closing - opening - net
    return estimate if math.isfinite(estimate) else None


def _add_return_estimates(portfolio, dataset, history, recorded_flows, start, end):
    # Only fill gaps in the evidence. A failed solver or an invalid base is
    # not a reason to replace a result from confirmed performance inputs.
    missing = {"missing_portfolio", "missing_boundary_valuation", "incomplete_cash_flows", "missing_flow_valuation"}
    needed = [key for key in ("xirr", "twrr") if portfolio[key]["status"] in missing]
    if not needed or portfolio["opening_value"] is None or portfolio["closing_value"] is None:
        return
    if portfolio["net_flows"] is not None:
        # Confirmed coverage applies to the entire interval, even at net zero.
        flows = [row for row in dataset["cash_flows"] if start < row["date"] <= end]
    elif recorded_flows is not None:
        flows = recorded_flows
    else:
        return
    try:
        daily = normalize_cash_flows(flows)
    except BenchmarkError:
        return
    values = {day: value for day, value in history.items() if start <= day <= end}
    values.update({row["date"]: float(row["value"]) for row in (dataset or {}).get("valuations", [])
                   if start <= row["date"] <= end})
    irr, twrr, chart = portfolio_returns(values, daily, start, end)
    for key, metric in (("xirr", irr), ("twrr", twrr)):
        if key in needed:
            portfolio["estimated_" + key] = metric
    return daily, chart if "twrr" in needed else []


def benchmark_comparison(store, account_id="", benchmark_id="sp500", date_from="", date_to="",
                         *, hub_factory=None, run_backfills=None):
    # Return cached results immediately. A separate automatic request can
    # fill market caches, then re-read local inputs in case they changed.
    attempted = set()
    for attempt in range(3):
        market = BenchmarkMarket(hub_factory, lambda: load_fx_histories(store))
        data = _comparison(store, account_id, benchmark_id, date_from, date_to, market)
        jobs = market.backfills()
        pending = [(key, action) for key, action in jobs.items() if key not in attempted]
        if not run_backfills or not pending or attempt == 2:
            return {**data, "market_data_missing": bool(jobs)}
        # A second pass can uncover new dates when mixed-account FX arrives.
        run_backfills(pending)
        attempted.update(jobs)


def _portfolio_period(inputs, history, start, end, transactions, market):
    """Resolve either cutoff from the same evidence, before any index simulation."""
    dataset = inputs["dataset"]
    currency = dataset["currency"] if dataset else inputs["suggested_currency"]
    result, confirmed_flows = portfolio_comparison(dataset, start, end)
    # Retain the original boundaries separately so suggested balances never
    # promote a simulation to a confirmed result.
    portfolio = dict(result["portfolio"])
    for field, day in (("opening", start), ("closing", end)):
        if portfolio[field + "_value"] is not None:
            portfolio[field + "_source"] = "performance"
        elif day in history:
            portfolio[field + "_value"] = history[day]
            portfolio[field + "_source"] = "history"
            result["currency"] = currency
    recorded_flows = None
    if portfolio["net_flows"] is None:
        portfolio["recorded_cash_flows"], recorded_flows = _recorded_cash_flow_preview(
            transactions(), inputs["accounts"], inputs["account_id"], start, end, currency, market)
    portfolio["estimated_gain"] = _estimated_gain(portfolio, result["currency"])
    estimate = _add_return_estimates(portfolio, dataset, history, recorded_flows, start, end)
    return result, confirmed_flows, portfolio, estimate


def _previous_returns(current, previous, start, cutoff):
    """Expose each prior reading without comparing different evidence bases."""
    readings = {"date_from": start, "date_to": cutoff}
    same_flows = (current["net_flows"] is None) == (previous["net_flows"] is None)
    for key in ("xirr", "twrr"):
        metric = previous.get("estimated_" + key, previous[key])
        estimated = "estimated_" + key in previous
        comparable = (same_flows and estimated == ("estimated_" + key in current)
                      and metric["value"] is not None
                      and current.get("estimated_" + key, current[key])["value"] is not None)
        readings[key] = {**metric, "estimated": estimated, "comparable": comparable}
    return readings


def _comparison(store, account_id, benchmark_id, date_from, date_to, market):
    inputs = benchmark_inputs(store, account_id, benchmark_id, market=market)
    dataset = inputs["dataset"]
    currency = dataset["currency"] if dataset else inputs["suggested_currency"]
    history = {row["date"]: row["value"] for row in inputs["suggested_valuations"]
               if inputs["suggested_currency"] == currency}
    days = [row["date"] for row in (dataset or {}).get("valuations", [])]
    start, end = _comparison_dates(days, history, date_from, date_to)

    @cache
    def transactions():
        return investments(store).list_transactions()

    result, confirmed_flows, portfolio, estimate = _portfolio_period(inputs, history, start, end, transactions, market)
    cutoff = max((day for day in chain(days, history) if start < day < end), default=None)
    if cutoff:
        # Recheck coverage at the earlier date. A later deposit cannot establish
        # that an earlier ledger with no classified movements had zero flows.
        _, _, earlier, _ = _portfolio_period(inputs, history, start, cutoff, transactions, market)
        portfolio["previous"] = _previous_returns(portfolio, earlier, start, cutoff)
    index = inputs["index_dataset"]
    entry = next(item for item in BENCHMARKS if item["id"] == benchmark_id)
    chart = estimate[1] if estimate else result["chart"]
    if estimate or portfolio["gain"] is not None:
        flows = estimate[0] if estimate else confirmed_flows
        required = {start, end, *(row["date"] for row in flows)}
        index = market.index(benchmark_id, index, required, chart)
        native = entry["currency"]
        if index is None and market.jobs and currency != native:
            # Fetch missing FX alongside the requested index.
            for day in required.union(row["date"] for row in chart):
                market.quote(native, day)
                market.quote(currency, day)
    add_benchmark(result, index, confirmed_flows, market.quote, entry)
    result["portfolio"] = portfolio
    if estimate:
        simulation = simulate_benchmark(index, currency, start, end, portfolio, flows, chart, market.quote, entry)
        if portfolio["gain"] is None:
            result["estimated_benchmark"] = simulation
        if chart:
            result["estimated_chart"] = chart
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
    entry = next(row for row in catalog() if row["id"] == benchmark_id)
    earliest = date.fromisoformat(entry.get("valid_from", "0001-01-01"))
    if start < earliest:
        raise BenchmarkError("benchmark_invalid_dates")
    since = date.fromordinal(max(earliest.toordinal(), start.toordinal() - 7))
    providers = [p for p in market_hub.providers if p.name in eligible_providers(benchmark_id)]
    if not providers and entry.get("valid_from"):
        raise BenchmarkError("benchmark_refresh_unsupported")
    if not providers:
        raise BenchmarkError("benchmark_provider_not_configured")
    symbol = PROVIDER_SYMBOLS[benchmark_id]
    for provider in providers:
        try:
            rows = index_prices(provider, symbol, since, end, entry["currency"])
            levels = [{"date": row.date.isoformat(), "level": row.close} for row in rows]
            if len(levels) < 2:
                continue
            lock = getattr(store, "_sync_lock", None)
            with lock if lock is not None else nullcontext():
                if load_index(store, benchmark_id) != before:
                    raise BenchmarkError("benchmark_inputs_changed")
                return save_index(store, benchmark_id, {
                    "id": benchmark_id, "name": entry["name"], "currency": entry["currency"], "basis": index_basis(benchmark_id),
                    "source": f"{provider.name}: {symbol}", "levels": levels,
                }, provider=provider.name)
        except BenchmarkError:
            raise
        except Exception:
            # Provider credentials and response bodies never enter API errors.
            continue
    raise BenchmarkError("benchmark_refresh_failed")
