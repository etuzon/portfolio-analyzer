"""Check pending cases with both a direct and a two-part debt amount. No changes to ledgers."""

import gzip
import json
import sys
from decimal import Decimal as D
from runpy import run_path

from oversight import ROOT, doc, panels, save, submissions

CALC = run_path(str(ROOT / "cycle-2/finance_check.py"))
UNIT = D(1000000)


def inputs(panel):
    base = "cycle-2/forward" if panel == "original" else "cycle-3/prospective"
    current = {r["cik"]: r for r in panels() if r["panel"] == panel}
    with gzip.open(ROOT / (base + "-baseline.jsonl.gz")) as stream:
        statements = {
            r["cik"]: r for r in map(json.loads, stream) if r["cik"] in current
        }
    assert set(current) == set(statements)
    return current, statements


def amounts(panel, current, statements):
    for k, r in current.items():
        x = statements[k]
        assert (
            x["cik"] == k
            and r["accession"] == x["accession"]
            and x["end"] == "2025-12-31"
        )
        get, sales, _ = CALC["from_usd"](x)

        def million(tag, get=get):
            amount = get(tag, instant=True)[-1]
            return amount / UNIT if amount is not None else None

        total, short, long = map(
            million, ("LongTermDebt", "LongTermDebtCurrent", "LongTermDebtNoncurrent")
        )
        pair = short + long if None not in (short, long) else None
        assert total is not None or pair is not None
        base = total if total is not None else pair
        delta = total - pair if None not in (total, pair) else None
        ocf = get("NetCashProvidedByUsedInOperatingActivities")[-1] / UNIT
        cap = (
            get(
                "PaymentsToAcquirePropertyPlantAndEquipment",
                "PaymentsToAcquireProductiveAssets",
            )[-1]
            / UNIT
        )
        yield {
            "panel": panel,
            "cik": k,
            "name": r["name"],
            "accession": x["accession"],
            "filed": x["filed"],
            "sales": sales[-1] / UNIT,
            "direct": total,
            "current": short,
            "noncurrent": long,
            "pair": pair,
            "baseline": base,
            "delta": delta,
            "conflict": int(bool(delta)),
            "delta_points": 100 * delta * UNIT / sales[-1]
            if delta is not None
            else None,
            "operating": ocf,
            "investment": cap,
            "fcf": ocf - abs(cap),
        }


def sensitivities(current, statements, rows):
    vectors, pairs = {}, {}
    for x in rows:
        k = x["cik"]
        metrics, _sales, diff = CALC["metrics"](statements[k])
        assert (
            diff == x["delta_points"] and metrics["cash"] == 100 * x["fcf"] / x["sales"]
        )
        vectors[k] = metrics
        pairs[k] = dict(metrics, leverage=metrics["leverage"] + (diff or 0))
    conflicts = {x["cik"] for x in rows if x["conflict"]}
    for k, r in current.items():
        ids = [k, *r["peers"].split()]

        def score(data, ids=ids):
            return CALC["score"](CALC["spreads"]([data[p] for p in ids]))

        base, direction = score(vectors)
        assert D(r["score"]) == base and direction == r["v6"]
        value, tested = score(pairs)
        affected = " ".join(sorted(conflicts.intersection(ids)))
        if not affected:
            assert value == base
        yield {
            "panel": r["panel"],
            "cik": k,
            "name": r["name"],
            "peers": r["peers"],
            "conflicts": affected,
            "v6_score": base,
            "v6": direction,
            "pair_score": value,
            "pair_direction": tested,
            "score_changed": int(base != value),
            "direction_changed": int(direction != tested),
        }


def main():
    saved, result = [], []
    for panel in ("original", "screened"):
        curr, records = inputs(panel)
        entries = list(amounts(panel, curr, records))
        saved.extend(entries)
        calls = list(sensitivities(curr, records, entries))
        result.extend(calls)
        print(
            panel,
            len(curr),
            sum(r["delta"] is not None for r in entries),
            sum(r["conflict"] for r in entries),
            sum(bool(r["conflicts"]) for r in calls),
            sum(r["score_changed"] for r in calls),
            sum(r["direction_changed"] for r in calls),
        )
    save("debt.csv", saved)
    save("pair-score.csv", result)
    if "--collect" in sys.argv or "--sources" in sys.argv:
        sources = []
        for d in saved:
            if not d["conflict"]:
                continue
            (r,) = [
                q for q in submissions(d["cik"]) if q["accession"] == d["accession"]
            ]
            assert (
                r["form"] == "10-K"
                and r["period"] == "2025-12-31"
                and r["filed"] == d["filed"]
            )
            info = doc.content(r["url"], "--collect" in sys.argv)
            print(r["cik"], r["url"], len(info), flush=True)
            sources.append(r)
        save("annuals.csv", sources)


if __name__ == "__main__":
    main()
