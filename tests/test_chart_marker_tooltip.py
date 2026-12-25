"""Chart marker explanations in the real, isolated dashboard shell."""

import base64

import pytest
import test_native_account_history_qa as browser
from test_account_cash_update_qa import browser_wait
from test_chart_toolbar_layout import ready
from test_security_plot import OPEN_CHART
from test_technical_chart import SETUP

chromium = browser.chromium


def key(command, name, code):
    for kind in ("keyDown", "keyUp"):
        command(
            "Input.dispatchKeyEvent", {"type": kind, "key": name, "code": name, "windowsVirtualKeyCode": code}
        )


def capture_picker(command, ev, path):
    clip = ev("""(() => {
      const a=$('technicalMarkerField').getBoundingClientRect(), b=qa.tip.getBoundingClientRect();
      const x=Math.min(a.left,b.left)-6,y=Math.min(a.top,b.top)-6;
      return {x,y,width:Math.max(a.right,b.right)-x+6,height:Math.max(a.bottom,b.bottom)-y+6,scale:1};
    })()""")
    path.write_bytes(
        base64.b64decode(command("Page.captureScreenshot", {"format": "png", "clip": clip})["data"])
    )


def open_markers(ev, expanded=False):
    ev(
        OPEN_CHART
        + SETUP
        + """
      qa.technicalMode='ok';
      // A confirmation on 23 December and a separate expiry across a weekend.
      const session=new Date('2026-12-24T00:00:00Z');
      for (const bar of [...state.securityHistory].reverse()) {
        bar.date=session.toISOString().slice(0,10);
        do {session.setUTCDate(session.getUTCDate()-1)} while ([0,6].includes(session.getUTCDay()));
      }
      const original=qa.syntheticTechnical;
      qa.syntheticTechnical=(symbol,side)=>{
        const result=original(symbol,side);
        const marker=(rule,direction,status,index,extra={})=>{
          const day=result.series[index].date;
          return {rule,direction,status,date:day,anchor:day,price:100,
            status_date:result.series[index+(['expired','failed'].includes(status)?5:0)].date,
            confirmed_on:['confirmed','expired','failed'].includes(status)?day:null,...extra}
        };
        result.markers=[
          marker('macd_up','up','confirmed',238,{value:-.30,reference:-.46}),
          marker('macd_down','down','expired',229,{value:.30,reference:.46}),
          marker('macd_down','down','expired',220),
          marker('macd_up','up','failed',211,{status_date:result.series[213].date,invalidation:99}),
          marker('divergence_up','up','expired',200,{confirmed_on:null}),
          marker('macd_up','up','expired',198),
          marker('macd_up','up','expired',188),
          marker('rsi_reversal','down','failed',180),
          marker('divergence_down','down','developing',174),
          marker('golden_cross','up','observed',150),
          marker('volume_spike','neutral','confirmed',140,{interrupted:true}),
          marker('volume_spike','neutral','expired',125),
          marker('atr_spike',undefined,'confirmed',100),
        ].reverse();
        // Provider closes differ from the visible chart. The 211 signal
        // failed before price recovered. The down signal at 220 succeeded.
        for (const [i,close] of [[125,100],[130,101],[188,100],[193,102],[198,100],[203,100],
            [211,100],[212,100],[213,98],[216,108],[220,100],[225,97]]) result.series[i].close=close;
        return result;
      };
      qa.tip=$('technicalMarkerTip');qa.button=$('technicalMarkerHelp');qa.marker=$('technicalMarker');
      qa.text=()=>qa.tip.innerText;
      qa.history=()=>qa.tip.querySelector('.marker-history')?.innerText;
      qa.select=key=>qa.changeTechnical('technicalMarker',[...qa.marker.options].find(o=>o.value.startsWith(key+'|')).value);
      qa.settle=()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))));
      qa.center=el=>{const b=el.getBoundingClientRect();return {x:b.left+b.width/2,y:b.top+b.height/2}};
      qa.inside=()=>{const b=qa.tip.getBoundingClientRect(), field=$('technicalMarkerField').getBoundingClientRect();
        return !qa.tip.hidden && b.width>0 && (b.top>=field.bottom || b.bottom<=field.top) &&
        b.top>=0 && b.bottom<=innerHeight && b.left>=0 && b.right<=innerWidth &&
        qa.tip.scrollWidth<=qa.tip.clientWidth+1 &&
        qa.tip.contains(document.elementFromPoint(b.left+15,b.top+20))};
    """
    )
    if expanded:
        ev("$('expandSecurityChart').click()")
    ev("$('technicalToggle').click()")
    browser_wait(ev, "!$('technicalSummary').hidden")
    assert ev("qa.marker.options.length") == 13
    ev("$('technicalDone').click();qa.marker.scrollIntoView({block:'center'});qa.settle()")


