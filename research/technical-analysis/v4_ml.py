"""F-014 V4. One predeclared batch, no feedback from outer scores."""

from statistics import fmean

import numpy as np
from scipy.special import logit, softmax

import engine
import v3_ml as previous
import v4_features as context
import v4_models as models
from journal import Problem
from v4_replay import combine

FEATURES = context.FEATURES
ALL = list(range(len(FEATURES)))
CANDIDATES = (*context.GROUPS, *models.MEMBERS, "experts", "vote", "adaptive", "bayes", "sigmoid")
FAMILY_COLUMNS = {k: [0, 1, 2, 3] + [FEATURES.index(f) for f in names] for k, names in context.GROUPS.items()}


def protocol():
    return {
        "question": "Do individual contextual feature families add information beyond V2 cycle 3?",
        "legacy": {
            k: v
            for k, v in engine.protocol(3).items()
            if k in ("grid", "label", "sensitivity", "thresholds", "folds", "uncertainty")
        },
        "timing": "At confirmation close. V2 origin controls are archived comparators only. No V4 waiting-effect test.",
        "scope": "Five-session upper gain only. Every eligible event scored. Exact V2 matches for ranking.",
        "controls": "V1, ticker, 50%, January pooled, all V2 confirmations and origins, all issued and reconstructed raw V3. Raw controls are retrospective.",
        "features": context.DEFINITIONS,
        "columns": list(FEATURES),
        "groups": context.GROUPS,
        "candidates": list(CANDIDATES),
        "baseline": engine.PLANS[2][2],
        "comparison": "Each single family adds only its columns to the four original V2 features. All remaining models use all features.",
        "selection": "Prior to year Y: tune depth on Y-2 with earlier mature labels. Predict Y-1 with earlier labels to learn postprocessing. Refit through Y-1. Purge all cross-boundary labels from validation.",
        "depth_grid": list(models.DEPTHS),
        "trees": models.COUNT,
        "rate": models.RATE,
        "experts": "Separate V2 boosting per market regime: daily SD >= .015, else trend above .02, below -.02 or range. Pooled fallback for missing, n<100 or class n<20.",
        "members": list(models.MEMBERS),
        "vote": "Equal mean. Adaptive uses softmax(-100 * prior year Brier).",
        "bayes": "Beta-binomial posterior mean on prior-year vote bins [.45,.50,.55], 200 prior observations at pre-calibration pooled rate.",
        "sigmoid": "Logistic alpha 10 fitted on logit of prior-year vote.",
        "decision": "Both samples must clear historical gates including 0.002 vs every control, positive 95% paired lower and one-sided 0.05/16 lower vs strongest. Single batch. No validation or promotion.",
        "acceptance": previous.proposal()["acceptance"],
    }


def prepare(source, history, v3_controls):
    samples = previous.prepare(source, history)
    pending = v3_controls.copy()
    for mode, rows in samples.items():
        for row in rows:
            if row["eligible"]:
                controls = pending.pop((mode, previous.event_key(row)), None)
                if controls is None:
                    raise Problem("integrity")
                row["controls"].update(controls)
    if pending:
        raise Problem("integrity")
    context.augment(source, samples)
    return samples


def split(rows, year):
    def window(y):
        return [r for r in rows if r["fold"] == y and r["maturity"] < f"{y + 1}-01-01"]

    def earlier(y):
        return [r for r in rows if r["maturity"] < f"{y}-01-01"]

    return {
        "fit": earlier(year - 2),
        "tune": window(year - 2),
        "prior": earlier(year - 1),
        "calibration": window(year - 1),
        "refit": earlier(year),
        "test": window(year),
    }


def enough(y):
    return len(y) >= 100 and min(sum(y), len(y) - sum(y)) >= 20


def select(arrays):
    x, y = arrays["fit"]
    valid, actual = arrays["tune"]
    trials = {}
    for name in models.BOOSTERS:
        choices = []
        for depth in models.DEPTHS:
            _, p = models.fit(name, ALL, x, y, valid, depth, save=False)
            choices.append({"depth": depth, "brier": previous.loss(actual, p)})
        trials[name] = choices
    return trials, {name: min(grid, key=lambda r: r["brier"])["depth"] for name, grid in trials.items()}


def meta_fit(arrays, depths):
    """One-year chronological predictions used only for combination and calibration."""
    train, y = arrays["prior"]
    valid, actual = arrays["calibration"]
    prior = {}
    for name in models.MEMBERS:
        _, p = models.fit(name, ALL, train, y, valid, depths.get(name, 2), save=False)
        prior[name] = p
    losses = [previous.loss(actual, p) for p in prior.values()]
    vote = np.mean(list(prior.values()), axis=0)
    ix = np.searchsorted(models.EDGES, vote, side="right")
    posterior = [
        float((models.PRIOR * y.mean() + actual[ix == i].sum()) / (models.PRIOR + sum(ix == i)))
        for i in range(len(models.EDGES) + 1)
    ]
    sigmoid = previous.logistic(10.0).fit(logit(np.clip(vote, 1e-6, 1 - 1e-6))[:, None], actual)
    return {
        "members": list(models.MEMBERS),
        "prior_predictions": {k: p.tolist() for k, p in prior.items()},
        "prior_brier": losses,
        "weights": softmax(-models.TEMPERATURE * np.array(losses)).tolist(),
        "edges": list(models.EDGES),
        "posterior": posterior,
        "sigmoid": [float(sigmoid.coef_[0, 0]), float(sigmoid.intercept_[0])],
    }


