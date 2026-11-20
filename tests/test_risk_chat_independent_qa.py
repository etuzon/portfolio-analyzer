"""Independent behavioral checks; synthetic disposable browser, no runtime state."""
import json
import base64
import time

import pytest

from test_native_account_history_qa import browser_document, chromium


def risk_page(tmp_path, language):
    page = browser_document(tmp_path, language)
    # The shared harness's semicolon regex truncates the Google font URL before
    # its closing parenthesis, swallowing :root. Keep all actual theme rules.
    import re
    from test_native_account_history_qa import ROOT
    (tmp_path/'styles.css').write_text(re.sub(r'@import\s+url\(.*?\);','',(ROOT/'web/styles.css').read_text()))
    app = tmp_path / 'app.js'
    app.write_text(app.read_text()+r'''
qa.ready=false;qa.calls=[];state.auth.user.role='Admin';state.financialSelection={threshold_pct:20,horizon_days:365,loss_definition:'drawdown'};
const qaAccount={id:'qa-a',account_id:'QA account',username:'QA account',currency:'USD',initial_cash:1000,persons:[]};
const qaItem={holding:{symbol:'QA',asset_class:'EQUITY',currency:'USD',account_id:'qa-a',quantity:2,market_value:200},financial_risk:{security_key:'qa-key'},stress_risk:{security_key:'qa-key'}};
const qaContext={base_currency:'USD',observed_at:'2026-11-20',accounts:[qaAccount],items:[qaItem],transactions:[],registered_securities:[],source_issues:[]};
state.baseCurrency='USD';state.localAccounts=[qaAccount];state.items=[qaItem];
api=async(path,options={})=>{qa.calls.push({path,method:options.method||'GET'});if(path==='/api/assistant/chats')return {chats:[],max_chats:10};if(path==='/api/assistant/status')return {enabled:true};if(path.startsWith('/api/portfolio/financial-risk/context'))return structuredClone(qaContext);if(path.startsWith('/api/financial-risk/inputs'))return {security_key:'qa-key',as_of:'2026-11-20',local_data:{},company:{},position_values:{},revision:0,identity_token:'synthetic'};if(path.startsWith('/api/financial-risk/funding'))return {account_id:'qa-a',currency:'USD',data:{},revision:0};return {items:[]};};
openFinancialRisk('qa-a','qa-key').then(()=>{qa.ready=true});
''')
    return page


def ready(command,evaluate,page,width):
    command('Emulation.setDeviceMetricsOverride',{'width':width,'height':900,'deviceScaleFactor':1,'mobile':False})
    command('Page.navigate',{'url':page.as_uri()})
    end=time.monotonic()+15
    while time.monotonic()<end:
        if evaluate('window.qa?.ready || window.qa?.errors?.length'):break
        time.sleep(.05)
    assert evaluate('qa.errors')==[]
    assert evaluate('qa.ready')


