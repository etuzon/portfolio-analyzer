"""Compare growth and margins on exact USD periods from one original filing."""
from math import isfinite
from statistics import median
from population import store
from engine import direction
from predictions import SALES

TAGS = (*SALES, store.ADDITIONAL)
INTERVALS = {"nine": ("01-01", "09-30"), "third": ("07-01", "09-30"),
             "second": ("04-01", "06-30"), "annual": ("01-01", "12-31")}
MAIN = ("nine", "third", "v6", "persistence", "neutral")


def amounts(row, part):
    if not row.get("accession"):
        return "no_original"
    start, end = INTERVALS[part]
    year = row["fiscal_year"]
    support = set(SALES)
    values = []
    for y in (year, year - 1):
        period = [(t, v) for t, s, e, v in row["facts"] if (s, e) == (f"{y}-{start}", f"{y}-{end}")]
        if any(type(v) not in (float, int) or not isfinite(v) for t, v in period
               if t in TAGS or (y == year and t == "NetIncomeLoss")):
            return "invalid_amount"
        sales = {v for t, v in period if t in TAGS}
        if len(sales) != 1 or min(sales) <= 0:
            return "missing_or_conflicting_sales"
        values.append(sales.pop())
        support.intersection_update(t for t, _ in period)
        if y == year:
            profit = {v for t, v in period if t == "NetIncomeLoss"}
            if len(profit) != 1:
                return "missing_or_conflicting_income"
            income = profit.pop()
    if not support:
        return "sales_basis"
    return dict(current=values[0], prior=values[1], profit=income, tags=" ".join(sorted(support)))


def fourth(annual, interim, base_sales):
    fy, nine = amounts(annual, "annual"), amounts(interim, "nine")
    if isinstance(fy, str) or isinstance(nine, str):
        return "absent_basis"
    if fy["prior"] != base_sales:
        return "annual_recast"
    shared = set(fy["tags"].split()) & set(nine["tags"].split())
    if not shared:
        return "different_sales_concept"
    year = annual["fiscal_year"]
    assert year == interim["fiscal_year"]
    expected = {(year, "sales"): nine["current"], (year-1, "sales"): nine["prior"],
                (year, "income"): nine["profit"]}
    for t, s, e, v in annual["facts"]:
        for (y, kind), number in expected.items():
            if (s, e) == (f"{y}-01-01", f"{y}-09-30"):
                if (t in TAGS if kind == "sales" else t == "NetIncomeLoss") and v != number:
                    return "interim_recast"
    residual = {f: fy[f] - nine[f] for f in ("current", "prior", "profit")}
    if min(residual["current"], residual["prior"]) <= 0:
        return "nonpositive_residual"
    return dict(**residual, tags=" ".join(sorted(shared)))


def compare(values):
    assert 3 <= len(values) <= 4
    data = []
    for a in values:
        if isinstance(a, str):
            return None
        s = a["current"]
        data.append(dict(revenue_growth_percent=100*(s-a["prior"])/a["prior"],
                         net_margin_percent=100*a["profit"]/s))
    metrics = [data[0][key] - median(v[key] for v in data[1:]) for key in data[0]]
    label = direction(data)
    assert label in {"positive", "neutral", "negative"}
    return label, *metrics


def ids(r):
    return [r["cik"], *r["peers"].split()]
