"""Company-exposure journeys with the real frontend and synthetic REST evidence.

No live portfolio, provider request, research job or runtime configuration is used.
"""
import base64

import pytest

from test_account_cash_update_qa import browser_wait
from test_ai_enrichment_frontend import ready
from test_native_account_history_qa import chromium


FIXTURES = r'''
qa.evidence=(field,value,day='2026-09-30',extra={})=>({field,value,as_of:day,
 source_url:'https://www.sec.gov/Archives/synthetic-'+field+'.htm',source_kind:'regulatory',
 verification_status:'verified',units:['country_exposures','currency_exposures'].includes(field)?'fraction':'identity_or_classification',
 basis:field==='country_code'?'reported_operating_country':'reported_allocation',...extra});
qa.stock=(symbol,asset='EQUITY')=>({holding:{symbol,stock_market:'YAHOO',currency:'USD',asset_class:asset,name:'Synthetic '+symbol},
 provider_industry:'Oil & Gas E&P',industry:'Oil & Gas E&P',industry_source:'provider',
 stress_risk:{country:{country_code:'US',basis:'economic_exposure',source_kind:'regulatory'},
 source_evidence:[qa.evidence('country_code','US')]}});
qa.first=qa.stock('NORTH');qa.second=qa.stock('GLOBAL','STOCK');
qa.second.provider_industry='Software';
Object.assign(qa.second.stress_risk,{country_exposures:{US:.4,GB:.6},currency_exposures:{USD:.3,EUR:.7},
 source_evidence:[qa.evidence('country_exposures',{US:.4,GB:.6},'2026-09-01'),qa.evidence('currency_exposures',{USD:.3,EUR:.7},'2026-08-30')]});
state.allPortfolioItems=[qa.first,qa.second];
qa.puts=[];qa.deletes=[];qa.originalApi=api;
api=async(path,options={})=>{
 if(path==='/api/local/security-exposure-profiles'&&options.method==='PUT'){qa.puts.push(JSON.parse(options.body));return {};}
 if(path.startsWith('/api/local/security-exposure-profiles/')&&options.method==='DELETE'){qa.deletes.push(path);return {};}
 return qa.originalApi(path,options);
};
loadPortfolio=async()=>{};
'''


@pytest.mark.parametrize('language,width', [('en',1440),('he',1440),('en',390),('he',390)])
def test_company_evidence_is_visible_before_local_override_without_inventing_fx(tmp_path, chromium, language, width):
    command,evaluate=ready(tmp_path,chromium,language,width)
    evaluate(FIXTURES)
    evaluate("qa.original=JSON.stringify(state.allPortfolioItems);openSecurityExposure('NORTH','YAHOO');")
    browser_wait(evaluate,"!$('securityExposureModal').hidden")
    assert evaluate("$('securityExposureTitle').textContent") == ('Company exposure' if language=='en' else 'חשיפת החברה')
    assert evaluate("!$('securityExposureEvidence').hidden&&!$('securityExposureOverride').open")
    assert evaluate("$('securityExposureFocusField').hidden&&$('securityExposureFxLimitField').hidden&&$('securityExposurePolicyNote').hidden")
    facts=evaluate("$('securityExposureEvidenceFacts').textContent")
    assert ('United States' if language=='en' else 'ארצות הברית') in facts
    assert '30/09/2026' in facts and 'sec.gov' in facts
    assert ('No verified currency allocation.' if language=='en' else 'אין חלוקת מטבעות מאומתת.') in facts
    assert '100.0%' not in facts and '100%' not in facts
    assert evaluate("$('securityExposureEvidenceFacts').querySelector('a').getAttribute('href')") == 'https://www.sec.gov/Archives/synthetic-country_code.htm'
    assert evaluate("$('securityExposureGeography').value===''&&$('securityExposureFxBasis').value==='unknown'&&$('securityExposureCurrencies').children.length===0")
    assert evaluate("qa.puts.length===0&&JSON.stringify(state.allPortfolioItems)===qa.original")
    geometry=evaluate("(()=>{const r=$('securityExposureModal').querySelector('.modal-card').getBoundingClientRect();return {left:r.left,right:r.right,overflow:document.documentElement.scrollWidth-innerWidth}})()")
    assert geometry['left']>=0 and geometry['right']<=width and geometry['overflow']<=1,geometry
    (tmp_path/f'company-evidence-{language}-{width}.png').write_bytes(base64.b64decode(command('Page.captureScreenshot',{'format':'png'})['data']))
    evaluate("closeModal($('securityExposureModal'));openSecurityExposure('GLOBAL','YAHOO');")
    facts=evaluate("$('securityExposureEvidenceFacts').textContent")
    assert ('United Kingdom' if language=='en' else 'בריטניה') in facts
    assert '40' in facts and '60' in facts and '30' in facts and '70' in facts
    assert '01/09/2026' in facts and '30/08/2026' in facts
    assert evaluate("$('securityExposureEvidenceFacts').querySelectorAll('a').length") == 2
    assert evaluate("qa.puts.length===0&&JSON.stringify(state.allPortfolioItems)===qa.original")
    if language=='he':
        assert not any(word in facts for word in ['Unknown','Company','Provider classification','Information date','No verified'])
    assert evaluate('qa.errors') == []


