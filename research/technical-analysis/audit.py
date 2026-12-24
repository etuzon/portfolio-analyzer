"""Independent read-only reconstruction of the F-014 development replay.

No application, runner or model imports. The only shared market convention is
the XNYS session calendar. All comparisons use unrounded event probabilities.
"""

from __future__ import annotations

import csv
import hashlib
import itertools
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from statistics import fmean

import holidays
import numpy as np

SOURCE_SHA256 = "ebf76e8ab46236f615cd71ab0b28c4ebf113c29c870f35a309018edfa54f208e"
REFERENCE = Path(__file__).with_name("reference.csv")
YEARS = range(2021, 2027)
FEATURES = ("distance", "relative_volume", "rsi", "spread", "body", "gap", "range", "breadth")
MODELS = ("v1", "base", "origin_model", "v2")


def _check(ok, code):
    if not ok:
        raise ValueError("audit_" + code)


def _equal(value, target, code, tol=1e-10):
    if target is None:
        _check(value is None or value == "", code)
    else:
        _check(
            not isinstance(value, bool) and math.isclose(float(value), target, rel_tol=0, abs_tol=tol), code
        )


@dataclass(slots=True)
class Bar:
    day: str
    opening: float
    high: float
    low: float
    close: float
    basis: float
    volume: float | None
    atr: float | None = None
    rsi: float | None = None


def _raw(source):
    """Keep an explicit break at rejected rows. A missing volume alone is allowed."""
    prices, last = defaultdict(list), {}
    days, bad = set(), Counter()
    with source.open(encoding="utf-8-sig", newline="") as fp:
        reader = csv.reader(fp)
        _check(
            next(reader) == ["Ticker", "Date", "Open", "High", "Low", "Close", "Adj.Close", "Volume"],
            "header",
        )
        for symbol, day, opening, high, low, close, adj, volume in reader:
            _check(symbol and last.get(symbol, "") < day, "chronology")
            last[symbol] = day
            days.add(date.fromisoformat(day))
            vol = float(volume) if volume else None
            if not vol or not (0 < vol <= 1e18 and vol.is_integer()):
                vol = None
                bad["bad_volume"] += 1
            bar = None
            if all((opening, high, low, close, adj)):
                o, h, l, c, a = map(float, (opening, high, low, close, adj))
                if 1e-9 <= l < h <= 1e18 and l <= o <= h and l <= c <= h and 1e-9 <= a <= 1e18:
                    bar = Bar(day, o, h, l, c, a / c, vol)
                else:
                    bad["flat" if h == l else "invalid"] += 1
            else:
                bad["missing_price"] += 1
            prices[symbol].append(bar)
    start, end = min(days), max(days)
    _check((end - start).days <= 3660, "outside_v1_history")
    closed = holidays.financial_holidays("XNYS", years=range(start.year, end.year + 1))
    calendar = (start + timedelta(days=i) for i in range((end - start).days + 1))
    sessions = {
        d.isoformat(): i for i, d in enumerate(d for d in calendar if d.weekday() < 5 and d not in closed)
    }
    _check(all(d.isoformat() in sessions for d in days), "unexpected_session")
    coverage = dict(
        rows=sum(map(len, prices.values())),
        tickers=len(prices),
        dates=len(days),
        first=start.isoformat(),
        last=end.isoformat(),
        **bad,
    )
    return prices, sessions, coverage


def _segments(rows, sessions, guarded):
    run = []
    for bar in rows:
        if run and (
            bar is None
            or sessions[bar.day] != sessions[run[-1].day] + 1
            or abs(bar.basis - run[-1].basis) > 0.001 * max(bar.basis, run[-1].basis)
            or (guarded and abs(bar.close / run[-1].close - 1) > 0.40)
        ):
            yield run
            run = []
        if bar is not None:
            run.append(bar)
    if run:
        yield run


def _indicators(run):
    """Wilder averages seeded from changes 1..14, never across a break."""
    seed = []
    for i, (a, b) in enumerate(itertools.pairwise(run), 1):
        move = float(Decimal(str(b.close)) - Decimal(str(a.close)))
        tr = float(Decimal(str(max(b.high, a.close))) - Decimal(str(min(b.low, a.close))))
        values = tr, max(move, 0.0), max(-move, 0.0)
        if i <= 14:
            seed.append(values)
            if i < 14:
                continue
            avg = list(map(fmean, zip(*seed)))
        else:
            avg = [(13 * prior + obs) / 14 for prior, obs in zip(avg, values)]
        b.atr, up, down = avg
        b.rsi = (100 * up / (up + down)) if up + down else None


