"""Offline F-014 development replay. No provider, store or application entry point."""

import csv
import itertools
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from statistics import fmean

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from app.technical_analysis import _previous, split_history
from app.technical_patterns import indicators
from app.technical_study import HORIZONS, LOOKBACK, WARMUP, _episode, _setup

YEARS = tuple(range(2021, 2027))
SEED = 1402
DRAWS = 2000
THRESHOLDS = {
    "min_gain": 0.002,
    "max_ece": 0.05,
    "max_abs_bias": 0.03,
    "min_matched": 500,
    "min_tickers": 30,
    "min_blocks": 12,
    "min_years": 3,
    "min_train": 100,
    "min_class": 20,
}
LOGISTIC = {"alpha": 10.0, "solver": "lbfgs", "max_iter": 1000, "tol": 1e-10}
PLANS = (
    (
        "logistic",
        "Does a regularized linear combination of four confirmation inputs improve gain probabilities?",
        LOGISTIC,
    ),
    (
        "random_forest",
        "Can shallow bagged trees capture interactions between the same four inputs?",
        {
            "n_estimators": 64,
            "max_depth": 4,
            "min_samples_leaf": 30,
            "max_features": "sqrt",
            "n_jobs": 1,
            "random_state": SEED,
        },
    ),
    (
        "gradient_boosting",
        "Do sequential shallow trees improve on the same four inputs?",
        {
            "n_estimators": 40,
            "learning_rate": 0.04,
            "max_depth": 2,
            "min_samples_leaf": 30,
            "random_state": SEED,
        },
    ),
    (
        "logistic_technical",
        "Do candle shape, overnight gap and range expansion add information to the first model?",
        LOGISTIC,
    ),
    (
        "logistic_breadth",
        "Does lagged participation across the supplied tickers add information to the candle model?",
        LOGISTIC,
    ),
)
FEATURES = {
    "distance": "sign * (close - frozen level) / prior ATR14, sign +1 above or -1 below",
    "relative_volume": "volume / mean volume on 20 preceding bars, requiring all 21 volumes",
    "rsi": "Wilder RSI14 on closes, points 0 to 100",
    "spread": "(SMA10 - SMA30) / close",
    "body": "(close - open) / (high - low)",
    "gap": "(open - prior close) / prior ATR14",
    "range": "true range / prior ATR14",
    "breadth": "fraction advancing on previous XNYS session among supplied tickers with consecutive valid closes",
}
MODELS = ("v1", "base", "origin_model", "v2")


def protocol(cycle: int) -> dict:
    if type(cycle) is not int or not 1 <= cycle <= len(PLANS):
        raise ValueError("Unknown F-014 cycle")
    model, hypothesis, params = PLANS[cycle - 1]
    n = (4, 4, 4, 7, 8)[cycle - 1]
    return {
        "cycle": cycle,
        "model": model,
        "hypothesis": hypothesis,
        "parameters": params.copy(),
        "sample": "Previously examined CSV development data only. No sector, membership or live validation inferred.",
        "primary": "Standard upper alerts, 5 sessions. Lower rebounds and 10/20/60 sessions separate and secondary.",
        "grid": "Restart on V1 gaps. t=19+2Hk. Freeze 20-bar high/low through t. Require t+2H in the same run.",
        "label": "First strict closing breach u in t+1..t+H. Gain iff C[u+H] > O[u+1]. Omit non-triggers.",
        "timing": "Predict at close u. Origin comparator uses only inputs through t, same estimator refitted separately.",
        "sensitivity": "Guarded run restarts before absolute close-to-close changes >40%. No action inferred.",
        "features": dict(list(FEATURES.items())[:n]),
        "feature_order": list(FEATURES)[:n],
        "preprocessing": "Median by training column, zero when empty. Append missing flags in input order. "
        "Standardize all columns by training population SD, constant scale 1. No tuning or recalibration.",
        "controls": "Per ticker, side, horizon, run policy. All alert labels mature by t (including within year) for base. "
        "V1 uses at least 10 alerts in origin distance group [0,1], (1,2], >2 ATR14. Carry counts across resets.",
        "folds": list(YEARS),
        "training": "Train separately per side/horizon/run policy on all alerts mature before Jan 1. "
        "Test only origins maturing within that calendar year. No random splits.",
        "scoring": "Matched events only, weighted equally. Gain = control Brier minus V2 Brier. "
        "Forecast minus observed bias. ECE uses absolute gaps weighted by count in 5 equal bins, "
        "left inclusive with 1 in final bin. Confusion threshold >=0.5.",
        "uncertainty": f"{DRAWS} percentile 95% paired resamples of active confirmation quarters with replacement, "
        f"seed {SEED}, preserving all simultaneous stocks. Conditional on fitted forecasts. "
        "Half-year blocks as sensitivity. Few periods and dependence limit inference.",
        "thresholds": THRESHOLDS.copy(),
        "decision": "Require support, calibration, meaningful gain and lower bound >0 vs V1, base and strongest earlier "
        "control on matched cases. Report origin advantage separately. Never promote on this sample.",
        "stop": "User stop, QA blocker, two cycles without verified progress, no material next test or five cycles.",
    }


