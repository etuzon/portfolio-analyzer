"""Dated historical study. Use lock, forward.py, predict, early, final, then replay."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from itertools import groupby, pairwise
import sys
from unittest.mock import patch

from universe6 import (
    HERE,
    LAST,
    PHASES,
    SLOTS,
    archives,
    members,
    origin,
    phase_of,
    prior,
    rows,
)
from rule import PRIMARY, MAIN, confirm, duplicates
import records as store
import assessment
import calls
import evaluate
import predictions
from metrics import paired, summarize, intervals
from panel import parsed
from study import adjudicate

MODELS = (*MAIN, "cash_persistence", *(m for m in predictions.MODELS if m not in MAIN))
DIMENSIONS = (*assessment.DIMENSIONS, "season", "change_conflict", "roster_2026", "filer", "off_calendar")
FOCUS = (
    "unseen_group",
    "unseen_target",
    "unused_group",
    "season",
    "change_conflict",
    "roster_2026",
    "off_calendar",
)


def lock():
    store.recorded("controls", "controls.sha256")
    files = [
        "protocol.md",
        "conditions.csv",
        "macro.py",
        "universe6.py",
        "annual6.py",
        "rule.py",
        "control.py",
        "controls.sha256",
        "controls.utc",
        "simulation-results.csv",
        "forward.py",
        "events/protocol.md",
        "finance/diagnostic.md",
        "finance/diagnostic.sha256",
        "finance/diagnostic.utc",
        "finance/opportunity.csv",
        "finance/opportunity.py",
        "../cycle-3/prospective-baseline.jsonl.gz",
        "../cycle-2/forward-baseline.jsonl.gz",
    ]
    files.extend(
        "../cycle-5/" + r.split("  ", 1)[1] for r in (LAST / "protocol.sha256").read_text().splitlines()
    )
    files.extend(
        "../cycle-5/" + s
        for s in (
            "protocol.sha256",
            "predictions.sha256",
            "checksums.sha256",
            "finance/affiliates.csv",
            "retry.py",
            "open_periods.py",
            "quarterly-thresholds.csv",
        )
    )
    for p in PHASES:
        files.extend(f"../cycle-5/{p}-{name}.csv" for name in ("attempts", "predictions", "grades"))
        files.append(f"../cycle-5/{p}-actual.jsonl.gz")
    store.seal("protocol.sha256", sorted(set(files)))
    print("Method", store.stamp("method", "protocol.sha256"))


def baseline():
    store.recorded("method", "protocol.sha256")
    selected, summary = members()
    store.write("sampling.csv", summary)
    store.registry(selected)
    for phase in PHASES:
        cohort = [r for r in selected if phase_of(r["year"]) == phase]
        assert all(r["filed"] <= origin(r["year"]).isoformat() for r in cohort)
        store.materialize(cohort, phase + "-baseline.jsonl.gz")


def group(slot, sic, source):
    data = {r["cik"]: r for r in source}
    suspect = duplicates({k: parsed(v)["latest"] for k, v in data.items()})
    all_rows = [dict(r, reason="matching_sales") if k in suspect else r for k, r in data.items()]
    fresh = [r for r in all_rows if not r["peer_only"]]
    reused = {r["cik"] for r in all_rows if r["peer_only"]}
    if not fresh:
        return
    extra = {}
    if reused:
        for t, c in predictions.cohort(slot, sic, all_rows):
            if t["cik"] not in reused and c:
                extra[t["cik"]] = c
    for t, c in predictions.cohort(slot, sic, fresh):
        k = t["cik"]
        flag = int(not c and k in extra)
        t.update(filer=data[k]["filer"], matching_ciks=suspect.get(k, ""), extra=flag)
        if flag:
            c = extra[k]
            c["batch"] = t["batch"]
        if c:
            known = sorted(reused.intersection(c["peers"].split()))
            assert bool(known) == bool(flag) and k not in reused
            c.update(
                calendar_year=slot // 100,
                season="June" if slot % 100 == 6 else "December",
                off_calendar=int(4 <= date.fromisoformat(data[k]["roster_end"]).month <= 8),
                filer=t["filer"],
                used_peers=" ".join(known),
            )
            c[PRIMARY] = confirm(c["persistence"], c["change_spread"])
            c["cash_persistence"] = confirm(c["persistence"], c["cash_spread"])
            c["change_conflict"] = int(c[PRIMARY] != c["persistence"])
            assert all(c[m] for m in MAIN)
        yield t, c


def predict():
    store.recorded("method", "protocol.sha256")
    store.recorded("shadow", "shadow.sha256")
    files = [
        "protocol.sha256",
        "method.utc",
        "shadow.sha256",
        "shadow.utc",
        "sources.csv",
        "sampling.csv",
        "quarterly-thresholds.csv",
    ]
    # The earlier helper's labor field name is hardcoded. Supply November for December cutoffs.
    conditions = {
        int(r["period"]): {
            "may_unemployment_sa_pct": r["unemployment"],
            "fed_target_upper_pct": r["policy"],
        }
        for r in store.entries("conditions.csv")
    }
    assert sorted(conditions) == SLOTS
    for phase in PHASES:
        inputs = f"{phase}-baseline.jsonl.gz"
        files.append(inputs)
        attempts, primary, extra = [], [], []
        with patch.object(calls, "CONDITIONS", conditions), patch.object(predictions, "origin", origin):
            for (slot, sic), subset in groupby(store.read(HERE / inputs), lambda r: (r["year"], r["sic"])):
                assert phase_of(slot) == phase
                for t, c in group(slot, sic, subset):
                    attempts.append(t)
                    if c:
                        (extra if t["extra"] else primary).append(c)
        assert (
            len(attempts)
            == len({(r["year"], r["cik"]) for r in attempts})
            == sum(
                int(r["attempts"])
                for r in store.entries("sampling.csv")
                if phase_of(int(r["period"])) == phase
            )
        )
        for name, items in (("attempts", attempts), ("predictions", primary), ("extra-predictions", extra)):
            files.append(f"{phase}-{name}.csv")
            store.write(files[-1], items)
            print(phase, name, len(items), flush=True)
    store.seal("predictions.sha256", files)
    print("Forecasts", store.stamp("forecasts", "predictions.sha256"))


def keys(call):
    return [(int(call["year"]), k) for k in [call["cik"], *call["peers"].split()]]


def forecasts(phase):
    return {tag: list(store.entries(f"{tag}-predictions.csv")) for tag in (phase, phase + "-extra")}


def before(phase):
    wanted = {key for group in forecasts(phase).values() for c in group for key in keys(c)}
    result = {
        (r["year"], r["cik"]): r
        for r in store.read(HERE / f"{phase}-baseline.jsonl.gz")
        if (r["year"], r["cik"]) in wanted
    }
    assert set(result) == wanted
    return result


def actuals(phase):
    store.ready(phase)
    openings = before(phase)
    index = defaultdict(list)
    for window in range(2012, 2027):
        for r in prior.prior.metadata(window):
            if r["form"] == "10-K" and r["fp"] == "FY" and r["period"]:
                index[r["cik"].zfill(10)].append((r["filed"], r["adsh"], r["period"]))
    # Include July–September 2026 for June 2025.
    import panel

    for r in panel.subsequent(2025):
        if r["filed"] > "20260630" and r["form"] == "10-K" and r["fp"] == "FY" and r["period"]:
            index[r["cik"].zfill(10)].append((r["filed"], r["adsh"], r["period"]))
    selected = []
    for (slot, k), record in sorted(openings.items()):
        start = origin(slot)
        end = date.fromisoformat(record["end"])
        deadline = start + timedelta(days=450)
        assert deadline <= date(2026, 9, 30)
        out = {"year": slot, "cik": k, "baseline_end": record["end"]}
        for f, acc, p in sorted(index[k]):
            if (
                start < date.fromisoformat(f) <= deadline
                and 319 <= (date.fromisoformat(p) - end).days <= 411
            ):
                out.update(
                    filed=date.fromisoformat(f).isoformat(),
                    accession=acc,
                    roster_end=date.fromisoformat(p).isoformat(),
                )
                break
        else:
            out["reason"] = "no_next_annual_by_deadline"
        selected.append(out)
    store.materialize(selected, f"{phase}-actual.jsonl.gz")
    # Post-forecast survival proxy. Same definition as the prior study for both seasons.
    store.write("roster-2026.csv", prior.annual(2026))


def history():
    used, seen = assessment.previous()
    prior_results = set()
    for phase in PHASES:
        for n in (2, 3, 4, 5):
            d = HERE.parent / f"cycle-{n}"
            prior_results.update(
                r["accession"] for r in store.read(d / f"{phase}-actual.jsonl.gz") if r.get("accession")
            )
            if n >= 4:
                used.update(r["accession"] for r in rows(d / f"{phase}-attempts.csv"))
                seen.update(
                    (r["cik"], r["outcome"]) for r in rows(d / f"{phase}-grades.csv") if r["actual"]
                )
    return used, seen, prior_results


def material(phase):
    store.ready(phase)
    used, seen, old = history()
    all_inputs = used | {
        r["accession"] for p in PHASES for r in store.read(HERE / f"{p}-baseline.jsonl.gz")
    }
    if phase == "final":
        for tag in ("early", "early-extra"):
            seen.update((r["cik"], r["outcome"]) for r in store.entries(f"{tag}-grades.csv") if r["actual"])
    opening = before(phase)
    reports = {key: parsed(r) for key, r in opening.items()}
    tags = {key: predictions.sales(r, reports[key])[1].split() for key, r in opening.items()}
    actual, support = {}, {}
    for r in store.read(HERE / f"{phase}-actual.jsonl.gz"):
        key = r["year"], r["cik"]
        assert key not in actual
        rep = parsed(r)
        reason, concepts = predictions.sales(r, rep)
        actual[key] = (dict(r, reason=reason) if reason else r, rep)
        support[key] = concepts.split()
    assert set(actual) == set(opening)
    roster = {r["cik"] for r in store.entries("roster-2026.csv")}
    for tag, calls_here in forecasts(phase).items():
        results, graded = [], []
        for c in calls_here:
            group_keys = keys(c)
            accessions = [actual[key][0].get("accession", "") for key in group_keys]
            overlaps = [k for (_, k), acc in zip(group_keys, accessions) if acc in old]
            assert set(overlaps) <= set(c["used_peers"].split()), (c, overlaps)
            with patch.object(evaluate, "origin", origin):
                result = adjudicate(c, reports, actual)
            result["known_outcomes"] = " ".join(overlaps)
            results.append(result)
            if not result["actual"]:
                continue
            identity = c["cik"], result["outcome"]
            assert identity not in seen, identity
            seen.add(identity)
            changed = [key[1] for key in group_keys if set(tags[key]).isdisjoint(support[key])]
            graded.append(
                {
                    **c,
                    **result,
                    "year": c["year"],
                    "outcome_accessions": " ".join(accessions),
                    "unseen_group": int(used.isdisjoint(accessions)),
                    "unseen_target": int(accessions[0] not in used),
                    "unused_group": int(all_inputs.isdisjoint(accessions)),
                    "other_tag": int(bool(changed)),
                    "changed_concepts": " ".join(changed),
                    "changed_call": int(c["v6"] != c[PRIMARY]),
                    "recast": int(bool(result["comparison_recast"])),
                    "roster_2026": int(c["cik"] in roster),
                    "location": "US" if c["country"] == "US" else "other_or_unknown",
                    "labor": "slack" if float(c["unemployment"]) >= 5 else "tighter",
                    "financing": "higher" if float(c["policy_upper"]) >= 4 else "lower",
                }
            )
        yield tag, calls_here, results, graded


def metrics(graded, primary):
    # Keep both half-year cohorts together in the same year for inference.
    cases = [dict(r, year=r["calendar_year"]) for r in graded]
    overall, matched, groups, details, contrasts = [], [], [], [], []
    for m in MODELS:
        use = [r for r in cases if r[m]]
        if not use:
            continue
        overall.append(dict(model=m, **paired(use, m), **intervals(use, m)))
        for other in dict.fromkeys((m, "v6", "neutral", "persistence")):
            matched.append(dict(subset=m, model=other, **summarize(use, other)))
    for dim in DIMENSIONS:
        for val, group in groupby(sorted(cases, key=lambda r: r[dim]), lambda r, col=dim: r[col]):
            use = list(group)
            for m in (
                *MAIN,
                "cash",
                "change",
                "industry",
                "margin_peers",
                "operating",
                "interest",
                "current_debt",
            ):
                stat = paired(use, m)
                if not stat:
                    continue
                line = dict(dimension=dim, value=val, model=m, **stat)
                groups.append(line)
                if dim in FOCUS and m in MAIN:
                    details.append({**line, **intervals(use, m)})
    for base in ("v6", "persistence", "neutral"):
        use = [dict(r, v6=r[base]) for r in cases]
        s = paired(use, PRIMARY)
        contrasts.append(
            dict(
                reference=base,
                n=len(cases),
                reference_hits=s["v6_hits"],
                candidate_hits=s["hits"],
                **{k: s[k] for k in ("gain", "changed", "corrected", "spoiled")},
                **intervals(use, PRIMARY),
            )
        )
    tables = {
        "metrics": overall,
        "paired": matched,
        "subgroups": groups,
        "sensitivity": details,
        "contrasts": contrasts,
    }
    if primary:
        sub = next(
            (
                r
                for r in details
                if r["dimension"] == "unseen_group" and r["value"] == 1 and r["model"] == PRIMARY
            ),
            {},
        )
        with patch.object(assessment, "PRIMARY", PRIMARY):
            limits = assessment.limits(overall, groups, sub)
        limits["incremental_lower"] = contrasts[1].get("cik_gain_low", 0) > 0
        limits["all_pass"] = all(limits.values())
        tables["limits"] = [limits]
    return tables


def grade(phase):
    files = ["predictions.sha256", "forecasts.utc", "roster-2026.csv", f"{phase}-actual.jsonl.gz"]
    for tag, forecasts_here, results, cases in material(phase):
        print(
            tag,
            Counter(r["status"] for r in results),
            {m: sum(c[m] == c["actual"] for c in cases) for m in MAIN},
        )
        tables = {"grades": results, "comparisons": cases}
        if cases:
            tables.update(metrics(cases, tag == phase))
        if tag == phase:
            issued, settled = defaultdict(list), defaultdict(list)
            for r in forecasts_here:
                issued[r["batch"]].append(r)
            for r in cases:
                settled[r["batch"]].append(r)
            with patch.object(assessment, "MAIN", MAIN):
                tables["batches"] = [
                    assessment.batch_summary(b, list(g), issued[b], settled[b])
                    for b, g in groupby(store.entries(f"{phase}-attempts.csv"), lambda r: r["batch"])
                ]
        for name, items in tables.items():
            files.append(f"{tag}-{name}.csv")
            store.write(files[-1], items)
    store.seal(f"{phase}-results.sha256", files)
    print(phase, store.stamp(phase, f"{phase}-results.sha256"))


def run(mode):
    store.HERE, store.archives = HERE, archives
    if mode == "lock":
        lock()
    if mode in ("predict", "archives"):
        baseline()
    if mode in ("predict", "archives", "replay"):
        predict()
    for phase in PHASES:
        if mode in (phase, "archives"):
            actuals(phase)
        if mode in (phase, "archives", "replay"):
            grade(phase)
    if mode in ("final", "archives", "replay"):
        times = [
            store.recorded(k, v + ".sha256")
            for k, v in [
                ("controls", "controls"),
                ("method", "protocol"),
                ("shadow", "shadow"),
                ("forecasts", "predictions"),
                ("early", "early-results"),
                ("final", "final-results"),
            ]
        ]
        assert all(a < b for a, b in pairwise(times))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "replay"
    assert mode in ("lock", "predict", "early", "final", "replay", "archives")
    run(mode)