@pytest.mark.parametrize('language,width', [('en',1440),('he',390)])
def test_local_unknown_partial_and_legacy_values_are_preserved_and_never_receive_ai_fields(tmp_path, chromium, language, width):
    _,evaluate=ready(tmp_path,chromium,language,width)
    evaluate(FIXTURES)
    evaluate(r'''
qa.first.exposure_profile={asset_focus:'sector_equity',geography:'Israel',sector_exposure:'Technology',
 fx_basis:'unknown',fx_reference_currency:'EUR',currency_exposures:[],fx_policy_limit_percent:120,
 as_of:'2026-09-15',source_note:'Synthetic local entry'};
qa.saved=JSON.stringify(qa.first.exposure_profile);
openSecurityExposure('NORTH','YAHOO');
''')
    evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
    assert evaluate("document.activeElement===$('securityExposureTitle')&&$('securityExposureModal').querySelector('.modal-card').scrollTop===0")
    assert evaluate("$('securityExposureOverride').open&&!$('securityExposureLegacyNote').hidden")
    assert evaluate("$('securityExposureGeography').value==='Israel'&&$('securityExposureSector').value==='Technology'&&$('securityExposureFxBasis').value==='unknown'")
    assert '100' in evaluate("$('securityExposureUnknown').textContent")
    assert ('United States' if language=='en' else 'ארצות הברית') in evaluate("$('securityExposureEvidenceFacts').textContent")
    assert evaluate("JSON.stringify(qa.first.exposure_profile)===qa.saved")
    evaluate('saveSecurityExposure()')
    payload=evaluate('qa.puts[0].profile')
    assert payload == {'asset_focus':'','geography':'Israel','sector_exposure':'Technology',
        'fx_basis':'unknown','fx_reference_currency':'EUR','currency_exposures':[],
        'fx_policy_limit_percent':None,'as_of':'2026-09-15','source_note':'Synthetic local entry'}
    evaluate(r'''
qa.second.exposure_profile={asset_focus:'',geography:'',sector_exposure:'',fx_basis:'estimated',fx_reference_currency:'',
 currency_exposures:[{currency:'EUR',percent:45}],as_of:'2026-09-19',source_note:'Partial manual allocation'};
openSecurityExposure('GLOBAL','YAHOO');
''')
    assert '55' in evaluate("$('securityExposureUnknown').textContent")
    evaluate('saveSecurityExposure()')
    payload=evaluate('qa.puts[1].profile')
    assert payload['geography']=='' and payload['sector_exposure']==''
    assert payload['currency_exposures']==[{'currency':'EUR','percent':45}]
    assert payload['fx_basis']=='estimated' and payload['as_of']=='2026-09-19'
    assert payload['source_note']=='Partial manual allocation'
    assert evaluate('qa.errors') == []


