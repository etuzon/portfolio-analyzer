"""Small adversarial fixtures for the independent read-only V5 audit."""

from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest

import v5_audit as check


def test_filing_identity_cutoffs_and_knowledge_in_eastern_time():
    stamp = datetime(2024, 1, 10, 1, tzinfo=UTC)
    row = {
        "ticker": "AXON",
        "cik": "0001069183",
        "form": "8-K",
        "items": "9.01,2.02",
        "ticker_confidence": "as_of",
        "acceptance_source": "filing_header",
        "announced_at": stamp,
        "announced_date_et": date(2024, 1, 9),
        "knowledge_date": stamp + timedelta(days=2),
        "filed_date": date(2024, 1, 10),
    }
    later = row | {"filed_date": date(2024, 1, 12)}
    filings = check._filings([row, later, row], {"AXON"})
    days = filings["AXON"]
    assert days == [date(2024, 1, 11), date(2024, 1, 12)]
    assert check._age(days, days[0]) is None
    assert check._age(days, days[1]) == 1
    assert check._age(days, days[1] + timedelta(days=120)) == 120
    assert check._age(days, days[1] + timedelta(days=121)) is None
    assert check._age([date(2026, 12, 17)], date(2026, 12, 21)) is None
    for change in (
        {"cik": "0001636050"},
        {"form": "8-K/A"},
        {"ticker": "axon"},
        {"items": "12.02,2.021"},
        {"ticker_confidence": "carried_back"},
        {"acceptance_source": "estimate"},
        {"announced_date_et": date(2024, 1, 10)},
        {"knowledge_date": stamp - timedelta(seconds=1)},
        {"filed_date": None},
    ):
        assert check._filings([row | change], {"AXON"}) == {}


def test_exact_price_sessions_and_no_vix_carry_forward(tmp_path):
    path = tmp_path / "vix.csv"
    path.write_text(
        "DATE,CLOSE\n01/02/2024,14\n01/03/2024,17\n01/08/2024,19\n01/09/2024,16\n"
        "01/10/2024,11\n01/12/2024,99\n"
    )
    sessions = [date(2024, 1, i) for i in (2, 3, 4, 5, 8, 9, 10, 11, 12)]
    values = check._vix(path, sessions)
    assert values[sessions[0]] == (None, None)
    assert values[sessions[6]] == (16, 2)
    assert values[sessions[7]] == (11, -6)
    assert values[sessions[8]] == (None, None)
    assert values[sessions[5]] == (19, None)


def test_prior_and_test_identity_controls_and_features_must_match():
    fields = {
        "ticker": "X",
        "origin": "2021-01-04",
        "confirmation": "2021-01-05",
        "entry": "2021-01-06",
        "exit": "2021-01-12",
        "maturity": "2021-01-19",
        "block": "2021Q1",
        "actual": 1,
        "matched": 1,
    }
    event = SimpleNamespace(**fields, v1=0.4, base=0.5)
    old = fields | {
        "controls": {str(i): 0.5 for i in range(18)},
        "predictions": dict.fromkeys(check.v4.MODELS, 0.4),
    }
    x = [0.0] * 6 + [None, 17.5, -2.5]
    row = fields | {
        "x": x,
        "controls": old["controls"] | old["predictions"],
        "predictions": dict.fromkeys(check.MODELS, 0.4),
    }
    check._row(event, old, row, x)
    for prior, current, error in (
        (old | {"entry": "2021-01-07"}, row, "identity_entry"),
        (old, row | {"ticker": "Y"}, "test_grid"),
        (
            old,
            row | {"controls": row["controls"] | {"compression": 0.45}},
            "prior_controls",
        ),
        (old, row | {"x": x[:6] + [0] + x[7:]}, "feature_filing_age"),
        (old, row | {"x": x[:-1] + [2.5]}, "feature_vix_change"),
    ):
        with pytest.raises(ValueError, match=f"^audit_{error}$"):
            check._row(event, prior, current, x)