@pytest.mark.parametrize("lang,expanded", [("en", False), ("he", True)])
def test_marker_direction_and_status(tmp_path, chromium, lang, expanded):
    command, ev = ready(tmp_path, chromium, 1330, lang)
    open_markers(ev, expanded)
    assert ev("qa.tip.hidden && qa.marker.getAttribute('aria-describedby')===qa.tip.id")
    command("Input.dispatchMouseEvent", {"type": "mouseMoved", **ev("qa.center(qa.marker)")})
    browser_wait(ev, "qa.inside()")
    assert "+1" in ev("qa.text()")
    assert ("חיובי" if lang == "he" else "Positive (bullish)") in ev("qa.text()")
    assert ("אושר" if lang == "he" else "Confirmed") in ev("qa.text()")
    assert "23/12/2026" in ev("qa.text()")
    assert ("מתחת לאפס" if lang == "he" else "below zero") in ev("qa.text()")
    assert ev("qa.button.getAttribute('aria-label')===t('Explain this chart marker')")
    assert ev("""['Succeeded','Failed','Flat'].every(label=>qa.history().includes(t(label)+' 1'))""")
    assert ev("""[211,213].every(i=>qa.history().includes(formatDate(state.securityHistory[i].date)))""")
    assert "−2%" in ev("qa.history()") and "+8%" not in ev("qa.history()")
    assert ("נכשל (בוטל)" if lang == "he" else "Failed (invalidated)") in ev("qa.history()")
    capture_picker(command, ev, tmp_path / f"macd-{lang}.png")
    command("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": 5, "y": 5})
    browser_wait(ev, "qa.tip.hidden")
    ev("qa.marker.focus()")
    assert ev("qa.inside()")
    # A chart refit can move the selector while the viewport size stays put.
    ev("$('technicalIndicators').style.height='88px';qa.settle()")
    browser_wait(ev, "qa.inside()")
    ev("$('technicalIndicators').style.height='';qa.settle()")
    browser_wait(ev, "qa.inside()")
    key(command, "ArrowDown", 40)
    assert ev("qa.marker.value.startsWith('macd_down|') && qa.inside()")
    assert all(
        word in ev("qa.text()")
        for word in (
            "−1",
            "פג תוקף" if lang == "he" else "Expired",
            "מאז האישור" if lang == "he" else "after confirmation",
        )
    )
    assert ev("['10/12/2026','17/12/2026'].every(day=>qa.text().includes(day))")
    assert ev("""qa.plot.querySelector('[data-technical-marker][aria-pressed=true] title')
        .textContent.includes('−1')""")
    assert ev("""qa.history().includes('−3%') && qa.history().includes(t('Succeeded')+' 1')
        && qa.history().includes(t('Failed')+' 0') && qa.plot.querySelector(
          '[data-technical-marker][aria-pressed=true] title').textContent.includes('−3%')""")
    capture_picker(command, ev, tmp_path / f"expired-{lang}.png")
    for rule, score, en, he in [
        ("divergence_up", "+1", "without confirmation", "ללא אישור"),
        ("rsi_reversal", "−1", "invalidation", "רמת הביטול"),
        ("divergence_down", "−1", "waiting", "ממתינים"),
        ("golden_cross", "+1", "does not apply", "אינו חל"),
        ("volume_spike", "0", "ended follow-up", "פער בהיסטוריה"),
        ("atr_spike", ev("t('N/A')"), "Direction unavailable", "הכיוון אינו ידוע"),
    ]:
        ev(f"qa.select('{rule}')")
        assert ev("qa.tip.querySelector('.marker-direction bdi').textContent") == score
        assert (he if lang == "he" else en) in ev("qa.text()")
        if rule == "volume_spike":
            assert ev("qa.history().includes(t('Up')+' 1') && !qa.history().includes(t('Succeeded'))")
        if rule == "golden_cross":
            assert ("אין סימונים קודמים" if lang == "he" else "No earlier") in ev("qa.history()")
    key(command, "Escape", 27)
    assert ev("qa.tip.hidden && document.activeElement===qa.marker && !$('securityDetailModal').hidden")
    assert ev("$('expandedChart').open") == expanded
    ev("qa.technicalMode='stale';$('technicalRetry').click()")
    browser_wait(ev, "!$('technicalRetry').hidden")
    ev("qa.select('macd_up')")
    assert ("המצב העדכני אינו ידוע" if lang == "he" else "Current status is unknown") in ev("qa.text()")
    original = ev("qa.history()")
    ev("setSecurityChartZoom(226,239)")
    assert ev("qa.marker.options.length") == 2
    assert ev("qa.history()") == original
    ev("setSecurityChartZoom(0,50)")
    assert ev("qa.tip.hidden && $('technicalMarkerField').hidden && !qa.tip.textContent")
    assert ev("qa.errors") == []


