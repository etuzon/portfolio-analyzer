"""Independent isolated-browser QA for signal attention and scrollable run history.

Uses disposable Chromium and synthetic API-shaped data; no runtime store or
credentials are read, and initialization/network loaders are disabled.
"""

import json
import re
import time
from pathlib import Path

import pytest

from test_native_account_history_qa import chromium


ROOT = Path(__file__).resolve().parents[1]


def signal_document(tmp_path, language="en", *, deny_storage=False):
    source = (ROOT / "web/app.js").read_text().replace(
        "initializeApp().catch(reportBackgroundError).finally(revealInitializedApp);", "")
    setup = r'''
window.qa={errors:[],calls:[]};
window.addEventListener('error',event=>qa.errors.push(event.message));
window.addEventListener('unhandledrejection',event=>qa.errors.push(String(event.reason)));
try {
api=async(path,options={})=>{qa.calls.push({path,method:options.method||'GET'});return {items:[]};};
saveDashboardSettings=()=>{};appLog=()=>{};appWarn=()=>{};
state.auth.user={id:'synthetic-qa',username:'Synthetic QA',role:'Admin'};
state.language=QA_LANGUAGE;
state.alertConditions=[{metric:'dividend_yield_percent',operator:'>',value:2.5}];
document.documentElement.lang=state.language;document.documentElement.dir=state.language==='he'?'rtl':'ltr';
$('authOverlay').hidden=true;$('appShell').inert=false;$('appShell').removeAttribute('aria-hidden');revealInitializedApp();
window.PortfolioI18n.applyToDocument(state.language);
qa.runs=Array.from({length:40},(_,i)=>({id:'synthetic-run-'+i,run_at:new Date(Date.UTC(2026,10,22,12)-i*86400000).toISOString(),
 status:i===2?'failed':'completed',error:i===2?'Rule check failed.':undefined,
 evaluated_symbols:1000+i,matched_signals:i,metadata:{provider_errors:i===2?['synthetic missing provider']:[]}}));
qa.data={rules:[{id:'income',name:'Income',signal:'buy',enabled:true,conditions:[{metric:'dividend_yield_percent',operator:'>',value:2.5}]},
 {id:'watch',name:'Watch',signal:'watch',enabled:false,conditions:[{metric:'dividend_yield_percent',operator:'>',value:2.5}]}],
 active_signals:[{rule_id:'income',rule_name:'Income',symbol:'QA1',name:'Synthetic company',signal:'buy',matched_at:'2026-11-22T12:00:00Z'},
 {rule_id:'watch',rule_name:'Watch',symbol:'QA2',name:'Synthetic company',signal:'watch',matched_at:'2026-11-22T12:00:00Z'}],runs:qa.runs};
renderAlerts(qa.data);
setResearchSection('signals');$('researchModal').hidden=false;
window.PortfolioI18n.applyToDocument(state.language);
qa.ready=true;
} catch(error) {qa.errors.push(error.stack);}
'''.replace("QA_LANGUAGE", json.dumps(language))
    (tmp_path / "app.js").write_text(source + "\n" + setup)
    page = (ROOT / "web/index.html").read_text()
    page = re.sub(r'<script src="https://[^\"]+"></script>', '', page)
    for relative in re.findall(r'(?:src|href)="/([^"?]+)(?:\?[^\"]*)?"', page):
        asset = ROOT / "web" / relative
        if not asset.exists():
            continue
        if relative == "app.js":
            asset = tmp_path / "app.js"
        elif relative.endswith(".css"):
            target = tmp_path / Path(relative).name
            target.write_text(re.sub(r'@import\s+url\([^)]*\)\s*;', '', asset.read_text()))
            asset = target
        page = re.sub(r'(["\'])/' + re.escape(relative) + r'(?:\?[^"\']*)?(["\'])',
                      lambda match: match[1] + asset.as_uri() + match[2], page)
    if deny_storage:
        page = page.replace('<head>', '''<head><script>
Object.defineProperty(window,'localStorage',{get(){throw new DOMException('Synthetic storage denial','SecurityError')}});
</script>''', 1)
    fixture = tmp_path / "synthetic-signals.html"
    fixture.write_text(page)
    return fixture


