"""Exercise the stock chart in the isolated app shell, without market or account access."""
import base64
import pytest

from test_chart_toolbar_layout import ready
from test_native_account_history_qa import chromium


OPEN_CHART = """
state.securityDetail={symbol:'EXAMPLE', currency:'USD', market_key:'NASDAQ', stock_market:'NASDAQ'};
state.localTransactions=[];
state.securityChartMode='candles';
state.securityChartMaWindows=['7','30'];
state.securityHistoryMeta={has_candles:true, support_resistance:{'1y':{state:'ok',
  support:{price:99.5,date:'2026-04-25'}, resistance:{price:111,date:'2026-01-05'}}}};
state.securityChartLevelPeriods=['1y'];
qa.makeBars = n => Array.from({length:n}, (_,i)=>{
 const open=103+Math.sin(i/14)*4+Math.sin(i*1.75)*.6+i/100, close=open+Math.sin(i*.87)*1.5;
 return {date:new Date(Date.UTC(2026,3,15+i)).toISOString().slice(0,10),
  open,high:Math.max(open,close)+.7,low:Math.min(open,close)-.5,close,adjusted_close:close-.4,volume:40000+3000*(i%17)};
});
state.securityHistory=qa.makeBars(240);
openModal('securityDetailModal');
renderSecurityDetail();
qa.plot=$('securityDetailChart');
qa.plot.scrollIntoView({block:'center'});
qa.svg=()=>qa.plot.querySelector('svg');
qa.read=()=>qa.plot.querySelector('.stock-inspector').innerText;
qa.keys=(key,shiftKey=false)=>qa.svg().dispatchEvent(new KeyboardEvent('keydown',{key,shiftKey,bubbles:true,cancelable:true}));
"""


@pytest.mark.parametrize('width,language', [(1440,'en'),(1440,'he'),(390,'en'),(390,'he')])
def test_security_plot_density_labels_inspection_and_zoom(tmp_path, chromium, width, language):
    command, evaluate = ready(tmp_path, chromium, width, language)
    evaluate(OPEN_CHART)
    geometry = evaluate("""(()=>{
      const r=qa.svg().getBoundingClientRect(), labels=[...qa.svg().querySelectorAll('text')];
      const rects=labels.map(t=>t.getBoundingClientRect());
      return {bars:qa.svg().querySelectorAll('.price-candle').length,
        overflow:qa.plot.scrollWidth-qa.plot.clientWidth,
        font:parseFloat(getComputedStyle(labels[0]).fontSize)*qa.svg().getScreenCTM().a,
        inside:rects.every(a=>a.left>=r.left-1&&a.right<=r.right+1&&a.top>=r.top&&a.bottom<=r.bottom),
        overlaps:rects.some((a,i)=>rects.slice(i+1).some(b=>a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top)),
        controlOverflow:document.querySelector('.security-chart-controls').scrollWidth-document.querySelector('.security-chart-controls').clientWidth,
        text:qa.plot.innerText};
    })()""")
    assert 10 < geometry['bars'] < 240, geometry
    assert geometry['font'] >= 11 and geometry['inside'] and not geometry['overlaps'], geometry
    assert geometry['overflow'] <= 1 and geometry['controlOverflow'] <= 1, geometry
    assert ('נרות מקובצים' if language=='he' else 'Grouped candles') in geometry['text']
    if language == 'he':
        assert 'Close' not in geometry['text'] and 'Opening' not in geometry['text']
    (tmp_path / f'candles-{width}-{language}.png').write_bytes(
        base64.b64decode(command('Page.captureScreenshot', {'format':'png'})['data']))
    evaluate("qa.svg().focus(); qa.keys('ArrowRight',true)")
    assert '15/04/2026' in evaluate('qa.read()')
    evaluate("setSecurityChartZoom(20,29,240,{focusChart:true})")
    assert evaluate("qa.svg().querySelectorAll('.price-candle').length") == 10
    evaluate("qa.keys('ArrowRight')")
    assert evaluate('state.securityChartZoom.start') == 22
    assert evaluate('document.activeElement===qa.svg()')
    command("Input.dispatchKeyEvent", {"type":"keyDown","key":"Escape","code":"Escape"})
    assert evaluate('state.securityChartZoom') is None
    assert evaluate("!$('securityDetailModal').hidden && document.activeElement===qa.svg()")
    evaluate("""state.securityHistory=[
      {date:'2026-04-15',open:100,high:104,low:99,close:102,adjusted_close:94,volume:300},
      {date:'2026-04-16',open:101,high:108,low:97,close:98,adjusted_close:92,volume:500},
      {date:'2026-04-17',open:100,high:102,low:99,close:100,volume:0},
      {date:'2026-04-18',price:103},
    ];renderSecurityChart();qa.plot.scrollIntoView({block:'center'})""")
    assert evaluate("""['.price-candle.up','.price-candle.down','.price-candle.flat','.single-price','.stock-volume']
        .map(q=>qa.svg().querySelectorAll(q).length)""")==[1,1,1,1,2]
    coords=evaluate("""(()=>{const r=qa.svg().querySelector('[data-security-chart-hitbox]').getBoundingClientRect();
      return {x:r.left+r.width/8,y:r.top+35}})()""")
    command("Input.dispatchMouseEvent",dict(type="mouseMoved",**coords))
    text=evaluate('qa.read()')
    assert all(s in text for s in ['15/04/2026','102','94','300']), text
    evaluate("""state.securityHistory=[{date:'2026-04-15',price:0.0012}];renderSecurityChart()""")
    assert evaluate("!!qa.plot.querySelector('.chart-notice') && !qa.plot.innerHTML.includes('NaN')")
    assert '0.0012' in evaluate('qa.read()')
    assert evaluate("qa.errors")==[]


