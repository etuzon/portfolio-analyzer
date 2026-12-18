"""Dated schedules for projecting outstanding bond principal."""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import json


class RedemptionConflict(ValueError):
    pass


def normalize_parts(parts, maturity):
    if not isinstance(parts, list) or len(parts) > 120:
        raise ValueError("Enter up to 120 redemption installments")
    if not parts:
        return []
    if not maturity:
        raise ValueError("Save a bond maturity date before adding installments")
    end = date.fromisoformat(maturity)
    scheduled = {}
    for part in parts:
        if not isinstance(part, dict):
            raise ValueError("Enter a valid installment date and percentage")
        try:
            raw_date = part["date"]
            day = (datetime.strptime(raw_date, "%d/%m/%Y").date() if "/" in raw_date
                   else date.fromisoformat(raw_date))
            percent = Decimal(str(part["percent"]))
            if not percent.is_finite() or not 0 < percent < 100 or percent != percent.quantize(Decimal("0.0001")):
                raise ValueError
        except (ValueError, TypeError, KeyError, InvalidOperation):
            raise ValueError("Enter a valid installment date and percentage") from None
        if day >= end:
            raise ValueError("Installment dates must be before maturity")
        if day in scheduled:
            raise ValueError("Each installment needs a different date")
        scheduled[day] = percent
    if sum(scheduled.values()) >= 100:
        raise ValueError("Installments must leave some principal for maturity")
    return [{"date": day.isoformat(), "percent": float(percent)} for day, percent in sorted(scheduled.items())]


def saved_parts(value, maturity):
    return normalize_parts(json.loads(value), maturity)


def remaining_parts(parts, maturity, today):
    entries = [(date.fromisoformat(row["date"]), Decimal(str(row["percent"]))) for row in parts]
    entries.append((maturity, 100 - sum(percent for _, percent in entries)))
    return [(day, percent) for day, percent in entries if day >= today]
