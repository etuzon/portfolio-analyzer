"""Synthetic chart, screener and breakout contracts. No live prices."""
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from app.metrics import _passes_technical_level_filter, moving_averages, support_resistance, technical_signals, volume_metrics
from app.models import Ohlcv


def bars(values):
    return [Ohlcv(date.today() - timedelta(days=len(values) - 1 - i), v, v, v, v, v, 100)
            for i, v in enumerate(values)]


def test_broken_levels_change_sides_instead_of_inverting():
    data = bars([14+i*.02 for i in range(10)] + [15.7-i*.02 for i in range(10)] + [14.8])
    data[2].high = data[6].high = 14.36
    data[13].low = data[17].low = 15.28
    for level in support_resistance(data).values():
        assert level["support"]["price"] == pytest.approx(14.36)
        assert level["resistance"]["price"] == pytest.approx(15.28)
        assert level["support"]["price"] < level["current_price"] < level["resistance"]["price"]


@pytest.mark.parametrize("values", [[10]*20, list(range(10, 30)), list(range(30, 10, -1))])
def test_no_midpoint_without_confirmed_swings(values):
    result = support_resistance(bars(values))["1y"]
    assert result["state"] == "ok"
    assert result["support"] is result["resistance"] is None


def test_breakout_uses_only_previously_confirmed_level():
    data = bars([100 + i / 2 for i in range(39)] + [122])
    data[24].high = 120
    data[-1].volume = 200
    levels = support_resistance(data)
    latest = levels["1y"]
    assert latest["support"]["price"] == 120
    assert latest["resistance"] is None
    assert latest["previous_resistance"] == support_resistance(data[:-1])["1y"]["resistance"]
    signal = technical_signals(moving_averages(data), levels, volume_metrics(data))["confirmed_breakout"]
    assert signal["triggered"] and signal["conditions"]["resistance_breakout"]["resistance"] == 120
    item = SimpleNamespace(support_resistance=levels)
    query = dict(technicalLevel="resistance", technicalDirection="cross_up", technicalDistancePct=2)
    assert _passes_technical_level_filter(item, query)
    assert not _passes_technical_level_filter(item, query | dict(technicalDirection="near"))


def test_line_and_candles_use_their_own_price_basis():
    from app.main import _security_history_response
    data = bars([100] * 15)
    for bar in data:
        bar.adjusted_close = 50
    data[4].low = 96
    data[9].high = 104
    report = _security_history_response("EXAMPLE", "NASDAQ", "1m", "test", data[-4:], data)
    for field, expected in [("support_resistance", (48, 50, 52)), ("candle_support_resistance", (96, 100, 104))]:
        level = report[field]["1m"]
        assert (level["support"]["price"], level["current_price"], level["resistance"]["price"]) == expected
        assert level["support"]["date"] == data[4].date.isoformat()


def test_rank_touches_before_volume_then_recency_and_count_shelf_once():
    data = bars([100] * 26)
    data[3].high = data[4].high = data[5].high = 120
    data[12].high = 110
    assert support_resistance(data)["1y"]["resistance"]["price"] == 110
    data[5].volume = 10000
    older = support_resistance(data)["1y"]["resistance"]
    assert older["price"] == 120 and older["touches"] == 1
    data[18].high = 112
    result = support_resistance(data)["1y"]["resistance"]
    assert result["price"] == 120
    data[18].high = 111
    result = support_resistance(data)["1y"]["resistance"]
    assert result["price"] == 110.5 and result["date"] == data[18].date.isoformat()


def test_last_bar_cannot_confirm_its_own_breakout_threshold():
    data = bars([100]*39 + [102])
    data[-3].high = 105
    levels = support_resistance(data)
    assert levels["1y"]["resistance"]["price"] == 105
    assert levels["1y"]["previous_resistance"] is None
    assert technical_signals(moving_averages(data), levels, volume_metrics(data))["confirmed_breakout"]["state"] == "missing"


@pytest.mark.parametrize("last,expected", [(102, True), (100, False), (99, False)])
def test_previous_touch_then_close_above_only(last, expected):
    data = bars([90]*38 + [100, last])
    data[11].high = 100
    data[-1].high = 103
    data[-1].volume = 200
    levels = support_resistance(data)
    if last == 100:
        assert levels["1y"]["support"] is levels["1y"]["resistance"] is None
    assert levels["1y"]["previous_resistance"]["price"] == 100
    result = technical_signals(moving_averages(data), levels, volume_metrics(data))
    assert result["confirmed_breakout"]["triggered"] is expected


def test_screening_uses_prior_threshold_on_breakdown_and_reclaim():
    data = bars([105]*19 + [99])
    data[6].low = 100
    def matches(direction):
        levels = support_resistance(data)
        return _passes_technical_level_filter(SimpleNamespace(support_resistance=levels),
            dict(technicalLevel="support", technicalDirection=direction, technicalDistancePct=1))
    assert matches("cross_down") and not matches("near")
    data.append(Ohlcv(date.today(), 101, 101, 101, 101, 101, 100))
    for i, row in enumerate(data):
        row.date = date.today() - timedelta(days=len(data)-1-i)
    assert matches("cross_up") and not matches("cross_down")