def test_display_buckets_preserve_price_basis_volume_and_breaks(tmp_path, chromium):
    _, evaluate = ready(tmp_path, chromium, 390, "en")
    result = evaluate("""(()=>{
        state.securityHistory=[
          {date:'2026-04-15',open:100,high:104,low:99,close:102,adjusted_close:101,volume:300},
          {date:'2026-04-16',open:101,high:108,low:97,close:98,adjusted_close:94,volume:500},
          {date:'2026-04-17',price:null},
          {date:'2026-04-18',open:91,high:97,low:87,close:93,volume:0},
          {date:'2026-04-19',open:95,high:98,low:92,close:95,volume:100},
          {date:'2026-04-20',price:103},
          {date:'2026-04-21',open:104,high:111,low:101,close:109},
          {date:'2026-04-22',open:110,high:113,low:104,close:110,volume:200},
        ];
        const points=securityChartPoints();
        const bars=SecurityPlot.buckets(points, 10);
        const line=SecurityPlot.render({width:360,points,showCandles:false,hasVolume:true,maSeries:{},levels:[],currency:'USD'});
        const root=document.createElement('div');
        root.innerHTML=line.html;
        const path=root.querySelector('path[stroke="#5cbaff"]').getAttribute('d');
        return {bars,segments:path.split("M").length-1,averages:movingAverageSeries(points,2).map(p=>p.index)};
    })()""")
    first, zero, single, unknown = result["bars"]
    assert [first[k] for k in ("open","high","low","close","price","volume","count")] == [100,108,97,98,94,800,2]
    assert first["endDate"] == "2026-04-16"
    assert zero["volume"] == 100
    assert single["count"] == 1 and not single["ohlc"]
    assert unknown["volume"] is None
    assert result["segments"] == 2
    assert result["averages"] == [1,3,4,5,6]


