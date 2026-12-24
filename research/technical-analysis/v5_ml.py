"""One historical V5 experiment. Keep the V4 compression learner fixed."""

import json
from statistics import fmean

import numpy as np

import engine
import v3_ml as previous
import v4_ml as baseline
import v4_models as models
import v5_sources as sources
from journal import Problem

BASE = baseline.FAMILY_COLUMNS["compression"]
FEATURES = [baseline.FEATURES[i] for i in BASE] + [
    "filing_age",
    "vix_close",
    "vix_change",
]
ALL = list(range(len(FEATURES)))
CANDIDATES = {"earnings": ALL[:7], "volatility": ALL[:6] + [7, 8], "joint": ALL}
EXPECTED = {"standard": (1757, 2663), "guarded": (1750, 2656)}


def protocol():
    return {
        "question": "Do recent results filings or lagged implied volatility add information to V4 compression?",
        "legacy": baseline.protocol()["legacy"],
        "controls": "All 18 V4 controls and all 16 V4 candidates, same exact alerts. Raw V3 is retrospective.",
        "columns": FEATURES,
        "candidates": CANDIDATES,
        "model": engine.PLANS[2][2],
        "sources": sources.URLS,
        "cik_restrictions": sources.ISSUERS,
        "selection": "No tuning. Refit annually on all labels mature before January. Training medians, missing flags, scaling.",
        "expected_matched_and_eligible": {k: list(v) for k, v in EXPECTED.items()},
        "filing_age": "1-120 calendar days since later of filing and public knowledge (New York). Exact ticker as_of, original 8-K Item 2.02 only, header acceptance. No future calendar.",
        "vix": "VIX in points as of previous CSV session and previous minus six sessions before confirmation.",
        "missing": "Never exclude alerts. Missing or unsupported observations stay null before fold transforms.",
        "decision": "Both samples, every control: gain >= 0.002, 95% paired lower > 0. Also one-sided .05/3 lower > 0 vs strongest, support and calibration gates. Stop after one batch.",
        "acceptance": previous.proposal()["acceptance"],
    }


def prepare(source, history, prior, directory):
    # Derive original target and eligibility anew. Earlier forecasts enter scoring only.
    samples = previous.prepare(source, history)
    baseline.context.augment(source, samples)
    sources.augment(source, directory, samples)
    for mode, rows in samples.items():
        cases = {}
        for year in engine.YEARS:
            fold = json.loads((prior / f"{mode}-{year}" / "fold.json").read_bytes())
            for old in fold["rows"]:
                key = previous.event_key(old)
                if key in cases or set(old["predictions"]) != set(baseline.CANDIDATES):
                    raise Problem("integrity")
                cases[key] = old
        for r in rows:
            if not r["eligible"]:
                continue
            old = cases.pop(previous.event_key(r), None)
            if (
                not old
                or any(old["controls"][k] != v for k, v in r["controls"].items())
                or [old["x"][i] for i in BASE] != r["x"][:6]
            ):
                raise Problem("integrity")
            r["controls"] = old["controls"] | old["predictions"]
            if len(r["controls"]) != 34:
                raise Problem("integrity")
        if cases:
            raise Problem("integrity")
    return samples


def fold(rows, mode, year):
    parts = {
        k: v for k, v in baseline.split(rows, year).items() if k in ("refit", "test")
    }
    partitions = {
        k: {
            "n": len(group),
            "min_origin": min(r["origin"] for r in group),
            "max_maturity": max(r["maturity"] for r in group),
        }
        for k, group in parts.items()
    }
    train, test = parts["refit"], parts["test"]
    x, y = (
        np.array([r["x"] for r in train], float),
        np.array([r["actual"] for r in train]),
    )
    if not baseline.enough(y) or not all(r["eligible"] for r in test):
        raise Problem("qa_blocked")
    future = np.array([r["x"] for r in test], float)
    mask = np.array([bool(r["matched"]) for r in test])
    actual = np.array([r["actual"] for r in test])[mask]
    rng = np.random.default_rng(engine.SEED + year)
    matrices = [x, future]
    for i in ALL:
        shuffled = future[mask].copy()
        shuffled[:, i] = rng.permutation(shuffled[:, i])
        matrices.append(shuffled)
    evaluation = np.vstack(matrices)
    records = [
        {k: r[k] for k in (*previous.FIELDS, "x", "controls")} | {"predictions": {}}
        for r in test
    ]
    saved, scores, impacts = {}, {}, {}
    for name, cols in CANDIDATES.items():
        saved[name], p = models.fit(name, cols, x, y, evaluation)
        if not np.all((p >= 0) & (p <= 1)):
            raise Problem("qa_blocked")
        scores[name] = previous.loss(y, p[: len(y)])
        forecasts = p[len(y) : len(y) + len(test)]
        for row, value in zip(records, forecasts, strict=True):
            row["predictions"][name] = float(value)
        cost = previous.loss(actual, forecasts[mask])
        perturbed = p[len(y) + len(test) :].reshape(len(ALL), -1)
        impacts[name] = {
            FEATURES[i]: previous.loss(actual, perturbed[i]) - cost for i in cols
        }
    return {
        "mode": mode,
        "year": year,
        "partitions": partitions,
        "models": saved,
        "rows": records,
        "train_brier": scores,
        "importance": impacts,
    }