def test_stale_raw_sources_domicile_manual_country_and_mismatched_values_do_not_become_evidence(tmp_path, chromium):
    _,evaluate=ready(tmp_path,chromium)
    evaluate(FIXTURES)
    evaluate(r'''
qa.first.stress_risk={country:{country_code:'US',basis:'issuer_domicile_proxy',source_kind:'regulatory'},
 source_evidence:[qa.evidence('country_code','US','2020-01-01'),qa.evidence('currency_exposures',{USD:1},'2020-01-01')]};
openSecurityExposure('NORTH','YAHOO');
''')
    assert evaluate("$('securityExposureEvidenceFacts').textContent.includes('No verified operating-country evidence.')")
    assert evaluate("$('securityExposureEvidenceFacts').textContent.includes('No verified currency allocation.')")
    evaluate(r'''
qa.first.stress_risk.country={country_code:'US',basis:'economic_exposure',source_kind:'risk_input_assumption'};
qa.first.stress_risk.currency_exposures={USD:1};
qa.first.stress_risk.source_evidence=[qa.evidence('country_code','US'),qa.evidence('currency_exposures',{EUR:1})];
renderSecurityExposurePresentation(qa.first);
''')
    assert evaluate("$('securityExposureEvidenceFacts').querySelectorAll('a').length") == 0
    evaluate(r'''
qa.first.stress_risk.source_evidence=[qa.evidence('currency_exposures',{USD:1},'2026-09-30',{verification_status:'user_entered'})];
renderSecurityExposurePresentation(qa.first);
''')
    assert evaluate("$('securityExposureEvidenceFacts').querySelectorAll('a').length") == 0
    evaluate(r'''
qa.first.stress_risk.source_evidence=[qa.evidence('currency_exposures',{USD:1},'2026-09-30',{units:'percent'})];
renderSecurityExposurePresentation(qa.first);
''')
    assert evaluate("$('securityExposureEvidenceFacts').querySelectorAll('a').length") == 0
    evaluate(r'''
qa.first.stress_risk.country={country_code:'US',basis:'economic_exposure',source_kind:'regulatory'};
qa.first.stress_risk.source_evidence=[qa.evidence('country_code','US','2026-09-30',{basis:'issuer_domicile_proxy'})];
renderSecurityExposurePresentation(qa.first);
''')
    assert evaluate("$('securityExposureEvidenceFacts').querySelectorAll('a').length") == 0
    for day in ['2020-09-30','2099-09-30','2026-02-30']:
        evaluate(f"qa.first.stress_risk.source_evidence=[qa.evidence('currency_exposures',{{USD:1}},'{day}')];renderSecurityExposurePresentation(qa.first);")
        assert evaluate("$('securityExposureEvidenceFacts').querySelectorAll('a').length") == 0
    evaluate(r'''
qa.first.stress_risk={country:{country_code:'CA',basis:'economic_exposure',source_kind:'risk_input_assumption'},
 researched_parameters:{country_code:'US',country_basis:'economic_exposure'},
 source_evidence:[qa.evidence('country_code','US')]};
qa.original=JSON.stringify(qa.first.stress_risk);renderSecurityExposurePresentation(qa.first);
''')
    assert 'United States' in evaluate("$('securityExposureEvidenceFacts').children[0].textContent")
    assert evaluate("$('securityExposureEvidenceFacts').children[0].querySelectorAll('a').length") == 1
    assert evaluate("JSON.stringify(qa.first.stress_risk)===qa.original&&qa.first.stress_risk.country.country_code==='CA'")
    evaluate("qa.first.stress_risk.researched_parameters={};renderSecurityExposurePresentation(qa.first);")
    assert evaluate("$('securityExposureEvidenceFacts').children[0].querySelectorAll('a').length") == 0
    assert evaluate('qa.errors') == []


