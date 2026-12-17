"""Sealed annual study. From the repo root run lock, predict, early, final in order."""

import sys
from collections import Counter, defaultdict
from itertools import groupby
from unittest.mock import patch

from method import MAIN, PRIMARY, filtered, opposed, overlap
from sample import HERE, LAST, PHASES, YEARS, annual, archives, members, rows
# Reuse the frozen cycle 4 evidence extraction and scoring on the expanded roster.
import records as store
import assessment as previous
import calls
import predictions as reference
from metrics import intervals, paired, summarize
from panel import parsed
from study import adjudicate

MODELS = (*MAIN, "v6_veto", *(m for m in reference.MODELS if m not in MAIN))
DIMENSIONS = (*previous.DIMENSIONS, "filer", "expanded", "new_peer", "cash_conflict", "roster_2026")
FOCUS = ("unseen_group", "unseen_target", "unused_group", "expanded", "cash_conflict", "roster_2026")
ACCELERATED = {"1-LAF", "2-ACC"}


def lock():
    store.verify("controls.sha256")
    files = ["protocol.md", "conditions.csv", "sample.py", "annual.py", "method.py", "grid.py",
             "controls.sha256", "simulation-results.csv", "shadow.py", "events/protocol.md",
             "../cycle-2/followup.py", "../cycle-3/settle.py",
             "finance/diagnostic.md", "finance/diagnostic.sha256", "finance/dependence.md",
             "finance/dependence.sha256", "finance/opportunity.csv", "finance/opportunity.py"]
    # Pin inherited inputs, including the exact, locally modified version of v6.
    files.extend("../cycle-4/" + r.split("  ", 1)[1] for r in
                 (LAST / "protocol.sha256").read_text().splitlines())
    files.extend("../cycle-4/" + f for f in ["protocol.sha256", "predictions.sha256",
                 "checksums.sha256", "sources.csv", "events/forward/record.json",
                 "events/forward/forecasts.sha256", "events/forward/forecasts.csv"])
    for stage in PHASES:
        files.extend(f"../cycle-4/{stage}-{part}.csv" for part in ("attempts", "predictions", "grades"))
        files.extend(f"../cycle-{c}/{stage}-actual.jsonl.gz" for c in (2, 3, 4))
    files.extend(["../cycle-2/forward-predictions.csv", "../cycle-3/prospective-predictions.csv"])
    store.seal("protocol.sha256", sorted(set(files)))
    print("Method", store.stamp("method", "protocol.sha256"), flush=True)


def group_calls(year, sic, source, suspect):
    data = {r["cik"]: r for r in source}
    clean = [dict(r, reason="possible_shared_operations") if k in suspect else r for k, r in data.items()]
    fast = {k for k, r in data.items() if r["filer"] in ACCELERATED}
    for trial, call in reference.cohort(year, sic, clean):
        k = trial["cik"]
        trial.update(filer=data[k]["filer"], matching_ciks=suspect.get(k, ""))
        if call:
            assert call["cash_spread"] is not None
            call[PRIMARY] = filtered(call["persistence"], call["cash_spread"])
            call["v6_veto"] = opposed(call["persistence"], call["v6"])
            call["cash_conflict"] = int(call[PRIMARY] != call["persistence"])
            call["filer"] = trial["filer"]
            call["expanded"] = int(k not in fast or len(fast.intersection(call["pool"].split())) < 2)
            call["new_peer"] = int(not set(call["peers"].split()) <= fast)
            assert all(call[m] is not None for m in MAIN)
        yield trial, call


