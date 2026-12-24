"""F-014 chart interaction checks with synthetic history in the real page shell."""

import base64

import pytest
from test_account_cash_update_qa import browser_wait, enter
from test_chart_toolbar_layout import ready
from test_native_account_history_qa import chromium
from test_security_plot import OPEN_CHART

SETUP = r"""
qa.technicalCalls = [];
qa.technicalMode = 'stale';
qa.syntheticTechnical = (symbol, side) => {
  const rows = state.securityHistory.map((bar, i) => ({...bar,
    segment:i < 180 ? 1 : 2, dividend:i === 175 ? .15 : 0,
    sma10:bar.close - .3, sma30:bar.close + .3,
    rsi14:30+(i%55), macd:.1+(i%11)*.02, signal:-.1+(i%8)*.02,
    atr14:2.5, relative_volume:1.5, support:bar.low-.3, resistance:bar.high+.3,
  }));
  const markers = [
    {rule:'breakout', index:175, direction:'up', status:'confirmed', interrupted:true, level:102},
    {rule:'rsi_reversal', index:205, direction:'down', status:'failed', level:105},
    {rule:'volume_spike', index:230, direction:'neutral', status:'expired', level:null},
  ].map(({index,...event}) => ({
    ...event,date:rows[index].date,anchor:rows[index-2].date,confirmed_on:rows[index].date,
    status_date:rows[index+2].date,price:rows[index].close,invalidation:99,value:1.6,reference:1.5,
  }));
  const rate = {hits:2,n:8,historical_pct:25,wilson95_iid_pct:[7.1,59.1]};
  const cohort = {alert:rate,post_up:{hits:1,n:2,historical_pct:50,wilson95_iid_pct:[9.5,90.5]},
    forward_p10_p50_p90_pct:[-4.32,.78,1.2],post_p10_p50_p90_pct:[-12.2,.1,4.4]};
  return {symbol,stock_market:'NASDAQ',currency:'USD',source:'alpha_vantage',as_of:rows.at(-1).date,
    state:qa.technicalMode==='stale'?'stale':'ok',reasons:qa.technicalMode==='stale'?['stale','gap']:[],
    snapshot:'synthetic-'+symbol+'-'+side,series:rows,markers,
    study:{side,setup:{level:side==='above'?110:93,target_up:116,target_down:94,gap_atr:.9},forecast:null,
      horizons:[5,10,20,60].map(horizon=>({horizon,pending:horizon,prediction_count:2,
        first_origin:rows[20].date,last_end:rows.at(-2).date,all_origins:cohort,same_gap:cohort,
        diagnostics:{alert:{n:2,matched_brier:.25,base_brier:.3,calibration:[{lower_pct:20,mean_forecast_pct:25,observed:rate}]}},
      })),
    },
  };
};
qa.changeTechnical = (id, value) => {
  $(id).value=value;
  $(id).dispatchEvent(new Event('change',{bubbles:true}));
};
const normalApi=api;
api=async(path, options={})=>{
  if (!path.startsWith('/api/security/technical'))return normalApi(path,options);
  const query=new URLSearchParams(path.split('?')[1]);
  const {symbol,side,snapshot}=Object.fromEntries(query);
  qa.technicalCalls.push({symbol,side,snapshot,method:options.method||'GET'});
  if (options.method==='POST') {
    if (qa.technicalMode==='conflict') {
      qa.technicalMode='ok';
      throw Object.assign(new Error('conflict'),{status:409});
    }
    return {created:true,prediction_count:8,archive_id:'synthetic'};
  }
  if(qa.technicalMode==='error')throw new Error('synthetic network error');
  if(qa.technicalMode==='slow'){
    qa.slowTechnicalSignal=options.signal;
    return await new Promise(resolve=>{qa.resolveTechnical=()=>resolve(qa.syntheticTechnical(symbol,side));});
  }
  return qa.syntheticTechnical(symbol,side);
};
"""


