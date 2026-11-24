"""Independent optimizer journeys in a disposable, synthetic-only Chromium.

The real index, scripts and complete styles are used. Application startup is
suppressed and the API boundary admits only the read-only optimizer endpoints;
no user's session, private configuration, database or provider is accessed.
"""
import base64
import hashlib
import json
from pathlib import Path
import re

import pytest

from test_account_cash_update_qa import browser_wait
from test_native_account_history_qa import chromium


ROOT = Path(__file__).resolve().parents[1]


def optimizer_page(tmp_path, language, source_root=ROOT):
    source = (source_root / "web/app.js").read_text().replace(
        "initializeApp().catch(reportBackgroundError).finally(revealInitializedApp);", "")
    setup = r'''
window.qa={errors:[],calls:[],pending:[],getMode:'ok',postMode:'ok'};
window.addEventListener('error',e=>qa.errors.push(e.message));
window.addEventListener('unhandledrejection',e=>qa.errors.push(String(e.reason)));
qa.makeData=(count=2)=>({
 accounts:[{id:'qa-investment',account_id:'QA 01',username:'Synthetic investment',type:'Investment'},
 {id:'qa-bank',account_id:'BANK EXCLUDED',type:'Bank'}],
 currencies:['ILS','USD'],currency:optimizationView.config.currency||'ILS',period:optimizationView.config.period,
 min_observations:26,max_assets:30,as_of:'2026-11-23',from:'2025-11-21',to:'2026-11-20',
 assets:Array.from({length:count},(_,i)=>({id:'qa-'+i,symbol:'QA'+String(i+1).padStart(2,'0'),
 stock_market:'TASE',name:'Synthetic '+(i+1),currency:'ILS',eligible:true,status:'ok',
 price_count:53,adjusted_available:false,basis:'close',source:'local',from:'2025-11-21',to:'2026-11-20',
 current_weight_percent:100/count})),
 excluded:[{symbol:'USDQA',stock_market:'NASDAQ',reason:'different_currency'},
 {symbol:'SHORTQA',stock_market:'TASE',reason:'short_position'}]
});
qa.result=()=>({status:'ok',assets:qa.data.assets.slice(0,2).map((a,i)=>({...a,historical_return_percent:8+i*6,expected_return_percent:8+i*6})),
 current:{weights:[.6,.4],expected_return_percent:10.4,volatility_percent:12,sharpe:.7},
 solution:{weights:[.5,.5],expected_return_percent:11,volatility_percent:11.1803398875,sharpe:.804984472},
 minimum_variance:{weights:[.5,.5],expected_return_percent:11,volatility_percent:11.1803398875,sharpe:.804984472},
 frontier:[{weights:[.5,.5],expected_return_percent:11,volatility_percent:11.1803398875,sharpe:.804984472},
 {weights:[.4,.6],expected_return_percent:11.6,volatility_percent:12.64911064,sharpe:.75894664}],
 observations:52,from:'2025-11-21',to:'2026-11-20',requested_from:'2023-11-23',requested_to:'2026-11-23',
 annualization:52,basis:'close',currency:'ILS',shrinkage_percent:10,warnings:['unadjusted_prices'],
 feasible_return_range:{min_percent:8,max_percent:14},covariance_status:'positive_definite',
 intervals:[{from:'2025-11-21',to:'2025-11-28'}]});
api=(path,options={})=>{
 if(!path.startsWith('/api/portfolio/optimization'))throw Error('Unexpected fixture API '+path);
 const post=options.method==='POST',mode=post?qa.postMode:qa.getMode;
 const call={path,method:options.method||'GET',body:options.body?JSON.parse(options.body):null};qa.calls.push(call);
 if(mode==='hold')return new Promise((resolve,reject)=>qa.pending.push({resolve,reject,call}));
 if(mode==='error')return Promise.reject(Error('Synthetic private diagnostic must not be displayed'));
 return Promise.resolve(structuredClone(post?qa.result():qa.data));
};
saveDashboardSettings=()=>{};appLog=()=>{};appWarn=()=>{};
loadLocalAccounts=async()=>{};loadFamilyMembers=async()=>{};loadReports=async()=>{};
state.auth.user={id:'synthetic-reader',username:'QA',role:'Viewer'};
state.language=QA_LANGUAGE;state.baseCurrency='ILS';state.portfolioReady=true;
document.documentElement.lang=state.language;document.documentElement.dir=state.language==='he'?'rtl':'ltr';
$('authOverlay').hidden=true;$('appShell').inert=false;$('appShell').removeAttribute('aria-hidden');revealInitializedApp();
PortfolioI18n.applyToDocument(state.language);
$('analyticsBoard').innerHTML='<button id="qa-open">'+optimizationText('Mean–Variance Optimization')+'</button>';
$('qa-open').onclick=()=>openModal('optimizationModal',$('qa-open'));
qa.seed=(count=2)=>{resetOptimization();qa.data=qa.makeData(count);qa.getMode='ok';qa.postMode='ok';
 optimizationView.config.currency='ILS';optimizationView.data=structuredClone(qa.data);
 optimizationView.accounts=qa.data.accounts.filter(a=>a.type==='Investment');optimizationView.currencies=qa.data.currencies;
 optimizationView.initialized=true;optimizationView.selected=qa.data.assets.slice(0,30).map(a=>a.id);renderOptimization();};
qa.seed();PortfolioI18n.observe();qa.ready=true;
'''.replace("QA_LANGUAGE", json.dumps(language))
    modified = tmp_path / "optimizer-app.js"
    modified.write_text(source + "\n" + setup)
    page = (source_root / "web/index.html").read_text()
    page = re.sub(r'<script src="https://[^\"]+"></script>', '', page)
    # Keep complete cascade. Fonts use the same CSS import as the actual app.
    for relative in set(re.findall(r'(?:src|href)="/([^"?]+)(?:\?[^\"]*)?"', page)):
        asset = source_root / "web" / relative
        if not asset.exists():
            continue
        if relative == "app.js":
            asset = modified
        elif relative.endswith(".css"):
            def local_url(match):
                image = source_root / "web" / match[2].split("?", 1)[0]
                return 'url("' + image.as_uri() + '")' if image.exists() else match[0]
            copied_css = tmp_path / Path(relative).name
            copied_css.write_text(re.sub(r'''url\((["']?)/([^"')]+)\1\)''', local_url, asset.read_text()))
            asset = copied_css
        page = re.sub(r'(["\'])/' + re.escape(relative) + r'(?:\?[^"\']*)?(["\'])',
                      lambda match: match[1] + asset.as_uri() + match[2], page)
    target = tmp_path / "optimizer.html"
    target.write_text(page)
    return target