@pytest.mark.parametrize('language', ['en', 'he'])
def test_market_cost_values_sign_missing_fx_and_keyboard(tmp_path, chromium, language):
    command, evaluate = ready(tmp_path, chromium, 390, language)
    command("Emulation.setFocusEmulationEnabled", {"enabled": True})
    evaluate("""
      state.baseCurrency='ILS';state.fxRates={};
      qa.compare=()=>{
        $('analyticsBoard').innerHTML=withDashboardToolbar({id:'market_cost'},renderMarketCostBars([
          {holding:{symbol:'MISSING', currency:'ILS', market_value:400, cost_basis:null}},
          {holding:{symbol:'SHORT', currency:'USD', market_value:-800, cost_basis:-1000}},
          {holding:{symbol:'ZERO', currency:'ILS', market_value:0, cost_basis:0}}
        ]));
      };
      qa.compare();
      qa.pair = symbol => document.querySelector('[data-comparison-bar="'+symbol+'"]');
      qa.tip = () => document.querySelector('.comparison-card .profit-chart-tooltip');
      qa.pair('SHORT').focus();
    """)
    assert evaluate("!qa.tip().hidden && qa.tip().innerText.includes(t('Not available'))")
    assert evaluate("qa.tip().innerText.includes(money(-800, 'USD', 2))")
    assert evaluate("qa.pair('SHORT').querySelectorAll('.comparison-bar').length") == 0
    assert evaluate("qa.pair('MISSING').querySelectorAll('.comparison-bar').length") == 1
    assert evaluate("qa.pair('ZERO').querySelector('.cost-bar').height.baseVal.value") == 0
    command("Input.dispatchKeyEvent", {"type":"keyDown","key":"Escape","code":"Escape"})
    assert evaluate("qa.tip().hidden")
    evaluate("state.fxRates={'USD/ILS':3.6};qa.compare();qa.pair('SHORT').focus()")
    assert evaluate("qa.tip().innerText.includes(money(-2880, 'ILS', 2))")
    assert evaluate("qa.tip().innerText.includes(money(-3600, 'ILS', 2))")
    assert evaluate("""(()=>{
      const baseline=document.querySelector('.comparison-card .axis-line').y1.baseVal.value;
      const market=qa.pair('SHORT').querySelector('.market-bar');
      const cost=qa.pair('SHORT').querySelector('.cost-bar');
      return market.y.baseVal.value===baseline && Math.abs(market.height.baseVal.value/cost.height.baseVal.value-.8)<1e-6;
    })()""")
    assert evaluate("qa.errors")==[]


@pytest.mark.parametrize("width,language", [(1440, "en"), (1440, "he"), (390, "en"), (320, "he")])
def test_large_chart_dialog_shares_controls_and_restores_inline(tmp_path, chromium, width, language):
    command, evaluate = ready(tmp_path, chromium, width, language)
    evaluate(OPEN_CHART)
    evaluate("""
qa.settleChart=()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true)))));
qa.dialog=$('expandedChart');qa.opener=$('expandSecurityChart');
qa.opener.scrollIntoView({block:'center'});qa.opener.focus();qa.settleChart();
""")
    evaluate("""
qa.inlineHeight=qa.svg().clientHeight;qa.originalPlot=qa.plot;
qa.opener.click();qa.settleChart();
""")
    assert evaluate("qa.dialog.matches(':modal') && qa.dialog.contains(qa.plot) && qa.dialog.contains(document.activeElement)")
    assert evaluate("document.querySelectorAll('#securityDetailChart').length===1 && $('expandedChartSymbol').textContent==='EXAMPLE'")
    assert evaluate("qa.dialog.scrollWidth<=qa.dialog.clientWidth+1 && qa.svg().clientWidth>innerWidth*.9")
    assert evaluate("qa.svg().clientHeight>qa.inlineHeight && qa.svg().clientHeight>=innerHeight*.5")
    assert evaluate("$('toggleChartControls').getAttribute('aria-expanded')") == ('false' if width < 760 else 'true')
    assert evaluate("$('toggleChartControls').innerText.trim()") == ('פקדי התרשים' if language=='he' else 'Chart controls')
    assert evaluate("qa.dialog.querySelectorAll('[data-security-chart-period], [data-security-chart-mode], .security-sr-toggle, .security-ma-toggle, [data-security-chart-zoom], #securityChartStartDate, #retrySecurityHistory').length") == 24
    (tmp_path / f'expanded-{width}-{language}.png').write_bytes(
        base64.b64decode(command('Page.captureScreenshot', {'format':'png'})['data']))
    evaluate("""
if ($('toggleChartControls').getAttribute('aria-expanded')==='false') $('toggleChartControls').click();
qa.dialog.querySelector('[data-security-chart-mode=line]').click();
qa.dialog.querySelector('.security-ma-toggle[value="15"]').click();
qa.dialog.querySelector('[data-security-chart-zoom=in]').click();
qa.zoom=JSON.stringify(state.securityChartZoom);qa.settleChart()
""")
    assert evaluate("qa.dialog.querySelector('.security-chart-controls').checkVisibility() && qa.dialog.scrollWidth<=qa.dialog.clientWidth+1")
    assert evaluate("state.securityChartMode==='line' && state.securityChartMaWindows.includes('15') && !!state.securityChartZoom")
    evaluate("$('closeExpandedChart').click();qa.settleChart()")
    assert evaluate("!qa.dialog.open && !$('securityDetailModal').hidden && document.activeElement===qa.opener")
    assert evaluate("qa.originalPlot===$('securityDetailChart') && !qa.dialog.contains(qa.plot) && JSON.stringify(state.securityChartZoom)===qa.zoom")
    assert evaluate("qa.svg().clientHeight===qa.inlineHeight && document.querySelector('.security-ma-toggle[value=\"15\"]').checked")
    evaluate("qa.opener.click();qa.svg().focus()")
    def escape():
        for action in ('keyDown','keyUp'):
            command('Input.dispatchKeyEvent',dict(type=action,key='Escape',code='Escape',windowsVirtualKeyCode=27))
        evaluate("qa.settleChart()")
    escape()
    assert evaluate("qa.dialog.open && state.securityChartZoom===null")
    escape()
    assert evaluate("!qa.dialog.open && !$('securityDetailModal').hidden && document.activeElement===qa.opener")
    evaluate("qa.opener.click();closeModal($('securityDetailModal'));qa.settleChart()")
    assert evaluate("!qa.dialog.open && !qa.dialog.contains(qa.plot) && $('securityDetailModal').hidden")
    assert evaluate('qa.errors') == []