def paired(actual, candidate, control, blocks):
    """Event-weighted difference, resampling entire time blocks on identical cases."""
    if not len(actual):
        return None, None, None
    y = np.asarray(actual, dtype=float)
    loss = (np.asarray(control, dtype=float) - y) ** 2 - (np.asarray(candidate, dtype=float) - y) ** 2
    _, group = np.unique(blocks, return_inverse=True)
    sizes = np.bincount(group)
    if len(sizes) < 2:
        return float(loss.mean()), None, None
    totals = np.bincount(group, weights=loss)
    indices = np.random.default_rng(SEED).integers(len(sizes), size=(DRAWS, len(sizes)))
    differences = totals[indices].sum(axis=1) / sizes[indices].sum(axis=1)
    lo, hi = np.quantile(differences, [0.025, 0.975])
    return float(loss.mean()), float(lo), float(hi)


def _read(source):
    data = defaultdict(list)
    with Path(source).open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows) != ["Ticker", "Date", "Open", "High", "Low", "Close", "Adj.Close", "Volume"]:
            raise ValueError("Unexpected F-014 schema")
        for ticker, day, o, high, low, close, adj, volume in rows:
            bars = data[ticker]
            day = date.fromisoformat(day)
            if bars and bars[-1][0] >= day:
                raise ValueError("Non-chronological ticker")
            # Neutral action placeholders match the offline V1 adapter.
            bars.append((day, [o, high, low, close, volume, 0, 1, adj]))
    return data


def _histories(data):
    end = max(bars[-1][0] for bars in data.values())
    standard, guarded = {}, {}
    for ticker, bars in sorted(data.items()):
        segments, _ = split_history(bars, end)
        standard[ticker] = [indicators(segment) for segment in segments]
        guarded[ticker] = standard[ticker]
        alternative = list(bars)
        for i in range(1, len(bars)):
            day, values = bars[i]
            prev, close = bars[i - 1][1][3], values[3]
            if prev and close and abs(float(close) / float(prev) - 1) > 0.40:
                alternative[i] = day, [*values[:6], 2, values[-1]]
        if alternative != bars:
            segments, _ = split_history(alternative, end)
            guarded[ticker] = [indicators(segment) for segment in segments]
    return {"standard": standard, "guarded": guarded}


def _breadth(histories):
    counts = defaultdict(list)
    for segments in histories.values():
        for bars in segments:
            for previous, current in itertools.pairwise(bars):
                counts[current["date"]].append(current["close"] > previous["close"])
    return {day: fmean(values) for day, values in counts.items()}


def _features(bars, i, level, side, cycle, breadth):
    row, prior = bars[i], bars[i - 1]
    atr, close = prior["atr14"], row["close"]
    sign = 1 if side == "above" else -1
    values = [
        sign * (close - level) / atr if atr else None,
        row["relative_volume"],
        row["rsi14"],
        (row["sma10"] - row["sma30"]) / close if row["sma30"] else None,
    ]
    if cycle >= 4:
        values.extend(
            [
                (close - row["open"]) / (row["high"] - row["low"]),
                (row["open"] - prior["close"]) / atr if atr else None,
                row["true_range"] / atr if atr else None,
            ]
        )
    if cycle >= 5:
        values.append(breadth.get(_previous(date.fromisoformat(row["date"])).isoformat()))
    return values


