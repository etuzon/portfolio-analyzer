"""Read-only V4 audit. Trial losses and prior forecasts are inputs here.
The separate reproduction run checks those inputs by fitting again.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

import numpy as np

import audit
import v3_audit as v3
import v4_oracle
from audit import _check, _equal
from v4_replay import predict

FEATURES = (
    *audit.FEATURES[:4],
    "market_return",
    "market_volatility",
    "relative_5",
    "relative_20",
    "advance_share",
    "above_average",
    "close_location",
    "consolidation",
    "volume_surge",
    "range_ratio",
    "vol_ratio",
    "peer_return",
    "peer_correlation",
    "failure_rate",
    "failure_count",
)
ALL = list(range(len(FEATURES)))
GROUPS = {
    "regime": [4, 5],
    "relative": [6, 7],
    "breadth": [8, 9],
    "quality": [10, 11, 12],
    "compression": [13, 14],
    "peers": [15, 16],
    "failures": [17, 18],
}
BOOSTERS = ("lightgbm", "xgboost", "catboost")
MEMBERS = ("combined", *BOOSTERS)
MODELS = (*GROUPS, *MEMBERS, "experts", "vote", "adaptive", "bayes", "sigmoid")
EDGES = [0.45, 0.5, 0.55]


def _columns(name):
    return ALL[:4] + GROUPS[name] if name in GROUPS else ALL


def _supported(y):
    gains = sum(y)
    return len(y) >= 100 and min(gains, len(y) - gains) >= 20


def _split(events, year, recorded):
    def earlier(boundary):
        return [a for a in events if int(a.maturity[:4]) < boundary]

    def year_only(y):
        return [a for a in events if a.fold == y == int(a.maturity[:4])]

    parts = {
        "fit": earlier(year - 2),
        "tune": year_only(year - 2),
        "prior": earlier(year - 1),
        "calibration": year_only(year - 1),
        "refit": earlier(year),
        "test": year_only(year),
    }
    _check(parts.keys() == recorded.keys(), "partition_grid")
    for name, sample in parts.items():
        _check(
            sample and (name == "test" or _supported([a.actual for a in sample])),
            "partition_support",
        )
        _check(
            recorded[name]
            == {
                "n": len(sample),
                "min_origin": min(a.origin for a in sample),
                "max_maturity": max(a.maturity for a in sample),
            },
            "partition_" + name,
        )
    return parts


def _inputs(fold, parts, archived, controls, features):
    mode = fold["mode"]
    pooled = fmean(a.actual for a in parts["refit"])
    for event, row in zip(parts["test"], fold["rows"], strict=True):
        key = mode, event.ticker, event.origin
        _check((row["ticker"], row["origin"]) == key[1:], "test_grid")
        v3._identity(row, event)
        identity = tuple(
            map(
                str,
                (
                    event.ticker,
                    event.origin,
                    event.confirmation,
                    event.entry,
                    event.exit,
                    event.maturity,
                    event.block,
                    event.actual,
                    int(event.v1 is not None and event.base is not None),
                ),
            )
        )
        prior = controls.pop((mode, identity))
        _check(
            set(prior) == {p + n for p in ("v3_", "raw_") for n in v3.MODELS}, "v3_grid"
        )
        for p in prior.values():
            _check(0 <= p <= 1, "v3_probability")
        expected = (
            {"v1": event.v1, "base": event.base, "pooled": pooled, "coin": 0.5}
            | archived[key]
            | prior
        )
        _check(expected.keys() == row["controls"].keys(), "control_grid")
        for name, value in expected.items():
            _equal(row["controls"][name], value, "control_" + name)
        _check(set(row["predictions"]) == set(MODELS), "prediction_grid")
        for name, actual, value in zip(FEATURES, row["x"], features[key], strict=True):
            _equal(actual, value, "feature_" + name, 1e-8)
    return np.array([features[mode, a.ticker, a.origin] for a in parts["refit"]], float)


def _meta(meta, parts):
    _check(meta["members"] == list(MEMBERS) and meta["edges"] == EDGES, "meta_grid")
    _check(set(meta["prior_predictions"]) == set(MEMBERS), "prior_grid")
    y = np.array([a.actual for a in parts["calibration"]])
    stack = np.array([meta["prior_predictions"][name] for name in MEMBERS])
    _check(
        stack.shape == (len(MEMBERS), len(y)) and ((stack >= 0) & (stack <= 1)).all(),
        "prior_probability",
    )
    losses = ((stack - y) ** 2).mean(axis=1)
    weights = np.exp(-100 * (losses - min(losses)))
    for field, target in (("prior_brier", losses), ("weights", weights / sum(weights))):
        for actual, value in zip(meta[field], target, strict=True):
            _equal(actual, value, "meta_" + field)
    p = stack.mean(axis=0)
    pooled = fmean(a.actual for a in parts["prior"])
    _check(len(meta["posterior"]) == 4, "posterior_grid")
    for estimate, low, high in zip(
        meta["posterior"], [0, *EDGES], [*EDGES, 2], strict=True
    ):
        sample = y[(p >= low) & (p < high)]
        _equal(
            estimate, (pooled * 200 + sum(sample)) / (200 + len(sample)), "posterior"
        )
    slope, intercept = meta["sigmoid"]
    bounded = np.clip(p, 1e-6, 1 - 1e-6)
    x = np.log(bounded / (1 - bounded))
    v3._optimal(
        x[:, None],
        y,
        np.array([slope]),
        v3._sigmoid(x * slope + intercept),
        10,
        "sigmoid_gradient",
    )


def _regimes(x):
    out = np.full(len(x), -1)
    for i, (trend, sd) in enumerate(x[:, 4:6]):
        if math.isfinite(trend) and math.isfinite(sd):
            out[i] = (
                3 if sd >= 0.015 else 2 if trend > 0.02 else 0 if trend < -0.02 else 1
            )
    return out


def _depths(trials):
    _check(set(trials) == set(BOOSTERS), "trial_names")
    selected = {}
    for name, grid in trials.items():
        _check(
            [r["depth"] for r in grid] == [1, 2]
            and all(0 <= r["brier"] <= 1 for r in grid),
            "trial_grid",
        )
        selected[name] = 1 if grid[0]["brier"] <= grid[1]["brier"] else 2
    return selected


def _model(name, state, depth, train, y, matrix):
    _check(
        state["kind"] == name and state["columns"] == _columns(name), "model_columns"
    )
    _check(state["depth"] == depth, "trial_selection")
    _check(len(state["trees"]) == 40, "tree_count")
    if name not in BOOSTERS:
        _equal(state["rate"], 0.04, "boosting_rate")
        _equal(
            state["intercept"],
            math.log(sum(y) / (len(y) - sum(y))),
            "boosting_intercept",
        )
    columns = state["columns"]
    v3._matrix({"width": len(columns), **state}, train[:, columns], len(y))
    return predict(state, matrix)


def _replay(fold, train, y, matrix):
    depths = _depths(fold["trials"])
    _check(set(fold["models"]) == set(GROUPS) | set(MEMBERS), "models")
    values = {
        name: _model(name, state, depths.get(name, 2), train, y, matrix)
        for name, state in fold["models"].items()
    }
    groups, routes = _regimes(train), _regimes(matrix)
    experts = {str(i): groups == i for i in range(4) if _supported(y[groups == i])}
    _check(experts.keys() == fold["experts"].keys(), "expert_grid")
    values["experts"] = values["combined"].copy()
    for key, mask in experts.items():
        dest = routes == int(key)
        values["experts"][dest] = _model(
            "expert", fold["experts"][key], 2, train[mask], y[mask], matrix[dest]
        )
    meta = fold["meta"]
    vote = sum(values[k] for k in MEMBERS) / len(MEMBERS)
    values["vote"] = vote
    values["adaptive"] = sum(
        values[k] * w for k, w in zip(MEMBERS, meta["weights"], strict=True)
    )
    slope, intercept = meta["sigmoid"]
    clipped = np.clip(vote, 1e-6, 1 - 1e-6)
    values["sigmoid"] = v3._sigmoid(intercept + slope * np.log(clipped / (1 - clipped)))
    values["bayes"] = np.array(meta["posterior"])[
        sum((vote >= edge).astype(int) for edge in EDGES)
    ]
    return values


def _fold(fold, events, archived, controls, features):
    parts = _split(events, fold["year"], fold["partitions"])
    train = _inputs(fold, parts, archived, controls, features)
    _meta(fold["meta"], parts)
    y = np.array([a.actual for a in parts["refit"]])
    rows = fold["rows"]
    test = np.array([r["x"] for r in rows], float)
    matched = np.array([bool(r["matched"]) for r in rows])
    observed = np.array([a.actual for a in parts["test"]])[matched]
    rng = np.random.default_rng(1402 + fold["year"])
    batches = [train, test]
    for i in ALL:
        shuffled = test[matched]
        rng.shuffle(shuffled[:, i])
        batches.append(shuffled)
    values = _replay(fold, train, y, np.vstack(batches))
    _check(
        set(fold["train_brier"]) == set(fold["importance"]) == set(MODELS),
        "fold_scores",
    )
    for name, forecast in values.items():
        _equal(
            fold["train_brier"][name],
            np.mean((y - forecast[: len(y)]) ** 2),
            "train_brier_" + name,
            1e-8,
        )
        p = forecast[len(y) : len(y) + len(rows)]
        for row, value in zip(rows, p, strict=True):
            reported = row["predictions"][name]
            _check(0 <= reported <= 1, "probability")
            _equal(reported, value, "prediction_" + name, 1e-8)
        shuffled = forecast[len(y) + len(rows) :].reshape(len(ALL), -1)
        impacts = np.mean((shuffled - observed) ** 2, axis=1) - np.mean(
            (p[matched] - observed) ** 2
        )
        importance = fold["importance"][name]
        _check(
            set(importance) == {FEATURES[i] for i in _columns(name)}, "importance_grid"
        )
        for field, value in importance.items():
            _equal(value, impacts[FEATURES.index(field)], "importance_" + field, 1e-8)
    return [
        (a, r["controls"] | r["predictions"])
        for a, r in zip(parts["test"], rows, strict=True)
    ]


def _adjusted(matched, name, best):
    groups = defaultdict(list)
    for a, p in matched:
        groups[a.block].append((p[best] - a.actual) ** 2 - (p[name] - a.actual) ** 2)
    blocks = [groups[k] for k in sorted(groups)]
    totals = np.array(list(map(math.fsum, blocks)))
    counts = np.array(list(map(len, blocks)))
    picks = np.random.default_rng(1402).integers(len(blocks), size=(20000, len(blocks)))
    return np.percentile(totals[picks].sum(1) / counts[picks].sum(1), 5 / len(MODELS))


def _diagnosis(records, matched):
    _check([r["model"] for r in records] == list(v3.MODELS), "diagnosis_grid")
    for record in records:
        raw, issued = "raw_" + record["model"], "v3_" + record["model"]
        for summary, year in zip(
            [record, *record["annual"]], [None, *audit.YEARS], strict=True
        ):
            sample = [(a, p) for a, p in matched if not year or a.fold == year]
            _check(summary.get("year") == year, "diagnosis_year")
            _equal(summary["matched"], len(sample), "diagnosis_n")
            _equal(
                summary["observed"],
                fmean(a.actual for a, p in sample),
                "diagnosis_observed",
            )
            for prefix, name in (("raw", raw), ("calibrated", issued)):
                _equal(
                    summary[prefix + "_mean"],
                    fmean(p[name] for a, p in sample),
                    "diagnosis_mean",
                )
                _equal(
                    summary[prefix + "_brier"],
                    v3._brier(sample, name),
                    "diagnosis_brier",
                )


def _report(folds, cases, report):
    matched = [(a, p) for a, p in cases if a.v1 is not None and a.base is not None]
    for field, value in {
        "eligible": len(cases),
        "matched": len(matched),
        "gains": sum(a.actual for a, p in matched),
        "tickers": len({a.ticker for a, p in matched}),
        "blocks": len({a.block for a, p in matched}),
        "years": len({a.fold for a, p in matched}),
    }.items():
        _equal(report[field], value, field)
    _diagnosis(report["diagnosis"], matched)
    _check(set(report["missing_features"]) == set(FEATURES), "missing_grid")
    for i, field in enumerate(FEATURES):
        _equal(
            report["missing_features"][field],
            sum(r["x"][i] is None for f in folds for r in f["rows"]),
            "missing_features",
        )
    controls = {n: v3._brier(matched, n) for n in cases[0][1] if n not in MODELS}
    complete = {
        n: v3._brier(cases, n)
        for n in controls
        if all(p[n] is not None for a, p in cases)
    }
    for field, expected in (("controls", controls), ("all_controls", complete)):
        _check(report[field].keys() == expected.keys(), field)
        for n, score in expected.items():
            _equal(report[field][n], score, field + "_brier")
    best = min(controls, key=controls.get)
    _check(report["best_control"] == best, "best_control")
    ranks = report["rankings"]
    _check(
        [r["model"] for r in ranks]
        == sorted(MODELS, key=lambda n: v3._brier(matched, n)),
        "ranking",
    )
    for r in ranks:
        name = r["model"]
        _equal(r["brier"], v3._brier(matched, name), "brier")
        _equal(r["all_brier"], v3._brier(cases, name), "all_brier")
        _equal(r["adjusted_lo"], _adjusted(matched, name, best), "adjusted_lo")
        _check(r["comparisons"].keys() == controls.keys(), "comparisons")
        for control, record in r["comparisons"].items():
            stats = v3._paired(matched, name, control, record)
            if control == best:
                for k, v in zip(
                    ("gain", "lo", "hi", "half_lo", "half_hi"), stats, strict=True
                ):
                    _equal(r[k], v, "best_" + k)
        confusion = Counter()
        bins = defaultdict(list)
        for a, p in matched:
            positive = p[name] >= 0.5
            confusion[
                ("t" if positive == a.actual else "f") + ("p" if positive else "n")
            ] += 1
            bins[min(int(5 * p[name]), 4)].append(p[name] - a.actual)
        for label in ("tp", "tn", "fp", "fn"):
            _equal(r["confusion"][label], confusion[label], "confusion")
        residuals = list(map(math.fsum, bins.values()))
        _equal(r["ece"], sum(map(abs, residuals)) / len(matched), "ece")
        _equal(r["bias"], sum(residuals) / len(matched), "bias")
        totals = defaultdict(float)
        for fold, point in zip(folds, r["curve"], strict=True):
            subset = [(a, p) for a, p in matched if a.fold == fold["year"]]
            expected = {
                "year": fold["year"],
                "matched": len(subset),
                "train_n": fold["partitions"]["refit"]["n"],
                "train_brier": fold["train_brier"][name],
                "brier": v3._brier(subset, name),
                "control_brier": v3._brier(subset, best),
            }
            for field, value in expected.items():
                _equal(point[field], value, "curve_" + field)
            for field, value in fold["importance"][name].items():
                totals[field] += len(subset) * value
        _check(r["importance"].keys() == totals.keys(), "importance_summary")
        for field, total in totals.items():
            _equal(r["importance"][field], total / len(matched), "importance_summary")
    return len(matched)


def verify(
    source: Path,
    folder: Path,
    history: dict[int, bytes],
    v3_controls: dict,
    reports: dict,
) -> dict:
    """Reconstruct the fixed upper five-session cohort and replay all saved folds."""
    try:
        _check(
            hashlib.sha256(source.read_bytes()).hexdigest() == audit.SOURCE_SHA256,
            "source_digest",
        )
        alerts, counts, coverage = audit._reconstruct(source)
        reference = audit._reference(audit.REFERENCE, alerts, counts)
        events = {
            m: sorted(
                alerts[m, "above", 5].values(), key=lambda a: (a.ticker, a.origin)
            )
            for m in v3.MODES
        }
        archived = v3._archived_controls(history, events)
        controls = v3_controls.copy()
        features = v4_oracle.features(source, events)
        _check(set(reports) == set(v3.MODES), "report_grid")
        matched = {}
        for mode in v3.MODES:
            folds, cases = [], []
            for year in audit.YEARS:
                fold = json.loads(
                    (folder / f"{mode}-{year}" / "fold.json").read_bytes()
                )
                _check(fold["mode"] == mode and fold["year"] == year, "fold_identity")
                cases.extend(_fold(fold, events[mode], archived, controls, features))
                folds.append(fold)
            matched[mode] = _report(folds, cases, reports[mode])
        _check(not controls, "extra_controls")
        return {
            "status": "passed",
            "source_sha256": audit.SOURCE_SHA256,
            "coverage": coverage,
            "reference_cells": len(reference),
            "folds": len(v3.MODES) * len(audit.YEARS),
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
        RecursionError,
    ) as exc:
        if isinstance(exc, ValueError) and str(exc).startswith("audit_"):
            raise
        raise ValueError("audit_invalid_evidence") from None
