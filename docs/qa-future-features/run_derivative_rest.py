"""Independent opt-in REST recovery and actual dashboard collateral acceptance.

Only use an explicitly supplied disposable loopback fixture. Credentials and
session tokens are never retained. Original synthetic financial terms are
restored; no transaction or cash write is performed.
"""
from __future__ import annotations
import argparse
import base64
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit
import httpx

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent
def redact(value):
    if isinstance(value,dict):return {k:redact(v) for k,v in value.items() if "token" not in k.lower() and "password" not in k.lower()}
    if isinstance(value,list):return [redact(v) for v in value]
    return value
def clean(data):
    return {k:{f:v for f,v in row.items() if f!="verification_status"} for k,row in deepcopy(data).items()}
def summarize(context,cash):
    script=r'''
const fs=require('node:fs'),r=require('./web/financial-risk.js'),raw=JSON.parse(fs.readFileSync(0,'utf8'));
const opt={baseCurrency:raw.context.base_currency,asOf:raw.context.observed_at,cashAccounts:raw.cash};
const total=r.calculate(raw.context.items,opt),accounts={};
for(const c of raw.cash)accounts[c.account_id]=r.calculate(raw.context.items.filter(i=>i.holding.account_id===c.account_id),{...opt,cashAccounts:[c]});
process.stdout.write(JSON.stringify({total,accounts}));
'''
    result=subprocess.run(["node","-e",script],input=json.dumps({"context":context,"cash":cash}),cwd=ROOT,text=True,capture_output=True,check=True)
    return json.loads(result.stdout)

def browser_collateral(url,credentials,account_b,currency):
    os.environ["CONFIG_PATH"]=str(ROOT/"config.example.yaml")
    os.environ["DATA_DIR"]=tempfile.mkdtemp(prefix="portfolio-rest-browser-")
    sys.path[:0]=[str(ROOT),str(ROOT/"tests")]
    from test_native_account_history_qa import chromium
    with tempfile.TemporaryDirectory(prefix="portfolio-collateral-browser-",ignore_cleanup_errors=True) as directory:
        gen=chromium.__wrapped__(Path(directory));command,evaluate=next(gen)
        def wait(expression):
            end=time.monotonic()+60
            while time.monotonic()<end:
                if evaluate(expression):return
                time.sleep(.1)
            raise AssertionError("Required nonsecret browser condition not reached: "+expression)
        def click(selector):
            evaluate(f"document.querySelector({json.dumps(selector)}).scrollIntoView({{block:'center'}})")
            b=evaluate(f"(()=>{{const r=document.querySelector({json.dumps(selector)}).getBoundingClientRect();return {{x:r.x+r.width/2,y:r.y+r.height/2}};}})()")
            for kind in ("mousePressed","mouseReleased"):command("Input.dispatchMouseEvent",{"type":kind,"button":"left","clickCount":1,**b})
        try:
            command("Emulation.setFocusEmulationEnabled",{"enabled":True})
            command("Emulation.setDeviceMetricsOverride",{"width":1440,"height":1000,"deviceScaleFactor":1,"mobile":False})
            command("Page.navigate",{"url":url.replace("127.0.0.1","localhost")})
            wait("typeof state!=='undefined' && document.querySelector('#loginUsername')?.getClientRects().length")
            for selector,value in [("#loginUsername",credentials["username"]),("#loginPassword",credentials["password"])]:
                click(selector);command("Input.insertText",{"text":value})
            click('#loginButton')
            wait("state.auth?.user && document.querySelector('#authOverlay').hidden && state.portfolioReady && !state.portfolioRefreshPending")
            evaluate("state.language='en';state.baseCurrency="+json.dumps(currency)+";applyLanguage();renderAnalytics(state.items);")
            amount=evaluate("Number(document.querySelector('.portfolio-value-card .balance-value').innerText.replace(/[^0-9.-]/g,''))")
            account=evaluate(f"Number(document.querySelector('[data-account-summary=\"{account_b}\"] .account-summary-balance strong').innerText.replace(/[^0-9.-]/g,''))")
            tooltip=evaluate("document.querySelector('.portfolio-value-card .balance-value').getAttribute('aria-label')")
            assert amount==2600 and account==1100,(amount,account)
            assert "Collateral outside recorded cash" in tooltip
            capture=command("Page.captureScreenshot",{"format":"png"})
            (OUT/"live-derivative-external-collateral.png").write_bytes(base64.b64decode(capture["data"]))
            return {"portfolio_value":amount,"account_b_value":account,"currency":currency,"tooltip":tooltip,"verdict":"pass"}
        finally:gen.close()