def _events(histories, side, h, cycle, breadth):
    """Each earlier grid outcome has matured by the next origin, also across resets."""
    rows, starts, pending = [], Counter(), Counter()
    for ticker, segments in histories.items():
        groups = defaultdict(Counter)
        base = Counter()
        for bars in segments:
            for t in range(LOOKBACK - 1, len(bars), 2 * h):
                if t + 2 * h >= len(bars):
                    pending[ticker] += 1
                    continue
                starts[ticker] += 1
                setup = _setup(bars, t, side)
                event = _episode(bars, t, h, setup, side)
                confirmation = event["first_alert"]
                if not confirmation:
                    continue
                u = next(j for j in range(t + 1, t + h + 1) if bars[j]["date"] == confirmation)
                actual = int(event["outcomes"]["post_up"])
                year = int(event["origin"][:4])
                group = groups[setup["group"]]
                eligible = year in YEARS and int(event["end"][:4]) == year
                rows.append(
                    {
                        "ticker": ticker,
                        "origin": event["origin"],
                        "confirmation": confirmation,
                        "entry": bars[u + 1]["date"],
                        "exit": bars[u + h]["date"],
                        "maturity": event["end"],
                        "fold": year,
                        "block": f"{confirmation[:4]}Q{(int(confirmation[5:7]) - 1) // 3 + 1}",
                        "level": setup["level"],
                        "group": setup["group"],
                        "actual": actual,
                        "eligible": int(eligible),
                        "base_n": base["n"],
                        "v1_n": group["n"],
                        "base": base["hits"] / base["n"] if base["n"] else None,
                        "v1": group["hits"] / group["n"] if setup["group"] and group["n"] >= WARMUP else None,
                        "origin_model": None,
                        "v2": None,
                        "matched": 0,
                        "x_t": _features(bars, t, setup["level"], side, cycle, breadth),
                        "x_u": _features(bars, u, setup["level"], side, cycle, breadth),
                    }
                )
                for counter in (group, base):
                    counter.update(n=1, hits=actual)
    return rows, starts, pending


def _fit(train, test, key, plan):
    x = np.asarray([r[key] for r in train], dtype=float)
    medians = np.array([np.median(col[~np.isnan(col)]) if np.isfinite(col).any() else 0.0 for col in x.T])

    def prepare(matrix):
        missing = np.isnan(matrix)
        return np.column_stack((np.where(missing, medians, matrix), missing))

    scaler = StandardScaler()
    features = scaler.fit_transform(prepare(x))
    targets = [r["actual"] for r in train]
    estimator = {
        "random_forest": RandomForestClassifier,
        "gradient_boosting": GradientBoostingClassifier,
    }.get(plan["model"], LogisticRegression)
    model = estimator(**plan["parameters"]).fit(features, targets)
    audit = {"medians": medians.tolist(), "means": scaler.mean_.tolist(), "scales": scaler.scale_.tolist()}
    if estimator is LogisticRegression:
        if model.n_iter_[0] >= model.max_iter:
            raise RuntimeError("Logistic fit did not converge")
        audit.update(coefficients=model.coef_[0].tolist(), intercept=float(model.intercept_[0]))
    future = np.asarray([r[key] for r in test], dtype=float)
    forecast = model.predict_proba(scaler.transform(prepare(future)))[:, 1]
    return forecast.tolist(), audit


def _scores(rows):
    selected = [r for r in rows if r["matched"]]
    n = len(selected)
    y = [r["actual"] for r in selected]
    score = {"matched": n, "matched_gains": sum(y), "observed": fmean(y) if n else None}
    for name in MODELS:
        score[name + "_brier"] = fmean((r[name] - r["actual"]) ** 2 for r in selected) if n else None
    for name in MODELS[:-1]:
        score["gain_vs_" + name] = score[name + "_brier"] - score["v2_brier"] if n else None
    return score


