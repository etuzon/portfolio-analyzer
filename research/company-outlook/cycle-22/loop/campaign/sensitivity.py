"""Cycle 30 only. Fixed discovery test on the exposed US ledger. Requires NumPy."""
from collections import Counter
from datetime import date
import json
import math

import numpy as np

from audit import rows

CORE = "flat q3 nine annual median shared".split()
SEED = 301217
DRAWS = 10000


def inputs(r):
    year = int(r["year"])
    cutoff = date(year, 12, 12)
    for label in ("q3", "nine", "annual"):
        if not r[label+"_date"] or not r[label+"_url"] or date.fromisoformat(r[label+"_date"]) > cutoff:
            return "missing or late input"
    if r["q3_url"] != r["nine_url"]:
        return "unmatched origin filing"
    fields = "raw_prev_sales raw_sales raw_prev_gross raw_gross c_sales_nine c_sales_q3".split()
    if not all(r[k] for k in fields):
        return "missing leverage input"
    before, current, prev_gross, gross, growth, quarter = [float(r[k]) for k in fields]
    if min(before, current) <= 0 or min(growth, quarter) <= -100:
        return "nonpositive sales"
    if not math.isclose(quarter, 100*(current-before)/before, abs_tol=1e-9):
        return "quarterly basis mismatch"
    if not all(r["c_profit_"+k] for k in CORE):
        return "missing benchmark"
    p = {k: float(r["c_profit_"+k]) for k in CORE}
    p.update(candidate=growth*prev_gross/before, fixed19=quarter*gross/current,
             prior_q3=quarter*prev_gross/before, current_nine=growth*gross/current)
    if r["c_profit_product"]:
        p["product"] = float(r["c_profit_product"])
    if not all(map(math.isfinite, p.values())) or p["flat"] != 0:
        raise ValueError("Inconsistent control")
    return p


def collect(data):
    exclusions = Counter()
    pairs = []
    for r in data:
        p = inputs(r)
        if isinstance(p, str):
            exclusions[p] += 1
            continue
        if not all(r[k] for k in "out_profit outcome published prev_sales sales op prev_op".split()):
            exclusions["unknown outcome"] += 1
            continue
        y = int(r["year"])
        if not date(y+2, 1, 1) <= date.fromisoformat(r["published"]) <= date(y+2, 6, 30):
            exclusions["outside outcome window"] += 1
            continue
        if min(int(r["prev_sales"]), int(r["sales"])) <= 0:
            exclusions["nonpositive target sales"] += 1
            continue
        actual = 100*(int(r["op"])-int(r["prev_op"]))/int(r["prev_sales"])
        if not math.isclose(actual, float(r["out_profit"]), abs_tol=1e-9):
            raise ValueError("Outcome mismatch")
        pairs.append((r, p, actual))
    return pairs, exclusions


def clusters(pairs, key):
    return np.unique([r[key] for r, _, _ in pairs], return_inverse=True)[1]


def compare(pairs):
    actual = np.array([v for _, _, v in pairs])
    errors = {k: np.array([p[k] for _, p, _ in pairs]) - actual
              for k in pairs[0][1] if all(k in p for _, p, _ in pairs)}
    def describe(k, e):
        delta = abs(errors["candidate"]) - abs(e)
        return dict(mae=abs(e).mean(), median=np.median(abs(e)), bias=e.mean(),
                    correct_sign=int(sum(np.sign([p[k] for _, p, _ in pairs]) == np.sign(actual))),
                    candidate_wins=int(sum(delta < 0)), losses=int(sum(delta > 0)),
                    ties=int(sum(delta == 0)), candidate_minus_control=delta.mean())
    return {k: describe(k, e) for k, e in errors.items()}


def stability(pairs):
    d = np.array([abs(p["candidate"]-y)-abs(y) for _, p, y in pairs])
    g, t = (clusters(pairs, key) for key in ("group", "year"))
    rng = np.random.default_rng(SEED)
    draws = []
    for _ in range(DRAWS):
        w = np.ones(len(d))
        for ix in (g, t):
            n = int(max(ix))+1
            w *= np.bincount(rng.integers(n, size=n), minlength=n)[ix]
        if w.sum():
            draws.append(np.average(d, weights=w))
    result = dict(draws=len(draws), interval=np.quantile(draws, [.025, .975]).tolist())
    for key in ("year", "group", "sector"):
        ids = clusters(pairs, key)
        v = [d[ids != k].mean() for k in np.unique(ids)]
        result[key] = dict(count=len(v), omit_range=[min(v), max(v)])
    return result


def report(data):
    pairs, excluded = collect(data)
    summary = dict(attempts=len(data), matched=len(pairs), exclusions=excluded)
    if (len(set(r["year"] for r, _, _ in pairs)) != 5 or
            len({r["id"] for r, _, _ in pairs}) == len(pairs) or
            any(len(set(r[k] for r, _, _ in pairs)) < 2 for k in ["sector", "group"])):
        return summary | {"skip": "Insufficient coverage"}
    product = [row for row in pairs if "product" in row[1]]
    summary.update(core=compare(pairs), stability=stability(pairs),
                   product_n=len(product), product=compare(product) if product else None)
    # Fixed first and last by origin, CIK. No selection on size of error.
    ordered = sorted(pairs, key=lambda row: (row[0]["year"], row[0]["id"]))
    fields = "name id year q3_url q3_date raw_prev_gross raw_prev_sales c_sales_nine outcome published op prev_op prev_sales".split()
    summary["examples"] = [{k: r[k] for k in fields} | {"forecast": p["candidate"], "actual": y}
                           for r, p, y in (ordered[0], ordered[-1])]
    return summary


if __name__ == "__main__":
    print(json.dumps(report(rows()), allow_nan=False, indent=2))
