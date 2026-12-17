"""Build a portable, offline research report from the graded comparisons."""

import argparse
import csv
import json
from math import isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
PHASES = {"final": (2020, 2025), "early": (2012, 2019)}
SCOPES = ("all", "clear")
METHODS = ("v6", "growth", "margin", "both", "third", "nine", "persistence", "neutral")
REFERENCES = ("v6", "third")
CLASSES = ("positive", "neutral", "negative")


def rows(filename):
    with (STUDY / filename).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def figures(cases, metric, comparisons):
    """Check the counts and paired changes against individual grades before embedding."""
    n = len(cases)
    model = metric["model"]
    assert int(metric["n"]) == n
    assert all(r[model] in CLASSES and r["actual"] in CLASSES for r in cases)
    hits = sum(r[model] == r["actual"] for r in cases)
    reversals = sum({r["actual"], r[model]} == {"positive", "negative"} for r in cases)
    assert int(metric["hits"]) == hits and int(metric["reversals"]) == reversals
    assert isclose(float(metric["accuracy"]), hits / n)
    result = dict(hits=hits, reversals=reversals)
    for name in CLASSES:
        fp = sum(r[model] == name != r["actual"] for r in cases)
        fn = sum(r["actual"] == name != r[model] for r in cases)
        assert int(metric[name + "_fp"]) == fp and int(metric[name + "_fn"]) == fn
        result[name] = [fp, fn]
    for name in ("balanced_accuracy", "macro_f1"):
        result[name] = float(metric[name]) if metric[name] else None
    for ref in REFERENCES:
        if model == ref:
            continue
        row = comparisons[metric["scope"], model, ref]
        baseline = sum(r[ref] == r["actual"] for r in cases)
        assert int(row["n"]) == n and int(row["hits"]) == hits and int(row["reference_hits"]) == baseline
        gain = float(row["gain"])
        assert isclose(gain, (hits - baseline) / n, abs_tol=1e-12)
        bounds = [float(row[k]) if row.get(k) else None for k in ("cik_gain_low", "cik_gain_high")]
        if len({r["cik"] for r in cases}) > 1:
            assert -1 <= bounds[0] <= bounds[1] <= 1
        else:
            assert bounds == [None, None]
        result[ref] = [gain, *bounds]
    return result


def load():
    data = {}
    attempts = rows("../cycle-7/attempts.csv")
    for phase, (first, last) in PHASES.items():
        candidates = rows(phase + "-grades.csv")
        assert len(candidates) == len({(r["year"], r["cik"]) for r in candidates})
        assert all(first <= int(r["year"]) <= last for r in candidates)
        totals = sum(first <= int(r["year"]) <= last for r in attempts)
        metrics = {(r["scope"], r["model"]): r for r in rows(phase + "-metrics.csv")}
        contrasts = {(r["scope"], r["model"], r["reference"]): r for r in rows(phase + "-contrasts.csv")}
        data[phase] = dict(attempts=totals, calls=len(candidates))
        for scope in SCOPES:
            cases = [r for r in candidates if r["actual"] and (scope == "all" or r["clear"] == "1")]
            models = {m: figures(cases, metrics[scope, m], contrasts) for m in METHODS} if cases else {}
            control = sum(r["flat_both"] == r["actual"] for r in cases)
            if cases:
                assert int(metrics[scope, "flat_both"]["hits"]) == control
            data[phase][scope] = dict(
                n=len(cases), issuers=len({r["cik"] for r in cases}), models=models, control=control
            )
    final = data["final"]["all"]["models"]
    assert final["third"]["hits"] > final["both"]["hits"] > final["v6"]["hits"]
    assert rows("final-limits.csv")[0]["all_pass"] == "False"
    panels = [rows(f"q1-{panel}.csv") for panel in ("original", "screened")]
    data["pending"] = list(map(len, panels))
    assert data["pending"] == [29, 31]
    for panel in panels:
        assert len(panel) == len({r["cik"] for r in panel})
        assert all((r["start"], r["end"], r["by"], r["status"]) ==
                   ("01/01/2027", "31/03/2027", "30/06/2027", "pending") for r in panel)
    return data


def render(data):
    template = (HERE / "template.html").read_text(encoding="utf-8")
    assert template.count("@@DATA@@") == 1
    payload = json.dumps(data, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    return template.replace("@@DATA@@", payload)


def generate(check):
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    html = render(load())
    index = HERE / "index.html"
    if check:
        if index.read_text(encoding="utf-8") != html:
            raise ValueError("Run report/build.py to refresh the offline comparison.")
    else:
        index.write_text(html, encoding="utf-8")
    print("Report matches the individual grades and paired results.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
