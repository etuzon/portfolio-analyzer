"""Evaluate on the original size peers, with identical denominators for all paired claims."""
from collections import Counter, defaultdict
from itertools import groupby

from predictions import MODELS, PRIMARY, sales
from records import HERE, PHASES, entries, read, ready, seal, stamp, write
from panel import parsed
from study import adjudicate
from metrics import intervals, paired, summarize

MAIN = ("v6", PRIMARY, "neutral", "persistence")
GROUPS = (*MAIN, "cash", "margin", "operating", "industry", "interest", "current_debt")
DIMENSIONS = ("year","sic","division","labor","financing","confidence","location","recast",
              "choice","changed_set","changed_call","screened_out_peer","new_coverage",
              "unseen_group","unseen_target","unused_group","other_tag")


def previous():
    paths = [f"../cycle-{c}/{stage}-attempts.csv" for c in [2,3] for stage in PHASES]
    paths += ["../cycle-2/forward-attempts.csv", "../cycle-3/prospective-attempts.csv"]
    used = {r["accession"] for path in paths for r in entries(path)}
    known = {(r["cik"], r["outcome_end"]) for r in entries("../graded-cases.csv")}
    for c in (2,3):
        for stage in PHASES:
            known.update((r["cik"],r["outcome"]) for r in entries(f"../cycle-{c}/{stage}-grades.csv") if r["actual"])
    return used, known


def limits(overall, groups, unseen):
    summary = {r["model"]: r for r in overall}
    a, b = summary[PRIMARY], summary["v6"]
    results = dict(same_coverage=a["n"] == b["n"], gain=100*(a["hits"]-b["hits"]) >= 3*a["n"],
                   issuer_lower=a.get("cik_gain_low", 0) > 0,
                   beat_neutral=a["hits"] > summary["neutral"]["hits"],
                   beat_persistence=a["hits"] > summary["persistence"]["hits"],
                   reversals=a["reversals"] <= b["reversals"])
    for dim in ("year","sic"):
        cells = [r for r in groups if r["dimension"] == dim and r["model"] == PRIMARY and r["n"] >= 30]
        results[dim] = bool(cells) and all(100*(r["hits"]-r["v6_hits"]) >= -5*r["n"] for r in cells)
    for metric in ("balanced_accuracy","macro_f1"):
        results[metric] = (a[metric] is not None and b[metric] is not None and a[metric] >= b[metric]-.01)
    results["unseen_count"] = unseen.get("n", 0) >= 30
    results["unseen_issuer_lower"] = unseen.get("cik_gain_low", 0) > 0
    return dict(**results, all_pass=all(results.values()))


def metrics(phase, rows):
    overall, matched, groups, checks = [], [], [], []
    for model in MODELS:
        use = [r for r in rows if r[model]]
        if not use:
            continue
        overall.append(dict(model=model, **paired(use, model), **intervals(use, model)))
        for other in dict.fromkeys((model, "v6", "neutral", "persistence")):
            matched.append(dict(subset=model, model=other, **summarize(use, other)))
    for dim in DIMENSIONS:
        for value, raw in groupby(sorted(rows, key=lambda r: r[dim]), lambda r: r[dim]):
            cases = list(raw)
            for model in GROUPS:
                s = paired(cases, model)
                if not s:
                    continue
                line = dict(dimension=dim, value=value, model=model, **s)
                groups.append(line)
                if model in MAIN and dim in ("unseen_group","unused_group","unseen_target","choice",
                                              "changed_set","changed_call","other_tag","recast"):
                    checks.append(dict(**line, **intervals(cases,model)))
    unseen = next((r for r in checks if r["dimension"]=="unseen_group" and r["value"]==1
                   and r["model"]==PRIMARY), {})
    tests = limits(overall, groups, unseen)
    for name, items in [("metrics",overall), ("paired",matched), ("subgroups",groups),
                        ("sensitivity",checks), ("limits",[tests])]:
        write(f"{phase}-{name}.csv", items)
    print(phase, len(rows), {r["model"]:r["hits"] for r in overall if r["model"] in MAIN}, tests, flush=True)


