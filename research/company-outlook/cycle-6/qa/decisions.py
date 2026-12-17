"""Rebuild coverage, paired classification metrics, intervals, changes and decision tests."""

from collections import Counter
from itertools import groupby

from review6 import PHASES, MAIN, PRIMARY, report, same, table
from annual import DIMS, DIVISIONS
from statistics_check import compare, intervals, scores

OTHER = (
    "cash_persistence",
    "margin_peers",
    *DIMS,
    "service",
    "operating",
    "industry",
    "interest",
    "current_debt",
    "cycle",
    "rates",
    *("cash_" + name for name in DIVISIONS),
)


def batch_check(phase, attempts, calls, graded):
    counts = {b["batch"]: b for b in report(phase, "batches")}
    for name, group in groupby(attempts, key=lambda k: attempts[k]["batch"]):
        keys = set(group)
        b = counts.pop(name)
        assert 1 <= len(keys) <= 10 and {attempts[k]["sic"] for k in keys} == {b["sic"]}
        rows = [graded[k] for k in keys if k in graded]
        n = len(keys & calls.keys())
        compare(
            b,
            dict(
                attempts=len(keys),
                forecasts=n,
                graded=len(rows),
                inconclusive=n - len(rows),
                pending=0,
            ),
        )
        for m in MAIN:
            assert int(b[m]) == sum(r[m] == r["actual"] for r in rows)
        if rows:
            same(b["v6_accuracy"], int(b["v6"]) / len(rows))
        else:
            assert not b["v6_accuracy"]
        for col, index in (
            ("v6_predicted_actual", lambda r: (r["v6"], r["actual"])),
            ("confidence_hit", lambda r: (r["confidence"], r["v6"] == r["actual"])),
        ):
            seen = Counter(index(r) for r in rows)
            assert set(b[col].split()) == {f"{a}/{c}={v}" for (a, c), v in seen.items()}
    assert not counts
    print(phase, len(report(phase, "batches")), "batches")


def coverage(phase, attempts, calls, graded):
    unresolved = calls.keys() - graded.keys()
    for model in ("v6", "persistence"):
        disputed = sum(calls[k][model] != calls[k][PRIMARY] for k in unresolved)
        delta = sum(
            (r[PRIMARY] == r["actual"]) - (r[model] == r["actual"])
            for r in graded.values()
        )
        print(
            phase,
            "outstanding disagreements vs",
            model,
            disputed,
            "full-call bounds pp",
            [100 * (delta + b) / len(calls) for b in (-disputed, disputed)],
        )
    print(
        phase,
        "eligibility",
        len(attempts),
        "attempts",
        len(calls),
        "calls",
        len(graded),
        "grades",
    )
    for field in ("season", "new_coverage", "off_calendar", "change_conflict"):
        print(
            field,
            Counter(r[field] for r in calls.values()),
            Counter(r[field] for r in graded.values()),
        )


