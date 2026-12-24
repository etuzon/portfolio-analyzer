"""Synthetic point-in-time tests for the offline V4 confirmation inputs."""

import csv
from datetime import date
from statistics import pstdev

import pytest

import engine
import v4_features as features


def _days():
    dates = [date(2025, 12, 30)]
    for _ in range(99):
        dates.append(engine._previous(dates[-1]))
    return [d.isoformat() for d in reversed(dates)]


DAYS = _days()


def _source(tmp_path, series, missing_volume=None):
    path = tmp_path / "fixture.csv"
    with path.open("w", newline="") as stream:
        out = csv.writer(stream)
        out.writerow(["Ticker", "Date", "Open", "High", "Low", "Close", "Adj.Close", "Volume"])
        for ticker, values in series.items():
            for i, c in enumerate(values):
                if c is not None:
                    volume = "" if (ticker, i) == missing_volume else (300 if i == 70 else 100)
                    out.writerow([ticker, DAYS[i], c, c + 1, c - 2, c, c, volume])
    return path


def _event(i=70, actual=1, level=100):
    return {
        "ticker": "A",
        "confirmation": DAYS[i],
        "maturity": DAYS[i + 5],
        "level": level,
        "actual": actual,
        "x_u": [0.2, 1.0, 48.0, None, 99.0],
        "x": ["old"],
    }


def _vector(path, mode="standard"):
    row = _event()
    features.augment(path, {mode: [row]})
    return dict(zip(features.FEATURES, row["x"], strict=True))


def test_leave_one_out_market_compounds_daily_means_and_resets_at_gaps(tmp_path):
    assert tuple(features.DEFINITIONS) == features.FEATURES
    assert features.FEATURES[4:] == tuple(key for group in features.GROUPS.values() for key in group)
    own = [200 - i for i in range(80)]
    series = {"A": own, **{f"B{j}": [100 + i for i in range(80)] for j in range(20)}}
    x = _vector(_source(tmp_path, series))
    assert list(x.values())[:4] == _event()["x_u"][:4]
    assert x["advance_share"] == x["above_average"] == 1
    assert x["market_return"] == pytest.approx(170 / 150 - 1)
    assert x["market_volatility"] == pytest.approx(pstdev(1 / c for c in range(150, 170)))
    assert x["relative_5"] == pytest.approx(130 / 135 - 170 / 165)
    assert x["relative_20"] == pytest.approx(130 / 150 - 170 / 150)
    assert x["close_location"] == pytest.approx(2 / 3)
    assert x["consolidation"] == 7
    assert x["range_ratio"] == 1
    assert x["volume_surge"] == 3
    returns = [own[i] / own[i - 1] - 1 for i in range(50, 70)]
    assert x["vol_ratio"] == pytest.approx(pstdev(returns[-5:]) / pstdev(returns))
    series["B0"][55] = None
    gap = _vector(_source(tmp_path, series, missing_volume=("A", 68)))
    assert gap["market_return"] is gap["above_average"] is gap["volume_surge"] is None
    assert gap["relative_5"] == x["relative_5"] and gap["advance_share"] == 1
    series["B0"][70] = None
    sparse = _vector(_source(tmp_path, series))
    assert sparse["relative_5"] is sparse["advance_share"] is None


def test_selected_peers_frozen_before_confirmation_and_never_backfilled(tmp_path):
    values = [100 + (i % 3) for i in range(80)]
    series = {ticker: values.copy() for ticker in "AGFEDCB"}
    # Six tied peers. A is the focal name. Choose B through F, even with a shock at B.
    series["A"][70], series["B"][70], series["G"][70] = 120, 200, 70
    path = _source(tmp_path, series)
    x = _vector(path)
    assert x["peer_correlation"] == pytest.approx(1)
    assert x["peer_return"] == pytest.approx((200 + 4 * 101) / (5 * 102) - 1)
    guarded = _vector(path, "guarded")
    assert guarded["peer_correlation"] == x["peer_correlation"]
    assert guarded["peer_return"] is None
    series["B"][70] = None
    missing = _vector(_source(tmp_path, series))
    assert missing["peer_correlation"] == x["peer_correlation"] and missing["peer_return"] is None
    series["C"][45] = series["D"][45] = None
    assert _vector(_source(tmp_path, series))["peer_correlation"] is None


def test_future_prices_members_and_unmatured_labels_cannot_change_features(tmp_path):
    series = {"A": [101.0] * 71, **{f"B{j}": list(range(100, 171)) for j in range(20)}}
    series["A"][25] = 100  # Recross on day five, despite a positive outcome versus entry.
    rows = [_event(), _event(65, 0), _event(20), _event(40, 0), _event(67)]
    features.augment(_source(tmp_path, series), {"standard": rows})
    assert rows[2]["x"][-2:] == [None, None]
    assert rows[2]["x"][features.FEATURES.index("range_ratio")] is None
    assert rows[0]["x"][-2:] == [0.5, 1.0]
    first = rows[0]["x"]
    for prices in series.values():
        prices.extend([70, 200, 75, 200, 120])
    series["NEW"] = [None] * 71 + [200] * 5
    for i in (0, 1, 4):
        rows[i]["actual"] = 1 - rows[i]["actual"]
    features.augment(_source(tmp_path, series), {"standard": rows})
    assert rows[0]["x"] == first
    assert rows[0]["x"][features.FEATURES.index("vol_ratio")] is None
    assert [r["confirmation"] for r in rows] == [DAYS[i] for i in (70, 65, 20, 40, 67)]


def test_failure_history_carries_across_resets_and_caps_at_ten(tmp_path):
    series = {"A": [101] * 99}
    series["A"][69] = None
    rows = [_event(i, actual=int(i >= 22)) for i in range(20, 31)]
    rows.append(_event(93))
    features.augment(_source(tmp_path, series), {"standard": rows})
    assert rows[-1]["x"][-2:] == [0.0, 1.0]