def test_coverage_includes_incomplete_rows_and_sensitivity_recomputes_years():
    rows = [{"x": [0] * 6 + x} for x in ([5, 10, 0], [None, 20, 1], [3, 30, None])]
    assert check._coverage(rows) == {"earnings": 2, "vix": 2, "both": 1}
    matched = [
        (
            SimpleNamespace(fold=year, ticker="X", origin=str(year), actual=i),
            {"earnings": 1, "best": 0},
        )
        for i, year in enumerate([2021, 2022])
    ]
    record = {
        "both": -1,
        "incomplete": 1,
        "omit_year": {str(y): {2021: 1, 2022: -1}.get(y, 0) for y in check.audit.YEARS},
    }
    args = matched, "earnings", "best", {("X", "2021")}
    check._sensitivity(record, *args)
    record["omit_year"]["2022"] = 1
    with pytest.raises(ValueError, match="^audit_sensitivity_omit_year$"):
        check._sensitivity(record, *args)


def test_unreadable_evidence_returns_bounded_error(tmp_path):
    with pytest.raises(ValueError, match="^audit_invalid_evidence$"):
        check.verify(tmp_path / "missing", tmp_path, tmp_path, tmp_path, {})


def test_saved_tree_replay_checks_training_and_held_out_scores():
    def event(year, index):
        return SimpleNamespace(
            ticker=f"X{index}",
            origin=f"{year}-01-04",
            confirmation=f"{year}-01-05",
            entry=f"{year}-01-06",
            exit=f"{year}-01-12",
            maturity=f"{year}-01-19",
            block=f"{year}Q1",
            actual=index % 2,
            matched=1,
            v1=0.4,
            base=0.5,
            fold=year,
        )

    def partition(year, n):
        return {"n": n, "min_origin": f"{year}-01-04", "max_maturity": f"{year}-01-19"}

    years = range(2018, 2021)
    events = [event(y, i) for y in years for i in range(100)] + [
        event(2021, 0),
        event(2021, 1),
    ]
    features = {("standard", a.ticker, a.origin): [0.0] * 9 for a in events}
    old_parts = {
        "fit": partition(2018, 100),
        "tune": partition(2019, 100),
        "prior": partition(2018, 200) | {"max_maturity": "2019-01-19"},
        "calibration": partition(2020, 100),
        "refit": partition(2018, 300) | {"max_maturity": "2020-01-19"},
        "test": partition(2021, 2),
    }
    archived = {str(i): 0.5 for i in range(18)}
    controls = dict.fromkeys(check.v4.MODELS, 0.5)
    prior = {
        "partitions": old_parts,
        "rows": [
            vars(a) | {"controls": archived, "predictions": controls}
            for a in events[-2:]
        ],
    }
    rows = [
        vars(a)
        | {
            "x": [0.0] * 9,
            "controls": archived | controls,
            "predictions": dict.fromkeys(check.MODELS, 0.5),
        }
        for a in events[-2:]
    ]
    leaf = {
        "left": [-1],
        "right": [-1],
        "feature": [-2],
        "threshold": [-2],
        "value": [0.0],
    }
    models = {
        name: {
            "kind": name,
            "columns": cols,
            "depth": 2,
            "trees": [leaf] * 40,
            "rate": 0.04,
            "intercept": 0,
            "medians": [0] * len(cols),
            "means": [0] * (len(cols) * 2),
            "scales": [1] * (len(cols) * 2),
        }
        for name, cols in check.MODELS.items()
    }
    fold = {
        "mode": "standard",
        "year": 2021,
        "rows": rows,
        "models": models,
        "partitions": {k: old_parts[k] for k in ("refit", "test")},
        "train_brier": dict.fromkeys(check.MODELS, 0.25),
        "importance": {
            n: {check.FEATURES[i]: 0 for i in c} for n, c in check.MODELS.items()
        },
    }
    assert len(check._fold(fold, prior, events, features)) == 2
    for target, key, wrong, error in (
        (rows[0]["predictions"], "earnings", 0.55, "prediction_earnings"),
        (fold["importance"]["volatility"], "vix_close", 0.1, "importance_vix_close"),
        (fold["train_brier"], "joint", 0.1, "train_brier"),
        (models["joint"], "medians", [1] * 9, "refit_medians"),
    ):
        saved = target[key]
        target[key] = wrong
        with pytest.raises(ValueError, match=f"^audit_{error}$"):
            check._fold(fold, prior, events, features)
        target[key] = saved