@pytest.mark.parametrize("width,language", [(1440, "en"), (390, "he")])
def test_technical_layers_evidence_and_study(tmp_path, chromium, width, language):
    command, evaluate = ready(tmp_path, chromium, width, language)
    evaluate(OPEN_CHART + SETUP)
    assert evaluate("qa.technicalCalls.length") == 0
    assert evaluate("!$('technicalToggle').hidden && $('technicalResults').hidden")
    evaluate("$('technicalToggle').click()")
    browser_wait(evaluate, "$('technicalSide').value==='above' && $('technicalMarker').options.length===3")
    assert evaluate("qa.technicalCalls") == [{"symbol": "EXAMPLE", "side": "above", "method": "GET"}]
    assert evaluate("!$('technicalRetry').hidden")
    assert ("נתוני יום המסחר האחרון" if language == "he" else "latest completed session is missing") in evaluate(
        "$('technicalStatus').textContent"
    )

    # A real keyboard action on a marker reaches the exact-date picker and updates evidence.
    evaluate("qa.plot.querySelector('[data-technical-marker]').focus()")
    enter(command)
    assert evaluate("document.activeElement.id") == "technicalMarker"
    assert 1 <= evaluate("qa.plot.querySelectorAll('[data-technical-marker]').length") <= 3
    evaluate(
        "qa.changeTechnical('technicalMarker',[...$('technicalMarker').options].find(item=>item.value.startsWith('breakout|')).value)"
    )
    evidence = evaluate("$('technicalEvidence').innerText")
    assert evaluate("formatDate(state.securityHistory[175].date)") in evidence
    assert "$0.15" in evidence
    assert ("פער בהיסטוריה המאומתת" if language == "he" else "ended follow-up") in evidence

    # Each mode uses its own closes and restarts at the verified segment boundary.
    evaluate("document.querySelector('#technicalLayers input[value=sma]').click()")
    assert evaluate("qa.plot.querySelector('path[stroke=\"#83e8f7\"]').getAttribute('d').split('M').length") == 3
    evaluate("document.querySelector('[data-security-chart-mode=line]').click()")
    assert evaluate("qa.plot.querySelector('path[stroke=\"#83e8f7\"]').getAttribute('d').split('M').length") == 3
    assert evaluate("$('technicalLayerNote').hidden")
    evaluate("document.querySelector('#technicalLayers input[value=rsi]').click()")
    assert (
        evaluate(
            "$('technicalIndicators').querySelector('path[stroke=\"#dfb8ff\"]').getAttribute('d').split('M').length"
        )
        == 3
    )

    evaluate("qa.changeTechnical('technicalHorizon','60')")
    assert "60" in evaluate("$('technicalStudyContent').innerText")
    assert evaluate(
        "$('technicalStudyContent').innerText.includes('2 / 8') && $('technicalStudyContent').innerText.includes('1 / 2')"
    )
    evaluate("$('technicalCalibration').open=true;$('technicalCalibration').scrollIntoView({block:'center'})")
    assert evaluate("$('technicalCalibrationContent').innerText.includes('0.25')")
    assert evaluate(
        """[...document.querySelectorAll('#technicalControls,#technicalResults,.technical-table')].every(node=>node.scrollWidth<=node.clientWidth+1)"""
    )
    scope = evaluate("$('technicalResults').innerText")
    forecast = "תחזית עדכנית אינה זמינה" if language == "he" else "Live forecast unavailable"
    assert forecast in scope
    if language == "he":
        assert all(word not in scope for word in ("Historical rates", "Live forecast", "Case", "Replay"))
    (tmp_path / f"technical-{language}-{width}.png").write_bytes(
        base64.b64decode(command("Page.captureScreenshot", {"format": "png"})["data"])
    )

    evaluate("state.auth.user.role='Viewer';renderSecurityChart()")
    assert evaluate("$('technicalArchive').hidden")
    evaluate("state.auth.user.role='Operator';renderSecurityChart()")
    assert evaluate("!$('technicalArchive').hidden")
    evaluate("qa.technicalMode='conflict';$('technicalArchive').click()")
    browser_wait(
        evaluate,
        "qa.technicalCalls.length===3 && $('technicalArchiveStatus').textContent.includes(t('History changed. Review the refreshed study before saving.'))",
    )
    assert evaluate("$('technicalMarker').value.startsWith('breakout|')")
    evaluate("$('technicalArchive').click()")
    browser_wait(evaluate, "$('technicalArchiveStatus').textContent===t('Replay saved.')")
    assert evaluate("qa.technicalCalls.at(-1)") == {
        "symbol": "EXAMPLE",
        "side": "above",
        "method": "POST",
        "snapshot": "synthetic-EXAMPLE-above",
    }
    # The native dialog must release its focus trap before opening the assistant.
    evaluate("assistantUi().sending=true;$('expandSecurityChart').click();$('technicalExplain').click()")
    assert evaluate("$('expandedChart').open && $('assistantModal').hidden")
    assert evaluate(
        "$('technicalExplainStatus').textContent === t('The assistant is busy. Wait for the current question to finish.')"
    )
    evaluate("assistantUi().sending=false;$('technicalExplain').click()")
    browser_wait(
        evaluate,
        "!$('expandedChart').open && !$('assistantModal').hidden && document.activeElement.id==='assistantPrompt'",
    )
    assert evaluate("$('securityDetailModal').inert && $('assistantPrompt').value.includes('EXAMPLE')")
    assert evaluate("!qa.calls.some(path => path.startsWith('/api/assistant/questions'))")
    evaluate("$('assistantModal').querySelector('button[data-close]').click()")
    browser_wait(
        evaluate,
        "$('assistantModal').hidden && !$('securityDetailModal').inert && document.activeElement.id==='technicalExplain'",
    )
    assert evaluate("qa.errors") == []


def test_technical_retries_and_ignores_superseded_side_or_listing(tmp_path, chromium):
    _, evaluate = ready(tmp_path, chromium, 850, "en")
    evaluate(OPEN_CHART + SETUP)
    evaluate("qa.technicalMode='error';$('technicalToggle').click()")
    browser_wait(evaluate, "!$('technicalRetry').hidden")
    evaluate("qa.technicalMode='ok';$('technicalRetry').click()")
    browser_wait(evaluate, "!$('technicalStudy').hidden && $('technicalRetry').hidden")
    evaluate(
        "qa.technicalMode='slow';qa.changeTechnical('technicalSide','below');qa.resolveOld=qa.resolveTechnical"
    )
    assert evaluate(
        "$('technicalStudyContent').getAttribute('aria-busy') === 'true' && $('technicalArchive').hidden"
    )
    evaluate("qa.technicalMode='ok';qa.changeTechnical('technicalSide','above');qa.resolveOld()")
    browser_wait(
        evaluate,
        "$('technicalStudyContent').innerText.includes('$110') && $('technicalStudyContent').getAttribute('aria-busy')==='false'",
    )
    assert evaluate("qa.slowTechnicalSignal.aborted && $('technicalSide').value=== 'above'")
    evaluate("""qa.technicalMode='slow';qa.changeTechnical('technicalSide','below');
    state.securityDetail={...state.securityDetail,symbol:'OTHER'};renderSecurityChart();qa.resolveTechnical();""")
    assert evaluate(
        "$('technicalControls').hidden && $('technicalResults').hidden && qa.slowTechnicalSignal.aborted"
    )
    assert evaluate("qa.errors") == []