def test_adjustment_rounding_does_not_create_resistance_at_exact_touch():
    data = bars([100]*18 + [110, 110])
    data[5].high = 110
    for row in data:
        row.adjusted_close = row.close / 2
    level = support_resistance(data)["1y"]
    assert level["resistance"] is None and level["previous_resistance"]["price"] == 55


def test_monotone_staircase_and_invalid_neighbors_are_not_turns():
    data = bars([100]*8 + [110]*8 + [120]*8)
    data[5].low = 90
    data[4].close = 0
    assert support_resistance(data)["1y"]["support"] is None


def test_average_exact_touch_is_not_a_breakout():
    data = bars([100]*39 + [110.04])
    data[4].high = 110.03
    data[10].high = 110.05
    data[-1].volume = 200
    levels = support_resistance(data)
    assert levels["1y"]["previous_resistance"]["price"] == 110.04
    assert not technical_signals(moving_averages(data), levels, volume_metrics(data))["confirmed_breakout"]["triggered"]


@pytest.mark.parametrize("repeat", [1, 3])
@pytest.mark.parametrize("floor", [True, False])
def test_touch_retains_approach_side_and_cannot_trigger_opposite_break(repeat, floor):
    price = 90 if floor else 110
    data = bars([96]*38 + [price]*repeat + [91 if floor else 109])
    for i in (4, 10, 16):
        if floor:
            data[i].low = 90
        else:
            data[i].high = 110
    data[23].low, data[23].high = 90, 110
    levels = support_resistance(data)
    assert levels["1y"]["previous_support"]["price"] == 90
    assert levels["1y"]["previous_resistance"]["price"] == 110
    item = SimpleNamespace(support_resistance=levels)
    for kind, direction in (("support", "cross_down"), ("resistance", "cross_up")):
        assert not _passes_technical_level_filter(item, dict(
            technicalLevel=kind, technicalDirection=direction, technicalDistancePct=2))


def test_bounce_from_floor_does_not_confirm_breakout_even_with_volume_and_trend():
    data = bars([96]*38 + [90, 99])
    data[4].low = data[10].low = data[16].low = 90
    data[23].high = 110
    data[-1].volume = 200
    levels = support_resistance(data)
    signal = technical_signals(moving_averages(data), levels, volume_metrics(data))["confirmed_breakout"]
    assert signal["score_met"] == 3 and not signal["triggered"]
    assert signal["conditions"]["resistance_breakout"]["resistance"] == 110


@pytest.mark.parametrize("floor", [True, False])
def test_touch_of_cluster_mean_does_not_split_it_across_both_sides(floor):
    center = 90 if floor else 110
    data = bars([96]*38 + [center, 99 if floor else 109])
    for i, offset in ((4, -.5), (10, 0), (16, .5)):
        setattr(data[i], "low" if floor else "high", center + offset)
        data[i].volume = 500
    setattr(data[23], "high" if floor else "low", 110 if floor else 90)
    data[-1].volume = 300
    levels = support_resistance(data)
    assert levels["1y"]["previous_support"]["price"] == 90
    assert levels["1y"]["previous_resistance"]["price"] == 110
    assert not technical_signals(moving_averages(data), levels, volume_metrics(data))["confirmed_breakout"]["triggered"]
    assert not _passes_technical_level_filter(SimpleNamespace(support_resistance=levels),
        dict(technicalLevel="support", technicalDirection="cross_down", technicalDistancePct=2))


def test_chart_guide_is_a_real_dated_turn_on_the_plotted_series():
    from app.main import _security_history_response

    data = bars([19] * 26)
    for i, price in [(3, 18.36), (9, 18.40), (15, 18.45), (19, 19.60), (23, 19.70)]:
        data[i].adjusted_close = price
    report = _security_history_response("EXAMPLE", "NASDAQ", "1y", "test", data)
    line = report["line_support_resistance"]["1y"]
    assert line["support"]["touches"] == 3
    assert line["support"]["date"] == data[9].date.isoformat()
    assert line["support"]["price"] == 18.40
    assert line["resistance"]["price"] == 19.70
    assert line["resistance"]["date"] == data[23].date.isoformat()
    assert report["candle_support_resistance"]["1y"]["support"] is None
    assert report["support_resistance"] == support_resistance(data)
    assert report["technical_signals"] == technical_signals(
        moving_averages(data), support_resistance(data), volume_metrics(data))


def test_intraday_extremes_cannot_create_guides_on_a_flat_line():
    from app.main import _security_history_response

    data = bars([100] * 20)
    data[3].high, data[11].high, data[15].low = 110, 111, 90
    report = _security_history_response("EXAMPLE", "NASDAQ", "1y", "test", data)
    line = report["line_support_resistance"]["1y"]
    assert line["support"] is line["resistance"] is None
    wick = report["candle_support_resistance"]["1y"]["resistance"]
    assert (wick["price"], wick["date"]) == (111, data[11].date.isoformat())
    assert report["support_resistance"]["1y"]["resistance"]["price"] == 110.5