def _predict(rows, plan, cell, fits, folds):
    for year in YEARS:
        boundary = f"{year}-01-01"
        train = [r for r in rows if r["maturity"] < boundary]
        test = [r for r in rows if r["eligible"] and r["fold"] == year]
        positives = sum(r["actual"] for r in train)
        enough = (
            len(train) >= THRESHOLDS["min_train"]
            and min(positives, len(train) - positives) >= THRESHOLDS["min_class"]
        )
        if test and enough:
            for key, name in (("x_t", "origin_model"), ("x_u", "v2")):
                forecasts, audit = _fit(train, test, key, plan)
                fits.append(dict(**cell, fold=year, estimator=name, **audit))
                for row, probability in zip(test, forecasts, strict=True):
                    row[name] = probability
            for row in test:
                row["matched"] = int(all(row[name] is not None for name in MODELS))
        folds.append(
            dict(
                **cell,
                fold=year,
                train_n=len(train),
                train_gains=positives,
                enough_train=enough,
                train_max_maturity=max((r["maturity"] for r in train), default=None),
                test_n=len(test),
                min_origin=min((r["origin"] for r in test), default=None),
                max_maturity=max((r["maturity"] for r in test), default=None),
                purged=sum(r["origin"] < boundary <= r["maturity"] for r in rows),
                **_scores(test),
            )
        )


def _metrics(rows, cell, calibration):
    selected = [r for r in rows if r["matched"]]
    actual = [r["actual"] for r in selected]
    candidate = [r["v2"] for r in selected]
    blocks = [r["block"] for r in selected]
    halves = [block[:4] + ("H1" if block[-1] <= "2" else "H2") for block in blocks]
    n = len(selected)
    tickers = len({r["ticker"] for r in selected})
    years = len({r["fold"] for r in selected})
    eligible = sum(r["eligible"] for r in rows)
    supported = (
        n >= THRESHOLDS["min_matched"]
        and tickers >= THRESHOLDS["min_tickers"]
        and len(set(blocks)) >= THRESHOLDS["min_blocks"]
        and years >= THRESHOLDS["min_years"]
    )
    result = dict(
        alerts=len(rows),
        gains=sum(r["actual"] for r in rows),
        eligible=eligible,
        unmatched=eligible - n,
        coverage=n / eligible if eligible else None,
        tickers=tickers,
        years=years,
        blocks=len(set(blocks)),
        supported=supported,
        **_scores(rows),
    )
    for name in MODELS[:-1]:
        control = [r[name] for r in selected]
        prefix = "gain_vs_" + name
        _, result[prefix + "_lo"], result[prefix + "_hi"] = paired(actual, candidate, control, blocks)
        _, result[prefix + "_half_lo"], result[prefix + "_half_hi"] = paired(
            actual, candidate, control, halves
        )
    for name in MODELS:
        errors = []
        for i in range(5):
            bucket = [r for r in selected if min(4, int(r[name] * 5)) == i]
            mean = fmean(r[name] for r in bucket) if bucket else None
            rate = fmean(r["actual"] for r in bucket) if bucket else None
            calibration.append(
                dict(
                    **cell,
                    model=name,
                    lower=i / 5,
                    upper=(i + 1) / 5,
                    n=len(bucket),
                    mean=mean,
                    observed=rate,
                )
            )
            if bucket:
                errors.append(len(bucket) * abs(mean - rate))
        result[name + "_ece"] = sum(errors) / n if n else None
        result[name + "_bias"] = fmean(r[name] - r["actual"] for r in selected) if n else None
        for outcome, positive, label in (
            (1, True, "tp"),
            (0, True, "fp"),
            (1, False, "fn"),
            (0, False, "tn"),
        ):
            result[name + "_" + label] = sum(
                r["actual"] == outcome and (r[name] >= 0.5) == positive for r in selected
            )
    return result


def _exclusion(row):
    if row["fold"] not in YEARS:
        return "outside_test_years"
    if not row["eligible"]:
        return "cross_year_maturity"
    if row["v2"] is None:
        return "insufficient_training"
    if row["base"] is None:
        return "no_prior_alert"
    if row["v1"] is None:
        return "v1_warmup_or_missing_group"
    return ""


def _json(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, allow_nan=False, indent=2, sort_keys=True)
        stream.write("\n")


