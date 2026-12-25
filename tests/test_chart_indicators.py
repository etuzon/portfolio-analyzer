"""Daily indicator contract and interaction tests in the isolated chart shell."""
import base64
import json
import math
import statistics
from datetime import date

import pytest
from test_account_cash_update_qa import browser_wait, enter
from test_chart_toolbar_layout import ready
from test_native_account_history_qa import chromium
from test_security_plot import OPEN_CHART
from test_technical_analysis import alpha, candle
from test_technical_chart import SETUP

from app import technical_analysis as ta
from app.main import _security_history_response
from app.models import Ohlcv
from app.technical_patterns import chart_trends


@pytest.mark.parametrize("last,rule,short,long", [
    (110, "golden_cross", 100.20, 100.05),
    (90, "death_cross", 99.80, 99.95),
])
def test_crossover_needs_two_complete_averages(last, rule, short, long):
    raw = [candle(i) for i in range(200)]
    series, events = chart_trends(raw + [candle(200, last), candle(201, 200-last)])
    assert series[48]["sma50"] is None and series[49]["sma50"] == 100
    assert series[198]["sma200"] is None and series[199]["sma200"] == 100
    assert (series[200]["sma50"], series[200]["sma200"]) == (short, long)
    assert series[201]["sma50"] == series[201]["sma200"] == 100
    assert [(e["date"], e["rule"], e["status"]) for e in events] == [(series[200]["date"], rule, "observed")]
    assert "sma50" not in raw[100]
    assert chart_trends(raw[1:] + [candle(200, last)])[1] == []


def test_crossover_is_chart_only_and_restarts_at_split(monkeypatch):
    end = date(2026, 12, 23)
    hub, cache = alpha(end, 202)
    monkeypatch.setattr(ta, "completed_session", lambda _: end)
    result = ta.analyze(hub, "ABC", "NYSE")
    assert "golden_cross" in {e["rule"] for e in result["markers"]}
    assert "technical_golden_cross" not in ta.technical_alerts(hub, "ABC", "NYSE")
    summary = ta.analyze(hub, "ABC", "NYSE", summary=True)
    assert "sma200" not in summary["series"][-1]
    assert "golden_cross" not in {e["rule"] for e in summary["markers"]}
    daily = cache["av:prices:ABC"]["Time Series (Daily)"]
    daily[sorted(daily)[-2]]["8. split coefficient"] = "2"
    result = ta.analyze(hub, "ABC", "NYSE")
    assert result["action_dates"] == [sorted(daily)[-2]]
    assert "action_dates" not in summary
    assert result["series"][-1]["sma50"] is None
    assert not any(e["rule"].endswith("_cross") for e in result["markers"])


def history(monkeypatch):
    end = date(2026, 12, 23)
    monkeypatch.setattr(ta, "completed_session", lambda _: end)
    hub, cache = alpha(end, 490)
    daily = cache["av:prices:ABC"]["Time Series (Daily)"]
    for i, row in enumerate(daily.values()):
        close = round(106 + 9*math.sin(i/31) + 2.1*math.sin(i/5) + math.sin(i/1.7) + 0.65*math.sin(5*i), 2)
        row.update({"1. open": str(close-.2), "2. high": str(close+.9), "3. low": str(close-.8),
                    "4. close": str(close), "5. adjusted close": str(close),
                    "6. volume": str(10000 + round(3500*math.sin(i*1.2) + 1500*math.cos(i/7)))})
    technical = ta.analyze(hub, "ABC", "NYSE")
    bars = [Ohlcv(date.fromisoformat(b["date"]), b["open"], b["high"], b["low"],
                  b["close"], b["close"], b["volume"]) for b in technical["series"][-250:]]
    return technical, _security_history_response("ABC", "NYSE", "1y", "test", bars)


