"""Evaluate portable trees and postprocessors without importing the estimators."""

import numpy as np
from scipy.special import expit, logit

from v3_audit import _tree


def _lgb(t, x):
    if "leaf_value" in t:
        return t["leaf_value"]
    if t["decision_type"] != "<=":
        raise ValueError("audit_split")
    return np.where(
        x[:, t["split_feature"]] <= t["threshold"], _lgb(t["left_child"], x), _lgb(t["right_child"], x)
    )


def _xgb(t, x):
    if "leaf" in t:
        return np.float32(t["leaf"])
    branches = {c["nodeid"]: c for c in t["children"]}
    return np.where(
        x[:, int(t["split"][1:])] < np.float32(t["split_condition"]),
        _xgb(branches[t["yes"]], x),
        _xgb(branches[t["no"]], x),
    )


def _cat(t, x):
    ix = np.zeros(len(x), int)
    for i, s in enumerate(t["splits"] or []):
        if s["split_type"] != "FloatFeature":
            raise ValueError("audit_split")
        ix += (x[:, s["float_feature_index"]] > np.float32(s["border"])) << i
    return np.array(t["leaf_values"])[ix]


def predict(m, rows):
    raw = rows[:, m["columns"]]
    missing = np.isnan(raw)
    x = (np.column_stack((np.where(missing, m["medians"], raw), missing)) - m["means"]) / m["scales"]
    trees = m["trees"]
    if m["kind"] == "lightgbm":
        return expit(sum(_lgb(t, x) for t in trees))
    x = x.astype(np.float32)
    if m["kind"] == "xgboost":
        return expit(sum(_xgb(t, x) for t in trees)).astype(float)
    if m["kind"] == "catboost":
        scale, bias = m["scale_and_bias"]
        return expit(bias[0] + scale * sum(_cat(t, x) for t in trees))
    return expit(m["intercept"] + m["rate"] * sum(_tree(t, x, 2, False) for t in trees))


def combine(predictions, meta):
    stack = np.array([predictions[k] for k in meta["members"]])
    vote = stack.mean(axis=0)
    slope, intercept = meta["sigmoid"]
    return {
        "vote": vote,
        "adaptive": np.array(meta["weights"]) @ stack,
        "bayes": np.array(meta["posterior"])[np.searchsorted(meta["edges"], vote, side="right")],
        "sigmoid": expit(intercept + slope * logit(np.clip(vote, 1e-6, 1 - 1e-6))),
    }