@pytest.mark.parametrize('language,width',[('en',1440),('en',390),('he',1440),('he',390)])
def test_scoped_open_return_draft_preview_apply_without_save(tmp_path,chromium,language,width):
    command,evaluate=chromium
    ready(command,evaluate,risk_page(tmp_path,language),width)
    assert evaluate("[...document.querySelectorAll('[data-risk-chat]')].map(e=>e.dataset.riskChat)")
    evaluate("$('financialRiskEvidenceForm').elements.namedItem('company.metrics.revenue').value='123';document.querySelector('[data-risk-chat=company]').click();")
    end=time.monotonic()+5
    while evaluate('assistantUi().loading') and time.monotonic()<end:time.sleep(.05)
    assert evaluate("qa.calls.filter(c=>c.method!=='GET').length")==0
    assert evaluate("riskChatContext().kind")=='company'
    assert evaluate("$('financialRiskModal').inert")
    geometry=evaluate("(()=>{const e=$('assistantModal').querySelector('.modal-card'),r=e.getBoundingClientRect();return {left:r.left,right:r.right,client:e.clientWidth,scroll:e.scrollWidth,width:innerWidth}})()")
    assert geometry['left']>=0 and geometry['right']<=width and geometry['scroll']<=geometry['client']+1,geometry
    assert evaluate('innerWidth')==width
    if language=='he':
        for phrase in ['Return to risk','Fill information','AI suggestions are drafts','Nothing is saved']:
            assert phrase not in evaluate("$('assistantRiskContext').textContent")
    evidence=__import__('pathlib').Path('/tmp/risk-chat-independent-evidence');evidence.mkdir(exist_ok=True)
    (evidence/f'{language}-{width}.png').write_bytes(base64.b64decode(command('Page.captureScreenshot',{'format':'png'})['data']))
    assert evaluate("$('financialRiskEvidenceForm').elements.namedItem('company.metrics.revenue').value")=='123'
    evaluate("$('assistantPrompt').value='My retained risk question';closeModal($('assistantModal'));document.querySelector('[data-risk-chat=historical]').click();")
    while evaluate('assistantUi().loading') and time.monotonic()<end:time.sleep(.05)
    assert evaluate("$('assistantPrompt').value")!='My retained risk question'
    evaluate("closeModal($('assistantModal'));document.querySelector('[data-risk-chat=company]').click();")
    while evaluate('assistantUi().loading') and time.monotonic()<end:time.sleep(.05)
    assert evaluate("$('assistantPrompt').value")=='My retained risk question'
    evaluate("assistantUi().chat={id:'qa-chat',risk_context:assistantUi().pendingRiskContext,messages:[{role:'assistant',content:'Review your explicit amount',risk_fields:[{field:'company.metrics.revenue',value:'456'},{field:'contract.margin_account_id',value:'other'}]}]};assistantUi().pendingRiskContext=null;renderAssistantChat();reviewRiskChatProposal(0);")
    assert evaluate("$('assistantRiskReview').hidden") is False
    assert evaluate("assistantUi().riskReview.fields.length")==1
    assert evaluate("$('assistantRiskReview').querySelectorAll('input:checked').length")==0
    evaluate('applyRiskChatProposal()')
    assert evaluate("$('financialRiskEvidenceForm').elements.namedItem('company.metrics.revenue').value")=='123'
    evaluate("$('assistantRiskReview').querySelector('input').checked=true;applyRiskChatProposal();")
    assert evaluate("$('assistantModal').hidden")
    assert evaluate("!$('financialRiskModal').inert")
    assert evaluate("$('financialRiskEvidenceForm').elements.namedItem('company.metrics.revenue').value")=='456'
    assert evaluate("qa.calls.filter(c=>c.method!=='GET').length")==0
    assert evaluate('qa.errors')==[]


def test_changed_loss_selection_cannot_apply_old_chat_proposal(tmp_path,chromium):
    command,evaluate=chromium
    ready(command,evaluate,risk_page(tmp_path,'en'),1440)
    evaluate("document.querySelector('[data-risk-chat=company]').click();")
    end=time.monotonic()+5
    while evaluate('assistantUi().loading') and time.monotonic()<end:time.sleep(.05)
    evaluate("assistantUi().chat={id:'qa-chat',risk_context:assistantUi().pendingRiskContext,messages:[{role:'assistant',content:'Draft',risk_fields:[{field:'company.metrics.revenue',value:'456'}]}]};assistantUi().pendingRiskContext=null;state.financialSelection={threshold_pct:50,horizon_days:30,loss_definition:'terminal'};renderAssistantChat();reviewRiskChatProposal(0);")
    assert evaluate('assistantUi().riskReview') is None, 'Old selection proposal remains applicable to a different loss assessment'


@pytest.mark.skipif(__import__('os').environ.get('RISK_CHAT_QA_REAL')!='1',reason='Opt-in bounded local AI acceptance')
def test_real_local_ai_unknown_funding_and_explicit_percent(risk_api,monkeypatch):
    from pathlib import Path
    from app import main
    from app.config import AppConfig
    from test_risk_chat_backend import context
    env=risk_api
    monkeypatch.setattr(main,'config',AppConfig(raw={'llm':{'enabled':True,'provider':'local_codex','codex_socket':'/tmp/portfolio-risk-chat-independent-qa.sock','max_tool_loops':2}},path=Path('/tmp/unused-risk-chat-qa-config')))
    before=env.store.change_token()
    result=env.client.post('/api/assistant/questions',json={'prompt':'My annual borrowing rate is 5%. Propose that exact form value for review. What funding information is still unknown? Do not estimate or save anything.','language':'en','risk_context':context(account_id=env.account['id'])})
    output={'http_status':result.status_code,'response':result.json(),'unchanged_portfolio':env.store.change_token()==before}
    Path('/tmp/risk-chat-real-independent-qa.json').write_text(json.dumps(output,ensure_ascii=False,indent=2))
    assert result.status_code==200,result.text
    body=result.json()
    assert body['support_status']=='answered'
    assert {'field':'funding.annual_rate','value':'5'} in body['risk_fields']
    assert env.store.change_token()==before
    assert env.client.get('/api/financial-risk/funding',params={'account_id':env.account['id']}).json()['revision']==0