def metrics(phase, rows):
    stats = {}
    for item in report(phase, "metrics"):
        m = item["model"]
        subset = [r for r in rows if r[m]]
        values = scores(subset, m) | intervals(subset, m)
        compare(item, values)
        stats[m] = values
    assert set(stats) == {m for m in (*MAIN, *OTHER) if any(row[m] for row in rows)}
    paired = set()
    for item in report(phase, "paired"):
        subset = [r for r in rows if r[item["subset"]]]
        compare(item, scores(subset, item["model"]))
        paired.add((item["subset"], item["model"]))
    assert paired == {
        (m, b) for m in stats for b in (m, "v6", "neutral", "persistence")
    }
    dimensions = {
        "year",
        "sic",
        "division",
        "labor",
        "financing",
        "confidence",
        "location",
        "recast",
        "choice",
        "changed_set",
        "changed_call",
        "screened_out_peer",
        "new_coverage",
        "unseen_group",
        "unseen_target",
        "unused_group",
        "other_tag",
        "filer",
        "season",
        "off_calendar",
        "change_conflict",
        "roster_2026",
    }
    focus = {
        "unseen_group",
        "unseen_target",
        "unused_group",
        "season",
        "change_conflict",
        "roster_2026",
        "off_calendar",
    }
    for field in ("subgroups", "sensitivity"):
        models = (
            MAIN
            if field == "sensitivity"
            else (
                *MAIN,
                "cash",
                "change",
                "industry",
                "margin_peers",
                "operating",
                "current_debt",
                "interest",
            )
        )
        expected = {
            (dim, r[dim], m)
            for dim in (focus if field == "sensitivity" else dimensions)
            for r in rows
            for m in models
            if r[m]
        }
        for item in report(phase, field):
            m = item["model"]
            expected.remove((item["dimension"], item["value"], m))
            selected = [
                r for r in rows if r[item["dimension"]] == item["value"] and r[m]
            ]
            compare(
                item,
                scores(selected, m)
                | (intervals(selected, m) if field == "sensitivity" else {}),
            )
        assert not expected
    alt, base = stats[PRIMARY], stats["v6"]
    contrast = {r["reference"]: r for r in report(phase, "contrasts")}
    assert set(contrast) == {"v6", "persistence", "neutral"}
    for baseline, result in contrast.items():
        cases = [dict(row, v6=row[baseline]) for row in rows]
        summary = scores(cases, PRIMARY)
        compare(result, summary | intervals(cases, PRIMARY))
        assert int(result["candidate_hits"]) == summary["hits"]
        assert int(result["reference_hits"]) == summary["v6_hits"]
    inc = intervals([dict(row, v6=row["persistence"]) for row in rows], PRIMARY)
    print(phase, "hit counts", {k: stats[k]["hits"] for k in MAIN})
    for ref in ("v6", "persistence"):
        print(
            phase,
            ref,
            {k: contrast[ref][k] for k in ["gain", "cik_gain_low", "cik_gain_high"]},
        )
    if phase.endswith("-extra"):
        return
    new = [r for r in rows if int(r["unseen_group"])]
    gates = dict(
        same_coverage=alt["n"] == base["n"],
        gain=100 * (alt["hits"] - base["hits"]) >= 3 * alt["n"],
        incremental_lower=inc.get("cik_gain_low", 0) > 0,
        issuer_lower=alt["cik_gain_low"] > 0,
        beat_neutral=alt["hits"] > stats["neutral"]["hits"],
        beat_persistence=alt["hits"] > stats["persistence"]["hits"],
        reversals=alt["reversals"] <= base["reversals"],
        unseen_count=len(new) >= 30,
        unseen_issuer_lower=intervals(new, PRIMARY).get("cik_gain_low", 0) > 0,
    )
    for metric in ("balanced_accuracy", "macro_f1"):
        gates[metric] = alt[metric] - base[metric] >= -0.01
    for dim in ("year", "sic"):
        counts = Counter(r[dim] for r in rows)
        tests = {
            name: scores([r for r in rows if r[dim] == name], PRIMARY)["gain"]
            for name, n in counts.items()
            if n >= 30
        }
        gates[dim] = bool(tests) and min(tests.values()) >= -0.05
        print(phase, dim, "eligible gains", tests)
    gates["all_pass"] = all(gates.values())
    assert {k: str(v) for k, v in gates.items()} == report(phase, "limits")[0]
    print(
        phase,
        len(stats),
        "methods",
        len(paired),
        "paired checks. Unmet",
        [k for k in gates if not gates[k]],
    )


if __name__ == "__main__":
    for p in PHASES:
        trials, calls, graded = [
            table(p, k) for k in ("attempts", "predictions", "comparisons")
        ]
        batch_check(p, trials, calls, graded)
        for tag in (p, p + "-extra"):
            forecasts, outcomes = [
                table(tag, stage) for stage in ("predictions", "comparisons")
            ]
            coverage(tag, trials, forecasts, outcomes)
            metrics(tag, [dict(r, year=r["calendar_year"]) for r in outcomes.values()])