def predict():
    store.recorded("method", "protocol.sha256")
    store.recorded("shadow", "shadow.sha256")
    files = ["protocol.sha256", "method.utc", "shadow.sha256", "shadow.utc", "sources.csv", "sampling.csv"]
    conditions = {int(r["year"]): r for r in store.entries("conditions.csv")}
    assert sorted(conditions) == list(YEARS)
    for phase in PHASES:
        attempts, predictions = [], []
        baseline = f"{phase}-baseline.jsonl.gz"
        with patch.object(calls, "CONDITIONS", conditions):
            for year, annual_group in groupby(store.read(HERE / baseline), lambda r: r["year"]):
                group = list(annual_group)
                assert (phase == "early") == (year <= 2018)
                suspect = overlap({r["cik"]: parsed(r)["latest"] for r in group})
                for sic, subset in groupby(group, lambda r: r["sic"]):
                    for trial, call in group_calls(year, sic, subset, suspect):
                        attempts.append(trial)
                        if call:
                            predictions.append(call)
        assert len(attempts) == len({(r["year"], r["cik"]) for r in attempts})
        assert len(attempts) == sum(int(r["attempts"]) for r in store.entries("sampling.csv")
                                    if (int(r["year"]) <= 2018) == (phase == "early"))
        store.write(f"{phase}-attempts.csv", attempts)
        store.write(f"{phase}-predictions.csv", predictions)
        files.extend([baseline, f"{phase}-attempts.csv", f"{phase}-predictions.csv"])
        print(phase, len(attempts), "attempts", len(predictions), "forecasts", flush=True)
    store.seal("predictions.sha256", files)
    print("Forecasts", store.stamp("forecasts", "predictions.sha256"), flush=True)


def versus(cases, base):
    """Rebase the paired hit differences on persistence or the all-neutral rule."""
    comparison = [dict(r, v6=r[base]) for r in cases]
    result = paired(comparison, PRIMARY)
    return dict(reference=base, n=len(cases), reference_hits=result["v6_hits"],
                candidate_hits=result["hits"], **{k: result[k] for k in ("gain", "changed", "corrected", "spoiled")},
                **intervals(comparison, PRIMARY))


def metrics(phase, cases):
    overall, matched, groups, details = [], [], [], []
    for model in MODELS:
        use = [r for r in cases if r[model]]
        if not use:
            continue
        overall.append(dict(model=model, **paired(use, model), **intervals(use, model)))
        for other in dict.fromkeys((model, "v6", "neutral", "persistence")):
            matched.append(dict(subset=model, model=other, **summarize(use, other)))
    for dim in DIMENSIONS:
        for value, subset in groupby(sorted(cases, key=lambda r: r[dim]), lambda r: r[dim]):
            use = list(subset)
            for model in (*MAIN, "cash", "industry", "margin_peers", "operating", "current_debt", "interest"):
                s = paired(use, model)
                if s:
                    line = dict(dimension=dim, value=value, model=model, **s)
                    groups.append(line)
                    if dim in FOCUS and model in MAIN:
                        details.append({**line, **intervals(use, model)})
    unseen = next((r for r in details if r["dimension"] == "unseen_group" and r["value"] == 1
                   and r["model"] == PRIMARY), {})
    contrasts = [versus(cases, m) for m in ("v6", "persistence", "neutral")]
    with patch.object(previous, "PRIMARY", PRIMARY):
        limits = previous.limits(overall, groups, unseen)
    limits["incremental_lower"] = contrasts[1].get("cik_gain_low", 0) > 0
    limits["all_pass"] = all(limits.values())
    results = dict(metrics=overall, paired=matched, subgroups=groups, sensitivity=details,
                   contrasts=contrasts, limits=[limits])
    print(phase, len(cases), {r["model"]: r["hits"] for r in overall if r["model"] in MAIN}, limits, flush=True)
    return results


def evidence_history():
    used, seen = previous.previous()
    old_results = set()
    for p in PHASES:
        used.update(r["accession"] for r in rows(LAST / f"{p}-attempts.csv"))
        seen.update((r["cik"], r["outcome"]) for r in rows(LAST / f"{p}-grades.csv") if r["actual"])
        for c in (2, 3, 4):
            old_results.update(r["accession"] for r in store.read(HERE.parent/f"cycle-{c}/{p}-actual.jsonl.gz")
                               if r.get("accession"))
    return used, seen, old_results