def press(command, key, code, number, modifiers=0):
    event = dict(key=key, code=code, windowsVirtualKeyCode=number, modifiers=modifiers)
    if key == "Enter":
        event["text"] = "\r"
    command("Input.dispatchKeyEvent", {"type": "keyDown", **event})
    command("Input.dispatchKeyEvent", {"type": "keyUp", **event})


def click(command, evaluate, selector):
    query = "document.querySelector(" + json.dumps(selector) + ")"
    evaluate(query + ".scrollIntoView({block:'center',behavior:'instant'})")
    evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
    point = evaluate("(()=>{const e=" + query + ",r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;return{x,y,hit:e.contains(document.elementFromPoint(x,y))};})()")
    assert point.pop("hit"), selector
    command("Input.dispatchMouseEvent", {"type": "mousePressed", "button": "left", "clickCount": 1, **point})
    command("Input.dispatchMouseEvent", {"type": "mouseReleased", "button": "left", "clickCount": 1, **point})


def edit(command, evaluate, selector, value):
    evaluate("(()=>{let e=document.querySelector(" + json.dumps(selector) + ");for(let p=e?.parentElement;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true;})()")
    evaluate("document.querySelector(" + json.dumps(selector) + ").scrollIntoView({block:'center',behavior:'instant'})")
    evaluate("document.querySelector(" + json.dumps(selector) + ").focus()")
    press(command, "a", "KeyA", 65, modifiers=2)
    press(command, "Backspace", "Backspace", 8)
    if value:
        command("Input.insertText", {"text": value})


def choose_goal(command, evaluate):
    if evaluate("optimizationView.step") != "goal":
        click(command, evaluate, "#optimizationStep-goal")
    assert evaluate("optimizationView.step") == "goal"


def choose_assets(command, evaluate):
    if evaluate("optimizationView.step") != "assets":
        click(command, evaluate, "#optimizationStep-assets")
    assert evaluate("optimizationView.step") == "assets"


