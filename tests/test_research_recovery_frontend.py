"""Research recovery presentation uses scoped facts, never hidden model assumptions.

Disposable Chromium renders the real UI with synthetic, authenticated-like REST
receipts. These checks do not establish live source/AI retrieval acceptance.
"""
import base64

import pytest

from test_account_cash_update_qa import browser_wait
from test_ai_enrichment_frontend import ready
from test_native_account_history_qa import chromium
from test_risk_progress_independent_qa import ready as research_ready


FACTS = r'''
qa.fact=(fact_type,value,extra={})=>({fact_type,value,model_eligibility:'descriptive_only',
 verification_status:'verified',fact_status:'verified_fact',as_of:'2025-12-31',published_at:'2026-03-30',
 source_url:'https://www.sec.gov/Archives/synthetic-report.htm',source_scope:'full_document',
 evidence_quote:'Synthetic reported wording for the identified issuer.',...extra});
qa.risk={security_key:'GLOBAL|YAHOO|USD',revision:1,local_parameters:{instrument_kind:'equity',country_code:'CA',
 country_currency:'CAD',as_of:'2026-09-01',notes:'Local override'},researched_parameters:{},source_evidence:[],
 company_facts:[
  qa.fact('functional_currency',{scope:'specified_entities',scope_text:'the company and certain subsidiaries',qualifier:'unspecified',
   currencies:[{code:'USD',fraction:null,relationship:'functional'}],denominator:null,coverage:'unquantified'}),
  qa.fact('revenue_currency',{scope:'issuer_consolidated',scope_text:'our reported revenues',qualifier:'approximately',
   currencies:[{code:'EUR',fraction:.58,relationship:'denominated_in'},{code:'USD',fraction:.37,relationship:'denominated_in'}],
   denominator:'reported_revenue',coverage:'partial'}),
  qa.fact('expense_currency',{scope:'specified_entities',scope_text:'vessel costs',qualifier:'substantial',
   currencies:[],excluded_currency_codes:['USD'],denominator:'reported_expenses',coverage:'unquantified'},
   {as_of:null,report_period_end:'2025-12-31',source_scope:'narrative_without_tables',fact_status:'conflicting'}),
  qa.fact('operating_geography',{scope:'issuer_consolidated',scope_text:'our business',qualifier:'unspecified',extent:'worldwide',
   country_codes:[],regions:['worldwide'],allocation:null},{source_url:'javascript:alert(1)',evidence_quote:'<img src=x onerror=alert(1)>'}),
  qa.fact('reporting_currency',{scope:'issuer',currencies:[{code:'USD',fraction:null,relationship:'presentation'}]},
   {verification_status:'unverified'})
 ]};
qa.originalRisk=JSON.stringify(qa.risk);qa.riskWrites=0;qa.previousApi=api;
api=async(path,options={})=>{
 if(path.startsWith('/api/securities/risk-inputs?'))return structuredClone(qa.risk);
 if(path==='/api/securities/risk-inputs'&&options.method){qa.riskWrites++;return structuredClone(qa.risk);}
 return qa.previousApi(path,options);
};
'''