@pytest.mark.parametrize("width,language", [(1440,"en"), (390,"he")])
def test_price_levels_use_matching_basis_and_stay_fixed_when_zooming(tmp_path, chromium, width, language):
    import json
    from datetime import date, timedelta
    from app.main import _security_history_response
    from app.models import Ohlcv

    data = [Ohlcv(date.today()-timedelta(days=29-i), 100, 100, 100, 100, 50, 100) for i in range(30)]
    data[4].low, data[4].close, data[4].adjusted_close = 96, 98, 49
    data[9].high, data[9].close, data[9].adjusted_close = 104, 102, 51
    report = _security_history_response("EXAMPLE", "NASDAQ", "1y", "test", data)
    command, evaluate = ready(tmp_path, chromium, width, language)
    evaluate(OPEN_CHART)
    evaluate("state.securityHistoryMeta=" + json.dumps(report) + """;
      state.securityHistory=state.securityHistoryMeta.points;
      state.securityChartMaWindows=[];
      qa.levels=()=>[...qa.plot.querySelectorAll('.level-support bdi,.level-resistance bdi')].map(n=>+n.textContent);
      qa.mode=mode=>{state.securityChartMode=mode;renderSecurityChart();return qa.levels()};
      qa.valid=()=>{const svg=qa.svg(), guide=style=>svg.querySelector('path[stroke-dasharray="'+style+'"]');
        return guide('6 5').getBBox().y > guide('2 4').getBBox().y && qa.plot.scrollWidth<=qa.plot.clientWidth+1};
    """)
    assert evaluate("qa.mode('line')") == [49,51]
    assert evaluate("qa.valid()")
    assert evaluate("qa.svg().querySelectorAll('path[transform]').length") == 2
    assert evaluate("qa.mode('candles')") == [96,104]
    assert evaluate("qa.valid()")
    assert evaluate("setSecurityChartZoom(11,21,30);qa.levels()") == [96,104]
    assert evaluate("qa.svg().querySelectorAll('path[transform]').length") == 0
    assert evaluate("state.securityHistoryMeta.has_candles=false;qa.mode('candles')") == [49,51]
    assert evaluate("""state.securityHistoryMeta.line_support_resistance['1y'].resistance_levels=[];
      qa.mode('line')""") == [49]
    assert evaluate("""state.securityHistoryMeta.line_support_resistance['1y'].support_levels[0].price=60;
      qa.mode('line')""") == []
    assert evaluate("""technicalsCell({state:'ok',support:null,resistance:null},{state:'ok',value:5},'USD','30')
      .includes(t('Not available'))""")
    assert evaluate("""portfolioTechnicalMatch({support_resistance:{'1y':{state:'ok',resistance:null,
        previous_resistance:{price:100},previous_price:99,current_price:101}}},
        {technicalLevel:'resistance',technicalDistancePct:1,technicalDirection:'cross_up'})""")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("width,language", [(1440, "en"), (390, "he")])
