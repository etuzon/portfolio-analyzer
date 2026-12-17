"""Separate eligibility, observed performance, and limits from incomplete follow-up."""

from collections import Counter, defaultdict
from datetime import date

from method import MAIN, PRIMARY
from sample import HERE, PHASES, rows
from evidence import read
from forecast import save_rows

DEBT = "debt_to_revenue_percent"
FREE_CASH = "free_cash_flow_margin_percent"


def keyed(name):
    result = {}
    for r in rows(HERE / name):
        key = (r["year"], r["cik"])
        assert key not in result
        result[key] = r
    return result


def exposure(phase, attempts, calls):
    """Count only logically possible eligibility. No filling, scoring or grading."""
    by_group = defaultdict(list)
    for r in read(HERE / f"{phase}-baseline.jsonl.gz"):
        key = (str(r["year"]), r["cik"])
        t = attempts[key]
        if t["sales_check"] or t["reason"] == "no_comparable_baseline":
            continue
        by_group[r["year"], r["sic"]].append((key, date.fromisoformat(r["end"]), set(t["gaps"].split())))
    for fields in ([], [DEBT], [FREE_CASH], [DEBT, FREE_CASH]):
        eligible = set()
        candidates = 0
        for records in by_group.values():
            pool = [(key, end) for key, end, gaps in records if not gaps.difference(fields)]
            candidates += len(pool)
            for key, end in pool:
                if sum(abs((e - end).days) <= 120 for _, e in pool) >= 3:
                    eligible.add(key)
        assert set(calls) <= eligible
        if not fields:
            assert set(calls) == eligible
        added = eligible - set(calls)
        yield dict(phase=phase, only_gaps=" ".join(fields) or "none", potential_members=candidates,
                   possible_with_two_peers=len(eligible), additional_ceiling=len(added),
                   target_has_gap=sum(bool(attempts[k]["gaps"]) for k in added),
                   peers_only=sum(not attempts[k]["gaps"] for k in added))


def main():
    present = {r["cik"] for r in rows(HERE / "roster-2026.csv")}
    coverage, attrition, bounds, ledger, missing, costs, causes = [], [], [], [], [], [], []
    for phase in PHASES:
        trials, calls, grades, results = [keyed(f"{phase}-{part}.csv") for part in
                                           ("attempts", "predictions", "grades", "comparisons")]
        assert calls.keys() == grades.keys() and results.keys() <= calls.keys() <= trials.keys()
        assert {k for k, r in grades.items() if r["actual"]} == set(results)
        ledger.extend(dict(phase=phase, **r) for r in results.values())
        costs.extend(exposure(phase, trials, calls))
        for source, field, name in [(trials, "reason", "attempt"), (grades, "status", "outcome")]:
            for reason, count in sorted(Counter(r[field] for r in source.values()).items()):
                causes.append(dict(phase=phase, stage=name, reason=reason, n=count))
        for what in ("all", "valid_sales"):
            pool = [r for r in trials.values() if what == "all" or not r["sales_check"]]
            counts = Counter(field for r in pool for field in r["gaps"].split())
            for field, n in sorted(counts.items()):
                missing.append(dict(phase=phase, sample=what, attempts=len(pool), field=field, missing=n,
                                    only_gap=sum(r["gaps"] == field for r in pool)))
        coverage.append(dict(phase=phase, attempts=len(trials), qualified_before_sales_screen=sum(
            int(r["legacy_scored"]) for r in trials.values()), after_screen=len(calls),
            sales_changes=sum(int(r["screened_out_peer"]) for r in calls.values()),
            select_first=sum(int(t["unfiltered_scored"]) for t in trials.values()),
            graded_select_first=sum(r["new_coverage"] == "0" for r in results.values()),
            expanded=sum(int(r["expanded"]) for r in calls.values()),
            expanded_graded=sum(int(r["expanded"]) for r in results.values()),
            pending_or_unavailable=len(calls)-len(results), graded=len(results),
            graded_issuers=len({r["cik"] for r in results.values()}),
            industries=len({r["sic"] for r in results.values()}),
            graded_share=len(results)/len(trials)))
        for axis in ("roster_2026", "expanded", "cash_conflict", "new_peer", "new_coverage", "v6_conflict"):
            def value(r, column=axis):
                if column == "roster_2026":
                    return str(int(r["cik"] in present))
                if column == "v6_conflict":
                    return str(int(r["v6"] != r[PRIMARY]))
                return r[column]
            for flag in ("0", "1"):
                issued = [k for k, r in calls.items() if value(r) == flag]
                subset = [results[k] for k in issued if k in results]
                hits = {m: sum(r[m] == r["actual"] for r in subset) for m in MAIN}
                attrition.append(dict(phase=phase, dimension=axis, value=flag, forecasts=len(issued),
                                      graded=len(subset), unavailable=len(issued)-len(subset), **hits))
        for other in ("v6", "persistence", "neutral"):
            unresolved = sum(c[PRIMARY] != c[other] for k, c in calls.items() if k not in results)
            delta = sum((r[PRIMARY] == r["actual"]) - (r[other] == r["actual"]) for r in results.values())
            bounds.append(dict(phase=phase, reference=other, issued=len(calls), settled=len(results),
                               net_hits=delta, unsettled_disagreements=unresolved,
                               worst_pp=100*(delta-unresolved)/len(calls), best_pp=100*(delta+unresolved)/len(calls)))
    for name, items in [("annual-review", ledger), ("coverage", coverage), ("eligibility", costs),
                        ("missing", missing), ("exclusions", causes), ("attrition", attrition), ("bounds", bounds)]:
        save_rows(HERE / f"{name}.csv", items)
    print("Distinct company-years", len(ledger), "Issuers", len({r["cik"] for r in ledger}),
          "SICs", len({r["sic"] for r in ledger}))


if __name__ == "__main__":
    main()