def _features(run, i, level, sign, breadth):
    bar = run[i]
    volumes = [s.volume for s in run[i - 20 : i]] if i >= 20 else []
    relative = bar.volume / fmean(volumes) if volumes and bar.volume and all(volumes) else None
    spread = None
    if i >= 29:
        closes = [r.close for r in run[i - 29 : i + 1]]
        spread = (fmean(closes[-10:]) - fmean(closes)) / bar.close
    prior = run[i - 1]
    tr = max(bar.high, prior.close) - min(bar.low, prior.close)
    return (
        sign * (bar.close - level) / prior.atr,
        relative,
        bar.rsi,
        spread,
        (bar.close - bar.opening) / (bar.high - bar.low),
        (bar.opening - prior.close) / prior.atr,
        tr / prior.atr,
        breadth.get(prior.day),
    )


@dataclass(slots=True)
class Alert:
    ticker: str
    origin: str
    confirmation: str
    entry: str
    exit: str
    maturity: str
    actual: int
    v1: float | None
    base: float | None
    x_origin: tuple
    x_confirmation: tuple
    level: float
    group: str
    v1_n: int
    base_n: int

    @property
    def fold(self):
        return int(self.origin[:4])

    @property
    def eligible(self):
        return self.fold in YEARS and self.maturity[:4] == self.origin[:4]

    @property
    def block(self):
        return self.confirmation[:4] + "Q" + str((int(self.confirmation[5:7]) + 2) // 3)


def _ticker_replay(ticker, runs, side, h, counts, breadth):
    # Grids restart at each gap. Mature ticker frequencies survive it.
    sign = 1 if side == "above" else -1
    n, hits = Counter(), Counter()
    for run in runs:
        for t in range(19, len(run), 2 * h):
            if t + 2 * h >= len(run):
                counts["pending"] += 1
                continue
            counts["n"] += 1
            window = run[t - 19 : t + 1]
            level = max(b.high for b in window) if sign == 1 else min(b.low for b in window)
            u = next((j for j in range(t + 1, t + h + 1) if sign * (run[j].close - level) > 0), None)
            if u is None:
                continue
            counts["alerts"] += 1
            y = int(run[u + h].close > run[u + 1].opening)
            counts["gains"] += y
            gap = round(float(abs(Decimal(str(level)) - Decimal(str(run[t].close)))) / run[t].atr, 12)
            group = int(gap > 1) + int(gap > 2)
            yield Alert(
                ticker,
                run[t].day,
                run[u].day,
                run[u + 1].day,
                run[u + h].day,
                run[t + 2 * h].day,
                y,
                hits[group] / n[group] if n[group] >= 10 else None,
                hits["all"] / n["all"] if n["all"] else None,
                _features(run, t, level, sign, breadth),
                _features(run, u, level, sign, breadth),
                level,
                ("0-1", "(1,2]", ">2")[group],
                n[group],
                n["all"],
            )
            for bucket in (group, "all"):
                n[bucket] += 1
                hits[bucket] += y


def _reconstruct(source):
    prices, sessions, coverage = _raw(source)
    alerts, counts = defaultdict(dict), defaultdict(Counter)
    for mode in ("standard", "guarded"):
        accepted = segments = 0
        segments_by_ticker = {t: list(_segments(r, sessions, mode == "guarded")) for t, r in prices.items()}
        advances = defaultdict(list)
        for runs in segments_by_ticker.values():
            for run in runs:
                for prev, bar in itertools.pairwise(run):
                    advances[bar.day].append(bar.close > prev.close)
        breadth = {day: fmean(changes) for day, changes in advances.items()}
        for ticker, runs in segments_by_ticker.items():
            accepted += sum(map(len, runs))
            segments += len(runs)
            for run in runs:
                _indicators(run)
            for h in (5, 10, 20, 60):
                for side in ("above", "below"):
                    key = (mode, side, h)
                    tally = counts[key]
                    before = tally["n"]
                    for event in _ticker_replay(ticker, runs, side, h, tally, breadth):
                        alerts[key][ticker, event.origin] = event
                    tally["tickers"] += int(tally["n"] > before)
        coverage[mode] = {"accepted": accepted, "runs": segments}
    return alerts, counts, coverage


def _key(row):
    return row["run"], row["side"], int(row["sessions"])


def _csv(path):
    with path.open(encoding="utf-8-sig", newline="") as fp:
        yield from csv.DictReader(fp)


def _reference(path, alerts, counts):
    result = []
    seen = set()
    for row in _csv(path):
        key = _key(row)
        _check(key in counts and key not in seen, "reference_grid")
        seen.add(key)
        for field in ("n", "alerts", "gains", "pending", "tickers"):
            _equal(row[field], counts[key][field], "reference_" + field)
        cases = [a for a in alerts[key].values() if a.v1 is not None]
        brier = {}
        _equal(row["post_up_scored"], len(cases), "reference_support")
        _equal(row["post_up_tickers"], len({a.ticker for a in cases}), "reference_tickers")
        for name, field in (("distance", "v1"), ("base", "base")):
            loss = fmean((getattr(a, field) - a.actual) ** 2 for a in cases) if cases else None
            _equal(row[f"post_up_{name}_brier"], loss, "reference_brier", 5e-7)
            brier[name + "_brier"] = loss
        result.append(
            dict(run=key[0], side=key[1], sessions=key[2], **counts[key], post_up_scored=len(cases), **brier)
        )
    _check(seen == set(counts), "reference_missing")
    return result


def _folds(path, alerts):
    """Recreate train/test membership using full-window maturity, even for early alerts."""
    folds = {}
    for row in _csv(path):
        key, year = _key(row), int(row["fold"])
        _check(key in alerts and year in YEARS and (key, year) not in folds, "fold_grid")
        train = [a for a in alerts[key].values() if a.maturity < f"{year}-01-01"]
        test = [a for a in alerts[key].values() if a.eligible and a.fold == year]
        _equal(row["train_n"], len(train), "train_n")
        _equal(row["test_n"], len(test), "test_n")
        for field, expected in (
            ("train_max_maturity", max((a.maturity for a in train), default="")),
            ("min_origin", min((a.origin for a in test), default="")),
            ("max_maturity", max((a.maturity for a in test), default="")),
        ):
            _check(row[field] == expected, "fold_cutoff")
        gains = sum(a.actual for a in train)
        ready = len(train) >= 100 and min(gains, len(train) - gains) >= 20
        _equal(row["train_gains"], gains, "train_gains")
        _check(row["enough_train"] == str(ready), "train_support")
        _equal(
            row["purged"], sum(a.fold < year <= int(a.maturity[:4]) for a in alerts[key].values()), "purged"
        )
        folds[key, year] = train, test, ready
    _check(len(folds) == len(YEARS) * len(alerts), "missing_fold")
    return folds


def _predictions(path, alerts, folds, n_features):
    seen, scored, forecasts = set(), defaultdict(list), {}
    for row in _csv(path):
        key, case = _key(row), (row["ticker"], row["origin"])
        _check(key in alerts and case in alerts[key] and (key, case) not in seen, "prediction_grid")
        seen.add((key, case))
        event = alerts[key][case]
        for name in ("confirmation", "entry", "exit", "maturity", "block", "group"):
            _check(row[name] == getattr(event, name), "prediction_" + name)
        for name in ("level", "actual", "fold", "v1_n", "base_n", "v1", "base"):
            _equal(row[name], getattr(event, name), "prediction_" + name)
        for suffix, values in (("_t", event.x_origin), ("_u", event.x_confirmation)):
            for field, value in zip(FEATURES[:n_features], values[:n_features], strict=True):
                _equal(row[field + suffix], value, "prediction_features", 1e-9)
        _equal(row["eligible"], int(event.eligible), "prediction_eligible")
        issued = event.eligible and folds[key, event.fold][2]
        matched = issued and event.v1 is not None and event.base is not None
        _equal(row["matched"], int(matched), "prediction_match")
        reason = ""
        if not event.eligible:
            reason = "outside_test_years" if event.fold not in YEARS else "cross_year_maturity"
        elif not issued:
            reason = "insufficient_training"
        elif event.base is None:
            reason = "no_prior_alert"
        elif event.v1 is None:
            reason = "v1_warmup_or_missing_group"
        _check(row["exclusion"] == reason, "exclusion")
        if not issued:
            _check(not row["origin_model"] and not row["v2"], "leaked_prediction")
            continue
        probabilities = {m: float(row[m]) for m in ("origin_model", "v2")}
        _check(all(0 <= p <= 1 for p in probabilities.values()), "probability")
        forecasts[key, event.ticker, event.origin] = probabilities
        if matched:
            scored[key].append((event, dict(v1=event.v1, base=event.base, **probabilities)))
    _check(len(seen) == sum(map(len, alerts.values())), "missing_prediction")
    return scored, forecasts


def _paired_losses(cases, control, half_year=False):
    """Rebuild paired intervals with independently grouped block totals."""
    if not cases:
        return None, None, None
    by_block = defaultdict(list)
    for event, probs in cases:
        block = event.block
        if half_year:
            block = block[:4] + ("H1" if block[-1] in "12" else "H2")
        by_block[block].append((probs[control] - event.actual) ** 2 - (probs["v2"] - event.actual) ** 2)
    gains = [by_block[k] for k in sorted(by_block)]
    observed = math.fsum(map(math.fsum, gains)) / len(cases)
    if len(gains) < 2:
        return observed, None, None
    picks = np.random.default_rng(1402).integers(len(gains), size=(2000, len(gains)))
    sums, sizes = np.array(list(map(math.fsum, gains))), np.array(list(map(len, gains)))
    samples = np.sum(sums[picks], axis=1) / np.sum(sizes[picks], axis=1)
    lo, hi = np.percentile(samples, (2.5, 97.5))
    return observed, float(lo), float(hi)


def _scores(row, cases):
    _equal(row["matched"], len(cases), "matched")
    _equal(row["matched_gains"], sum(a.actual for a, p in cases), "matched_gains")
    _equal(row["observed"], fmean(a.actual for a, p in cases) if cases else None, "observed")
    losses = {}
    for model in MODELS:
        losses[model] = fmean((p[model] - a.actual) ** 2 for a, p in cases) if cases else None
        _equal(row[model + "_brier"], losses[model], "brier")
    for model in MODELS[:-1]:
        _equal(row["gain_vs_" + model], losses[model] - losses["v2"] if cases else None, "gain")


def _details(cycle, alerts, scored):
    by_ticker, by_fold, bins = defaultdict(list), defaultdict(list), defaultdict(list)
    for key, cases in scored.items():
        for event, probabilities in cases:
            by_ticker[key, event.ticker].append((event, probabilities))
            by_fold[key, event.fold].append((event, probabilities))
            for model, p in probabilities.items():
                bins[key, model, min(int(p * 5), 4)].append((p, event.actual))
    seen = set()
    for row in _csv(cycle / "calibration.csv"):
        key, model, band = _key(row), row["model"], int(float(row["lower"]) * 5)
        ident = key, model, band
        _check(key in alerts and model in MODELS and 0 <= band < 5 and ident not in seen, "bin_grid")
        seen.add(ident)
        group = bins[ident]
        _equal(row["lower"], band / 5, "bin_lower")
        _equal(row["upper"], (band + 1) / 5, "bin_upper")
        _equal(row["n"], len(group), "bin_size")
        for i, field in enumerate(("mean", "observed")):
            _equal(row[field], fmean(v[i] for v in group) if group else None, "bin_rate")
    _check(len(seen) == len(alerts) * 5 * len(MODELS), "missing_bin")
    for row in _csv(cycle / "folds.csv"):
        _scores(row, by_fold[_key(row), int(row["fold"])])
    seen.clear()
    for row in _csv(cycle / "per_ticker.csv"):
        key, symbol = _key(row), row["ticker"]
        _check(key in alerts and (key, symbol) not in seen, "ticker_grid")
        seen.add((key, symbol))
        _scores(row, by_ticker[key, symbol])
    _check(set(by_ticker) <= seen, "missing_ticker")


def _metrics(path, alerts, counts, scored):
    rows = json.loads(path.read_text())
    seen = set()
    for row in rows:
        key = _key(row)
        _check(key in counts and key not in seen, "summary_grid")
        seen.add(key)
        cases = scored.get(key, [])
        tickers = {a.ticker for a, p in cases}
        blocks = {a.block for a, p in cases}
        years = {a.fold for a, p in cases}
        eligible = sum(a.eligible for a in alerts[key].values())
        for field, target in (
            ("years", len(years)),
            ("pending", counts[key]["pending"]),
            ("unmatched", eligible - len(cases)),
            ("coverage", len(cases) / eligible if eligible else None),
            ("starts", counts[key]["n"]),
            ("alerts", counts[key]["alerts"]),
            ("gains", counts[key]["gains"]),
            ("eligible", eligible),
            ("tickers", len(tickers)),
            ("blocks", len(blocks)),
        ):
            _equal(row[field], target, "summary_" + field)
        supported = len(cases) >= 500 and len(tickers) >= 30 and len(blocks) >= 12 and len(years) >= 3
        _check(row["supported"] is supported, "support_gate")
        _scores(row, cases)
        for model in MODELS:
            if model != "v2":
                for suffix, value in zip(("", "_lo", "_hi"), _paired_losses(cases, model)):
                    _equal(row["gain_vs_" + model + suffix], value, "paired_gain")
                for suffix, value in zip(("_half_lo", "_half_hi"), _paired_losses(cases, model, True)[1:]):
                    _equal(row["gain_vs_" + model + suffix], value, "paired_sensitivity")
            gaps = [0.0] * 5
            confusion = Counter()
            for event, p in cases:
                gaps[min(int(p[model] * 5), 4)] += p[model] - event.actual
                predicted = p[model] >= 0.5
                confusion[("t" if predicted == event.actual else "f") + ("p" if predicted else "n")] += 1
            for label in ("tp", "fp", "tn", "fn"):
                _equal(row[model + "_" + label], confusion[label], "confusion")
            _equal(row[model + "_bias"], sum(gaps) / len(cases) if cases else None, "bias")
            _equal(row[model + "_ece"], sum(map(abs, gaps)) / len(cases) if cases else None, "ece")
    _check(seen == set(counts), "summary_missing")


def _fits(path, folds, forecasts, cycle, n_features):
    """Check training-only preprocessing and logistic optimality without sklearn."""
    seen = set()
    required = {
        (key, year, name)
        for (key, year), (_, test, ready) in folds.items()
        if ready and test
        for name in ("v2", "origin_model")
    }
    for fit in json.loads(path.read_text()):
        key, year, name = _key(fit), fit["fold"], fit["estimator"]
        ident = key, year, name
        _check(ident in required and ident not in seen, "fit_grid")
        seen.add(ident)
        train, test, _ = folds[key, year]
        attribute = "x_origin" if name == "origin_model" else "x_confirmation"
        x = np.array([getattr(r, attribute)[:n_features] for r in train + test], dtype=float)
        missing = np.isnan(x)
        medians = [
            float(np.median(c[np.isfinite(c)])) if np.isfinite(c).any() else 0.0 for c in x[: len(train)].T
        ]
        x = np.column_stack((np.where(missing, medians, x), missing))
        means, scales = x[: len(train)].mean(0), x[: len(train)].std(0)
        scales[scales == 0] = 1
        for attr, target in (("medians", medians), ("means", means), ("scales", scales)):
            _check(
                len(fit[attr]) == len(target) and np.allclose(fit[attr], target, atol=1e-10, rtol=1e-10),
                "preprocessing",
            )
        if cycle in (2, 3):
            # Independent label and loss audit only. No second tree implementation.
            continue
        z = (x - means) / scales
        w, intercept = np.asarray(fit["coefficients"], dtype=float), float(fit["intercept"])
        _check(w.shape == (z.shape[1],), "coefficients")
        p = 1 / (1 + np.exp(-(z @ w + intercept)))
        residual = p[: len(train)] - [a.actual for a in train]
        gradient = np.r_[np.sum(residual), z[: len(train)].T @ residual + 10 * w] / len(train)
        _check(np.max(abs(gradient)) <= 1e-6, "logistic_gradient")
        for event, expected in zip(test, p[len(train) :], strict=True):
            _equal(forecasts[key, event.ticker, event.origin][name], expected, "logistic_probability", 1e-9)
    _check(seen == required, "missing_fit")
    return len(seen)


def verify(source: Path, cycle: Path) -> dict:
    """Raise a fixed error code on discrepancies. Never write to the evidence folder."""
    try:
        _check(hashlib.sha256(source.read_bytes()).hexdigest() == SOURCE_SHA256, "source_digest")
        alerts, counts, coverage = _reconstruct(source)
        reference = _reference(REFERENCE, alerts, counts)
        plan = json.loads((cycle / "protocol.json").read_text())
        number = plan["cycle"]
        _check(type(number) is int and 1 <= number <= 5, "cycle")
        n_features = (4, 4, 4, 7, 8)[number - 1]
        _check(
            plan["folds"] == list(YEARS) and plan["feature_order"] == list(FEATURES[:n_features]), "protocol"
        )
        folds = _folds(cycle / "folds.csv", alerts)
        scored, forecasts = _predictions(cycle / "predictions.csv", alerts, folds, n_features)
        fits = _fits(cycle / "fits.json", folds, forecasts, number, n_features)
        _metrics(cycle / "metrics.json", alerts, counts, scored)
        _details(cycle, alerts, scored)
        return {
            "status": "passed",
            "coverage": coverage,
            "source_sha256": SOURCE_SHA256,
            "cells": len(reference),
            "folds": len(folds),
            "fits": fits,
            "logistic_fit_checks": 0 if number in (2, 3) else fits,
            "events": sum(map(len, alerts.values())),
            "scored": sum(map(len, scored.values())),
            "historical": reference,
        }
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        ArithmeticError,
        OSError,
        csv.Error,
        StopIteration,
    ) as exc:
        if isinstance(exc, ValueError) and str(exc).startswith("audit_"):
            raise
        raise ValueError("audit_invalid_evidence") from None