def batch_summary(batch, attempts, calls, grades):
    assert 1 <= len(attempts) <= 10
    n = sum(r["reason"] == "forecast" for r in attempts)
    assert len(grades) <= n == len(calls)
    confusion, confidence = Counter(), Counter()
    for r in grades:
        confusion[r["v6"], r["actual"]] += 1
        confidence[r["confidence"], r["v6"] == r["actual"]] += 1
    def counts(c):
        return " ".join(f"{a}/{b}={n}" for (a,b),n in sorted(c.items()))
    hits = {k:sum(r[k]==r["actual"] for r in grades) for k in MAIN}
    return dict(batch=batch, sic=attempts[0]["sic"], attempts=len(attempts), forecasts=n,
                graded=len(grades), inconclusive=n-len(grades), pending=0, **hits,
                v6_accuracy=hits["v6"]/len(grades) if grades else None,
                v6_predicted_actual=counts(confusion), confidence_hit=counts(confidence))


def run(phase):
    ready(phase)
    used, seen = previous()
    all_baselines = used | {r["accession"] for p in PHASES for r in entries(f"{p}-attempts.csv")}
    if phase=="final":
        seen.update((r["cik"],r["outcome"]) for r in entries("early-grades.csv") if r["actual"])
    calls = {(r["year"],r["cik"]): r for r in entries(f"{phase}-predictions.csv")}
    before = {(r["year"],r["cik"]):parsed(r) for r in read(HERE / f"{phase}-baseline.jsonl.gz")}
    actual, support = {}, {}
    for row in read(HERE / f"{phase}-actual.jsonl.gz"):
        key = (row["year"],row["cik"])
        report = parsed(row)
        problem, tags = sales(row,report)
        actual[key] = (dict(row,reason=problem) if problem else row,report)
        support[key] = tags.split()
    assert set(actual) == {(int(c["year"]), k) for c in calls.values() for k in [c["cik"], *c["peers"].split()]}
    tags = {(int(r["year"]),r["cik"]):r["supported_tags"].split() for r in entries(f"{phase}-attempts.csv")}
    results, comparisons, batches = [], [], []
    for batch, trials in groupby(entries(f"{phase}-attempts.csv"), lambda r: r["batch"]):
        attempts = list(trials)
        forecasts = [calls[t["year"],t["cik"]] for t in attempts if t["reason"] == "forecast"]
        graded = []
        for c in forecasts:
            result = adjudicate(c, before, actual)
            results.append(result)
            if not result["actual"]:
                continue
            outcome = c["cik"], result["outcome"]
            assert outcome not in seen, outcome
            seen.add(outcome)
            members = [(int(c["year"]), k) for k in [c["cik"], *c["peers"].split()]]
            accessions = [actual[key][0]["accession"] for key in members]
            changed = [k[1] for k in members if not set(tags[k]).intersection(support[k])]
            graded.append({**c, **result, "year":c["year"], "outcome_accessions":" ".join(accessions),
                           "unseen_group":int(used.isdisjoint(accessions)),
                           "unseen_target":int(accessions[0] not in used),
                           "unused_group":int(all_baselines.isdisjoint(accessions)),
                           "other_tag":int(bool(changed)), "changed_concepts":" ".join(changed),
                           "changed_call":int(c["v6"] != c[PRIMARY]),
                           "recast":int(bool(result["comparison_recast"])),
                           "location":"US" if c["country"]=="US" else "other_or_unknown",
                           "labor":"slack" if float(c["unemployment"])>=5 else "tighter",
                           "financing":"higher" if float(c["policy_upper"])>=4 else "lower"})
        batches.append(batch_summary(batch,attempts,forecasts,graded))
        comparisons.extend(graded)
    assert len(results) == len(calls)
    for name, items in [("grades",results), ("comparisons",comparisons), ("batches",batches)]:
        write(f"{phase}-{name}.csv", items)
    print(phase,Counter(r["status"] for r in results), flush=True)
    metrics(phase,comparisons)
    files = ["predictions.sha256","forecasts.utc",f"{phase}-actual.jsonl.gz"]
    files.extend(f"{phase}-{part}.csv" for part in (
        "grades","comparisons","batches","metrics","paired","subgroups","sensitivity","limits"))
    seal(f"{phase}-results.sha256",files)
    print(phase, stamp(phase, f"{phase}-results.sha256"), flush=True)