@pytest.mark.parametrize("lang,expanded", [("en", False), ("he", True)])
def test_escape_after_keyboard_scrolling_returns_to_picker(tmp_path, chromium, lang, expanded):
    command, ev = ready(tmp_path, chromium, 640, lang)
    command(
        "Emulation.setDeviceMetricsOverride",
        {"width": 640, "height": 360, "deviceScaleFactor": 1, "mobile": False},
    )
    open_markers(ev, expanded)
    ev("qa.button.focus()")
    key(command, "Tab", 9)
    assert ev("document.activeElement===qa.marker && qa.inside()")
    key(command, "Tab", 9)
    assert ev("document.activeElement===qa.tip && qa.tip.scrollHeight>qa.tip.clientHeight")
    key(command, "End", 35)
    browser_wait(ev, "qa.tip.scrollTop>0")
    key(command, "Escape", 27)
    assert ev("document.activeElement===qa.marker && qa.tip.hidden && !$('securityDetailModal').hidden")
    assert ev("$('expandedChart').open") == expanded
    key(command, "ArrowDown", 40)
    assert ev("qa.marker.value.startsWith('macd_down|') && qa.inside() && qa.text().includes('−1')")
    assert ev("qa.errors") == []


@pytest.mark.parametrize("lang", ["he", "en"])
def test_touch_marker_help(tmp_path, chromium, lang):
    command, ev = ready(tmp_path, chromium, 390, lang)
    command("Emulation.setTouchEmulationEnabled", {"enabled": True})
    open_markers(ev)

    def tap(target):
        command("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [ev(target)]})
        command("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        ev("qa.settle()")

    tap("qa.center(qa.button)")
    browser_wait(ev, "qa.inside() && qa.button.getAttribute('aria-expanded')==='true'")
    assert "−2%" in ev("qa.history()")
    assert ev("$('technicalPatterns').scrollWidth<=$('technicalPatterns').clientWidth+1")
    (tmp_path / f"touch-{lang}.png").write_bytes(
        base64.b64decode(command("Page.captureScreenshot", {"format": "png"})["data"])
    )
    tap("qa.center(qa.button)")
    browser_wait(ev, "qa.tip.hidden")
    tap("qa.center(qa.button)")
    browser_wait(ev, "qa.inside()")
    tap("qa.center($('technicalPatternsTitle'))")
    browser_wait(ev, "qa.tip.hidden")
    assert ev("qa.errors") == []
