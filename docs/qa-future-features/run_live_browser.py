"""Opt-in isolated localhost QA; requires synthetic fixture credentials.

Uses the repository's disposable Chromium harness when the connected browser
plugin cannot execute supported commands. Never reads production configuration.
Credentials are read from the supplied local file, never written to artifacts.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
os.environ["CONFIG_PATH"] = str(ROOT / "config.example.yaml")
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="portfolio-browser-runner-")
sys.path.insert(0,str(ROOT / "tests"))
sys.path.insert(0,str(ROOT))
from test_native_account_history_qa import chromium  # noqa: E402


def redact_tokens(value):
    if isinstance(value,dict):
        return {k:redact_tokens(v) for k,v in value.items() if "token" not in k.lower() and "password" not in k.lower()}
    if isinstance(value,list):return [redact_tokens(v) for v in value]
    return value


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--url",default="http://localhost:18121/")
    parser.add_argument("--credentials",required=True)
    parser.add_argument("--inspect",action="store_true")
    args=parser.parse_args()
    secrets=json.loads(Path(args.credentials).read_text())
    output=Path(__file__).parent
    with tempfile.TemporaryDirectory(prefix="portfolio-live-qa-",ignore_cleanup_errors=True) as directory:
        generator=chromium.__wrapped__(Path(directory))
        command,evaluate=next(generator)
        def wait(expression,seconds=30):
            deadline=time.monotonic()+seconds
            while time.monotonic()<deadline:
                value=evaluate(expression)
                if value:return value
                time.sleep(.1)
            raise AssertionError("Timed out waiting for a required browser state: "+expression)
        def click(selector):
            evaluate(f"document.querySelector({json.dumps(selector)}).scrollIntoView({{block:'center'}})")
            box=evaluate(f"(()=>{{const r=document.querySelector({json.dumps(selector)}).getBoundingClientRect();return {{x:r.x+r.width/2,y:r.y+r.height/2}};}})()")
            command("Input.dispatchMouseEvent",{"type":"mousePressed","button":"left","clickCount":1,**box})
            command("Input.dispatchMouseEvent",{"type":"mouseReleased","button":"left","clickCount":1,**box})
        def type_field(selector,value):
            click(selector)
            if evaluate(f"document.querySelector({json.dumps(selector)}).classList.contains('date-field')"):
                command("Input.dispatchKeyEvent",{"type":"rawKeyDown","key":"Escape","code":"Escape","windowsVirtualKeyCode":27})
                command("Input.dispatchKeyEvent",{"type":"keyUp","key":"Escape","code":"Escape","windowsVirtualKeyCode":27})
            command("Input.dispatchKeyEvent",{"type":"rawKeyDown","key":"a","code":"KeyA","modifiers":2,"windowsVirtualKeyCode":65})
            command("Input.dispatchKeyEvent",{"type":"keyUp","key":"a","code":"KeyA","modifiers":2,"windowsVirtualKeyCode":65})
            command("Input.dispatchKeyEvent",{"type":"rawKeyDown","key":"Backspace","code":"Backspace","windowsVirtualKeyCode":8})
            command("Input.dispatchKeyEvent",{"type":"keyUp","key":"Backspace","code":"Backspace","windowsVirtualKeyCode":8})
            if value:command("Input.insertText",{"text":value})
        def blur():
            command("Input.dispatchKeyEvent",{"type":"rawKeyDown","key":"Tab","code":"Tab","windowsVirtualKeyCode":9})
            command("Input.dispatchKeyEvent",{"type":"keyUp","key":"Tab","code":"Tab","windowsVirtualKeyCode":9})
            evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
        try:
            command("Emulation.setDeviceMetricsOverride",{"width":1440,"height":1000,"deviceScaleFactor":1,"mobile":False})
            command("Emulation.setFocusEmulationEnabled",{"enabled":True})
            command("Page.addScriptToEvaluateOnNewDocument",{"source":"window.__independentQaErrors=[];addEventListener('error',e=>{if(e.message)__independentQaErrors.push(e.message)});addEventListener('unhandledrejection',e=>__independentQaErrors.push(String(e.reason)));"})
            command("Page.navigate",{"url":args.url})
            wait("typeof state!=='undefined' && document.querySelector('#loginUsername')?.getClientRects().length && !document.documentElement.classList.contains('app-booting') && !document.querySelector('#authOverlay').hidden")
            actor=secrets["operator"]
            type_field("#loginUsername",actor["username"])
            type_field("#loginPassword",actor["password"])
            click("#loginButton")
            try:
                wait("typeof state!=='undefined' && state.auth?.user && document.querySelector('#authOverlay').hidden",10)
            except AssertionError:
                print(json.dumps(evaluate("({title:document.title,status:document.querySelector('#loginStatus')?.textContent,usernameLength:document.querySelector('#loginUsername')?.value.length,passwordLength:document.querySelector('#loginPassword')?.value.length,hasUser:typeof state!=='undefined'&&Boolean(state.auth?.user),authHidden:document.querySelector('#authOverlay')?.hidden})")))
                raise
            wait("state.portfolioReady",60)
            wait("!state.portfolioRefreshPending",60)
            if args.inspect:
                print(json.dumps(evaluate("({language:state.language,buttons:[...document.querySelectorAll('button')].filter(b=>b.getClientRects().length).map(b=>({text:b.innerText,id:b.id,financial:b.dataset.openFinancialRisk,history:b.dataset.accountCashHistory})).slice(0,70),errors:state.uiErrors||[]})"),ensure_ascii=False,indent=2))
                return
            results=[]
            context_states=[]
            def context_status(stage):
                status=evaluate("fetch('/api/portfolio/financial-risk/context?base_currency='+encodeURIComponent(state.baseCurrency)).then(r=>r.status)")
                context_states.append({"stage":stage,"status":status})
                (output/"live-context-states.json").write_text(json.dumps(context_states,indent=2))
            for language,width in [("en",1440),("he",1440),("en",390),("he",390)]:
                command("Emulation.setDeviceMetricsOverride",{"width":width,"height":1000,"deviceScaleFactor":1,"mobile":False})
                evaluate("state.language="+json.dumps(language)+";applyLanguage();renderAnalytics(state.items);")
                if width<=760 and evaluate("document.querySelector('#navigationToggle').getAttribute('aria-expanded')!=='true'"):
                    click('#navigationToggle')
                menu_selector='#appNavigation details.nav-menu:has([data-open-financial-risk])'
                if not evaluate(f"Boolean(document.querySelector({json.dumps(menu_selector)})?.open)"):
                    click(menu_selector+' > summary')
                click('#appNavigation [data-open-financial-risk]')
                wait("typeof financialRiskView!=='undefined' && financialRiskView.assessment")
                wait("Boolean(document.querySelector('#financialRiskSecurityEvidence table'))")
                # Browser result comes from the actual authenticated API context;
                # recompute that same raw context with the exported pure module.
                evidence=evaluate("({context:financialRiskView.context,assessment:financialRiskView.assessment,text:document.querySelector('#financialRiskModal').innerText,geometry:(()=>{const m=document.querySelector('#financialRiskModal .modal-card'),r=m.getBoundingClientRect();return {left:r.left,right:r.right,width:innerWidth,scroll:document.documentElement.scrollWidth,modalClient:m.clientWidth,modalScroll:m.scrollWidth,tableRegions:[...m.querySelectorAll('.financial-risk-table-scroll')].map(e=>({role:e.getAttribute('role'),tabIndex:e.tabIndex,client:e.clientWidth,scroll:e.scrollWidth}))}})()})")
                assert evidence["geometry"]["left"]>=0 and evidence["geometry"]["right"]<=width,evidence["geometry"]
                assert evidence["geometry"]["scroll"]<=width,evidence["geometry"]
                assert evidence["geometry"]["modalScroll"]<=evidence["geometry"]["modalClient"]+1,evidence["geometry"]
                assert evidence["geometry"]["tableRegions"] and all(r["role"]=="region" and r["tabIndex"]==0 for r in evidence["geometry"]["tableRegions"])
                assert evidence["assessment"]["model"]=="financial-risk-assessment-v1"
                assert evidence["assessment"]["historical"]["probability"] is None
                if language=="he":
                    for untranslated in ["Historical downside","Net equity","Loading saved financial evidence","Company reports","Save local evidence"]:
                        if untranslated in evidence["text"]:
                            (output/"live-failure.json").write_text(json.dumps({"language":language,"width":width,"text":evidence["text"],"geometry":evidence["geometry"]},ensure_ascii=False,indent=2))
                            raise AssertionError(untranslated)
                capture=command("Page.captureScreenshot",{"format":"png"})
                (output/f"live-financial-{language}-{width}.png").write_bytes(base64.b64decode(capture["data"]))
                results.append(dict(language=language,width=width,**evidence))
                results[-1]["native_hierarchical_navigation"]="pass"
                if language=="en" and width==1440:
                    evaluate("const selection=document.querySelector('#financialRiskSelectionForm');selection.elements.namedItem('account').value=String(financialRiskView.context.accounts[0].id);selection.requestSubmit();")
                    wait("Boolean(document.querySelector('#financialFundingForm'))")
                    form_checks=evaluate("""(()=>{const f=document.querySelector('#financialRiskEvidenceForm'),kind=f.elements.namedItem('contract.kind'),out={};
for(const value of ['option','future','']){kind.value=value;kind.dispatchEvent(new Event('change',{bubbles:true}));out[value||'none']=[...f.querySelectorAll('[name^=\"contract.\"]')].filter(e=>!e.disabled).map(e=>e.name);}
return {underlying:f.elements.namedItem('contract.underlying_key').tagName,currency:f.elements.namedItem('company.currency').tagName,kinds:out};})()""")
                    assert form_checks["underlying"]==form_checks["currency"]=="SELECT"
                    assert "contract.strike" in form_checks["kinds"]["option"] and "contract.futures_price" not in form_checks["kinds"]["option"]
                    assert "contract.futures_price" in form_checks["kinds"]["future"] and "contract.strike" not in form_checks["kinds"]["future"]
                    assert form_checks["kinds"]["none"]==["contract.kind"]
                    step=evaluate("(()=>{const e=document.querySelector('#financialRiskSelectionForm').elements.namedItem('horizon_days');e.value='1.5';e.dispatchEvent(new Event('input',{bubbles:true}));const r={step:e.step,valid:e.checkValidity()};e.value='365';e.dispatchEvent(new Event('input',{bubbles:true}));return r;})()")
                    assert step=={"step":"1","valid":False}
                    command("Network.enable")
                    command("Network.setBlockedURLs",{"urls":["*://*/api/financial-risk/inputs?*"]})
                    evaluate("loadFinancialRiskEvidence().then(()=>true)")
                    assert evaluate("Boolean(document.querySelector('[data-financial-evidence-retry]'))")
                    command("Network.setBlockedURLs",{"urls":[]})
                    click('[data-financial-evidence-retry]')
                    wait("Boolean(document.querySelector('#financialRiskEvidenceForm'))")
                    assert evaluate("document.activeElement.name")=="financialSecurity"
                    command("Network.setBlockedURLs",{"urls":["*://*/api/financial-risk/funding?*"]})
                    evaluate("loadFinancialFunding().then(()=>true)")
                    assert evaluate("Boolean(document.querySelector('[data-financial-funding-retry]'))")
                    command("Network.setBlockedURLs",{"urls":[]})
                    click('[data-financial-funding-retry]')
                    wait("Boolean(document.querySelector('#financialFundingForm'))")
                    evaluate("const f=document.querySelector('#financialRiskEvidenceForm');f.closest('details').open=true;const e=f.elements.namedItem('company.as_of');e.value='31/02/2026';e.dispatchEvent(new Event('input',{bubbles:true}));f.requestSubmit();")
                    wait("document.activeElement.name==='company.as_of' && document.activeElement.getAttribute('aria-invalid')==='true'")
                    assert evaluate("document.activeElement.value")=="31/02/2026"
                    form_checks.update(integer_period_validation="pass",evidence_network_retry="pass",funding_network_retry="pass",invalid_date_draft_and_focus="pass")
                    results[-1]["form_checks"]=form_checks
                results[-1]["javascript_errors"]=evaluate("window.__independentQaErrors")
                assert not results[-1]["javascript_errors"]
                click('#financialRiskModal button[data-close]')
                wait("document.querySelector('#financialRiskModal').hidden")
                if evaluate("document.querySelector('#navigationToggle').getAttribute('aria-expanded')==='true'"):
                    click('#navigationToggle')
                elif evaluate(f"Boolean(document.querySelector({json.dumps(menu_selector)})?.open)"):
                    click(menu_selector+' > summary')
                context_status("after_financial_close_"+language+str(width))
                click('[data-account-cash-history]')
                wait("state.accountCash?.historyLoaded && state.accountCash.history.length>0")
                cash=evaluate("({cash:state.accountCash.context.cash,notes:state.accountCash.history.map(x=>x.note),whiteSpace:getComputedStyle(document.querySelector('.account-cash-history-note')).whiteSpace,scripts:document.querySelector('#accountCashHistoryList').querySelectorAll('script').length})")
                assert cash["scripts"]==0 and cash["whiteSpace"] in ("pre-wrap","break-spaces")
                if language=="en" and width==1440:
                    original=cash["notes"][0]
                    click('[data-edit-cash-note]')
                    assert evaluate("document.activeElement.matches('[data-cash-note-input]')")
                    type_field('[data-cash-note-input]',"Independent live QA\nMultiline note")
                    click('[data-save-cash-note]')
                    wait("!state.accountCash.historySaving && !state.accountCash.editingNote")
                    click('#accountCashHistoryReload')
                    wait("!state.accountCash.historyLoading && state.accountCash.history[0].note==='Independent live QA\\nMultiline note'")
                    assert evaluate("state.accountCash.context.cash")==cash["cash"]
                    click('[data-edit-cash-note]')
                    type_field('[data-cash-note-input]',original)
                    click('[data-save-cash-note]')
                    wait("!state.accountCash.historySaving && !state.accountCash.editingNote")
                    assert evaluate("state.accountCash.history[0].note")==original
                    cash["actual_api_edit_reload_restore"]="pass"
                context_status("after_cash_notes_"+language+str(width))
                results[-1]["cash_history"]=cash
                click('#accountCashModal button[data-close]')
                click('[data-dashboard-mode="expanded"]')
                wait("Boolean(document.querySelector('#dashboardAccountTrendFrom'))")
                original_history=evaluate("JSON.stringify(state.accountTrend)")
                dates=evaluate("selectedTrendPoints().map(p=>p.date)")
                assert len(dates)>=3
                lo,hi=dates[0],dates[2]
                display=lambda value:"/".join(reversed(value.split("-")))
                type_field('#dashboardAccountTrendFrom',display(lo));blur()
                type_field('#dashboardAccountTrendTo',display(hi));blur()
                filtered=evaluate("selectedTrendPoints().map(p=>p.date)")
                assert lo in filtered and hi in filtered and all(lo<=d<=hi for d in filtered), {"from":lo,"to":hi,"filtered":filtered,"actual_inputs":evaluate("({from:document.querySelector('#dashboardAccountTrendFrom').value,to:document.querySelector('#dashboardAccountTrendTo').value,status:document.querySelector('#accountTrendDateStatus').innerText,state:accountTrendDateRange()})")}
                type_field('#dashboardAccountTrendFrom',display(dates[-1]));blur()
                assert evaluate("document.querySelector('#dashboardAccountTrendFrom').getAttribute('aria-invalid')")=="true"
                assert evaluate("document.querySelector('#accountTrendDateStatus').textContent.length")>5
                click('[data-account-trend-clear]')
                assert evaluate("selectedTrendPoints().map(p=>p.date)")==dates
                assert evaluate("JSON.stringify(state.accountTrend)")==original_history
                context_status("after_date_view_preferences_"+language+str(width))
                evaluate("new Promise(resolve=>setTimeout(resolve,650))")
                context_status("after_client_state_sync_"+language+str(width))
                results[-1]["date_filter"]={"inclusive_from":lo,"inclusive_to":hi,"filtered_dates":filtered,"reverse_rejected":True,"clear_restored":True,"raw_history_unchanged":True}
            (output/"live-browser-results.json").write_text(json.dumps(redact_tokens(results),ensure_ascii=False,indent=2))
            print(json.dumps({"journeys":len(results),"verdict":"pass","mode":"actual isolated localhost app; authenticated Operator; disposable Chromium"}))
        except Exception:
            diagnostic=evaluate("({financialStatus:document.querySelector('#financialRiskStatus')?.innerText,evidenceText:document.querySelector('#financialRiskEvidence')?.innerText,selectedSecurity:typeof financialRiskView!=='undefined'?financialRiskView.security:null,itemSymbols:typeof financialRiskView!=='undefined'?financialRiskView.context?.items.map(i=>({symbol:i.holding?.symbol,key:i.financial_risk?.security_key,stress_key:i.stress_risk?.security_key})):null})")
            print(json.dumps(diagnostic,ensure_ascii=False))
            raise
        finally:
            generator.close()


if __name__=="__main__":main()
