"""Fixed nominal Treasury cash flows per $100 face, without market yields.

31 CFR 356.30: roll payments to the next Federal Reserve business day without
extra interest. The Fed stays open on Fridays preceding Saturday holidays.
References: treasurydirect.gov/files/laws-and-regulations/auction-regulations-uoc/
31-cfr-part-356.pdf and frbservices.org/about/holiday-schedules/.
"""
import calendar
import math
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation


def _nth_weekday(year, month, weekday, occurrence):
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (occurrence - 1))


def fed_business_day(day):
    """Following convention using the Federal Reserve Bank holiday calendar."""
    while True:
        year = day.year
        holidays = {_nth_weekday(year, 1, 0, 3), _nth_weekday(year, 2, 0, 3),
                    _nth_weekday(year, 9, 0, 1), _nth_weekday(year, 10, 0, 2),
                    _nth_weekday(year, 11, 3, 4)}
        may_end = date(year, 5, 31)
        holidays.add(may_end - timedelta(days=may_end.weekday()))
        for month, number in ((1, 1), (6, 19), (7, 4), (11, 11), (12, 25)):
            holiday = date(year, month, number)
            holidays.add(holiday)
            if holiday.weekday() == 6:
                holidays.add(holiday + timedelta(days=1))
        if day.weekday() < 5 and day not in holidays:
            return day
        day += timedelta(days=1)


def fixed_coupon_cashflows(row, *, as_of, first_payment):
    """Accept only explicit, regular, semiannual fixed nominal debt terms.

    An incomplete/odd first coupon, TIPS, floater or callable issue gets no
    generated schedule. Auction prices/yields play no part in this calculation.
    """
    if (row.get("securityType") not in {"Note", "Bond"}
            or any(row.get(field) != "No" for field in ("floatingRate", "inflationProtected", "callable"))
            or row.get("frequencyOfInterestPayments") != "Semi-Annual"
            or row.get("firstInterestPaymentLength") != "Normal"):
        return None
    try:
        maturity = date.fromisoformat(str(row.get("maturityDate"))[:10])
        dated = date.fromisoformat(str(row.get("datedDate"))[:10])
        issue = date.fromisoformat(str(row.get("issueDate"))[:10])
        rate = Decimal(str(row.get("interestRate")))
        payment = Decimal(str(row.get("standardInterestPayment")))
        denominator = Decimal(str(row.get("standardInterestPaymentPerAmount")))
        if (not all(v.is_finite() for v in (rate, payment, denominator)) or denominator <= 0
                or rate <= 0 or not math.isfinite(float(rate)) or payment / denominator * 100 != rate / 2
                or not dated <= issue <= as_of or maturity <= dated):
            return None
    except (ValueError, InvalidOperation):
        return None
    # Bind the coupon anchor to the offering announcement, not February 28
    # alone: an August 31 first payment distinguishes month-end from the 28th.
    try:
        first = date.fromisoformat(first_payment)
    except (ValueError, TypeError):
        return None
    month_end = (first.day == calendar.monthrange(first.year, first.month)[1]
                 and maturity.day == calendar.monthrange(maturity.year, maturity.month)[1])
    if (not dated < first <= maturity or (maturity.month - first.month) % 6
            or (not month_end and maturity.day != first.day)):
        return None
    # Ambiguous February-only anchors do not establish the leap-year rule.
    if month_end and first.month == 2 and first.day == 28 and maturity.month == 2 and maturity.day == 28:
        return None
    flows, earliest = [], None
    for offset in range(0, 61):
        month_index = maturity.year * 12 + maturity.month - 1 - offset * 6
        year, month = divmod(month_index, 12)
        month += 1
        day = calendar.monthrange(year, month)[1] if month_end else maturity.day
        try:
            scheduled = date(year, month, day)
        except ValueError:
            return None
        if scheduled <= dated:
            # Reject an irregular first period even when another API flag
            # erroneously describes it as normal.
            return sorted(flows, key=lambda leg: leg["date"]) if scheduled == dated and earliest == first and flows else None
        earliest = scheduled
        paid = fed_business_day(scheduled)
        if paid > as_of:
            amount = rate / 2 + (100 if offset == 0 else 0)
            flows.append({"date": paid.isoformat(), "amount": float(amount)})
    return None
