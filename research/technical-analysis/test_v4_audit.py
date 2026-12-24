"""Synthetic checks for the read-only V4 auditor, without learner libraries or archives."""

from types import SimpleNamespace

import numpy as np
import pytest

import audit
import v4_audit as check


def test_meta_uses_calibration_labels_and_distinct_prior_rate():
    # All four forecasts are exactly on the .50 edge. The earlier sample is all gains.
    parts = {
        "prior": [SimpleNamespace(actual=1)],
        "calibration": [SimpleNamespace(actual=i % 2) for i in range(100)],
    }
    meta = {
        "members": list(check.MEMBERS),
        "edges": [0.45, 0.5, 0.55],
        "prior_predictions": {name: [0.5] * 100 for name in check.MEMBERS},
        "prior_brier": [0.25] * 4,
        "weights": [0.25] * 4,
        "posterior": [1, 1, 250 / 300, 1],
        "sigmoid": [0, 0],
    }
    check._meta(meta, parts)
    for change, error in (
        ({"weights": [0.4, 0.2, 0.2, 0.2]}, "meta_weights"),
        ({"prior_brier": [0.2] * 4}, "meta_prior_brier"),
        ({"posterior": [1, 250 / 300, 1, 1]}, "posterior"),
        ({"sigmoid": [1, 0]}, "sigmoid_gradient"),
    ):
        with pytest.raises(ValueError, match=f"^audit_{error}$"):
            check._meta(meta | change, parts)


def test_v3_controls_bound_to_full_event_and_exogenous_features():
    event = audit.Alert(
        "X",
        "2021-01-04",
        "2021-01-05",
        "2021-01-06",
        "2021-01-12",
        "2021-01-19",
        1,
        0.4,
        0.5,
        (),
        (),
        100,
        "0-1",
        10,
        12,
    )
    mode = "standard"
    key = (mode, event.ticker, event.origin)
    previous = {
        prefix + model: 0.5 for prefix in ("raw_", "v3_") for model in check.v3.MODELS
    }
    identity = (
        "X",
        event.origin,
        event.confirmation,
        event.entry,
        event.exit,
        event.maturity,
        "2021Q1",
        "1",
        "1",
    )
    row = dict(
        zip(
            ("ticker", "origin", "confirmation", "entry", "exit", "maturity", "block"),
            identity[:7],
            strict=True,
        )
    )
    row.update(
        actual=1,
        matched=1,
        x=[0.0] * 19,
        controls=previous | {"v1": 0.4, "base": 0.5, "coin": 0.5, "pooled": 1.0},
        predictions=dict.fromkeys(check.MODELS, 0.5),
    )

    def inspect(case):
        check._inputs(
            {"mode": mode, "rows": [case]},
            {"test": [event], "refit": [event]},
            {key: {}},
            {(mode, identity): previous},
            {key: [0.0] * 19},
        )

    inspect(row)
    for change, error in (
        ({"entry": "2021-01-07"}, "identity_entry"),
        ({"controls": row["controls"] | {"raw_ensemble": 0.6}}, "control_raw_ensemble"),
        ({"x": [0.0] * 18 + [0.001]}, "feature_failure_count"),
    ):
        with pytest.raises(ValueError, match=f"^audit_{error}$"):
            inspect(row | change)


def test_trial_tie_and_model_depth():
    grid = [{"depth": 1, "brier": 0.25}, {"depth": 2, "brier": 0.25}]
    trials = dict.fromkeys(check.BOOSTERS, grid)
    assert check._depths(trials) == dict.fromkeys(check.BOOSTERS, 1)
    with pytest.raises(ValueError, match="^audit_trial_grid$"):
        check._depths(trials | {"xgboost": grid[::-1]})
    state = {"kind": "xgboost", "columns": list(range(19)), "depth": 2}
    with pytest.raises(ValueError, match="^audit_trial_selection$"):
        check._model("xgboost", state, 1, None, None, None)


def test_regime_boundaries_and_missing_fallback():
    x = np.zeros((7, 6))
    x[:, 4] = [-0.021, -0.02, 0.02, 0.021, 0.04, np.nan, 0]
    x[4:6, 5] = 0.015
    x[6, 5] = np.nan
    assert check._regimes(x).tolist() == [0, 1, 1, 2, 3, -1, -1]


def test_adjusted_bound_preserves_quarter_groups():
    # Equal and opposite losses within every quarter must cancel in every draw.
    cases = [
        (SimpleNamespace(block=f"2021Q{q}", actual=y), {"vote": 1, "coin": 0})
        for q in range(1, 5)
        for y in (0, 1)
    ]
    assert check._adjusted(cases, "vote", "coin") == 0
    assert check._adjusted(cases[::2], "vote", "coin") == -1