def test_five_year_button_changes_dates_and_checkbox_only_changes_guides(tmp_path, chromium, width, language):
    from test_account_cash_update_qa import browser_wait, enter

    command, evaluate = ready(tmp_path, chromium, width, language)
    evaluate(OPEN_CHART)
    evaluate("""
      reportCalendarToday=()=>'2026-12-24';
      state.securityChartMode='line';
      qa.period=p=>document.querySelector('[data-security-chart-period="'+p+'"]');
      qa.range=()=>$('securityChartZoomStatus').textContent;
      qa.limited=false;
      api=async path=>{
        if(!path.startsWith('/api/security/history?'))return {items:[]};
        qa.params=Object.fromEntries(new URL(path,'https://example.test').searchParams);
        const from=qa.limited?'2026-09-10':qa.params.date_from;
        const points=qa.makeBars((Date.parse('2026-12-24')-Date.parse(from))/86400000+1)
          .map((p,i)=>({...p,date:new Date(Date.parse(from)+i*86400000).toISOString().slice(0,10)}));
        const coverage={limited:qa.limited,count:points.length,first:from,last:points.at(-1).date};
        const level={state:'ok',support:{date:points[4].date,price:points[4].adjusted_close,touches:3}};
        return {points,coverage,level_coverage:{'5y':coverage},line_support_resistance:{'1y':level,'5y':level}};
      };
      qa.period('1y').click();
    """)
    browser_wait(evaluate, "state.securityDetailLoad.history==='ready'")
    assert evaluate("qa.params.date_from") == '2025-12-24'
    evaluate("qa.period('5y').focus()")
    enter(command)
    browser_wait(evaluate, "qa.params.period==='5y' && state.securityDetailLoad.history==='ready'")
    assert evaluate("qa.params.date_from") == "2021-12-24"
    assert evaluate("qa.params.level_periods") == "5y"
    assert evaluate("document.activeElement===qa.period('5y') && qa.period('5y').getAttribute('aria-pressed')==='true'")
    assert evaluate("state.securityHistory.length") == 1827
    assert "24/12/2021" in evaluate("qa.range()")
    evaluate("""qa.period('1y').click()""")
    browser_wait(evaluate, "qa.params.period==='1y' && state.securityDetailLoad.history==='ready'")
    evaluate("""setSecurityChartZoom(20,60,366);document.querySelector('.security-sr-toggle[value="5y"]').click()""")
    browser_wait(evaluate, "qa.params.level_periods==='5y,1y' && state.securityDetailLoad.history==='ready'")
    assert evaluate("[qa.params.date_from,state.securityChartZoom.start,state.securityChartZoom.end]") == ['2025-12-24',20,60]
    evaluate("qa.limited=true;qa.period('5y').click()")
    browser_wait(evaluate, "qa.params.period==='5y' && state.securityDetailLoad.history==='ready'")
    assert "10/09/2026" in evaluate("qa.range()")
    assert evaluate("qa.params.level_periods") == "5y,1y"
    assert evaluate("!$('retrySecurityHistory').hidden && state.securityChartZoom===null")
    assert ("רק חלק" if language == "he" else "Only part") in evaluate("$('securityChartStatus').textContent")
    assert ("היסטוריה חלקית" if language == "he" else "Limited history") in evaluate("qa.plot.innerText")
    assert evaluate("qa.plot.scrollWidth<=qa.plot.clientWidth+1")
    evaluate("qa.plot.scrollIntoView({block:'center'})")
    (tmp_path / f"range-{language}.png").write_bytes(
        base64.b64decode(command("Page.captureScreenshot", {"format":"png"})["data"]))
    evaluate("qa.limited=false;$('retrySecurityHistory').click()")
    browser_wait(evaluate, "state.securityDetailLoad.history==='ready' && $('retrySecurityHistory').hidden")
    assert "24/12/2021" in evaluate("qa.range()")
    evaluate("""const input=$('securityChartStartDate');input.value='08/01/2020';
        input.dispatchEvent(new Event('change',{bubbles:true}))""")
    assert evaluate("qa.params.date_from") == '2020-01-08'
    assert evaluate("""!document.querySelector('[data-security-chart-period][aria-pressed="true"]')""")
    assert evaluate("reportCalendarToday=()=>'2024-02-29';startDateForPeriod('5y')") == '2019-02-28'
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("width,language", [(1440,"en"), (320,"he")])
def test_multiple_guides_precise_labels_evidence_zoom_and_overlap(tmp_path, chromium, width, language):
    import json
    from datetime import date, timedelta
    from app.main import _security_history_response
    from app.models import Ohlcv
    from test_account_cash_update_qa import enter

    values = [12.60] * 60
    for i, v in enumerate([12.59, 11.25, 9.30, 12.61, 14.50, 16.35, 11.25, 14.50]):
        values[3+i*5] = v
    data = [Ohlcv(date.today()-timedelta(days=59-i), v, v+.01, v-.01, v, v, 100)
            for i,v in enumerate(values)]
    report = _security_history_response("EXAMPLE", "NASDAQ", "1y", "test", data)
    command, evaluate = ready(tmp_path, chromium, width, language)
    evaluate(OPEN_CHART)
    evaluate("state.securityHistoryMeta=" + json.dumps(report) + """;
      state.securityHistory=state.securityHistoryMeta.points;
      state.securityChartMode='line';state.securityChartMaWindows=[];
      state.securityChartLevelPeriods=['5y','1y']; renderSecurityChart();
      qa.guides=()=>[...qa.svg().querySelectorAll('.stock-guide')];
      qa.prices=()=>qa.guides().map(g=>+g.dataset.price);
      qa.tags=()=>[...qa.svg().querySelectorAll('.stock-level-tag rect')].map(r=>r.getBoundingClientRect());
      qa.legend=()=>qa.plot.querySelector('.stock-levels');
    """)
    assert evaluate("qa.prices()") == [16.35,14.50,12.61,12.59,11.25,9.30]
    assert evaluate("qa.tags().length") == (6 if width > 640 else 0)
    assert evaluate("qa.tags().every((r,i,a)=>!i || a[i-1].bottom<=r.top)")
    assert evaluate("""qa.guides().every(g=>{
        const guide=g.querySelector('path'), anchor=g.querySelector('path[transform]');
        return anchor && Math.abs(guide.getBBox().y-anchor.transform.baseVal.getItem(0).matrix.f)<.01;
    })""")
    evaluate("qa.legend().querySelector('summary').focus()")
    enter(command)
    assert evaluate("qa.legend().open && qa.legend().querySelectorAll('.level-evidence>div').length===12")
    assert evaluate("renderSecurityChart();document.activeElement === qa.legend().querySelector('summary')")
    assert evaluate("qa.plot.scrollWidth<=qa.plot.clientWidth+1")
    assert ('נגיעות' if language=='he' else 'Touches') in evaluate("qa.legend().innerText")
    assert evaluate("setSecurityChartZoom(45,59,60);qa.prices()") == []
    assert evaluate("qa.legend().open && qa.legend().querySelectorAll('summary .outside').length===6")
    assert evaluate("resetSecurityChartZoom();state.securityChartMode='candles';renderSecurityChart();qa.prices()") == pytest.approx(
        [16.36,14.51,12.62,12.58,11.24,9.29])
    assert evaluate("qa.errors") == []


