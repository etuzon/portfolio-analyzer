"""Independent isolated-browser acceptance for ordinary-stock exposure editing."""
import base64

import pytest

from test_account_cash_update_qa import browser_wait, cash_browser_document
from test_native_account_history_qa import chromium


def prepare(command, evaluate, tmp_path, language, width):
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 800, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": cash_browser_document(tmp_path, language).as_uri()})
    browser_wait(evaluate, "window.qa?.ready")
    evaluate(r'''
qa.posts=[];qa.calls=[];
api=async(path,options={})=>{qa.calls.push(path);qa.posts.push({path,...options,body:options.body?JSON.parse(options.body):null});return {items:[]};};
qa.record=(field,value)=>({field,value,verification_status:'verified',source_kind:'regulatory',as_of:'2026-09-30',source_url:'https://www.sec.gov/Archives/edgar/data/123/quarterly.htm',basis:'reported_operating_country',units:field==='country_code'?'identity_or_classification':'fraction'});
qa.item={holding:{symbol:'QASTOCK',name:'Synthetic Company',stock_market:'NYSE',asset_class:'EQUITY',asset_sub_class:'STOCK',currency:'USD',quantity:1},
 provider_industry:'Oil & Gas',industry:'Manual sector',industry_source:'manual',stress_risk:{country:{country_code:'US',basis:'economic_exposure',source_kind:'regulatory'},
 source_evidence:[qa.record('country_code','US')]}};
state.allPortfolioItems=[qa.item];
qa.open=()=>openSecurityExposure('QASTOCK','NYSE',$('qa-cash-trigger'));
qa.open();
''')
    browser_wait(evaluate, "!$('securityExposureModal').hidden")


