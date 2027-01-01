"""Motion and static feedback in the real dashboard with isolated sample data."""

import pytest

from test_account_cash_update_qa import browser_wait
from test_mobile_layout_qa import load
from test_native_account_history_qa import chromium  # noqa: F401


def motion_preference(command, reduced):
    command("Emulation.setEmulatedMedia", {"features": [
        {"name": "prefers-reduced-motion", "value": "reduce" if reduced else "no-preference"},
    ]})


@pytest.mark.parametrize(("width", "language"), [(1440, "en"), (390, "he")])
def test_market_feedback_only_for_changed_displayed_prices(tmp_path, chromium, width, language):
    command, evaluate = load(tmp_path, chromium, width, language)
    motion_preference(command, False)
    command("Emulation.setLocaleOverride", {"locale": "fr-FR"})
    evaluate("""
      qa.quote = (value, extra={}) => ({type:'index',symbol:'SAMPLE',currency:'USD',
        label:'Sample',value,banner_quote_state:'ready',...extra});
      qa.paint = (value, extra={}) => renderBanner([qa.quote(value,extra)]);
      qa.prices = () => [...document.querySelectorAll('.ticker-card strong')];
      qa.marked = () => qa.prices().filter(e=>e.hasAttribute('data-quote-change')).length;
      state.language = "en";
      qa.paint(1234.56);
    """)
    assert evaluate("qa.marked()") == 0
    before = evaluate("qa.prices()[0].textContent")
    assert evaluate("state.language='he';qa.paint(1234.56);qa.marked()") == 0
    assert evaluate("qa.prices()[0].textContent") != before
    assert evaluate("qa.paint(1234.561);qa.marked()") == 0
    for value, phase in enumerate(("loading", "saved", "unavailable"), 95):
        assert evaluate(f"qa.paint({value},{{banner_quote_state:'{phase}'}});qa.marked()") == 0
    assert evaluate("qa.paint(91,{status:{provider:'stale (saved)'}});qa.marked()") == 0
    assert evaluate("qa.paint(null);qa.paint(100);qa.marked()") == 0
    # A second request completing must not restart the first highlight.
    result = evaluate("""(()=>{
      qa.paint(101);
      const first = qa.prices()[0];
      const animation = getComputedStyle(first).animationName;
      const start = [...state.bannerPriceFeedback.values()][0].started;
      renderBanner([qa.quote(20,{symbol:'OTHER'}),qa.quote(101)]);
      const second = qa.prices()[1];
      return [animation,qa.marked(),second.hasAttribute('data-quote-change'),
        [...state.bannerPriceFeedback.values()][1].started === start];
    })()""")
    assert result == ["quote-change", 1, True, True]
    browser_wait(evaluate, "qa.prices()[1].getAnimations().length === 0")
    assert evaluate("qa.paint(101);qa.marked()") == 0
    assert evaluate("qa.paint(100);qa.marked()") == 1
    assert evaluate("qa.paint(120,{currency:'EUR'});qa.marked()") == 0
    assert evaluate("state.auth.user.id='other';qa.paint(110,{currency:'EUR'});qa.marked()") == 0
    motion_preference(command, True)
    assert evaluate("qa.paint(111,{currency:'EUR'});getComputedStyle(qa.prices()[0]).animationName") == "none"
    assert evaluate("qa.prices()[0].textContent") == "111"
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize(("width", "language"), [(1440, "he"), (390, "en")])
@pytest.mark.parametrize("reduced", [True, False])
def test_menu_and_dialog_feedback_preserves_keyboard_access(tmp_path, chromium, width, language, reduced):
    command, evaluate = load(tmp_path, chromium, width, language)
    motion_preference(command, reduced)
    evaluate("""
      state.dashboard=defaultDashboard();renderDashboardControls();
      qa.selected=document.querySelector('[data-dashboard-mode][aria-pressed=true]');
      document.querySelector('[data-dashboard-area=employee]').focus();
    """)
    command("Input.dispatchKeyEvent", {"type":"keyDown","key":"Tab","code":"Tab","windowsVirtualKeyCode":9})
    command("Input.dispatchKeyEvent", {"type":"keyUp","key":"Tab","code":"Tab","windowsVirtualKeyCode":9})
    assert evaluate("document.activeElement===qa.selected")
    assert evaluate("getComputedStyle(qa.selected).outlineStyle") == "solid"
    assert evaluate("parseFloat(getComputedStyle(qa.selected).outlineOffset)") < 0
    assert evaluate("getComputedStyle(qa.selected).transitionDuration==='0s'") == reduced
    if width <= 760:
        evaluate("$('navigationToggle').click()")
    evaluate("document.querySelector('.nav-menu summary').click()")
    expected = "none" if reduced else "surface-enter"
    assert evaluate("getComputedStyle(document.querySelector('.nav-menu[open] .nav-children')).animationName") == expected
    evaluate("""
      document.querySelector('.nav-menu').open=false; setMobileNavigation(false);
      $('qa-cash-trigger').focus();$('qa-cash-trigger').click();
    """)
    browser_wait(evaluate, "document.activeElement.id", "accountCashTarget")
    assert evaluate("getComputedStyle(document.querySelector('#accountCashModal .modal-card')).animationName") == expected
    command("Input.dispatchKeyEvent", {"type":"keyDown","key":"Escape","code":"Escape","windowsVirtualKeyCode":27})
    assert evaluate("$('accountCashModal').hidden")
    browser_wait(evaluate, "document.activeElement.id", "qa-cash-trigger")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language", ["en", "he"])
def test_compact_phone_header_keeps_actions_in_view(tmp_path, chromium, language):
    _, evaluate = load(tmp_path, chromium, 320, language)
    layout = evaluate("""(()=>{
      state.auth.user.username='Long sample name for the phone header';
      renderCurrentUser();
      $('alarmsCount').textContent='106';
      const actions = ['dashboardHome','navigationToggle','alarmsButton','logoutButton','refresh'];
      const bounds = actions.map(id => $(id).getBoundingClientRect());
      const visible = bounds.every((r,i) => r.left>=0 && r.right<=document.documentElement.clientWidth
        && r.height>=44 && $(actions[i]).contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)));
      const overlap = bounds.some((a,i)=>bounds.slice(i+1).some(b=>
        a.left<b.right && b.left<a.right && a.top<b.bottom && b.top<a.bottom));
      return {visible, overlap, height:document.querySelector('.sidebar').offsetHeight};
    })()""")
    assert layout["visible"] and not layout["overlap"], layout
    assert layout["height"] < 160, layout
    assert evaluate("qa.errors") == []
