"""Only the nominated baseline facts enter this forecasting process. No imports from app or prior studies."""

from statistics import median
from collections import Counter, defaultdict
from math import log, isfinite
from itertools import groupby
import json, sys

REVENUE = (
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "SalesRevenueNet",
)


def finite(n):
    return type(n) in (float, int) and isfinite(n)


def unique(xs):
    return xs[0] if xs and all(finite(x) and x == xs[0] for x in xs) else None


def sign(g, m):
    if not finite(g) or not finite(m):
        return None
    if g > 1 + 1e-10 and m > 0.5 + 1e-10:
        return "positive"
    if g < -1 - 1e-10 and m < -0.5 - 1e-10:
        return "negative"
    return "neutral"


def assign(a, peers, mode="base"):
    if not peers:
        return None
    g = []
    m = []
    for p in [a, *peers]:
        n = p["ni"]
        if mode != "base":
            if p["group"] is not None:
                n = p["group"]
            elif mode == "strict":
                return None
        if not finite(n) or not all(
            finite(p[k]) and p[k] > 0 for k in ("sales", "prior")
        ):
            return None
        g.append(100 * (p["sales"] / p["prior"] - 1))
        m.append(100 * n / p["sales"])
    return sign(g[0] - median(g[1:]), m[0] - median(m[1:]))


def parse(row):
    vals = defaultdict(lambda: defaultdict(list))
    for typ, unit, t, y, v in row["values"]:
        vals[typ, unit][t, y].append(v)
    options = []
    for (typ, unit), q in sorted(vals.items()):
        y = row["y"]
        tags = REVENUE if typ == "us-gaap" else ("Revenue",)
        support = set(tags)
        for z in [y, y - 1]:
            support.intersection_update(t for t, a in q if a == z)
        if not support:
            continue
        sales, prior = [
            unique(
                [
                    x
                    for t in tags
                    + ("RevenueFromContractWithCustomerIncludingAssessedTax",)
                    for x in q[t, z]
                ]
            )
            for z in (y, y - 1)
        ]
        net = unique(
            q[
                "NetIncomeLoss"
                if typ == "us-gaap"
                else "ProfitLossAttributableToOwnersOfParent",
                y,
            ]
        )
        if net is None or min(sales or 0, prior or 0) <= 0:
            continue
        ppe = unique(
            q[
                "PropertyPlantAndEquipmentNet"
                if typ == "us-gaap"
                else "PropertyPlantAndEquipment",
                y - 1,
            ]
        )
        assets = unique(q["Assets", y - 1])
        cap = ppe / assets if (assets or 0) > 0 and ppe != None and ppe >= 0 else None
        options.append(
            dict(
                typ=typ,
                unit=unit,
                tags=sorted(support),
                sales=sales,
                prior=prior,
                ni=net,
                group=unique(q["ProfitLoss", y]),
                capital=cap,
            )
        )
    if len(options) != 1:
        return dict(error="missing_or_conflicting" if not options else "multiple_units")
    return options[0]


def predict(rows):
    eligible = defaultdict(list)
    for a in rows:
        assert "actual" not in a and all(
            t[-2] in {a["y"], a["y"] - 1} for t in a["values"]
        )
        a.update(parse(a))
        if "error" not in a:
            eligible[a["sic"], a["typ"], a["unit"]].append(a)
    for group in eligible.values():
        counts = Counter(a["sales"] for a in group)
        pool = [a for a in group if counts[a["sales"]] == 1]
        for a in group:
            if counts[a["sales"]] > 1:
                a["error"] = "duplicate_sales"
                continue
            if len(pool) < 3:
                a["error"] = "fewer_than_two"
                continue
            peers = sorted(
                [z for z in pool if z != a],
                key=lambda z: (abs(log(z["sales"] / a["sales"])), z["k"]),
            )
            ps = peers[:2]
            pp = [z for z in peers if z["capital"] != None and a["capital"] != None]
            pp = (
                sorted(pp, key=lambda z: abs(z["capital"] - a["capital"]))[:2]
                if len(pp) >= 2
                else []
            )
            base = assign(a, ps)
            tier = sum(assign(a, [p]) == base for p in ps)
            a.update(
                peers=[p["k"] for p in ps],
                proposed=[p["k"] for p in pp],
                tier=tier,
                calls=dict(
                    persistence=base,
                    normalized=assign(a, ps, "partial"),
                    strict=assign(a, ps, "strict"),
                    peer=assign(a, pp),
                    combined=assign(a, pp, "partial"),
                    neutral="neutral",
                    agree=base if tier == 2 else None,
                ),
            )
    return rows


if __name__ == "__main__":
    batch = json.load(sys.stdin)
    assert len(set(a["y"] for a in batch)) == 1
    print(
        json.dumps(
            predict(batch), sort_keys=True, allow_nan=False, separators=(",", ":")
        )
    )