@pytest.mark.parametrize('language,width', [('en',1440),('he',1440),('en',390),('he',390)])
def test_company_facts_preserve_scope_dates_partial_denominators_and_local_overrides(tmp_path,chromium,language,width):
    command,evaluate=ready(tmp_path,chromium,language,width)
    evaluate(FACTS)
    evaluate("openStressRiskInputs('GLOBAL|YAHOO|USD')")
    browser_wait(evaluate,"!$('stressRiskInputsModal').hidden&&!$('reloadStressRiskInputs').disabled")
    assert evaluate("!$('stressRiskResearchedInputs').hidden")
    assert evaluate("$('stressRiskResearchedInputs').querySelectorAll('.stress-risk-company-facts>ul>li').length")==4
    assert evaluate("$('stressRiskCountryCode').value==='CA'&&$('stressRiskCountryCurrency').value==='CAD'")
    assert evaluate("$('stressRiskSource').value===''&&$('stressRiskAsOf').value==='01/09/2026'")
    assert evaluate("qa.riskWrites===0&&JSON.stringify(qa.risk)===qa.originalRisk")
    panel=evaluate("$('stressRiskResearchedInputs').textContent")
    assert '31/12/2025' in panel and '30/03/2026' in panel and '2025-12-31' not in panel
    assert '58' in panel and '37' in panel and '100%' not in panel and '100.00%' not in panel
    assert ('Observation date not established' if language=='en' else 'תאריך התצפית לא נקבע') in panel
    assert ('Narrative only; report tables were not reviewed.' if language=='en' else 'טקסט בלבד; טבלאות הדוח לא נבדקו.') in panel
    assert ('Currencies other than' if language=='en' else 'מטבעות שאינם') in panel
    assert 'worldwide' not in panel
    assert ('Conflicting reported facts; no single current value was adopted.' if language=='en' else 'עובדות שדווחו סותרות זו את זו; לא נקבע ערך נוכחי יחיד.') in panel
    assert evaluate("$('stressRiskResearchedInputs').querySelectorAll('a').length")==3
    assert evaluate("$('stressRiskResearchedInputs').querySelector('img')===null")
    assert evaluate("$('stressRiskResearchedInputs').querySelectorAll('details:not([open])').length")==4
    if language=='he':
        assert not any(label in panel for label in ['Revenue currencies','Functional currency','Operating geography','Observation date','Narrative only','Source wording','Worldwide'])
    geometry=evaluate("(()=>{const r=$('stressRiskInputsModal').querySelector('.modal-card').getBoundingClientRect();return {left:r.left,right:r.right,overflow:document.documentElement.scrollWidth-innerWidth}})()")
    assert geometry['left']>=0 and geometry['right']<=width and geometry['overflow']<=1,geometry
    (tmp_path/f'researched-company-facts-{language}-{width}.png').write_bytes(base64.b64decode(command('Page.captureScreenshot',{'format':'png'})['data']))
    evaluate("$('reloadStressRiskInputs').click()")
    browser_wait(evaluate,"!$('reloadStressRiskInputs').disabled")
    assert evaluate("qa.riskWrites===0&&JSON.stringify(qa.risk)===qa.originalRisk")
    assert evaluate('qa.errors')==[]


@pytest.mark.parametrize('language,width', [('en',1440),('he',390)])
def test_research_states_explain_failed_unchecked_partial_and_unsupported_fields(tmp_path,chromium,language,width):
    _,evaluate=research_ready(tmp_path,chromium,language,width)
    evaluate(r'''
qa.job.status='failed';qa.job.code='source_size_limit';qa.job.progress.stage='failed';
qa.job.risk_inputs.outcomes[0]={...qa.rows[0],status:'partial',code:'source_size_limit',available_fields:['company_facts'],
 missing_fields:['fx','country','country_currency','credit_rating'],field_states:{
  fx:{state:'partial'},country:{state:'model_unsupported'},country_currency:{state:'source_unavailable'},credit_rating:{state:'not_checked'}}};
$('checkRiskRetrieval').click();
''')
    browser_wait(evaluate,"!$('checkRiskRetrieval').disabled")
    panel=evaluate("$('riskRetrievalResults').textContent")
    assert evaluate("$('riskRetrievalResults').querySelectorAll('.risk-retrieval-field-states>li').length")==4
    for en,he in [('Partial evidence','אסמכתאות חלקיות'),('Source check failed','בדיקת המקור נכשלה'),('Not checked','לא נבדק'),('Current model cannot use the reported facts','המודל הנוכחי אינו יכול להשתמש בעובדות שדווחו')]:
        assert (en if language=='en' else he) in panel
    assert evaluate("!$('retryRiskRetrieval').hidden&&!$('retryRiskRetrieval').disabled")
    assert evaluate("qa.writes.length===0")
    assert 'source_size_limit' not in panel and 'company_facts' not in panel
    if language=='he':
        assert not any(label in panel for label in ['Partial evidence','Source check failed','Not checked','Reported company facts','Current model cannot'])
    assert evaluate('qa.errors')==[]
