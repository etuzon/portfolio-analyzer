"""Pure first-accession and USD period readers for the separate Cycle 11 panels."""

import math
import re
from statistics import median

SALES = {"Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"}
TAX = "RevenueFromContractWithCustomerIncludingAssessedTax"
NCI = "NetIncomeLossAttributableToNoncontrollingInterest"
PPE = "PropertyPlantAndEquipmentNet"
EVENTS = {"1.03", "2.01", "4.02", "5.01"}
FIELDS = (
    "filingDate",
    "acceptanceDateTime",
    "accessionNumber",
    "form",
    "reportDate",
    "primaryDocument",
    "items",
)
MISSING = (None, "missing")
TOL = 1e-10


def history(data, start, stop):
    if any(part["filingTo"] >= start and part["filingFrom"] <= stop for part in data["filings"]["files"]):
        return None
    recent = data["filings"]["recent"]
    return [
        dict(zip(FIELDS, row, strict=True))
        for row in sorted(zip(*(recent[key] for key in FIELDS), strict=True))
        if start <= row[0] <= stop
    ]


def first(records, form, start, end):
    return next((r for r in records if r["form"] == form and start <= r["filingDate"] <= end), None)


def flagged(records):
    for row in records:
        base = row["form"].removesuffix("/A")
        if (
            base.startswith(("15-", "25"))
            or base == "8-K"
            and EVENTS.intersection(v.strip() for v in row["items"].split(","))
        ):
            yield row


def link(k, r):
    doc = r["primaryDocument"]
    number = r["accessionNumber"].replace("-", "")
    assert re.fullmatch(r"[0-9]{18}", number) and re.fullmatch(r"[a-zA-Z0-9._-]+", doc)
    return f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{number}/{doc}"


def contacts(data):
    address = data["addresses"]["business"]
    phone = re.sub(r"\D", "", data["phone"] or "")[-10:]
    if len(phone) == 10 and len(set(phone)) > 1:
        yield ("phone", phone)
    street = re.sub("[^A-Z0-9]", "", (address["street1"] or "").upper())
    postal = (address["zipCode"] or "")[:5]
    if street and postal:
        yield ("street", street, postal)


def values(data, src, period, concept, start, end):
    amounts = data.get("facts", {}).get("us-gaap", {}).get(concept, {}).get("units", {})
    for unit in ("USD", "usd"):
        for v in amounts.get(unit, []):
            if (v.get("accn"), v.get("filed"), v.get("form"), v.get("fp"), v.get("start"), v["end"]) == (
                src["accessionNumber"],
                src["filingDate"],
                src["form"],
                period,
                start,
                end,
            ):
                yield v["val"]


def unique(raw):
    values = list(raw)
    if not values:
        return MISSING
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in values):
        return None, "invalid"
    if len(set(values)) != 1:
        return None, "conflicting"
    return values[0], "reported"


def amounts(data, src, period, year, start, end):
    if not src:
        return "no_original"
    if src["reportDate"] != f"{year}-{end}":
        return "period"
    tags = SALES.copy()
    output = {}
    for y, field in [(year, "sales"), (year - 1, "prior_sales")]:
        raw = {
            t: list(values(data, src, period, t, f"{y}-{start}", f"{y}-{end}")) for t in sorted(SALES | {TAX})
        }
        tags.intersection_update(t for t, v in raw.items() if v)
        amount, state = unique(v for group in raw.values() for v in group)
        if amount is None:
            return field + "_" + state
        if amount <= 0:
            return field + "_nonpositive"
        output[field] = amount
    if not tags:
        return "sales_concept"
    output["tags"] = " ".join(sorted(tags))
    for field, tag in [("net_income", "NetIncomeLoss"), ("profit_loss", "ProfitLoss"), ("nci", NCI)]:
        x, status = unique(values(data, src, period, tag, f"{year}-{start}", f"{year}-{end}"))
        if field == "net_income" and x is None:
            return field + "_" + status
        output[field] = x
        output[field + "_status"] = status
    output["residual"] = (
        output["profit_loss"] - output["net_income"] - output["nci"]
        if output["profit_loss"] is not None and output["nci"] is not None
        else None
    )
    return output


def direction(g, m):
    if g > 1 + TOL and m > 0.5 + TOL:
        return "positive"
    if g < -1 - TOL and m < -0.5 - TOL:
        return "negative"
    return "neutral"


def signal(entries, group_profit=False):
    assert len(entries) in (3, 4)

    def margin(r):
        n = r["profit_loss"] if group_profit and r["profit_loss"] is not None else r["net_income"]
        return 100 * n / r["sales"]

    def gap(v):
        return v[0] - median(v[1:])

    g = gap([100 * (r["sales"] / r["prior_sales"] - 1) for r in entries])
    m = gap([margin(r) for r in entries])
    return direction(g, m), g, m
