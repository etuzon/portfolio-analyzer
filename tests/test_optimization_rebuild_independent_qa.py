"""Independent acceptance evidence for the rebuilt allocation workspace.

The browser uses the complete application document/styles/scripts with startup
suppressed and an explicit, read-only synthetic API. The numerical oracle starts
with 82 dated prices per asset (81 identical weekly intervals), not copied UI
outputs. No private configuration, runtime portfolio, or provider is accessed.
"""
import base64
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
import re

import numpy as np
import pytest

from app.models import Ohlcv
from app.optimization_data import optimization_universe, optimize_portfolio
from test_optimization_data import Hub, Store, holding
from test_optimization_ux_independent_qa import click, edit, optimizer_page, press
from test_native_account_history_qa import chromium
from test_account_cash_update_qa import browser_wait


ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / ".runtime" / "optimization-rebuild-independent-qa"
TODAY = date(2026, 11, 23)
SOURCE_FILES = ["web/optimization-ui.js", "web/optimization.css", "web/index.html", "web/i18n.js", "app/optimization_data.py"]


def raw_fixture(*, selected_indices=None, overrides=None, current_weights=None, max_weight=100):
    """Orthogonal weekly shocks give an independent closed-form min-var oracle."""
    count, observations = 19, 81
    means = np.array([-.12 + .02 * i for i in range(count)])
    volatilities = np.array([.1 + .012 * i for i in range(count)])
    t = np.arange(observations)
    # Scale sample variance, rather than population variance, to each target.
    panel = np.column_stack([
        means[i] / 52 + volatilities[i] / np.sqrt(52) *
        np.sqrt(2 * (observations - 1) / observations) *
        np.sin(2 * np.pi * (i + 1) * t / observations)
        for i in range(count)
    ])
    end = date(2026, 11, 20)
    histories, positions = {}, []
    intended_weights = np.array([.01] * 18 + [.82] if current_weights is None else current_weights)
    for i in range(count):
        symbol = f"QA{i + 1:02}"
        prices = np.r_[100., 100 * np.cumprod(1 + panel[:, i])]
        histories[symbol] = [Ohlcv(end - timedelta(weeks=observations - j), p, p, p, p, p, 100)
                             for j, p in enumerate(prices)]
        positions.append(holding(symbol, name=f"Synthetic company {i + 1:02} — diversified examples only",
                                 quantity=float(intended_weights[i] * 100_000 / prices[-1])))
    # Outside-scope holdings are visible as exclusions and never silently mixed.
    positions += [holding("QAOTHER", currency="ILS", stock_market="TASE"),
                  holding("QASHORT", quantity=-2)]
    store, hub = Store(positions), Hub(histories)
    universe = optimization_universe(store, hub, currency="USD", today=TODAY)
    indices = range(count) if selected_indices is None else selected_indices
    payload = dict(account_id="", period="3y", currency="USD", objective="min_variance",
                   asset_ids=[universe["assets"][i]["id"] for i in indices], max_weight_percent=max_weight,
                   risk_free_rate_percent=0, shrinkage_percent=10,
                   expected_returns={universe["assets"][i]["id"]: value for i, value in (overrides or {}).items()})
    result = optimize_portfolio(store, hub, payload, today=TODAY)
    return universe, result, panel, intended_weights, means, volatilities, payload


def source_hashes():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCE_FILES}


