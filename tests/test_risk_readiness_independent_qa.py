"""Independent synthetic browser acceptance; no signed-in/runtime data access."""
import base64
import time
from pathlib import Path
import pytest

from test_native_account_history_qa import chromium
from test_risk_chat_independent_qa import risk_page, ready


def click(command, evaluate, selector):
    box = evaluate("(()=>{const e=document.querySelector(" + repr(selector) + ");e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
    command('Input.dispatchMouseEvent', {'type':'mousePressed','button':'left','clickCount':1,**box})
    command('Input.dispatchMouseEvent', {'type':'mouseReleased','button':'left','clickCount':1,**box})


def wait_for(evaluate, expression):
    end=time.monotonic()+10
    while time.monotonic()<end:
        if evaluate(expression):return
        time.sleep(.05)
    assert evaluate(expression),expression


@pytest.mark.parametrize('language,width',[('en',1440),('en',390),('he',1440),('he',390)])
def test_sidebar_read_error_retry_and_display_recovery(tmp_path,chromium,language,width):
    command,evaluate=chromium
    ready(command,evaluate,risk_page(tmp_path,language),width)
    assert evaluate("$('financialRiskResults').textContent.length")>0
    assert evaluate("$('financialRiskStatus').textContent")==''
    # Sidebar is the remaining entry point. Opening/closing uses actual pointer
    # input rather than calling the application's open/retry handlers directly.
    click(command,evaluate,'#financialRiskModal [data-close]')
    evaluate("qa.originalApi=api;qa.fail='read';api=async(path,opts)=>{if(qa.fail==='read'&&path.includes('/financial-risk/context')){qa.fail='';throw Object.assign(new Error('synthetic private detail'),{status:503});}return qa.originalApi(path,opts)};document.querySelector('[data-open-financial-risk]').closest('details')?.setAttribute('open','');")
    if width<600:click(command,evaluate,'.navigation-toggle')
    click(command,evaluate,'[data-open-financial-risk]')
    wait_for(evaluate,"!!document.querySelector('[data-financial-retry]')")
    text=evaluate("$('financialRiskStatus').textContent")
    assert 'synthetic private detail' not in text
    assert ('Could not load financial risk.' in text) if language=='en' else ('Could not load' not in text and 'Retry' not in text)
    assert 'Wait for the dashboard update' not in text
    assert evaluate("$('financialRiskResults').textContent")==''
    click(command,evaluate,'[data-financial-retry]')
    wait_for(evaluate,"$('financialRiskStatus').textContent==='' && $('financialRiskResults').textContent.length>0")
    assert evaluate("document.activeElement.id")!='authUsername'
    geometry=evaluate("(()=>{const e=$('financialRiskModal').querySelector('.modal-card'),r=e.getBoundingClientRect();return {left:r.left,right:r.right,client:e.clientWidth,scroll:e.scrollWidth,width:innerWidth}})()")
    assert geometry['left']>=0 and geometry['right']<=width,geometry
    assert geometry['scroll']<=geometry['client']+1,geometry
    evidence=Path('/tmp/risk-readiness-independent-evidence');evidence.mkdir(exist_ok=True)
    (evidence/f'{language}-{width}.png').write_bytes(base64.b64decode(command('Page.captureScreenshot',{'format':'png'})['data']))
    assert evaluate("qa.calls.filter(c=>c.method!=='GET').length")==0
    assert evaluate('qa.errors')==[]
    # An actual render exception must not be described as unavailable saved data.
    evaluate("qa.render=renderFinancialRiskResults;renderFinancialRiskResults=()=>{throw Error('synthetic render failure')};loadFinancialRisk()")
    text=evaluate("$('financialRiskStatus').textContent")
    assert ('could not be displayed' in text) if language=='en' else ('could not be displayed' not in text and 'Retry' not in text)
    assert 'Saved evidence is being prepared' not in text
    evaluate('renderFinancialRiskResults=qa.render')
    click(command,evaluate,'[data-financial-retry]')
    wait_for(evaluate,"$('financialRiskStatus').textContent==='' && $('financialRiskResults').textContent.length>0")
    assert evaluate('qa.errors')==[]


def test_dashboard_and_holdings_have_no_removed_entry_points():
    root=Path(__file__).resolve().parents[1]
    source=(root/'web/app.js').read_text()
    dashboard=source.split('function renderPortfolioValueDashboard(')[1].split('function ')[0]
    holdings=source.split('function renderRows(')[1].split('function ')[0]
    for block in [dashboard,holdings]:
        assert 'data-open-risk-scenarios=' not in block
        assert 'data-open-financial-risk=' not in block
    assert 'data-open-financial-risk=' in (root/'web/index.html').read_text()
    assert 'financialRiskSummaryHtml' not in (root/'web/stress-risk-ui.js').read_text()


@pytest.mark.parametrize('next_modal', ['cash', 'account_edit'])
def test_delayed_close_focus_does_not_steal_reopened_cash_input(tmp_path, chromium, next_modal):
    from test_account_cash_update_qa import cash_browser_document, enter
    command, evaluate = chromium
    command('Page.navigate', {'url': cash_browser_document(tmp_path, 'en').as_uri()})
    wait_for(evaluate, 'window.qa?.ready===true')
    evaluate("$('qa-cash-trigger').click()")
    wait_for(evaluate, "!$('accountCashTarget').disabled && !$('accountCashModal').hidden")
    # Freeze only the previous close callback. The reopened form's normal async
    # loading and focus handlers still execute; then release the delayed frame.
    evaluate("qa.realRaf=window.requestAnimationFrame;window.requestAnimationFrame=callback=>{qa.delayedClose=callback;return 0};closeModal($('accountCashModal'));window.requestAnimationFrame=qa.realRaf;")
    if next_modal == 'account_edit':
        evaluate("editLocalAccount('qa-dollar');$('editUsername').focus();qa.delayedClose()")
        assert evaluate('document.activeElement.id') == 'editUsername'
        assert evaluate('qa.errors') == []
        return
    evaluate("$('qa-cash-trigger').click()")
    wait_for(evaluate, "!$('accountCashTarget').disabled && !$('accountCashModal').hidden")
    evaluate("qa.mode='hold';$('accountCashTarget').value='55';$('accountCashTarget').dispatchEvent(new Event('input',{bubbles:true}));$('accountCashTarget').focus();qa.delayedClose()")
    assert evaluate('document.activeElement.id') == 'accountCashTarget'
    enter(command)
    wait_for(evaluate, 'accountCashSaving()')
    assert evaluate('qa.posts.length') == 1
    evaluate("qa.resolve()")
    wait_for(evaluate, "$('accountCashModal').hidden")
    assert evaluate('qa.errors') == []


def test_delayed_close_still_restores_nested_parent_focus(tmp_path, chromium):
    from test_account_cash_update_qa import cash_browser_document
    command, evaluate = chromium
    command('Page.navigate', {'url': cash_browser_document(tmp_path, 'en').as_uri()})
    wait_for(evaluate, 'window.qa?.ready===true')
    evaluate("editLocalAccount('qa-dollar');qa.parentTrigger=$('editAccountCash').querySelector('[data-update-account-cash]');qa.parentTrigger.focus();qa.parentTrigger.click()")
    wait_for(evaluate, "!$('accountCashTarget').disabled && !$('accountCashModal').hidden")
    assert evaluate("$('accountEditModal').inert") is True
    evaluate("qa.realRaf=window.requestAnimationFrame;window.requestAnimationFrame=callback=>{qa.delayedClose=callback;return 0};closeModal($('accountCashModal'));window.requestAnimationFrame=qa.realRaf;qa.delayedClose()")
    assert evaluate("$('accountCashModal').hidden") is True
    assert evaluate("$('accountEditModal').inert") is False
    assert evaluate('document.activeElement===qa.parentTrigger') is True
    assert evaluate('qa.errors') == []
