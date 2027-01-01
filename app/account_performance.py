"""Dated net-equity profit and end-of-day Modified Dietz returns."""
from __future__ import annotations

from bisect import bisect_right
from calendar import monthrange
from collections import defaultdict
from datetime import date, timedelta
import math


MAX_MARK_AGE_DAYS = 7
MAX_CARD_RANGE_DAYS = 3660


def card_period_dates(period, today, start=None, end=None):
    if period == "custom":
        if (start is None or end is None or not date.min < start <= end <= today
                or (end - start).days >= MAX_CARD_RANGE_DAYS):
            raise ValueError("Invalid portfolio card date range")
        return start, end
    if start is not None or end is not None:
        raise ValueError("Explicit dates require a custom period")
    month_start = today.replace(day=1)
    year_start = today.replace(month=1, day=1)
    if period == "month":
        return month_start, today
    if period == "last_month":
        last_day = month_start - timedelta(days=1)
        return last_day.replace(day=1), last_day
    if period == "last_30_days":
        return today - timedelta(days=29), today
    if period == "last_365_days":
        return today - timedelta(days=364), today
    if period == "ytd":
        return year_start, today
    if period == "last_year":
        last_day = year_start - timedelta(days=1)
        return last_day.replace(month=1, day=1), last_day
    raise ValueError("Invalid portfolio card period")


def average_monthly_profit(profit, start, end):
    if profit is None:
        return None
    cursor = start
    fractions = []
    while cursor <= end:
        days = monthrange(cursor.year, cursor.month)[1]
        last = min(cursor.replace(day=days), end)
        fractions.append(((last - cursor).days + 1) / days)
        cursor = last + timedelta(days=1)
    average = profit / math.fsum(fractions)
    return average if math.isfinite(average) else None


def _historical_rate_reader(histories):
    observations = {
        currency: ([date.fromisoformat(row["date"]) for row in history["rates"]],
                   [row["rate"] for row in history["rates"]])
        for currency, history in histories.items()
        if not history.get("invalid")
    }

    def rate(currency, day):
        if currency == "ILS":
            return 1.0
        days, rates = observations.get(currency, ([], []))
        index = bisect_right(days, day) - 1
        if index >= 0 and (day - days[index]).days <= MAX_MARK_AGE_DAYS:
            return rates[index]
        return None

    return rate


def period_fx_histories(accounts, dates, saved, *, cached_fx, missing_fx, dashboard=False):
    """Layer dated provider evidence below the saved local FX observations."""
    if cached_fx is None:
        return saved
    currencies = {account["currency"] for account in accounts}
    if not dashboard and len(currencies) <= 1:
        return saved
    histories = dict(saved)
    start = date.fromordinal(max(1, dates[0].toordinal() - MAX_MARK_AGE_DAYS))
    for currency in sorted(currencies - {"ILS"}):
        current = saved.get(currency, {})
        if current.get("invalid") or len(currency) != 3 or not currency.isalpha():
            continue
        observations = {row["date"]: row for row in cached_fx(currency, start, dates[-1])}
        observations.update((row["date"], row) for row in current.get("rates", []))
        histories[currency] = {**current, "rates": [observations[key] for key in sorted(observations)]}
    if missing_fx is not None:
        rate = _historical_rate_reader(histories)
        for currency in sorted(currencies - {"ILS"}):
            if currency not in histories or histories[currency].get("invalid"):
                continue
            scoped = [account for account in accounts if account["currency"] == currency]
            required = {day for field, day in (("opening", dates[0]), ("closing", dates[-1]))
                        if any(account[field] != 0 for account in scoped)}
            if dashboard and len(currencies) > 1:
                required.update(day for day in dates if any(account["values"].get(day) != 0 for account in scoped))
            required.update(flow["date"] for account in scoped for flow in account["flows"] if flow["amount"])
            gaps = [day for day in required if rate(currency, day) is None]
            if gaps:
                first = date.fromordinal(max(1, min(gaps).toordinal() - MAX_MARK_AGE_DAYS))
                missing_fx(currency, first, max(gaps))
    return histories


def _scoped_flows(accounts):
    grouped = defaultdict(float)
    for account in accounts:
        for flow in account["flows"]:
            grouped[flow["date"], flow["currency"]] += flow["amount"]
    # Same-day movements in one currency share an FX rate and time weight.
    return [(day, currency, amount) for (day, currency), amount in grouped.items() if amount]