def ready(tmp_path, chromium, language="en", width=1440, *, deny_storage=False):
    command, evaluate = chromium
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 800, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": signal_document(tmp_path, language, deny_storage=deny_storage).as_uri()})
    deadline = time.monotonic() + 15
    while not evaluate("window.qa?.ready || window.qa?.errors?.length") and time.monotonic() < deadline:
        time.sleep(.05)
    assert evaluate("window.qa?.errors") == []
    assert evaluate("qa.ready") is True
    assert evaluate("innerWidth") == width
    assert "sans-serif" in evaluate("getComputedStyle($('signalLiveHighlight').labels[0]).fontFamily")
    return command, evaluate


def key(command, name, code=None, windows_code=None):
    params = {"key": name, "code": code or name}
    if windows_code is not None:
        params.update(windowsVirtualKeyCode=windows_code, nativeVirtualKeyCode=windows_code)
    if name == "Enter":
        params["text"] = "\r"
    command("Input.dispatchKeyEvent", {"type": "keyDown", **params})
    command("Input.dispatchKeyEvent", {"type": "keyUp", **params})


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_attention_is_labeled_keyboard_operable_persistent_and_only_targets_current_signals(tmp_path, chromium, language, width):
    command, evaluate = ready(tmp_path, chromium, language, width)
    assert evaluate("$('signalLiveHighlight').labels[0].textContent.trim()") == ("Live highlighting" if language == "en" else "הדגשה חיה")
    assert evaluate("$('signalLiveHighlight').checked") is True
    assert evaluate("getComputedStyle(document.querySelector('.signal-match-card'),'::after').animationName") == "signal-live-pulse"
    assert evaluate("getComputedStyle(document.querySelector('.saved-rule-card'),'::after').animationName") == "none"
    assert evaluate("getComputedStyle(document.querySelector('.signal-run-card'),'::after').animationName") == "none"
    assert evaluate("getComputedStyle($('alarmsButton'),'::after').animationName") == "signal-live-pulse"
    original = evaluate("JSON.stringify(qa.data)")
    evaluate("$('signalLiveHighlight').focus()")
    key(command, " ", "Space", 32)
    assert evaluate("$('signalLiveHighlight').checked") is False
    assert evaluate("document.documentElement.classList.contains('signal-attention-enabled')") is False
    assert evaluate("getComputedStyle(document.querySelector('.signal-match-card'),'::after').animationName") == "none"
    assert evaluate("localStorage.getItem('accountsManager.signalLiveHighlight')") == "false"
    assert evaluate("qa.calls") == []
    assert evaluate("JSON.stringify(qa.data)") == original
    command("Page.reload")
    deadline = time.monotonic() + 15
    while not evaluate("window.qa?.ready") and time.monotonic() < deadline:
        time.sleep(.05)
    assert evaluate("$('signalLiveHighlight').checked") is False
    assert evaluate("document.documentElement.classList.contains('signal-attention-enabled')") is False
    evaluate("$('signalLiveHighlight').focus()")
    key(command, " ", "Space", 32)
    assert evaluate("getComputedStyle(document.querySelector('.signal-match-card'),'::after').animationName") == "signal-live-pulse"
    evaluate("state.alertClientDismissals=qa.data.active_signals.map(s=>({symbol:s.symbol,signal:s.signal,expires_at:'2999-01-01T00:00:00Z'}));renderAlerts(qa.data,{signalsOnly:true})")
    assert evaluate("document.querySelectorAll('.signal-match-card').length") == 0
    assert evaluate("$('alarmsButton').classList.contains('has-alarms')") is False
    assert evaluate("getComputedStyle($('alarmsButton'),'::after').animationName") == "none"
    assert evaluate("qa.errors") == []