from test_risk_chat_backend import risk_api


def test_actual_authenticated_browser_question_funding_preview_and_explicit_save(tmp_path,chromium,risk_api,monkeypatch):
    import socket
    import threading
    from types import SimpleNamespace
    import uvicorn
    from app import main
    from app.llm_assistant import PortfolioAssistant
    env=risk_api
    monkeypatch.setattr(main,'_record_log',lambda *args,**kwargs:None)
    payload={'items':[],'status':{},'refresh_pending':False,'refresh_state':'ready'}
    monkeypatch.setattr(main,'portfolio_payload',lambda **kwargs:payload)
    monkeypatch.setattr(main,'hub',lambda:SimpleNamespace(providers=[]))
    monkeypatch.setattr(main,'_portfolio_refresh_in_progress',False)
    monkeypatch.setattr(main,'_portfolio_refresh_failure',None)
    monkeypatch.setattr(main,'_portfolio_cache',{'signature':main.portfolio_cache_signature(),'expires_at':time.time()+300,'payload':payload})
    def provider(self,*,messages,tools):
        return {'choices':[{'message':{'content':json.dumps({'answer':'Your 5% rate is a draft. Other funding evidence remains unknown.','support_status':'answered','risk_fields':[{'field':'funding.annual_rate','value':'5'},{'field':'funding.as_of','value':'20/11/2026'},{'field':'funding.notes','value':'Synthetic user lender agreement'}]})}}]}
    monkeypatch.setattr(PortfolioAssistant,'_call_provider',provider)
    sock=socket.socket();sock.bind(('127.0.0.1',0));sock.listen(100);port=sock.getsockname()[1]
    server=uvicorn.Server(uvicorn.Config(main.app,log_level='critical',lifespan='off'))
    thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True);thread.start()
    command,evaluate=chromium
    def wait(expression,seconds=15):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            if evaluate('Boolean('+expression+')'):return
            time.sleep(.05)
        raise AssertionError(expression)
    try:
        command('Page.navigate',{'url':f'http://localhost:{port}/'})
        wait("typeof state!=='undefined' && $('loginUsername')")
        evaluate("$('loginUsername').value='admin';$('loginPassword').value='Synthetic-Only-Password-2026!';$('loginButton').click();")
        wait('Boolean(state.auth.user)')
        evaluate("state.baseCurrency='USD';state.language='en';applyLanguage();openFinancialRisk("+json.dumps(env.account['id'])+");")
        wait("Boolean($('financialFundingForm'))")
        evaluate("document.querySelector('[data-risk-chat=funding]').click();")
        wait("!$('assistantModal').hidden && !assistantUi().loading")
        assert evaluate('assistantUi().chat') is None
        command('Emulation.setDeviceMetricsOverride',{'width':390,'height':900,'deviceScaleFactor':1,'mobile':False})
        evaluate("state.language='he';applyLanguage();renderAssistantChat();")
        evidence=__import__('pathlib').Path('/tmp/risk-chat-independent-evidence');evidence.mkdir(exist_ok=True)
        (evidence/'actual-authenticated-he-390.png').write_bytes(base64.b64decode(command('Page.captureScreenshot',{'format':'png'})['data']))
        command('Emulation.setDeviceMetricsOverride',{'width':1440,'height':900,'deviceScaleFactor':1,'mobile':False})
        evaluate("state.language='en';applyLanguage();renderAssistantChat();")
        evaluate("$('assistantPrompt').value='My annual rate is5%, observed20/11/2026, from my synthetic lender agreement';$('askAssistant').click();")
        wait("!assistantUi().sending && Boolean(assistantUi().chat)")
        assert evaluate('assistantUi().chat.messages.length')==2
        assert env.client.get('/api/financial-risk/funding',params={'account_id':env.account['id']}).json()['revision']==0
        evaluate("document.querySelector('[data-risk-proposal]').click();")
        wait("Boolean(assistantUi().riskReview)")
        evaluate("$('assistantRiskReview').querySelectorAll('input[type=checkbox]').forEach(e=>e.checked=true);document.querySelector('[data-risk-apply]').click();")
        wait("$('assistantModal').hidden")
        assert evaluate("$('financialFundingForm').elements.namedItem('funding.annual_rate').value")=='5'
        assert env.client.get('/api/financial-risk/funding',params={'account_id':env.account['id']}).json()['revision']==0
        evaluate("$('financialFundingForm').requestSubmit()")
        wait("$('financialFundingStatus').textContent.includes('Saved')")
        saved=env.client.get('/api/financial-risk/funding',params={'account_id':env.account['id']}).json()
        assert saved['data']['annual_rate']==.05
        assert saved['data']['as_of']=='2026-11-20'
    finally:
        server.should_exit=True;thread.join(timeout=5);sock.close()


