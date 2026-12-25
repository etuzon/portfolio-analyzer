"""Independent daily price paths and visible, opt-in chart evidence."""

import base64
import json
from datetime import date

import pytest
from test_account_cash_update_qa import browser_wait
from test_chart_toolbar_layout import ready
from test_native_account_history_qa import chromium
from test_security_plot import OPEN_CHART
from test_technical_analysis import sessions

from app import technical_analysis as ta
from app.chart_formations import chart_formations
from app.technical_patterns import RULES, indicators, pattern_events

END = date(2026, 12, 23)


def bars(closes, spread=1):
    return [(c - 0.25, c + spread, c - spread, c) for c in closes]


def mirror(values):
    return [(200 - o, 200 - l, 200 - h, 200 - c) for o, h, l, c in values]


def history(values):
    return [
        dict(date=day.isoformat(), open=o, high=h, low=l, close=c, volume=500, segment=1, dividend=0)
        for day, (o, h, l, c) in zip(sessions(END, len(values)), values)
    ]


def report(monkeypatch, rows):
    monkeypatch.setattr(ta, "completed_session", lambda _: END)
    monkeypatch.setattr(ta, "_history", lambda *_: ("yahoo_finance", "NYSE", [rows], set(), []))
    return ta.analyze(None, "ABC", "NYSE")


SHOULDERS = bars([94, 96, 98, 100, 98, 96, 94, 97, 102, 106, 102, 98, 95, 96, 98, 100, 98, 97, 94])
DOUBLE = bars([94, 96, 98, 100, 98, 96, 94, 96, 98, 100, 98, 97, 92])
TRIANGLE = bars([94, 96, 98, 100, 97, 93, 90, 94, 97, 100, 98, 96, 94, 97, 100, 102])

WEDGE = bars([94, 96, 98, 100, 97, 94, 90, 95, 99, 103, 101, 99, 97, 100, 101, 98])

FLAG = bars([100, 102, 104, 106, 108, 110, 109.5, 109, 108.5, 108, 107.5, 111], 0.5)

HAMMER = bars([105, 103, 101]) + [(99, 101, 96, 100), (100, 103, 99, 102)]
ENGULF = [(104, 105, 100, 101), (100, 106, 99, 105)]


SHOOTING = bars([97, 98, 99]) + [(100, 103, 99.5, 101), (100, 101, 98, 99)]
HANGING = bars([97, 98, 99]) + [(100, 101.5, 98, 101), (100, 101, 96, 97)]
STAR = bars([110, 108, 106]) + [(106, 107, 99, 100), (98, 99, 97, 98.25), (99, 105, 98.5, 104)]

SOLDIERS = bars([106, 104, 102]) + [(100, 103.5, 99.5, 103), (102, 105.5, 101.5, 105), (104, 107.5, 103.5, 107)]