def _csv(path, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _reconcile(source, cycle):
    """Reconstruct and check every grid cell before allowing any estimator to fit."""
    with Path(__file__).with_name("reference.csv").open(encoding="utf-8-sig", newline="") as stream:
        reference = list(csv.DictReader(stream))
    expected = {(r["run"], r["side"], int(r["sessions"])): r for r in reference}
    if len(expected) != len(reference):
        raise ValueError("Duplicate V1 reference")
    prepared = []
    for mode, histories in _histories(_read(source)).items():
        breadth = _breadth(histories) if cycle == 5 else {}
        for side in ("above", "below"):
            for h in HORIZONS:
                cell = {"run": mode, "side": side, "sessions": h}
                rows, starts, pending = _events(histories, side, h, cycle, breadth)
                matched = [r for r in rows if r["v1"] is not None]
                counts = {
                    "n": sum(starts.values()),
                    "tickers": len(starts),
                    "pending": sum(pending.values()),
                    "alerts": len(rows),
                    "gains": sum(r["actual"] for r in rows),
                    "post_up_scored": len(matched),
                    "post_up_tickers": len({r["ticker"] for r in matched}),
                }
                old = expected.pop((mode, side, h))
                for name, count in counts.items():
                    if int(old[name]) != count:
                        raise ValueError(f"V1 {cell} {name} mismatch")
                for name, control in (("distance", "v1"), ("base", "base")):
                    loss = old[f"post_up_{name}_brier"]
                    score = fmean((r[control] - r["actual"]) ** 2 for r in matched) if matched else None
                    if (round(score, 6) if matched else None) != (float(loss) if loss else None):
                        raise ValueError(f"V1 {cell} {name} Brier mismatch")
                prepared.append((cell, rows, starts, pending, tuple(histories)))
    if expected:
        raise ValueError("Unexpected V1 cells")
    return prepared


def run(source: Path, out: Path, cycle: int) -> list[dict]:
    """Called by the local controller after V1 reconciliation, once per new folder."""
    plan = protocol(cycle)
    _json(out / "protocol.json", plan)
    metrics, predictions, folds, calibration, per_ticker, exclusions, fits = [], [], [], [], [], [], []
    with threadpool_limits(limits=1):
        for cell, rows, starts, pending, tickers in _reconcile(source, cycle):
            _predict(rows, plan, cell, fits, folds)
            summary = _metrics(rows, cell, calibration)
            metrics.append(
                dict(**cell, starts=sum(starts.values()), pending=sum(pending.values()), **summary)
            )
            by_ticker, counts = defaultdict(list), Counter()
            for row in rows:
                reason = _exclusion(row)
                if reason:
                    counts[reason] += 1
                by_ticker[row["ticker"]].append(row)
                for key, suffix in (("x_t", "t"), ("x_u", "u")):
                    values = row.pop(key)
                    row.update(
                        {f"{name}_{suffix}": v for name, v in zip(plan["feature_order"], values, strict=True)}
                    )
                predictions.append(dict(**cell, **row, exclusion=reason))
            exclusions.append(
                dict(
                    **cell,
                    pending=sum(pending.values()),
                    non_trigger=sum(starts.values()) - len(rows),
                    **{
                        reason: counts[reason]
                        for reason in (
                            "outside_test_years",
                            "cross_year_maturity",
                            "insufficient_training",
                            "no_prior_alert",
                            "v1_warmup_or_missing_group",
                        )
                    },
                    matched=summary["matched"],
                )
            )
            for ticker in tickers:
                subset = by_ticker[ticker]
                per_ticker.append(
                    dict(
                        **cell,
                        ticker=ticker,
                        starts=starts[ticker],
                        pending=pending[ticker],
                        alerts=len(subset),
                        gains=sum(r["actual"] for r in subset),
                        eligible=sum(r["eligible"] for r in subset),
                        **_scores(subset),
                    )
                )
    for name, records in (
        ("predictions", predictions),
        ("folds", folds),
        ("calibration", calibration),
        ("per_ticker", per_ticker),
        ("exclusions", exclusions),
    ):
        _csv(out / (name + ".csv"), records)
    _json(out / "fits.json", fits)
    _json(out / "metrics.json", metrics)
    return metrics
