"""Saved descriptive facts must be visible in the company-exposure journey.

Uses the repository frontend and synthetic API-shaped facts, not a production
portfolio or live retrieval. Numerical exposure allocations remain unknown.
"""
import base64
from pathlib import Path

import pytest

from test_account_cash_update_qa import browser_wait
from test_ai_enrichment_frontend import ready
from test_native_account_history_qa import chromium
from test_risk_scale_v4_browser_qa import press


FACTS = r'''
qa.fact=(type,value,extra={})=>({record_id:'synthetic-'+type,fact_type:type,value,
 model_eligibility:'descriptive_only',verification_status:'verified',fact_status:'verified_fact',
 as_of:null,report_period_end:'2025-12-31',published_at:'2026-03-30',
 source_url:'https://www.sec.gov/Archives/synthetic-annual.htm',
 evidence_quote:'Synthetic reported wording <img src=x onerror=alert(1)>',...extra});
qa.item={holding:{symbol:'QASHIP',name:'Synthetic Shipping',stock_market:'YAHOO',currency:'USD',asset_class:'EQUITY'},
 provider_industry:'Marine Shipping',stress_risk:{country:{},source_evidence:[],
 company_facts:[
  qa.fact('functional_currency',{scope:'issuer_consolidated',currencies:[{code:'USD',fraction:null,relationship:'functional'}]}),
  qa.fact('revenue_currency',{scope:'issuer_consolidated',qualifier:'all',denominator:'reported_revenue',currencies:[{code:'USD',fraction:1,relationship:'denominated_in'}]}),
  qa.fact('expense_currency',{scope:'issuer_consolidated',qualifier:'substantial',denominator:'reported_expenses',excluded_currency_codes:['USD'],currencies:[{code:'EUR',fraction:null,relationship:'incurred_in',qualifier:'primarily'}]}, {source_scope:'narrative_without_tables'}),
  qa.fact('operating_geography',{scope:'issuer_consolidated',extent:'worldwide',regions:['Worldwide']}),
 ]}};
qa.other={holding:{symbol:'OTHER',stock_market:'YAHOO',currency:'USD',asset_class:'EQUITY'},stress_risk:{}};
qa.fund={holding:{symbol:'FUND',stock_market:'YAHOO',currency:'USD',asset_class:'ETF'},stress_risk:qa.item.stress_risk};
state.allPortfolioItems=[qa.item,qa.other,qa.fund];
qa.calls=[];api=async(path,options={})=>{qa.calls.push({path,...options});return {};};
qa.original=JSON.stringify(state.allPortfolioItems);
openSecurityExposure('QASHIP','YAHOO',$('enrichMissingData'));
'''


