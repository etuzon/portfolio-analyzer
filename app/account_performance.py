"""Dated net-equity profit and end-of-day Modified Dietz returns."""
from __future__ import annotations

from bisect import bisect_right
from collections import defaultdict
from datetime import date, timedelta
import math


MAX_MARK_AGE_DAYS = 7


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
