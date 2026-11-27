"""Independent live-chat receipts and safe chart acceptance, with synthetic data."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
from threading import Event
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import main
from app.assistant_progress import AssistantProgress
from app.llm_assistant import PortfolioAssistant
from test_assistant_security import authenticated_chats
from test_account_cash_update_qa import browser_wait, cash_browser_document
from test_native_account_history_qa import chromium


ROOT = Path(__file__).resolve().parents[1]


def node(script, *assets):
    source = "const window={};const assert=require('node:assert/strict');\n"
    source += "\n".join((ROOT / "web" / asset).read_text() for asset in assets)
    result = subprocess.run(["node"], input=source + "\n" + script, text=True, capture_output=True, timeout=10)
    assert result.returncode == 0, result.stderr


def test_receipt_is_live_private_terminal_and_compatible_with_legacy_questions(authenticated_chats):
    env = authenticated_chats
    env.patch.setattr(main, "assistant_progress", AssistantProgress())
    owner = env.login()
    other = env.login("other", "Viewer")
    anonymous = TestClient(main.app, base_url="https://localhost:6443")
    receipt_id = str(uuid4())
    entered, release = Event(), Event()

    def provider(*_args, **_kwargs):
        entered.set()
        assert release.wait(10)
        return {"choices": [{"message": {"role": "assistant", "content": json.dumps({"answer": "Synthetic private answer", "support_status": "answered"})}}]}

    env.patch.setattr(PortfolioAssistant, "_call_provider", provider)
    with ThreadPoolExecutor() as pool:
        question = pool.submit(owner.post, "/api/assistant/questions", json={"request_id": receipt_id, "prompt": "Synthetic private prompt"})
        try:
            assert entered.wait(10)
            url = "/api/assistant/progress?request_id=" + receipt_id
            assert anonymous.get(url).status_code == 401
            assert other.get(url).status_code == 404
            receipt = owner.get(url)
            assert receipt.status_code == 200
            body = receipt.json()
            assert body["stage"] == "model" and body["status"] == "running"
            assert body["model_requests"] == 1 and body["rest_requests"] == 0
            assert "private" not in receipt.text and "qa-fixture" not in receipt.text
        finally:
            release.set()
        answer = question.result()
    assert answer.status_code == 200, answer.text
    terminal = owner.get(url).json()
    assert terminal["stage"] == terminal["status"] == "completed"
    # A replay never executes a second model request.
    replay = owner.post("/api/assistant/questions", json={"request_id": receipt_id, "prompt": "Replay"})
    assert replay.status_code == 409
    assert owner.get(url).json() == terminal
    assert owner.post("/api/assistant/questions", json={"prompt": "Legacy request without progress id"}).status_code == 200


def test_receipt_bounds_ownership_redaction_and_retention(monkeypatch):
    import app.assistant_progress as module
    clock = [100.0]
    monkeypatch.setattr(module.time, "monotonic", lambda: clock[0])
    receipts = AssistantProgress(capacity=2, retention_seconds=10)
    assert receipts.start("one", "same") and receipts.start("two", "same")
    receipts.event("one", "same", "model_request", prompt="private", credentials="private")
    receipts.event("one", "same", "model_retry", retry=1, error="private")
    assert receipts.get("one", "same")["stage"] == "retrying"
    receipts.event("one", "same", "model_request")
    receipts.event("one", "same", "tool_request", arguments={"private": "private"})
    assert receipts.get("one", "same")["model_requests"] == 2
    assert "private" not in json.dumps(receipts.get("one", "same"))
    assert receipts.get("two", "same")["model_requests"] == 0
    receipts.event("one", "same", "request_completed")
    before = receipts.get("one", "same")
    receipts.event("one", "same", "request_failed")
    assert receipts.get("one", "same") == before
    detached = receipts.get("one", "same")
    detached["status"] = "tampered"
    assert receipts.get("one", "same")["status"] == "completed"
    clock[0] += 11
    assert receipts.get("one", "same") is None
    assert receipts.get("two", "same") is not None
    receipts.start("three", "third")
    receipts.start("four", "fourth")
    assert len(receipts._jobs) == 2


def test_chart_oracle_dates_precision_null_gaps_and_hostile_input():
    node(r'''
const format=window.PortfolioAssistantFormat;
const source='{"type":"line","title":"Synthetic amounts","unit":"amount","currency":"USD","labels":["2026-01-01","2026-01-02","2026-01-11"],"values":[-0,null,0.123456789012345678901]}';
let html=format.render('```chart\n'+source+'\n```');
assert.ok(html.includes('<figure'));
assert.ok(html.includes('01/01/2026')&&html.includes('11/01/2026'));
assert.ok(html.includes('0.123456789012345678901')&&html.includes('>-0</bdi>'));
assert.ok(html.includes('Not available'));
const path=html.match(/assistant-chart-line" d="([^"]+)"/)[1];
assert.equal((path.match(/M/g)||[]).length,2);
assert.equal((path.match(/L/g)||[]).length,0);
const xs=[...html.matchAll(/cx="([^"]+)"/g)].map(m=>Number(m[1]));
assert.equal(xs[0],86);assert.equal(xs[1],658);
const base=JSON.parse(source);
for(const bad of [
 {...base,currency:['USD','EUR']},{...base,unit:'unknown'}, {...base,unit:'percent'},
 {...base,values:[1,'2',3]}, {...base,values:[null,null,null]}, {...base,extra:'ignored?'},
 {...base,labels:['2026-02-30','2026-03-01','2026-03-02']},
 {...base,labels:['2026-01-02','2026-01-01','2026-01-11']},
 {...base,labels:['2026-01-01','2026-01-01','2026-01-11']},
 {...base,labels:Array.from({length:41},(_,i)=>'A'+i),values:Array(41).fill(1)},
 {...base,type:'pie'}, {...base,type:'bar',unit:'count',currency:null,values:[1,2.5,3]}
]) assert.ok(!format.render('```chart\n'+JSON.stringify(bad)+'\n```').includes('<figure'),JSON.stringify(bad));
html=format.render('```chart\n'+JSON.stringify({...base,type:'bar',title:'<script>evil</script>',labels:['<img src=x onerror=evil>','x','y']})+'\n```');
assert.ok(html.includes('&lt;script&gt;'));
assert.ok(!html.includes('<script')&&!html.includes('<img')&&!html.includes('href='));
const temporal=format.chartDefinition(JSON.stringify({...base,values:[1,2,3]}));
assert.equal((temporal.rows[1].date-temporal.rows[0].date)/(temporal.rows[2].date-temporal.rows[0].date),.1);
''', "assistant-format.js")


def test_poll_failure_never_resubmits_and_stale_results_are_discarded():
    node(r'''
(async()=>{
 let scheduled=[],updates=[],calls=0,current=true,resolve;
 const job=window.PortfolioAssistantProgress.begin({
  poll:async()=>{calls++;if(calls===1)throw new Error('Offline');return await new Promise(r=>resolve=r);},
  isCurrent:()=>current,onUpdate:s=>updates.push({...s}),
  schedule:fn=>(scheduled.push(fn),scheduled.length),cancel:()=>{},now:()=>5000
 });
 await scheduled.shift()();assert.equal(calls,1);assert.equal(updates[0].unavailable,true);
 const pending=scheduled.find(fn=>fn.name==='tick')();await Promise.resolve();current=false;
 resolve({request_id:job.requestId,stage:'completed',status:'completed',model_requests:2,rest_requests:1});
 await pending;assert.equal(updates.length,1);assert.equal(calls,2);
 job.stop();
})().catch(e=>{console.error(e);process.exitCode=1;});
''', "assistant-progress.js")


@pytest.mark.parametrize("language,width", [("en",1440),("he",1440),("en",390),("he",390)])
def test_actual_chat_live_recovery_chart_and_keyboard_mobile(tmp_path, chromium, language, width):
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled":True})
    command("Emulation.setDeviceMetricsOverride", {"width":width,"height":900,"deviceScaleFactor":1,"mobile":False})
    command("Page.navigate", {"url":cash_browser_document(tmp_path, language).as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate(r'''
qa.posts=0;qa.polls=0;qa.statusMode='offline';
api=async(path,options={})=>{
 if(path==='/api/assistant/status')return {enabled:true};
 if(path==='/api/assistant/chats')return {chats:[],max_chats:10};
 if(path==='/api/assistant/questions'){
  qa.posts++;qa.body=JSON.parse(options.body);return await new Promise(resolve=>qa.finish=resolve);
 }
 if(path.startsWith('/api/assistant/progress')){
  qa.polls++;if(qa.statusMode==='offline')throw new Error('Synthetic failure');
  return {request_id:qa.body.request_id,status:'running',stage:'reading',model_requests:2,rest_requests:1};
 }
 return {items:[]};
};
const ui=assistantUi();ui.enabled=true;ui.chats=[];ui.chat=null;
openModal('assistantModal');
''')
    browser_wait(evaluate,"!assistantUi().loading")
    evaluate("assistantUi().chat={id:'old-chat',title:'Previous',messages:Array.from({length:25},(_,i)=>({role:'assistant',content:'Previous answer '+i+'\\n\\n'+('Synthetic content. '.repeat(20))}))};$('assistantPrompt').value='Synthetic question';qa.question=askPortfolioAssistant();$('assistantMessages').scrollTop=0;qa.firstMessage=$('assistantMessages').firstElementChild;void 0;")
    try:
        browser_wait(evaluate, "qa.polls>0 && assistantUi().liveProgress.state.unavailable")
    except AssertionError:
        pytest.fail(str(evaluate("({polls:qa.polls,posts:qa.posts,errors:qa.errors,ui:assistantUi(),helper:!!window.PortfolioAssistantProgress,status:$('assistantStatus').textContent})")))
    assert evaluate("qa.posts") == 1
    assert evaluate("!!$('assistantLiveStage') && $('assistantLiveStage').textContent===t('Live status is temporarily unavailable. Waiting for the question response.')")
    assert evaluate("$('assistantPrompt').value") == "Synthetic question"
    assert evaluate("$('assistantMessages').scrollTop===0 && $('assistantMessages').firstElementChild===qa.firstMessage")
    evaluate("qa.statusMode='ok'")
    browser_wait(evaluate,"assistantUi().liveProgress.state.stage==='reading'")
    assert evaluate("$('assistantLiveStage').textContent===t('Reading saved portfolio data…')")
    assert evaluate("$('assistantLiveDetails').textContent.includes('2') && $('assistantLiveDetails').textContent.includes('1')")
    evaluate(r'''
const answer='```chart\n'+JSON.stringify({type:'line',title:'Synthetic series',unit:'amount',currency:'USD',labels:['2026-01-01','2026-01-02','2026-01-11'],values:[-10,null,20]})+'\n```\n\n| A | B |\n| --- | --- |\n| 1 | 2 |\n\n```json\n{"exact":9007199254740993123456789}\n```';
const chat={id:'qa-chat',title:'Synthetic',messages:[{role:'user',content:'Synthetic question'},{role:'assistant',content:answer}]};
qa.finish({chat,chats:[{id:'qa-chat',title:'Synthetic',message_count:2}],max_chats:10});
''')
    browser_wait(evaluate,"!assistantUi().sending")
    assert evaluate("qa.posts") == 1
    assert evaluate("!$('assistantLiveProgress') && document.querySelectorAll('.assistant-chart').length===1")
    assert evaluate("$('assistantMessages').textContent.includes('9007199254740993123456789')")
    assert evaluate("document.querySelectorAll('.assistant-message-rich table').length") == 2
    assert evaluate("document.querySelector('.assistant-chart-values summary').textContent===t('Show chart values')")
    assert evaluate("document.activeElement.id") == "assistantPrompt"
    assert evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    assert evaluate("Array.from(document.querySelectorAll('.assistant-chart')).every(e=>e.getBoundingClientRect().width<=window.innerWidth)")
    evaluate("document.querySelector('.assistant-chart-values summary').focus()")
    assert evaluate("document.activeElement.matches('.assistant-chart-values summary')")
    command("Input.dispatchKeyEvent", {"type":"keyDown","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"text":"\r"})
    command("Input.dispatchKeyEvent", {"type":"keyUp","key":"Enter","code":"Enter","windowsVirtualKeyCode":13})
    assert evaluate("document.querySelector('.assistant-chart-values').open")
    assert evaluate("document.querySelector('.assistant-chart-values').textContent.includes(t('Not available'))")
    assert evaluate("qa.errors") == []
    evaluate("$('assistantPrompt').value='Second private question';qa.question=askPortfolioAssistant();void 0;")
    assert evaluate("qa.posts") == 2
    evaluate("state.auth.user={id:'new-owner',username:'new',role:'Viewer'};assistantUi();qa.finish({chat:{id:'private-old-owner',messages:[]},chats:[]});void 0;")
    browser_wait(evaluate,"assistantUi().owner==='new-owner' && assistantUi().chat===null")
    evaluate("qa.question.then(()=>undefined)")
    assert evaluate("assistantUi().chat===null && !$('assistantPrompt').value && !$('assistantLauncher').value")