@pytest.mark.parametrize('language,width', [('en',1440),('he',390)])
def test_fund_controls_named_currency_and_viewer_inspection_still_work(tmp_path, chromium, language, width):
    _,evaluate=ready(tmp_path,chromium,language,width)
    evaluate(FIXTURES)
    evaluate(r'''
qa.fund={holding:{symbol:'FUND',stock_market:'YAHOO',currency:'ILS',asset_class:'ETF'},exposure_profile:{asset_focus:'money_market',
 fx_basis:'estimated',fx_reference_currency:'USD',currency_exposures:[],fx_policy_limit_percent:120}};
state.allPortfolioItems.push(qa.fund);openSecurityExposure('FUND','YAHOO');
''')
    assert evaluate("!$('securityExposureFocusField').hidden&&!$('securityExposureFxLimitField').hidden&&$('securityExposureEvidence').hidden&&$('securityExposureOverride').open")
    assert evaluate("$('securityExposureUnknown').textContent.endsWith(' 0%')")
    evaluate("$('securityExposureFxBasis').value='unknown';updateSecurityExposureCurrencyState();")
    assert '100' in evaluate("$('securityExposureUnknown').textContent")
    evaluate("closeModal($('securityExposureModal'));state.auth.user.role='Viewer';openSecurityExposure('NORTH','YAHOO');$('securityExposureOverride').open=true;")
    assert evaluate("$('securityExposureFields').disabled&&$('securityExposureGeography').matches(':disabled')&&$('saveSecurityExposure').disabled&&$('removeSecurityExposure').disabled")
    assert evaluate("$('securityExposureEvidenceFacts').querySelectorAll('a').length") == 1
    assert evaluate("qa.puts.length===0&&qa.deletes.length===0")
    for asset in ['EQUITY','STOCK','RSU']:
        assert evaluate(f"securityExposureDirectEquity({{holding:{{asset_class:'{asset}'}}}})") is True
    for subtype in ['BOND','FUND','ETF','MONEY_MARKET_FUND','BOND_FUND','OPTION','EMPLOYEE_STOCK_OPTION','DERIVATIVE']:
        assert evaluate(f"securityExposureDirectEquity({{holding:{{asset_class:'EQUITY',asset_sub_class:'{subtype}'}}}})") is False
    assert evaluate('qa.errors') == []


def test_direct_stock_keeps_equity_classification_despite_legacy_fund_settings(tmp_path, chromium):
    _,evaluate=ready(tmp_path,chromium)
    evaluate(FIXTURES)
    results=evaluate(r'''(()=>{
state.baseCurrency='USD';
const stocks=['EQUITY','STOCK','RSU'].map(asset=>({holding:{symbol:asset,asset_class:asset,currency:'USD',market_value:100,quantity:1},
 industry:'Energy',industry_source:'provider',exposure_profile:{asset_focus:'money_market',geography:'US',sector_exposure:'Energy',fx_basis:'estimated',currency_exposures:[{currency:'EUR',percent:45}]}}));
const fund={holding:{symbol:'CASHFUND',asset_class:'MUTUALFUND'},exposure_profile:{asset_focus:'money_market'}};
return {stocks:stocks.map(item=>({focus:securityExposureApplicableFocus(item),factor:assetRiskFactor(item),volatility:volatilityProxy(item),
 band:riskAllocationBand(item),industry:industryLabel(item),currency:economicCurrencyExposure(item),mix:assetMixGroups([item]).find(row=>row.label==='EQUITY')?.value})),
 fund:{factor:assetRiskFactor(fund),volatility:volatilityProxy(fund),band:riskAllocationBand(fund)}};
})()''')
    for stock in results['stocks']:
        assert stock=={'focus':'','factor':.65,'volatility':48,'band':'high','industry':'Energy','currency':{'allocations':[{'currency':'EUR','percent':45}],'unknownPercent':55},'mix':100}
    assert results['fund']=={'factor':.12,'volatility':12,'band':'no-risk'}
    assert evaluate("(()=>{const item={holding:{asset_class:'EQUITY',asset_sub_class:'DERIVATIVE'},exposure_profile:{asset_focus:'money_market'}};return {factor:assetRiskFactor(item),volatility:volatilityProxy(item),band:riskAllocationBand(item)};})()") == {'factor':1,'volatility':90,'band':'high'}