def main():
    p=argparse.ArgumentParser();p.add_argument('--credentials',required=True,type=Path);p.add_argument('--ids',required=True,type=Path);args=p.parse_args()
    ids=json.loads(args.ids.read_text());credentials=json.loads(args.credentials.read_text())
    assert urlsplit(ids['url']).hostname in {'127.0.0.1','localhost'}
    records=[]
    with httpx.Client(base_url=ids['url'],timeout=30) as c:
        auth=c.post('/api/auth/login',json=credentials);auth.raise_for_status()
        c.headers['Cookie']='__Host-portfolio_session='+auth.cookies.get('__Host-portfolio_session')
        c.headers['X-CSRF-Token']=auth.json()['csrf_token']
        def get(path,**kwargs):
            response=c.get(path,**kwargs);response.raise_for_status();return response.json()
        def context():return get('/api/portfolio/financial-risk/context',params={'base_currency':'ILS'})
        def evidence(key):return get('/api/financial-risk/inputs',params={'security_key':key})
        def save(key,data):
            current=evidence(key)
            response=c.put('/api/financial-risk/inputs',json={"security_key":key,"expected_identity":current['identity_token'],"expected_revision":current['revision'],"data":clean(data)})
            response.raise_for_status();return response.json()
        def record(stage):
            ctx=context();cash=[{"account_id":a['id'],"currency":a['currency'],"value":get(f"/api/local/accounts/{a['id']}/cash-balance")['cash']} for a in ctx['accounts']]
            observed=summarize(ctx,cash);records.append({"stage":stage,"context":redact(ctx),"cash":cash,"actual":observed});return ctx,observed
        option_key=ids['QAPUT']['security_key'];future_key=ids['QAFUT']['security_key'];a,b=ids['account_a'],ids['account_b']
        original_option=deepcopy(evidence(option_key)['local_data']);original_future=deepcopy(evidence(future_key)['local_data'])
        before_ledger=get('/api/local/securities')
        try:
            _,before=record('before');assert before['accounts'][a]['net_equity']==1500 and before['accounts'][b]['net_equity']==980 and before['total']['net_equity']==2480
            current=evidence(option_key)
            response=c.request('DELETE','/api/financial-risk/inputs',json={"security_key":option_key,"expected_identity":current['identity_token'],"expected_revision":current['revision']});response.raise_for_status()
            unknown,assessment=record('cleared_terms_unknown_but_context_readable')
            item=next(i for i in unknown['items'] if i['holding']['symbol']=='QAPUT')
            assert item['holding']['market_value'] is None and assessment['total']['net_equity'] is None
            assert assessment['accounts'][b]['net_equity']==980
            save(option_key,original_option)
            corrected,assessment=record('restored_terms_current_value_corrected')
            assert next(i for i in corrected['items'] if i['holding']['symbol']=='QAPUT')['holding']['market_value']==500
            assert assessment['accounts'][a]['net_equity']==1500 and assessment['total']['net_equity']==2480
            changed=deepcopy(original_future)
            changed['contract'].update(margin_account_id=b,unsettled_pnl=0,margin_posted=100,margin_in_cash=False)
            save(future_key,changed)
            _,external=record('explicit_external_collateral')
            assert external['accounts'][b]['net_equity']==1100 and external['total']['net_equity']==2600
            browser=browser_collateral(ids['url'],credentials,b,'ILS')
        finally:
            save(option_key,original_option);save(future_key,original_future)
        _,restored=record('original_terms_restored')
        assert restored['total']['net_equity']==2480 and get('/api/local/securities')==before_ledger
    result={"verdict":"pass","records":records,"browser":browser,"ledger_unchanged":True,
        "engine_sha256":hashlib.sha256((ROOT/'web/financial-risk.js').read_bytes()).hexdigest()}
    (OUT/'derivative-rest-independent.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({"verdict":"pass","stages":len(records),"unknown_context_status":200,"corrected_option":500,"account_a_equity":1500,"external_margin_account_b_equity":1100,"restored_total_equity":2480,"currency":"ILS","ledger_unchanged":True}))

if __name__=='__main__':main()