def start(tmp_path, chromium, language="en", width=1187, height=1000):
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": optimizer_page(tmp_path, language).as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true||!!window.qa?.errors?.length")
    assert evaluate("qa.errors") == []
    click(command, evaluate, "#qa-open")
    browser_wait(evaluate, "optimizationView.loading", False)
    evaluate("document.fonts.ready.then(()=>true)")
    return command, evaluate


@pytest.mark.parametrize("language", ["en", "he"])
def test_count_boundaries_cap_and_live_recovery(tmp_path, chromium, language):
    command, evaluate = start(tmp_path, chromium, language)
    for count in [0, 1]:
        evaluate(f"qa.seed({count})")
        assert evaluate("$('optimizationContinue').disabled") is True
        assert evaluate("$('optimizationContent').innerText.length") > 100
    evaluate("qa.seed(2)")
    assert evaluate("optimizationView.step") == "assets"
    assert evaluate("$('optimizationContinue').disabled") is False
    choose_goal(command, evaluate)
    assert evaluate("$('optimizationRun').disabled") is False
    edit(command, evaluate, "#optimizationMaxWeight", "49")
    assert evaluate("$('optimizationRun').disabled") is True
    assert evaluate("document.activeElement.id") == "optimizationMaxWeight"
    edit(command, evaluate, "#optimizationMaxWeight", "50")
    assert evaluate("$('optimizationRun').disabled") is False
    evaluate("qa.seed(3)")
    choose_goal(command, evaluate)
    edit(command, evaluate, "#optimizationMaxWeight", "33.33")
    assert evaluate("$('optimizationRun').disabled") is True
    assert "33.34" in evaluate("$('optimizationContent').innerText")
    edit(command, evaluate, "#optimizationMaxWeight", "33.34")
    assert evaluate("$('optimizationRun').disabled") is False
    evaluate("qa.seed(31)")
    click(command, evaluate, '[data-optimization-asset="qa-30"]')
    assert evaluate("optimizationView.selected.length") == 31
    assert evaluate("$('optimizationContinue').disabled") is True
    assert evaluate("document.activeElement.dataset.optimizationAsset") == "qa-30"
    click(command, evaluate, '[data-optimization-asset="qa-30"]')
    assert evaluate("$('optimizationContinue').disabled") is False
    choose_goal(command, evaluate)
    assert evaluate("$('optimizationRun').disabled") is False
    assert evaluate("qa.calls.filter(c=>c.method==='POST').length") == 0
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language", ["en", "he"])
def test_numeric_overrides_keyboard_and_preserved_api_units(tmp_path, chromium, language):
    command, evaluate = start(tmp_path, chromium, language)
    choose_goal(command, evaluate)
    edit(command, evaluate, "#optimizationRiskFree", "")
    assert evaluate("$('optimizationRun').disabled") is True
    edit(command, evaluate, "#optimizationRiskFree", "2.5")
    edit(command, evaluate, '[data-optimization-return="qa-0"]', "0")
    assert evaluate("$('optimizationRun').disabled") is False
    assert evaluate("document.activeElement.dataset.optimizationReturn") == "qa-0"
    choose_assets(command, evaluate)
    evaluate("document.querySelector('[data-optimization-asset=\"qa-1\"]').focus()")
    press(command, " ", "Space", 32)
    assert evaluate("optimizationView.selected") == ["qa-0"]
    assert evaluate("document.activeElement.dataset.optimizationAsset") == "qa-1"
    press(command, " ", "Space", 32)
    assert evaluate("optimizationView.selected") == ["qa-0", "qa-1"]
    choose_goal(command, evaluate)
    evaluate("$('optimizationMaxWeight').focus()")
    press(command, "Tab", "Tab", 9)
    assert evaluate("$('optimizationGoalView').contains(document.activeElement)&&document.activeElement!==$('optimizationMaxWeight')") is True
    evaluate("$('optimizationRun').focus()")
    press(command, "Enter", "Enter", 13)
    browser_wait(evaluate, "optimizationView.calculating", False)
    call = evaluate("qa.calls.filter(c=>c.method==='POST').at(-1)")
    assert call["path"] == "/api/portfolio/optimization"
    assert call["body"]["risk_free_rate_percent"] == 2.5
    assert call["body"]["max_weight_percent"] == 100
    assert call["body"]["expected_returns"] == {"qa-0": 0}
    assert call["body"]["asset_ids"] == ["qa-0", "qa-1"]
    assert evaluate("document.activeElement.id") == "optimizationResultTitle"
    assert evaluate("optimizationView.result.status") == "ok"
    click(command, evaluate, "#optimizationFrontier > summary")
    evaluate("document.querySelector('circle[data-optimization-point=\"1\"]').focus()")
    press(command, "Enter", "Enter", 13)
    assert evaluate("optimizationView.activePoint") == "1"
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language", ["en", "he"])
def test_objective_specific_validation_calculation_error_and_close(tmp_path, chromium, language):
    command, evaluate = start(tmp_path, chromium, language)
    choose_goal(command, evaluate)
    evaluate("$('optimizationObjective').value='target_return';$('optimizationObjective').dispatchEvent(new Event('change',{bubbles:true}))")
    assert evaluate("$('optimizationRun').disabled") is True
    edit(command, evaluate, "#optimizationTarget", "12.5")
    assert evaluate("$('optimizationRun').disabled") is False
    edit(command, evaluate, '[data-optimization-return="qa-0"]', "10001")
    assert evaluate("$('optimizationRun').disabled") is True
    edit(command, evaluate, '[data-optimization-return="qa-0"]', "-5.25")
    assert evaluate("$('optimizationRun').disabled") is False
    evaluate("qa.postMode='hold'")
    click(command, evaluate, "#optimizationRun")
    assert evaluate("optimizationView.calculating") is True
    assert evaluate("$('optimizationRun').disabled&&$('optimizationStep-assets').disabled") is True
    evaluate("qa.pending.shift().reject(Error('Synthetic private diagnostic'))")
    browser_wait(evaluate, "optimizationView.calculating", False)
    assert evaluate("$('optimizationTarget').value") == "12.5"
    assert evaluate("document.querySelector('[data-optimization-return=\"qa-0\"]').value") == "-5.25"
    assert evaluate("document.activeElement.id") == "optimizationRun"
    text = evaluate("$('optimizationContent').innerText")
    assert "private diagnostic" not in text
    assert ("retry" in text.lower()) if language == "en" else ("שוב" in text)
    evaluate("qa.postMode='ok'")
    click(command, evaluate, "#optimizationRun")
    browser_wait(evaluate, "optimizationView.calculating", False)
    assert evaluate("optimizationView.result.status") == "ok"
    assert evaluate("qa.calls.filter(c=>c.method==='POST').at(-1).body.target_return_percent") == 12.5
    press(command, "Escape", "Escape", 27)
    assert evaluate("$('optimizationModal').hidden") is True
    browser_wait(evaluate, "document.activeElement.id", "qa-open")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language", ["en", "he"])
