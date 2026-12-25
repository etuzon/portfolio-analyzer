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
        for (const [i,close] of [[125,100],[130,101],[150,100],[155,104],[188,100],[193,102],[198,100],[203,100],
            [211,100],[212,100],[213,98],[216,108],[220,100],[225,97],[229,100],[234,100]]) result.series[i].close=close;
        for (let i=141;i<180;i++) result.series[i].segment=2;
        return result;
      };
      qa.tip=$('technicalMarkerTip');qa.button=$('technicalMarkerHelp');qa.marker=$('technicalMarker');
      qa.text=()=>qa.tip.innerText;
      qa.history=()=>qa.tip.querySelector('.marker-history')?.innerText;
      qa.counts=()=>Object.fromEntries([...qa.tip.querySelectorAll('.marker-counts span')]
        .map(el=>[el.dataset.outcome, Number(el.querySelector('bdi').textContent)]));
      qa.matches=()=>[...qa.tip.querySelectorAll('.marker-match [role=cell]:first-child bdi')].map(el=>el.textContent);
      qa.select=(key,i)=>qa.changeTechnical('technicalMarker',[...qa.marker.options].find(o=>
        o.value.startsWith(key+'|'+(i===undefined?'':state.securityHistory[i].date))).value);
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
    up_counts = {"success": 1, "failed": 1, "flat": 1, "pending": 1}
    assert ev("qa.counts()") == up_counts
    assert (
        ev("""[...qa.tip.querySelectorAll('[role=columnheader]')].map(el=>getComputedStyle(el).textAlign)""")
        == ["center"] * 3
    )
    assert ev("['Succeeded','Failed','Flat'].every(label=>qa.history().includes(t(label)))")
    active_label = "פעיל" if lang == "he" else "Active"
    assert ev("qa.tip.querySelector('.marker-selected b').textContent") == active_label
    assert active_label in ev("qa.tip.querySelector('.marker-counts [data-outcome=pending]').textContent")
    assert "24/12/2026" in ev("qa.history()")
    assert ev("qa.matches()") == ev("[211,238].map(i=>formatDate(state.securityHistory[i].date))")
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
    assert ev("qa.counts()") == {"success": 1, "failed": 0, "flat": 1}
    assert ev("""qa.history().includes('−3%') && qa.plot.querySelector(
          '[data-technical-marker][aria-pressed=true] title').textContent.includes('−3%')""")
    capture_picker(command, ev, tmp_path / f"expired-{lang}.png")
    # All eligible dates share the same counts. Later outcomes appear on older markers.
    for i, neighbors, outcome in [
        (188, [188, 198], "success"),
        (198, [188, 198, 211], "flat"),
        (211, [198, 211, 238], "failed"),
        (238, [211, 238], "pending"),
    ]:
        ev(f"qa.select('macd_up',{i});qa.settle()")
        assert ev("qa.inside()")
        assert ev("qa.counts()") == up_counts
        assert ev("qa.matches()") == ev(f"{neighbors}.map(i=>formatDate(state.securityHistory[i].date))")
        assert ev("qa.tip.querySelector('.marker-selected b').dataset.outcome") == outcome
        assert "24/12/2026" in ev("qa.history()")
        if i == 198:
            assert all(change in ev("qa.history()") for change in ["+2%", "0%", "−2%"])
            assert ev("""['Previous','Selected','Next'].every(label=>qa.history().includes(t(label)))""")
            assert ev("""qa.plot.querySelector('[data-technical-marker][aria-pressed=true] title')
                .textContent.includes(t('Next')+' '+formatDate(state.securityHistory[211].date))""")
            capture_picker(command, ev, tmp_path / f"middle-{lang}.png")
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
            assert ev("qa.counts()") == {"up": 1, "down": 0, "flat": 0, "unavailable": 1}
            assert ev("qa.history().includes(t('Up')) && !qa.history().includes(t('Succeeded'))")
        if rule == "golden_cross":
            assert ev("qa.matches().length===1 && qa.counts().success===1 && qa.history().includes('+4%')")
        if rule == "divergence_up":
            assert ev("qa.counts()") == {"success": 0, "failed": 0, "flat": 0}
            assert ev("qa.history().includes(t('Unconfirmed · excluded'))")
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


@pytest.mark.parametrize("lang,width", [("he", 390), ("en", 390), ("he", 320), ("en", 320)])
def test_touch_marker_help(tmp_path, chromium, lang, width):
    command, ev = ready(tmp_path, chromium, width, lang)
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
    ev("qa.select('macd_up',198);qa.settle()")
    assert ev("qa.inside() && qa.matches().length===3")
    (tmp_path / f"touch-{lang}-{width}.png").write_bytes(
        base64.b64decode(command("Page.captureScreenshot", {"format": "png"})["data"])
    )
    if ev("qa.tip.scrollHeight>qa.tip.clientHeight"):
        center = ev("qa.center(qa.tip)")
        command("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [center]})
        for step in range(1, 6):
            point = {**center, "y": center["y"] - step * 30}
            command("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point]})
        command("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        browser_wait(ev, "qa.tip.scrollTop>0 && qa.inside()")
        ev("qa.tip.scrollTop=qa.tip.scrollHeight;qa.settle()")
        assert ev(
            "qa.tip.querySelector('.marker-match:last-child').getBoundingClientRect().bottom<=qa.tip.getBoundingClientRect().bottom"
        )
        capture_picker(command, ev, tmp_path / f"scrolled-{lang}-{width}.png")
    tap("qa.center(qa.button)")
    browser_wait(ev, "qa.tip.hidden")
    tap("qa.center(qa.button)")
    browser_wait(ev, "qa.inside()")
    # The tooltip may be above the picker, covering the heading, or below it.
    target = (
        "qa.center(qa.tip.getBoundingClientRect().top<qa.marker.getBoundingClientRect().top ? "
        "$('technicalEvidence').firstElementChild : $('technicalPatternsTitle'))"
    )
    assert ev(f"((p)=>!$('technicalMarkerField').contains(document.elementFromPoint(p.x,p.y)))({target})")
    tap(target)
    browser_wait(ev, "qa.tip.hidden")
    assert ev("qa.errors") == []