def coverage(rows):
    flags = [(r["x"][6] is not None, None not in r["x"][7:]) for r in rows]
    return {
        "earnings": sum(a for a, b in flags),
        "vix": sum(b for a, b in flags),
        "both": sum(a and b for a, b in flags),
    }


def sensitivity(rows, name, control):
    def gain(sample):
        return (
            fmean(
                (r["controls"][control] - r["actual"]) ** 2
                - (r["predictions"][name] - r["actual"]) ** 2
                for r in sample
            )
            if sample
            else None
        )

    return {
        "both": gain([r for r in rows if None not in r["x"][6:]]),
        "incomplete": gain([r for r in rows if None in r["x"][6:]]),
        "omit_year": {
            str(y): gain([r for r in rows if r["origin"][:4] != str(y)])
            for y in engine.YEARS
        },
    }


def adjusted_bound(y, p, ref, blocks):
    _, group = np.unique(blocks, return_inverse=True)
    counts = np.bincount(group)
    loss = np.bincount(group, weights=(ref - y) ** 2 - (p - y) ** 2)
    picks = np.random.default_rng(engine.SEED).integers(
        len(counts), size=(20000, len(counts))
    )
    return float(
        np.quantile(
            loss[picks].sum(axis=1) / counts[picks].sum(axis=1), 0.05 / len(CANDIDATES)
        )
    )


def report(folds):
    rows = [r for f in folds for r in f["rows"]]
    matched = [r for r in rows if r["matched"]]
    if (len(matched), len(rows)) != EXPECTED[folds[0]["mode"]]:
        raise Problem("qa_blocked")
    y = np.array([r["actual"] for r in matched])
    blocks = [r["block"] for r in matched]
    controls = {
        k: np.array([r["controls"][k] for r in matched]) for k in matched[0]["controls"]
    }
    losses = {k: previous.loss(y, v) for k, v in controls.items()}
    best = min(losses, key=losses.get)
    ranked = []
    for name in CANDIDATES:
        p = np.array([r["predictions"][name] for r in matched])
        comparisons = {
            k: previous.compare(y, p, v, blocks) for k, v in controls.items()
        }
        curve = []
        for f in folds:
            cases = [r for r in f["rows"] if r["matched"]]
            curve.append(
                {
                    "year": f["year"],
                    "train_n": f["partitions"]["refit"]["n"],
                    "train_brier": f["train_brier"][name],
                    "matched": len(cases),
                    "brier": fmean(
                        (r["actual"] - r["predictions"][name]) ** 2 for r in cases
                    ),
                    "control_brier": fmean(
                        (r["actual"] - r["controls"][best]) ** 2 for r in cases
                    ),
                }
            )
        importance = {
            key: sum(
                f["importance"][name][key] * c["matched"]
                for f, c in zip(folds, curve, strict=True)
            )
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
                all_brier=fmean(
                    (r["actual"] - r["predictions"][name]) ** 2 for r in rows
                ),
                ece=ece,
                bias=float((p - y).mean()),
                confusion=confusion,
                curve=curve,
                importance=importance,
                sensitivity=sensitivity(matched, name, best),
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
        "coverage": coverage(rows),
        "annual_coverage": {
            str(f["year"]): coverage(f["rows"]) | {"eligible": len(f["rows"])}
            for f in folds
        },
        "matched_coverage": coverage(matched),
        "tickers": len({r["ticker"] for r in matched}),
        "missing_features": {
            k: sum(r["x"][i] is None for r in rows) for i, k in enumerate(FEATURES)
        },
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
            and all(
                c["gain"] >= gates["min_gain"] and c["lo"] > 0
                for c in m["comparisons"].values()
            )
        )

    qualifying = {
        name: all(
            passes(
                reports[mode],
                next(m for m in reports[mode]["rankings"] if m["model"] == name),
            )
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
