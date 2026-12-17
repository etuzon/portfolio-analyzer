"""Check exact attrition counts, ceilings without imputing data, and disagreement bounds."""

from collections import Counter, defaultdict
from datetime import date

from review import HERE, MAIN, PHASES, PRIMARY, evidence, indexed, records, same, table


def phase_rows(phase, name):
    return [r for r in records(HERE / f"{name}.csv") if r["phase"] == phase]


def audit(item, **expected):
    for k, v in expected.items():
        same(item[k], v, "1e-11")


def ceilings(phase, before, trials, forecasts):
    dims = set()
    for row in phase_rows(phase, "eligibility"):
        fields = row["only_gaps"]
        dims.add(fields)
        allow = set() if fields == "none" else set(fields.split())
        by_industry = defaultdict(dict)
        for key, trial in trials.items():
            if trial["sales_check"] or trial["reason"] == "no_comparable_baseline":
                continue
            if not set(trial["gaps"].split()) <= allow:
                continue
            by_industry[key[0], trial["sic"]][key] = date.fromisoformat(before[key]["end"])
        possible = {
            k
            for d in by_industry.values()
            for k, v in d.items()
            if sum(abs((value - v).days) <= 120 for other, value in d.items() if k != other) >= 2
        }
        assert forecasts.keys() <= possible and (allow or forecasts.keys() == possible)
        added = possible - forecasts.keys()
        target = sum(bool(trials[k]["gaps"]) for k in added)
        audit(
            row,
            possible_with_two_peers=len(possible),
            additional_ceiling=len(added),
            potential_members=sum(map(len, by_industry.values())),
            target_has_gap=target,
            peers_only=len(added) - target,
        )
    f, d = "free_cash_flow_margin_percent", "debt_to_revenue_percent"
    assert dims == {"none", f, d, d + " " + f}


def missing_inputs(phase, before, trials):
    """A supported tag somewhere in the fiscal year need not be aligned with sales."""
    counts = Counter(attempted=len(trials))
    dimensions = {
        "debt": "debt_to_revenue_percent",
        "cash": "free_cash_flow_margin_percent",
        "profit_growth": "net_income_growth_percent",
    }
    for key, r in trials.items():
        if r["sales_check"]:
            counts["failed_sales_or_source"] += 1
            continue
        counts["passed_sales"] += 1
        gaps = set(r["gaps"].split())
        counts["all_metrics"] += not gaps
        counts["forecast"] += r["reason"] == "forecast"
        for name, metric in dimensions.items():
            counts["missing_" + name] += metric in gaps
            counts["only_" + name] += gaps == {metric}
        if not gaps.intersection([dimensions["debt"], dimensions["cash"]]):
            continue
        record = before[key]
        end = record["end"]
        instant = {
            tag for tag, s, e, v in record["facts"] if not s and e == end and v is not None and v >= 0
        }
        flow = {
            tag
            for tag, s, e, v in record["facts"]
            if s
            and e == end
            and v is not None
            and 334 <= (date.fromisoformat(e) - date.fromisoformat(s)).days <= 394
        }
        if dimensions["debt"] in gaps:
            current = "LongTermDebtCurrent" in instant
            long = "LongTermDebtNoncurrent" in instant
            issue = (
                "tags_present"
                if "LongTermDebt" in instant or current and long
                else ("current_only" if current else "noncurrent_only" if long else "no_supported_amount")
            )
            counts["debt_" + issue] += 1
        if dimensions["cash"] in gaps:
            op = "NetCashProvidedByUsedInOperatingActivities" in flow
            outlay = bool(
                flow & {"PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"}
            )
            issue = (
                "tags_present"
                if op and outlay
                else "no_outlay"
                if op
                else "no_ocf"
                if outlay
                else "neither"
            )
            counts["cash_" + issue] += 1
    assert counts == Counter({r["measure"]: int(r[phase]) for r in records(HERE / "finance/coverage.csv")})


def check(phase):
    trials, calls, grades, results = [
        table(phase, k) for k in ("attempts", "predictions", "grades", "comparisons")
    ]
    eligible = indexed(phase_rows(phase, "annual-review"))
    assert {k: dict(r, phase=phase) for k, r in results.items()} == eligible
    before = evidence(phase, "baseline")
    ceilings(phase, before, trials, calls)
    missing_inputs(phase, before, trials)
    present = {r["cik"] for r in records(HERE / "roster-2026.csv")}
    for sample in ("all", "valid_sales"):
        subset = [t for t in trials.values() if sample == "all" or not t["sales_check"]]
        gaps = Counter(m for t in subset for m in t["gaps"].split())
        for item in phase_rows(phase, "missing"):
            if item["sample"] == sample:
                audit(
                    item,
                    attempts=len(subset),
                    missing=gaps.pop(item["field"]),
                    only_gap=sum(t["gaps"] == item["field"] for t in subset),
                )
        assert not gaps
    counts = Counter(("attempt", t["reason"]) for t in trials.values())
    counts.update(("outcome", g["status"]) for g in grades.values())
    assert counts == {(r["stage"], r["reason"]): int(r["n"]) for r in phase_rows(phase, "exclusions")}
    (summary,) = phase_rows(phase, "coverage")
    audit(
        summary,
        attempts=len(trials),
        after_screen=len(calls),
        qualified_before_sales_screen=sum(int(r["legacy_scored"]) for r in trials.values()),
        sales_changes=sum(int(r["screened_out_peer"]) for r in calls.values()),
        select_first=sum(int(r["unfiltered_scored"]) for r in trials.values()),
        graded_select_first=sum(r["new_coverage"] == "0" for r in results.values()),
        expanded=sum(int(r["expanded"]) for r in calls.values()),
        expanded_graded=sum(int(r["expanded"]) for r in results.values()),
        pending_or_unavailable=len(calls) - len(results),
        graded=len(results),
        graded_issuers=len({k[1] for k in results}),
        industries=len({r["sic"] for r in results.values()}),
        graded_share=len(results) / len(trials),
    )
    print("Coverage", summary)
    for r in phase_rows(phase, "attrition"):
        field = r["dimension"]

        def selected(k, field=field):
            call = calls[k]
            if field == "roster_2026":
                return k[1] in present
            if field == "v6_conflict":
                return call[PRIMARY] != call["v6"]
            return int(call[field])

        keys = {k for k in calls if selected(k) == int(r["value"])}
        out = [results[k] for k in keys if k in results]
        audit(
            r,
            forecasts=len(keys),
            graded=len(out),
            unavailable=len(keys) - len(out),
            **{m: sum(v[m] == v["actual"] for v in out) for m in MAIN},
        )
    for r in phase_rows(phase, "bounds"):
        model = r["reference"]
        delta = sum((g[PRIMARY] == g["actual"]) - (g[model] == g["actual"]) for g in results.values())
        blanks = sum(calls[k][model] != calls[k][PRIMARY] for k in calls.keys() - results.keys())
        audit(
            r,
            issued=len(calls),
            settled=len(results),
            net_hits=delta,
            unsettled_disagreements=blanks,
            worst_pp=100 * (delta - blanks) / len(calls),
            best_pp=100 * (delta + blanks) / len(calls),
        )


if __name__ == "__main__":
    for p in PHASES:
        check(p)
