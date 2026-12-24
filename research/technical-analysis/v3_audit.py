"""Read-only audit of the fixed V3 upper-break study.

Reconstruct markets and labels with the V2 independent auditor. Evaluate
serialized models directly, without importing the trainer or scikit-learn.
Trial selection is checked against the recorded grid. This does not retrain
the trial estimators or independently recover their learned split points.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

import numpy as np

import audit
from audit import _check, _equal

MODES = ("standard", "guarded")
PARAMETERS = {"logistic": (10, 100), "random_forest": (2, 4), "gradient_boosting": (1, 2)}
MODELS = (*PARAMETERS, "ensemble")
FEATURES = (*audit.FEATURES, "volume_body", "distance_range", "momentum", "participation")


def _features(event):
    x = event.x_confirmation
    distance, volume, rsi, spread, body, _, span, breadth = x
    return (
        *x,
        None if volume is None else volume * body,
        distance * span,
        None if rsi is None or spread is None else (rsi - 50) * spread,
        None if volume is None or breadth is None else volume * breadth,
    )


def _identity(row, event):
    for name in ("confirmation", "entry", "exit", "maturity", "block"):
        _check(row[name] == getattr(event, name), "identity_" + name)
    _equal(row["actual"], event.actual, "actual")
    _equal(row["matched"], int(event.v1 is not None and event.base is not None), "match")


def _archived_controls(history, events):
    """Join complete eligible V2 cohorts by identity, never CSV row offset."""
    _check(3 <= len(history) <= 5 and set(history) == set(range(1, len(history) + 1)), "history")
    expected = {(mode, a.ticker, a.origin): a for mode, cases in events.items() for a in cases if a.eligible}
    controls = defaultdict(dict)
    for cycle, contents in history.items():
        seen = set()
        for row in csv.DictReader(io.StringIO(contents.decode("utf-8-sig"))):
            if row["side"] != "above" or row["sessions"] != "5" or row["eligible"] != "1":
                continue
            key = row["run"], row["ticker"], row["origin"]
            _check(key in expected and key not in seen, "archive_grid")
            seen.add(key)
            event = expected[key]
            _identity(row, event)
            for name in ("fold", "base", "v1"):
                _equal(row[name], getattr(event, name), "archive_" + name)
            for name, prefix in (("v2", "cycle"), ("origin_model", "origin")):
                probability = float(row[name])
                _check(0 <= probability <= 1, "archive_probability")
                controls[key][f"{prefix}_{cycle}"] = probability
        _check(seen == expected.keys(), "archive_missing")
    return controls


def _split(events, year, recorded):
    jan, july, end = f"{year - 1}-01-01", f"{year - 1}-07-01", f"{year}-01-01"
    prior = [a for a in events if a.maturity < end]
    partitions = {
        "fit": [a for a in prior if a.maturity < jan],
        "tune": [a for a in prior if a.origin >= jan and a.maturity < july],
        "refit": [a for a in prior if a.maturity < july],
        "calibration": [a for a in prior if a.origin >= july],
        "test": [a for a in events if a.eligible and a.fold == year],
    }
    _check(recorded.keys() == partitions.keys(), "partition_grid")
    for name, sample in partitions.items():
        if name in ("fit", "refit", "calibration"):
            gains = sum(a.actual for a in sample)
            _check(len(sample) >= 100 and min(gains, len(sample) - gains) >= 20, "partition_support")
        record = recorded[name]
        _equal(record["n"], len(sample), "partition_n")
        _check(record["min_origin"] == min(a.origin for a in sample), "partition_origin")
        _check(record["max_maturity"] == max(a.maturity for a in sample), "partition_maturity")
    return partitions, fmean(a.actual for a in prior)


def _rows(fold, test, archived, pooled):
    remaining = {(a.ticker, a.origin): a for a in test}
    ordered = []
    for row in fold["rows"]:
        key = row["ticker"], row["origin"]
        _check(key in remaining, "test_grid")
        event = remaining.pop(key)
        _identity(row, event)
        for actual, expected in zip(row["x"], _features(event), strict=True):
            _equal(actual, expected, "feature", 1e-9)
        controls = {"v1": event.v1, "base": event.base, "pooled": pooled, "coin": 0.5}
        controls.update(archived[fold["mode"], *key])
        _check(row["controls"].keys() == controls.keys(), "control_grid")
        for name, expected in controls.items():
            _equal(row["controls"][name], expected, "control_" + name)
        _check(set(row["predictions"]) == set(MODELS), "prediction_grid")
        ordered.append(event)
    _check(not remaining, "test_missing")
    return ordered


def _validate_selection(name, model):
    grid = [(width, param) for width in (8, 12) for param in PARAMETERS[name]]
    _check(len(model["trials"]) == len(grid), "trial_missing")
    for trial, key in zip(model["trials"], grid, strict=True):
        _check((trial["width"], trial["param"]) == key and 0 <= trial["brier"] <= 1, "trial_grid")
    best = min(model["trials"], key=lambda t: t["brier"])
    _check((model["width"], model["param"]) == (best["width"], best["param"]), "trial_selection")


def _matrix(model, raw, n):
    values = raw[:, : model["width"]]
    missing = np.isnan(values)
    medians = [np.nanmedian(c) if np.isfinite(c).any() else 0.0 for c in values[:n].T]
    x = np.column_stack((np.where(missing, medians, values), missing))
    means, scales = x[:n].mean(0), x[:n].std(0)
    scales[scales == 0] = 1
    for name, expected in (("means", means), ("scales", scales), ("medians", medians)):
        stored = np.asarray(model[name], dtype=float)
        _check(
            stored.shape == np.shape(expected) and np.allclose(stored, expected, atol=1e-10, rtol=1e-10),
            "refit_" + name,
        )
    return (x - model["means"]) / model["scales"]


def _tree(tree, x, depth, forest):
    """Walk child links, comparing float32 observations with double thresholds."""
    left, right, feature, threshold, value = (
        np.asarray(tree[k]) for k in ("left", "right", "feature", "threshold", "value")
    )
    _check(all(v.shape == (len(left),) for v in (left, right, feature, threshold, value)), "tree_shape")
    _check(np.isfinite(value).all() and np.isfinite(threshold).all(), "tree_finite")
    if forest:
        _check(np.all((value >= 0) & (value <= 1)), "forest_probability")
    split = left != -1
    _check(
        np.array_equal(split, right != -1) and np.all((feature[split] >= 0) & (feature[split] < x.shape[1])),
        "tree_split",
    )
    children = np.concatenate((left[split], right[split]))
    _check(np.array_equal(np.sort(children), np.arange(1, len(left))), "tree_links")
    levels = np.zeros(len(left), dtype=int)
    for node in np.flatnonzero(split):
        _check(min(left[node], right[node]) > node and levels[node] < depth, "tree_depth")
        levels[[left[node], right[node]]] = levels[node] + 1
    nodes = np.zeros(len(x), dtype=int)
    for _ in range(depth):
        ix = np.flatnonzero(split[nodes])
        at = nodes[ix]
        nodes[ix] = np.where(x[ix, feature[at]] <= threshold[at], left[at], right[at])
    return value[nodes]


def _sigmoid(x):
    return np.exp(-np.logaddexp(0, -x))


def _optimal(x, y, weights, probabilities, alpha, code):
    residual = probabilities - y
    gradient = np.r_[sum(residual), x.T @ residual + alpha * weights] / len(y)
    _check(np.max(abs(gradient)) < 1e-6, code)


def _predict(name, model, raw, y_fit, y_cal):
    _validate_selection(name, model)
    n, m = len(y_fit), len(y_cal)
    x = _matrix(model, raw, n)
    if name == "logistic":
        w = np.asarray(model["coefficients"])
        _check(w.shape == (x.shape[1],), "coefficients")
        p = _sigmoid(x @ w + model["intercept"])
        _optimal(x[:n], y_fit, w, p[:n], model["param"], "logistic_gradient")
    else:
        forest = name == "random_forest"
        trees = model["trees"]
        _check(len(trees) == (64 if forest else 40), "tree_count")
        single = x.astype(np.float32)
        total = sum(_tree(tree, single, model["param"], forest) for tree in trees)
        if forest:
            p = total / len(trees)
        else:
            prior = np.mean(y_fit)
            _equal(model["intercept"], math.log(prior / (1 - prior)), "boosting_intercept")
            _equal(model["rate"], 0.04, "boosting_rate")
            p = _sigmoid(model["intercept"] + model["rate"] * total)
    p = np.clip(p, 1e-6, 1 - 1e-6)
    logits = np.log(p / (1 - p))
    calibration = model["calibration"]
    slope = calibration["slope"]
    calibrated = _sigmoid(logits * slope + calibration["intercept"])
    _optimal(
        logits[n : n + m, None], y_cal, np.array([slope]), calibrated[n : n + m], 10, "calibration_gradient"
    )
    return calibrated


def _fold(fold, events, archived):
    parts, pooled = _split(events, fold["year"], fold["partitions"])
    test = _rows(fold, parts["test"], archived, pooled)
    fit, cal = parts["refit"], parts["calibration"]
    observed = np.array([a.actual for a in fit + cal + test])
    n, k = len(fit), len(fit) + len(cal)
    # Retain the saved test precision after comparing every input independently.
    # A tiny feature difference at a float32 threshold can change a leaf.
    future = np.array([r["x"] for r in fold["rows"]], dtype=float)
    matched = np.array([a.v1 is not None and a.base is not None for a in test])
    raw = [np.array([_features(a) for a in fit + cal], dtype=float), future]
    rng = np.random.default_rng(1402 + fold["year"])
    for j in range(len(FEATURES)):
        permuted = future[matched].copy()
        permuted[:, j] = rng.permutation(permuted[:, j])
        raw.append(permuted)
    raw = np.vstack(raw)
    _check(fold["models"].keys() == PARAMETERS.keys(), "models")
    forecasts = {
        name: _predict(name, model, raw, observed[:n], observed[n:k])
        for name, model in fold["models"].items()
    }
    forecasts["ensemble"] = np.mean(list(forecasts.values()), axis=0)
    _check(set(fold["train_brier"]) == set(fold["importance"]) == set(MODELS), "fold_scores")
    for name, prediction in forecasts.items():
        _equal(fold["train_brier"][name], np.mean((prediction[:n] - observed[:n]) ** 2), "train_brier", 1e-8)
        test_p = prediction[k : len(observed)]
        for row, p in zip(fold["rows"], test_p, strict=True):
            reported = row["predictions"][name]
            _check(0 <= reported <= 1, "probability")
            _equal(reported, p, "prediction_" + name, 1e-8)
        actual = observed[k:][matched]
        baseline = np.mean((test_p[matched] - actual) ** 2)
        shuffled = prediction[len(observed) :].reshape(len(FEATURES), -1)
        importance = np.mean((shuffled - actual) ** 2, axis=1) - baseline
        _check(set(fold["importance"][name]) == set(FEATURES), "importance_grid")
        for field, value in zip(FEATURES, importance, strict=True):
            _equal(fold["importance"][name][field], value, "importance_" + field, 1e-8)
    return [(a, r["controls"] | r["predictions"]) for a, r in zip(test, fold["rows"], strict=True)]


def _brier(cases, name):
    return fmean((p[name] - a.actual) ** 2 for a, p in cases)


def _paired(cases, name, control, comparison):
    # The V2 auditor takes "v2" as the candidate field. Supply the V3 column.
    pair = [(a, {"v2": p[name], control: p[control]}) for a, p in cases]
    quarter = audit._paired_losses(pair, control)
    half = audit._paired_losses(pair, control, True)
    for field, value in zip(("gain", "lo", "hi", "half_lo", "half_hi"), quarter + half[1:], strict=True):
        _equal(comparison[field], value, "paired_" + field)
    return quarter + half[1:]


def _report(folds, cases, report):
    matched = [(a, p) for a, p in cases if a.v1 is not None and a.base is not None]
    _equal(report["eligible"], len(cases), "eligible")
    _equal(report["matched"], len(matched), "matched")
    _equal(report["gains"], sum(a.actual for a, _ in matched), "gains")
    _equal(report["tickers"], len({a.ticker for a, _ in matched}), "tickers")
    _equal(report["years"], len({a.fold for a, _ in matched}), "years")
    _equal(report["blocks"], len({a.block for a, _ in matched}), "blocks")
    controls = {name: _brier(matched, name) for name in matched[0][1].keys() - set(MODELS)}
    _check(report["controls"].keys() == controls.keys(), "controls")
    for name, value in controls.items():
        _equal(report["controls"][name], value, "control_score")
    best = min(controls, key=controls.get)
    _check(report["best_control"] == best, "best_control")
    rankings = report["rankings"]
    _check(
        [r["model"] for r in rankings] == sorted(MODELS, key=lambda name: _brier(matched, name)), "ranking"
    )
    for entry in rankings:
        name = entry["model"]
        _equal(entry["brier"], _brier(matched, name), "brier")
        _equal(entry["all_brier"], _brier(cases, name), "all_brier")
        gaps = defaultdict(list)
        confusion = Counter()
        for event, probabilities in matched:
            p = probabilities[name]
            gaps[min(int(5 * p), 4)].append(p - event.actual)
            positive = p >= 0.5
            confusion[("t" if positive == event.actual else "f") + ("p" if positive else "n")] += 1
        for label in ("tp", "tn", "fp", "fn"):
            _equal(entry["confusion"][label], confusion[label], "confusion")
        sums = list(map(math.fsum, gaps.values()))
        _equal(entry["bias"], math.fsum(sums) / len(matched), "bias")
        _equal(entry["ece"], math.fsum(map(abs, sums)) / len(matched), "ece")
        _check(entry["comparisons"].keys() == controls.keys(), "comparisons")
        for control in controls:
            stats = _paired(matched, name, control, entry["comparisons"][control])
            if control == best:
                for field, value in zip(("gain", "lo", "hi", "half_lo", "half_hi"), stats, strict=True):
                    _equal(entry[field], value, "best_" + field)
        _check(set(entry["peers"]) == set(MODELS) - {name}, "peers")
        for peer, comparison in entry["peers"].items():
            _paired(matched, name, peer, comparison)
        importance = dict.fromkeys(FEATURES, 0.0)
        for point, fold in zip(entry["curve"], folds, strict=True):
            year = fold["year"]
            subset = [(a, p) for a, p in matched if a.fold == year]
            _equal(point["year"], year, "curve_year")
            _equal(point["matched"], len(subset), "curve_matched")
            _equal(point["train_n"], fold["partitions"]["refit"]["n"], "curve_train")
            _equal(point["train_brier"], fold["train_brier"][name], "curve_train_brier")
            _equal(point["brier"], _brier(subset, name), "curve_brier")
            _equal(point["control_brier"], _brier(subset, best), "curve_control")
            for field in FEATURES:
                importance[field] += fold["importance"][name][field] * len(subset)
        _check(entry["importance"].keys() == importance.keys(), "report_importance_grid")
        for field, total in importance.items():
            _equal(entry["importance"][field], total / len(matched), "report_importance")
    return len(matched)


def verify(source: Path, folder: Path, history: dict[int, bytes], reports: dict) -> dict:
    """Validate every fold and summary, or fail closed with a bounded error."""
    try:
        _check(hashlib.sha256(source.read_bytes()).hexdigest() == audit.SOURCE_SHA256, "source_digest")
        alerts, counts, coverage = audit._reconstruct(source)
        reference = audit._reference(audit.REFERENCE, alerts, counts)
        events = {mode: list(alerts[mode, "above", 5].values()) for mode in MODES}
        archived = _archived_controls(history, events)
        _check(set(reports) == set(MODES), "report_grid")
        matched = {}
        for mode in MODES:
            folds, cases = [], []
            for year in audit.YEARS:
                fold = json.loads((folder / f"{mode}-{year}" / "fold.json").read_text())
                _check(fold["mode"] == mode and fold["year"] == year, "fold_identity")
                cases.extend(_fold(fold, events[mode], archived))
                folds.append(fold)
            matched[mode] = _report(folds, cases, reports[mode])
        n = len(MODES) * len(audit.YEARS)
        return {
            "status": "passed",
            "source_sha256": audit.SOURCE_SHA256,
            "coverage": coverage,
            "reference_cells": len(reference),
            "folds": n,
            "fits": n * len(PARAMETERS),
            "eligible": len(archived),
            "matched": matched,
            "predictions": len(archived) * len(MODELS),
            "archive_cycles": len(history),
        }
    except (
        ValueError,
        TypeError,
        AttributeError,
        LookupError,
        ArithmeticError,
        OSError,
        csv.Error,
        StopIteration,
    ) as exc:
        if isinstance(exc, ValueError) and str(exc).startswith("audit_"):
            raise
        raise ValueError("audit_invalid_evidence") from None