def test_multi_period_guides_keep_interior_levels_and_separate_overlapping_counts(tmp_path, chromium):
    _, evaluate = ready(tmp_path, chromium, 1440, "en")
    evaluate(OPEN_CHART)
    evaluate("""
      state.securityChartMode='line'; state.securityChartLevelPeriods=['1y','5y'];
      state.securityHistory=[9.30,11.25,12.45,12.59,12.72,12.95,14.50,16.35,12.5,12.60]
        .map((price,i)=>({price,date:'2026-10-'+(10+i)}));
      const group=(prices)=>prices.map(price=>({...state.securityHistory.find(p=>p.price===price),touches:4}));
      state.securityHistoryMeta={line_support_resistance:{
        '1y':{state:'ok',support_levels:group([12.45,11.25,9.30]),resistance_levels:group([12.95,14.50,16.35])},
        '5y':{state:'ok',support_levels:group([12.59,11.25,9.30]),resistance_levels:group([12.72,14.50,16.35])}
      }};
      renderSecurityChart();
    """)
    assert evaluate("[...qa.svg().querySelectorAll('.stock-guide')].map(g=>+g.dataset.price)") == [
        16.35,14.50,12.72,12.59,11.25,9.30]
    assert evaluate("qa.plot.querySelectorAll('.level-evidence>div').length") == 10
    assert evaluate("qa.plot.querySelector('.level-evidence').textContent.includes('Touches 8')") is False
    evaluate("""state.securityChartLevelPeriods=[];renderSecurityChart()""")
    assert evaluate("!qa.plot.querySelector('.stock-levels,.stock-guide')")
    assert evaluate("qa.errors") == []