def observe(phase):
    store.ready(phase)
    used, seen, previous_results = evidence_history()
    all_inputs = used | {r["accession"] for p in PHASES for r in store.entries(f"{p}-attempts.csv")}
    if phase == "final":
        seen.update((r["cik"], r["outcome"]) for r in store.entries("early-grades.csv") if r["actual"])
    forecasts = list(store.entries(f"{phase}-predictions.csv"))
    members_used = {(int(r["year"]), k) for r in forecasts for k in [r["cik"], *r["peers"].split()]}
    tags = {(int(r["year"]), r["cik"]): r["supported_tags"].split()
            for r in store.entries(f"{phase}-attempts.csv")}
    before = {key: parsed(r) for r in store.read(HERE/f"{phase}-baseline.jsonl.gz")
              if (key := (r["year"], r["cik"])) in members_used}
    actual, support = {}, {}
    for r in store.read(HERE/f"{phase}-actual.jsonl.gz"):
        key = r["year"], r["cik"]
        assert key not in actual and r.get("accession") not in previous_results
        report = parsed(r)
        problem, concepts = reference.sales(r, report)
        actual[key] = (dict(r, reason=problem) if problem else r, report)
        support[key] = concepts.split()
    assert set(actual) == set(before) == members_used
    present = {r["cik"] for r in store.entries("roster-2026.csv")}
    results, cases = [], []
    for c in forecasts:
        result = adjudicate(c, before, actual)
        results.append(result)
        if not result["actual"]:
            continue
        identity = (c["cik"], result["outcome"])
        assert identity not in seen, identity
        seen.add(identity)
        keys = [(int(c["year"]), k) for k in [c["cik"], *c["peers"].split()]]
        accessions = [actual[key][0]["accession"] for key in keys]
        changed = [key[1] for key in keys if not set(tags[key]).intersection(support[key])]
        cases.append({**c, **result, "year": c["year"], "outcome_accessions": " ".join(accessions),
                      "unseen_group": int(used.isdisjoint(accessions)), "unseen_target": int(accessions[0] not in used),
                      "unused_group": int(all_inputs.isdisjoint(accessions)), "other_tag": int(bool(changed)),
                      "changed_concepts": " ".join(changed), "changed_call": int(c["v6"] != c[PRIMARY]),
                      "recast": int(bool(result["comparison_recast"])), "roster_2026": int(c["cik"] in present),
                      "location": "US" if c["country"] == "US" else "other_or_unknown",
                      "labor": "slack" if float(c["unemployment"]) >= 5 else "tighter",
                      "financing": "higher" if float(c["policy_upper"]) >= 4 else "lower"})
    return forecasts, results, cases


def evaluate(phase):
    forecasts, results, cases = observe(phase)
    batches, graded = defaultdict(list), defaultdict(list)
    for r in forecasts:
        batches[r["batch"]].append(r)
    for r in cases:
        graded[r["batch"]].append(r)
    summary = []
    with patch.object(previous, "MAIN", MAIN):
        for batch, attempts in groupby(store.entries(f"{phase}-attempts.csv"), lambda r: r["batch"]):
            summary.append(previous.batch_summary(batch, list(attempts), batches[batch], graded[batch]))
    print(phase, Counter(r["status"] for r in results), flush=True)
    tables = dict(grades=results, comparisons=cases, batches=summary, **metrics(phase, cases))
    files = ["predictions.sha256", "forecasts.utc", "roster-2026.csv", f"{phase}-actual.jsonl.gz"]
    for name, items in tables.items():
        files.append(f"{phase}-{name}.csv")
        store.write(files[-1], items)
    store.seal(f"{phase}-results.sha256", files)
    print(phase, store.stamp(phase, f"{phase}-results.sha256"), flush=True)


def run(mode):
    if mode == "lock":
        lock()
        return
    if mode in ("archives", "predict"):
        store.baselines()
    if mode in ("replay", "archives", "predict"):
        predict()
    for phase in PHASES:
        if mode in (phase, "archives"):
            store.ready(phase)
            store.actuals(phase)
            store.write("roster-2026.csv", annual(2026))
        if mode in (phase, "archives", "replay"):
            evaluate(phase)
    if mode in ("replay", "archives", "final"):
        times = [store.recorded(k, f"{v}.sha256") for k, v in
                 (("method", "protocol"), ("shadow", "shadow"), ("forecasts", "predictions"),
                  ("early", "early-results"), ("final", "final-results"))]
        assert all(a < b for a, b in zip(times, times[1:]))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "replay"
    if mode not in ("lock", "predict", "early", "final", "replay", "archives"):
        raise ValueError(mode)
    with patch.multiple(store, HERE=HERE, archives=archives, members=members, YEARS=YEARS):
        run(mode)
