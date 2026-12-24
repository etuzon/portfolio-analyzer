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


def test_chart_levels_distribute_across_near_interior_and_outer_turns():
    data = bars([12.60] * 60)
    for i, v in enumerate([12.45, 12.20, 11.25, 9.30, 12.95, 13.15, 14.50, 16.35, 11.25, 14.50]):
        data[3 + i*5].adjusted_close = v
    levels = support_resistance(data, chart=True)["1y"]
    for kind, expected in [("support", [12.45, 11.25, 9.30]), ("resistance", [12.95, 14.50, 16.35])]:
        side = levels[kind + "_levels"]
        assert [p["price"] for p in side] == expected
        assert side[0] == levels[kind] and side[1]["touches"] == 2
        for p in side:
            assert any(row.date.isoformat() == p["date"] and row.adjusted_close == p["price"] for row in data)
    assert "support_levels" not in support_resistance(data)["1y"]


def test_chart_cannot_relabel_broken_trough_as_a_peak_or_broken_peak_as_a_trough():
    for sign in [1, -1]:
        data = bars([100 + sign * v for v in [5, 5, 5, 2, 4, 5, 5, 5, 4, 3, 2, 1, 0]])
        for adjusted in [True, False]:
            sr = support_resistance(data, chart=True, adjusted=adjusted)["1y"]
            assert not sr["support_levels" if sign == 1 else "resistance_levels"]
            assert [p["price"] for p in sr["resistance_levels" if sign == 1 else "support_levels"]] == [100 + sign*5]


def test_chart_groups_have_bounded_spread_and_preserve_confirmed_extremes():
    data = bars([110] * 40)
    for i, v in enumerate([100, 100.8, 101.6, 99.9, 101.6, 90, 90.3, 90.6]):
        data[2+i*5].low = v
    levels = support_resistance(data, adjusted=False, chart=True)["1y"]
    assert [l["price"] for l in levels["support_levels"]] == [101.6, 99.9, 90]
    assert [l["touches"] for l in levels["support_levels"]] == [3, 2, 3]
    assert levels["resistance_levels"] == []
    assert support_resistance(bars([100]*40), chart=True)["1y"]["support_levels"] == []


@pytest.mark.parametrize("side", ["low", "high"])
def test_multi_level_one_percent_boundary_is_inclusive(side):
    data = bars([9 if side == "high" else 12]*16)
    for index, value in [(4, 10.1), (9, 10.201)]:
        setattr(data[index], side, value)
    levels = support_resistance(data, adjusted=False, chart=True)["1y"]
    zone, = levels["support_levels" if side == "low" else "resistance_levels"]
    assert zone["price"] == 10.201 and zone["touches"] == 2


@pytest.mark.parametrize("adjusted", [True, False])
@pytest.mark.parametrize("direction,field", [(1, "support_levels"), (-1, "resistance_levels")])
def test_chart_strength_counts_independent_reactions_not_price_or_touch_count(adjusted, direction, field):
    def zone(indices, move, length=66):
        values = [100 + direction*move] * length
        for index in indices:
            values[index] = 100
        return support_resistance(bars(values), chart=True, adjusted=adjusted)["1y"][field][0]

    strong = zone([25,35,45], 2)
    assert (strong["strength"], strong["tests"], strong["reactions"]) == ("strong",3,3)
    assert strong["last_reaction"] == (date.today()-timedelta(days=20)).isoformat()
    assert zone([25,35],2)["strength"] == "tested"
    assert zone([25,35,45],1.99)["strength"] == "weak"
    assert zone([25],5)["strength"] == "unproven"
    assert zone([25,29,34],5)["tests"] == 1
    assert zone([25,35,61],5)["tests"] == 2
    assert zone([25,35,45],5,109)["strength"] == "strong"
    assert zone([25,35,45],5,110)["strength"] == "unproven"


@pytest.mark.parametrize("disruption", ["break", "gap", "invalid", "split"])
def test_chart_strength_resets_when_prior_tests_are_no_longer_comparable(disruption):
    data = bars([103]*60)
    for i in [5,20,35,51]:
        data[i] = Ohlcv(data[i].date,100,100,100,100,100,50)
    if disruption == "break":
        data[43].low = data[43].close = data[43].adjusted_close = 97
    if disruption == "gap":
        for row in data[:43]:
            row.date -= timedelta(days=8)
    if disruption == "invalid":
        data[43].close = data[43].adjusted_close = 0
    if disruption == "split":
        for row in data[:43]:
            row.adjusted_close /= 2
    report = support_resistance(data, chart=True, adjusted=False)["1y"]
    level = next(l for l in report["support_levels"] if l["price"] == 100)
    assert level["tests"] == level["reactions"] == 1
    assert level["strength"] == "unproven"
    assert level["touches"] == 4


@pytest.mark.parametrize("tests,reactions,expected", [
    (3, 2, "tested"), (4, 3, "strong"), (6, 4, "strong"), (5, 3, "weak"), (12, 3, "weak"),
])
def test_chart_strength_requires_consistent_reactions(tests, reactions, expected):
    values = [101] * (tests * 10)
    for i in range(tests):
        values[10*i + 3] = 100
        if i >= tests - reactions:
            values[10*i + 8] = 102
    level = support_resistance(bars(values), chart=True)["1y"]["support"]
    assert (level["tests"], level["reactions"], level["strength"]) == (tests, reactions, expected)
