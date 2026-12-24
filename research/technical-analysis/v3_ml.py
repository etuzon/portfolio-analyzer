"""Bounded F-014 experiment. No external calls or application state."""

import csv
import io
import itertools
from statistics import fmean

import numpy as np
from scipy.special import logit
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

import engine
from journal import Problem

MODES = ("standard", "guarded")
FIELDS = (
    "ticker",
    "origin",
    "confirmation",
    "entry",
    "exit",
    "maturity",
    "block",
    "actual",
    "matched",
)
FEATURES = (
    *engine.FEATURES,
    "volume_body",
    "distance_range",
    "momentum",
    "participation",
)
GRID = {"logistic": [10.0, 100.0], "random_forest": [2, 4], "gradient_boosting": [1, 2]}
WIDTHS = (8, 12)
CANDIDATES = (*GRID, "ensemble")
SEED = engine.SEED


def proposal():
    plan = engine.protocol(5)
    return {
        "question": "Do interactions, regularization, sigmoid calibration or a fixed soft vote improve Brier?",
        "protocol": {
            k: plan[k]
            for k in (
                "grid",
                "label",
                "sensitivity",
                "controls",
                "thresholds",
                "uncertainty",
            )
        },
        "scope": "Upper five-session post_up only, standard primary, guarded sensitivity. No resampling of events for selection.",
        "features": dict(
            engine.FEATURES,
            volume_body="relative_volume * body",
            distance_range="distance * range",
            momentum="(rsi - 50) * spread",
            participation="relative_volume * breadth",
        ),
        "preprocessing": "Training medians (empty=0), append missing flags, training population scaling.",
        "widths": list(WIDTHS),
        "alpha_or_depth": GRID,
        "seed": SEED,
        "family_defaults": {engine.protocol(i)["model"]: engine.protocol(i)["parameters"] for i in (1, 2, 3)},
        "years": list(engine.YEARS),
        "modes": list(MODES),
        "selection": "For year Y, train through Y-2. Minimize first half Y-1 all-alert Brier per family, first tie. Refit through June Y-1. Purge at every boundary.",
        "calibration": "Fit logistic alpha 10 on logit(p bounded to [1e-6,1-1e-6]) on second half Y-1. Ensemble averages calibrated forecasts.",
        "controls": "V1, ticker, pooled January frequency, 0.5, all V2 confirmation and origin estimates. Compare every candidate on exact V2 matches. Also disclose all eligible.",
        "decision": "One fixed tournament. No reranking for validation. Stop after audit. Require genuinely untouched evidence for Brier <=0.15.",
        "acceptance": {
            "target": 0.15,
            "untouched_n": 0,
            "brier": None,
            "accepted": False,
            "promotion": False,
        },
    }


def features(values):
    d, v, r, s, b, _, a, p = values

    def product(x, y):
        return None if x is None or y is None else x * y

    return [
        *values,
        product(v, b),
        product(d, a),
        product(None if r is None else r - 50, s),
        product(v, p),
    ]


def event_key(r):
    return tuple(str(r[k]) for k in FIELDS)


def prepare(source, history):
    # Reconcile all 16 V1 cells before taking the single preregistered question.
    samples = {}
    for cell, rows, *_ in engine._reconcile(source, 5):
        if cell["side"] != "above" or cell["sessions"] != 5:
            continue
        samples[cell["run"]] = rows
        for row in rows:
            row["x"] = features(row["x_u"])
            row["matched"] = int(row["eligible"] and row["v1"] is not None and row["base"] is not None)
            row["controls"] = {"v1": row["v1"], "base": row["base"], "coin": 0.5}
    targets = {(mode, event_key(r)): r for mode, rows in samples.items() for r in rows if r["eligible"]}
    for n, data in history.items():
        pending = targets.copy()
        for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))):
            if (row["side"], row["sessions"], row["eligible"]) != ("above", "5", "1"):
                continue
            case = pending.pop((row["run"], event_key(row)), None)
            if case is None:
                raise Problem("integrity")
            for prefix, field in (("cycle", "v2"), ("origin", "origin_model")):
                p = float(row[field])
                if not 0 <= p <= 1:
                    raise Problem("integrity")
                case["controls"][f"{prefix}_{n}"] = p
        if pending:
            raise Problem("integrity")
    return samples


def split(rows, year):
    jan, jul, end = f"{year - 1}-01-01", f"{year - 1}-07-01", f"{year}-01-01"
    return {
        "fit": [r for r in rows if r["maturity"] < jan],
        "tune": [r for r in rows if jan <= r["origin"] and r["maturity"] < jul],
        "refit": [r for r in rows if r["maturity"] < jul],
        "calibration": [r for r in rows if jul <= r["origin"] and r["maturity"] < end],
        "test": [r for r in rows if r["eligible"] and r["fold"] == year],
    }