def test_zoom_to_local_prices_preserves_candle_basis(tmp_path, chromium):
    import json
    from datetime import date, timedelta
    from app.main import _security_history_response
    from app.models import Ohlcv

    closes = [100,100,98,100,100,102,100,100,90,100,100,110,100,100,80,100,100,120,100,100]
    data = []
    for i, close in enumerate(closes):
        day = date.today() - timedelta(days=len(closes)-i-1)
        data.append(Ohlcv(day,close,close,close,close,close,0) if i < 10 else
                    Ohlcv(day,close*2,close*2+1,close*2-2,close*2,close,100))
    report = _security_history_response("EXAMPLE", "NASDAQ", "1y", "test", data)
    _, evaluate = ready(tmp_path, chromium, 1440, "en")
    evaluate(OPEN_CHART)
    evaluate("state.securityHistoryMeta=" + json.dumps(report) + """;
      state.securityHistory=state.securityHistoryMeta.points;
      state.securityChartMaWindows=[];
      renderSecurityChart();
      qa.prices=()=>[...qa.plot.querySelectorAll('.stock-levels summary bdi')].map(n=>+n.textContent);
    """)
    assert evaluate("qa.prices()") == [158,98,90,221,241]
    assert evaluate("setSecurityChartZoom(0,9,20);qa.prices()") == [158,98,90,221,241]
    assert evaluate("qa.svg().querySelectorAll('.single-price').length") == 10
    assert evaluate("qa.svg().querySelectorAll('.stock-guide').length") == 2
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("width,language", [(1440, "en"), (700, "en"), (390, "he"), (320, "he"), (320, "en")])
def test_strength_is_visible_and_more_levels_are_optional(tmp_path, chromium, width, language):
    import json
    from datetime import date, timedelta
    from app.main import _security_history_response
    from app.models import Ohlcv
    from test_account_cash_update_qa import enter

    prices = [100]*25
    for index, value in [(3,86),(7,114),(11,91),(15,110),(19,93),(22,108)]:
        prices[index] = value
    prices += [100,99,97,95,97,99,100,101,103,105,103,101,100,100,99,100]*4
    prices += [100,100,99.25,100,100,100,100.75,100,100,100,100,100]*3
    data = [Ohlcv(date.today()-timedelta(days=len(prices)-1-i),v,v,v,v,v,100) for i,v in enumerate(prices)]
    report = _security_history_response("DEMO", "NASDAQ", "1y", "test", data)
    command, evaluate = ready(tmp_path, chromium, width, language)
    command("Emulation.setDeviceMetricsOverride", {
        "width": width, "height": 530 if width == 700 else 900, "deviceScaleFactor": 1, "mobile": width < 640,
    })
    evaluate(OPEN_CHART)
    evaluate("state.securityHistoryMeta=" + json.dumps(report) + """;
      state.securityHistory=state.securityHistoryMeta.points;
      state.securityChartMode='line';state.securityChartMaWindows=['30'];
      state.securityChartLevelPeriods=['1y','5y'];renderSecurityChart();
      qa.extra=()=>qa.plot.querySelector('[data-more-levels]');
      qa.strengths=()=>[...qa.svg().querySelectorAll('.stock-guide')].map(g=>[+g.dataset.price,g.dataset.strength]);
      qa.leg=()=>qa.plot.querySelector('.stock-levels summary');
      $('expandSecurityChart').click();
      new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done(true))));
    """)
    expected = [[114,"unproven"],[105,"strong"],[100.75,"weak"],[99,"weak"],[95,"strong"],[86,"unproven"]]
    assert evaluate("""(() => {
        const close = $('closeExpandedChart').getBoundingClientRect();
        return close.left >= 0 && close.right <= visualViewport.width + 1;
    })()""")
    assert evaluate("qa.strengths()") == expected
    legend = evaluate("qa.leg().innerText")
    for label in (["חזקה","חלשה","לא מוכחת"] if language == "he" else ["Strong","Weak","Unproven"]):
        assert label in legend
    assert evaluate("""[...qa.svg().querySelectorAll('[data-strength=strong]')].every(g=>
      +g.querySelector('path').getAttribute('stroke-width')>2)""")
    evaluate("qa.extra().focus()")
    enter(command)
    assert evaluate("qa.strengths().length") == 10
    assert evaluate("document.activeElement===qa.extra() && qa.plot.scrollWidth<=qa.plot.clientWidth+1")
    assert evaluate("""[...qa.svg().querySelectorAll('.stock-level-tag rect')].map(r=>r.getBoundingClientRect())
        .every((r,i,a)=>r.top>=qa.svg().getBoundingClientRect().top && (!i||r.top>=a[i-1].bottom))""")
    if width >= 700:
        assert evaluate("qa.svg().querySelectorAll('.stock-level-tag rect').length") == 10
    (tmp_path / f"strength-{width}-{language}.png").write_bytes(
        base64.b64decode(command('Page.captureScreenshot', {'format':'png'})['data']))
    enter(command)
    assert evaluate("qa.strengths()") == expected
    evaluate("qa.leg().click()")
    assert "4 / 4" in evaluate("qa.plot.querySelector('.level-evidence').innerText")
    assert "8 / 8" not in evaluate("qa.plot.querySelector('.level-evidence').innerText")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("price,expected", [(99, "weak"), (95, "tested")])
