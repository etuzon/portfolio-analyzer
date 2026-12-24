"""Negative controls for the V3 auditor, independent of any saved study."""

from dataclasses import replace

import numpy as np
import pytest

import audit
import v3_audit as check


def _event():
    inputs = (1, 2, 60, 0.005, -0.5, 0.25, 1.5, 0.6)
    return audit.Alert(
        "X",
        "2021-01-04",
        "2021-01-05",
        "2021-01-06",
        "2021-01-12",
        "2021-01-19",
        1,
        0.4,
        0.5,
        inputs,
        inputs,
        100,
        "0-1",
        10,
        12,
    )


def test_interactions_and_nulls():
    event = _event()
    assert check._features(event)[8:] == (-1, 1.5, 0.05, 1.2)
    event.x_confirmation = (1, None, 55, None, -0.5, 0.25, 1.5, 0.6)
    assert check._features(event)[8:] == (None, 1.5, None, None)


def test_archived_controls_require_full_keys_and_coverage():
    header = "run,side,sessions,eligible,ticker,origin,confirmation,entry,exit,maturity,block,actual,matched,fold,v1,base,v2,origin_model\n"
    case = "standard,above,5,1,X,2021-01-04,2021-01-05,2021-01-06,2021-01-12,2021-01-19,2021Q1,1,1,2021,0.4,0.5,0.6,0.3\n"
    history = dict.fromkeys((1, 2, 3), (header + case).encode())
    events = {"standard": [_event()]}
    result = check._archived_controls(history, events)
    assert result["standard", "X", "2021-01-04"]["origin_2"] == 0.3
    for bad, code in (
        ("", "archive_missing"),
        (case + case, "archive_grid"),
        (case.replace("01-06", "01-07"), "identity_entry"),
    ):
        with pytest.raises(ValueError, match="^audit_" + code + "$"):
            check._archived_controls(history | {2: (header + bad).encode()}, events)


def test_maturity_and_origin_purge_across_every_boundary():
    def cohort(start, end, n):
        return [replace(_event(), origin=start, maturity=end, actual=i % 2) for i in range(n)]

    fit = cohort("2019-01-01", "2019-01-15", 100)
    tune = cohort("2020-02-01", "2020-02-15", 50)
    cal = cohort("2020-07-01", "2020-07-15", 100)
    test = [_event()]
    jan = cohort("2019-12-23", "2020-01-02", 2)
    july = cohort("2020-06-24", "2020-07-02", 2)
    dec = cohort("2020-12-28", "2021-01-11", 2)
    refit = fit + jan + tune
    recorded = {
        name: {"n": len(group), "min_origin": group[0].origin, "max_maturity": group[-1].maturity}
        for name, group in (
            ("fit", fit),
            ("tune", tune),
            ("refit", refit),
            ("calibration", cal),
            ("test", test),
        )
    }
    events = refit + july + cal + dec + test
    parts, pooled = check._split(events, 2021, recorded)
    assert pooled == 0.5 and parts["calibration"] == cal and parts["refit"] == refit
    recorded["tune"]["n"] += 2
    with pytest.raises(ValueError, match="^audit_partition_n$"):
        check._split(events, 2021, recorded)


def test_tree_uses_inclusive_left_branch_and_validates_topology():
    tree = {
        "left": [1, -1, -1],
        "right": [2, -1, -1],
        "feature": [0, -2, -2],
        "threshold": [0.5, -2, -2],
        "value": [0.5, 0.2, 0.8],
    }
    x = np.array([[0.5], [0.55]], dtype=np.float32)
    assert check._tree(tree, x, 1, True).tolist() == [0.2, 0.8]
    with pytest.raises(ValueError, match="^audit_tree_links$"):
        check._tree(tree | {"right": [1, -1, -1]}, x, 1, True)
    with pytest.raises(ValueError, match="^audit_forest_probability$"):
        check._tree(tree | {"value": [0.5, -0.2, 0.8]}, x, 1, True)


def test_logistic_uses_refit_only_and_validates_calibration():
    # Balanced labels and zero training features imply a unique zero optimum.
    trials = [{"width": w, "param": a, "brier": 0.25} for w in (8, 12) for a in (10, 100)]
    model = {
        "width": 8,
        "param": 10,
        "trials": trials,
        "medians": [0] * 8,
        "means": [0] * 16,
        "scales": [1] * 16,
        "coefficients": [0] * 16,
        "intercept": 0,
        "calibration": {"intercept": 0, "slope": 0},
    }
    x = np.zeros((5, 12))
    x[-1] = 100
    y = np.array([0, 1])
    assert check._predict("logistic", model, x, y, y).tolist() == [0.5] * 5
    for change, code in (
        ({"param": 100}, "trial_selection"),
        ({"means": [20] * 16}, "refit_means"),
        ({"intercept": 1}, "logistic_gradient"),
        ({"calibration": {"intercept": 0, "slope": 2}}, "calibration_gradient"),
    ):
        with pytest.raises(ValueError, match="^audit_" + code + "$"):
            check._predict("logistic", model | change, x, y, y)


def test_rejects_overstated_paired_bound():
    first = _event()
    second = replace(first, confirmation="2021-04-01")
    cases = [(first, {"ensemble": 1, "base": 0}), (second, {"ensemble": 0, "base": 1})]
    result = {"gain": 0, "lo": -1, "hi": 1, "half_lo": None, "half_hi": None}
    assert check._paired(cases, "ensemble", "base", result) == (0, -1, 1, None, None)
    with pytest.raises(ValueError, match="^audit_paired_lo$"):
        check._paired(cases, "ensemble", "base", result | {"lo": 0.001})
