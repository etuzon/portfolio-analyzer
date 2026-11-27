"""Synthetic request observation, timers and ownership; no real API requests."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def run(script):
    code = "const window={};const assert=require('node:assert/strict');\n" + (ROOT/'web/assistant-progress.js').read_text()
    code += "\n(async()=>{\n" + script + "\n})().catch(e=>{console.error(e);process.exitCode=1;});"
    result = subprocess.run(['node'],input=code,text=True,capture_output=True,timeout=10)
    assert result.returncode == 0, result.stderr


def test_progress_is_observational_bounded_and_uses_same_request():
    run(r'''
const timers=new Map(),updates=[],calls=[];let next=0,clock=0,current=true;
const schedule=(fn,delay)=>{const id=++next;timers.set(id,{fn,delay});return id;};const cancel=id=>timers.delete(id);
let progress;
progress=window.PortfolioAssistantProgress.begin({now:()=>clock,schedule,cancel,isCurrent:()=>current,onUpdate:s=>updates.push({...s}),poll:async id=>{calls.push(id);return{request_id:id,status:'running',stage:'reading',model_requests:2,rest_requests:1};}});
assert.match(progress.requestId,/^[0-9a-f-]{36}$/);assert.equal(calls.length,0);
await timers.get(1).fn();assert.deepEqual(calls,[progress.requestId]);assert.equal(progress.state.stage,'reading');assert.equal(progress.state.model_requests,2);
clock=5000;await timers.get(2).fn();assert.equal(progress.state.elapsed_seconds,5);assert.equal(calls.length,1);
progress.stop();assert.ok(!timers.has(3)&&!timers.has(4));
current=false;await timers.get(1).fn();assert.equal(calls.length,1);
''')


def test_initial_404_later_poll_failure_and_owner_change_do_not_resend():
    run(r'''
const timers=[],updates=[];let current=true,attempt=0,clock=0;
const schedule=(fn,delay)=>{timers.push({fn,delay});return timers.length;};const cancel=()=>{};
const progress=window.PortfolioAssistantProgress.begin({schedule,cancel,now:()=>clock,isCurrent:()=>current,onUpdate:s=>updates.push({...s}),poll:async()=>{attempt++;throw Object.assign(new Error('synthetic'),{status:attempt===1?404:503});}});
await timers[0].fn();assert.equal(progress.state.unavailable,false);await timers[2].fn();assert.equal(progress.state.unavailable,true);assert.equal(attempt,2);
current=false;await timers.at(-1).fn();assert.equal(attempt,2);progress.stop();
''')


def test_received_request_eviction_is_reported_and_terminal_receipt_stops_timers():
    run(r'''
const timers=new Map();let next=0,attempt=0,terminal=false;
const schedule=fn=>{timers.set(++next,fn);return next;};const cancel=id=>timers.delete(id);
const p=window.PortfolioAssistantProgress.begin({schedule,cancel,isCurrent:()=>true,onUpdate:()=>{},poll:async id=>{
 attempt++;if(attempt===2)throw{status:404};return{request_id:id,status:terminal?'completed':'running',stage:terminal?'completed':'model',model_requests:1,rest_requests:0};
}});
await timers.get(1)();assert.equal(p.state.unavailable,false);await timers.get(3)();assert.equal(p.state.unavailable,true);terminal=true;await timers.get(4)();assert.equal(p.state.stage,'completed');assert.equal(p.state.unavailable,false);assert.ok(!timers.has(2));p.stop();
''')
