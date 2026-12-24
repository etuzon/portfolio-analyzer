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
    data[4].low = 96
    data[9].high = 104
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
    assert evaluate("qa.mode('line')") == [48,52]
    assert evaluate("qa.valid()")
    assert evaluate("qa.mode('candles')") == [96,104]
    assert evaluate("qa.valid()")
    assert evaluate("setSecurityChartZoom(11,21,30);qa.levels()") == [96,104]
    assert evaluate("qa.svg().querySelectorAll('path[transform]').length") == 0
    assert evaluate("state.securityHistoryMeta.has_candles=false;qa.mode('candles')") == [48,52]
    assert evaluate("""state.securityHistoryMeta.support_resistance['1y'].resistance=null;
      qa.mode('line')""") == [48]
    assert evaluate("""state.securityHistoryMeta.support_resistance['1y'].support.price=60;
      qa.mode('line')""") == []
    assert evaluate("""technicalsCell({state:'ok',support:null,resistance:null},{state:'ok',value:5},'USD','30')
      .includes(t('Not available'))""")
    assert evaluate("""portfolioTechnicalMatch({support_resistance:{'1y':{state:'ok',resistance:null,
        previous_resistance:{price:100},previous_price:99,current_price:101}}},
        {technicalLevel:'resistance',technicalDistancePct:1,technicalDirection:'cross_up'})""")
    assert evaluate("qa.errors") == []