def evidence(command, evaluate, name):
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    metadata = evaluate(r'''(()=>({
      viewport:{width:innerWidth,height:innerHeight},direction:document.documentElement.dir,
      documentWidth:document.documentElement.scrollWidth,
      text:$('optimizationContent').innerText,errors:qa.errors,calls:qa.calls,
      fonts:{status:document.fonts.status,inter:document.fonts.check('14px Inter'),
             hebrew:document.fonts.check('14px "Noto Sans Hebrew"'),
             faces:[...document.fonts].map(f=>({family:f.family,status:f.status}))}
    }))()''')
    metadata["source_sha256"] = source_hashes()
    (ARTIFACTS / f"{name}.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
    shot = command("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
    (ARTIFACTS / f"{name}.png").write_bytes(base64.b64decode(shot["data"]))
    return metadata


def start_rebuild(tmp_path, chromium, language="en", width=1187, height=660):
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": height,
                                                   "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": optimizer_page(tmp_path, language).as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true||!!window.qa?.errors?.length")
    assert evaluate("qa.errors") == []
    universe, result, *_ = raw_fixture()
    evaluate("resetOptimization();qa.data=" + json.dumps(universe) + ";qa.frozenResult=" + json.dumps(result) + r''';
      qa.result=()=>structuredClone(qa.frozenResult);
      optimizationView.config.currency='USD';optimizationView.data=structuredClone(qa.data);
      optimizationView.accounts=qa.data.accounts;optimizationView.currencies=qa.data.currencies;
      optimizationView.initialized=true;optimizationView.selected=qa.data.assets.map(a=>a.id);
      renderOptimization();
    ''')
    click(command, evaluate, "#qa-open")
    browser_wait(evaluate, "optimizationView.loading", False)
    evaluate("document.fonts.ready.then(()=>true)")
    return command, evaluate


def test_raw_19_asset_81_week_returns_independent_closed_form_and_scope():
    universe, result, raw, current_w, mu, vol, payload = raw_fixture()
    assert len(universe["assets"]) == 19
    assert {row["price_count"] for row in universe["assets"]} == {82}
    assert result["status"] == "ok" and result["observations"] == 81
    assert len(result["intervals"]) == 81
    assert {a["reason"] for a in universe["excluded"]} == {"different_currency", "short_position"}
    # Expected means/covariances derive directly from the synthetic price model.
    sample = np.cov(raw, rowvar=False, ddof=1) * 52
    assert sample == pytest.approx(np.diag(vol * vol), abs=1e-12)
    covariance = .9 * sample + .1 * np.diag(np.diag(sample))
    expected_w = 1 / vol ** 2
    expected_w /= expected_w.sum()
    assert result["covariance"] == pytest.approx(covariance)
    assert result["solution"]["weights"] == pytest.approx(expected_w, abs=3e-6)
    assert result["current"]["weights"] == pytest.approx(current_w)
    for key, w in [("solution", expected_w), ("current", current_w)]:
        expected_return = float(mu @ w)
        expected_vol = float(np.sqrt(w @ covariance @ w))
        assert result[key]["expected_return_percent"] == pytest.approx(expected_return * 100, abs=1e-5)
        assert result[key]["volatility_percent"] == pytest.approx(expected_vol * 100, abs=1e-5)
        assert result[key]["sharpe"] == pytest.approx(expected_return / expected_vol, abs=1e-5)
    assert result["solution"]["expected_return_percent"] < 0 < result["current"]["expected_return_percent"]
    assert result["solution"]["volatility_percent"] < result["current"]["volatility_percent"]
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    record = dict(universe=universe, result=result, payload=payload, weekly_simple_returns=raw.tolist(),
                  expected_min_variance_weights=expected_w.tolist(), expected_current_weights=current_w.tolist(),
                  expected_annual_means=mu.tolist(), expected_annual_volatilities=vol.tolist(),
                  source_sha256=source_hashes())
    (ARTIFACTS / "raw-19-asset-81-return-fixture.json").write_text(json.dumps(record, indent=2))


def visible_text(evaluate, selector="#optimizationContent"):
    return evaluate("document.querySelector(" + json.dumps(selector) + ").innerText")


def display_number(value):
    """The application uses up to two decimals, with no mandatory trailing0s."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def settle(evaluate):
    evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")


def open_details(command, evaluate, selector):
    if not evaluate("document.querySelector(" + json.dumps(selector) + ").open"):
        click(command, evaluate, selector + " > summary")


def assert_viewport(evaluate):
    dimensions = evaluate(r'''(()=>{const r=$('optimizationModal').querySelector('.modal-card').getBoundingClientRect();
      return{width:innerWidth,height:innerHeight,documentWidth:document.documentElement.scrollWidth,
             left:r.left,right:r.right,top:r.top,bottom:r.bottom};})()''')
    assert dimensions["documentWidth"] <= dimensions["width"] + 1, dimensions
    assert -1 <= dimensions["left"] < dimensions["right"] <= dimensions["width"] + 1, dimensions
    assert -1 <= dimensions["top"] < dimensions["bottom"] <= dimensions["height"] + 1, dimensions


def assert_native_field_labels(evaluate):
    fields = evaluate(r'''[...$('optimizationContent').querySelectorAll('input:not([type=checkbox]),select')]
      .filter(e=>e.checkVisibility()).map(e=>({id:e.id,labels:e.labels?.length || 0,
        bound:[...(e.labels || [])].some(l=>l.control===e),insideLabel:!!e.closest('label'),
        ariaLabel:e.getAttribute('aria-label'),width:e.getBoundingClientRect().width}))''')
    assert fields
    for field in fields:
        if field["insideLabel"]:
            assert field["labels"] > 0 and field["bound"], field
        else:
            assert field["ariaLabel"], field
        assert field["width"] >= 100, field


@pytest.mark.parametrize("language", ["en", "he"])
@pytest.mark.parametrize("width,height", [(1440, 1000), (1187, 660), (720, 500), (390, 844)])
def test_novice_19_asset_journey_full_styles_scroll_and_result(tmp_path, chromium, language, width, height):
    command, evaluate = start_rebuild(tmp_path, chromium, language, width, height)
    prefix = f"{language}-{width}x{height}"
    initial = evidence(command, evaluate, prefix + "-assets")
    assert_viewport(evaluate)
    assert_native_field_labels(evaluate)
    assert evaluate("$('optimizationStep-assets').getAttribute('aria-pressed')") == "true"
    assert evaluate("$('optimizationStep-results').disabled") is True
    assert "Synthetic company 01" in initial["text"]
    assert evaluate("document.querySelectorAll('.optimization-table tbody tr').length") == 19
    assert evaluate("$('optimizationReturns').getBoundingClientRect().height") == 0
    assert "Continue to goal" in initial["text"] if language == "en" else re.search(r"[א-ת]", evaluate("$('optimizationContinue').textContent"))
    # Move within the list, not the document. Sticky column names (or explicit
    # mobile cell labels) must still tell the user what the numbers mean.
    evaluate("document.querySelector('.optimization-assets-scroll').scrollIntoView({block:'center',behavior:'instant'})")
    settle(evaluate)
    box = evaluate("(()=>{const r=document.querySelector('.optimization-assets-scroll').getBoundingClientRect();return{x:r.x+r.width/2,y:Math.max(20,Math.min(innerHeight-20,r.y+r.height/2))};})()")
    command("Input.dispatchMouseEvent", {"type": "mouseWheel", "deltaX": 0, "deltaY": 700, **box})
    settle(evaluate)
    context = evaluate(r'''(()=>{const s=document.querySelector('.optimization-assets-scroll'),r=s.getBoundingClientRect(),
      heads=[...s.querySelectorAll('thead th')].map(e=>({text:e.textContent,top:e.getBoundingClientRect().top,
           bottom:e.getBoundingClientRect().bottom,position:getComputedStyle(e).position}));
      return{scroll:s.scrollTop,scrollable:s.scrollHeight>s.clientHeight+2,top:r.top,bottom:r.bottom,
             heads,labels:[...s.querySelectorAll('.optimization-cell-label')].filter(e=>e.getBoundingClientRect().height>0).map(e=>e.textContent)};})()''')
    if context["scrollable"]:
        assert context["scroll"] > 0, context
    if width > 720:
        assert all(h["position"] == "sticky" for h in context["heads"]), context
        assert all(context["top"] - 2 <= h["top"] < h["bottom"] <= context["bottom"] for h in context["heads"]), context
    else:
        assert context["labels"], context
    evidence(command, evaluate, prefix + "-assets-mid-scroll")
    click(command, evaluate, "#optimizationContinue")
    assert evaluate("optimizationView.step") == "goal"
    assert evaluate("document.activeElement.id") == "optimizationGoalTitle"
    goal = evidence(command, evaluate, prefix + "-goal")
    assert_viewport(evaluate)
    assert_native_field_labels(evaluate)
    assert evaluate("$('optimizationReturns').open") is False
    assert evaluate("$('optimizationAdvanced').open") is False
    assert evaluate("$('optimizationRun').disabled") is False
    assert evaluate("$('optimizationGoalExplanation').textContent.length") > 60
    # The comparison is obtained through the real submit handler, with the API
    # boundary returning the actual backend result from the raw price fixture.
    click(command, evaluate, "#optimizationRun")
    browser_wait(evaluate, "optimizationView.calculating", False)
    assert evaluate("optimizationView.step") == "results"
    assert evaluate("document.activeElement.id") == "optimizationResultTitle"
    result = evidence(command, evaluate, prefix + "-result-entry")
    assert_viewport(evaluate)
    assert evaluate("(()=>{const s=document.querySelector('.optimization-result-scope').textContent.replace(/[\\u2066-\\u2069]/g,'');return s.includes(optimizationText('All investment accounts'))&&s.includes(currencyDisplayLabel('USD').replace(/[\\u2066-\\u2069]/g,''))&&s.includes('19');})()") is True
    assert evaluate("$('optimizationFrontier').open") is False
    assert evaluate("document.querySelector('.optimization-plot').checkVisibility()") is False
    assert "-1.39%" in result["text"] and "20.58%" in result["text"]
    assert "3.995" not in result["text"]  # precision remains readable
    assert evaluate("document.querySelector('.optimization-negative-return').textContent.length") > 80
    assert evaluate("document.querySelector('.optimization-tradeoff').textContent.length") > 90
    rows = evaluate("[...document.querySelectorAll('.optimization-comparison tbody tr')].map(r=>[...r.querySelectorAll('td')].map(c=>c.textContent))")
    assert "20.58%" in rows[0][0] and "-1.39%" in rows[0][1]
    assert "-21.97" in rows[0][2]
    assert "25.93%" in rows[1][0] and "4%" in rows[1][1]
    assert "-21.93" in rows[1][2]
    assert "0.79" in rows[2][0] and "-0.35" in rows[2][1] and "-1.14" in rows[2][2]
    assert "%" not in rows[2][2]
    # The largest change is the former82% holding, and changes are percentage
    # points. Naming and ordering make the first allocation decision visible.
    first = evaluate("document.querySelector('.optimization-weights tbody tr').innerText")
    assert "Synthetic company 19" in first and "82%" in first and "1.6%" in first and "-80.4" in first
    assert evaluate("document.querySelectorAll('.optimization-weights tbody tr').length") == 19
    evaluate("document.querySelector('.optimization-weights-title').scrollIntoView({block:'start',behavior:'instant'})")
    settle(evaluate)
    evidence(command, evaluate, prefix + "-weights")
    assert len(evaluate("qa.calls.filter(c=>c.method==='POST')")) == 1
    call = evaluate("qa.calls.filter(c=>c.method==='POST')[0]")
    assert call["body"]["currency"] == "USD" and len(call["body"]["asset_ids"]) == 19
    assert call["body"]["expected_returns"] == {}
    if language == "en":
        assert not re.search(r"[א-ת]", initial["text"] + goal["text"] + result["text"])
    else:
        for forbidden in ["Choose assets", "Choose goal", "Review proposal", "Proposed weight", "Annual volatility", "Current selected", "Unavailable", "Percentage points"]:
            assert forbidden not in initial["text"] + goal["text"] + result["text"]
    if not evaluate("$('riskBadgeExplanation').hidden"):
        press(command, "Escape", "Escape", 27)
        assert evaluate("$('optimizationModal').hidden") is False
    press(command, "Escape", "Escape", 27)
    browser_wait(evaluate, "$('optimizationModal').hidden", True)
    browser_wait(evaluate, "document.activeElement.id", "qa-open")
    assert evaluate("qa.errors") == []


def tooltip_box(evaluate):
    return evaluate(r'''(()=>{const p=$('riskBadgeExplanation'),r=p.getBoundingClientRect();return{
      hidden:p.hidden,text:p.textContent,left:r.left,right:r.right,top:r.top,bottom:r.bottom,
      width:innerWidth,height:innerHeight,scroll:p.scrollHeight,client:p.clientHeight,
      direction:getComputedStyle(p).direction,role:p.getAttribute('role')};})()''')


def assert_tooltip(evaluate, language):
    browser_wait(evaluate, "!$('riskBadgeExplanation').hidden")
    box = tooltip_box(evaluate)
    assert len(box["text"]) > 35, box
    assert 0 <= box["left"] < box["right"] <= box["width"], box
    assert 0 <= box["top"] < box["bottom"] <= box["height"] + 1, box
    assert box["role"] == "tooltip", box
    assert box["direction"] == ("rtl" if language == "he" else "ltr"), box
    if language == "he":
        assert re.search(r"[א-ת]", box["text"]), box
        for forbidden in ["Annual volatility", "Sharpe ratio", "Current selected holdings", "matching weekly returns"]:
            assert forbidden not in box["text"], box
    else:
        assert not re.search(r"[א-ת]", box["text"]), box
    return box


def tap(command, evaluate, selector):
    evaluate("document.querySelector(" + json.dumps(selector) + ").scrollIntoView({block:'center',behavior:'instant'})")
    settle(evaluate)
    point = evaluate("(()=>{const r=document.querySelector(" + json.dumps(selector) + ").getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2};})()")
    command("Emulation.setTouchEmulationEnabled", {"enabled": True})
    command("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{**point, "radiusX": 4, "radiusY": 4}]})
    command("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    settle(evaluate)


@pytest.mark.parametrize("language", ["en", "he"])
@pytest.mark.parametrize("width,height", [(1187, 660), (390, 844)])
def test_tooltips_keyboard_hover_touch_chart_numbers_and_consistent_selection(tmp_path, chromium, language, width, height):
    command, evaluate = start_rebuild(tmp_path, chromium, language, width, height)
    # The help before the currency select is reachable through real Shift+Tab.
    evaluate("$('optimizationCurrency').focus()")
    press(command, "Tab", "Tab", 9, modifiers=8)
    assert evaluate("document.activeElement.matches('.optimization-help')") is True
    box = assert_tooltip(evaluate, language)
    assert "currency" in box["text"].lower() if language == "en" else "מטבע" in box["text"]
    assert evaluate("document.activeElement.getAttribute('aria-describedby')") == "riskBadgeExplanation"
    press(command, "Escape", "Escape", 27)
    assert evaluate("$('riskBadgeExplanation').hidden") is True
    assert evaluate("$('optimizationModal').hidden") is False
    # Hover over a header help and then tap it twice to pin and dismiss.
    selector = ".optimization-table thead th:nth-child(3) .optimization-help"
    evaluate("document.querySelector(" + json.dumps(selector) + ").scrollIntoView({block:'center',behavior:'instant'})")
    settle(evaluate)
    point = evaluate("(()=>{const r=document.querySelector(" + json.dumps(selector) + ").getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2};})()")
    if width > 720:
        command("Input.dispatchMouseEvent", {"type": "mouseMoved", **point})
        assert_tooltip(evaluate, language)
        press(command, "Escape", "Escape", 27)
        tap(command, evaluate, selector)
        assert_tooltip(evaluate, language)
        tap(command, evaluate, selector)
        assert evaluate("$('riskBadgeExplanation').hidden") is True
    else:
        selector = ".optimization-table tbody tr:first-child .optimization-cell-label .optimization-help"
        tap(command, evaluate, selector)
        assert_tooltip(evaluate, language)
        tap(command, evaluate, selector)
        assert evaluate("$('riskBadgeExplanation').hidden") is True
    command("Emulation.setTouchEmulationEnabled", {"enabled": False})
    click(command, evaluate, "#optimizationContinue")
    # Explanations accompany the goal and cap; optional return assumptions are
    # disclosed using their actual summary rather than direct DOM mutation.
    goal_helpers = evaluate("[...$('optimizationGoalView').querySelectorAll('.optimization-help')].filter(e=>e.getBoundingClientRect().height>0).length")
    assert goal_helpers >= 2
    open_details(command, evaluate, "#optimizationReturns")
    assert evaluate("$('optimizationOverrideHelp').innerText.length") > 100
    input_id = "#optimizationReturn-0"
    edit(command, evaluate, input_id, "0")
    assert evaluate("optimizationPayload().expected_returns[optimizationView.selected[0]]") == 0
    edit(command, evaluate, input_id, "")
    assert evaluate("optimizationPayload().expected_returns") == {}
    click(command, evaluate, "#optimizationRun")
    browser_wait(evaluate, "optimizationView.calculating", False)
    # Metrics contain genuine explanations, not only repeated labels.
    evaluate("document.querySelector('.optimization-comparison tbody tr:nth-child(3) .optimization-help').focus()")
    box = assert_tooltip(evaluate, language)
    if language == "en":
        for meaning in ["benchmark", "negative", "divided by volatility", "no percent"]:
            assert meaning in box["text"].lower()
    else:
        for meaning in ["ריבית ההשוואה", "שלילי", "חלקי התנודתיות", "ללא יחידת אחוז"]:
            assert meaning in box["text"]
    press(command, "Escape", "Escape", 27)
    open_details(command, evaluate, "#optimizationFrontier")
    evaluate("$('optimizationCurrentPoint').scrollIntoView({block:'center',behavior:'instant'});$('optimizationCurrentPoint').focus()")
    settle(evaluate)
    current = assert_tooltip(evaluate, language)
    for number in ["20.58%", "25.93%", "0.79", "81", "20/11/2026"]:
        assert number in current["text"], current
    evidence(command, evaluate, f"{language}-{width}-chart-current-tooltip")
    press(command, "Escape", "Escape", 27)
    point_index = 3
    evaluate(f"$('optimizationFrontierPoint-{point_index}').focus()")
    alternative = assert_tooltip(evaluate, language)
    universe, result, raw, _, mu, _, _ = raw_fixture()
    chosen = result["frontier"][point_index]
    w = np.asarray(chosen["weights"])
    covariance = np.cov(raw, rowvar=False, ddof=1) * 52
    covariance = .9 * covariance + .1 * np.diag(np.diag(covariance))
    mean = float(mu @ w * 100)
    vol = float(np.sqrt(w @ covariance @ w) * 100)
    for number in [display_number(mean) + "%", display_number(vol) + "%", display_number(mean / vol)]:
        assert number in alternative["text"], alternative
    press(command, "Enter", "Enter", 13)
    assert evaluate("optimizationView.activePoint") == str(point_index)
    assert evaluate("document.activeElement.id") == f"optimizationFrontierPoint-{point_index}"
    assert evaluate("$('optimizationFrontier').open") is True
    cells = evaluate("[...document.querySelectorAll('.optimization-comparison tbody tr')].map(r=>r.querySelectorAll('td')[1].textContent)")
    assert display_number(mean) + "%" in cells[0] and display_number(vol) + "%" in cells[1] and display_number(mean / vol) in cells[2]
    for asset_index in [0, 9, 18]:
        symbol = universe["assets"][asset_index]["symbol"]
        weight_text = evaluate("[...document.querySelectorAll('.optimization-weights tbody tr')].find(r=>r.querySelector('th').textContent.includes(" + json.dumps(symbol) + ")).querySelectorAll('td')[1].textContent")
        assert display_number(w[asset_index] * 100) + "%" in weight_text
    assert evaluate("document.querySelector('.optimization-preview-note').textContent.length") > 60
    press(command, "Escape", "Escape", 27)
    click(command, evaluate, "#optimizationOriginal")
    assert evaluate("optimizationView.activePoint") == "solution"
    assert "-1.39%" in visible_text(evaluate, ".optimization-comparison")
    open_details(command, evaluate, ".optimization-frontier-table")
    evaluate("document.querySelector('.optimization-frontier-table .optimization-data-scroll').scrollIntoView({block:'center',behavior:'instant'});document.querySelector('.optimization-frontier-table .optimization-data-scroll').scrollTop=400")
    settle(evaluate)
    context = evaluate(r'''(()=>{const s=document.querySelector('.optimization-frontier-table .optimization-data-scroll'),r=s.getBoundingClientRect();return{
      top:r.top,bottom:r.bottom,scroll:s.scrollTop,headers:[...s.querySelectorAll('thead th')].map(e=>({text:e.textContent,top:e.getBoundingClientRect().top,bottom:e.getBoundingClientRect().bottom}))};})()''')
    assert context["scroll"] > 0
    assert all(context["top"] - 2 <= header["top"] < header["bottom"] <= context["bottom"] for header in context["headers"]), context
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language", ["en", "he"])
def test_missing_current_zero_sharpe_and_float_dust_never_fabricate_numbers(tmp_path, chromium, language):
    command, evaluate = start_rebuild(tmp_path, chromium, language)
    universe, result, *_ = raw_fixture(selected_indices=[0, 1])
    # Defensive rendering case: an absent current cannot borrow all-displayed
    # input shares. The production API already clears these before feasibility;
    # retaining them here independently verifies the UI invariant.
    result["current"] = None
    result["assets"][0]["current_weight_percent"] = 1
    result["assets"][1]["current_weight_percent"] = 1
    evaluate("$('optimizationContent').innerHTML='';optimizationView.step='results';optimizationView.result=" + json.dumps(result) + ";renderOptimization()")
    unavailable = evaluate("optimizationText('Unavailable')")
    cells = evaluate("[...document.querySelectorAll('.optimization-comparison tbody tr')].map(r=>[...r.querySelectorAll('td')].map(c=>c.textContent))")
    assert all(unavailable in row[0] and unavailable in row[2] for row in cells), cells
    weights = evaluate("[...document.querySelectorAll('.optimization-weights tbody tr')].map(r=>[...r.querySelectorAll('td')].map(c=>c.textContent))")
    assert all(unavailable in row[0] and unavailable in row[2] for row in weights), weights
    assert "1.00%" not in " ".join(" ".join(row) for row in weights), weights
    assert "NaN" not in visible_text(evaluate) and "undefined" not in visible_text(evaluate)
    evidence(command, evaluate, language + "-missing-current")
    # A mathematically zero target can contain harmless negative floating dust.
    # Its sign must agree with the displayed0.00, and undefined Sharpe stays
    # unavailable even though return and volatility are real zeros.
    zero = dict(weights=[.5, .5], expected_return_percent=0, volatility_percent=0, sharpe=None)
    result.update(current=zero, solution={**zero, "expected_return_percent": -2.220446049250313e-15}, frontier=[])
    evaluate("optimizationView.config.objective='target_return';optimizationView.result=" + json.dumps(result) + ";renderOptimization()")
    assert evaluate("document.querySelector('.optimization-negative-return')===null") is True
    assert "-0.00" not in visible_text(evaluate, ".optimization-comparison")
    assert re.search(r"\b0(?:\.0+)?%", visible_text(evaluate, ".optimization-comparison"))
    ratio = evaluate("document.querySelector('.optimization-comparison tbody tr:nth-child(3)').innerText")
    assert ratio.count(unavailable) == 3, ratio
    evidence(command, evaluate, language + "-zero-and-null-sharpe")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language", ["en", "he"])
def test_unselected_override_is_not_claimed_as_selected_assumption_and_selected_zero_is(tmp_path, chromium, language):
    command, evaluate = start_rebuild(tmp_path, chromium, language)
    click(command, evaluate, "#optimizationContinue")
    open_details(command, evaluate, "#optimizationReturns")
    edit(command, evaluate, "#optimizationReturn-0", "5")
    click(command, evaluate, "#optimizationBackAssets")
    click(command, evaluate, "#optimizationAsset-0")
    assert evaluate("optimizationView.selected.length") == 18
    assert evaluate("optimizationView.overrides[qa.data.assets[0].id]") == "5"
    click(command, evaluate, "#optimizationContinue")
    _, result, *_ = raw_fixture(selected_indices=list(range(1, 19)))
    evaluate("qa.frozenResult=" + json.dumps(result))
    click(command, evaluate, "#optimizationRun")
    browser_wait(evaluate, "optimizationView.calculating", False)
    assert evaluate("qa.calls.filter(c=>c.method==='POST').at(-1).body.expected_returns") == {}
    strip = visible_text(evaluate, ".optimization-sample-strip")
    assert evaluate("optimizationText('Using saved-price return estimates')") in strip
    assert evaluate("optimizationText('Using your return assumptions')") not in strip
    click(command, evaluate, "#optimizationStep-assets")
    click(command, evaluate, "#optimizationAsset-0")
    click(command, evaluate, "#optimizationContinue")
    open_details(command, evaluate, "#optimizationReturns")
    edit(command, evaluate, "#optimizationReturn-0", "0")
    _, result, *_ = raw_fixture(overrides={0: 0})
    evaluate("qa.frozenResult=" + json.dumps(result))
    click(command, evaluate, "#optimizationRun")
    browser_wait(evaluate, "optimizationView.calculating", False)
    assert evaluate("qa.calls.filter(c=>c.method==='POST').at(-1).body.expected_returns[qa.data.assets[0].id]") == 0
    assert evaluate("optimizationText('Using your return assumptions')") in visible_text(evaluate, ".optimization-sample-strip")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language", ["en", "he"])
def test_technical_evidence_disclosures_dates_and_affected_help_match_workflow(tmp_path, chromium, language):
    command, evaluate = start_rebuild(tmp_path, chromium, language)
    click(command, evaluate, "#optimizationContinue")
    click(command, evaluate, "#optimizationRun")
    browser_wait(evaluate, "optimizationView.calculating", False)
    selector = ".optimization-results > details.optimization-coverage"
    open_details(command, evaluate, selector)
    open_details(command, evaluate, selector + " > details")
    text = visible_text(evaluate, selector)
    assert "52" in text and "81" in text
    assert "02/05/2025" in text and "20/11/2026" in text
    assert not re.search(r"\b20\d\d-\d\d-\d\d\b", text)
    assert evaluate("document.querySelectorAll(" + json.dumps(selector + " > details tbody tr") + ").length") == 81
    table = selector + " > details .optimization-data-scroll"
    evaluate("document.querySelector(" + json.dumps(table) + ").scrollIntoView({block:'center',behavior:'instant'});document.querySelector(" + json.dumps(table) + ").scrollTop=1000")
    settle(evaluate)
    assert_viewport(evaluate)
    evidence(command, evaluate, language + "-technical-evidence")
    context = evaluate("(()=>{const s=document.querySelector(" + json.dumps(table) + r'''),r=s.getBoundingClientRect();return{
      top:r.top,bottom:r.bottom,scroll:s.scrollTop,width:s.clientWidth,document:s.scrollWidth,
      headers:[...s.querySelectorAll('thead th')].map(e=>({text:e.textContent,top:e.getBoundingClientRect().top,bottom:e.getBoundingClientRect().bottom}))};})()''')
    assert context["scroll"] > 0
    assert context["document"] <= context["width"] + 1, context
    assert all(context["top"] - 2 <= header["top"] < header["bottom"] <= context["bottom"] for header in context["headers"]), context
    help_paragraphs = evaluate("[...[...document.querySelectorAll('.help-feature')].find(e=>e.querySelector('h3')?.textContent===t('Portfolio Optimization')).querySelectorAll('p')].map(e=>e.textContent)")
    assert len(help_paragraphs) >= 6
    combined = " ".join(help_paragraphs)
    assert "33.34%" in combined and "33.33%" in combined and "2" in combined and "30" in combined
    for paragraph in help_paragraphs:
        assert bool(re.search(r"[א-ת]", paragraph)) == (language == "he"), paragraph
    if language == "en":
        for phrase in ["Choose assets", "Choose goal", "Review proposal", "0", "no trades"]:
            assert phrase.lower() in combined.lower(), phrase
        assert re.search(r"tooltip|question.mark help|help icon", combined, re.IGNORECASE)
    else:
        for forbidden in ["Choose assets", "Choose goal", "Review proposal", "Optional return assumptions"]:
            assert forbidden not in combined
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language", ["en", "he"])
def test_new_cap_comparison_is_explained_only_when_current_weights_violate_it(tmp_path, chromium, language):
    command, evaluate = start_rebuild(tmp_path, chromium, language)
    weights = np.full(19, .8 / 17)
    weights[0], weights[8] = .19, .01
    universe, result, _, _, _, vol, payload = raw_fixture(
        selected_indices=[0, 8], current_weights=weights, max_weight=50)
    expected_current = np.sqrt(.95 ** 2 * vol[0] ** 2 + .05 ** 2 * vol[8] ** 2) * 100
    expected_proposed = np.sqrt(.5 ** 2 * vol[0] ** 2 + .5 ** 2 * vol[8] ** 2) * 100
    assert result["current"]["weights"] == pytest.approx([.95, .05])
    assert result["solution"]["weights"] == pytest.approx([.5, .5])
    assert result["current"]["volatility_percent"] == pytest.approx(expected_current)
    assert result["solution"]["volatility_percent"] == pytest.approx(expected_proposed)
    assert expected_proposed > expected_current
    evaluate("qa.data=" + json.dumps(universe) + ";qa.frozenResult=" + json.dumps(result) +
             ";optimizationView.data=structuredClone(qa.data);optimizationView.selected=" + json.dumps(payload["asset_ids"]) + ";renderOptimization()")
    click(command, evaluate, "#optimizationContinue")
    edit(command, evaluate, "#optimizationMaxWeight", "50")
    click(command, evaluate, "#optimizationRun")
    browser_wait(evaluate, "optimizationView.calculating", False)
    note = visible_text(evaluate, ".optimization-cap-comparison")
    assert len(note) > 100
    assert evaluate("!!(document.querySelector('.optimization-cap-comparison').compareDocumentPosition(document.querySelector('.optimization-comparison'))&Node.DOCUMENT_POSITION_FOLLOWING)") is True
    cells = evaluate("[...document.querySelectorAll('.optimization-comparison tbody tr:nth-child(2) td')].map(e=>e.textContent)")
    assert display_number(expected_current) + "%" in cells[0]
    assert display_number(expected_proposed) + "%" in cells[1]
    evidence(command, evaluate, language + "-current-exceeds-new-cap")
    # Equal current weights comply, so the conditional explanation disappears.
    weights[0], weights[8] = .1, .1
    _, compliant, *_ = raw_fixture(selected_indices=[0, 8], current_weights=weights, max_weight=50)
    assert compliant["current"]["weights"] == pytest.approx([.5, .5])
    evaluate("qa.frozenResult=" + json.dumps(compliant))
    click(command, evaluate, "#optimizationStep-goal")
    click(command, evaluate, "#optimizationRun")
    browser_wait(evaluate, "optimizationView.calculating", False)
    assert evaluate("document.querySelector('.optimization-cap-comparison')===null") is True
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language", ["en", "he"])
def test_saved_names_and_resolved_exchange_are_shown_without_fabricated_identity(tmp_path, chromium, language):
    command, evaluate = start_rebuild(tmp_path, chromium, language)
    evaluate("Object.assign(optimizationView.data.assets[0],{name:'Verified saved company',stock_market:'YAHOO',resolved_stock_market:'NYSE'});Object.assign(optimizationView.data.assets[1],{name:'',stock_market:'YAHOO',resolved_stock_market:'',history_identity:'local_only'});renderOptimization()")
    first = visible_text(evaluate, ".optimization-table tbody tr:first-child")
    second = visible_text(evaluate, ".optimization-table tbody tr:nth-child(2)")
    assert "Verified saved company" in first and "QA01 · NYSE" in first and "YAHOO" not in first
    assert "QA02" in second and "YAHOO" not in second
    assert evaluate("optimizationText('Company name unavailable')") in second
    assert "Verified saved company" not in second
    evaluate("$('optimizationAccount').value='a';$('optimizationAccount').dispatchEvent(new Event('change',{bubbles:true}))")
    browser_wait(evaluate, "optimizationView.loading", False)
    click(command, evaluate, "#optimizationContinue")
    click(command, evaluate, "#optimizationRun")
    browser_wait(evaluate, "optimizationView.calculating", False)
    assert evaluate("document.querySelector('.optimization-result-scope').textContent.includes(accountLabel(qa.data.accounts.find(a=>a.id==='a')))") is True
    assert evaluate("document.querySelector('.optimization-result-scope').textContent.includes(optimizationText('All investment accounts'))") is False
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language", ["en", "he"])
@pytest.mark.parametrize("width,height", [(1187, 660), (390, 844)])
def test_dashboard_home_never_obscures_fields_or_table_context_while_scrolling(tmp_path, chromium, language, width, height):
    command, evaluate = start_rebuild(tmp_path, chromium, language, width, height)
    assert evaluate("$('optimizationModal').querySelector('.optimization-home-link').checkVisibility()") is True
    stages = ["assets", "goal", "results"]
    for stage in stages:
        if stage == "goal":
            click(command, evaluate, "#optimizationContinue")
            open_details(command, evaluate, "#optimizationReturns")
            open_details(command, evaluate, "#optimizationAdvanced")
        elif stage == "results":
            click(command, evaluate, "#optimizationRun")
            browser_wait(evaluate, "optimizationView.calculating", False)
        collisions = evaluate(r'''(()=>{const modal=$('optimizationModal'),card=modal.querySelector('.modal-card'),home=modal.querySelector('.optimization-home-link');
          const failures=[],max=Math.max(0,card.scrollHeight-card.clientHeight),positions=[0,...Array.from({length:Math.ceil(max/30)},(_,i)=>Math.min(max,(i+1)*30))];
          for(const top of positions){card.scrollTop=top;const h=home.getBoundingClientRect(),cr=card.getBoundingClientRect();
            // A header-flow home link may scroll out of the card; that is safe.
            const clip={left:Math.max(0,cr.left),right:Math.min(innerWidth,cr.right),top:Math.max(0,cr.top),bottom:Math.min(innerHeight,cr.bottom)};
            const ht=Math.max(h.top,clip.top),hb=Math.min(h.bottom,clip.bottom),hl=Math.max(h.left,clip.left),hr=Math.min(h.right,clip.right);
            if(hb<=ht||hr<=hl)continue;
            for(const e of card.querySelectorAll('input,select,button,h3,h4,th,.optimization-company,.optimization-cell-label')){
              if(!e.checkVisibility()||e===home||home.contains(e))continue;
              const r=e.getBoundingClientRect(),w=Math.min(r.right,hr)-Math.max(r.left,hl),height=Math.min(r.bottom,hb)-Math.max(r.top,ht);
              if(w>3&&height>3)failures.push({scroll:top,id:e.id,tag:e.tagName,text:(e.textContent||e.getAttribute('aria-label')||'').slice(0,90),width:w,height});
            }
          }card.scrollTop=0;return failures;})()''')
        if collisions:
            evaluate("$('optimizationModal').querySelector('.modal-card').scrollTop=" + str(collisions[0]["scroll"]))
            settle(evaluate)
            evidence(command, evaluate, f"{language}-{width}-home-overlap-{stage}")
        assert collisions == [], collisions[:6]
    # The retained home action is a real dashboard route, not an inert logo.
    evaluate("$('optimizationModal').querySelector('.modal-card').scrollTop=0")
    click(command, evaluate, "#optimizationModal .optimization-home-link")
    browser_wait(evaluate, "$('optimizationModal').hidden", True)
    assert evaluate("qa.errors") == []