def test_storage_denial_keeps_checkbox_usable_and_reduced_motion_is_static(tmp_path, chromium):
    command, evaluate = ready(tmp_path, chromium, deny_storage=True)
    assert evaluate("$('signalLiveHighlight').checked") is True
    evaluate("$('signalLiveHighlight').focus()")
    key(command, " ", "Space", 32)
    assert evaluate("document.documentElement.classList.contains('signal-attention-enabled')") is False
    key(command, " ", "Space", 32)
    command("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-reduced-motion", "value": "reduce"}]})
    assert evaluate("getComputedStyle(document.querySelector('.signal-match-card'),'::after').animationName") == "none"
    assert evaluate("getComputedStyle(document.querySelector('.signal-match-card'),'::after').boxShadow") != "none"
    assert evaluate("getComputedStyle($('alarmsButton'),'::after').animationName") == "none"
    assert evaluate("qa.errors") == []
    assert evaluate("qa.calls") == []


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_history_scrolls_internally_and_all_returned_runs_are_reachable_without_horizontal_overflow(tmp_path, chromium, language, width):
    command, evaluate = ready(tmp_path, chromium, language, width)
    assert evaluate("$('alertRunHistory').getAttribute('aria-labelledby')") == "ruleHistoryTitle"
    assert evaluate("$('alertRunHistory').tabIndex") == 0
    assert evaluate("$('alertRunHistory').children.length") == 40
    assert evaluate("$('alertRunHistory').clientHeight < $('alertRunHistory').scrollHeight") is True
    assert evaluate("getComputedStyle($('alertRunHistory')).overflowY") == "auto"
    assert evaluate("$('alertRunHistory').scrollWidth <= $('alertRunHistory').clientWidth") is True
    assert evaluate("$('researchModal').querySelector('.modal-card').scrollWidth <= $('researchModal').querySelector('.modal-card').clientWidth") is True
    evaluate("$('alertRunHistory').focus();$('alertRunHistory').scrollTop=0")
    key(command, "ArrowDown", windows_code=40)
    time.sleep(.2)
    assert evaluate("$('alertRunHistory').scrollTop") > 0
    key(command, "End", windows_code=35)
    time.sleep(.25)
    assert evaluate("Math.abs($('alertRunHistory').scrollTop+$('alertRunHistory').clientHeight-$('alertRunHistory').scrollHeight)<2") is True
    assert "1,039" in evaluate("$('alertRunHistory').lastElementChild.textContent")
    # A full background refresh preserves the current offset for unchanged data.
    evaluate("$('alertRunHistory').scrollTop=400;qa.beforeScroll=$('alertRunHistory').scrollTop;renderAlerts(qa.data)")
    assert evaluate("$('alertRunHistory').scrollTop===qa.beforeScroll") is True
    assert evaluate("qa.errors") == []


def test_history_keeps_the_same_reading_item_when_a_background_run_is_prepended(tmp_path, chromium):
    _, evaluate = ready(tmp_path, chromium)
    evaluate("""
qa.history=$('alertRunHistory');qa.history.scrollTop=450;
qa.reading=()=>[...qa.history.children].find(n=>n.getBoundingClientRect().bottom>qa.history.getBoundingClientRect().top+2)?.querySelector('h5')?.textContent;
qa.readBefore=qa.reading();
qa.readOffset=()=>[...qa.history.children].find(n=>n.querySelector('h5')?.textContent===qa.readBefore)?.getBoundingClientRect().top-qa.history.getBoundingClientRect().top;
qa.offsetBefore=qa.readOffset();
renderAlerts({...qa.data,runs:[{...qa.runs[0],id:'newest-synthetic-run',run_at:'2026-11-23T12:00:00Z'},...qa.runs]});
""")
    assert evaluate("qa.reading()") == evaluate("qa.readBefore"), "Background prepend must preserve the run being read, not just the pixel offset"
    assert evaluate("Math.abs(qa.readOffset()-qa.offsetBefore)<1") is True
    # A row above the current run can grow after its failure details arrive.
    evaluate("renderAlerts({...qa.data,runs:qa.runs.map((run,i)=>i===0?{...run,error:'Synthetic provider failure with retry context. '.repeat(25)}:run)})")
    assert evaluate("qa.reading()") == evaluate("qa.readBefore")
    assert evaluate("Math.abs(qa.readOffset()-qa.offsetBefore)<1") is True
    # If the run being read is removed, keep a valid nearby offset without an error.
    evaluate("qa.missingAnchorScroll=qa.history.scrollTop;renderAlerts({...qa.data,runs:qa.runs.filter(run=>formatDateTime(run.run_at)!==qa.readBefore)})")
    assert evaluate("qa.history.scrollTop===qa.missingAnchorScroll") is True
    assert evaluate("qa.history.children.length") == 39
    # Readers at the beginning see the latest run, rather than following an old row.
    evaluate("qa.history.scrollTop=0;renderAlerts({...qa.data,runs:[{...qa.runs[0],id:'another-latest',run_at:'2026-11-24T12:00:00Z'},...qa.runs]})")
    assert evaluate("qa.history.scrollTop") == 0
    assert evaluate("qa.history.firstElementChild.dataset.alertRun") == "another-latest"
    assert evaluate("qa.errors") == []