def test_reload_error_loading_drafts_and_late_response(tmp_path, chromium, language):
    command, evaluate = start(tmp_path, chromium, language)
    choose_goal(command, evaluate)
    edit(command, evaluate, '[data-optimization-return="qa-0"]', "12.5")
    choose_assets(command, evaluate)
    click(command, evaluate, '[data-optimization-asset="qa-1"]')
    evaluate("qa.getMode='error'")
    click(command, evaluate, "#optimizationReload")
    browser_wait(evaluate, "optimizationView.loading", False)
    assert evaluate("optimizationView.overrides['qa-0']") == "12.5"
    assert evaluate("optimizationView.selected") == ["qa-0"]
    text = evaluate("$('optimizationContent').innerText")
    assert "private diagnostic" not in text
    assert ("retry" in text.lower()) if language == "en" else ("שוב" in text)
    evaluate("qa.getMode='hold'")
    click(command, evaluate, "#optimizationReload")
    assert evaluate("optimizationView.loading") is True
    assert evaluate("$('optimizationReload').disabled") is True
    assert evaluate("$('optimizationContinue').disabled") is True
    evaluate("qa.pending.shift().resolve(structuredClone(qa.data))")
    browser_wait(evaluate, "optimizationView.loading", False)
    assert evaluate("optimizationView.selected") == ["qa-0"]
    assert evaluate("optimizationView.overrides['qa-0']") == "12.5"
    evaluate("qa.getMode='ok';$('optimizationPeriod').value='1y';$('optimizationPeriod').dispatchEvent(new Event('change',{bubbles:true}))")
    browser_wait(evaluate, "optimizationView.loading", False)
    assert evaluate("optimizationView.selected") == ["qa-0", "qa-1"]
    assert evaluate("optimizationView.overrides['qa-0']||''") == ""
    evaluate("$('optimizationPeriod').value='3y';$('optimizationPeriod').dispatchEvent(new Event('change',{bubbles:true}))")
    browser_wait(evaluate, "optimizationView.loading", False)
    assert evaluate("optimizationView.selected") == ["qa-0"]
    assert evaluate("optimizationView.overrides['qa-0']") == "12.5"
    evaluate("qa.getMode='hold';qa.first=loadOptimization();qa.second=loadOptimization();qa.pending[1].resolve(structuredClone(qa.data))")
    browser_wait(evaluate, "optimizationView.loading", False)
    evaluate("qa.pending[0].resolve({...qa.data,assets:[]});Promise.all([qa.first,qa.second])")
    assert evaluate("optimizationView.data.assets.length") == 2
    assert all(call["path"].startswith("/api/portfolio/optimization") for call in evaluate("qa.calls"))
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language", ["en", "he"])
@pytest.mark.parametrize("width,height", [(1440, 1000), (1187, 660), (720, 500), (390, 844)])
def test_full_styles_reflow_fields_and_language(tmp_path, chromium, language, width, height):
    command, evaluate = start(tmp_path, chromium, language, width, height)
    evaluate("qa.seed(1);qa.data.assets[0].symbol='5139324';qa.data.assets[0].name='';qa.data.assets[0].price_count=33;qa.data.assets[0].from='2026-10-07';qa.data.assets[0].to='2026-11-23';optimizationView.data=structuredClone(qa.data);renderOptimization()")
    metrics = evaluate(r'''(()=>{
const card=$('optimizationModal').querySelector('.modal-card'),r=card.getBoundingClientRect();
const titleRange=document.createRange();titleRange.selectNodeContents($('optimizationTitle'));
const title=titleRange.getBoundingClientRect(),home=$('optimizationModal').querySelector('.modal-home-link')?.getBoundingClientRect();
const titleHomeOverlap=home?Math.max(0,Math.min(title.right,home.right)-Math.max(title.left,home.left))*Math.max(0,Math.min(title.bottom,home.bottom)-Math.max(title.top,home.top)):0;
const titleHomeOverlapHeight=home?Math.max(0,Math.min(title.bottom,home.bottom)-Math.max(title.top,home.top)):0;
const run=$('optimizationContinue').getBoundingClientRect();
const visible=e=>e.getBoundingClientRect().width>0&&e.getBoundingClientRect().height>0;
const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');
const fields=[...$('optimizationContent').querySelectorAll('input:not([type=checkbox]),select')].filter(visible).map(e=>{
 const s=getComputedStyle(e),b=e.getBoundingClientRect();ctx.font=s.font;
 const text=e.tagName==='SELECT'?e.selectedOptions[0]?.textContent:(e.value||e.placeholder);
 return{id:e.id||e.dataset.optimizationReturn,text,width:b.width,available:e.clientWidth-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight),needed:ctx.measureText(text||'').width,
 left:b.left,right:b.right,label:e.labels?.length||!!e.getAttribute('aria-label')};
});
const headers=[...$('optimizationContent').querySelectorAll('.optimization-table thead th')].filter(e=>e.closest('thead').getBoundingClientRect().width>2).map(e=>{
 const s=getComputedStyle(e);ctx.font=s.font;let text=[...e.childNodes].filter(n=>n.nodeType===Node.TEXT_NODE).map(n=>n.textContent).join(' ');
 if(s.textTransform==='uppercase')text=text.toUpperCase();
 return{text,available:e.clientWidth-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight),needed:Math.max(0,...text.trim().split(/\s+/).map(word=>ctx.measureText(word).width))};
});
return{viewport:innerWidth,height:innerHeight,document:document.documentElement.scrollWidth,card:{left:r.left,right:r.right,width:r.width},titleHomeOverlap,titleHomeOverlapHeight,titleBottom:title.bottom,run:{top:run.top,bottom:run.bottom},fields,headers,
 fonts:{status:document.fonts.status,inter:document.fonts.check('14px Inter'),hebrew:document.fonts.check('14px "Noto Sans Hebrew"'),faces:[...document.fonts].map(f=>({family:f.family,status:f.status}))},text:$('optimizationContent').innerText};
})()''')
    # Preserve failed as well as passing layout evidence for defect handoffs.
    evidence = tmp_path / f"optimizer-{language}-{width}.json"
    metrics["source_sha256"] = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                               for name in ["web/optimization-ui.js", "web/optimization.css", "web/index.html", "web/i18n.js"]}
    evidence.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    screenshot = command("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
    evidence.with_suffix(".png").write_bytes(base64.b64decode(screenshot["data"]))
    assert metrics["viewport"] == width
    assert metrics["document"] <= width + 1, metrics
    assert metrics["card"]["left"] >= -1 and metrics["card"]["right"] <= width + 1, metrics
    # A one-pixel overlap of empty font ascent boxes is visually clear in the
    # Hebrew mobile render. Actual desktop title obstruction was 20+px deep.
    assert metrics["titleHomeOverlap"] <= 0.5 or metrics["titleHomeOverlapHeight"] <= 1, metrics
    if width == 1187:
        assert metrics["titleBottom"] < metrics["run"]["top"] < metrics["run"]["bottom"] <= height, metrics
    for field in metrics["fields"]:
        assert field["label"], field
        assert field["available"] >= field["needed"] + 12, field
        assert field["width"] >= 100, field
    for header in metrics["headers"]:
        assert header["available"] >= header["needed"], header
    assert "07/10/2026" in metrics["text"] and "23/11/2026" in metrics["text"]
    if language == "en":
        assert not re.search(r"[א-ת]", metrics["text"])
    else:
        for forbidden in ["Reload saved history", "Current weight", "Optimize", "selected assets", "Use historical", "Unadjusted", "Excluded holdings"]:
            assert forbidden not in metrics["text"]
    help_paragraphs = evaluate("[...[...document.querySelectorAll('.help-feature')].find(e=>e.querySelector('h3')?.textContent===t('Portfolio Optimization')).querySelectorAll('p')].map(e=>e.textContent)")
    assert len(help_paragraphs) >= 8
    assert "33.34%" in " ".join(help_paragraphs) and "33.33%" in " ".join(help_paragraphs)
    for paragraph in help_paragraphs:
        assert bool(re.search(r"[א-ת]", paragraph)) == (language == "he"), paragraph
    # The short original viewport and mobile must expose the action through
    # the dialog's scroll area, then return to a reachable close control.
    scroll_before = evaluate("document.scrollingElement.scrollTop")
    evaluate("$('optimizationContinue').scrollIntoView({block:'center',behavior:'instant'})")
    evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
    action = evaluate("(()=>{const e=$('optimizationContinue'),r=e.getBoundingClientRect(),p=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return{top:r.top,bottom:r.bottom,hit:p===e||e.contains(p),scroll:document.scrollingElement.scrollTop};})()")
    assert 0 <= action["top"] < action["bottom"] <= height, action
    assert action["hit"] is True, action
    assert action["scroll"] == scroll_before, action
    # Focused values must remain visible above any compact sticky action area.
    evaluate("qa.seed(2)")
    choose_goal(command, evaluate)
    for selector, value in [("#optimizationMaxWeight", "100"), ("#optimizationRiskFree", "-10000"), ('[data-optimization-return="qa-0"]', "-10000")]:
        edit(command, evaluate, selector, value)
        evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        focused = evaluate("(()=>{const e=document.activeElement,r=e.getBoundingClientRect(),s=getComputedStyle(e),c=document.createElement('canvas').getContext('2d');c.font=s.font;return{top:r.top,bottom:r.bottom,hit:document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===e,value:e.value,available:e.clientWidth-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight),needed:c.measureText(e.value).width};})()")
        assert focused["value"] == value, focused
        assert 0 <= focused["top"] < focused["bottom"] <= height and focused["hit"], focused
        assert focused["available"] >= focused["needed"] + 12, focused
    click(command, evaluate, "#optimizationModal [data-close].icon-button")
    browser_wait(evaluate, "$('optimizationModal').hidden", True)
    browser_wait(evaluate, "document.activeElement.id", "qa-open")
    assert evaluate("qa.errors") == []