def loss(y, p):
    return float(np.mean(np.square(np.asarray(p) - y)))


def logistic(alpha):
    return LogisticRegression(**dict(engine.LOGISTIC, alpha=alpha))


def estimator(name, param):
    if name == "logistic":
        return logistic(param)
    if name == "random_forest":
        return RandomForestClassifier(**dict(engine.PLANS[1][2], max_depth=param))
    return GradientBoostingClassifier(**dict(engine.PLANS[2][2], max_depth=param))


def transform(x, medians):
    missing = np.isnan(x)
    return np.column_stack((np.where(missing, medians, x), missing))


def preprocess(train):
    medians = np.array([np.nanmedian(c) if np.isfinite(c).any() else 0.0 for c in train.T])
    scaler = StandardScaler().fit(transform(train, medians))
    return medians, scaler


def tree_state(tree, forest):
    t = tree.tree_
    return {
        "left": t.children_left.tolist(),
        "right": t.children_right.tolist(),
        "feature": t.feature.tolist(),
        "threshold": t.threshold.tolist(),
        "value": t.value[:, 0, int(forest)].tolist(),
    }


def serialize(name, fit, cal, medians, scaler, y):
    # Plain numerical data only. v3_audit replays these without deserializing Python objects.
    out = {
        "medians": medians.tolist(),
        "means": scaler.mean_.tolist(),
        "scales": scaler.scale_.tolist(),
        "calibration": {"slope": float(cal.coef_[0, 0]), "intercept": float(cal.intercept_[0])},
    }
    if name == "logistic":
        out.update(coefficients=fit.coef_[0].tolist(), intercept=float(fit.intercept_[0]))
    elif name == "random_forest":
        out.update(trees=[tree_state(t, True) for t in fit.estimators_])
    else:
        out.update(
            trees=[tree_state(t, False) for t in fit.estimators_[:, 0]],
            intercept=float(logit(y.mean())),
            rate=fit.learning_rate,
        )
    return out


def train_family(name, arrays, evaluation):
    x, y = arrays["fit"]
    valid, truth = arrays["tune"]
    trials = []
    for width in WIDTHS:
        med, scaler = preprocess(x[:, :width])
        train = scaler.transform(transform(x[:, :width], med))
        tune = scaler.transform(transform(valid[:, :width], med))
        for param in GRID[name]:
            fitted = estimator(name, param).fit(train, y)
            trials.append(
                {
                    "width": width,
                    "param": param,
                    "brier": loss(truth, fitted.predict_proba(tune)[:, 1]),
                }
            )
    best = min(trials, key=lambda t: t["brier"])
    width = best["width"]
    x, y = arrays["refit"]
    med, scaler = preprocess(x[:, :width])
    fitted = estimator(name, best["param"]).fit(scaler.transform(transform(x[:, :width], med)), y)

    def scores(matrix):
        raw = fitted.predict_proba(scaler.transform(transform(matrix[:, :width], med)))[:, 1]
        return logit(np.clip(raw, 1e-6, 1 - 1e-6))[:, None]

    xc, yc = arrays["calibration"]
    cal = logistic(10.0).fit(scores(xc), yc)
    state = serialize(name, fitted, cal, med, scaler, y)
    state.update(width=width, param=best["param"], trials=trials)
    return state, cal.predict_proba(scores(evaluation))[:, 1]


def fold(rows, mode, year):
    parts = split(rows, year)
    partitions = {
        key: {
            "n": len(group),
            "min_origin": min(r["origin"] for r in group),
            "max_maturity": max(r["maturity"] for r in group),
        }
        for key, group in parts.items()
    }
    arrays = {
        k: (
            np.array([r["x"] for r in group], float),
            np.array([r["actual"] for r in group]),
        )
        for k, group in parts.items()
    }
    for k in ("fit", "refit", "calibration"):
        y = arrays[k][1]
        if len(y) < 100 or min(sum(y), len(y) - sum(y)) < 20:
            raise Problem("qa_blocked")
    test, actual = arrays["test"]
    train, y = arrays["refit"]
    mask = np.array([bool(r["matched"]) for r in parts["test"]])
    matched = test[mask]
    rng = np.random.default_rng(SEED + year)
    matrices = [train, test]
    for i in range(len(FEATURES)):
        shuffled = matched.copy()
        shuffled[:, i] = rng.permutation(matched[:, i])
        matrices.append(shuffled)
    # Neither test labels nor control predictions enter fitting, selection or calibration.
    evaluation = np.vstack(matrices)
    models, values = {}, {}
    training = {k: v for k, v in arrays.items() if k != "test"}
    for name in GRID:
        models[name], values[name] = train_family(name, training, evaluation)
    values["ensemble"] = np.mean(list(values.values()), axis=0)
    scores, importance, preds = {}, {}, {}
    for name, forecast in values.items():
        scores[name] = loss(y, forecast[: len(train)])
        preds[name] = forecast[len(train) : len(train) + len(test)]
        baseline = loss(actual[mask], preds[name][mask])
        shuffled = forecast[len(train) + len(test) :].reshape(len(FEATURES), -1)
        importance[name] = {
            key: loss(actual[mask], p) - baseline for key, p in zip(FEATURES, shuffled, strict=True)
        }
    pooled = fmean(r["actual"] for r in rows if r["maturity"] < f"{year}-01-01")
    records = [
        dict(
            {k: r[k] for k in FIELDS},
            x=r["x"],
            controls=dict(r["controls"], pooled=pooled),
            predictions={k: float(p[i]) for k, p in preds.items()},
        )
        for i, r in enumerate(parts["test"])
    ]
    return {
        "mode": mode,
        "year": year,
        "partitions": partitions,
        "models": models,
        "rows": records,
        "train_brier": scores,
        "importance": importance,
    }


