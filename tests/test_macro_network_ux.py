"""Browser checks for evidence-qualified flows, nullable assumptions and income estimates."""
from urllib.parse import urlsplit

import pytest

from test_account_cash_update_qa import browser_wait, cash_browser_document
from test_native_account_history_qa import chromium


def open_network(tmp_path, chromium, language, width):
    fixture = cash_browser_document(tmp_path, language)
    script = tmp_path / "cash-app.js"
    with script.open("a") as document:
        document.write(r"""
state.macroScenarioSettings=PortfolioScenarioModel.defaultSettings();
state.alertData={macro_monitor:{rule:null,runs:[],alarms:[]}};
state.items=[];state.baseCurrency="ILS";
loadAlerts=async()=>{};
scheduleClientStateSync=()=>{};
api=async(path,options={})=>{
  if(path.endsWith("/macro-monitor")&&options.method==="PUT"){
    const rule=JSON.parse(options.body);
    qa.posts.push(rule);
    return {rule,alarms:[],runs:[]};
  }
  return state.alertData;
};
qa.q=selector=>document.querySelector(selector);
qa.select=id=>qa.q('[data-macro-scenario="'+id+'"]').click();
qa.set=(selector,value)=>{
  const input=qa.q(selector);input.value=value;input.dispatchEvent(new Event("change",{bubbles:true}));
};
qa.inPanel=(panel,label)=>$(panel).textContent.includes(optionLabel(label));
qa.fund=(symbol,name,market_value)=>({holding:{symbol,name,market_value,asset_class:"MUTUALFUND",currency:"ILS"}});
qa.q('[data-modal="macroScenarioModal"]').click();
qa.networkReady=true;
""")
    command, evaluate = chromium
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": fixture.as_uri()})
    browser_wait(evaluate, "window.qa?.networkReady && !$('macroScenarioModal').hidden")
    return evaluate


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 390)])
def test_visual_network_sources_zero_and_common_cause(tmp_path, chromium, language, width):
    evaluate = open_network(tmp_path, chromium, language, width)
    assert evaluate("qa.q('#macroScenarioTabs').querySelectorAll('[role=tab]').length") == 4
    assert evaluate("""
        ['israel_rate_cut','israel_mortgage_tightening'].every((scope, i) => {
          const html=macroResearchEvidence({scope, method:'boi_market_prices', calculated_on:'2026-12-08',
            observed_on:'2026-12-08', horizon:'2099-01-04', evidence:[]});
          return html.includes(optionLabel('Market-implied estimate from the sum of the two rate-'+(i ? 'hike' : 'cut')+' contract prices.'));
        })
    """)
    evaluate("""
      qa.set('#macroPriorIncrease','20');qa.set('#macroPriorDecrease','20');
      qa.set('#macroPriorUnchanged','60');qa.set('#macroLocalTrigger','20');
      qa.select('unchanged');
    """)
    assert evaluate("qa.inPanel('macroScenarioOverview',macroPercent(.12))")
    evaluate("""
      const tab=qa.q('#macroScenarioTabs [aria-selected=true]');
      tab.focus();tab.dispatchEvent(new KeyboardEvent('keydown',{key:'End',bubbles:true}));
    """)
    assert evaluate("state.macroScenarioSettings.selected") == "quiet_hold"
    assert evaluate("document.activeElement.dataset.macroScenario") == "quiet_hold"
    assert evaluate("qa.inPanel('macroScenarioOverview',macroPercent(.48))")
    assert evaluate("qa.q('#macroScenarioOverview').getBoundingClientRect().width <= innerWidth")
    evaluate("qa.set('#macroPriorIncrease','100');qa.set('#macroPriorDecrease','0');qa.set('#macroPriorUnchanged','0');qa.set('#macroLocalTrigger','')")
    assert evaluate("qa.inPanel('macroScenarioOverview',macroPercent(0))")
    evaluate("qa.q('.macro-trigger-panel >summary').click();qa.select('us_recession_easing')")
    assert evaluate("qa.inPanel('macroScenarioOverview','3/3')")
    assert evaluate("qa.inPanel('macroScenarioOverview','Easing, equity declines and wider credit spreads are parallel responses to the common shock. Each path has its own chance.')")
    evaluate("qa.q('#macroNetworkDetails >summary').click()")
    browser_wait(evaluate, "qa.q('#macroScenarioDiagram .macro-network-fallback')!==null")
    assert evaluate("qa.q('#macroScenarioDiagram').querySelectorAll('.macro-network-edge').length") == 3
    assert evaluate("qa.q('#macroScenarioDiagram').textContent.includes(optionLabel('Directional evidence')+' 3/3')")
    evaluate("qa.q('#macroNetworkSources >summary').click()")
    source_urls = evaluate("[...qa.q('#macroNetworkSourceList').querySelectorAll('a')].map(a=>a.href)")
    assert len(source_urls) >= 3 and all(url.startswith("https://") for url in source_urls)
    assert any("federalreserve.gov/" in url for url in source_urls)
    assert evaluate("qa.q('#macroNetworkSourceList').textContent.includes('08/12/2026')")
    if language == "he":
        assert evaluate("qa.q('#macroScenarioDiagram').textContent.includes('ללא אומדן')")
        assert evaluate("!qa.q('#macroNetworkSourceList').textContent.includes('Federal Reserve')")
    evaluate("qa.q('.macro-breakdown-panel >summary').click();qa.q('.macro-node-evidence summary').click()")
    assert evaluate("qa.q('.macro-node-evidence[open] a').href.startsWith('https://')")
    assert evaluate("qa.q('[data-macro-node=usrec_equities]').value") == ""
    assert evaluate("qa.q('[data-macro-impact=usrec_equities]').value") == ""
    assert evaluate("qa.q('[data-macro-impact=usrec_easing]')===null")
    evaluate("qa.set('[data-macro-node=usrec_equities]','0.0000000001')")
    assert evaluate("Number(qa.q('[data-macro-node=usrec_equities]').value)") == pytest.approx(1e-10, abs=1e-20)
    assert evaluate("macroPercent(1e-12)!==macroPercent(0) && macroPercent(.99996)!==macroPercent(1)")
    evaluate("qa.set('[data-macro-node=usrec_equities]','0');qa.set('[data-macro-impact=usrec_equities]','0')")
    assert evaluate("qa.q('[data-macro-node=usrec_equities]').value") == "0"
    assert evaluate("qa.q('[data-macro-impact=usrec_equities]').value") == "0"
    evaluate("qa.set('[data-macro-node=usrec_equities]','');qa.set('[data-macro-impact=usrec_equities]','');loadMacroScenarioSettings();renderMacroScenario()")
    assert evaluate("state.macroScenarioSettings.overrides.usrec_equities===null && state.macroScenarioSettings.impactOverrides.usrec_equities===null")
    assert evaluate("qa.inPanel('macroMathSummary','The selected path needs a probability for every step.')")
    evaluate("qa.select('israel_mortgage_tightening');qa.set('[data-macro-node=ilmort_payment]','0')")
    assert evaluate("qa.inPanel('macroMathSummary','A zero-probability step makes this path 0%.')")
    assert evaluate("qa.q('[data-macro-node=ilmort_spending]').value") == ""
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 390)])
def test_quiet_hold_conflict_correction_and_forecast_freezing(tmp_path, chromium, language, width):
    evaluate = open_network(tmp_path, chromium, language, width)
    evaluate("""
        qa.freezes = [];
        const originalApi = api;
        api = async (address, options = {}) => {
          if (!address.includes('/macro-calibration')) return originalApi(address, options);
          if (options.method === 'POST') qa.freezes.push(JSON.parse(options.body));
          return {records:[], summary:{}};
        };
        qa.select('quiet_hold');
        qa.q('.macro-breakdown-panel > summary').click();
        qa.q('#macroNetworkDetails > summary').click();
        qa.q('#macroCalibrationPanel > summary').click();
        qa.set('#macroPriorIncrease','20');qa.set('#macroPriorDecrease','20');
        qa.set('#macroPriorUnchanged','60');qa.set('#macroLocalTrigger','20');
        qa.up = '[data-macro-node=quiet_guidance_up]';
        qa.down = '[data-macro-node=quiet_guidance_down]';
        qa.set(qa.up,'80');qa.q(qa.down).focus();qa.set(qa.down,'75');
    """)
    assert evaluate("document.activeElement.matches(qa.down)")
    assert evaluate("qa.inPanel('macroGuidanceLimit','155%') && qa.inPanel('macroScenarioOverview','48%')")
    assert evaluate("[qa.up,qa.down].every(s=>qa.q(s).matches('[aria-invalid=true][aria-describedby=macroGuidanceLimit]'))")
    assert evaluate("qa.inPanel('macroScenarioDiagram','Conflicting probabilities') && !qa.inPanel('macroScenarioDiagram','80%')")
    assert evaluate("macroMermaidText(PortfolioScenarioModel.calculateScenario('quiet_hold',state.macroScenarioSettings)).includes(optionLabel('Conflicting probabilities'))")
    if language == "he":
        assert evaluate("qa.q('#macroGuidanceLimit').textContent.includes('הקטינו') && !/[A-Za-z]/.test(qa.q('#macroGuidanceLimit').textContent)")
    evaluate("qa.select('increase');qa.select('quiet_hold');loadMacroScenarioSettings();renderMacroScenario()")
    assert evaluate("[qa.up,qa.down].map(s=>qa.q(s).value)") == ["80", "75"]
    evaluate("""
        qa.form = qa.q('[data-freeze]');
        qa.form.elements.cycle.value = 'Test decision';
        qa.form.elements.criterion.value = 'One-year expected rate falls during the announcement window';
        qa.form.elements.horizon.value = '10/01/2099';
        qa.set('[data-freeze] select', 'quiet_guidance_down');
        qa.form.requestSubmit();
    """)
    assert evaluate("qa.form.querySelector('button').disabled && qa.freezes.length === 0")
    evaluate("qa.q('#macroMonitorPanel > summary').click();qa.set('#macroMonitorScope','quiet_hold');qa.q('#saveMacroMonitor').click()")
    browser_wait(evaluate, "qa.posts.length", 1)
    assert evaluate("qa.posts[0].assumptions.overrides.quiet_guidance_down === .75")
    assert evaluate("qa.q('#macroMonitorStatus').textContent.includes(optionLabel('The saved chances of a rise and a fall after a quiet hold exceed 100%. Correct them in the probability breakdown and save the monitoring rule again.'))")
    evaluate("qa.set(qa.down,'20')")
    assert evaluate("![qa.up,qa.down].some(s=>qa.q(s).hasAttribute('aria-invalid')) && !qa.form.querySelector('button').disabled")
    assert evaluate("qa.q(qa.down).closest('tr').lastElementChild.textContent.includes(macroPercent(.096))")
    evaluate("qa.set(qa.down,'');qa.set(qa.up,'100');qa.form.requestSubmit()")
    assert evaluate("qa.q(qa.down).value === '' && qa.form.querySelector('button').disabled && qa.freezes.length === 0")
    assert evaluate("qa.inPanel('macroScenarioDiagram','Implied by the other direction') && qa.q('[data-chance]').textContent.includes('0%')")
    evaluate("qa.set(qa.down,'1e-18');qa.form.requestSubmit()")
    assert evaluate("qa.q(qa.down).matches('[aria-invalid=true]') && qa.inPanel('macroGuidanceLimit','A 100% chance in one direction requires 0% in the other. Correct either entry in Conditional probability breakdown.') && qa.freezes.length === 0")
    evaluate("qa.set(qa.down,'0');qa.form.requestSubmit()")
    browser_wait(evaluate, "qa.freezes.length", 1)
    assert evaluate("qa.freezes[0].probability === 0 && qa.freezes[0].probability_source === 'manual'")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 390)])
