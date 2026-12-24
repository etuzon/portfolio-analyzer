"""Daily indicator contract and interaction tests in the isolated chart shell."""
import base64
import json
import math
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
    assert evaluate("!!qa.plot.querySelector('path[stroke=\"#ffbd63\"]') && !!qa.plot.querySelector('path[stroke=\"#c6a0ff\"]')")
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