def train(arrays, evaluation):
    trials, depths = select(arrays)
    meta = meta_fit(arrays, depths)
    x, y = arrays["refit"]
    stored, values = {}, {}
    for name in (*context.GROUPS, *models.MEMBERS):
        stored[name], values[name] = models.fit(
            name, FAMILY_COLUMNS.get(name, ALL), x, y, evaluation, depths.get(name, 2)
        )
    groups = models.regime_id(x)
    routing = models.regime_id(evaluation)
    experts = {}
    values["experts"] = values["combined"].copy()
    for group in range(4):
        mask = groups == group
        if enough(y[mask]):
            expert, p = models.fit("expert", ALL, x[mask], y[mask], evaluation)
            experts[str(group)] = expert
            values["experts"][routing == group] = p[routing == group]
    values.update(combine(values, meta))
    return {"models": stored, "experts": experts, "meta": meta, "trials": trials}, values


def fold(rows, mode, year):
    parts = split(rows, year)
    partitions = {
        k: {
            "n": len(rs),
            "min_origin": min(r["origin"] for r in rs),
            "max_maturity": max(r["maturity"] for r in rs),
        }
        for k, rs in parts.items()
    }
    arrays = {
        k: (np.asarray([r["x"] for r in rs], float), np.asarray([r["actual"] for r in rs]))
        for k, rs in parts.items()
    }
    test, actual = arrays.pop("test")
    if not all(enough(y) for _, y in arrays.values()):
        raise Problem("qa_blocked")
    x, y = arrays["refit"]
    mask = np.array([bool(r["matched"]) for r in parts["test"]])
    matched = test[mask]
    rng = np.random.default_rng(engine.SEED + year)
    matrices = [x, test]
    for i in ALL:
        shuffled = matched.copy()
        shuffled[:, i] = rng.permutation(matched[:, i])
        matrices.append(shuffled)
    saved, values = train(arrays, np.vstack(matrices))
    importance, scores, preds = {}, {}, {}
    for name, forecast in values.items():
        if not np.all((forecast >= 0) & (forecast <= 1)):
            raise Problem("qa_blocked")
        scores[name] = previous.loss(y, forecast[: len(x)])
        p = forecast[len(x) : len(x) + len(test)]
        preds[name] = p
        baseline = previous.loss(actual[mask], p[mask])
        permuted = forecast[len(x) + len(test) :].reshape(len(FEATURES), -1)
        importance[name] = {
            FEATURES[i]: previous.loss(actual[mask], permuted[i]) - baseline
            for i in FAMILY_COLUMNS.get(name, ALL)
        }
    records = [
        dict(
            {k: r[k] for k in previous.FIELDS},
            x=r["x"],
            controls=dict(r["controls"], pooled=float(y.mean())),
            predictions={k: float(p[i]) for k, p in preds.items()},
        )
        for i, r in enumerate(parts["test"])
    ]
    return dict(
        saved,
        mode=mode,
        year=year,
        partitions=partitions,
        rows=records,
        train_brier=scores,
        importance=importance,
    )


def adjusted_bound(y, p, ref, blocks):
    _, group = np.unique(blocks, return_inverse=True)
    counts = np.bincount(group)
    loss = np.bincount(group, weights=(ref - y) ** 2 - (p - y) ** 2)
    picks = np.random.default_rng(engine.SEED).integers(len(counts), size=(20000, len(counts)))
    return float(np.quantile(loss[picks].sum(axis=1) / counts[picks].sum(axis=1), 0.05 / len(CANDIDATES)))


def report(folds, diagnosis):
    rows = [r for f in folds for r in f["rows"]]
    matched = [r for r in rows if r["matched"]]
    y = np.array([r["actual"] for r in matched])
    blocks = [r["block"] for r in matched]
    controls = {k: np.array([r["controls"][k] for r in matched]) for k in matched[0]["controls"]}
    losses = {k: previous.loss(y, v) for k, v in controls.items()}
    best = min(losses, key=losses.get)
    ranked = []
    for name in CANDIDATES:
        p = np.array([r["predictions"][name] for r in matched])
        comparisons = {k: previous.compare(y, p, v, blocks) for k, v in controls.items()}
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
            key: sum(f["importance"][name][key] * c["matched"] for f, c in zip(folds, curve, strict=True))
            / len(y)
            for key in folds[0]["importance"][name]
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
                brier=previous.loss(y, p),
                all_brier=fmean((r["actual"] - r["predictions"][name]) ** 2 for r in rows),
                ece=ece,
                bias=float((p - y).mean()),
                confusion=confusion,
                curve=curve,
                importance=importance,
                adjusted_lo=adjusted_bound(y, p, controls[best], blocks),
                comparisons=comparisons,
                **comparisons[best],
            )
        )
    return {
        "matched": len(y),
        "eligible": len(rows),
        "gains": int(y.sum()),
        "controls": losses,
        "all_controls": {
            k: fmean((r["actual"] - r["controls"][k]) ** 2 for r in rows)
            for k in controls
            if all(r["controls"][k] is not None for r in rows)
        },
        "best_control": best,
        "diagnosis": diagnosis,
        "tickers": len({r["ticker"] for r in matched}),
        "expert_fallback": sum(
            str(int(g)) not in f["experts"]
            for f in folds
            for g in models.regime_id(np.array([r["x"] for r in f["rows"]], float))
        ),
        "missing_features": {k: sum(r["x"][i] is None for r in rows) for i, k in enumerate(FEATURES)},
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
            and m["adjusted_lo"] > 0
            and all(c["gain"] >= gates["min_gain"] and c["lo"] > 0 for c in m["comparisons"].values())
        )

    qualifying = {
        name: all(
            passes(reports[mode], next(m for m in reports[mode]["rankings"] if m["model"] == name))
            for mode in previous.MODES
        )
        for name in CANDIDATES
    }
    return {
        "action": "stop",
        "reason": "no_untouched",
        "historical_gates": qualifying,
        "acceptance": protocol()["acceptance"],
        "results": reports,
    }