@pytest.mark.parametrize('language,width', [('en',1440),('he',1440),('en',390),('he',390)])
def test_company_modal_shows_saved_facts_without_promoting_revenue_to_risk_weights(tmp_path, chromium, language, width):
    command,evaluate=ready(tmp_path,chromium,language,width)
    evaluate(FACTS)
    browser_wait(evaluate,"!$('securityExposureModal').hidden")
    browser_wait(evaluate,"document.activeElement.id",'securityExposureTitle')
    assert evaluate("!$('securityExposureReportedFacts').hidden")
    text=evaluate("$('securityExposureReportedFacts').textContent")
    for english in ('Reported company facts','Functional currency','Revenue currencies','Expense currencies','Operating geography',
                    'Share of reported revenue','Observation date not established','Narrative only; report tables were not reviewed.'):
        label=evaluate('optionLabel('+repr(english)+')')
        assert label in text,(english,text)
        if language=='he':
            assert english not in text
    assert '31/12/2025' in text and '30/03/2026' in text and '100%' in text
    expense=evaluate("[...$('securityExposureReportedFacts').querySelectorAll('li')].find(li=>li.querySelector('strong').textContent===optionLabel('Expense currencies')).textContent")
    assert evaluate("optionLabel('Substantial')") in expense
    assert evaluate("optionLabel('Primarily')")+':' in expense
    assert '%' not in expense
    assert evaluate("$('securityExposureReportedFacts').querySelectorAll('img').length") == 0
    assert evaluate("$('securityExposureReportedFacts').querySelectorAll('a').length") == 4
    assert evaluate("[...$('securityExposureReportedFacts').querySelectorAll('a')].every(a=>a.href==='https://www.sec.gov/Archives/synthetic-annual.htm'&&a.rel.includes('noopener'))")
    allocations=evaluate("$('securityExposureEvidenceFacts').textContent")
    assert evaluate("optionLabel('Complete operating-country allocation is not established.')") in allocations
    assert evaluate("optionLabel('Complete economic currency allocation is not established.')") in allocations
    assert '100' not in allocations
    assert evaluate("$('securityExposureGeography').value===''&&$('securityExposureFxBasis').value==='unknown'&&$('securityExposureCurrencies').children.length===0")
    assert evaluate("qa.calls.length===0&&JSON.stringify(state.allPortfolioItems)===qa.original")
    assert evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    initial=evaluate("(()=>{const facts=$('securityExposureReportedFacts'),r=facts.querySelector('li strong').getBoundingClientRect(),card=$('securityExposureModal').querySelector('.modal-card');return {scroll:card.scrollTop,firstFactTop:r.top,firstFactBottom:r.bottom,cardBottom:card.getBoundingClientRect().bottom,reportedBeforeAllocations:!!(facts.compareDocumentPosition($('securityExposureEvidenceFacts'))&Node.DOCUMENT_POSITION_FOLLOWING)};})()")
    assert initial['scroll']==0 and initial['reportedBeforeAllocations'],initial
    assert initial['firstFactTop']>=0 and initial['firstFactBottom']<min(1000,initial['cardBottom']),initial
    (tmp_path/f'company-reported-facts-initial-{language}-{width}.png').write_bytes(base64.b64decode(command('Page.captureScreenshot',{'format':'png'})['data']))
    # Source wording is accessible with real keyboard activation and preserves
    # the source quotation without executing its markup.
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    evaluate("$('securityExposureReportedFacts').querySelector('details summary').focus();")
    press(command,'Enter','Enter',13,text="\r")
    assert evaluate("$('securityExposureReportedFacts').querySelector('details').open")
    rect=evaluate("(()=>{const e=$('securityExposureModal').querySelector('.modal-card');return {left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right,overflow:e.scrollWidth-e.clientWidth}})()")
    assert rect['left']>=0 and rect['right']<=width and rect['overflow']<=1,rect
    (tmp_path/f'company-reported-facts-{language}-{width}.png').write_bytes(base64.b64decode(command('Page.captureScreenshot',{'format':'png'})['data']))
    # Switching issuer must remove the previous issuer's facts, and a fund
    # must not inherit the manager/direct-equity facts section.
    evaluate("closeModal($('securityExposureModal'));openSecurityExposure('OTHER','YAHOO');")
    assert evaluate("$('securityExposureReportedFacts').hidden&&$('securityExposureReportedFacts').innerHTML===''")
    evaluate("closeModal($('securityExposureModal'));openSecurityExposure('FUND','YAHOO');")
    assert evaluate("$('securityExposureEvidence').hidden&&$('securityExposureReportedFacts').hidden&&$('securityExposureReportedFacts').innerHTML===''")
    assert evaluate('qa.errors') == []