# Inputs, near miss, signed direction, boundary on last day, number of guides.
CASES = {
    "three_black_crows": (mirror(SOLDIERS), mirror(SOLDIERS[:-1] + [(105, 108, 104.5, 108)]), "down", 95, 0),
    "three_white_soldiers": (SOLDIERS, SOLDIERS[:-1] + [(105, 108, 104.5, 108)], "up", 105, 0),
    "evening_star": (mirror(STAR), mirror(STAR[:-1] + [(99, 104, 98.5, 103)]), "down", 97, 0),
    "morning_star": (STAR, STAR[:-1] + [(99, 104, 98.5, 103)], "up", 103, 0),
    "hanging_man": (HANGING, HANGING[:-1] + [(100, 101, 96, 98)], "down", 98, 0),
    "shooting_star": (SHOOTING, SHOOTING[:-1] + [(100, 101, 98, 99.5)], "down", 99.5, 0),
    "doji": ([(100, 101, 99, 100.2)], [(100, 101, 99, 100.21)], "neutral", None, 0),
    "engulfing_down": (mirror(ENGULF), mirror(ENGULF[:-1] + [(100, 106, 99, 104)]), "down", 96, 0),
    "engulfing_up": (ENGULF, ENGULF[:-1] + [(100, 106, 99, 104)], "up", 104, 0),
    "hammer": (HAMMER, HAMMER[:-1] + [(100, 103, 99, 101)], "up", 101, 0),
    "bear_flag": (mirror(FLAG), mirror(FLAG[:-1] + [(107, 111, 106, 107.5)]), "down", 92.5, 2),
    "bull_flag": (FLAG, FLAG[:-1] + [(107, 111, 106, 107.5)], "up", 107.5, 2),
    "falling_wedge": (mirror(WEDGE), mirror(WEDGE[:-1] + [(100, 102, 97, 99.5)]), "up", 100.5, 2),
    "rising_wedge": (WEDGE, WEDGE[:-1] + [(100, 102, 97, 99.5)], "down", 99.5, 2),
    "descending_triangle": (mirror(TRIANGLE), mirror(TRIANGLE[:-1] + [(100, 103, 99, 101)]), "down", 99, 2),
    "ascending_triangle": (TRIANGLE, TRIANGLE[:-1] + [(100, 103, 99, 101)], "up", 101, 2),
    "double_bottom": (mirror(DOUBLE), mirror(DOUBLE[:-1] + [(94, 95, 92, 93)]), "up", 107, 1),
    "double_top": (DOUBLE, DOUBLE[:-1] + [(94, 95, 92, 93)], "down", 93, 1),
    "inverse_head_shoulders": (mirror(SHOULDERS), mirror(SHOULDERS[:-1] + [(96, 97, 93, 95)]), "up", 105, 1),
    "head_shoulders": (SHOULDERS, SHOULDERS[:-1] + [(96, 97, 93, 95)], "down", 95, 1),
}