def test_viewer_can_discuss_but_cannot_review_or_apply(tmp_path,chromium):
    command,evaluate=chromium
    ready(command,evaluate,risk_page(tmp_path,'en'),1440)
    evaluate("state.auth.user.role='Viewer';renderFinancialSecurityEvidence();document.querySelector('[data-risk-chat=company]').click();")
    end=time.monotonic()+5
    while evaluate('assistantUi().loading') and time.monotonic()<end:time.sleep(.05)
    assert evaluate('assistantUi().enabled')
    assert not evaluate("$('askAssistant').disabled")
    evaluate("assistantUi().chat={id:'qa',risk_context:assistantUi().pendingRiskContext,messages:[{role:'assistant',content:'A draft',risk_fields:[{field:'company.metrics.revenue',value:'5'}]}]};assistantUi().pendingRiskContext=null;renderAssistantChat();reviewRiskChatProposal(0);")
    assert evaluate("document.querySelector('[data-risk-proposal]').disabled")
    assert evaluate('assistantUi().riskReview') is None
    assert evaluate("$('financialRiskEvidenceForm').querySelector('fieldset').disabled")


def test_close_during_loading_keeps_risk_and_scoped_draft(tmp_path,chromium):
    command,evaluate=chromium
    ready(command,evaluate,risk_page(tmp_path,'en'),1440)
    evaluate("qa.originalApi=api;qa.release=null;api=(path,opt)=>path==='/api/assistant/chats'?new Promise(r=>qa.release=r):qa.originalApi(path,opt);document.querySelector('[data-risk-chat=company]').click();")
    assert evaluate('assistantUi().loading')
    evaluate("$('assistantPrompt').value='Question typed while loading';closeModal($('assistantModal'));qa.release({chats:[],max_chats:10});")
    end=time.monotonic()+5
    while evaluate('assistantUi().loading') and time.monotonic()<end:time.sleep(.05)
    assert evaluate("$('assistantModal').hidden")
    assert evaluate("!$('financialRiskModal').inert")
    assert evaluate("qa.calls.filter(c=>c.method!=='GET').length")==0
    assert evaluate('qa.errors')==[]
    evaluate("api=qa.originalApi;document.querySelector('[data-risk-chat=company]').click();")
    end=time.monotonic()+5
    while evaluate('assistantUi().loading') and time.monotonic()<end:time.sleep(.05)
    assert evaluate("$('assistantPrompt').value")=='Question typed while loading'