def test_reported_facts_keep_conflicts_dates_limits_and_local_drafts_on_language_change(tmp_path, chromium):
    _,evaluate=ready(tmp_path,chromium,'en',390)
    evaluate(FACTS)
    evaluate(r'''
qa.item.stress_risk.company_facts[0].fact_status='conflicting';
qa.item.stress_risk.company_facts.push(qa.fact('reporting_currency',{scope:'issuer_consolidated',currencies:[{code:'GBP',fraction:null}]},
 {verification_status:'unverified',evidence_quote:'UNVERIFIED SHOULD NOT DISPLAY'}));
qa.item.stress_risk.company_facts.push(qa.fact('reporting_currency',{scope:'issuer_consolidated',currencies:[{code:'JPY',fraction:null}]},
 {model_eligibility:'model_input',evidence_quote:'WRONG ELIGIBILITY SHOULD NOT DISPLAY'}));
qa.item.stress_risk.company_facts[3].source_url='javascript:alert(1)';
$('securityExposureOverride').open=true;$('securityExposureGeography').value='Draft geography';
$('securityExposureSource').value='Draft note';renderSecurityExposurePresentation(qa.item);
''')
    text=evaluate("$('securityExposureReportedFacts').textContent")
    assert 'Conflicting reported facts; no single current value was adopted.' in text
    assert 'UNVERIFIED SHOULD NOT DISPLAY' not in text and 'WRONG ELIGIBILITY SHOULD NOT DISPLAY' not in text
    assert evaluate("$('securityExposureReportedFacts').querySelectorAll('a').length") == 3
    evaluate("state.language='he';applyLanguage();")
    text=evaluate("$('securityExposureReportedFacts').textContent")
    assert 'עובדות שדווחו סותרות זו את זו' in text
    assert 'Conflicting reported facts' not in text
    assert evaluate("$('securityExposureGeography').value==='Draft geography'&&$('securityExposureSource').value==='Draft note'&&$('securityExposureOverride').open")
    assert evaluate("qa.calls.every(call=>call.path==='/api/banner/catalog'&&!call.method)")
    evaluate("qa.calls=[];state.auth.user.role='Viewer';closeModal($('securityExposureModal'));openSecurityExposure('QASHIP','YAHOO');$('securityExposureOverride').open=true;")
    assert evaluate("!$('securityExposureReportedFacts').hidden&&$('securityExposureFields').disabled&&$('saveSecurityExposure').disabled")
    assert evaluate('qa.calls') == []


@pytest.mark.parametrize('language', ['en','he'])
def test_partial_reported_revenue_shares_remain_partial_without_filling_model_fx(tmp_path, chromium, language):
    _,evaluate=ready(tmp_path,chromium,language,390)
    evaluate(FACTS)
    evaluate(r'''
qa.item.stress_risk.company_facts= [qa.fact('revenue_currency',{
 scope:'issuer_consolidated',qualifier:'approximately',coverage:'partial',denominator:'reported_revenue',
 currencies:[{code:'EUR',fraction:.58,relationship:'denominated_in'},{code:'USD',fraction:.37,relationship:'denominated_in'}]})];
qa.before=JSON.stringify(qa.item);renderSecurityExposurePresentation(qa.item);
''')
    text=evaluate("$('securityExposureReportedFacts').textContent")
    assert '58%' in text and '37%' in text and '100%' not in text
    label=evaluate("optionLabel('Partial reported breakdown; remaining allocations are not established.')")
    assert label in text
    if language=='he':
        assert 'Partial reported breakdown' not in text
    assert evaluate("optionLabel('Share of reported revenue')") in text
    assert evaluate("optionLabel('Complete economic currency allocation is not established.')") in evaluate("$('securityExposureEvidenceFacts').textContent")
    assert evaluate("JSON.stringify(qa.item)===qa.before&&qa.calls.length===0")


def test_exposure_help_explains_reported_facts_and_remaining_model_gaps_in_both_languages():
    root=Path(__file__).resolve().parents[1]
    html=(root/'web/index.html').read_text()
    translations=(root/'web/i18n.js').read_text()
    assert 'Reported company facts show saved functional and reporting currencies' in html
    assert 'Revenue shares and worldwide operations do not fill missing risk allocations.' in html
    assert 'Opening Exposure reads the loaded portfolio and does not start research or change local overrides.' in html
    assert 'עובדות חברה שדווחו מציגות מטבע פעילות והצגה' in translations
    assert 'פתיחת החשיפה קוראת את התיק שנטען ואינה מתחילה מחקר' in translations
    assert html.count('Reported exposure context displays original source passages') == 2
    assert translations.count('הקשר חשיפה שדווח מציג קטעים מקוריים מהמקור') == 2


