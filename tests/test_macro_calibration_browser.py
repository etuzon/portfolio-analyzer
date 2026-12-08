import pytest

from test_account_cash_update_qa import browser_wait
from test_macro_network_ux import open_network
from test_native_account_history_qa import chromium


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 390)])
def test_freeze_form_survives_refresh_and_owner_change(tmp_path, chromium, language, width):
    evaluate = open_network(tmp_path, chromium, language, width)
    evaluate("""
        qa.rows = []; qa.calls = [];
        api = async (address, options = {}) => {
          qa.calls.push({address, method:options.method || 'GET'});
          if (options.method === 'POST') {
            const payload = JSON.parse(options.body);
            qa.rows.push({...payload, id:'receipt-1', conditions:['Federal Reserve raises interest rates'],
              label:PortfolioScenarioModel.WORKFLOWS[0].nodes[0].label, frozen_at:'2025-01-10T23:30:00Z',
              observation_start:'2025-01-10T23:30:00Z', resolution:null});
          }
          const records = state.auth.user.id === 'qa-owner' ? qa.rows : [];
          return {records, summary:{model_version:PortfolioScenarioModel.MODEL_VERSION, graded:0, cycles:0,
            pending:records.length, ungraded:0, brier:null, paired:0, paired_brier:null, baseline_brier:null, bands:[]}};
        };
        qa.select('decrease'); qa.select('increase');
        qa.q('#macroCalibrationPanel > summary').click();
    """)
    browser_wait(evaluate, "qa.q('#macroCalibrationContent [data-freeze]') !== null && qa.calls.length === 1")
    assert evaluate("qa.q('[data-freeze] button').disabled")
    evaluate("""
        qa.q('.macro-breakdown-panel > summary').click();
        qa.set('[data-macro-node=inc_target_surprise]', '0');
    """)
    assert evaluate("!qa.q('[data-freeze] button').disabled && qa.q('[data-chance]').textContent.includes(macroPercent(0,3))")
    evaluate("qa.set('[data-macro-node=inc_target_surprise]', '0.0000000001')")
    assert evaluate("qa.q('[data-chance]').textContent.includes(macroPercent(1e-12,3)) && macroPercent(1e-12,3) !== macroPercent(0,3)")
    evaluate("qa.set('[data-macro-node=inc_target_surprise]', '0')")
    evaluate("""
        qa.form = qa.q('[data-freeze]');
        qa.form.elements.cycle.value = 'Test cycle';
        qa.form.elements.criterion.value = 'Target surprise of one basis point or more';
        qa.form.elements.horizon.value = '10/01/2099';
        qa.form.requestSubmit();
    """)
    browser_wait(evaluate, "qa.q('[data-history] details') !== null")
    assert evaluate("qa.rows[0].probability === 0 && qa.rows[0].horizon === '2099-01-10' && qa.rows[0].workflow === 'increase'")
    assert evaluate("qa.q('[data-history]').textContent.includes('11/01/2025')")
    assert evaluate("qa.q('[data-history]').textContent.includes(qa.form.elements.criterion.value)")
    evaluate("qa.q('[data-refresh]').click()")
    browser_wait(evaluate, "qa.calls.filter(x => x.method === 'GET').length === 2")
    evaluate("state.auth.user={id:'viewer',role:'Viewer'};renderMacroScenario()")
    browser_wait(evaluate, "qa.q('[data-freeze]') === null && qa.q('[data-history]')?.textContent.length > 0")
    assert evaluate("!qa.q('[data-history]').textContent.includes('Test cycle') && qa.q('[data-status]').textContent === ''")
    evaluate("showLogin()")
    assert evaluate("!qa.q('#macroCalibrationPanel').open && qa.q('#macroCalibrationContent').childElementCount === 0")
    assert not evaluate("qa.errors")


@pytest.mark.parametrize("language,width", [("en", 390), ("he", 1440)])
def test_record_the_observation_date_on_a_mature_forecast(tmp_path, chromium, language, width):
    evaluate = open_network(tmp_path, chromium, language, width)
    evaluate("""
        const m = PortfolioScenarioModel, trigger = m.WORKFLOWS[0], node = trigger.nodes[0];
        qa.receipt = {id:'frozen', node:node.id, workflow:'increase', label:node.label, model_version:m.MODEL_VERSION,
          cycle:'Rate decision', criterion:'One basis point above the priced target', conditions:[trigger.triggerLabel],
          frozen_at:'2025-01-08T09:30:00Z', observation_start:'2025-01-08T09:30:00Z', horizon:'2025-01-10',
          probability:.25, resolution:null};
        api = async (address, options = {}) => {
          if (options.method === 'POST') {
            qa.outcome = {address,...JSON.parse(options.body)};
            qa.receipt.resolution = {...qa.outcome,recorded_at:'2025-01-15T12:00:00Z'};
          }
          return {records:[qa.receipt], summary:{model_version:m.MODEL_VERSION,graded:qa.outcome ? 1:0,
            cycles:qa.outcome ? 1:0,pending:qa.outcome ? 0:1,ungraded:0,brier:qa.outcome ? .5625:null,
            paired:0,paired_brier:null,baseline_brier:null,bands:[]}};
        };
        qa.select('decrease');qa.select('increase');qa.q('#macroCalibrationPanel > summary').click();
    """)
    browser_wait(evaluate, "qa.q('[data-resolve]') !== null")
    evaluate("""
        qa.q('[data-history] summary').click();
        const form = qa.q('[data-resolve]');
        form.elements.observed_on.value='08/01/2025';form.elements.observed_time.value='12:00';
        form.elements.source_url.value='https://fred.stlouisfed.org/series/DGS2';form.requestSubmit();
    """)
    browser_wait(evaluate, "qa.q('[data-history] a') !== null")
    assert evaluate("qa.outcome.address.endsWith('/frozen/outcome') && qa.outcome.observed_on === '2025-01-08' && qa.outcome.observed_time === '12:00'")
    assert evaluate("qa.q('[data-history] a').href === qa.outcome.source_url")
    assert evaluate("qa.q('[data-history]').textContent.includes('15/01/2025') && qa.q('[data-history]').textContent.includes('12:00')")
    assert not evaluate("qa.errors")