@pytest.mark.parametrize("width,height,language", [(1440, 1050, "en"), (390, 844, "he"), (320, 710, "en")])
def test_indicators_with_verified_daily_history(tmp_path, chromium, monkeypatch, width, height, language):
    command, evaluate = ready(tmp_path, chromium, width, language)
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "mobile": width < 640,
                                                 "deviceScaleFactor": 1})
    technical, prices = history(monkeypatch)
    evaluate(OPEN_CHART.replace("EXAMPLE", "ABC").replace("NASDAQ", "NYSE"))
    evaluate("qa.report=" + json.dumps(technical) + ";state.securityHistoryMeta=" + json.dumps(prices) + """
      ;state.securityHistory=state.securityHistoryMeta.points;state.securityChartMaWindows=[];
      state.securityChartMode='line';renderSecurityChart();
      qa.settle=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true)))));
      qa.indicator=key=>document.querySelector('#technicalLayers input[value="'+key+'"]');
      api=async()=>qa.report;
      $('expandSecurityChart').click();$('technicalToggle').click();
    """)
    browser_wait(evaluate, "!$('technicalSummary').hidden")
    def capture(name):
        evaluate("qa.settle()")
        (tmp_path / f"{width}-{language}-{name}.png").write_bytes(
            base64.b64decode(command("Page.captureScreenshot", {"format": "png"})["data"]))
    evaluate("for (const key of ['markers','sma50','sma200','rsi','macd']) qa.indicator(key).click()")
    capture("menu")
    evaluate("$('technicalDone').click()")
    capture("chart")
    assert evaluate("$('technicalLayers').hidden && document.activeElement.id==='technicalToggle'")
    assert evaluate("!!qa.plot.querySelector('path[stroke=\"#ff98bd\"]') && !!qa.plot.querySelector('path[stroke=\"#c6a0ff\"]')")
    assert evaluate("""[...document.querySelectorAll('#technicalLayers,#technicalControls,#technicalResults,#technicalSummary,#expandedChart')]
      .every(el=>el.scrollWidth<=el.clientWidth+1)""")
    assert evaluate("""[...document.querySelectorAll('.technical-indicator svg')].every(svg=>
      Math.abs(svg.getBoundingClientRect().left-qa.svg().getBoundingClientRect().left)<1 &&
      Math.abs(svg.getBoundingClientRect().width-qa.svg().getBoundingClientRect().width)<1)""")
    evaluate("qa.svg().focus({preventScroll:true});qa.keys('ArrowLeft',true);qa.keys('ArrowLeft',true)")
    assert evaluate("""[...document.querySelectorAll('[data-indicator-date]')].every(el=>
        el.textContent===formatDate(state.securityHistory.at(-2).date) && qa.read().includes(el.textContent)
        && $('technicalSummary').innerText.includes(el.textContent))""")
    assert evaluate("document.querySelectorAll('.technical-indicator-cursor').length") == 2
    evaluate("$('technicalIndicators').scrollIntoView({block:'end'});qa.settle()")
    capture("panels")
    evaluate("setSecurityChartZoom(40,100,250);qa.settle()")
    assert evaluate("$('technicalSummary').innerText.includes(formatDate(state.securityHistory[100].date))")
    evaluate("$('technicalToggle').click();$('technicalOff').click()")
    assert evaluate("$('technicalResults').hidden && $('technicalControls').hidden && !qa.plot.querySelector('[data-technical-marker]')")
    assert evaluate("qa.errors") == []