CONTEXT = r'''
qa.context={record_id:'synthetic-source-excerpt',issuer_id:'synthetic-issuer',
 fact_type:'reported_exposure_context',value:{topic:'investment_geography',scope:'source_excerpt'},
 model_eligibility:'descriptive_only',verification_status:'provenance_verified',verification_scope:'quotation_only',
 fact_status:'source_excerpt',basis:'literal_reported_exposure_context',units:'source_text',
 as_of:null,report_period_end:'2025-12-31',published_at:'2026-03-30',retrieved_at:'2026-11-22T12:15:00+00:00',
 source_url:'https://www.sec.gov/Archives/synthetic-annual.htm',source_kind:'regulatory',source_scope:'full_document',
 document_id:'synthetic-document',document_sha256:'a'.repeat(64),
 evidence_quote:'Synthetic source passage: as of December 31, 2025, our investments were primarily located in Ohio and New York.\nThis describes a specified loan portfolio, not every company asset.\nRegion | Number of loans | Share\nOhio | 50 | 50%\nNew York | 50 | 50%\nPercentages are based on number of loans, not their balances. A future strategy may include other locations.'};
qa.item.stress_risk.company_facts=[qa.context];
qa.before=JSON.stringify(qa.item);renderSecurityExposurePresentation(qa.item);
'''


@pytest.mark.parametrize('language,width', [('en',1440),('he',1440),('en',390),('he',390)])
def test_reported_context_preserves_literal_scope_and_dates_without_allocation_credit(tmp_path, chromium, language, width):
    command,evaluate=ready(tmp_path,chromium,language,width)
    evaluate(FACTS+CONTEXT)
    browser_wait(evaluate,"document.activeElement.id",'securityExposureTitle')
    assert evaluate("$('securityExposureReportedFacts').querySelector('.stress-risk-source-passage').textContent===qa.context.evidence_quote")
    text=evaluate("$('securityExposureReportedFacts').textContent")
    for english in ('Reported exposure context','Investment geography','Observation date not established',
                    'Source wording matched to the retrieved report. Only quotation provenance is verified; these passages do not establish complete economic allocations or change the risk calculation or data completeness.'):
        assert evaluate('optionLabel('+repr(english)+')') in text
        if language=='he':
            assert english not in text
    assert 'Reported company facts' not in text
    for formatted in ('31/12/2025','30/03/2026','22/11/2026'):
        assert formatted in text
    allocation=evaluate("$('securityExposureEvidenceFacts').textContent")
    assert '50%' not in allocation and 'Ohio' not in allocation
    for label in ('Complete operating-country allocation is not established.','Complete economic currency allocation is not established.'):
        assert evaluate('optionLabel('+repr(label)+')') in allocation
    assert evaluate("stressRiskGapText('country_exposure')===optionLabel(\"A complete allocation of the investments' country exposures is missing.\")")
    assert evaluate("stressRiskGapText('fx')===optionLabel('A required conversion rate or complete economic currency allocation is missing.')")
    assert evaluate("JSON.stringify(qa.item)===qa.before&&qa.calls.length===0&&$('securityExposureGeography').value===''&&$('securityExposureCurrencies').children.length===0")
    initial=evaluate("(()=>{const card=$('securityExposureModal').querySelector('.modal-card'),q=$('securityExposureReportedFacts').querySelector('blockquote'),r=q.getBoundingClientRect();return {scroll:card.scrollTop,quoteTop:r.top,cardBottom:card.getBoundingClientRect().bottom,overflow:card.scrollWidth-card.clientWidth,left:r.left,right:r.right}})()")
    assert initial['scroll']==0 and initial['quoteTop']<min(1000,initial['cardBottom']),initial
    assert initial['overflow']<=1 and initial['left']>=0 and initial['right']<=width,initial
    assert evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    (tmp_path/f'company-context-initial-{language}-{width}.png').write_bytes(base64.b64decode(command('Page.captureScreenshot',{'format':'png'})['data']))
    evaluate("qa.context.source_scope='selected_table_context';qa.before=JSON.stringify(qa.item);renderSecurityExposurePresentation(qa.item);")
    assert evaluate("$('securityExposureReportedFacts').textContent.includes(optionLabel('Selected report table; this source excerpt does not cover the full filing.'))")
    assert evaluate("$('securityExposureReportedFacts').querySelector('blockquote').previousElementSibling.textContent===optionLabel('Selected report table; this source excerpt does not cover the full filing.')")
    assert evaluate("$('securityExposureReportedFacts').querySelector('blockquote').textContent===qa.context.evidence_quote")
    assert evaluate("JSON.stringify(qa.item)===qa.before&&qa.calls.length===0")
    assert evaluate("$('securityExposureEvidenceFacts').textContent.includes(optionLabel('Complete economic currency allocation is not established.'))")
    (tmp_path/f'company-context-selected-table-{language}-{width}.png').write_bytes(base64.b64decode(command('Page.captureScreenshot',{'format':'png'})['data']))
    command('Emulation.setFocusEmulationEnabled',{'enabled':True})
    evaluate("$('securityExposureReportedFacts').querySelector('a').focus();")
    assert evaluate("document.activeElement.matches('.stress-risk-exposure-context a')")
    assert evaluate("document.activeElement.rel.includes('noopener')&&document.activeElement.rel.includes('noreferrer')")
    press(command,'Escape','Escape',27)
    browser_wait(evaluate,"$('securityExposureModal').hidden")
    assert evaluate('qa.errors') == []


