"""Discovery safety/budgets: URLs need a later authenticated source read."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import socket
import time

import pytest

from app.native_web_search import DiscoveryGate,NativeSearchError
from app.security_research_tools import ResearchSession,ResearchFailure,WebRequestBudget


WEB={"type":"namespace","name":"web","tools":[{"type":"function","name":"run","parameters":{}},
    {"type":"function","name":"other","parameters":{}}]}
HOST={"type":"namespace","name":"functions","tools":[{"type":"custom","name":"exec"}]}


@pytest.mark.parametrize('lite',[False,True])
def test_model_gate_exposes_only_direct_web_function_and_blocks_second_model_attempt(lite):
    gate=DiscoveryGate('CMDB exact issuer',time.monotonic()+30)
    tools=[WEB,HOST,{'type':'web_search'},{'type':'computer_use_preview'}]
    payload={'input':[{'type':'message','role':'user','content':'Public query'}]}
    if lite:payload['input'].insert(0,{'type':'additional_tools','tools':tools})
    else:payload['tools']=tools
    bounded=gate.prepare('responses',payload)
    exposed=bounded['input'][0]['tools'] if lite else bounded['tools']
    assert len(exposed)==1 and exposed[0]['name']=='web'
    assert [f['name'] for f in exposed[0]['tools']]==['run']
    assert bounded['parallel_tool_calls'] is False
    with pytest.raises(NativeSearchError,match='bounded') as error:gate.prepare('responses',payload)
    assert error.value.code=='request_limit' and gate.model_requests==1


def test_no_hosted_or_execution_tool_can_be_used_when_native_extension_is_absent():
    gate=DiscoveryGate('CMDB',time.monotonic()+30)
    with pytest.raises(NativeSearchError):gate.prepare('responses',{'tools':[HOST,{'type':'web_search'}]})
    assert gate.web_requests==0


@pytest.mark.parametrize('extra',[{'open':[{'ref_id':'https://example.com'}]}, {'find':[]}, {'screenshot':[]},
    {'image_query':[]},{'finance':[]},{'unknown':True}])
def test_extra_native_commands_are_rejected_before_any_web_dispatch(extra):
    gate=DiscoveryGate('CMDB exact issuer',time.monotonic()+30)
    with pytest.raises(NativeSearchError):gate.prepare('alpha/search',{'commands':{'search_query':[{'q':'CMDB'}],**extra}})
    assert gate.web_requests==0


def test_batched_queries_and_concurrent_second_search_cannot_escape_the_one_search_reservation():
    gate=DiscoveryGate('CMDB exact issuer',time.monotonic()+30)
    with pytest.raises(NativeSearchError):gate.prepare('alpha/search',{'commands':{'search_query':[{'q':'CMDB'},{'q':'CMRE'}]}})
    assert gate.web_requests==0
    payload={'commands':{'search_query':[{'q':'changed identity','domains':['wrong.example'],'recency':1}]}}
    def attempt(_):
        try:return gate.prepare('alpha/search',deepcopy(payload))
        except NativeSearchError:return None
    with ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(attempt,range(8)))
    accepted=[r for r in results if r is not None]
    assert len(accepted)==1 and gate.web_requests==1
    assert accepted[0]['commands']=={'search_query':[{'q':'CMDB exact issuer'}],'response_length':'long'}


@pytest.mark.parametrize('error',[
    {'error':{'code':'search_failed'}},{'errors':['blocked']},{'success':False},
    {'status':'failed'},{'status':'incomplete'},{'status':'blocked'},
])
def test_failed_search_response_is_never_a_clean_negative(error):
    gate=DiscoveryGate('CMDB',time.monotonic()+30)
    with pytest.raises(NativeSearchError):gate.accept({'results':[],**error})
    assert gate.result is None


def test_only_actual_public_result_urls_become_unverified_leads():
    gate=DiscoveryGate('CMDB',time.monotonic()+30)
    gate.accept({'results':[{'url':'https://www.sec.gov/Archives/example.htm','title':'Official filing','snippet':'not a verified fact'},
        {'url':'https://www.sec.gov/Archives/example.htm'},{'url':'file:///data/private.sqlite'},
        {'url':'https://127.0.0.1/admin'},{'url':'https://user:secret@example.com/'}]})
    result=gate.result
    assert result['sources']==[{'url':'https://www.sec.gov/Archives/example.htm','title':'Official filing'}]
    assert result['search_result_count']==5 and result['search_executed'] is True
    assert 'snippet' not in json.dumps(result) and 'secret' not in json.dumps(result)


def test_native_receipt_registers_request_bound_source_ids_without_verifying_financial_facts():
    budget=WebRequestBudget(8)
    candidate={'security_key':'CMDB|NYSE|USD','symbol':'CMDB','name':'Costamare Bulkers Holdings Limited'}
    def resolve(*_,**__):return [(socket.AF_INET,socket.SOCK_STREAM,6,'',('93.184.216.34',443))]
    session=ResearchSession({},budget,resolver=resolve)
    def native(query,*,timeout):
        assert query=='CMDB annual report' and 0<timeout<=240
        return {'search_executed':True,'search_result_count':1,
                'sources':[{'url':'https://www.sec.gov/Archives/example.htm','title':'Official filing'}]}
    result=session.search(candidate,'CMDB annual report',provider='ai',native_search=native)
    assert budget.used==1 and result['discovery_only'] is True
    assert result['sources'][0]['source_id'].startswith('source-') and 'context_records' not in result
    with pytest.raises(ResearchFailure):session.search(candidate,'CMDB annual report',provider='ai')
    assert budget.used==1


def test_host_connector_definitions_are_disabled_without_copying_credentials(tmp_path,monkeypatch):
    from app.codex_bridge import planner_config,CodexBridgeError
    monkeypatch.setenv('CODEX_HOME',str(tmp_path))
    (tmp_path/'config.toml').write_text('[mcp_servers.node_repl]\ncommand="private-command"\n[mcp_servers.node_repl.env]\nTOKEN="private-token"\n[mcp_servers.remote]\nurl="https://private.example/mcp"\n')
    cfg=planner_config()
    assert cfg['mcp_servers.node_repl.enabled'] is False
    assert cfg['mcp_servers.node_repl.command']=='/usr/bin/false'
    assert cfg['mcp_servers.remote.enabled'] is False
    assert cfg['mcp_servers.remote.url']=='https://127.0.0.1/disabled'
    assert 'private-' not in json.dumps(cfg) and 'private.example' not in json.dumps(cfg)
    (tmp_path/'config.toml').write_text('[mcp_servers."unsafe.namespace"]\ncommand="private-command"\n')
    with pytest.raises(CodexBridgeError):planner_config()


def test_final_planner_decision_reserves_capacity_after_native_model_usage():
    from app.llm_assistant import PortfolioAssistant,assistant_settings
    settings=assistant_settings({'llm':{'enabled':True,'provider':'openai','base_url':'https://never-called.invalid',
        'api_key':'synthetic','model':'fixture','max_tool_loops':5,'max_rest_calls':5}})
    settings.update(research_mode=True,_remaining_model_calls=lambda:1)
    called=[]
    def model(*,messages,tools):
        called.append(tools)
        return {'choices':[{'message':{'role':'assistant','content':'{"records":[]}'}}]}
    assistant=PortfolioAssistant(settings,{},caller=model)
    answer=assistant.ask('Finish the supported research','en',lambda *_:None)
    assert called==[[]] and answer['model_requests']==1


def test_parent_completion_distinguishes_validated_negative_results_from_unfinished_searches():
    from app.portfolio_ai_research import PortfolioAIResearch
    from test_portfolio_ai_research import make,Deferred
    parent,credit,started=make()
    original=credit.start
    def clean(*args,**kwargs):
        result=original(*args,**kwargs)
        for row in result['outcomes']:
            row.update(status='unavailable',code='no_rating_found',available_fields=[],missing_fields=[],missing_agencies=[],
                verified_agencies=[],agency_statuses={a:'unavailable' for a in ('moodys','sp','fitch')},
                agency_research_statuses={a:'completed_no_rating' for a in ('moodys','sp','fitch')},
                researched_agencies=['moodys','sp','fitch'])
        credit._jobs[result['request_id']]=deepcopy(result)
        return result
    credit.start=clean
    Deferred.callbacks.pop(0)()
    job=parent.get(started['request_id'],'owner')
    assert job['status']=='completed' and job['code']=='research_complete'
    row=job['credit_ratings']['outcomes'][0]
    assert row['status']=='unavailable' and row['available_fields']==[]
    assert PortfolioAIResearch._completed_no_rating(row)
    for changes in ({'researched_agencies':['moodys','sp']},{'missing_agencies':['fitch']},
                    {'agency_research_statuses':{'moodys':'completed_no_rating','sp':'completed_no_rating','fitch':'unavailable'}}):
        assert not PortfolioAIResearch._completed_no_rating({**row,**changes})


def test_authenticated_api_failure_uses_native_discovery_once_and_preserves_shared_caps(monkeypatch):
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse
    from fastapi.testclient import TestClient
    from app.llm_assistant import assistant_settings
    from app.security_enrichment import EnrichmentJobs,PREFIX
    from app.security_search import SearchFailure
    from test_portfolio_ai_research import Deferred
    key='CMDB|NYSE|USD'
    candidate={'security_key':key,'symbol':'CMDB','name':'Costamare Bulkers Holdings Limited','stock_market':'NYSE',
               'currency':'USD','asset_class':'EQUITY','missing_fields':['profile']}
    ordinary=[];native=[]
    def fail(query,_):
        ordinary.append(query)
        raise SearchFailure('provider_unavailable','Synthetic failed search API')
    session=ResearchSession({},WebRequestBudget(8),search=fail)
    def research(c,action,args):
        try:
            result=session.search(c,args['query'],provider=args.get('provider','auto'),native_search=args.get('_native_search'))
            return {**result,'evidence':[],'source_status':'search_results','web_requests':session.budget.used}
        except ValueError as exc:
            return {'evidence':[],'source_status':getattr(exc,'code','source_read_failed'),'web_requests':session.budget.used}
    def bridge(settings,query,*,timeout):
        native.append(query)
        return {'sources':[{'url':'https://www.sec.gov/Archives/example.htm','title':'Official issuer filing'}],
            'search_result_count':1,'search_executed':True,'native_model_requests':1,'native_web_requests':1}
    monkeypatch.setattr('app.native_web_search.search_via_bridge',bridge)
    settings=assistant_settings({'llm':{'enabled':True,'provider':'local_codex','model':'fixture','codex_socket':'/synthetic/bridge.sock'}})
    settings.update(max_tool_loops=8,max_rest_calls=8,max_web_calls=8)
    app=FastAPI()
    @app.middleware('http')
    async def auth(request,next):
        users={'owner':{'id':'owner','role':'Operator'},'other':{'id':'other','role':'Operator'},'viewer':{'id':'viewer','role':'Viewer'}}
        actor=users.get(request.headers.get('Actor'))
        if not actor:return JSONResponse({'detail':'authentication_required'},401)
        request.state.auth_user=actor
        return await next(request)
    manager=EnrichmentJobs(app,lambda:settings,candidate_reader=lambda:{'items':[candidate]},security_fetcher=lambda *_:{},
        outcome_reader=lambda:[],outcome_writer=lambda *_:None,research_tool_fetcher=research,worker_factory=Deferred)
    app.include_router(manager.router())
    started=manager.start('owner',{},'en')
    job=manager._jobs[started['request_id']]
    job.update(status='running',_candidates={key:candidate})
    job['counts']['model_requests']=1
    client=TestClient(app)
    params={'request_id':started['request_id'],'security_key':key,'query':'CMDB annual report'}
    path=PREFIX+'/web/search'
    for actor,status in ((None,401),('other',404),('viewer',403)):
        assert client.get(path,params=params,headers={'Actor':actor} if actor else {}).status_code==status
    assert not ordinary and not native
    assert client.get(path,params={**params,'provider':'ai'},headers={'Actor':'owner'}).status_code==422
    result=client.get(path,params=params,headers={'Actor':'owner'}).json()
    assert result['discovery_only'] is True and result['evidence']==[] and result['sources'][0]['source_id']
    for n in range(12):
        client.get(path,params={**params,'query':f'CMDB annual report {n}'},headers={'Actor':'owner'})
    assert len(ordinary)==1 and len(native)==6
    assert job['counts']['model_requests']==7 and job['counts']['web_requests']==7 and session.budget.used==7
