"""Responsive account, report, long-term and benchmark plots in the real document."""
from base64 import b64decode

import pytest

from test_chart_toolbar_layout import chromium, ready


@pytest.mark.parametrize("width,language", [(320, "he"), (390, "en"), (1440, "he"), (1440, "en")])
def test_dense_history_inspection_resize_and_missing_dates(tmp_path, chromium, width, language):
    command, evaluate = ready(tmp_path, chromium, width, language)
    evaluate("""
todayString=()=> '2025-08-22';state.baseCurrency='USD';state.dashboard=defaultDashboard();
qa.dates=Array.from({length:600},(_,i)=>new Date(Date.UTC(2024,0,1+i)).toISOString().slice(0,10));
state.accountTrend={accounts:['Growth','Dividend'].map((name,i)=>({
 account:{id:name,username:name,currency:'USD',type:'Investment'},
 points:qa.dates.map((date,j)=>({date,value: j===1?null:1200000+i*360000+j*420+70000*Math.sin(j/45+i),
  cash:70000-j*160, profit_percent:j/20,native_currency:'USD',native_available:true}))
}))};
qa.benchmark=qa.dates.map((date,j)=>({date,portfolio_growth:j===1?null:100+j/50+Math.sin(j/50),benchmark_growth:j===1?null:100+j/80+Math.sin(j/60)}));
state.localFunds=[{kind:'Pension',amount:680000}];
$('analyticsBoard').innerHTML=withDashboardToolbar({id:'account_trend'},renderAccountValueTrend())+
 withDashboardToolbar({id:'long_term'},renderLongTermDashboard())+
 withDashboardToolbar({id:'comparison'},'<div class="chart-card comparison-test">'+benchmarkChart(qa.benchmark)+'</div>');
observeDashboardLayout($('analyticsBoard'));
window.PortfolioI18n.applyToDocument(state.language);
qa.plots=[...document.querySelectorAll('#analyticsBoard portfolio-plot')];
qa.readyPlots=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
qa.readyPlots();
""")
    assert evaluate("qa.plots.length") == 3
    if language == "he":
        assert evaluate("!document.querySelector('.long-term-card').innerHTML.includes('Unassigned')")
        assert evaluate("state.longTermView='people'; !renderLongTermDashboard().includes('Unassigned')")

    for index in range(3):
        evaluate(f"qa.plot=qa.plots[{index}];qa.surface=qa.plot.querySelector('.plot-surface');qa.surface.focus();qa.plot.scrollIntoView({{block:'center'}});")
        assert evaluate("qa.plot.querySelectorAll('[tabindex=\"0\"]').length") == 1
        assert evaluate("qa.plot.querySelectorAll('circle').length < 25")
        for key, idx in (("Home", 0), ("ArrowRight", 1), ("End", 599), ("ArrowLeft", 598), ("Escape", 599)):
            command("Input.dispatchKeyEvent", {"type": "keyDown", "key": key, "code": key})
            assert evaluate("qa.surface.getAttribute('aria-valuenow')") == str(idx)
            assert evaluate(f"qa.plot.querySelector('time').innerText===formatDate(qa.plot.model.dates[{idx}])")
            if idx == 1 and index != 1:
                assert evaluate("qa.surface.getAttribute('aria-valuetext').includes(t('Not available'))")
                assert evaluate("qa.surface.querySelector('path').getAttribute('d').split('M ').length===3")
        assert evaluate("qa.surface.querySelector('.plot-cursor').getAttribute('visibility')") == "hidden"
        evaluate("""qa.rect=qa.surface.getBoundingClientRect();
qa.surface.dispatchEvent(new PointerEvent('pointerdown',{clientX:qa.rect.left+qa.plot.frame.xs[3],pointerType:'touch'}));""")
        assert evaluate("qa.surface.getAttribute('aria-valuenow')") == "3"
        assert evaluate("qa.plot.scrollWidth<=qa.plot.clientWidth+1")
        assert evaluate("""(()=>{
 const svg=qa.surface.querySelector('svg').getBoundingClientRect();
 const labels=[...qa.surface.querySelectorAll('text')].map(node=>node.getBoundingClientRect());
 return labels.every((r,i)=> r.left>=svg.left-1&&r.right<=svg.right+1 && !labels.slice(i+1).some(s=>
   s.right>r.left && s.left<r.right && s.top<r.bottom && s.bottom>r.top));})()""")
        (tmp_path / f"plot-{index}-{width}-{language}.png").write_bytes(b64decode(command("Page.captureScreenshot", {"format": "png"})["data"]))
    resized = 960 if width < 500 else 360
    command("Emulation.setDeviceMetricsOverride", {"width": resized, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    evaluate("qa.readyPlots()")
    assert evaluate("qa.plots.every(el=>Math.abs(el.frame.width-el.surface.clientWidth)<=1)")
    assert evaluate("qa.surface.getAttribute('aria-valuenow')") == "3"
    assert evaluate("qa.errors") == []

@pytest.mark.parametrize("language", ["he", "en"])
def test_long_term_chart_gaps_and_zero_across_views(tmp_path, chromium, language):
    _, evaluate = ready(tmp_path, chromium, 390, language)
    evaluate("""
todayString=()=> '2026-01-03';
state.baseCurrency='ILS';state.fxRates={'USD/ILS':3};state.localFunds=[];state.localTransactions=[];
qa.savings={id:'s',type:'Long-Term Savings',username:'Savings',currency:'USD',initial_cash:150};
state.localAccounts=[qa.savings];
qa.savingsData=values=>{
 state.accountTrend={accounts:[{account:qa.savings,points:values.map((value,i)=>({date:'2026-01-0'+(i+1),value,cash:0,native_currency:'USD',native_available:true}))}]};
};
qa.savingsSeries=view=>{
 state.longTermView=view;
 $('analyticsBoard').innerHTML=renderLongTermDashboard();
 qa.savingsPlot=document.querySelector('portfolio-plot');
 return qa.savingsPlot?.model.series.map(line=>line.values);
};
qa.savingsData([150,null,250]);
""")
    for view in ("total", "people", "funds"):
        assert evaluate(f"qa.savingsSeries('{view}')") == [[450, None, 750]]
        assert evaluate("qa.savingsPlot.querySelector('path').getAttribute('d').split('M ').length===3")
        assert evaluate("qa.savingsPlot.inspect(1,true);qa.savingsPlot.surface.getAttribute('aria-valuetext').includes(t('Not available'))")
    evaluate("state.localFunds=[{kind:'Savings',amount:200}];qa.savingsData([150,0,null]);")
    for view in ("total", "people"):
        assert evaluate(f"qa.savingsSeries('{view}')") == [[650, 200, None]]
        assert evaluate("['.long-term-summary','.chart-subtitle'].every(s=>document.querySelector(s).innerText.includes(t('Not available')))")
    assert evaluate("qa.savingsSeries('funds')") == [[200, 200, 200], [450, 0, None]]
    evaluate("state.localFunds=[];state.fxRates={};qa.savingsData([150,0,250]);")
    assert evaluate("qa.savingsSeries('total')") == [[None, 0, None]]
    assert evaluate("qa.savingsData([0,0,0]);qa.savingsSeries('total')") == [[0, 0, 0]]
    assert evaluate("qa.savingsData([]);longTermData().total['2026-01-03']") is None
    assert evaluate("qa.errors") == []
