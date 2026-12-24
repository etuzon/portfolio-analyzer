"""Read-only V5 verification against raw inputs and the previously sealed V4 folds.

No trainer imports. Reconstruct all training inputs and holdout observations,
then walk the archived trees. A separate refit checks how the trees were learned.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

import audit
import v3_audit as v3
import v4_audit as v4
from audit import _check, _equal
from v4_replay import predict

FEATURES = (*audit.FEATURES[:4], "range_ratio", "vol_ratio", "filing_age", "vix_close", "vix_change")
MODELS = {"earnings": list(range(7)), "volatility": [0, 1, 2, 3, 4, 5, 7, 8], "joint": list(range(9))}
CIKS = {"AXON": 1069183, "MRVL": 1835632, "AVGO": 1730168, "MRNA": 1682852, "GM": 1467858}
EASTERN = ZoneInfo("America/New_York")


def _filings(records, tickers):
    days = defaultdict(set)
    for r in records:
        ticker = r["ticker"]
        if (
            ticker not in tickers
            or r["form"] != "8-K"
            or "2.02" not in (r["items"] or "").split(",")
            or r["ticker_confidence"] != "as_of"
            or r["acceptance_source"] != "filing_header"
            or (ticker in CIKS and r["cik"] != str(CIKS[ticker]).zfill(10))
        ):
            continue
        known, stamp = r["knowledge_date"], r["announced_at"]
        if not (known and stamp and known.tzinfo and stamp.tzinfo and r["filed_date"]):
            continue
        announced = stamp.astimezone(EASTERN).date()
        if announced != r["announced_date_et"] or stamp > known:
            continue
        day = max(r["filed_date"], announced, known.astimezone(EASTERN).date())
        if day <= date(2026, 12, 18):
            days[ticker].add(day)
    return {t: sorted(v) for t, v in days.items()}


def _read_filings(path, tickers):
    libs = str(Path(__file__).resolve().parent / ".work" / "v5-libs")
    if libs not in sys.path:
        sys.path.append(libs)
    import pyarrow.parquet as pq

    columns = [
        "ticker", "cik", "form", "items", "ticker_confidence", "acceptance_source",
        "knowledge_date", "announced_at", "announced_date_et", "filed_date",
    ]
    table = pq.read_table(path, columns=columns, filters=[("ticker", "in", sorted(tickers))])
    return _filings(table.to_pylist(), tickers)


def _age(days, confirmation):
    if confirmation > date(2026, 12, 18):
        return None
    before = bisect_left(days, confirmation)
    if before:
        age = (confirmation - days[before - 1]).days
        if age <= 120:
            return age
    return None


def _vix(path, sessions):
    closes = {}
    for row in audit._csv(path):
        day = datetime.strptime(row["DATE"], "%m/%d/%Y").date()
        if day <= date(2026, 12, 21) and row["CLOSE"]:
            value = float(row["CLOSE"])
            _check(day not in closes and math.isfinite(value) and value > 0, "vix_close")
            closes[day] = value
    result = {}
    for u, session in enumerate(sessions):
        price = closes.get(sessions[u - 1]) if u >= 1 else None
        earlier = closes.get(sessions[u - 6]) if u >= 6 else None
        delta = price - earlier if price is not None and earlier is not None else None
        result[session] = price, delta
    return result


def _features(source, sources, events):
    prices, sessions, _ = audit._raw(source)
    days = sorted({date.fromisoformat(row["Date"]) for row in audit._csv(source)})
    vix = _vix(sources / "VIX_History.csv", days)
    filings = _read_filings(sources / "announcements.parquet", prices.keys())
    features = {}
    for mode, alerts in events.items():
        # The first four features and segment boundaries come from the independent
        # raw-price audit. The two compression windows both stop before confirmation.
        needed = {(a.ticker, a.confirmation): a for a in alerts}
        for ticker, bars in prices.items():
            for run in audit._segments(bars, sessions, mode == "guarded"):
                for u, bar in enumerate(run):
                    event = needed.pop((ticker, bar.day), None)
                    if event is None:
                        continue
                    span = vol = None
                    if u >= 21:
                        data = run[u - 21 : u]
                        c = np.array([b.close for b in data])
                        tr = np.maximum([b.high for b in data[1:]], c[:-1]) - np.minimum(
                            [b.low for b in data[1:]], c[:-1]
                        )
                        returns = c[1:] / c[:-1] - 1
                        span = tr[-5:].mean() / tr.mean()
                        if np.ptp(returns):
                            vol = returns[-5:].std() / returns.std()
                    day = date.fromisoformat(bar.day)
                    features[mode, ticker, event.origin] = [
                        *event.x_confirmation[:4], span, vol, _age(filings.get(ticker, ()), day), *vix[day]
                    ]
        _check(not needed, "feature_grid")
    return features


def _row(event, old, row, expected):
    for item in (old, row):
        _check((item["ticker"], item["origin"]) == (event.ticker, event.origin), "test_grid")
        v3._identity(item, event)
    _check(set(old["predictions"]) == set(v4.MODELS) and len(old["controls"]) == 18, "prior_grid")
    _check(len(row["controls"]) == 34 and row["controls"] == old["controls"] | old["predictions"],
           "prior_controls")
    _check(set(row["predictions"]) == set(MODELS), "prediction_grid")
    for name, actual, target in zip(FEATURES, row["x"], expected, strict=True):
        _check(actual is None or type(actual) in (float, int), "feature_" + name)
        _equal(actual, target, "feature_" + name, 1e-8)


def _fold(fold, prior, events, features):
    mode, year = fold["mode"], fold["year"]
    parts = v4._split(events, year, prior["partitions"])
    _check(fold["partitions"] == {k: prior["partitions"][k] for k in ("refit", "test")}, "partitions")
    rows = fold["rows"]
    for event, old, row in zip(parts["test"], prior["rows"], rows, strict=True):
        _row(event, old, row, features[mode, event.ticker, event.origin])
    train = np.asarray([features[mode, a.ticker, a.origin] for a in parts["refit"]], float)
    y = np.array([a.actual for a in parts["refit"]])
    test = np.asarray([r["x"] for r in rows], float)
    mask = np.array([a.v1 is not None and a.base is not None for a in parts["test"]])
    actual = np.array([a.actual for a in parts["test"]])[mask]
    rng = np.random.default_rng(1402 + year)
    batches = [train, test]
    for i in range(len(FEATURES)):
        shuffled = test[mask]
        rng.shuffle(shuffled[:, i])
        batches.append(shuffled)
    matrix = np.vstack(batches)
    for key in ("models", "importance", "train_brier"):
        _check(fold[key].keys() == MODELS.keys(), "fold_" + key)
    for name, columns in MODELS.items():
        model = fold["models"][name]
        _check(model["kind"] == name and model["columns"] == columns, "model_columns")
        _check(model["depth"] == 2 and len(model["trees"]) == 40, "model_trees")
        _equal(model["rate"], 0.04, "rate")
        _equal(model["intercept"], math.log(y.sum() / (len(y) - y.sum())), "intercept")
        v3._matrix(dict(model, width=len(columns)), train[:, columns], len(y))
        forecast = predict(model, matrix)
        _equal(fold["train_brier"][name], np.mean((y - forecast[:len(y)]) ** 2), "train_brier")
        p = forecast[len(y):len(y) + len(rows)]
        for row, probability in zip(rows, p, strict=True):
            value = row["predictions"][name]
            _check(0 <= value <= 1, "probability")
            _equal(value, probability, "prediction_" + name)
        shuffled = forecast[len(y) + len(rows):].reshape(len(FEATURES), -1)
        impacts = np.mean((shuffled - actual) ** 2, axis=1) - np.mean((p[mask] - actual) ** 2)
        importance = fold["importance"][name]
        _check(set(importance) == {FEATURES[i] for i in columns}, "importance_grid")
        for i in columns:
            _equal(importance[FEATURES[i]], impacts[i], "importance_" + FEATURES[i])
    return [(a, r["controls"] | r["predictions"]) for a, r in zip(parts["test"], rows, strict=True)]


def _coverage(rows):
    rows = [r["x"] for r in rows]
    return {
        "earnings": sum(x[6] is not None for x in rows),
        "vix": sum(None not in x[7:] for x in rows),
        "both": sum(None not in x[6:] for x in rows),
    }


def _sensitivity(record, matched, name, best, complete):
    def gain(sample):
        return v3._brier(sample, best) - v3._brier(sample, name) if sample else None

    for field, present in (("both", True), ("incomplete", False)):
        subset = [(a, p) for a, p in matched if ((a.ticker, a.origin) in complete) == present]
        _equal(record[field], gain(subset), "sensitivity_" + field)
    _check(set(record["omit_year"]) == set(map(str, audit.YEARS)), "sensitivity_years")
    for year in audit.YEARS:
        subset = [(a, p) for a, p in matched if a.fold != year]
        _equal(record["omit_year"][str(year)], gain(subset), "sensitivity_omit_year")


def _adjusted(matched, name, best):
    groups = defaultdict(list)
    for a, p in matched:
        groups[a.block].append((p[best] - a.actual) ** 2 - (p[name] - a.actual) ** 2)
    blocks = [groups[k] for k in sorted(groups)]
    totals = np.array(list(map(math.fsum, blocks)))
    counts = np.array(list(map(len, blocks)))
    picks = np.random.default_rng(1402).integers(len(blocks), size=(20000, len(blocks)))
    return np.percentile(totals[picks].sum(1) / counts[picks].sum(1), 5 / len(MODELS))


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
    rows = [r for f in folds for r in f["rows"]]
    _check(report["coverage"] == _coverage(rows), "coverage")
    _check(report["matched_coverage"] == _coverage(r for r in rows if r["matched"]), "matched_coverage")
    annual = {str(f["year"]): _coverage(f["rows"]) | {"eligible": len(f["rows"])} for f in folds}
    _check(report["annual_coverage"] == annual, "annual_coverage")
    both = {(r["ticker"], r["origin"]) for r in rows if None not in r["x"][6:]}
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
        _sensitivity(r["sensitivity"], matched, name, best, both)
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


def verify(source: Path, folder: Path, prior: Path, sources: Path, reports: dict) -> dict:
    """Check all folds, controls, coverage, rankings and paired comparisons."""
    try:
        _check(hashlib.sha256(source.read_bytes()).hexdigest() == audit.SOURCE_SHA256, "source_digest")
        alerts, counts, coverage = audit._reconstruct(source)
        reference = audit._reference(audit.REFERENCE, alerts, counts)
        events = {
            mode: sorted(alerts[mode, "above", 5].values(), key=lambda a: (a.ticker, a.origin))
            for mode in v3.MODES
        }
        features = _features(source, sources, events)
        _check(set(reports) == set(v3.MODES), "report_grid")
        matched = {}
        eligible = 0
        for mode in v3.MODES:
            folds, cases = [], []
            for year in audit.YEARS:
                path = Path(f"{mode}-{year}") / "fold.json"
                fold, old = (json.loads((base / path).read_bytes()) for base in (folder, prior))
                for item in (fold, old):
                    _check(item["mode"] == mode and item["year"] == year, "fold_identity")
                cases.extend(_fold(fold, old, events[mode], features))
                folds.append(fold)
            matched[mode] = _report(folds, cases, reports[mode])
            eligible += len(cases)
        return {
            "status": "passed",
            "source_sha256": audit.SOURCE_SHA256,
            "coverage": coverage,
            "reference_cells": len(reference),
            "folds": len(v3.MODES) * len(audit.YEARS),
            "eligible": eligible,
            "matched": matched,
            "predictions": eligible * len(MODELS),
            "comparisons": sum(len(r["controls"]) * len(MODELS) for r in reports.values()),
        }
    except (
        ValueError, TypeError, AttributeError, LookupError, ArithmeticError, OSError,
        csv.Error, StopIteration, RecursionError, ImportError,
    ) as exc:
        if isinstance(exc, ValueError) and str(exc).startswith("audit_"):
            raise
        raise ValueError("audit_invalid_evidence") from None
