"""Compare choices of sales and net income against the frozen Q3 2026 forecast inputs."""

import gzip
import json
from decimal import Decimal as D
from runpy import run_path

from archive import HERE, PREV, STUDIES, members, output, read, targets

AUDIT = run_path(str(STUDIES / "cycle-2/finance_check.py"))
SPREAD = AUDIT["spreads"]
JOINT = AUDIT["joint_direction"]
ANNUAL = {
    "sales": (12, 20),
    "earnings": (10, 30),
    "margin": (10, 20),
    "cash": (5, 15),
    "leverage": (2, 30),
    "liquidity": (1, D(".8")),
    "change": (5, 5),
}


def component(value, weight, spread=20):
    return round(max(D(0), min(D(weight), D(weight) / 2 * (1 + value / spread))), 1)


def total(spreads):
    return sum(component(spreads[k], *spec) for k, spec in ANNUAL.items())


def normalize(pts, weight):
    score = round(pts * 100 / weight, 1)
    return score, "positive" if score >= 65 else "negative" if score < 35 else "neutral"


def models(a, q):
    g = component(q["sales"], 12)
    m = component(q["margin"], 10)
    results = {
        "annual_points": a,
        "growth_gap": q["sales"],
        "margin_gap": q["margin"],
        "third": JOINT(q),
        "growth_points": g,
        "margin_points": m,
    }
    for key, pts, weight in (
        ("v6", a, 45),
        ("growth", a + g, 57),
        ("margin", a + m, 55),
        ("both", a + g + m, 67),
        ("flat_growth", a + 6, 57),
        ("flat_margin", a + 5, 55),
        ("flat_both", a + 11, 67),
    ):
        results[key + "_score"], results[key] = normalize(pts, weight)
    return results


def periods():
    current = {k for t in targets() for k in members(t)}
    records = {}
    for f in ["cycle-2/forward", "cycle-3/prospective"]:
        with gzip.open(STUDIES / (f + "-baseline.jsonl.gz")) as fh:
            for r in map(json.loads, fh):
                key = r["cik"]
                if key in current:
                    assert key not in records and r["end"] == "2025-12-31"
                    records[key] = AUDIT["metrics"](r)[0]
    assert set(records) == current
    return records


def review():
    rows = {x["cik"]: x for x in read(HERE / "amounts.csv")}
    raw = periods()
    assert rows.keys() == raw.keys()
    prior = {
        x["cik"]: x
        for p in ("original", "screened")
        for x in read(PREV / f"shadow-{p}.csv")
    }
    for target in targets():
        ref = prior[target["cik"]]
        group = members(target)
        a = total(SPREAD([raw[k] for k in group]))
        for col in ("base", "ProfitLoss", "continuing_parent", "prior_original"):
            rates, changed = [], []
            for k in group:
                r = rows[k]
                x, y, net = (
                    D(r[n]) for n in ("sales_usd", "prior_usd", "NetIncomeLoss")
                )
                if col == "prior_original" and r["changed_sales"] == "1":
                    y = D(r["original_prior_usd"])
                    changed.append(k)
                elif (
                    col in ("ProfitLoss", "continuing_parent")
                    and r[col]
                    and D(r[col]) != net
                ):
                    net = D(r[col])
                    changed.append(k)
                rates.append({"sales": 100 * (x - y) / y, "margin": 100 * net / x})
            test = models(a, SPREAD(rates))
            if col == "base":
                base = test
                assert D(ref["score"]) == base["v6_score"]
                assert (ref["v6"], ref["third"]) == (base["v6"], base["third"])
                assert abs(D(ref["third_growth"]) - base["growth_gap"]) < D("1e-8")
                assert abs(D(ref["third_margin"]) - base["margin_gap"]) < D("1e-8")
            yield dict(
                panel=target["panel"],
                cik=target["cik"],
                name=target["name"],
                peers=target["peers"],
                variant=col,
                changed=" ".join(changed),
                **test,
                quarter_switched=int(test["third"] != base["third"]),
                both_switched=int(test["both"] != base["both"]),
            )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cases = list(review())
    output("scope", cases)
    for choice in ("base", "ProfitLoss", "continuing_parent", "prior_original"):
        for panel in ("original", "screened"):
            rows = [x for x in cases if x["variant"] == choice and x["panel"] == panel]
            print(
                choice,
                panel,
                len(rows),
                sum(bool(x["changed"]) for x in rows),
                sum(x["quarter_switched"] for x in rows),
                sum(x["both_switched"] for x in rows),
            )