def test_context_rejects_proposals_and_unapproved_schema_while_escaping_original_passages(tmp_path, chromium):
    _,evaluate=ready(tmp_path,chromium,'he',390)
    evaluate(FACTS+CONTEXT)
    evaluate(r'''
qa.context.evidence_quote='Literal source <img src=x onerror=alert(1)> & scope must remain source wording.';
qa.context.source_url='https://user:password@example.com/source';
qa.context.source_scope='narrative_without_tables';
const invalid=[
 {verification_status:'verified'}, {verification_scope:'normalized_fact'}, {model_eligibility:'model_input'},
 {fact_status:'verified_fact'}, {basis:'model_proposal'}, {units:'percent'},
 {value:{topic:'unsupported_topic',scope:'source_excerpt'}},
 {value:{topic:'business_geography',scope:'issuer_consolidated'}}, {evidence_quote:''},
 {fact_type:'unvalidated_exposure_context'}
];
qa.item.stress_risk.company_facts=[qa.context,...invalid.map((bad,i)=>({...qa.context,record_id:'invalid-'+i,...bad}))];
qa.before=JSON.stringify(qa.item);renderSecurityExposurePresentation(qa.item);
''')
    assert evaluate("$('securityExposureReportedFacts').querySelectorAll('li').length") == 1
    assert evaluate("$('securityExposureReportedFacts').querySelector('blockquote').textContent===qa.context.evidence_quote")
    assert evaluate("$('securityExposureReportedFacts').querySelectorAll('img,a').length") == 0
    assert evaluate("$('securityExposureReportedFacts').textContent.includes(optionLabel('Narrative only; report tables were not reviewed.'))")
    assert evaluate("JSON.stringify(qa.item)===qa.before&&qa.calls.length===0")
    evaluate("qa.item.stress_risk.company_facts=qa.item.stress_risk.company_facts.slice(1);renderSecurityExposurePresentation(qa.item);")
    assert evaluate("$('securityExposureReportedFacts').hidden&&$('securityExposureReportedFacts').innerHTML===''")