@pytest.mark.parametrize("rule", CASES)
def test_daily_fixture(rule, monkeypatch):
    raw, miss, direction, level, guides = CASES[rule]
    rows = history(raw)

    def signals(data):
        markers = pattern_events(indicators(data), chart=True) if rule in RULES else chart_formations(data)
        return [
            m for m in markers if m["rule"] == rule and (m.get("confirmed_on") or m["status"] == "observed")
        ]

    events = signals(rows)
    assert len(events) == 1
    event = events[0]
    assert event["date"] == END.isoformat()
    if direction == "neutral":
        assert event["status"] == "observed" and event["confirmed_on"] is None
    else:
        assert event["confirmed_on"] == END.isoformat()
    assert event["direction"] == direction and event["level"] == pytest.approx(level)
    assert len(event["shape"]["guides"]) == guides
    for n in range(1, len(rows)):
        assert not signals(rows[:n])
    assert not signals(history(miss))
    if len(raw) > 1:
        assert not signals(rows[len(rows) // 2 :])
    result = report(monkeypatch, rows)
    assert event in result["markers"]
    assert not any(m.get("shape") for m in ta.analyze(None, "ABC", "NYSE", summary=True)["markers"])
    alerts = ta.technical_alerts(None, "ABC", "NYSE")
    if rule in RULES:
        assert alerts[f"technical_{rule}"] == 1
    else:
        assert f"technical_{rule}" not in alerts


@pytest.mark.parametrize("rule", CASES)
def test_drawing(rule, tmp_path, chromium, monkeypatch):
    command, ev = ready(tmp_path, chromium, 1160, "en")
    raw, _, _, _, guides = CASES[rule]
    rows = history(raw)
    technical = report(monkeypatch, rows)
    ev(
        OPEN_CHART.replace("EXAMPLE", "ABC")
        + "qa.data="
        + json.dumps(technical)
        + """
       ;state.securityHistory=qa.data.series;state.securityChartMaWindows=[];state.securityChartLevelPeriods=[];
       qa.loads=0;api=async()=>{qa.loads++;return qa.data};
       renderSecurityChart();$('technicalToggle').click();
       qa.layer=document.querySelector('#technicalLayers input[value=patterns]');
       qa.pick=()=>document.querySelector('[data-formation]');
       qa.settle=()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))));
    """
    )
    browser_wait(ev, "!$('technicalSummary').hidden")
    assert ev("!qa.layer.checked && !qa.pick() && $('formationTools').hidden")
    ev("qa.layer.click();$('technicalDone').click();qa.settle()")
    ev(
        """(()=>{const choice=$('formationChoice');
       choice.value=[...choice.options].find(o=>o.value.startsWith('RULE|')).value;
       choice.dispatchEvent(new Event('change',{bubbles:true}));
       $('formationTools').scrollIntoView({block:'start'})})();qa.settle()""".replace("RULE", rule)
    )
    assert ev("qa.pick()?.dataset.formation") == rule
    assert ev("!!qa.pick().querySelector('[data-pattern-outline]')")
    assert ev("qa.pick().querySelectorAll('[data-pattern-guide]').length") == guides
    assert ev("$('formationChoice').value===$('technicalMarker').value && !$('formationTools').hidden")
    assert ev("!qa.pick().innerHTML.includes('NaN') && !$('formationNote').textContent")
    (tmp_path / f"{rule}.png").write_bytes(
        base64.b64decode(command("Page.captureScreenshot", {"format": "png"})["data"])
    )
    ev("document.querySelector('[data-security-chart-mode=line]').click()")
    assert ev("!!qa.pick().querySelector('[data-pattern-span]') && !!$('formationNote').textContent")
    ev("$('technicalToggle').click();qa.layer.click()")
    assert ev("!qa.pick() && $('formationTools').hidden && qa.loads===1")
    assert ev("qa.errors") == []


def test_flag_rejects_detached_channel_and_deep_retracement():
    for offset in (6, -4):
        changed = [tuple(value + offset for value in bar) for bar in FLAG[6:-1]]
        assert not any(
            e["rule"] == "bull_flag" for e in chart_formations(history(FLAG[:6] + changed + FLAG[-1:]))
        )


@pytest.mark.parametrize("width,lang", [(390, "he"), (1440, "en")])
def test_mixed_formations_focus_and_zoom(tmp_path, chromium, monkeypatch, width, lang):
    command, ev = ready(tmp_path, chromium, width, lang)
    rows = history(bars([92] * 225) + SHOULDERS + bars([94] * 10) + STAR + ENGULF)
    rows[-4]["dividend"] = 0.35
    data = report(monkeypatch, rows)
    ev(
        OPEN_CHART.replace("EXAMPLE", "ABC")
        + "qa.data="
        + json.dumps(data)
        + """
       ;state.securityHistory=qa.data.series.map(p=>({...p}));state.securityChartLevelPeriods=[];
       api=async()=>qa.data;renderSecurityChart();$('technicalToggle').click();
       qa.layer=document.querySelector('#technicalLayers input[value=patterns]');
       qa.selectRule=key=>{
         const select=$('formationChoice');
         select.value=[...select.options].find(o=>o.value.startsWith(key+'|')).value;
         select.dispatchEvent(new Event('change',{bubbles:true}));
       };
       qa.outline=()=>qa.plot.querySelector('[data-pattern-outline]');
       qa.settle=()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))));
    """
    )
    browser_wait(ev, "!$('technicalSummary').hidden")
    ev("qa.layer.focus()")
    counts = ev("qa.svg().querySelectorAll('.price-candle').length")
    for kind in ("keyDown", "keyUp"):
        command(
            "Input.dispatchKeyEvent", {"type": kind, "key": " ", "code": "Space", "windowsVirtualKeyCode": 32}
        )
    assert ev("qa.layer.checked && document.activeElement===qa.layer")
    assert ev("qa.svg().querySelectorAll('.price-candle').length") == counts
    assert ev("[...$('formationChoice').options].filter(o=>o.value).length>=3")
    ev("qa.selectRule('morning_star')")
    assert ev("$('technicalEvidence').innerText.includes(formatDate(qa.data.series.at(-4).date))")
    ev("qa.selectRule('head_shoulders');$('technicalDone').click();qa.settle()")
    assert ev("!qa.outline() && !!qa.plot.querySelector('[data-pattern-span]')")
    ev("$('formationZoom').click();$('formationTools').scrollIntoView({block:'start'});qa.settle()")
    assert ev("!!qa.outline() && $('formationChoice').value.startsWith('head_shoulders|')")
    assert ev(
        "['technicalControls','formationTools','technicalResults'].every(id=>$(id).scrollWidth <= $(id).clientWidth+1)"
    )
    assert ev("$('formationChoice').selectedOptions[0].textContent.includes(t('Head and Shoulders'))")
    assert ev("qa.plot.querySelectorAll('[data-pattern-guide]').length===1")
    (tmp_path / f"focus-{lang}.png").write_bytes(
        base64.b64decode(command("Page.captureScreenshot", {"format": "png"})["data"])
    )
    ev("state.securityHistory[231].low-=1;renderSecurityChart()")
    assert ev("!qa.outline() && !!qa.plot.querySelector('[data-pattern-span]')")
    ev("setSecurityChartZoom(5,55)")
    assert ev("!qa.outline() && $('formationChoice').hidden && !!$('formationNote').textContent")
    ev("resetSecurityChartZoom();$('technicalToggle').click();qa.layer.click()")
    assert ev("$('formationTools').hidden && !qa.plot.querySelector('[data-formation]')")
    assert ev("qa.errors") == []


@pytest.mark.parametrize("reverse", [False, True])
def test_shoulders_require_first_break_after_pivot(reverse):
    raw = SHOULDERS.copy()
    raw[14] = (94.4, 97, 94.05, 94.2)
    events = chart_formations(history(mirror(raw) if reverse else raw))
    assert not any(e["rule"].endswith("head_shoulders") for e in events)


@pytest.mark.parametrize("reverse", [False, True])
def test_repeated_ceiling_or_floor_gives_one_break(reverse):
    raw = bars([94, 96, 98, 100, 97, 93, 90, 94, 97, 100, 98, 96, 94, 97, 99, 100, 98, 97.5, 102])
    rows = history(mirror(raw) if reverse else raw)
    matches = [e for e in chart_formations(rows) if e["rule"].endswith("_triangle")]
    assert [e["anchor"] for e in matches] == [rows[15]["date"]]


@pytest.mark.parametrize("reverse", [False, True])
def test_wedge_break_already_invalid(reverse):
    raw = bars([94, 96, 98, 100, 97, 94, 90, 95, 99, 103, 101, 99, 97, 100, 101, 102, 102, 103, 104, 104.1])
    events = chart_formations(history(mirror(raw) if reverse else raw))
    assert not any(e["rule"].endswith("_wedge") for e in events)


@pytest.mark.parametrize("reverse", [False, True])
def test_flag_requires_pole_extreme_and_valid_break(reverse):
    closes = [100, 102, 104, 106, 108, 110, 109.5, 109, 108.5, 108, 107.5, 107.2]
    for raw in ([(c - 0.01, c + 0.05, c - 0.05, c) for c in closes], FLAG[:4] + bars([120], 0.5) + FLAG[5:]):
        events = chart_formations(history(mirror(raw) if reverse else raw))
        assert not any(e["rule"].endswith("_flag") for e in events)


def test_separate_shooting_stars_can_confirm_on_the_same_session():
    raw = bars([97, 98, 99]) + [(100, 103, 99.5, 101), (101, 104, 100.5, 102), (99, 100, 97, 98)]
    rows = history(raw)
    stars = [e for e in chart_formations(rows) if e["rule"] == "shooting_star"]
    assert [e["anchor"] for e in stars] == [rows[3]["date"], rows[4]["date"]]
    assert all(e["confirmed_on"] == rows[-1]["date"] for e in stars)
