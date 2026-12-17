"""Check all comparisons against the rows reconstructed by cases.py."""

from collections import Counter, defaultdict
from itertools import product
import numpy as np

from cases import table
from cases import OUTCOMES, ADDITIONAL, series
from contracts import PHASES, MAIN, ids, same
from statistics_check import scores, intervals


def components(rows):
    # Union-find across all member CIKs, across all years within this sample.
    roots = {}

    def root(k):
        while k != roots.setdefault(k, k):
            roots[k] = roots[roots[k]]
            k = roots[k]
        return k

    for r in rows:
        members = {root(k) for k in ids(r)}
        for k in members:
            roots[k] = min(members)
    return [root(r["cik"]) for r in rows]


def linked(rows, model="nine"):
    labels = components(rows)
    blocks = Counter(labels)
    result = dict(linked=len(blocks), largest=max(blocks.values()))
    if len(blocks) > 1:
        indices = {k: i for i, k in enumerate(sorted(blocks))}
        delta = np.zeros(len(blocks), dtype=int)
        sizes = np.zeros_like(delta)
        for k, r in zip(labels, rows):
            delta[indices[k]] += int(r[model] == r["actual"]) - int(r["v6"] == r["actual"])
            sizes[indices[k]] += 1
        sample = np.random.default_rng(1102).choice(len(blocks), size=(5000, len(blocks)))
        changes = delta[sample].sum(1) / sizes[sample].sum(1)
        result["linked_low"], result["linked_high"] = np.percentile(changes, [2.5, 97.5])
    return result


def verify(row, expected):
    for k, value in expected.items():
        if value is None:
            assert not row[k]
        else:
            same(value, row[k], "1e-11")


def scope(rows, key):
    tests = {
        "full": lambda r: True,
        "all": lambda r: True,
        "matched": lambda r: all(r[k] for k in OUTCOMES),
        "seasonal": lambda r: r["seasonal"],
        "no_direct_or_later": lambda r: r["clear"] == r["unembedded"] == "1",
        "new_inputs_too": lambda r: r["clear"] == r["unembedded"] == "1" and r["q3_known"] == "0",
        "excl_201": lambda r: r["asset_event"] == "0",
        "disagree": lambda r: r["nine"] != r["third"],
        "changed_peers": lambda r: r["changed_set"] == "1",
        "absent_2026": lambda r: r["roster_2026"] == "0",
        "present_2026": lambda r: r["roster_2026"] == "1",
        "pre2025": lambda r: int(r["year"]) < 2025,
    }
    if key in ("known_target", "seen_filing", "seen_peers", "new_group"):
        return [r for r in rows if r["exposure"] == key]
    if key in ("clear", "unembedded", "regrouped"):
        return [r for r in rows if int(r[key])]
    return [r for r in rows if tests[key](r)]


def select(rows, meta):
    return [dict(r, actual=r[meta["outcome"]]) for r in scope(rows, meta.get("scope", "all"))]


def paired(group, model, ref, with_ci=True):
    eligible = [dict(r, v6=r[ref], candidate=r[model]) for r in group if r["actual"]]
    gaps = sum(r[model] != r[ref] and not r["actual"] for r in group)
    calc = scores(eligible, "candidate")
    counts = {k: calc[k] for k in ("n", "hits", "changed", "corrected", "spoiled", "gain")}
    counts["reference_hits"] = calc["v6_hits"]
    delta = calc["hits"] - calc["v6_hits"]
    counts.update(
        missing_disagreements=gaps,
        worst_gain=(delta - gaps) / len(group),
        best_gain=(delta + gaps) / len(group),
    )
    if with_ci:
        counts.update(intervals(eligible, "candidate"))
        counts.update(linked(eligible, "candidate"))
    return counts


