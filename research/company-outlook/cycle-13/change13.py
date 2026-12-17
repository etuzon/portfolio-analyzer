"""Offline worker. Change on one dated statement pair only. No sources, names or outcomes."""

import json
import sys
from decimal import Decimal as Q
from decimal import InvalidOperation

CUT = {
    "acceleration": Q(1),
    "operating": Q(".5"),
    "net": Q(".5"),
    "cash": Q(1),
    "interest": Q(".25"),
    "liquidity": Q(".1"),
}
INDICATORS = (*CUT, "deterioration")
EPS = Q("1e-10")


class Missing(ValueError):
    pass


def classify(value, cut):
    if not value.is_finite():
        raise Missing("basis")
    return "up" if value > cut + EPS else "down" if value < -cut - EPS else "flat"


def get(r, key, issue):
    x = r.get(key)
    if x == "conflict":
        raise Missing("scope")
    try:
        if not isinstance(x, str) or not x.strip():
            raise Missing(issue)
        value = Q(x)
    except InvalidOperation as error:
        raise Missing(issue) from error
    if not value.is_finite():
        raise Missing(issue)
    return value


def ratio(r):
    assets, liabs = [get(r, t, "liquidity") for t in ("assets", "liabs")]
    if assets < 0 or liabs <= 0:
        raise Missing("liquidity")
    return assets / liabs


def overlap(current, previous, key, field, issue):
    if previous["problem"] or previous.get(field) == "":
        return False
    if get(previous, field, issue) != get(current, "prev_" + field, issue):
        raise Missing("recast")
    if field == key and not set(previous[key + "_tags"].split()) & set(
        current["prev_" + key + "_tags"].split()
    ) & set(current[key + "_tags"].split()):
        raise Missing("basis")
    return True


def measure(r, p, t):
    if r["problem"]:
        raise Missing(r["problem"])
    if t in ("acceleration", "liquidity") and p["problem"]:
        raise Missing(p["problem"])
    if t == "liquidity":
        return ratio(r) - ratio(p), True
    den = "ytd" if t in ("cash", "interest") else "sales"
    current, prior = [get(r, prefix + den, "sales") for prefix in ("", "prev_")]
    if min(current, prior) <= 0:
        raise Missing("sales")
    mutual = set(r[den + "_tags"].split()) & set(r["prev_" + den + "_tags"].split())
    if not mutual:
        raise Missing("basis")
    matched = overlap(r, p, den, den, "sales")
    if t == "acceleration":
        old = get(p, "prev_sales", "sales")
        if old <= 0 or not matched:
            raise Missing("sales")
        if not mutual & set(p["sales_tags"].split()) & set(p["prev_sales_tags"].split()):
            raise Missing("basis")
        return 100 * (current / prior - prior / old), True
    issue = "earnings" if t == "net" else t
    x, y = [get(r, prefix + t, issue) for prefix in ("", "prev_")]
    if t == "interest" and min(x, y) < 0:
        raise Missing("interest")
    same = overlap(r, p, den, t, issue)
    return (-100 if t == "interest" else 100) * (x / current - y / prior), same and matched


def calculate(pair):
    r, p = pair
    if r["period"] != p["period"] or int(r["year"]) != int(p["year"]) + 1:
        raise ValueError("Wrong quarter or year")
    out = {}
    for key, limit in CUT.items():
        try:
            change, confirmed = measure(r, p, key)
            label = classify(change, limit)
            out[key] = (label, str(change), "", int(confirmed))
        except Missing as e:
            out[key] = ("", "", str(e), 0)
    selected = [out[k] for k in ("acceleration", "operating", "cash")]
    if all(m[0] for m in selected):
        strikes = sum(m[0] == "down" for m in selected)
        out["deterioration"] = (
            "adverse" if strikes >= 2 else "other",
            str(strikes),
            "",
            min(v[-1] for v in selected),
        )
    else:
        out["deterioration"] = ("", "", "incomplete", 0)
    return out


if __name__ == "__main__":
    values = json.load(sys.stdin)
    print(json.dumps([calculate(pair) for pair in values], allow_nan=False))