def test_indicator_date_missing_precision_and_saved_layers(tmp_path, chromium):
    command, evaluate = ready(tmp_path, chromium, 1376, "en")
    evaluate(OPEN_CHART + SETUP + """
      qa.technicalMode='ok';
      const makeReport=qa.syntheticTechnical;
      qa.syntheticTechnical=(...args)=>{
        const report=makeReport(...args);
        for (const row of report.series) { row.upper=row.close+2; row.lower=row.close-2; }
        report.series.splice(-2,1);
        Object.assign(report.series.at(-1),{sma50:101.745,sma200:100.995,
          macd:0.06999999999997897,signal:0.069999999999979});
        Object.assign(report.series.at(-2),{sma50:101.745,sma200:100.995,
          macd:0.0699999,signal:0.07});
        return report;
      };
      qa.switch=key=>document.querySelector('#technicalLayers input[value="'+key+'"]');
      qa.summary=()=>$('technicalSummary').innerText;
      qa.nextOwner=id=>{state.auth.user.id=id;state.securityDetail={...state.securityDetail};renderSecurityChart()};
      new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>{$('technicalToggle').focus();done(true)})))
    """)
    assert evaluate("document.activeElement.id") == "technicalToggle"
    enter(command)
    assert evaluate("qa.technicalCalls.length") == 1, evaluate("[$('technicalStatus').innerText,qa.errors]")
    browser_wait(evaluate, "!$('technicalSummary').hidden")
    evaluate("for(const k of ['rsi','macd','atr','volume','bands'])qa.switch(k).click()")
    assert evaluate("qa.summary().includes('At signal') && !qa.summary().includes('disagree')")
    assert evaluate("document.querySelectorAll('#technicalIndicators figure').length") == 4
    assert evaluate("qa.svg().querySelectorAll('path[stroke=\"#fdbb65\"]').length") == 2
    evaluate("qa.switch('volume').focus()")
    command("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    command("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    assert evaluate("$('technicalLayers').hidden && document.activeElement.id==='technicalToggle' && !$('technicalResults').hidden")
    evaluate("qa.svg().focus();qa.keys('ArrowLeft',true);qa.keys('ArrowLeft',true)")
    assert evaluate("qa.summary().includes(formatDate(state.securityHistory.at(-2).date))")
    assert evaluate("[...document.querySelectorAll('[data-indicator-value]')].every(el=>el.textContent===t('N/A'))")
    evaluate("qa.keys('ArrowLeft',true)")
    assert evaluate("qa.summary().includes('Trend and momentum disagree')")
    evaluate("qa.nextOwner('other');$('technicalToggle').click()")
    assert evaluate("!qa.switch('rsi').checked && !qa.switch('bands').checked")
    evaluate("qa.nextOwner('qa-owner');$('technicalToggle').click()")
    assert evaluate("qa.switch('rsi').checked && qa.switch('bands').checked")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("width,language", [(1640, "he"), (390, "en")])
def test_panel_lines_across_closed_dates(tmp_path, chromium, monkeypatch, width, language):
    command, evaluate = ready(tmp_path, chromium, width, language)
    report, prices = history(monkeypatch)
    # The main chart also contains locally saved single prices on a US holiday
    # and two weekends. The technical report has only verified sessions.
    points = [p for p in prices["points"] if "2026-06-22" <= p["date"] <= "2026-08-07"]
    closed = ["2026-07-03", "2026-07-18", "2026-07-19", "2026-07-25", "2026-07-26"]
    points.extend({"date": day, "price": 100} for day in closed)
    points.sort(key=lambda p: p["date"])
    dates = [p["date"] for p in points]
    assert {r["date"] for r in report["series"]}.isdisjoint(closed)
    evaluate(OPEN_CHART + "qa.report=" + json.dumps(report) + ";state.securityHistory=" + json.dumps(points) + """
      ;api=async()=>qa.report;
      qa.panels=$('technicalIndicators');
      qa.paths=()=>[...qa.panels.querySelectorAll('svg path[stroke]')].map(p=>p.getAttribute('d'));
      qa.runs=()=>qa.paths().map(d=>d.split('M').length-1);
      qa.settle=()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))));
      renderSecurityChart();$('expandSecurityChart').click();$('technicalToggle').click();
    """)
    browser_wait(evaluate, "!$('technicalSummary').hidden")
    evaluate("""
      for(const k of ['rsi','macd','atr','volume'])document.querySelector('#technicalLayers input[value='+k+']').click();
      $('technicalDone').click();qa.panels.scrollIntoView({block:'center'});qa.settle()
    """)
    clip = evaluate("""(()=>{const {x,y,width,height}=qa.panels.getBoundingClientRect();
      return {x,y,width,height,scale:1}})()""")
    (tmp_path / f"panels-{language}.png").write_bytes(
        base64.b64decode(command("Page.captureScreenshot", {"format": "png", "clip": clip})["data"]))
    assert evaluate("qa.runs()") == [1] * 5
    # Each path keeps exactly one vertex per real observation, at its chart x.
    sessions = [i for i, day in enumerate(dates) if day not in closed]
    xs = evaluate("qa.paths().map(d=>[...d.matchAll(/[ML]([\\d.]+)/g)].map(m=>Number(m[1])))")
    for line in xs:
        slot = (line[-1] - line[0]) / (len(dates) - 1)
        assert line == pytest.approx([line[0] + i * slot for i in sessions], abs=.02)
    for day in closed:
        evaluate(f"qa.plot.inspectSession({dates.index(day)})")
        assert evaluate(f"[...qa.panels.querySelectorAll('[data-indicator-date]')].every(el=>el.textContent===formatDate('{day}'))")
        assert evaluate("[...qa.panels.querySelectorAll('[data-indicator-value]')].every(el=>el.textContent===t('N/A'))")
    evaluate("document.querySelector('[data-security-chart-mode=line]').click();setSecurityChartZoom(12,32);qa.settle()")
    assert evaluate("qa.runs()") == [1] * 5
    assert evaluate("qa.errors") == []


def test_panel_lines_keep_real_breaks(tmp_path, chromium, monkeypatch):
    _, evaluate = ready(tmp_path, chromium, 1350, "en")
    report, prices = history(monkeypatch)
    rows = {row["date"]: row for row in report["series"]}
    points = prices["points"]
    # Provider-only dates have no chart slot. The provider still has full
    # coverage there, so they should not introduce an extra drawing break.
    points = [p for p in points if p["date"] not in ("2026-09-22", "2026-10-08")]
    # A genuinely missing reading on a provider-only date still breaks its line.
    rows["2026-10-08"]["atr14"] = None
    # A missing provider session starts a new verified segment. An explicit
    # chart break on a weekend must carry through to the next plotted sample.
    del rows["2026-07-10"]
    for day, row in rows.items():
        if day > "2026-07-10":
            row["segment"] += 1
    report["series"] = list(rows.values())
    points.append({"date": "2026-07-18", "price": 80, "break_before": True})
    points.append({"date": "2026-07-19", "price": 80})
    rows["2026-07-24"]["relative_volume"] = None
    rows["2026-08-04"]["signal"] = None
    evaluate(OPEN_CHART + "qa.report=" + json.dumps(report) + ";state.securityHistory=" + json.dumps(points) + """
      ;api=async()=>qa.report;renderSecurityChart();$('technicalToggle').click()
    """)
    browser_wait(evaluate, "!$('technicalSummary').hidden")
    evaluate("for(const k of ['rsi','macd','atr','volume'])document.querySelector('#technicalLayers input[value='+k+']').click()")
    assert evaluate("""[...$('technicalIndicators').querySelectorAll('svg path[stroke]')]
      .map(p=>p.getAttribute('d').split('M').length-1)""") == [3, 3, 4, 4, 4]
    assert evaluate("qa.errors") == []


def test_first_tap_on_indicator_moves_all_inspectors(tmp_path, chromium):
    command, evaluate = ready(tmp_path, chromium, 390, "he")
    command("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "mobile": True, "deviceScaleFactor": 1})
    command("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 1})
    evaluate(OPEN_CHART + SETUP + """
      qa.technicalMode='ok';$('expandSecurityChart').click();$('technicalToggle').click()
    """)
    browser_wait(evaluate, "!$('technicalSummary').hidden")
    evaluate("""
      for(const key of ['rsi','macd'])document.querySelector('#technicalLayers input[value="'+key+'"]').click();
      $('technicalDone').click();
      qa.settle=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true)))));
      qa.settle()
    """)
    evaluate("""qa.svg().focus({preventScroll:true});qa.rsi=$('technicalIndicators').querySelector('svg');
      qa.rsi.scrollIntoView({block:'center'});qa.settle()""")
    x, y = evaluate("""(()=>{const r=qa.rsi.getBoundingClientRect();
      const b=qa.svg().querySelector('[data-security-chart-hitbox]').getBoundingClientRect();
      return [b.left+b.width*0.502, r.top+r.height/2]})()""")
    command("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    command("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    evaluate("qa.settle()")
    assert evaluate("""[...document.querySelectorAll('[data-indicator-date]')].every(el=>
      el.textContent===formatDate(state.securityHistory[120].date) && qa.read().includes(el.textContent)
      && $('technicalSummary').innerText.includes(el.textContent))""")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("touch", [False, True])
@pytest.mark.parametrize("target", ["rsi", "price"])
def test_indicator_selection_survives_expanded_chart_refit(tmp_path, chromium, touch, target):
    command, evaluate = ready(tmp_path, chromium, 1440, "en")
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    evaluate(OPEN_CHART + SETUP + """
      qa.technicalMode='ok';$('expandSecurityChart').click();$('technicalToggle').click();
      qa.waitFrames=()=>new Promise(resolve=>{
        let frames=8;
        function step(){if(--frames) requestAnimationFrame(step); else resolve(true)}
        requestAnimationFrame(step)
      });
    """)
    browser_wait(evaluate, "!$('technicalSummary').hidden")
    evaluate("""document.querySelector('#technicalLayers input[value=rsi]').click();
      setSecurityChartZoom(110,130,240,{focusChart:true});qa.waitFrames()""")
    evaluate("""qa.svg().focus();qa.rsi=$('technicalIndicators').querySelector('svg');
      qa.rsi.scrollIntoView({block:'center'});qa.waitFrames()""")
    evaluate("qa.target=" + json.dumps(target))
    position = evaluate("""(()=>{
      const r=qa.rsi.getBoundingClientRect(), hit=qa.svg().querySelector('[data-security-chart-hitbox]').getBoundingClientRect();
      return {x:hit.left+hit.width/2, y:qa.target==='rsi' ? r.top+r.height/2 : hit.top+hit.height/2};
    })()""")
    assert evaluate("!$('technicalLayers').hidden")
    if touch:
        command("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 1})
        command("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [position]})
        command("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    else:
        command("Input.dispatchMouseEvent", {"type": "mouseMoved", **position})
        for event in ("mousePressed", "mouseReleased"):
            command("Input.dispatchMouseEvent", {"type": event, "button": "left", "clickCount": 1, **position})
    evaluate("qa.waitFrames()")
    assert evaluate("$('technicalLayers').hidden")
    assert evaluate("""(()=>{
      const expected=formatDate(state.securityHistory[120].date);
      return qa.read().includes(expected) && $('technicalSummary').innerText.includes(expected)
        && document.querySelector('[data-indicator-date]').textContent===expected;
    })()""")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("width,language", [(1560, "he"), (390, "en")])
def test_price_overlays_follow_daily_chart_closes(tmp_path, chromium, monkeypatch, width, language):
    command, evaluate = ready(tmp_path, chromium, width, language)
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 920, "mobile": width < 640,
                                                 "deviceScaleFactor": 1})
    technical, prices = history(monkeypatch)
    # The strict feed rejects some candles, has a shorter span, and restarts
    # its own indicators. All daily chart prices remain available.
    technical["series"] = [row for i, row in enumerate(technical["series"][-230:-4]) if i not in (90, 145)]
    for i, row in enumerate(technical["series"]):
        row["segment"] = i // 60
    for i, row in enumerate(prices["points"]):
        if i < 80 or i % 13 in (0, 1, 3, 4, 5):
            row["adjusted_close"] = round(row["close"] * .985, 4)
        if i % 3:
            row["high"] += .0001
    evaluate(OPEN_CHART.replace("EXAMPLE", "ABC").replace("NASDAQ", "NYSE"))
    evaluate("qa.report=" + json.dumps(technical) + ";state.securityHistoryMeta=" + json.dumps(prices) + """
      ;const draw = SecurityPlot.render;
      SecurityPlot.render = args => { qa.drawn = args; return draw(args); };
      state.securityHistory=state.securityHistoryMeta.points;state.securityChartMaWindows=['30'];
      state.securityChartMode='line';renderSecurityChart();
      qa.settle=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true)))));
      qa.indicator=key=>document.querySelector('#technicalLayers input[value="'+key+'"]');
      api=async()=>qa.report;
      $('expandSecurityChart').click();$('technicalToggle').click();
    """)
    browser_wait(evaluate, "!$('technicalSummary').hidden")
    evaluate("for(const k of ['markers','sma50','bands'])qa.indicator(k).click();$('technicalDone').click()")
    for mode in ("line", "candles"):
        evaluate(f"document.querySelector('[data-security-chart-mode={mode}]').click();qa.settle()")
        (tmp_path / f"{width}-{language}-{mode}.png").write_bytes(
            base64.b64decode(command("Page.captureScreenshot", {"format": "png"})["data"]))
        assert evaluate("""[...qa.svg().querySelectorAll('path[stroke="#fdbb65"],path[stroke="#ff98bd"],path[stroke="#e5edf9"]')]
            .map(path=>[path.getAttribute('d').split('M').length-1,path.getAttribute('stroke-dasharray')])""") == [[1, "none"]] * 4
        assert evaluate("""qa.svg().querySelectorAll('circle[fill="#fdbb65"],circle[fill="#ff98bd"]').length""") == 0
        closes = [row["adjusted_close" if mode == "line" else "close"] for row in prices["points"]]
        curves = evaluate("""Object.fromEntries(qa.drawn.technical.overlays.map(l=>[l.period,l.series])
            .concat([['30',qa.drawn.maSeries['30']]]))""")
        for key, period in (("upper", 20), ("lower", 20), ("30", 30), ("50", 50)):
            assert [p["index"] for p in curves[key]] == list(range(period - 1, len(closes)))
            for sample in curves[key]:
                end = sample["index"] + 1
                window = closes[end-period:end]
                expected = statistics.mean(window)
                if period == 20:
                    expected += (2 if key == "upper" else -2) * statistics.pstdev(window)
                assert sample["value"] == pytest.approx(expected, abs=1e-9)
        evaluate("setSecurityChartZoom(95,125,250);qa.settle()")
        for layer in evaluate("qa.drawn.technical.overlays"):
            assert layer["series"][0]["index"] == 0
            expected = next(p["value"] for p in curves[str(layer["period"])] if p["index"] == 95)
            assert layer["series"][0]["value"] == pytest.approx(expected)
        evaluate("setSecurityChartZoom(0,249,250);qa.settle()")
    assert evaluate("qa.errors") == []


def test_chart_windows_use_available_closes_across_mismatched_session_dates(tmp_path, chromium):
    _, evaluate = ready(tmp_path, chromium, 1366, "en")
    evaluate(OPEN_CHART + SETUP + """
      const draw = SecurityPlot.render;
      SecurityPlot.render = args => { qa.drawn = args; return draw(args); };
      qa.indices = () => Object.fromEntries(qa.drawn.technical.overlays.map(line=>
        [line.period, line.series.map(p=>p.index)]));
      qa.technicalMode='ok';
      const report=qa.syntheticTechnical;
      qa.syntheticTechnical=(...args)=>{
        const result=report(...args);
        for(const row of result.series) row.segment=1;
        result.series.splice(215,1);
        return result;
      };
      $('technicalToggle').click();
    """)
    browser_wait(evaluate, "!$('technicalSummary').hidden")
    evaluate("""
      state.securityHistoryMeta.overlay_history=state.securityHistory.splice(0,199);
      for(const k of ['sma','sma200','bands'])document.querySelector('#technicalLayers input[value='+k+']').click();
      renderSecurityChart();
    """)
    # All 199 earlier chart closes count, even across an absent provider row.
    indices = evaluate("qa.indices()")
    assert set(indices) == {"10", "30", "200", "upper", "lower"}
    assert all(values == list(range(41)) for values in indices.values())
    assert evaluate("qa.drawn.points.length") == 41
    assert evaluate("Object.keys(qa.drawn.maSeries)") == ["7"]
    evaluate("setSecurityChartZoom(17,30,41)")
    assert all(values == list(range(14)) for values in evaluate("qa.indices()").values())
    assert evaluate("$('technicalLayerNote').hidden")
    # BBDC regression: an extra date in the technical feed used to remove
    # 19 band points and 29 MA30 points while the chart stayed continuous.
    evaluate("state.securityHistory.splice(5,1);setSecurityChartZoom(0,39,40);renderSecurityChart()")
    for mode in ("line", "candles"):
        evaluate(f"document.querySelector('[data-security-chart-mode={mode}]').click()")
        indices = evaluate("qa.indices()")
        assert set(indices) == {"10", "30", "200", "upper", "lower"}
        assert all(values == list(range(40)) for values in indices.values())
        assert evaluate("qa.drawn.maSeries[7].map(p=>p.index)") == list(range(40))
        assert evaluate("""[...qa.svg().querySelectorAll('path[stroke="#fdbb65"],path[stroke="#e5edf9"]')]
            .map(p=>p.getAttribute('d').split('M').length-1)""") == [1, 1, 1]
        closes = evaluate("""[...state.securityHistoryMeta.overlay_history,...state.securityHistory]
            .map(p=>qa.drawn.showCandles?p.close:p.adjusted_close)""")
        for curve in evaluate("qa.drawn.technical.overlays"):
            key = curve["period"]
            n = 20 if key in ("upper", "lower") else key
            for point in curve["series"]:
                stop = 200 + point["index"]
                window = closes[stop-n:stop]
                expected = statistics.mean(window) + {"upper": 2, "lower": -2}.get(key, 0)*statistics.pstdev(window)
                assert point["value"] == pytest.approx(expected, abs=1e-9)
    assert evaluate("qa.errors") == []


def test_toolbar_preserves_prior_history_and_known_breaks_after_indicators_close(tmp_path, chromium):
    _, evaluate = ready(tmp_path, chromium, 390, "he")
    evaluate(OPEN_CHART + SETUP + """
      const draw = SecurityPlot.render;
      SecurityPlot.render = args => { qa.drawn = args; return draw(args); };
      qa.counts = () => Object.fromEntries(Object.entries(qa.drawn.maSeries).map(([p, values])=>[p,values.length]));
      state.securityChartMaWindows=['7','10','15','30'];
      qa.technicalMode='ok';
      const full=qa.syntheticTechnical;
      qa.syntheticTechnical=(...args)=>{
        const report=full(...args);
        report.action_dates = [report.series[180].date];
        report.series.splice(0,80);
        return report;
      };
      $('technicalToggle').click();
    """)
    browser_wait(evaluate, "!$('technicalSummary').hidden")
    evaluate("setSecurityChartZoom(40,49,240)")
    assert evaluate("qa.counts()") == {"7": 10, "10": 10, "15": 10, "30": 10}
    evaluate("setSecurityChartZoom(180,189,240)")
    expected = {"7": 4, "10": 1, "15": 0, "30": 0}
    assert evaluate("qa.counts()") == expected
    # An empty retry must not discard an already observed split.
    evaluate("""qa.syntheticTechnical=()=>({state:'missing',series:[],markers:[]});
        qa.changeTechnical('technicalSide','below')""")
    browser_wait(evaluate, "$('technicalSummary').hidden && !$('technicalRetry').hidden")
    assert evaluate("qa.counts()") == expected
    evaluate("$('technicalOff').click()")
    assert evaluate("$('technicalResults').hidden")
    assert evaluate("qa.counts()") == expected
    evaluate("state.securityDetail={...state.securityDetail,symbol:'OTHER'};renderSecurityChart()")
    assert evaluate("qa.counts()") == {"7": 10, "10": 10, "15": 10, "30": 10}
    assert evaluate("qa.errors") == []


def test_chart_session_calendar_includes_warm_up_and_respects_exchange_holidays():
    # 03/07 is the observed US holiday. 06/07 follows 02/07 without a missing session.
    bars = [Ohlcv(date(2026, 7, day), 99, 101, 98, 100, 100, 10) for day in (2, 6, 8, 10, 13)]
    for market in ("NYSE", "NASDAQ", "US", "TASE"):
        result = _security_history_response("ABC", market, "1m", "test", bars[-2:], bars)
        breaks = [p["date"] for p in result["overlay_history"] + result["points"] if p.get("break_before")]
        assert breaks == ([] if market == "TASE" else ["2026-07-08", "2026-07-10"])


def test_only_explicit_actions_reach_chart_even_with_rejected_candle(monkeypatch):
    end = date(2026, 12, 23)
    monkeypatch.setattr(ta, "completed_session", lambda _: end)
    hub, cache = alpha(end)
    daily = cache["av:prices:ABC"]["Time Series (Daily)"]
    days = sorted(daily)
    daily[days[30]]["7. dividend amount"] = "0.30"
    daily[days[50]]["5. adjusted close"] = "99"
    daily[days[70]]["1. open"] = None
    daily[days[80]].update({"8. split coefficient": "2", "1. open": None})
    result = ta.analyze(hub, "ABC", "NYSE")
    assert result["action_dates"] == [days[80]]
    assert not {days[70], days[80]} & {row["date"] for row in result["series"]}
    assert {"action", "invalid_bar"} <= set(result["reasons"])


def test_chart_overlays_survive_technical_outage_retry_and_empty_feed(tmp_path, chromium):
    _, evaluate = ready(tmp_path, chromium, 390, "he")
    evaluate(OPEN_CHART + SETUP + """
      qa.technicalMode='slow';
      $('technicalToggle').click();
      for(const k of ['bands','sma','sma50','sma200','rsi','levels'])
        document.querySelector('#technicalLayers input[value='+k+']').click();
      qa.curves=()=>[...qa.svg().querySelectorAll('path[stroke="#fdbb65"],path[stroke="#83e8f7"],path[stroke="#e5edf9"],path[stroke="#ff98bd"],path[stroke="#c6a0ff"]')]
        .map(p=>p.getAttribute('d'));
    """)
    paths = evaluate("qa.curves()")
    assert len(paths) == 6 and all(path.count("M") == 1 for path in paths)
    assert evaluate("$('technicalControls').getAttribute('aria-busy')==='true'")
    evaluate("qa.technicalMode='error';qa.changeTechnical('technicalSide','below');qa.resolveTechnical()")
    browser_wait(evaluate, "!$('technicalRetry').hidden")
    assert evaluate("qa.curves()") == paths
    evaluate("""qa.original=qa.syntheticTechnical;
      qa.syntheticTechnical=()=>({state:'missing',series:[],markers:[]});
      qa.technicalMode='ok';$('technicalRetry').click()""")
    browser_wait(evaluate, "$('technicalControls').getAttribute('aria-busy')==='false'")
    assert evaluate("qa.curves()") == paths
    assert evaluate("$('technicalSummary').hidden && !$('technicalIndicators').querySelector('svg')")
    evaluate("qa.syntheticTechnical=qa.original;$('technicalRetry').click()")
    browser_wait(evaluate, "!$('technicalSummary').hidden && $('technicalRetry').hidden")
    assert evaluate("qa.curves().map(d=>d.match(/[ML]/g).length)") == [p.count("L")+1 for p in paths]
    assert evaluate("qa.errors") == []


def test_chart_resets_on_calendar_gaps_invalid_closes_and_splits(tmp_path, chromium):
    _, evaluate = ready(tmp_path, chromium, 1366, "en")
    evaluate(OPEN_CHART + SETUP + """
      const draw = SecurityPlot.render;
      SecurityPlot.render = args => { qa.drawn = args; return draw(args); };
      qa.indices = () => Object.fromEntries(qa.drawn.technical.overlays.map(line=>
        [line.period, line.series.map(p=>p.index)]));
      state.securityHistory[40].break_before = true;
      state.securityHistory[80] = {date:state.securityHistory[80].date,price:null};
      for (const row of state.securityHistory.slice(160)) row.adjusted_close *= .5;
      const report=qa.syntheticTechnical;
      qa.syntheticTechnical=(...args)=>{
        const result=report(...args);
        result.action_dates=[result.series[120].date];
        result.series.splice(120,1);
        return result;
      };
      $('technicalToggle').click();
    """)
    browser_wait(evaluate, "!$('technicalSummary').hidden")
    evaluate("for(const k of ['bands','sma'])document.querySelector('#technicalLayers input[value='+k+']').click()")
    for mode in ("line", "candles"):
        evaluate(f"document.querySelector('[data-security-chart-mode={mode}]').click()")
        # After dropping the bad close, action and raw factor boundaries shift one index left.
        starts = [0, 80] + ([119, 159] if mode == "candles" else [])
        # Draw a single break at a calendar omission while retaining every
        # calculated point. Invalid prices still require a fresh window.
        assert evaluate("""qa.drawn.technical.overlays.map(line=>
            line.series.filter(p=>p.breakBefore).map(p=>p.index))""") == [[40]] * 4
        curves = evaluate("qa.indices()")
        for key, period in (("upper", 20), ("lower", 20), ("30", 30), ("10", 10)):
            assert curves[key] == [i for start, stop in zip(starts, starts[1:] + [239])
                                   for i in range(start + period - 1, stop)]
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("width,language", [(1440, "en"), (390, "he")])
def test_prior_range_uses_chart_candles_and_excludes_current_day(tmp_path, chromium, width, language):
    _, evaluate = ready(tmp_path, chromium, width, language)
    evaluate(OPEN_CHART + SETUP + """
      const draw = SecurityPlot.render;
      SecurityPlot.render = args => { qa.drawn = args; return draw(args); };
      qa.range = () => Object.fromEntries(qa.drawn.technical.overlays.map(l => [l.period,l.series]));
      qa.technicalMode='error';
      state.securityChartMaWindows=[];
      const bars=qa.makeBars(72);
      for (const b of bars) Object.assign(b,{open:101,low:98,high:104,close:100,adjusted_close:70});
      // A raw placeholder's artificial factor must never be treated as a split.
      Object.assign(bars[15],{open:500,low:500,high:500,close:500,adjusted_close:500,volume:0});
      Object.assign(bars[21],{low:80,high:120,adjusted_close:69});
      bars[23].break_before=true;
      state.securityHistoryMeta.overlay_history=bars.splice(0,21);
      state.securityHistory=bars;
      renderSecurityChart();$('technicalToggle').click();
      document.querySelector('#technicalLayers input[value=levels]').click();
    """)
    browser_wait(evaluate, "!$('technicalRetry').hidden")
    for mode in ("candles", "line"):
        evaluate(f"document.querySelector('[data-security-chart-mode={mode}]').click()")
        curves = evaluate("qa.range()")
        for key, old, extreme in (("support", 98, 80), ("resistance", 104, 120)):
            values = curves[key]
            assert [p["index"] for p in values] == list(range(51))
            assert [p["index"] for p in values if p["breakBefore"]] == [2]
            prior = old * (.70 if mode == "line" else 1)
            new = extreme * (.69 if mode == "line" else 1)
            assert [p["value"] for p in values] == pytest.approx([prior] + [new]*20 + [prior]*30)
        assert evaluate("$('technicalLayerNote').hidden")
        evaluate("setSecurityChartZoom(5,24,51)")
        for key, series in evaluate("qa.range()").items():
            assert [p["value"] for p in series] == [p["value"] for p in curves[key][5:25]]
        evaluate("setSecurityChartZoom(0,50,51)")
    # The provider series can disagree and contain extra dates without changing the chart.
    evaluate("""qa.syntheticTechnical=()=>({state:'ok',markers:[],series:qa.makeBars(120).map(b=>
        ({...b,close:999,segment:1,support:900,resistance:1001}))});
        qa.technicalMode='ok';$('technicalRetry').click()""")
    browser_wait(evaluate, "!$('technicalSummary').hidden")
    assert evaluate("qa.range()") == curves
    assert evaluate("qa.errors") == []


def test_prior_range_skips_dots_and_restarts_on_raw_splits_and_invalid_prices(tmp_path, chromium):
    _, evaluate = ready(tmp_path, chromium, 390, "he")
    evaluate(OPEN_CHART + SETUP + """
      const draw=SecurityPlot.render;
      SecurityPlot.render=args=>{qa.drawn=args;return draw(args)};
      qa.indices=()=>qa.drawn.technical.overlays.map(l=>l.series.map(p=>p.index));
      const provider=qa.syntheticTechnical;
      qa.syntheticTechnical=(...args)=>{
        const result=provider(...args);
        result.action_dates=[result.series[50].date];return result;
      };
      state.securityHistory[5]={date:state.securityHistory[5].date,price:100};
      state.securityHistory[90]={date:state.securityHistory[90].date,price:null};
      for(const row of state.securityHistory.slice(140)) row.adjusted_close*=.5;
      $('technicalToggle').click();
      document.querySelector('#technicalLayers input[value=levels]').click();
    """)
    browser_wait(evaluate, "!$('technicalSummary').hidden")
    assert evaluate("qa.indices()") == [list(range(21, 50)) + list(range(70, 90))
                                       + list(range(110, 139)) + list(range(159, 239))] * 2
    evaluate("document.querySelector('[data-security-chart-mode=line]').click()")
    assert evaluate("qa.indices()") == [list(range(21, 90)) + list(range(110, 239))] * 2
    evaluate("setSecurityChartZoom(0,19,239)")
    assert evaluate("qa.indices()") == []
    assert evaluate("!$('technicalLayerNote').hidden && $('technicalLayerNote').textContent.includes('20 נרות')")
    assert evaluate("qa.errors") == []


def test_range_keeps_exact_adjustment_boundaries_across_price_dots(tmp_path, chromium):
    _, evaluate = ready(tmp_path, chromium, 1200, "en")
    evaluate(OPEN_CHART + SETUP + """
      const draw=SecurityPlot.render;
      SecurityPlot.render=args=>{qa.drawn=args;return draw(args)};
      qa.technicalMode='error';
      $('technicalToggle').click();
      document.querySelector('#technicalLayers input[value=levels]').click();
      qa.boundary=(before,after)=>{
        state.securityHistory=qa.makeBars(23);
        state.securityHistory.forEach((bar,i)=>Object.assign(bar,{
          low:90,open:99,high:110,close:100,adjusted_close:i<21?before:after}));
        state.securityHistory[20]={date:state.securityHistory[20].date,price:104};
        renderSecurityChart();
        return qa.drawn.technical.overlays.map(l=>l.series.map(p=>p.index));
      };
    """)
    browser_wait(evaluate, "!$('technicalRetry').hidden")
    assert evaluate("qa.boundary(90,72)") == [[20, 21, 22]] * 2
    assert evaluate("qa.boundary(57,71.25)") == [[20, 21, 22]] * 2
    assert evaluate("qa.boundary(90,71.999)") == [[20]] * 2
    assert evaluate("qa.boundary(57,71.251)") == [[20]] * 2
