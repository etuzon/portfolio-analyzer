"""Check classifications, paired uncertainty and prespecified limits without the study engine."""

import sys
from collections import Counter, defaultdict

from oracle import ALL, SEVEN, records, rows

sys.path.insert(0, str(SEVEN / "qa"))
from decisions import paired, verify
from statistics_check import intervals, scores

PRIMARY = ("v6", "growth", "margin", "both", "third", "persistence", "neutral", "nine")
CLASS = ("negative", "neutral", "positive")
DIMENSIONS = (
    "year",
    "sic",
    "clear",
    "outside_aggregates",
    "possible_subtraction",
    "target_seen",
    "member_accession_seen",
    "roster_2026",
    "regrouped",
    "asset_event",
    "flag",
    "labor",
    "rates",
    "batch",
)


def scope(cases, name):
    tests = {
        "all": lambda r: True,
        "clear": lambda r: r["clear"] == "1",
        "no_alert": lambda r: r["asset_event"] == r["flag"] == "0",
        "no_aggregate": lambda r: r["outside_aggregates"] == "1",
        "no_subtraction": lambda r: r["clear"] == "1" and r["possible_subtraction"] == "0",
    }
    return list(filter(tests[name], cases))


def grouped(cases, phase):
    counts = Counter(r["reason"] for r in cases)
    reasons = rows(phase + "-gaps")
    assert len(reasons) == len(counts)
    assert counts == {r["reason"]: int(r["n"]) for r in reasons}
    groups = defaultdict(list)
    for r in cases:
        for d in DIMENSIONS:
            groups[d, r[d]].append(r)
    cells = rows(phase + "-groups")
    assert len(cells) == len(groups)
    for r in cells:
        batch = groups.pop((r["dimension"], r["value"]))
        valid = [x for x in batch if x["actual"]]
        hits = {m: sum(x["actual"] == x[m] for x in valid) for m in ALL}
        verify(r, dict(calls=len(batch), n=len(valid), **hits))
        if r["dimension"] == "batch":
            assert len(batch) <= 10
    assert not groups
    print(phase, len(cells), "subgroup and populated batch counts verified")


def gate(phase, cases, measures, pairs):
    yes = [r for r in cases if r["actual"]]
    base = measures["all", "v6"]
    candidate = measures["all", "both"]
    diff = candidate["hits"] - base["hits"]
    limits = {
        "same_coverage": all(measures["all", m]["n"] == len(yes) for m in ALL),
        "gain": 100 * diff >= 3 * len(yes),
        "reversals": candidate["reversals"] <= base["reversals"],
    }
    for m in PRIMARY:
        if m != "both":
            limits["beat_" + m] = candidate["hits"] > measures["all", m]["hits"]
    for m in ("v6", "third", "persistence"):
        pair = pairs["all", "both", m]
        limits["issuer_" + m] = pair.get("cik_gain_low", 0) > 0
        if m != "persistence":
            limits["linked_" + m] = pair.get("linked_low", 0) > 0
            sub = pairs["clear", "both", m]
            limits["clear_count"] = sub["n"] >= 30
            limits["clear_issuer_" + m] = sub.get("cik_gain_low", 0) > 0
        print(
            phase,
            "both vs",
            m,
            "percentage points",
            *(
                round(100 * pair[k], 3)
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
    for k in ("balanced_accuracy", "macro_f1"):
        limits[k] = candidate[k] - base[k] >= -0.01
    for dim in ("year", "sic"):
        margins = defaultdict(list)
        for r in yes:
            margins[r[dim]].append(int(r["actual"] == r["both"]) - int(r["actual"] == r["v6"]))
        tested = [a for a in margins.values() if len(a) >= 30]
        limits[dim] = bool(tested) and all(100 * sum(a) >= -5 * len(a) for a in tested)
        print(phase, len(tested), dim, "cells with at least 30 cases")
    limits["all_pass"] = all(limits.values())
    assert rows(phase + "-limits") == [{k: str(v) for k, v in limits.items()}]
    print(phase, "failed:", [k for k, v in limits.items() if not v and k != "all_pass"], flush=True)


def results(phase):
    cases = rows(phase + "-grades")
    assert all(r[m] in CLASS for m in ALL for r in cases)
    grouped(cases, phase)
    samples = {}
    for name in ("all", "clear", "no_alert", "no_aggregate", "no_subtraction"):
        selected = scope(cases, name)
        if any(r["actual"] for r in selected):
            samples[name] = selected
    measures, pairs = {}, {}
    stats, contrasts = rows(phase + "-metrics"), rows(phase + "-contrasts")
    for r in stats:
        name, model = r["scope"], r["model"]
        sample = samples[name]
        valid = [x for x in sample if x["actual"]]
        numbers = scores(valid, model)
        expected = dict(calls=len(sample), **numbers, **intervals(valid, model))
        verify(r, expected)
        assert all(not v for k, v in r.items() if k not in {"scope", "model"} and k not in expected)
        measures[name, model] = numbers
    assert len(stats) == len(measures) == len(ALL) * len(samples)
    needed = {(m, ref) for m in ALL for ref in ("v6", "third") if m != ref}
    needed.update(("both", m) for m in PRIMARY if m != "both")
    needed.update((m, "flat_" + m) for m in ("growth", "margin", "both"))
    for r in contrasts:
        name, m, ref = [r[k] for k in ("scope", "model", "reference")]
        pair = paired(samples[name], m, ref)
        verify(r, pair)
        assert all(
            not v for k, v in r.items() if k not in {"scope", "model", "reference"} and k not in pair
        )
        pairs[name, m, ref] = pair
    assert len(contrasts) == len(pairs)
    assert set(pairs) == {(scope, m, ref) for m, ref in needed for scope in samples}
    print(phase, len(stats), "model classifications,", len(contrasts), "paired comparisons")
    gate(phase, cases, measures, pairs)


def coverage():
    attempts = records(SEVEN / "attempts.csv")
    grouped = Counter(r["batch"] for r in attempts)
    assert max(grouped.values()) == 10
    print(len(attempts), "attempts in", len(grouped), "batches")
    for phase in ("early", "final"):
        batch = [r for r in attempts if (int(r["year"]) < 2020) == (phase == "early")]
        eligible = [r for r in batch if not r["annual_reason"]]
        valid = [r for r in eligible if not r["interim"]]
        issued = [r for r in valid if r["reason"] == "forecast"]
        print(
            phase,
            "complete calendar annual, annual group, interim, forecast",
            len(eligible) + sum(r["annual_reason"] == "under_three" for r in batch),
            len(eligible),
            len(valid),
            len(issued),
        )


if __name__ == "__main__":
    coverage()
    for phase in ("early", "final"):
        results(phase)