def test_historical_alternatives_follow_the_active_workflow(tmp_path, chromium, language, width):
    evaluate = open_network(tmp_path, chromium, language, width)
    evaluate("""
        qa.q('#macroNetworkDetails > summary').click();
        qa.history = qa.q('#macroHistoricalAlternatives');
        qa.history.querySelector('summary').click();
        qa.q('.macro-trigger-panel > summary').click();
        qa.historicalCase = () => {
          const article = qa.history.querySelector('article');
          return {id:article.dataset.macroAlternative, title:article.querySelector('h3').textContent,
            note:article.querySelector('p').textContent, lowest:article.querySelector('p > bdi').textContent,
            grades:[...article.querySelectorAll('li > p:first-child small')].map(el=>el.textContent),
            text:article.innerText, sources:[...article.querySelectorAll('li a')].map(a=>[a.href,a.textContent]),
            interactive:article.querySelectorAll('input,button,select').length,
            fits:article.scrollWidth <= qa.history.clientWidth + 1};
        };
    """)
    assert evaluate("qa.history.open && !qa.history.hidden && qa.inPanel('macroHistoricalAlternatives','These cases document past market reactions. Only the active scenario supplies probabilities and portfolio impact estimates.')")
    cases = [
        ("increase", "fed_hike_repricing", "02/11/2022", "3.51"),
        ("decrease", "fed_cut_repricing", "07/11/2024", "0.59"),
        ("unchanged", "fed_hold_repricing", "28/04/2021", "2.16"),
        ("quiet_hold", "fed_hold_repricing", "31/01/2024", "1.13"),
        ("global_credit", "treasury_cash_sales", "09/03/2020", "64"),
        ("japan_carry", "treasury_cash_sales", "18/03/2020", "64"),
    ]
    for workflow, case_id, date, change in cases:
        evaluate(f"qa.select('{workflow}')")
        result = evaluate("qa.historicalCase()")
        assert result["id"] == case_id and result["lowest"] == "3/3"
        assert date in result["text"] and change in result["text"]
        assert result["grades"] == [evaluate("optionLabel('Directional evidence')") + " 3/3"] * 2
        assert result["fits"] and result["interactive"] == 0
        assert len(result["sources"]) >= 2
        domains = {urlsplit(url).hostname for url, _ in result["sources"]}
        assert all(url.startswith("https://") for url, _ in result["sources"])
        assert any("fed" in domain or "frbsf" in domain for domain in domains)
        if workflow == "japan_carry":
            assert ("מימון דולרי" if language == "he" else "US dollar funding stress") in result["note"]
        if language == "he":
            assert any("א" <= ch <= "ת" for ch in result["title"])
            assert all(any("א" <= ch <= "ת" for ch in label) for _, label in result["sources"])
    # Exercise the diagram/list control with a local SVG renderer. Both views use the same evidence panel.
    evaluate("""
        window.mermaid = {initialize(){},async render(){return {svg:'<svg viewBox="0 0 10 10"></svg>'};}};
        qa.select('increase');
        qa.initialCase = qa.history.querySelector('article');
        qa.q('#macroNetworkViewToggle').click();
    """)
    diagram_selector = "#macroScenarioDiagram > svg"
    fallback_selector = "#macroScenarioDiagram > .macro-network-fallback"
    first, second = (fallback_selector, diagram_selector) if width > 900 else (diagram_selector, fallback_selector)
    browser_wait(evaluate, f"qa.q('{first}') !== null")
    evaluate("qa.q('#macroNetworkViewToggle').click()")
    browser_wait(evaluate, f"qa.q('{second}') !== null")
    assert evaluate("qa.history.open && qa.history.querySelector('article') === qa.initialCase")
    evaluate("qa.select('china_downturn')")
    assert evaluate("qa.history.hidden && qa.history.querySelector('article') === null")
    evaluate("""
        const catalog = window.PortfolioMacroEvidence;
        const sample = catalog.observedAlternatives.find(item=>item.id === 'fed_hike_repricing');
        window.PortfolioMacroEvidence = {...catalog, observedAlternatives:[{...sample,
          edges:sample.edges.map((edge,i)=>({...edge,score:i ? 1 : 3}))}]};
        qa.select('increase');
    """)
    assert evaluate("qa.historicalCase().lowest") == "1/3"
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language,width", [("en", 390), ("he", 1440)])
def test_shekel_fund_income_and_unknown_mandate(tmp_path, chromium, language, width):
    evaluate = open_network(tmp_path, chromium, language, width)
    evaluate("""
      state.items=[qa.fund('F1','Shekel Money Market Fund',10000),qa.fund('F2','Shekel Money Market Fund',-2000),
        qa.fund('F3','Money Market Fund',500)];
      qa.q('.macro-trigger-panel >summary').click();
      qa.select('israel_fiscal');
      qa.set('[data-macro-trigger-prior=israel_fiscal]','50');
      qa.q('.macro-breakdown-panel >summary').click();
    """)
    assert evaluate("qa.inPanel('macroPortfolioImpact','Enter a yield change and holding period')")
    assert evaluate("qa.inPanel('macroPortfolioImpact','Partial coverage')")
    assert evaluate("qa.q('[data-macro-impact=isf_money_fund]')===null")
    evaluate("qa.q('#macroUnclassifiedHoldings >summary').click()")
    assert evaluate("qa.inPanel('macroUnclassifiedHoldings','F3')")
    evaluate("qa.set('[data-macro-yield-change=isf_money_fund]','-2.4');qa.set('[data-macro-income-months=isf_money_fund]','6')")
    assert evaluate("qa.inPanel('macroPortfolioImpact','Yield change conflicts with this outcome')")
    assert evaluate("qa.q('[data-macro-yield-change=isf_money_fund]').getAttribute('aria-invalid')==='true'")
    evaluate("qa.set('[data-macro-yield-change=isf_money_fund]','2.4')")
    assert evaluate("qa.inPanel('macroPortfolioImpact',signedMoney(17.136,'ILS'))")
    assert evaluate("qa.inPanel('macroPortfolioImpact',money(12000,'ILS'))")
    assert evaluate("qa.inPanel('macroPortfolioImpact','The row chance includes the selected trigger probability.')")
    evaluate("qa.set('[data-macro-trigger-prior=israel_fiscal]','')")
    assert evaluate("qa.inPanel('macroPortfolioImpact',signedMoney(34.272,'ILS'))")
    assert evaluate("qa.inPanel('macroPortfolioImpact','The row chance assumes the selected trigger occurs.')")
    evaluate("qa.set('[data-macro-yield-change=isf_money_fund]','0');loadMacroScenarioSettings();renderMacroScenario()")
    assert evaluate("qa.q('[data-macro-yield-change=isf_money_fund]').value") == "0"
    assert evaluate("qa.inPanel('macroPortfolioImpact',signedMoney(0,'ILS'))")
    evaluate("qa.set('[data-macro-income-months=isf_money_fund]','0')")
    assert evaluate("!qa.q('[data-macro-income-months=isf_money_fund]').checkValidity()")
    evaluate("qa.set('[data-macro-income-months=isf_money_fund]','');loadMacroScenarioSettings();renderMacroScenario()")
    assert evaluate("qa.q('[data-macro-income-months=isf_money_fund]').value") == ""
    assert evaluate("state.macroScenarioSettings.incomeAssumptions.isf_money_fund") == {"annualYieldChange": 0}
    assert evaluate("qa.inPanel('macroPortfolioImpact','Enter a yield change and holding period')")
    evaluate("qa.q('#macroMonitorPanel >summary').click();qa.q('#saveMacroMonitor').click()")
    browser_wait(evaluate, "qa.posts.length", 1)
    assert evaluate("qa.posts[0].assumptions.incomeAssumptions.isf_money_fund") == {"annualYieldChange": 0}
    assert evaluate("qa.posts[0].assumptions.modelVersion===PortfolioScenarioModel.MODEL_VERSION")
    evaluate("state.items=[qa.fund('F4','Shekel Money Market Fund',null)];renderMacroScenario()")
    assert evaluate("qa.inPanel('macroPortfolioImpact','Values are unavailable for the holdings in this portfolio.')")
    assert evaluate("qa.q('.macro-portfolio-total b').textContent===optionLabel('Unavailable')")
    evaluate("state.items[0].holding.market_value=0;renderMacroScenario()")
    assert evaluate("qa.q('.macro-portfolio-total b').textContent===money(0,'ILS')")
    assert evaluate("!qa.inPanel('macroPortfolioImpact','Values are unavailable for the holdings in this portfolio.')")
    evaluate("state.items=[qa.fund('F4','Shekel Money Market Fund',null),qa.fund('F5','Shekel Money Market Fund',5000)];renderMacroScenario()")
    assert evaluate("qa.q('.macro-exposure-table').textContent.includes('F5')")
    assert evaluate("qa.q('.macro-portfolio-total b').textContent===money(5000,'ILS')")
    assert evaluate("qa.inPanel('macroPortfolioImpact',optionLabel('Positions missing a value, currency or exchange rate · {count}').replace('{count}','1'))")
    assert evaluate("qa.errors") == []