def compare(y, p, control, blocks):
    gain, lo, hi = engine.paired(y, p, control, blocks)
    halves = [q[:4] + ("H1" if q[-1] in "12" else "H2") for q in blocks]
    _, half_lo, half_hi = engine.paired(y, p, control, halves)
    return {"gain": gain, "lo": lo, "hi": hi, "half_lo": half_lo, "half_hi": half_hi}


def report(folds):
    rows = list(itertools.chain.from_iterable(f["rows"] for f in folds))
    matched = [r for r in rows if r["matched"]]
    y = np.array([r["actual"] for r in matched])
    blocks = [r["block"] for r in matched]
    controls = {k: [r["controls"][k] for r in matched] for k in matched[0]["controls"]}
    losses = {k: loss(y, v) for k, v in controls.items()}
    best = min(losses, key=losses.get)
    ranked = []
    forecasts = {name: np.array([r["predictions"][name] for r in matched]) for name in CANDIDATES}
    for name, p in forecasts.items():
        comparisons = {k: compare(y, p, v, blocks) for k, v in controls.items()}
        peers = {k: compare(y, p, v, blocks) for k, v in forecasts.items() if k != name}
        curve = []
        for f in folds:
            cases = [r for r in f["rows"] if r["matched"]]
            curve.append(
                {
                    "year": f["year"],
                    "train_n": f["partitions"]["refit"]["n"],
                    "train_brier": f["train_brier"][name],
                    "matched": len(cases),
                    "brier": fmean((r["actual"] - r["predictions"][name]) ** 2 for r in cases),
                    "control_brier": fmean((r["actual"] - r["controls"][best]) ** 2 for r in cases),
                }
            )
        importance = {
            key: sum(
                f["importance"][name][key] * point["matched"] for f, point in zip(folds, curve, strict=True)
            )
            / len(y)
            for key in FEATURES
        }
        bins = np.minimum((p * 5).astype(int), 4)
        ece = float(np.abs(np.bincount(bins, weights=p - y)).sum() / len(y))
        confusion = {
            label: int(((y == actual) & ((p >= 0.5) == positive)).sum())
            for label, actual, positive in [
                ("tp", 1, True),
                ("fp", 0, True),
                ("fn", 1, False),
                ("tn", 0, False),
            ]
        }
        ranked.append(
            dict(
                model=name,
                brier=loss(y, p),
                all_brier=fmean((r["actual"] - r["predictions"][name]) ** 2 for r in rows),
                ece=ece,
                bias=float((p - y).mean()),
                confusion=confusion,
                curve=curve,
                importance=importance,
                comparisons=comparisons,
                peers=peers,
                **comparisons[best],
            )
        )
    return {
        "matched": len(y),
        "eligible": len(rows),
        "gains": int(y.sum()),
        "controls": losses,
        "best_control": best,
        "tickers": len({r["ticker"] for r in matched}),
        "blocks": len(set(blocks)),
        "years": len(folds),
        "rankings": sorted(ranked, key=lambda r: r["brier"]),
    }


def decide(reports):
    gates = engine.THRESHOLDS

    def passes(r, m):
        return (
            r["matched"] >= gates["min_matched"]
            and r["tickers"] >= gates["min_tickers"]
            and r["blocks"] >= gates["min_blocks"]
            and r["years"] >= gates["min_years"]
            and m["ece"] <= gates["max_ece"]
            and abs(m["bias"]) <= gates["max_abs_bias"]
            and all(c["gain"] >= gates["min_gain"] and c["lo"] > 0 for c in m["comparisons"].values())
        )

    qualifying = {
        name: all(passes(r, next(m for m in r["rankings"] if m["model"] == name)) for r in reports.values())
        for name in CANDIDATES
    }
    return {
        "action": "stop",
        "reason": "no_untouched",
        "historical_gates": qualifying,
        "acceptance": proposal()["acceptance"],
        "results": reports,
    }