@pytest.mark.parametrize("width,language", [(390, "en"), (1440, "en"), (390, "he"), (1440, "he")])
def test_sourced_stock_evidence_stays_separate_from_manual_profile(tmp_path, chromium, width, language):
    command, evaluate = chromium
    prepare(command, evaluate, tmp_path, language, width)
    assert evaluate("innerWidth") == width
    assert evaluate("qa.errors") == []
    assert evaluate("$('securityExposureFocusField').hidden && $('securityExposureFxLimitField').hidden")
    assert not evaluate("$('securityExposureOverride').open")
    assert evaluate("qa.calls") == []
    assert evaluate("$('securityExposureGeography').value") == ""
    assert evaluate("$('securityExposureSector').value") == ""
    assert evaluate("$('securityExposureFxBasis').value") == "unknown"
    assert evaluate("$('securityExposureFxReference').value") == ""
    assert evaluate("$('securityExposureEvidenceFacts').textContent.includes('30/09/2026')")
    assert evaluate("$('securityExposureEvidenceFacts').querySelector('a').href").startswith("https://www.sec.gov/")
    assert "100" not in evaluate("$('securityExposureEvidenceFacts').textContent")
    assert not evaluate("$('securityExposureEvidenceFacts').textContent.includes('Manual sector')")
    browser_wait(evaluate, "document.activeElement.id", "securityExposureTitle")
    assert evaluate("$('securityExposureModal').querySelector('.modal-card').scrollTop") == 0
    # Language refresh must preserve unsaved local values and translated facts.
    evaluate("$('securityExposureOverride').open=true;$('securityExposureGeography').value='Canada';$('securityExposureSector').value='Draft sector';")
    evaluate("renderSecurityExposurePresentation(qa.item)")
    assert evaluate("$('securityExposureGeography').value") == "Canada"
    assert evaluate("$('securityExposureSector').value") == "Draft sector"
    if language == "he":
        text = evaluate("$('securityExposureModal').textContent")
        for label in ["Company exposure", "Available company evidence", "Local override", "Trading currency", "Unknown", "Verified source", "Date not supplied"]:
            assert label not in text
    visible = evaluate("[...$('securityExposureModal').querySelectorAll('input,select,button,summary')].filter(e=>e.getClientRects().length).map(e=>{const r=e.getBoundingClientRect();return {id:e.id,width:r.width,left:r.left,right:r.right,scroll:e.scrollWidth,client:e.clientWidth};})")
    assert all(row["left"] >= 0 and row["right"] <= width for row in visible), visible
    assert all(row["width"] >= 80 for row in visible if row["id"] in {"securityExposureGeography", "securityExposureSector", "securityExposureFxBasis", "securityExposureDate"}), visible
    shot = command("Page.captureScreenshot", {"format": "png"})
    (tmp_path / f"stock-exposure-{language}-{width}.png").write_bytes(base64.b64decode(shot["data"]))
    # Real keyboard dismissal restores the invoking control.
    command("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    command("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    assert evaluate("$('securityExposureModal').hidden")
    browser_wait(evaluate, "document.activeElement.id", "qa-cash-trigger")
    assert evaluate("qa.posts") == []


def test_partial_unknown_manual_profile_and_fund_controls_survive(tmp_path, chromium):
    command, evaluate = chromium
    prepare(command, evaluate, tmp_path, "en", 390)
    evaluate(r'''
qa.item.exposure_profile={asset_focus:'',geography:'Canada',sector_exposure:'Manual sector',fx_basis:'estimated',fx_reference_currency:'',
 currency_exposures:[{currency:'EUR',percent:25}],fx_policy_limit_percent:null,as_of:'2026-09-29',source_note:'Synthetic local estimate'};
qa.open();
''')
    assert evaluate("$('securityExposureOverride').open")
    assert evaluate("$('securityExposureGeography').value") == "Canada"
    assert evaluate("$('securityExposureSector').value") == "Manual sector"
    assert evaluate("$('securityExposureCurrencies').querySelector('[data-exposure-percent]').value") == "25"
    assert "75%" in evaluate("$('securityExposureUnknown').textContent")
    evaluate("saveSecurityExposure()")
    assert evaluate("qa.posts.length") == 1
    saved = evaluate("qa.posts[0].body.profile")
    assert saved["currency_exposures"] == [{"currency": "EUR", "percent": 25}]
    assert saved["geography"] == "Canada" and saved["sector_exposure"] == "Manual sector"
    assert saved["as_of"] == "2026-09-29"
    assert evaluate("qa.item.stress_risk.country.country_code") == "US"
    evaluate("qa.item.exposure_profile.fx_basis='unknown';qa.open();saveSecurityExposure()")
    assert evaluate("qa.posts[1].body.profile.currency_exposures") == []
    evaluate("qa.item.holding.asset_class='ETF';qa.item.holding.asset_sub_class='ETF';qa.open()")
    assert not evaluate("$('securityExposureFocusField').hidden || $('securityExposureFxLimitField').hidden")
    assert evaluate("$('securityExposureEvidence').hidden")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("focus", ["single_country_equity", "sector_equity"])
def test_direct_stock_does_not_require_hidden_legacy_fund_fields(tmp_path, chromium, focus):
    command, evaluate = chromium
    prepare(command, evaluate, tmp_path, "en", 390)
    evaluate("qa.item.exposure_profile={asset_focus:" + repr(focus) + ",fx_basis:'unknown',geography:'',sector_exposure:'',currency_exposures:[],fx_policy_limit_percent:80};qa.open()")
    assert evaluate("qa.item.exposure_profile.asset_focus") == focus
    assert evaluate("qa.item.exposure_profile.fx_policy_limit_percent") == 80
    assert "Saving this local profile removes" in evaluate("$('securityExposureLegacyNote').textContent")
    assert evaluate("qa.posts") == []
    evaluate("saveSecurityExposure()")
    assert evaluate("qa.posts.length") == 1
    assert evaluate("qa.posts[0].body.profile.asset_focus") == ""
    assert evaluate("qa.posts[0].body.profile.fx_policy_limit_percent") is None


def test_viewer_can_read_evidence_without_enabled_write_controls(tmp_path, chromium):
    command, evaluate = chromium
    prepare(command, evaluate, tmp_path, "he", 390)
    evaluate("state.auth.user.role='Viewer';qa.open();$('securityExposureOverride').open=true")
    assert evaluate("$('securityExposureFields').disabled")
    assert evaluate("$('saveSecurityExposure').disabled")
    assert evaluate("$('securityExposureEvidenceFacts').querySelector('a') !== null")
    assert evaluate("qa.posts") == []


def test_domicile_source_does_not_verify_an_aggregate_operating_country(tmp_path, chromium):
    command, evaluate = chromium
    prepare(command, evaluate, tmp_path, "en", 1440)
    evaluate("qa.item.stress_risk.source_evidence[0].basis='issuer_domicile_proxy';renderSecurityExposurePresentation(qa.item)")
    assert "No verified operating-country evidence." in evaluate("$('securityExposureEvidenceFacts').textContent")
    assert evaluate("$('securityExposureEvidenceFacts').querySelectorAll('a').length") == 0


def test_researched_country_is_visible_beside_effective_manual_country_without_resurrecting_raw_data(tmp_path, chromium):
    command, evaluate = chromium
    prepare(command, evaluate, tmp_path, "en", 390)
    evaluate(r'''
qa.item.exposure_profile={geography:'Canada',fx_basis:'unknown'};
qa.item.stress_risk.country={country_code:'CA',basis:'economic_exposure',source_kind:'risk_input_assumption'};
qa.item.stress_risk.researched_parameters={country_code:'US',country_basis:'economic_exposure'};
qa.original=JSON.stringify(qa.item);qa.open();
''')
    assert 'United States' in evaluate("$('securityExposureEvidenceFacts').textContent")
    assert evaluate("$('securityExposureGeography').value") == 'Canada'
    assert evaluate('JSON.stringify(qa.item)') == evaluate('qa.original')
    evaluate("qa.item.stress_risk.researched_parameters={};renderSecurityExposurePresentation(qa.item)")
    assert 'No verified operating-country evidence.' in evaluate("$('securityExposureEvidenceFacts').textContent")
    assert evaluate('qa.posts') == [] and evaluate('qa.errors') == []


def test_stock_classes_and_complete_currency_evidence_are_identity_independent(tmp_path, chromium):
    command, evaluate = chromium
    prepare(command, evaluate, tmp_path, "en", 1440)
    for asset, subtype in [("EQUITY", "STOCK"), ("STOCK", "STOCK"), ("RSU", "")]:
        evaluate("qa.item.holding.asset_class=" + repr(asset) + ";qa.item.holding.asset_sub_class=" + repr(subtype) + ";qa.open()")
        assert evaluate("$('securityExposureFocusField').hidden && !$('securityExposureEvidence').hidden")
    for subtype in ["FUND", "ETF", "MUTUALFUND", "MONEY_MARKET_FUND", "BOND_FUND", "OPTION", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION", "FUTURE", "DERIVATIVE"]:
        evaluate("qa.item.holding.asset_class='EQUITY';qa.item.holding.asset_sub_class=" + repr(subtype) + ";qa.open()")
        assert evaluate("!$('securityExposureFocusField').hidden && $('securityExposureEvidence').hidden")
    evaluate(r'''
qa.item.holding.asset_sub_class='STOCK';qa.item.stress_risk.currency_exposures={EUR:.4,USD:.6};
qa.fx=qa.record('currency_exposures',{USD:.6,EUR:.4});qa.fx.basis='reported_investment_currency';
qa.item.stress_risk.source_evidence.push(qa.fx);qa.open();
''')
    assert "60%" in evaluate("$('securityExposureEvidenceFacts').textContent")
    assert "40%" in evaluate("$('securityExposureEvidenceFacts').textContent")
    assert evaluate("$('securityExposureCurrencies').children.length") == 0
    assert evaluate("$('securityExposureFxBasis').value") == "unknown"
    evaluate("qa.fx.units='percent';renderSecurityExposurePresentation(qa.item)")
    assert "60%" not in evaluate("$('securityExposureEvidenceFacts').textContent")
    evaluate("qa.fx.units='fraction';renderSecurityExposurePresentation(qa.item)")
    evaluate("qa.fx.as_of='2020-09-30';renderSecurityExposurePresentation(qa.item)")
    assert "60%" not in evaluate("$('securityExposureEvidenceFacts').textContent")
    evaluate("qa.fx.as_of='2030-09-30';renderSecurityExposurePresentation(qa.item)")
    assert "60%" not in evaluate("$('securityExposureEvidenceFacts').textContent")
    evaluate("qa.fx.as_of='2026-09-30';renderSecurityExposurePresentation(qa.item)")
    for field, value in [("stale", "true"), ("conflicting", "true"), ("source_kind", "'manual'"), ("verification_status", "'unverified'")]:
        evaluate("qa.fx[" + repr(field) + "]=" + value + ";renderSecurityExposurePresentation(qa.item)")
        assert "60%" not in evaluate("$('securityExposureEvidenceFacts').textContent")
        evaluate("delete qa.fx[" + repr(field) + "];qa.fx.source_kind='regulatory';qa.fx.verification_status='verified'")
    assert evaluate("qa.posts") == []
    assert evaluate("qa.errors") == []


def test_hebrew_failed_save_and_remove_keep_draft_and_explain_retry(tmp_path, chromium):
    command, evaluate = chromium
    prepare(command, evaluate, tmp_path, "he", 390)
    evaluate(r'''
qa.item.exposure_profile={asset_focus:'',fx_basis:'estimated',geography:'Canada',sector_exposure:'Manual sector',currency_exposures:[{currency:'EUR',percent:25}]};
qa.open();$('securityExposureSector').value='Retained draft';
api=async()=>{throw new Error('Synthetic server failure')};$('saveSecurityExposure').click();
''')
    browser_wait(evaluate, "!$('saveSecurityExposure').disabled")
    assert not evaluate("$('securityExposureModal').hidden")
    assert evaluate("$('securityExposureSector').value") == "Retained draft"
    text = evaluate("$('securityExposureStatus').textContent")
    assert text and "Error" not in text and "Synthetic" not in text
    evaluate("$('removeSecurityExposure').click()")
    browser_wait(evaluate, "!$('removeSecurityExposure').disabled")
    text = evaluate("$('securityExposureStatus').textContent")
    assert text and "Error" not in text and "Synthetic" not in text
    assert not evaluate("$('securityExposureModal').hidden")
    assert evaluate("$('securityExposureSector').value") == "Retained draft"
    evaluate("api=async(path,options={})=>{qa.posts.push({path,...options,body:options.body?JSON.parse(options.body):null});return {items:[]};};$('saveSecurityExposure').click()")
    browser_wait(evaluate, "$('securityExposureModal').hidden")
    assert evaluate("qa.posts.length") == 1
    assert evaluate("qa.posts[0].body.profile.sector_exposure") == "Retained draft"
    assert evaluate("qa.errors") == []


def test_inapp_classification_ignores_legacy_fund_focus_but_preserves_fx_override(tmp_path, chromium):
    command, evaluate = chromium
    prepare(command, evaluate, tmp_path, "en", 1440)
    for asset in ["EQUITY", "STOCK", "RSU"]:
        evaluate("qa.item.holding.asset_class=" + repr(asset) + ";qa.item.holding.market_value=100;qa.item.exposure_profile={asset_focus:'money_market',fx_basis:'estimated',currency_exposures:[{currency:'EUR',percent:25}]}")
        assert evaluate("assetRiskFactor(qa.item)") == .65
        assert evaluate("volatilityProxy(qa.item)") == 48
        assert evaluate("riskAllocationBand(qa.item)") == "high"
        assert evaluate("assetMixGroups([qa.item]).find(row=>row.label==='EQUITY').value") == 100
        assert evaluate("economicCurrencyExposure(qa.item)") == {"allocations": [{"currency": "EUR", "percent": 25}], "unknownPercent": 75}
        assert evaluate("qa.item.exposure_profile.asset_focus") == "money_market"
    evaluate("qa.item.holding.asset_class='MUTUALFUND';qa.item.holding.asset_sub_class='MUTUALFUND'")
    assert evaluate("assetRiskFactor(qa.item)") == .12
    assert evaluate("volatilityProxy(qa.item)") == 12
    assert evaluate("riskAllocationBand(qa.item)") == "no-risk"
    evaluate("qa.item.holding.asset_class='EQUITY';qa.item.holding.asset_sub_class='DERIVATIVE'")
    assert evaluate("assetRiskFactor(qa.item)") == 1
    assert evaluate("volatilityProxy(qa.item)") == 90
    assert evaluate("riskAllocationBand(qa.item)") == "high"
    assert evaluate("qa.posts") == []


@pytest.mark.parametrize('language,width', [('en',1440),('he',390)])
def test_sec_sic_fallback_is_sourced_retrieval_metadata_and_keeps_provider_precedence(tmp_path, chromium, language, width):
    command, evaluate = chromium
    prepare(command, evaluate, tmp_path, language, width)
    evaluate(r'''
qa.sic={field:'industry_classification',value:{scheme:'SEC_SIC',code:'1311',description:'Crude Petroleum & Natural Gas'},
 verification_status:'verified',source_kind:'regulatory',basis:'sec_company_classification',units:'identity_or_classification',
 source_url:'https://data.sec.gov/submissions/CIK0001621434.json',as_of:null,retrieved_at:'2026-11-21T20:00:00Z'};
qa.item.stress_risk.source_evidence.push(qa.sic);renderSecurityExposurePresentation(qa.item);
''')
    sector = "$('securityExposureEvidenceFacts').children[1]"
    assert 'SIC 1311' not in evaluate(sector + '.textContent')
    evaluate("qa.item.provider_industry='';qa.item.industry_source='manual';qa.item.exposure_profile={sector_exposure:'Retained manual industry',fx_basis:'unknown'};qa.open()")
    browser_wait(evaluate, "document.activeElement.id", "securityExposureTitle")
    assert evaluate("$('securityExposureModal').querySelector('.modal-card').scrollTop") == 0
    text = evaluate(sector + '.textContent')
    assert 'SIC 1311' in text and 'data.sec.gov' in text and '21/11/2026' in text
    assert ('Retrieved' if language=='en' else 'תאריך האחזור') in text
    assert '30/09/2026' not in text
    assert evaluate("$('securityExposureSector').value") == 'Retained manual industry'
    assert evaluate("qa.item.industry") == 'Manual sector'
    assert evaluate(sector + ".querySelector('a').href") == 'https://data.sec.gov/submissions/CIK0001621434.json'
    for field,value in [('retrieved_at', '2020-11-21T00:00:00Z'),('retrieved_at', '2030-11-21T00:00:00Z'),
                        ('source_url', 'https://evil.example/submissions/CIK0001621434.json')]:
        evaluate('qa.original=qa.sic['+repr(field)+'];qa.sic['+repr(field)+']='+repr(value)+';renderSecurityExposurePresentation(qa.item)')
        assert 'SIC 1311' not in evaluate(sector + '.textContent')
        evaluate('qa.sic['+repr(field)+']=qa.original')
    evaluate("qa.sic.verification_status='unverified';renderSecurityExposurePresentation(qa.item)")
    assert 'SIC 1311' not in evaluate(sector + '.textContent')
    assert evaluate('qa.posts') == [] and evaluate('qa.errors') == []