def statistical_checks(phase, all_rows):
    reference = {}
    for which in OUTCOMES:
        rows = [dict(r, actual=r[which]) for r in all_rows if r[which]]
        stats = {r["model"]: r for r in table(phase + "-metrics") if r["outcome"] == which}
        assert set(stats) == {m for m in MAIN + ADDITIONAL if any(r[m] for r in rows)}
        for m, item in stats.items():
            observations = [r for r in rows if r[m]]
            values = scores(observations, m)
            verify(item, values | intervals(observations, m))
            if which == "next":
                reference[m] = values
        pairs = [r for r in table(phase + "-paired") if r["outcome"] == which]
        assert {(r["subset"], r["model"]) for r in pairs} == {
            (m, k) for m in stats if m not in MAIN for k in (m, *MAIN)
        }
        for comparison in pairs:
            part = [r for r in rows if r[comparison["subset"]]]
            expected = scores(part, comparison["model"])
            verify(comparison, {k: v for k, v in expected.items() if k in comparison})
    effects = {}
    for r in table(phase + "-contrasts"):
        group = select(all_rows, r)
        expected = paired(group, "nine", r["reference"])
        verify(r, expected)
        if r["outcome"] == "next":
            effects[r["scope"], r["reference"]] = expected
    print(phase, "paired differences in percentage points")
    for ref in MAIN[1:]:
        vals = effects["all", ref]
        print(
            ref,
            *(
                round(100 * vals[k], 3)
                for k in (
                    "gain",
                    "cik_gain_low",
                    "cik_gain_high",
                    "linked_low",
                    "linked_high",
                    "worst_gain",
                    "best_gain",
                )
            ),
        )
    a, b = reference["nine"], reference["v6"]
    limits = {
        "same_coverage": all(reference[k]["n"] == a["n"] for k in MAIN),
        "gain": 100 * (a["hits"] - b["hits"]) >= 3 * a["n"],
        "beat_all": all(a["hits"] > reference[k]["hits"] for k in MAIN[1:]),
        "reversals": a["reversals"] <= b["reversals"],
        "clear": effects["clear", "v6"]["n"] >= 30,
        "clear_gain": effects["clear", "v6"]["cik_gain_low"] > 0,
    }
    for ref in ("v6", "persistence", "third"):
        limits["issuer_" + ref] = effects["all", ref]["cik_gain_low"] > 0
    for field in ("macro_f1", "balanced_accuracy"):
        limits[field] = a[field] - b[field] >= -0.01
    for dim in ("year", "sic"):
        cells = defaultdict(list)
        for r in all_rows:
            if r["next"]:
                cells[r[dim]].append(int(r["nine"] == r["next"]) - int(r["v6"] == r["next"]))
        tested = [v for v in cells.values() if len(v) >= 30]
        limits[dim] = bool(tested) and all(100 * sum(v) >= -5 * len(v) for v in tested)
        print(dim, len(tested), "tested, minimum gain", min(100 * sum(v) / len(v) for v in tested))
    limits["all_pass"] = all(limits.values())
    assert table(phase + "-limits") == [dict(phase=phase, **{k: str(v) for k, v in limits.items()})]
    print("Failed thresholds", [k for k, v in limits.items() if not v and k != "all_pass"], flush=True)


def coverage(phase, all_rows):
    for cell in table(phase + "-groups"):
        field = cell["outcome"]
        rows = [r for r in all_rows if r[cell["dimension"]] == cell["value"] and r[field]]
        verify(cell, dict(n=len(rows), **{m: sum(r[m] == r[field] for r in rows) for m in MAIN}))
    tests = [r for r in table("attempts") if (int(r["year"]) < 2020) == (phase == "early")]
    complete = [r for r in tests if not r["annual_reason"]]
    controls = sum("control_review" in r["interim"] for r in complete)
    activated = sum(int(r["regrouped"]) for r in all_rows)
    verify(
        next(r for r in table("coverage") if r["phase"] == phase),
        dict(
            attempts=len(tests),
            annual_pool=len(complete),
            control_hold=controls,
            complete_calendar=len(complete) + sum(r["annual_reason"] == "under_three" for r in tests),
            valid_interim=sum(not r["interim"] for r in complete),
            annual_peers_first=len(all_rows) - activated,
            added_by_regrouping=activated,
            predicted=len(all_rows),
            **{"graded_" + k: sum(bool(r[k]) for r in all_rows) for k in OUTCOMES},
        ),
    )
    n = Counter(r["batch"] for r in tests)
    batches = defaultdict(list)
    for r in all_rows:
        batches[r["batch"]].append(r)
    cells = table(phase + "-batches")
    assert {(r["batch"], r["outcome"]) for r in cells} == set(product(n, OUTCOMES))
    for item in cells:
        group, field = item["batch"], item["outcome"]
        selection = [r for r in batches[group] if r[field]]
        assert 1 <= n[group] <= 10
        verify(
            item,
            dict(
                attempts=n[group],
                calls=len(batches[group]),
                graded=len(selection),
                ungraded=len(batches[group]) - len(selection),
                pending=0,
            ),
        )
        for m in MAIN:
            confusion = Counter((r[m], r[field]) for r in selection)
            assert set(item[m + "_matrix"].split()) == {
                f"{p}/{a}={q}" for (p, a), q in confusion.items()
            }
            if selection:
                same(
                    item[m + "_accuracy"],
                    sum(q for (p, a), q in confusion.items() if p == a) / len(selection),
                )
            else:
                assert not item[m + "_accuracy"]
    print(phase, len(n), "batches")


def supplemental(phase, rows):
    for name in ("samples", "sensitivity", "comparisons", "third-quarter"):
        items = [r for r in table(name) if r["phase"] == phase]
        for item in items:
            selected = select(rows, item)
            valid = [r for r in selected if r["actual"]]
            if name == "samples":
                verify(
                    item,
                    dict(
                        issued=len(selected),
                        graded=len(valid),
                        issuers=len({r["cik"] for r in valid}),
                        industries=len({r["sic"] for r in valid}),
                    ),
                )
            elif name == "sensitivity":
                values = scores(valid, item["model"])
                verify(item, {k: v for k, v in values.items() if k in item})
            else:
                verify(
                    item,
                    paired(selected, "nine" if name == "comparisons" else "third", item["reference"]),
                )
        print(phase, name, len(items), flush=True)


if __name__ == "__main__":
    extra = series(table("seasonal"))
    for p in PHASES:
        rows = [
            dict(r, seasonal=extra[key]["seasonal"]) for key, r in series(table(p + "-grades")).items()
        ]
        coverage(p, rows)
        statistical_checks(p, rows)
        supplemental(p, rows)
