"""Integrated UX evidence on an explicitly supplied disposable loopback fixture.

Authenticates through the real sign-in form; never prints credentials. The
supplied fixture must be synthetic. Browser transport faults are intentional;
invalid dates are rejected before a save reaches the application.
"""
import argparse,base64,json,shutil,subprocess,tempfile,time,urllib.request
from urllib.parse import urlsplit
from pathlib import Path
from websockets.sync.client import connect
parser=argparse.ArgumentParser()
parser.add_argument('--credentials',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
creds=json.loads(args.credentials.read_text())
assert urlsplit(creds['url']).hostname in {'127.0.0.1','localhost'}, 'A disposable local fixture is required' 
art=args.output;art.mkdir(parents=True,exist_ok=True)
profile=Path(tempfile.mkdtemp(prefix='financial-risk-ux-chrome-'))
chrome=shutil.which('chromium') or shutil.which('chromium-browser') or shutil.which('google-chrome')
p=subprocess.Popen([chrome,'--headless','--no-sandbox','--disable-gpu','--ignore-certificate-errors',f'--user-data-dir={profile}','--remote-debugging-port=0','about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 portfile=profile/'DevToolsActivePort'
 for _ in range(200):
  if portfile.exists():break
  time.sleep(.05)
 port=portfile.read_text().splitlines()[0]
 target=next(x for x in json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list')) if x['type']=='page')
 with connect(target['webSocketDebuggerUrl']) as sock:
  seq=0
  def cmd(method,params=None):
   global seq
   seq+=1;sock.send(json.dumps({'id':seq,'method':method,'params':params or {}}))
   while True:
    m=json.loads(sock.recv(timeout=20))
    if m.get('id')==seq:
     if 'error' in m:raise RuntimeError('Browser command failed: '+method)
     return m['result']
  def ev(expr):
   r=cmd('Runtime.evaluate',{'expression':expr,'returnByValue':True,'awaitPromise':True})
   if 'exceptionDetails' in r:raise RuntimeError(r['exceptionDetails'].get('exception',{}).get('description','Browser evaluation failed'))
   return r['result'].get('value')
  def wait(expr):
   for _ in range(400):
    if ev(expr):return
    time.sleep(.1)
   raise RuntimeError('Timed out waiting for a nonsecret UI condition: '+expr)
  cmd('Page.enable');cmd('Network.enable');cmd('Emulation.setFocusEmulationEnabled',{'enabled':True})
  cmd('Page.navigate',{'url':creds['url']})
  wait("document.querySelector('#loginUsername') && typeof state!=='undefined'")
  ev("$('authLanguage').value='en';$('authLanguage').dispatchEvent(new Event('change',{bubbles:true}));")
  ev("$('loginUsername').value="+json.dumps(creds['admin']['username'])+";$('loginPassword').value="+json.dumps(creds['admin']['password'])+";$('loginForm').requestSubmit();")
  wait("currentUser()?.role==='Admin' && $('authOverlay').hidden")
  print(json.dumps(ev("({portfolioReady:state.portfolioReady,items:state.items?.length,financialModule:typeof PortfolioFinancialRisk,financialUi:typeof openFinancialRisk,buttons:document.querySelectorAll('[data-open-financial-risk]').length,board:$('analyticsBoard')?.children.length,errors:state.portfolioLoadError || null})")))
  wait("!!document.querySelector('[data-open-financial-risk]')")
  ev("window.uxErrors=[];window.addEventListener('error',e=>uxErrors.push(e.message));window.addEventListener('unhandledrejection',e=>uxErrors.push(String(e.reason))); ")
  report=[]
  for lang,width in [('en',1440),('en',390),('he',1440),('he',390)]:
   cmd('Emulation.setDeviceMetricsOverride',{'width':width,'height':1000,'deviceScaleFactor':1,'mobile':False})
   ev("state.language="+json.dumps(lang)+";applyLanguage();")
   ev("(()=>{const opener=document.querySelector('#appNavigation [data-open-financial-risk]');if(innerWidth<=760 && !$('appNavigation').classList.contains('is-expanded'))$('navigationToggle').click();opener.closest('details').open=true;opener.focus();opener.click();})()")
   time.sleep(2)
   print(json.dumps(ev("({context:!!financialRiskView.context,evidence:!!financialRiskView.evidence,status:$('financialRiskStatus')?.textContent,errors:uxErrors})")))
   wait("financialRiskView.context && financialRiskView.evidence && !$('financialRiskModal').hidden")
   info=ev("""(()=>{const root=$('financialRiskModal'),card=root.querySelector('.modal-card'),r=card.getBoundingClientRect();return {locale:state.language,width:innerWidth,card:{left:r.left,right:r.right,client:card.clientWidth,scroll:card.scrollWidth},focus:document.activeElement.id,selection:[...$('financialRiskSelectionForm').elements].filter(e=>e.name).map(e=>({name:e.name,value:e.value,width:e.getBoundingClientRect().width,overflow:e.scrollWidth-e.clientWidth,step:e.step})),heading:$('financialRiskTitle').textContent,status:$('financialRiskStatus').textContent,errors:uxErrors};})()""")
   cmd('Page.captureScreenshot',{'format':'png'})
   (art/f'financial-risk-{lang}-{width}.png').write_bytes(base64.b64decode(cmd('Page.captureScreenshot',{'format':'png'})['data']))
   ev("$('financialRiskEvidenceForm').closest('details').open=true;$('financialRiskEvidenceForm').scrollIntoView({block:'start'});")
   info['overflowNodes']=ev("[...$('financialRiskModal').querySelectorAll('*')].filter(e=>e.clientWidth>0 && e.scrollWidth>e.clientWidth+2).map(e=>({tag:e.tagName,id:e.id,cls:String(e.className),cw:e.clientWidth,sw:e.scrollWidth,min:getComputedStyle(e).minWidth,overflow:getComputedStyle(e).overflowX})).slice(0,30)")
   info['fields']=ev("[...$('financialRiskEvidenceForm').querySelectorAll('input,select,textarea')].filter(e=>e.getClientRects().length).map(e=>{const r=e.getBoundingClientRect();return {name:e.name,width:r.width,left:r.left,right:r.right,overflow:e.scrollWidth-e.clientWidth,type:e.type,disabled:e.disabled};})")
   (art/f'financial-evidence-{lang}-{width}.png').write_bytes(base64.b64decode(cmd('Page.captureScreenshot',{'format':'png'})['data']))
   info['contractKinds']=ev("""(()=>{const f=$('financialRiskEvidenceForm'),kind=f.elements.namedItem('contract.kind'),out={};for(const value of ['option','future','']){kind.value=value;kind.dispatchEvent(new Event('change',{bubbles:true}));out[value||'none']=[...f.querySelectorAll('[name^=\"contract.\"]')].filter(e=>!e.disabled).map(e=>e.name);}return {fields:out,underlyingTag:f.elements.namedItem('contract.underlying_key').tagName,currencyTag:f.elements.namedItem('company.currency').tagName};})()""")
   assert info['contractKinds']['underlyingTag']=='SELECT'
   assert info['contractKinds']['currencyTag']=='SELECT'
   assert 'contract.strike' in info['contractKinds']['fields']['option'] and 'contract.futures_price' not in info['contractKinds']['fields']['option']
   assert 'contract.futures_price' in info['contractKinds']['fields']['future'] and 'contract.strike' not in info['contractKinds']['fields']['future']
   assert info['contractKinds']['fields']['none']==['contract.kind']
   info['periodValidation']=ev("""(()=>{const f=$('financialRiskSelectionForm'),e=f.elements.namedItem('horizon_days');e.value='1.5';e.dispatchEvent(new Event('input',{bubbles:true}));const valid=f.reportValidity(),message=e.validationMessage;e.value='365';e.dispatchEvent(new Event('input',{bubbles:true}));return {valid,message,step:e.step};})()""")
   assert not info['periodValidation']['valid'] and info['periodValidation']['step']=='1'
   if lang=='he':assert 'Please' not in info['periodValidation']['message']
   report.append(info)
   ev("$('financialRiskModal').querySelector('[data-close]').click();")
   wait("$('financialRiskModal').hidden")
  ev("(()=>{const opener=document.querySelector('#appNavigation [data-open-financial-risk]');if(innerWidth<=760 && !$('appNavigation').classList.contains('is-expanded'))$('navigationToggle').click();opener.closest('details').open=true;opener.focus();opener.click();})()")
  wait("financialRiskView.context && financialRiskView.evidence && !$('financialRiskModal').hidden")
  cmd('Network.setBlockedURLs',{'urls':['*://*/api/financial-risk/inputs?*']})
  ev('loadFinancialRiskEvidence()')
  assert ev("!!document.querySelector('[data-financial-evidence-retry]')")
  cmd('Network.setBlockedURLs',{'urls':[]})
  ev("document.querySelector('[data-financial-evidence-retry]').click();")
  wait("!!$('financialRiskEvidenceForm')")
  assert ev("document.activeElement.name==='financialSecurity'")
  ev("$('financialRiskEvidenceForm').closest('details').open=true;const bad=$('financialRiskEvidenceForm').elements.namedItem('company.as_of');bad.value='31/02/2026';bad.dispatchEvent(new Event('input',{bubbles:true}));$('financialRiskEvidenceForm').requestSubmit();")
  wait("document.activeElement.name==='company.as_of' && document.activeElement.getAttribute('aria-invalid')==='true'")
  recovery={'evidenceRetry':True,'invalidDateDraftRetained':ev("$('financialRiskEvidenceForm').elements.namedItem('company.as_of').value==='31/02/2026'"),'errors':ev('uxErrors')}
  ev("const selection=$('financialRiskSelectionForm');selection.elements.namedItem('account').value=String(financialRiskView.context.accounts[0].id);selection.requestSubmit();")
  wait("!!$('financialFundingForm')")
  cmd('Network.setBlockedURLs',{'urls':['*://*/api/financial-risk/funding?*']})
  ev('loadFinancialFunding()')
  assert ev("!!document.querySelector('[data-financial-funding-retry]')")
  cmd('Network.setBlockedURLs',{'urls':[]})
  ev("document.querySelector('[data-financial-funding-retry]').click();")
  wait("!!$('financialFundingForm')")
  recovery['fundingRetry']=True
  (art/'recovery.json').write_text(json.dumps(recovery,ensure_ascii=False,indent=2))
  (art/'geometry.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
  print(json.dumps({'views':len(report),'errors':ev('uxErrors'),'report':str(art/'geometry.json')}))
finally:
 p.terminate()
 try:p.wait(timeout=5)
 except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)
 shutil.rmtree(profile,ignore_errors=True)
