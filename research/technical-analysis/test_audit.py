"""Independent fixtures for event reconstruction and evidence rejection."""

import csv
from collections import Counter
from dataclasses import replace
from datetime import date, timedelta

import audit
import pytest


def _bars(n=30, start=date(2021, 1, 1)):
    return [audit.Bar((start + timedelta(days=i)).isoformat(), 100, 101, 99, 100, 1, 50) for i in range(n)]


def _replay(*runs, side="above"):
    counts = Counter()
    for run in runs:
        audit._indicators(run)
    return list(audit._ticker_replay("TEST", runs, side, 5, counts, {})), counts


def _example():
    bars = _bars()
    bars[20] = replace(bars[20], close=101, high=110)  # equality and intraday high do not trigger
    bars[21] = replace(bars[21], close=102, high=103)
    bars[22] = replace(bars[22], opening=99)
    bars[26] = replace(bars[26], close=100)
    return bars


def test_frozen_level_strict_close_next_open_and_full_maturity():
    bars = _example()
    [event], counts = _replay(bars)
    assert (event.level, event.confirmation, event.entry, event.exit, event.maturity, event.actual) == (
        101,
        bars[21].day,
        bars[22].day,
        bars[26].day,
        bars[29].day,
        1,
    )
    assert counts == Counter(n=1, alerts=1, gains=1, pending=1)
    assert event.x_origin[:4] == (-0.5, None, None, None)
    assert event.x_confirmation[1] == 1.0
    assert event.v1 is None and event.base is None
    assert _replay(bars[:-1]) == ([], Counter(pending=1))
    bars[26] = replace(bars[26], close=99)
    [tie], _ = _replay(bars)
    assert tie.actual == 0 and tie.x_confirmation == event.x_confirmation


def test_nontrigger_is_absent_and_lower_gain_is_a_rebound():
    bars = _bars()
    bars[24] = replace(bars[24], close=97, low=96)
    bars[25] = replace(bars[25], opening=99)
    assert _replay(bars) == ([], Counter(n=1, pending=1))
    [lower], _ = _replay(bars, side="below")
    assert lower.actual == 1 and lower.entry == bars[25].day and lower.exit == bars[29].day


def test_grid_resets_preserve_prior_conditional_labels_and_exclude_current():
    runs = []
    for j in range(11):
        bars = _example()
        for i, bar in enumerate(bars):
            bar.day = (date(2019, 1, 1) + timedelta(days=j * 40 + i)).isoformat()
        if j >= 6:
            bars[26] = replace(bars[26], close=99)
        runs.append(bars)
    events, _ = _replay(*runs)
    assert events[9].v1 is None and events[9].base == 6 / 9
    assert events[10].v1 == events[10].base == 6 / 10
    assert events[10].base_n == events[10].v1_n == 10


def test_missing_session_price_basis_and_guard():
    rows = _bars(8)
    sessions = {b.day: i for i, b in enumerate(rows)}
    rows[2] = None
    rows[4] = replace(rows[4], basis=1.004)
    rows[5] = replace(rows[5], basis=1.004, close=150, high=152)
    del rows[6]
    assert list(map(len, audit._segments(rows, sessions, False))) == [2, 1, 2, 1]
    assert list(map(len, audit._segments(rows, sessions, True))) == [2, 1, 1, 1, 1]


def test_missing_volume_still_accepts_price_and_xnys_holiday_is_no_gap(tmp_path):
    source = tmp_path / "sample.csv"
    source.write_text(
        "Ticker,Date,Open,High,Low,Close,Adj.Close,Volume\n"
        "X,2024-07-03,2,3,1,2,2,\nX,2024-07-05,2,3,1,2,2,5\n"
    )
    prices, sessions, coverage = audit._raw(source)
    assert coverage["bad_volume"] == 1 and prices["X"][0].volume is None
    assert list(map(len, audit._segments(prices["X"], sessions, False))) == [2]
    with pytest.raises(ValueError, match="^audit_source_digest$"):
        audit.verify(source, tmp_path)


def test_early_exit_does_not_allow_maturity_across_year_end():
    [event], _ = _replay(_example())
    assert event.eligible
    assert not replace(event, maturity="2022-01-03").eligible
    assert not replace(event, origin="2020-12-31").eligible


def test_blocks_keep_simultaneous_tickers_together_and_weight_events():
    [event], _ = _replay(_example())
    wins = [(event, {"v2": 1, "base": 0})] * 2
    loss = [(replace(event, confirmation="2021-04-01"), {"v2": 0, "base": 1})]
    assert audit._paired_losses(wins + loss, "base") == (1 / 3, -1.0, 1.0)
    assert audit._paired_losses(wins + loss, "base", True) == (1 / 3, None, None)
    assert audit._paired_losses([], "base") == (None, None, None)


@pytest.mark.parametrize(
    "change,code",
    [
        ({"actual": 0}, "prediction_actual"),
        ({"base": 0.5}, "prediction_base"),
        ({"distance_u": 1e6}, "prediction_features"),
        ({"v2": 0.5}, "leaked_prediction"),
        ({"matched": 1}, "prediction_match"),
    ],
)
def test_reject_corrupt_prediction(tmp_path, change, code):
    [event], _ = _replay(_example())
    key = "standard", "above", 5
    alerts = {key: {(event.ticker, event.origin): event}}
    row = {
        f: getattr(event, f)
        for f in (
            "ticker",
            "origin",
            "confirmation",
            "entry",
            "exit",
            "maturity",
            "block",
            "group",
            "level",
            "actual",
            "fold",
            "v1_n",
            "base_n",
            "v1",
            "base",
        )
    }
    for suffix, values in (("t", event.x_origin), ("u", event.x_confirmation)):
        row.update({f"{field}_{suffix}": v for field, v in zip(audit.FEATURES, values)})
    row.update(
        run="standard",
        side="above",
        sessions=5,
        matched=0,
        eligible=1,
        origin_model="",
        v2="",
        exclusion="insufficient_training",
    )
    path = tmp_path / "predictions.csv"
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row | change)
    with pytest.raises(ValueError, match="^audit_" + code + "$"):
        audit._predictions(path, alerts, {(key, 2021): ([], [event], False)}, 4)
