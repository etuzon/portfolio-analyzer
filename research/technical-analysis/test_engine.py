"""Synthetic offline checks, runnable via python -m pytest research/technical-analysis/test_engine.py."""

from datetime import date, timedelta

import engine
import pytest


def bars(day=date(2021, 4, 1), side="above", gain=True):
    values = [
        {
            "date": (day + timedelta(days=i)).isoformat(),
            "open": 100.0,
            "high": 101.0,
            "low": 99.0,
            "close": 100.0,
            "volume": 200.0,
        }
        for i in range(30)
    ]
    # The first close merely touches the frozen level. The next clears it,
    # although the previous intraday extreme would prevent a rolling breakout.
    sign = 1 if side == "above" else -1
    values[20].update(close=100 + sign, high=105.0, low=95.0)
    values[21].update(close=100 + 2 * sign, high=103.0, low=97.0)
    values[22].update(open=100.5)
    values[26].update(close=101.0 if gain else 100.5)
    return engine.indicators(values)


@pytest.mark.parametrize("side", ["above", "below"])
def test_frozen_breach_and_entry_are_distinct_from_origin_and_rolling_rule(side):
    data = bars(side=side)
    rows, starts, pending = engine._events({"ABC": [data]}, side, 5, 1, {})
    assert (starts["ABC"], pending["ABC"], len(rows)) == (1, 1, 1)
    row = rows[0]
    assert [row[key] for key in ("origin", "confirmation", "entry", "exit", "maturity")] == [
        data[i]["date"] for i in (19, 21, 22, 26, 29)
    ]
    assert row["actual"] == 1
    assert row["x_t"][0] == -0.5
    assert row["x_u"][0] == pytest.approx(1 / data[20]["atr14"])
    assert row["x_t"][1] is None and row["x_u"][1] == 1
    assert row["x_u"][-1] is None
    changed = bars(side=side, gain=False)
    other = engine._events({"ABC": [changed]}, side, 5, 1, {})[0][0]
    assert other["x_u"] == row["x_u"] and other["x_t"] == row["x_t"]
    assert other["actual"] == 0


def test_no_trigger_and_incomplete_window_do_not_create_labels():
    data = bars()
    data[21]["close"] = 101
    rows, starts, pending = engine._events({"ABC": [data, bars()[:-1]]}, "above", 5, 1, {})
    assert rows == [] and starts["ABC"] == 1 and pending["ABC"] == 2


def test_origin_history_survives_gaps_with_warmup_and_no_self_leakage():
    runs = [bars(date(2019, 1, 1) + timedelta(days=35 * i), gain=i < 3) for i in range(11)]
    rows, *_ = engine._events({"ABC": runs}, "above", 5, 1, {})
    assert rows[0]["base"] is None and rows[1]["base"] == 1
    assert all(row["v1"] is None for row in rows[:10])
    assert rows[-1]["v1"] == rows[-1]["base"] == 0.3


def test_year_boundary_purge_and_train_only_statistics():
    first = bars(date(2020, 12, 10))
    crossing = engine._events({"ABC": [first]}, "above", 5, 1, {})[0][0]
    assert not crossing["eligible"]
    train = [
        dict(
            crossing,
            origin="2020-12-15",
            maturity="2020-12-31",
            actual=i % 2,
            x_t=[1, None, i, 0],
            x_u=[2, None, i, 0],
        )
        for i in range(100)
    ]
    test = dict(
        crossing,
        origin="2021-01-04",
        maturity="2021-01-20",
        fold=2021,
        eligible=1,
        base=0.6,
        v1=0.5,
        x_t=[999, 1, None, 0],
        x_u=[888, 1, None, 0],
    )
    folds, fits = [], []
    engine._predict([*train, crossing, test], engine.protocol(1), {}, fits, folds)
    assert folds[0]["purged"] == 1 and folds[0]["train_n"] == 100
    assert folds[1]["train_n"] == 102
    assert fits[0]["medians"] == [1, 0, 49.5, 0]
    assert fits[1]["medians"] == [2, 0, 49.5, 0]
    assert test["matched"] and not crossing["matched"]


@pytest.mark.parametrize("cycle", range(1, 6))
def test_predeclared_plans_replay_deterministically(cycle):
    plan = engine.protocol(cycle)
    data = bars()
    data[21]["date"] = "2021-04-23"
    x = engine._features(data, 21, 101.0, "above", cycle, {"2021-04-22": 0.2, "2021-04-23": 0.9})
    assert len(x) == len(plan["feature_order"])
    if cycle == 5:
        assert x[-1] == 0.2
    train = [{"x": [i % 7, *x[1:]], "actual": i % 2} for i in range(120)]
    a = engine._fit(train, [{"x": x}], "x", plan)
    assert a == engine._fit(train, [{"x": x}], "x", plan)
    assert 0 <= a[0][0] <= 1


def test_paired_time_blocks_weight_cases_and_keep_coincident_events_together():
    # One block contains two offsetting losses, the other one improvement.
    gain, lo, hi = engine.paired([1, 0, 1], [1, 1, 1], [0, 0, 0], ["Q1", "Q1", "Q2"])
    assert (gain, lo, hi) == (1 / 3, 0, 1)
    assert engine.paired([1], [1], [0], ["Q1"]) == (1, None, None)
    assert engine.paired([], [], [], []) == (None, None, None)


def test_sparse_calibration_and_zero_support():
    calibration = []
    rows = [
        {
            "ticker": "ABC",
            "eligible": 1,
            "fold": 2022,
            "block": "2022Q1",
            "matched": 1,
            "actual": 1,
            "v1": 0.2,
            "base": 0.8,
            "v2": 1.0,
            "origin_model": 0.5,
        }
    ]
    scores = engine._metrics(rows, {}, calibration)
    assert scores["v2_ece"] == 0 and not scores["supported"]
    assert [x["lower"] for x in calibration if x["n"]] == [0.2, 0.8, 0.4, 0.8]
    rows[0]["matched"] = 0
    scores = engine._metrics(rows, {}, [])
    assert scores["v2_ece"] is None and scores["gain_vs_base"] is None
    assert scores["unmatched"] == 1 and scores["coverage"] == 0


def test_pre_fit_reconciliation_stops_on_drift_and_preserves_protocol(tmp_path):
    source = tmp_path / "sample.csv"
    source.write_text("Ticker,Date,Open,High,Low,Close,Adj.Close,Volume\nABC,2021-04-01,5,10,4,8,8,1\n")
    with pytest.raises(ValueError, match="V1.*mismatch"):
        engine.run(source, tmp_path, 1)
    assert not (tmp_path / "predictions.csv").exists()
    assert (tmp_path / "protocol.json").exists()
    with pytest.raises(FileExistsError):
        engine.run(source, tmp_path, 1)
    with pytest.raises(ValueError):
        engine.protocol(6)