def _summary(accounts, currency, opening, closing, rate_reader=None):
    row = dict(currency=currency, opening_value=None, closing_value=None,
               net_flows=None, profit=None, return_percent=None, reasons=[])
    if not accounts:
        row["reasons"] = ["no_accounts"]
        return row
    if any(account.get("carried_cash_balance") for account in accounts):
        row["carried_cash_balance"] = True
    if carried_dates := [account["oldest_carried_price_date"] for account in accounts if account.get("oldest_carried_price_date")]:
        row["oldest_carried_price_date"] = min(carried_dates)
    if purchase_dates := [account["oldest_bond_purchase_price_date"] for account in accounts
                          if account.get("oldest_bond_purchase_price_date")]:
        row["oldest_bond_purchase_price_date"] = min(purchase_dates)
    if order_dates := [account["oldest_imported_bond_price_date"] for account in accounts
                       if account.get("oldest_imported_bond_price_date")]:
        row["oldest_imported_bond_price_date"] = min(order_dates)

    def convert(amount, native, day):
        if amount is None or amount == 0 or rate_reader is None:
            return amount
        rate = rate_reader(native, day)
        return amount * rate if rate is not None else None

    def total(amounts):
        if any(amount is None for amount in amounts):
            return None
        result = sum(amounts)
        return result if math.isfinite(result) else None

    start_values = [convert(account["opening"], account["currency"], opening) for account in accounts]
    end_values = [convert(account["closing"], account["currency"], closing) for account in accounts]
    row["opening_value"], row["closing_value"] = total(start_values), total(end_values)
    flows = _scoped_flows(accounts)
    reasons = list(dict.fromkeys(reason for account in accounts for reason in account["reasons"]))
    flow_amounts = [convert(amount, native, day) for day, native, amount in flows]
    if rate_reader is not None and (
        any(account["opening"] is not None and value is None for account, value in zip(accounts, start_values))
        or any(account["closing"] is not None and value is None for account, value in zip(accounts, end_values))
        or any(amount is None for amount in flow_amounts)
    ):
        reasons.append("missing_historical_fx")
    if not set(reasons).intersection({"unclassified_cash_adjustment", "invalid_cash_history", "mixed_transaction_currencies"}):
        row["net_flows"] = total(flow_amounts)
    row["reasons"] = reasons
    if reasons:
        return row
    start, end, net = row["opening_value"], row["closing_value"], row["net_flows"]
    if start is None or end is None or net is None or not math.isfinite(end - start - net):
        reasons.append("invalid_cash_history")
        return row
    row["profit"] = end - start - net
    days = (closing - opening).days
    capital = start + sum(amount * ((closing - day).days / days)
                          for (day, _, _), amount in zip(flows, flow_amounts))
    if capital <= 0:
        reasons.append("non_positive_capital")
        return row
    percentage = row["profit"] / capital * 100
    if not math.isfinite(capital) or not math.isfinite(percentage):
        reasons.append("invalid_cash_history")
        return row
    row["return_percent"] = percentage
    return row


def summarize_period(accounts, opening, closing, fx_histories):
    by_currency = defaultdict(list)
    rows = []
    for account in accounts:
        by_currency[account["currency"]].append(account)
        rows.append({"account_id": account["account_id"], "label": account["label"],
                     **_summary([account], account["currency"], opening, closing)})
    subtotals = [_summary(group, currency, opening, closing)
                 for currency, group in sorted(by_currency.items())]
    total = subtotals[0] if len(subtotals) == 1 else _summary(
        accounts, "ILS", opening, closing, _historical_rate_reader(fx_histories))
    return {"date_from": (opening + timedelta(days=1)).isoformat(),
            "opening_date": opening.isoformat(), "date_to": closing.isoformat(),
            "accounts": rows, "total": total, "currency_totals": subtotals}


def dashboard_period_details(accounts, dates, summary, histories):
    """Historical account equity in the report currency and denomination translation in ILS."""
    rate = _historical_rate_reader(histories)
    currency = summary["total"]["currency"]

    def convert(amount, native, day, target=currency):
        if amount is None or amount == 0 or native == target:
            return amount
        quote = rate(native, day)
        return amount * quote if quote is not None else None

    def complete_sum(values):
        if not values or any(v is None for v in values):
            return None
        result = sum(values)
        return result if math.isfinite(result) else None

    trend = [{"date": day.isoformat(), "value": complete_sum([
        convert(account.get("values", {}).get(day), account["currency"], day)
        for account in accounts])} for day in dates]

    # Preserve both deposit and withdrawal markers when they fall on the same day.
    selected = {account["account_id"] for account in accounts}
    movements = defaultdict(list)
    for account in accounts:
        for flow in account["flows"]:
            if flow.get("counterparty") in selected:
                continue
            direction = "in" if flow["amount"] > 0 else "out"
            movements[flow["date"], direction].append(convert(flow["amount"], flow["currency"], flow["date"]))
    flows = [{"date": day.isoformat(), "direction": direction, "amount": complete_sum(amounts), "currency": currency}
             for (day, direction), amounts in sorted(movements.items())]

    # The interaction of native investment returns and exchange rates is assigned
    # to investment profit by translating native profit at the closing rate.
    profit_ils = _summary(accounts, "ILS", dates[0], dates[-1], rate)["profit"]
    translated = [convert(row["profit"], row["currency"], dates[-1], "ILS") for row in summary["currency_totals"]]
    native_in_ils = complete_sum(translated)
    fx = profit_ils - native_in_ils if profit_ils is not None and native_in_ils is not None else None
    return {"trend": trend, "flows": flows,
            "fx_impact": {"amount": fx if fx is not None and math.isfinite(fx) else None, "currency": "ILS"}}