def test_strength_merge_keeps_rated_period_over_unproven(tmp_path, chromium, price, expected):
    import json
    from datetime import date, timedelta
    from app.main import _security_history_response
    from app.models import Ohlcv

    values = [100] * 60
    values[5] = values[10] = price
    values[40] = price + 0.7
    rows = [Ohlcv(date.today() - timedelta(days=59-i), v, v, v, v, v, 0) for i, v in enumerate(values)]
    report = _security_history_response("DEMO", "NASDAQ", "1y", "test", rows)
    _, evaluate = ready(tmp_path, chromium, 1366, "en")
    evaluate(OPEN_CHART)
    evaluate("state.securityHistoryMeta=" + json.dumps(report) + """;
      state.securityHistory=state.securityHistoryMeta.points;
      state.securityChartMode='line';
      state.securityChartLevelPeriods=['1m','1y'];
      renderSecurityChart();
      qa.levels=qa.plot.querySelector('.stock-levels');
      qa.levels.open=true;
    """)
    assert evaluate("""[...qa.svg().querySelectorAll('.stock-guide')].map(g=>
        [+g.dataset.price,g.dataset.strength])""") == [[price, expected]]
    assert expected.capitalize() in evaluate("qa.levels.querySelector('summary').innerText")
    assert "Unproven" in evaluate("qa.levels.querySelector('.level-evidence').innerText")
    assert evaluate("qa.errors") == []