def test_failed_hebrew_save_and_remove_keep_draft_and_show_localized_recovery(tmp_path, chromium):
    _,evaluate=ready(tmp_path,chromium,'he',390)
    evaluate(FIXTURES)
    evaluate(r'''
qa.first.exposure_profile={geography:'Israel',sector_exposure:'Technology',fx_basis:'unknown',source_note:'Synthetic local profile'};
qa.previousApi=api;qa.failure='save';api=async(path,options={})=>{
 if(path.includes('/api/local/security-exposure-profiles')&&qa.failure)throw new Error('raw backend diagnostic is not a user message');
 return qa.previousApi(path,options);
};
openSecurityExposure('NORTH','YAHOO');$('securityExposureSource').value='Synthetic draft';$('saveSecurityExposure').click();
''')
    browser_wait(evaluate,"$('securityExposureStatus').textContent.includes('לא ניתן לשמור')")
    assert evaluate("!$('securityExposureModal').hidden&&!$('saveSecurityExposure').disabled&&$('securityExposureSource').value==='Synthetic draft'")
    assert 'Error' not in evaluate("$('securityExposureStatus').textContent")
    assert 'raw backend' not in evaluate("$('securityExposureStatus').textContent")
    evaluate("qa.failure='remove';$('removeSecurityExposure').click();")
    browser_wait(evaluate,"$('securityExposureStatus').textContent.includes('לא ניתן להסיר')")
    assert evaluate("!$('securityExposureModal').hidden&&!$('removeSecurityExposure').disabled&&$('securityExposureSource').value==='Synthetic draft'")
    evaluate("qa.failure='';$('saveSecurityExposure').click();")
    browser_wait(evaluate,"$('securityExposureModal').hidden&&qa.puts.length===1")
    assert evaluate("qa.puts[0].profile.source_note")=='Synthetic draft'
    assert evaluate('qa.errors') == []


@pytest.mark.parametrize('language,width',[('en',1440),('he',390)])
def test_sec_sic_fallback_is_literal_source_dated_and_never_replaces_provider_or_manual_industry(tmp_path, chromium, language, width):
    _,evaluate=ready(tmp_path,chromium,language,width)
    evaluate(FIXTURES)
    evaluate(r'''
qa.sic={field:'industry_classification',value:{scheme:'SEC_SIC',code:'1311',description:'CRUDE PETROLEUM & NATURAL GAS'},
 basis:'sec_company_classification',source_kind:'regulatory',verification_status:'verified',
 source_url:'https://data.sec.gov/submissions/CIK0001621434.json',retrieved_at:new Date().toISOString(),as_of:null};
qa.first.stress_risk.source_evidence.push(qa.sic);openSecurityExposure('NORTH','YAHOO');
''')
    assert 'SIC' not in evaluate("$('securityExposureEvidenceFacts').textContent")
    evaluate(r'''
qa.first.provider_industry='';qa.first.industry='';qa.first.industry_source='unclassified';
qa.first.exposure_profile={sector_exposure:'Manual software classification',fx_basis:'unknown'};
qa.original=JSON.stringify(qa.first);renderSecurityExposurePresentation(qa.first);
''')
    sector=evaluate("$('securityExposureEvidenceFacts').children[1].textContent")
    assert 'SIC 1311' in sector and 'data.sec.gov' in sector
    assert ('SEC industry classification' if language=='en' else 'סיווג ענפי של SEC') in sector
    assert ('Retrieved' if language=='en' else 'תאריך האחזור') in sector
    assert ('Information date' if language=='en' else 'תאריך המידע') not in sector
    assert evaluate("$('securityExposureEvidenceFacts').children[1].querySelector('a').getAttribute('href')")=='https://data.sec.gov/submissions/CIK0001621434.json'
    assert evaluate("JSON.stringify(qa.first)===qa.original&&qa.puts.length===0")
    assert evaluate('industryLabel(qa.first)')=='Manual software classification'
    if language=='he':
        assert 'CRUDE PETROLEUM' not in sector and 'Provider classification' not in sector
    for update in [
        "{value:{scheme:'GICS',code:'1311',description:'Example'}}",
        "{value:{scheme:'SEC_SIC',code:'131',description:'Example'}}",
        "{value:{scheme:'SEC_SIC',code:'1311',description:' '}}",
        "{source_kind:'manual'}",
        "{verification_status:'user_entered'}",
        "{retrieved_at:'2020-01-01T12:00:00Z'}",
        "{retrieved_at:'2099-01-01T12:00:00Z'}",
        "{retrieved_at:'not a date'}",
        "{source_url:'https://data.sec.gov.evil.example/submissions/CIK0001621434.json'}",
        "{source_url:'https://data.sec.gov/Archives/example.htm'}",
    ]:
        evaluate("qa.first.stress_risk.source_evidence=[{...qa.sic,..."+update+"}];renderSecurityExposurePresentation(qa.first);")
        assert 'SIC 1311' not in evaluate("$('securityExposureEvidenceFacts').children[1].textContent")
    assert evaluate('qa.errors')==[]
