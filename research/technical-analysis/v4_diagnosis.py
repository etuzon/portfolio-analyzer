"""Separate V3's base estimators from the effect of their fitted sigmoid maps."""

import json
from statistics import fmean

import numpy as np
from scipy.special import expit, logit

from journal import Problem
from v3_audit import _tree
from v3_ml import CANDIDATES, MODES, event_key, transform


def raw_predictions(fold):
    x = np.array([r["x"] for r in fold["rows"]], float)
    predictions = {}
    for name, m in fold["models"].items():
        z = (transform(x[:, : m["width"]], m["medians"]) - m["means"]) / m["scales"]
        if name == "logistic":
            raw = expit(z @ m["coefficients"] + m["intercept"])
        else:
            forest = name == "random_forest"
            total = sum(_tree(t, z.astype(np.float32), m["param"], forest) for t in m["trees"])
            raw = total / len(m["trees"]) if forest else expit(m["intercept"] + m["rate"] * total)
        cal = m["calibration"]
        replay = expit(cal["slope"] * logit(np.clip(raw, 1e-6, 1 - 1e-6)) + cal["intercept"])
        if not np.allclose(replay, [r["predictions"][name] for r in fold["rows"]], rtol=0, atol=1e-8):
            raise Problem("integrity")
        predictions[name] = raw
    predictions["ensemble"] = np.mean(list(predictions.values()), axis=0)
    return predictions


def read_history(path):
    controls, diagnosis = {}, {}
    for mode in MODES:
        by_model = {name: [] for name in CANDIDATES}
        for year in range(2021, 2027):
            fold = json.loads((path / f"{mode}-{year}" / "fold.json").read_bytes())
            if fold["mode"] != mode or fold["year"] != year:
                raise Problem("integrity")
            raw = raw_predictions(fold)
            for i, r in enumerate(fold["rows"]):
                key = (mode, event_key(r))
                if key in controls or set(r["predictions"]) != set(CANDIDATES):
                    raise Problem("integrity")
                controls[key] = {}
                for name, p in r["predictions"].items():
                    if not 0 <= p <= 1:
                        raise Problem("integrity")
                    controls[key]["v3_" + name] = p
                    controls[key]["raw_" + name] = float(raw[name][i])
                    if r["matched"]:
                        by_model[name].append((year, r["actual"], float(raw[name][i]), p))
        diagnosis[mode] = []
        for name, values in by_model.items():

            def summary(rows):
                return {
                    "matched": len(rows),
                    "observed": fmean(r[1] for r in rows),
                    "raw_mean": fmean(r[2] for r in rows),
                    "calibrated_mean": fmean(r[3] for r in rows),
                    "raw_brier": fmean((r[1] - r[2]) ** 2 for r in rows),
                    "calibrated_brier": fmean((r[1] - r[3]) ** 2 for r in rows),
                }

            diagnosis[mode].append(
                dict(
                    model=name,
                    **summary(values),
                    annual=[
                        dict(year=y, **summary([r for r in values if r[0] == y])) for y in range(2021, 2027)
                    ],
                )
            )
    return controls, diagnosis
