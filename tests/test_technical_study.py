"""F-014 synthetic session fixtures. The caller verifies calendars and actions."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest

from app.technical_study import archive_technical_study, technical_study


def segment(start=0, length=30, close=100, atr=2):
    return [
        {
            "date": (date(2000, 1, 1) + timedelta(days=start + i)).isoformat(),
            "open": close,
            "high": close + 1,
            "low": close - 1,
            "close": close,
            "atr14": atr,
        }
        for i in range(length)
    ]


def episode(i, *, hit=True, gain=True, atr=2):
    bars = segment(i * 30, atr=atr)
    if hit:
        bars[20].update(high=104, close=102)
        bars[21].update(open=103, high=103)
        bars[25].update(high=105, close=105 if gain else 100)
        bars[29].update(high=104, close=104)
    return bars


def test_frozen_level_first_close_follow_open_and_distinct_denominators():
    bars = segment(close=99)
    bars[20].update(high=103)  # wick
    bars[21].update(close=100)  # tie
    bars[22].update(close=102, high=102)  # beats frozen 100, below intervening 103
    bars[23].update(open=110, high=110)
    bars[24].update(close=100)
    bars[27].update(close=99)
    result = technical_study([bars, episode(1), episode(2, hit=False)])
    row = result["horizons"][0]
    stats = row["same_gap"]
    assert row["all_origins"] == stats
    assert row["first_origin"] == bars[19]["date"]
    assert row["pending"] == 3
    assert stats["alert"]["hits"] == 2
    assert stats["alert"]["n"] == 3
    assert stats["alert"]["wilson95_iid_pct"] == pytest.approx([20.7655, 93.8510], abs=0.001)
    assert stats["post_up"]["historical_pct"] == 50
    assert stats["post_up"]["n"] == 2
    assert stats["joint"]["historical_pct"] == pytest.approx(100 / 3)
    assert stats["joint"]["n"] == 3
    assert stats["up"]["hits"] == 1
    assert stats["down"]["hits"] == 0
    assert stats["flat"]["hits"] == 2
    gain = 200 / 103
    assert stats["post_p10_p50_p90_pct"] == pytest.approx([-9 + 0.1 * gain, -5 + 0.5 * gain, -1 + 0.9 * gain])
    assert result["forecast"] is None


@pytest.mark.parametrize("side", ["above", "below"])
def test_touch_is_inclusive_but_alert_is_strict_and_requires_close(side):
    bars = segment(close=100.2)
    bars[20].update(high=105.21, low=95.19, close=101.2)
    bars[21].update(close=99.2)
    result = technical_study([bars], side)
    assert result["setup"]["target_up"] == 105.21
    assert result["setup"]["target_down"] == 95.19
    stats = result["horizons"][0]["all_origins"]
    for key in ("target_up", "target_down", "intraday_breach"):
        assert stats[key]["hits"] == 1
    assert stats["alert"]["hits"] == stats["joint"]["hits"] == 0
    assert stats["post_up"] == {"hits": 0, "n": 0, "historical_pct": None, "wilson95_iid_pct": None}
    assert stats["post_p10_p50_p90_pct"] is None


def test_rebound_after_downside_break_and_unchanged_post_price():
    bars = segment()
    bars[24].update(low=96, close=98)
    bars[25].update(open=97, low=97)
    bars[29].update(close=97, low=97)
    stats = technical_study([bars], "below")["horizons"][0]["all_origins"]
    assert stats["alert"]["hits"] == stats["down"]["hits"] == 1
    assert stats["post_up"]["hits"] == stats["joint"]["hits"] == 0
    bars[29].update(close=99)
    stats = technical_study([bars], "below")["horizons"][0]["all_origins"]
    assert stats["post_up"]["hits"] == stats["joint"]["hits"] == 1


@pytest.mark.parametrize("index,h", list(enumerate((5, 10, 20, 60))))
def test_complete_windows_only_even_for_early_alerts_and_non_events(index, h):
    bars = segment(length=20 + 2 * h)
    bars[19 + h].update(close=102, high=102)
    bars[20 + h].update(open=101)
    bars[-1].update(close=104, high=104)
    row = technical_study([bars])["horizons"][index]
    assert row["horizon"] == row["follow"] == h
    assert row["last_end"] == bars[-1]["date"]
    assert row["all_origins"]["alert"]["n"] == 1
    assert row["all_origins"]["post_p10_p50_p90_pct"] == pytest.approx([300 / 101] * 3)
    assert row["offset_alerts"][0] == {"offset": 0, "hits": 1, "n": 1}
    assert all(p["n"] == 0 for p in row["offset_alerts"][1:])
    # Do not join two segments to create a complete window. Even an early
    # trigger with a complete follow-up cannot graduate before full 2H.
    bars[20].update(close=103, high=103)
    row = technical_study([bars[:-1], bars[-1:]])["horizons"][index]
    assert row["pending"] == 1
    assert row["all_origins"]["alert"]["n"] == 0
    assert row["diagnostics"]["alert"]["matched_brier"] is None


def test_unknown_distance_and_incomplete_recent_segment_do_not_select_past_setup():
    empty = technical_study([])
    assert empty["setup"] is empty["as_of"] is None
    assert empty["horizons"][0]["all_origins"]["alert"]["historical_pct"] is None
    bars = segment(atr=0)
    result = technical_study([bars])
    assert result["setup"]["group"] is None
    assert result["horizons"][0]["no_atr_group"] == 1
    assert result["horizons"][0]["same_gap"]["alert"]["n"] == 0
    assert result["horizons"][0]["all_origins"]["alert"]["n"] == 1
    assert technical_study([segment(), segment(31, 19)])["setup"] is None
    with pytest.raises(ValueError):
        technical_study([bars, bars])
    with pytest.raises(ValueError):
        technical_study([bars], side="unknown")


def test_replay_uses_only_prior_mature_matched_labels_and_same_test_cases():
    # 7/10 alerts in the close bin, 1/10 elsewhere. The next matched origin
    # closes above its frozen level. Earlier non-alerts cannot train post_up.
    history = [episode(i, hit=i < 7) for i in range(10)]
    history += [episode(i, hit=i == 10, atr=0.5) for i in range(10, 20)]
    later = episode(20)
    row = technical_study(history + [later])["horizons"][0]
    assert row["same_gap"]["alert"]["n"] == 11
    alert = row["diagnostics"]["alert"]
    assert alert["n"] == 1
    assert alert["first_origin"] == later[19]["date"]
    assert alert["last_end"] == later[-1]["date"]
    assert alert["matched_brier"] == pytest.approx(0.09)
    assert alert["base_brier"] == pytest.approx(0.36)
    assert alert["calibration"][0]["lower_pct"] == 60
    assert alert["calibration"][0]["observed"]["hits"] == 1
    assert row["diagnostics"]["post_up"]["n"] == 0
    assert row["return_diagnostic"]["covered"] == 1
    (pred,) = row["predictions"]
    assert pred["events"]["alert"] == {"matched": 0.7, "base": 0.4, "n": 10, "base_n": 20, "actual": True}
    assert pred["first_alert"] == later[20]["date"]
    changed = technical_study(history + [episode(20, hit=False), episode(21, atr=0.5)])
    replay = changed["horizons"][0]
    assert replay["predictions"][0]["events"]["alert"] == dict(pred["events"]["alert"], actual=False)
    # A changed latest bin only changes the diagnostic slice.
    assert replay["diagnostics"]["alert"]["first_origin"] == episode(21)[19]["date"]
    assert replay["diagnostics"]["alert"]["matched_brier"] == pytest.approx(0.81)


def test_conditional_calibration_excludes_non_events_and_includes_perfect_probability():
    rows = [episode(i) for i in range(10)] + [episode(10, hit=False), episode(11, gain=False)]
    report = technical_study(rows)["horizons"][0]
    assert report["diagnostics"]["alert"]["n"] == 2
    conditional = report["diagnostics"]["post_up"]
    assert conditional["n"] == 1
    assert conditional["calibration"][0]["lower_pct"] == 80
    assert conditional["calibration"][0]["mean_forecast_pct"] == 100
    assert conditional["matched_brier"] == conditional["base_brier"] == 1


def test_archive_is_explicit_atomic_deduplicated_and_sensitive_to_source(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    study = technical_study([episode(i) for i in range(11)])
    assert not list(tmp_path.iterdir())
    provenance = {"symbol": "TEST", "listing": "A", "basis": "split_adjusted"}
    with ThreadPoolExecutor(4) as executor:
        writes = list(executor.map(lambda _: archive_technical_study(study, provenance), range(8)))
    assert sum(w["created"] for w in writes) == 1
    assert all(w["prediction_count"] == 1 for w in writes)
    first = writes[0]["archive_id"]
    assert all(w["archive_id"] == first for w in writes)
    (path,) = tmp_path.rglob("*.json")
    assert json.loads(path.read_text()) == {"study": study, "provenance": provenance}
    assert archive_technical_study(study, dict(provenance, listing="B"))["archive_id"] != first
    path.write_text("damaged")
    with pytest.raises(OSError, match="conflict"):
        archive_technical_study(study, provenance)
    assert path.read_text() == "damaged"