def test_history_accepts_real_wheel_and_touch_scrolling(tmp_path, chromium):
    command, evaluate = ready(tmp_path, chromium, width=390)
    command("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 1})
    evaluate("$('alertRunHistory').scrollIntoView({block:'center'});$('alertRunHistory').scrollTop=0")
    point = evaluate("(()=>{const r=$('alertRunHistory').getBoundingClientRect();return {x:r.left+r.width/2,y:Math.min(innerHeight-40,r.top+r.height/2)}})()")
    command("Input.dispatchMouseEvent", {"type": "mouseWheel", **point, "deltaX": 0, "deltaY": 220})
    time.sleep(.25)
    assert evaluate("$('alertRunHistory').scrollTop") > 0
    evaluate("$('alertRunHistory').scrollTop=0")
    command("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{**point, "id": 0}]})
    for distance in (30, 90, 160):
        command("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": point["x"], "y": point["y"]-distance, "id": 0}]})
    command("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    time.sleep(.3)
    assert evaluate("$('alertRunHistory').scrollTop") > 0
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_navigation_static_and_regenerated_destinations_match_and_signal_company_journeys_are_distinct(tmp_path, chromium, language, width):
    command, evaluate = ready(tmp_path, chromium, language, width)
    evaluate("""
$('researchModal').hidden=true;
qa.menuMap=()=>[...$('appNavigation').querySelectorAll(':scope > .nav-menu')].map(menu=>({
 label:menu.querySelector('.nav-menu-label').textContent,
 destinations:[...menu.querySelectorAll('.nav-item')].map(b=>[b.dataset.modal||b.id||'financial-risk',b.dataset.researchSection||'',b.dataset.dividendsSection||''])}));
qa.staticMap=qa.menuMap();qa.aiNode=$('enrichMissingData');qa.aiClicks=0;qa.aiNode.addEventListener('click',()=>qa.aiClicks++);
qa.chatNode=$('assistantLauncher');qa.chatNode.value='Synthetic unsent question';
ensureHierarchicalNav();bindNavAccordion();
""")
    assert evaluate("qa.menuMap()") == evaluate("qa.staticMap")
    expected_groups = ["Portfolio Data", "Portfolio Analysis", "Market Research", "Accounts & People", "Expenses", "Retirement & Benefits", "Settings", "Help"] if language == "en" else ["נתוני התיק", "ניתוח התיק", "מחקר שוק", "חשבונות ואנשים", "הוצאות", "פרישה והטבות", "הגדרות", "עזרה"]
    assert evaluate("qa.menuMap().map(g=>g.label)") == expected_groups
    assert evaluate("qa.menuMap().slice(0,3).map(g=>g.destinations)") == [
        [["positionsModal", "", ""], ["instrumentCatalogModal", "", ""], ["securitiesModal", "", ""], ["eventsModal", "", "calendar"], ["pricesModal", "", ""], ["enrichMissingData", "", ""]],
        [["researchModal", "signals", ""], ["reportsModal", "", ""], ["benchmarkModal", "", ""], ["financial-risk", "", ""], ["riskHistoryModal", "", ""], ["varModal", "", ""], ["correlationModal", "", ""], ["xrayModal", "", ""], ["tradeSimulatorModal", "", ""], ["optimizationModal", "", ""]],
        [["marketModal", "", ""], ["researchModal", "outlook", ""], ["macroScenarioModal", "", ""], ["openCountryRatings", "", ""]],
    ]
    assert evaluate("$('enrichMissingData')===qa.aiNode && $('assistantLauncher')===qa.chatNode && qa.chatNode.value==='Synthetic unsent question'") is True
    assert evaluate("document.querySelectorAll('#enrichMissingData').length") == 1
    assert evaluate("document.querySelectorAll('#openCountryRatings').length") == 1
    # Rebuild for each role without losing entry points or exposing user administration.
    for role in ["Viewer", "Operator", "Admin"]:
        evaluate(f"state.auth.user.role={json.dumps(role)};ensureHierarchicalNav();bindNavAccordion();applyRolePermissions()")
        assert evaluate("!!document.querySelector('#appNavigation [data-modal=usersModal]')") is (role == "Admin")
        assert evaluate("$('enrichMissingData')===qa.aiNode") is True
        assert evaluate("qa.menuMap().slice(0,3).map(g=>g.destinations)") == evaluate("qa.staticMap.slice(0,3).map(g=>g.destinations)")
    # Use keyboard activation through the actual delegated menu listener.
    evaluate("""
api=async(path,options={})=>{qa.calls.push({path,method:options.method||'GET'});return path==='/api/alerts'?qa.data:{items:[]};};
setMobileNavigation(true);qa.signalTrigger=document.querySelector('#appNavigation [data-research-section=signals]');
qa.signalTrigger.closest('details').open=true;qa.signalTrigger.focus();
""")
    assert evaluate("document.activeElement===qa.signalTrigger"), evaluate("({active:document.activeElement.outerHTML,trigger:qa.signalTrigger.outerHTML})")
    key(command, "Enter", windows_code=13)
    time.sleep(.1)
    assert evaluate("$('researchModal').hidden") is False
    assert evaluate("$('researchTitle').textContent") == ("Portfolio Signals" if language == "en" else "איתותי תיק")
    assert evaluate("$('researchTabs').hidden && $('researchDescription').hidden && !$('researchSignalsPanel').hidden && $('researchFinancePanel').hidden") is True
    assert evaluate("document.activeElement.id") == "researchTitle"
    if width < 760:
        assert evaluate("$('navigationToggle').getAttribute('aria-expanded')") == "false"
    key(command, "Escape", windows_code=27)
    time.sleep(.1)
    assert evaluate("$('researchModal').hidden") is True
    assert evaluate("document.activeElement.id==='navigationToggle'" if width < 760 else "document.activeElement===qa.signalTrigger") is True
    evaluate("""
setMobileNavigation(true);qa.companyTrigger=document.querySelector('#appNavigation [data-research-section=outlook]');
qa.companyTrigger.closest('details').open=true;qa.companyTrigger.focus();
""")
    key(command, "Enter", windows_code=13)
    time.sleep(.1)
    assert evaluate("$('researchTitle').textContent") == ("Company Analysis" if language == "en" else "ניתוח חברה")
    assert evaluate("!$('researchTabs').hidden && !$('researchDescription').hidden && $('researchSignalsPanel').hidden && !$('researchOutlookPanel').hidden && $('researchFinancePanel').hidden") is True
    assert evaluate("$('researchSignalsTab').hidden && $('researchSignalsTab').tabIndex===-1") is True
    assert evaluate("[...$('researchTabs').querySelectorAll('[role=tab]')].filter(tab=>!tab.hidden).length") == 2
    assert evaluate("qa.calls.every(call=>call.method==='GET')") is True
    assert evaluate("qa.errors") == []
