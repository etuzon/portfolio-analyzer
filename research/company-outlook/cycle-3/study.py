"""Evaluate the sealed annual cohorts. Missing members leave the whole call ungraded."""
from collections import Counter, defaultdict
from datetime import date
from itertools import groupby
import sys

from calls import MODELS
from panel import HERE, PHASES, check_frozen, entries, parsed, read, receipt, seal, verify, write
from evaluate import grade
from metrics import LABELS, intervals, paired, summarize


def adjudicate(call, inputs, evidence):
    year = int(call["year"])
    keys = [(year, k) for k in [call["cik"], *call["peers"].split()]]
    assert 3 <= len(keys) == len(set(keys)) <= 4
    target = None
    for key in keys:
        r, data = evidence[key]
        prior = inputs[key]["latest"]["fiscal_date"]
        assert prior == r["baseline_end"]
        problem = r.get("reason")
        now = data["latest"]
        if not problem:
            end = date.fromisoformat(r["end"])
            if not 335 <= (end - date.fromisoformat(prior)).days <= 395:
                problem = "wrong_period"
            elif not now or now["revenue_growth_percent"] is None or now["net_margin_percent"] is None:
                problem = "missing_metrics"
            elif now["comparison_fiscal_date"] != prior:
                problem = "mismatched_comparison"
            elif target and abs((end - target).days) > 120:
                problem = "misaligned_period"
            target = target or end
        if problem:
            return dict(year=year, cik=call["cik"], outcome="", actual="", comparison_recast="",
                        status=("target_" if key == keys[0] else "peer_") + problem, unavailable=key[1])
    # The same versioned engine, grade scale and cohort checks as in the application.
    result = grade(call, inputs, evidence)
    assert result["actual"] in LABELS and result["status"] == "graded"
    return result


def metrics(rows, phase):
    overall, groups, matched = [], [], []
    for model in MODELS:
        common = [r for r in rows if r[model]]
        if not common:
            continue
        stat = dict(model=model, **paired(common, model), **intervals(common, model))
        overall.append(stat)
        for method in dict.fromkeys((model, "v6", "neutral", "persistence")):
            matched.append(dict(subset=model, model=method, **summarize(common, method)))
    for dim in ("year", "sic", "division", "labor", "financing", "recast", "new_coverage", "calendar"):
        for value, cases in groupby(sorted(rows, key=lambda r: r[dim]), lambda r: r[dim]):
            cohort = list(cases)
            for model in ("v6", "cash", "neutral", "persistence", "industry", "interest", "current_debt"):
                summary = paired(cohort, model)
                if summary:
                    groups.append(dict(dimension=dim, value=value, model=model, **summary))
    write(f"{phase}-metrics.csv", overall)
    write(f"{phase}-paired.csv", matched)
    write(f"{phase}-subgroups.csv", groups)
    s = {r["model"]: r for r in overall}
    a, b = s["cash"], s["v6"]
    tests = dict(same_coverage=a["n"] == b["n"], gain=100*(a["hits"]-b["hits"]) >= 3*a["n"],
                 issuer_lower=a.get("cik_gain_low", 0) > 0,
                 beat_neutral=a["hits"] > s["neutral"]["hits"],
                 beat_persistence=a["hits"] > s["persistence"]["hits"],
                 reversals=a["reversals"] <= b["reversals"])
    for dim in ("year", "sic"):
        cells = [r for r in groups if r["dimension"] == dim and r["n"] >= 30 and r["model"] == "cash"]
        tests[dim] = bool(cells) and all(100*(r["hits"] - r["v6_hits"]) >= -5*r["n"] for r in cells)
    for key in ("balanced_accuracy", "macro_f1"):
        tests[key] = a[key] is not None and a[key] >= b[key] - .01
    write(f"{phase}-limits.csv", [dict(**tests, all_pass=all(tests.values()))])
    print(phase, {k: v["hits"] for k, v in s.items()}, tests, flush=True)


def run(phase):
    assert phase in PHASES
    check_frozen()
    if phase == "final":
        verify("early-results.sha256")
    calls = list(entries(f"{phase}-predictions.csv"))
    inputs = {(r["year"], r["cik"]): parsed(r) for r in read(HERE / f"{phase}-baseline.jsonl.gz")}
    actual = {(r["year"], r["cik"]): (r, parsed(r)) for r in read(HERE / f"{phase}-actual.jsonl.gz")}
    assert set(actual) == {(int(c["year"]), k) for c in calls for k in [c["cik"], *c["peers"].split()]}
    attempts = list(entries(f"{phase}-attempts.csv"))
    old = {(r["year"], r["cik"]) for r in attempts if r["unfiltered_scored"] == "1"}
    results, comparisons, seen = [], [], set()
    for c in calls:
        result = adjudicate(c, inputs, actual)
        results.append(result)
        if not result["actual"]:
            continue
        key = c["cik"], result["outcome"]
        assert key not in seen
        seen.add(key)
        comparisons.append({**c, **result, "year": c["year"],
                            "labor": "slack" if float(c["unemployment"]) >= 5 else "tighter",
                            "financing": "higher" if float(c["policy_upper"]) >= 4 else "lower",
                            "new_coverage": int((c["year"], c["cik"]) not in old),
                            "recast": int(bool(result["comparison_recast"])),
                            "calendar": "December 31" if c["fiscal"].startswith("31/12/") else "other"})
    assert len(calls) == sum(a["reason"] == "forecast" for a in attempts)
    write(f"{phase}-grades.csv", results)
    write(f"{phase}-comparisons.csv", comparisons)
    graded = defaultdict(list)
    for r in comparisons:
        graded[r["batch"]].append(r)
    batches = []
    for batch, subset in groupby(attempts, lambda r: r["batch"]):
        rows = list(subset)
        assert len(rows) <= 10
        cases = graded[batch]
        batches.append(dict(batch=batch, attempts=len(rows), forecasts=sum(r["reason"] == "forecast" for r in rows),
                            graded=len(cases), **{k: sum(r[k] == r["actual"] for r in cases)
                                                  for k in ("v6", "cash", "neutral", "persistence")}))
    write(f"{phase}-batches.csv", batches)
    print(phase, Counter(r["status"] for r in results), flush=True)
    metrics(comparisons, phase)
    files = ["predictions.sha256", "forecasts.utc", f"{phase}-actual.jsonl.gz"]
    files.extend(f"{phase}-{part}.csv" for part in ("grades","comparisons","batches","metrics","paired","subgroups","limits"))
    seal(f"{phase}-results.sha256", files)
    receipt(f"{phase}.utc", f"{phase}-results.sha256")


if __name__ == "__main__":
    run(sys.argv[1])
