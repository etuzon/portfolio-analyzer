"""Coverage, attrition, unresolved bounds and portable ledgers. Never mix the two samples."""

from collections import Counter
from universe6 import HERE, PHASES
from rule import PRIMARY, MAIN
import records as store


def key(r):
    return int(r["year"]), r["cik"]


def partition(records, field):
    for value in sorted({r[field] for r in records}):
        yield value, [r for r in records if r[field] == value]


def cohort(tag):
    forecasts = list(store.entries(tag + "-predictions.csv"))
    grades = list(store.entries(tag + "-grades.csv"))
    assert list(map(key, forecasts)) == list(map(key, grades))
    return [
        dict(c, **{k: v for k, v in g.items() if k not in c})
        for c, g in zip(forecasts, grades, strict=True)
    ]


def main():
    store.HERE = HERE
    coverage, missing, attrition, exclusions, bounds, ledgers = [], [], [], [], [], {"": [], "-extra": []}
    present = {r["cik"] for r in store.entries("roster-2026.csv")}
    seen = set()
    for phase in PHASES:
        store.recorded(phase, phase + "-results.sha256")
        trials = list(store.entries(phase + "-attempts.csv"))
        for t in trials:
            t["season"] = "June" if t["year"].endswith("06") else "December"
        fresh = cohort(phase)
        extra = cohort(phase + "-extra")
        for season, sample in [("all", trials), *partition(trials, "season")]:
            registered = {key(t) for t in sample}
            calls = [c for c in fresh if key(c) in registered]
            added = [c for c in extra if key(c) in registered]
            assert len(calls) == sum(t["reason"] == "forecast" for t in sample)
            assert len(added) == sum(t["extra"] == "1" for t in sample)
            passed = [r for r in sample if not r["sales_check"]]
            complete = [r for r in passed if not r["gaps"]]
            ok = [c for c in calls if c["actual"]]
            coverage.append(
                {
                    "phase": phase,
                    "season": season,
                    "attempts": len(sample),
                    "potential_duplicates": sum(bool(t["matching_ciks"]) for t in sample),
                    "supported_sales": len(passed),
                    "complete_targets": len(complete),
                    "before_screen": sum(int(t["legacy_scored"]) for t in sample),
                    "issued": len(calls),
                    "screened_peer_change": sum(int(c["screened_out_peer"]) for c in calls),
                    "graded": len(ok),
                    "grade_rate": len(ok) / len(sample),
                    "ungraded": len(calls) - len(ok),
                    "issuers": len({r["cik"] for r in ok}),
                    "industries": len({r["sic"] for r in ok}),
                    "before_completeness": sum(int(t["unfiltered_scored"]) for t in sample),
                    "graded_before_completeness": sum(c["new_coverage"] == "0" for c in ok),
                    "extra_issued": len(added),
                    "extra_graded": sum(bool(c["actual"]) for c in added),
                }
            )
            for field in sorted({g for r in sample for g in r["gaps"].split()}):
                missing.append(
                    {
                        "phase": phase,
                        "season": season,
                        "sales_pass": len(passed),
                        "metric": field,
                        "missing": sum(field in t["gaps"].split() for t in passed),
                        "only_gap": sum(field == t["gaps"] for t in passed),
                    }
                )
        for suffix in ledgers:
            tag = phase + suffix
            calls = fresh if not suffix else extra
            cases = list(store.entries(tag + "-comparisons.csv"))
            assert {key(r) for r in cases} == {key(c) for c in calls if c["actual"]}
            for c in cases:
                identity = c["cik"], c["outcome"]
                assert identity not in seen
                seen.add(identity)
                ledgers[suffix].append(dict(phase=phase, **c))
            for c in calls:
                c["roster_2026"] = int(c["cik"] in present)
                c["graded"] = bool(c["actual"])
            for field in ["off_calendar", "roster_2026", "season", "change_conflict", "new_coverage"]:
                for value, group in partition(calls, field):
                    included = [r for r in group if r["graded"]]
                    attrition.append(
                        dict(
                            panel=tag,
                            field=field,
                            value=value,
                            issued=len(group),
                            graded=len(included),
                            **{m: sum(c[m] == c["actual"] for c in included) for m in MAIN},
                        )
                    )
            for status, n in sorted(Counter(c["status"] for c in calls).items()):
                exclusions.append({"panel": tag, "reason": status, "count": n})
            for m in ("v6", "persistence", "neutral"):
                net = sum((c[PRIMARY] == c["actual"]) - (c[m] == c["actual"]) for c in cases)
                disagree = sum(not c["graded"] and c[PRIMARY] != c[m] for c in calls)
                bounds.append(
                    {
                        "panel": tag,
                        "reference": m,
                        "issued": len(calls),
                        "graded": len(cases),
                        "graded_net": net,
                        "unresolved_disagreements": disagree,
                        "lower_pp": 100 * (net - disagree) / len(calls),
                        "upper_pp": 100 * (net + disagree) / len(calls),
                    }
                )
    for name, results in [
        ("annual-review", ledgers[""]),
        ("additional-review", ledgers["-extra"]),
        ("coverage", coverage),
        ("missing", missing),
        ("attrition", attrition),
        ("exclusions", exclusions),
        ("bounds", bounds),
    ]:
        store.write(name + ".csv", results)
    print(len(ledgers[""]), "primary,", len(ledgers["-extra"]), "separate additional target grades")


if __name__ == "__main__":
    main()
