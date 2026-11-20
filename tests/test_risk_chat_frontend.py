"""Scoped risk conversations preserve drafts and apply only reviewed form inputs."""
import subprocess
from pathlib import Path

from test_assistant_chat_frontend import _functions as app_functions

ROOT = Path(__file__).resolve().parents[1]


def run(script):
    base = r'''
const assert=require('node:assert/strict');
const state={language:'en',baseCurrency:'USD'};
const nodes={};
const $=id=>nodes[id] ||= {value:'',hidden:false,textContent:'',innerHTML:'',dataset:{},focus(){},setAttribute(){},removeAttribute(){},querySelector(){return null;},querySelectorAll(){return [];}};
const currentUser=()=>({id:'user-a'}), canWrite=()=>true;
const t=s=>s, esc=s=>String(s??''), fmt=n=>String(n), currencyDisplayLabel=s=>s, formatDate=s=>s, accountLabel=a=>a.name;
const document={addEventListener(){}};
const window={};
const requestAnimationFrame=f=>f();
const financialRiskSelection=()=>selection;
let selection={threshold_pct:20,horizon_days:365,loss_definition:'drawdown'};
let financialRiskView={context:{accounts:[]},account:'a',security:'s',assessment:{as_of:'2026-11-20'}};
const financialRiskRegisteredSecurities=()=>[];
const financialScenarioLabel=s=>s;
const renderAssistantChat=()=>{};
const openModal=()=>{};
const closeModal=()=>{};
let api=async()=>{};
const setAssistantFailure=(ui,error,fallback)=>{ui.status=fallback;};
const context={kind:'company',account_id:'a',security_key:'s',scenario:'',as_of:'2026-11-20',base_currency:'USD',selection:{...selection},summary:'unknown'};
'''
    code = base + app_functions('assistantUi', 'assistantText', 'saveAssistantDraft', 'askPortfolioAssistant', 'selectAssistantChat')
    code += (ROOT / 'web/risk-chat-ui.js').read_text()
    code += '\n(async()=>{\n' + script + '\n})().catch(e=>{console.error(e);process.exitCode=1;});'
    result = subprocess.run(['node'], input=code, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr


def test_scopes_include_identity_dates_currency_and_loss_selection():
    run('''
assert.equal(riskChatKey(context),riskChatKey({...context,summary:'updated display only'}));
for(const patch of [{account_id:'b'},{security_key:'t'},{as_of:'2026-11-21'},{base_currency:'ILS'},{kind:'security'},{scenario:'issuer_jump'},{selection:{...selection,horizon_days:30}}]){
 assert.notEqual(riskChatKey(context),riskChatKey({...context,...patch}));
}
assert.ok(riskChatSelectionMatches(context));
selection={...selection,threshold_pct:10};
assert.equal(riskChatSelectionMatches(context),false);
''')


def test_open_risk_chat_preserves_generic_draft_does_not_send_and_reuses_only_matching_scope():
    run('''
const ui=assistantUi();ui.chat={id:'generic',messages:[]};$('assistantPrompt').value='unfinished generic question';
const requests=[];
api=async(path,options)=>{requests.push([path,options]);return path.endsWith('/status')?{enabled:true}:{chats:[{id:'other',risk_context:{...context,account_id:'b'}}],max_chats:10};};
await openRiskChat(context,null);
assert.equal(ui.drafts.generic,'unfinished generic question');assert.equal(ui.chat,null);
assert.equal(ui.pendingRiskContext,context);assert.equal($('assistantPrompt').value,'Why is this unknown, and what information would help?');
assert.equal(requests.length,2);assert.ok(requests.every(r=>!r[1]));
$('assistantPrompt').value='I have the cash report';saveAssistantDraft();
await openRiskChat({...context},null);
assert.equal($('assistantPrompt').value,'I have the cash report');
''')


def test_question_carries_pending_context_once_and_keeps_failure_draft():
    run('''
const ui=assistantUi();ui.enabled=true;ui.pendingRiskContext=context;ui.riskDraftKey='risk:'+riskChatKey(context);
$('assistantPrompt').value='Revenue is 100 USD';
let payload;
api=async(path,options)=>{payload=JSON.parse(options.body);throw new Error('offline');};
await askPortfolioAssistant();
assert.deepEqual(payload.risk_context,context);assert.equal($('assistantPrompt').value,'Revenue is 100 USD');
assert.equal(ui.pendingRiskContext,context);assert.equal(ui.retry,'send');
api=async(path,options)=>({chat:{id:'risk-1',risk_context:context,messages:[]},chats:[]});
await askPortfolioAssistant();assert.equal(ui.pendingRiskContext,null);assert.equal(ui.chat.id,'risk-1');
assert.equal($('assistantPrompt').value,'');
''')


def test_old_question_result_cannot_cross_a_signed_in_user_change():
    run('''
const ui=assistantUi();ui.enabled=true;ui.pendingRiskContext=context;
$('assistantPrompt').value='What is missing?';
let finish;api=()=>new Promise(resolve=>finish=resolve);
const pending=askPortfolioAssistant();
state.assistant={owner:'user-a',chat:{id:'new-ui'},drafts:{}};
finish({chat:{id:'stale'},chats:[]});await pending;
assert.equal(assistantUi().chat.id,'new-ui');
''')


def test_stale_loss_selection_blocks_form_target_even_with_same_security():
    run('''
selection={...selection,horizon_days:30};
assert.equal(await riskChatTargetForm(context),null);
assert.match(assistantUi().status,/risk has changed/);
''')


def test_apply_requires_explicit_field_selection_and_never_saves():
    run('''
const ui=assistantUi();ui.chat={id:'r',risk_context:context,messages:[]};
const field={isConnected:true,disabled:false,value:'10',dispatchEvent(){}};
const form={isConnected:true};
ui.riskReview={contextKey:riskChatKey(context),form,fields:[{field,oldValue:'10',value:'20'}]};
$('assistantRiskReview').querySelectorAll=()=>[];
api=()=>{throw new Error('applying a suggestion must not save');};
applyRiskChatProposal();assert.equal(field.value,'10');assert.equal($('assistantRiskReviewStatus').textContent,'Select at least one field.');
$('assistantRiskReview').querySelectorAll=()=>[{dataset:{riskFieldIndex:'0'}}];
field.value='changed while review was open';applyRiskChatProposal();
assert.equal(field.value,'changed while review was open');assert.match($('assistantRiskReviewStatus').textContent,/risk has changed/);
''')


def test_duplicate_security_context_uses_clicked_account_amounts():
    run('''
financialRiskView.context={base_currency:'USD',accounts:[]};
financialRiskView.assessment={model:'financial-risk-assessment-v1',as_of:'2026-11-20',securities:[
 {security_key:'s',account_id:'a',symbol:'Q',market_value:100},
 {security_key:'s',account_id:'b',symbol:'Q',market_value:200}]};
const c=makeRiskChatContext({dataset:{riskChat:'security',riskAccount:'b',riskSecurity:'s'}});
assert.equal(c.account_id,'b');assert.equal(JSON.parse(c.summary).displayed.market_value,200);
''')


def test_failed_risk_history_load_does_not_enable_send_to_previous_chat():
    run('''
const ui=assistantUi();ui.chat={id:'generic',messages:[]};ui.enabled=true;
api=async path=>{if(path.endsWith('/status'))return {enabled:true};throw new Error('offline history');};
await openRiskChat(context,null);
assert.equal(ui.enabled,null);assert.equal(ui.retry,'risk');assert.equal(ui.chat,null);assert.equal(ui.pendingRiskContext,context);
''')


def test_resuming_risk_chat_consumes_temporary_draft_without_resurrection():
    run('''
const ui=assistantUi(),key='risk:'+riskChatKey(context);ui.drafts[key]='explicit unfinished question';
const saved={id:'risk-saved',risk_context:context,messages:[]};
api=async path=>path.endsWith('/status')?{enabled:true}:path==='/api/assistant/chats'?{chats:[saved],max_chats:10}:saved;
await openRiskChat(context,null);
assert.equal(ui.chat.id,'risk-saved');assert.equal($('assistantPrompt').value,'explicit unfinished question');
assert.equal(ui.drafts[key],undefined);
ui.drafts['risk-saved']='';$('assistantPrompt').value='';
await openRiskChat(context,null);
assert.equal($('assistantPrompt').value,'');assert.equal(ui.drafts[key],undefined);
''')