def test_failed_history_load_retry_and_changed_field_protection(tmp_path,chromium):
    command,evaluate=chromium
    ready(command,evaluate,risk_page(tmp_path,'en'),1440)
    evaluate("qa.originalApi=api;api=(path,opt)=>path==='/api/assistant/chats'?Promise.reject(new Error('offline')):qa.originalApi(path,opt);document.querySelector('[data-risk-chat=company]').click();")
    end=time.monotonic()+5
    while evaluate('assistantUi().loading') and time.monotonic()<end:time.sleep(.05)
    assert evaluate('assistantUi().retry')=='risk'
    assert not evaluate("$('retryAssistant').hidden")
    evaluate("api=qa.originalApi;$('retryAssistant').click();")
    while evaluate('assistantUi().loading') and time.monotonic()<end:time.sleep(.05)
    assert evaluate('riskChatContext().kind')=='company'
    evaluate("assistantUi().chat={id:'qa',risk_context:assistantUi().pendingRiskContext,messages:[{role:'assistant',content:'Draft',risk_fields:[{field:'company.metrics.revenue',value:'456'}]}]};assistantUi().pendingRiskContext=null;renderAssistantChat();reviewRiskChatProposal(0);")
    evaluate("$('assistantRiskReview').querySelector('input').checked=true;$('financialRiskEvidenceForm').elements.namedItem('company.metrics.revenue').value='999';applyRiskChatProposal();")
    assert not evaluate("$('assistantModal').hidden")
    assert evaluate("$('financialRiskEvidenceForm').elements.namedItem('company.metrics.revenue').value")=='999'
    assert evaluate("qa.calls.filter(c=>c.method!=='GET').length")==0


def test_proposals_never_cross_position_account_binding(tmp_path,chromium):
    command,evaluate=chromium
    ready(command,evaluate,risk_page(tmp_path,'en'),1440)
    evaluate("financialRiskView.context.accounts.push({id:'qa-b',account_id:'Second account',currency:'USD'});renderFinancialSecurityEvidence();const f=$('financialRiskEvidenceForm');f.elements.namedItem('contract.kind').value='future';applyFinancialContractFields();document.querySelector('[data-risk-chat=company]').click();")
    end=time.monotonic()+5
    while evaluate('assistantUi().loading') and time.monotonic()<end:time.sleep(.05)
    evaluate("assistantUi().chat={id:'qa',risk_context:assistantUi().pendingRiskContext,messages:[{role:'assistant',content:'Draft',risk_fields:[{field:'contract.unsettled_pnl',value:'100'}]}]};assistantUi().pendingRiskContext=null;renderAssistantChat();reviewRiskChatProposal(0);")
    assert evaluate('Boolean(assistantUi().riskReview)')
    evaluate("$('assistantRiskReview').querySelector('input').checked=true;$('financialRiskEvidenceForm').elements.namedItem('contract.margin_account_id').value='qa-b';applyRiskChatProposal();")
    assert not evaluate("$('assistantModal').hidden")
    assert evaluate("$('financialRiskEvidenceForm').elements.namedItem('contract.unsettled_pnl').value")==''
    evaluate('assistantUi().riskReview=null;reviewRiskChatProposal(0)')
    assert evaluate('assistantUi().riskReview') is None


def test_native_keyboard_escape_restores_parent_and_opener(tmp_path,chromium):
    command,evaluate=chromium
    ready(command,evaluate,risk_page(tmp_path,'en'),390)
    command('Emulation.setFocusEmulationEnabled',{'enabled':True})
    evaluate("const b=document.querySelector('[data-risk-chat=company]');b.id='qa-risk-opener';b.scrollIntoView({block:'center'});b.focus();")
    assert evaluate('document.activeElement.id')=='qa-risk-opener',evaluate("({active:document.activeElement.outerHTML,inert:$('financialRiskModal').inert,hidden:$('financialRiskModal').hidden,errors:qa.errors})")
    command('Input.dispatchKeyEvent',{'type':'keyDown','key':'Enter','code':'Enter','windowsVirtualKeyCode':13,'text':'\r'})
    command('Input.dispatchKeyEvent',{'type':'keyUp','key':'Enter','code':'Enter','windowsVirtualKeyCode':13})
    end=time.monotonic()+5
    while evaluate("$('assistantModal').hidden || assistantUi().loading") and time.monotonic()<end:time.sleep(.05)
    assert not evaluate("$('assistantModal').hidden")
    assert evaluate('document.activeElement.id')=='assistantPrompt'
    command('Input.insertText',{'text':'Keep my keyboard draft'})
    command('Input.dispatchKeyEvent',{'type':'rawKeyDown','key':'Escape','code':'Escape','windowsVirtualKeyCode':27})
    command('Input.dispatchKeyEvent',{'type':'keyUp','key':'Escape','code':'Escape','windowsVirtualKeyCode':27})
    assert evaluate("$('assistantModal').hidden")
    assert evaluate("!$('financialRiskModal').hidden && !$('financialRiskModal').inert")
    evaluate('new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
    assert evaluate('document.activeElement.id')=='qa-risk-opener'
