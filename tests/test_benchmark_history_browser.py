"""Benchmark history preview and draft-only copying in the actual dashboard dialog."""
import base64
from datetime import date, timedelta
import json

import pytest

from app.benchmark_data import benchmark_comparison
from test_account_cash_update_qa import browser_wait, cash_browser_document, chromium, enter
from test_benchmark_api import Store, index, ledger_flow, portfolio, save_index_inputs, save_portfolio_inputs


@pytest.mark.parametrize("width,language", [(390, "he"), (1440, "en")])
def test_benchmark_history_preview_and_copy(tmp_path, chromium, width, language):
    command, evaluate = chromium
    store = Store()
    store.transactions = [
        ledger_flow("2024-01-15", -25, source="cash_adjustment", comments='{"target_cash":75}'),
        ledger_flow("2024-02-01", 52),
        ledger_flow("2024-01-16", 5, account_db_id="b", source="cash_adjustment", comments="{}"),
    ]
    store.snapshots.extend([
        {"account_db_id": "a", "snapshot_date": "2024-02-01", "value": 152},
        {"account_db_id": "b", "snapshot_date": "2024-12-31", "value": 205},
    ])
    responses = {key: benchmark_comparison(store, key) for key in ["", "a", "b"]}
    page = cash_browser_document(tmp_path, language)
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 850, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate("qa.responses=" + json.dumps(responses))
    evaluate("""
        api=async(path,options={})=>{
          if(options.method && options.method!=='GET') qa.posts.push(path);
          const query=new URL(path,'https://localhost').searchParams;
          return structuredClone(qa.responses[query.get('account_id') || '']);
        };
        qa.chooseAccount=value=>{
          $('benchmarkAccount').value=value;
          $('benchmarkAccount').dispatchEvent(new Event('change',{bubbles:true}));
        };
        openModal('benchmarkModal');
    """)
    browser_wait(evaluate, "!!$('benchmarkUseSuggestions')")
    assert evaluate("[$('benchmarkFrom').value,$('benchmarkTo').value]") == ["01/01/2024", "31/12/2024"]
    assert evaluate("document.querySelector('.benchmark-facts').innerText.includes('300.00')")
    headings = "Array.from(document.querySelectorAll('.benchmark-kpi h3'), e=>e.innerText)"
    returns = "Array.from(document.querySelectorAll('.benchmark-kpi strong'), e=>e.innerText)"
    estimate = "(אומדן)" if language == "he" else "(estimate)"
    unavailable = "לא זמין" if language == "he" else "Unavailable"
    # Combined history has no valuation for account B on the deposit date.
    assert [estimate in heading for heading in evaluate(headings)] == [True, False]
    assert evaluate(returns)[1] == unavailable
    assert ("חסר שווי בתאריך" if language == "he" else "A valuation is missing") in evaluate(
        "document.querySelectorAll('.benchmark-kpi')[1].innerText")
    evaluate("qa.chooseAccount('a')")
    browser_wait(evaluate, "document.querySelector('.benchmark-facts')?.innerText.includes('110.00')")
    label = "יתרות חשבון שמורות" if language == "he" else "Saved account balances"
    assert evaluate("document.querySelector('.benchmark-facts small').innerText") == label
    cash_label = ("תנועות מזומן מסווגות בלבד" if language == "he"
                  else "Classified cash flows only")
    assert evaluate("document.querySelector('.benchmark-facts span:nth-child(3) small').innerText") == cash_label
    assert evaluate("document.querySelector('.benchmark-facts span:nth-child(3) bdi').innerText.includes('52.00')")
    assert all(estimate in heading for heading in evaluate(headings))
    assert all("%" in value for value in evaluate(returns))
    assert "-27.63%" in evaluate(returns)[1]
    assert evaluate("!$('benchmarkComplete').checked && !$('benchmarkInputs').open")
    gain_label = "רווח השקעה משוער" if language == "he" else "Estimated investment gain"
    gain_field = "document.querySelector('.benchmark-facts span:nth-child(4)')"
    assert evaluate(gain_field + ".innerText").startswith(gain_label)
    assert evaluate(gain_field + ".querySelector('bdi').innerText.replace(/[^0-9.-]/g,'')") == "-42.00"
    assert evaluate(gain_field + ".getBoundingClientRect().right <= innerWidth")
    assert evaluate(gain_field + ".getBoundingClientRect().left >= 0")
    assert evaluate("!$('benchmarkAdvanced').open && !$('benchmarkValues').checkVisibility()")
    assert evaluate("$('benchmarkAdvancedTitle').innerText") == ("הגדרות מתקדמות" if language=="he" else "Advanced settings")
    evaluate("$('benchmarkAdvancedTitle').focus()")
    enter(command)
    browser_wait(evaluate, "$('benchmarkAdvanced').open")
    evaluate("""
        $('benchmarkInputs').querySelector('summary').click();
        $('benchmarkComplete').checked=true;
        $('benchmarkUseSuggestions').focus();
    """)
    enter(command)
    browser_wait(evaluate, "$('benchmarkValues').value.includes('31/12/2024,110')")
    assert evaluate("$('benchmarkSource').value") == label
    assert evaluate("!$('benchmarkComplete').checked && $('benchmarkInputs').open")
    assert evaluate("document.activeElement.id") == "benchmarkUseSuggestions"
    assert evaluate("$('benchmarkCopyStatus').textContent.includes(" + json.dumps(
        "הצעות השווי הועתקו" if language == "he" else "Balance suggestions copied") + ")")
    assert evaluate("""['benchmarkCopyStatus','benchmarkValues'].every(id=>{
        const r=$(id).getBoundingClientRect();return r.top>=0 && r.top<innerHeight-40;
    })""")
    assert evaluate("""['benchmarkFrom','benchmarkTo','benchmarkValues','benchmarkUseSuggestions'].every(id=>{
        const r=$(id).getBoundingClientRect();return r.width>0 && r.left>=-1 && r.right<=innerWidth+1;
    })""")
    evaluate("qa.chooseAccount('b')")
    browser_wait(evaluate, "!!$('benchmarkValues')")
    assert evaluate("$('benchmarkValues').value.trim()") == "date,value"
    no_flows = ("לא נמצאו תנועות מזומן חיצוניות מסווגות בתקופה זו." if language == "he"
                else "No classified external cash flows are recorded for this period.")
    assert evaluate("document.querySelector('.benchmark-facts span:nth-child(3) small').innerText") == no_flows
    assert evaluate(gain_field + ".querySelector('bdi').innerText") == ("לא זמין" if language == "he" else "Unavailable")
    assert gain_label not in evaluate(gain_field + ".innerText")
    assert evaluate(returns) == [unavailable, unavailable]
    assert all(estimate not in heading for heading in evaluate(headings))
    evaluate("qa.chooseAccount('a')")
    browser_wait(evaluate, "$('benchmarkValues')?.value.includes('01/01/2024,100')")
    evaluate("""
        $('benchmarkFrom').value='01/08/2024';
        $('benchmarkFrom').dispatchEvent(new Event('input',{bubbles:true}));
        $('benchmarkAutoDates').click();
    """)
    browser_wait(evaluate, "$('benchmarkFrom').value==='01/01/2024' && !!$('benchmarkValues')")
    assert evaluate("$('benchmarkValues').value.includes('31/12/2024,110')")
    assert evaluate("document.querySelector('.benchmark-facts span:nth-child(3) bdi').innerText.includes('52.00')")
    assert evaluate(gain_field + ".innerText").startswith(gain_label)
    assert all(estimate in heading for heading in evaluate(headings))
    assert evaluate("qa.posts") == []
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("width,language", [(390, "he"), (1440, "en")])
def test_automatic_index_chart_date_change_and_market_retry(tmp_path, chromium, width, language):

    command, evaluate = chromium
    store = Store()
    store.accounts = [{**store.accounts[0], "account_id": "Example"}]
    store.snapshots.append({"account_db_id": "a", "snapshot_date": "2024-05-01", "value": 160})
    store.transactions = [ledger_flow("2024-05-01", 50)]
    store.snapshots[2]["value"] = 176
    local = benchmark_comparison(store)
    local["market_data_missing"] = True
    save_index_inputs(store, {"benchmark_id": "sp500", **index(levels=[
        {"date": "2024-01-01", "level": 100}, {"date": "2024-05-01", "level": 100},
        {"date": "2024-12-31", "level": 110}])})
    ready = benchmark_comparison(store)
    page = cash_browser_document(tmp_path, language)
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 850, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate("qa.local=" + json.dumps(local) + ";qa.complete=" + json.dumps(ready))
    evaluate("""
      qa.reads=[];api=async(path,options={})=>{
        if(options.method && options.method!=='GET') qa.posts.push(path);
        qa.reads.push(path);
        if(path.includes("backfill=true"))return new Promise((resolve,reject)=>{qa.finish=resolve;qa.fail=reject;});
        return structuredClone(qa.local);
      };
      openModal('benchmarkModal');
    """)
    browser_wait(evaluate, "!!qa.fail")
    assert evaluate("!$('benchmarkAdvanced').open && !!$('benchmarkGrowthPlot') && !$('benchmarkReload').checkVisibility()")
    assert evaluate("document.querySelectorAll('.benchmark-kpi strong')[1].innerText") == "21%"
    evaluate("qa.fail(new Error('internal error detail'))")
    browser_wait(evaluate, "!!$('benchmarkRetry')")
    assert evaluate("!$('benchmarkStatus').innerText.includes('internal error detail')")
    evaluate("$('benchmarkRetry').click()")
    browser_wait(evaluate, "qa.reads.length===4")
    evaluate("qa.finish(qa.complete)")
    browser_wait(evaluate, "!!$('benchmarkObservations')")
    assert evaluate("document.querySelectorAll('.benchmark-peer b')[1].innerText") == "10%"
    assert evaluate("Array.from(document.querySelectorAll('.benchmark-facts [data-gain] b'),n=>n.innerText.replace(/[^.0-9-]/g,''))") == ["26.00", "15.00", "11.00"]
    assert evaluate("JSON.parse(document.querySelector('#benchmarkContent portfolio-plot').dataset.plot).series[1].values[2]") == pytest.approx(110)
    assert evaluate("$('benchmarkContent').scrollWidth<=$('benchmarkContent').clientWidth+1")
    assert evaluate("$('benchmarkAdvanced').contains($('benchmarkReload')) && $('benchmarkAdvanced').contains($('benchmarkIndexForm')) && !$('benchmarkAdvanced').open")
    (tmp_path / "comparison.png").write_bytes(base64.b64decode(command("Page.captureScreenshot", {"format":"png"})["data"]))
    assert evaluate("""['benchmarkValuesTable','benchmarkObservations'].every(id=>{
      $(id).open=true;
      const box=$(id).querySelector('.table-wrap');
      return box.querySelectorAll('tbody tr').length===3 && box.scrollHeight===box.clientHeight
        && box.clientHeight<=box.querySelector('table').offsetHeight+1;
    })""")
    evaluate("""
      qa.changeDate=(value)=>{
        const d=$('benchmarkFrom'); d.value=value;
        for(const type of ['input','change'])d.dispatchEvent(new Event(type,{bubbles:true}));
      };
      qa.changeDate('01/01/2025');
    """)
    assert evaluate("qa.reads.length===4 && $('benchmarkFrom').getAttribute('aria-invalid')==='true'")
    evaluate("qa.local=qa.complete;qa.changeDate('01/02/2024')")
    browser_wait(evaluate, "qa.reads.length===5 && qa.reads[4].includes('date_from=2024-02-01')")
    evaluate("$('benchmarkAutoDates').click()")
    browser_wait(evaluate, "qa.reads.length===6 && !qa.reads[5].includes('date_from')")
    assert evaluate("qa.posts") == []
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("width,language", [(390, "he"), (1440, "en")])
def test_benchmark_detail_tables_scroll_independently(tmp_path, chromium, width, language):
    command, evaluate = chromium
    store = Store()
    store.accounts = store.accounts[:1]
    days = [(date(2024, 1, 1) + timedelta(days=i)).isoformat() for i in range(60)]
    store.snapshots = [{"account_db_id": "a", "snapshot_date": day, "value": 100 + 2*i}
                       for i, day in enumerate(days)]
    store.transactions = [ledger_flow(day, 1) for day in days[1:]]
    levels = [{"date": day, "level": 100 + i} for i, day in enumerate(days)]
    save_index_inputs(store, {"benchmark_id": "sp500", **index(levels=levels)})
    page = cash_browser_document(tmp_path, language)
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 850, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate("qa.response=" + json.dumps(benchmark_comparison(store)))
    evaluate("api=async()=>structuredClone(qa.response);openModal('benchmarkModal')")
    browser_wait(evaluate, "!!$('benchmarkValuesTable') && !!$('benchmarkObservations')")
    evaluate("""
      qa.dialog=$('benchmarkModal').querySelector('.modal-card');
      qa.tables=['benchmarkValuesTable','benchmarkObservations'].map(id=>{
        $(id).querySelector('summary').click();
        return $(id).querySelector('.table-wrap');
      });
    """)
    for i in range(2):
        evaluate(f"qa.box=qa.tables[{i}];qa.other=qa.tables[{1-i}]")
        evaluate("""
          qa.box.scrollIntoView({block:'center'});
          qa.box.focus({preventScroll:true});
          qa.before=[qa.dialog.scrollTop,qa.other.scrollTop];
        """)
        assert evaluate("""document.activeElement===qa.box && qa.box.querySelectorAll('tbody tr').length===60
          && qa.box.scrollHeight>qa.box.clientHeight && qa.box.clientHeight<=340""")
        assert evaluate("qa.box.scrollWidth>qa.box.clientWidth") == (width == 390)
        for event in ["keyDown", "keyUp"]:
            command("Input.dispatchKeyEvent", {"type": event, "key": "End", "code": "End", "windowsVirtualKeyCode": 35})
        browser_wait(evaluate, "qa.box.scrollTop+qa.box.clientHeight>=qa.box.scrollHeight-1")
        assert evaluate("""qa.dialog.scrollTop===qa.before[0] && qa.other.scrollTop===qa.before[1]
          && Array.from(qa.box.querySelectorAll('th')).every(th=>
            Math.abs(th.getBoundingClientRect().top-qa.box.getBoundingClientRect().top)<3)""")
    assert evaluate("qa.dialog.scrollWidth<=qa.dialog.clientWidth+1")
    evaluate("""
      qa.tables[0].scrollTop=172;
      qa.tables[1].scrollTop=387;
      qa.tables[1].scrollLeft=document.dir==='rtl' ? -60 : 60;
      qa.positions=()=>Array.from(document.querySelectorAll('.benchmark-history .table-wrap'),
        box=>[box.scrollTop,box.scrollLeft,document.activeElement===box]);
      qa.positionsBefore=qa.positions();
      renderBenchmarkComparison();
    """)
    assert evaluate("qa.positions()") == evaluate("qa.positionsBefore")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("width,language", [(390, "he"), (1440, "en")])
def test_benchmark_return_card_info_and_prior_readings(tmp_path, chromium, width, language):
    command, evaluate = chromium
    store = Store()
    store.accounts = store.accounts[:1]
    store.snapshots = []
    years = ["2021-01-01", "2022-01-01", "2023-01-01"]
    save_portfolio_inputs(store, portfolio(valuations=[
        {"date": day, "value": value} for day, value in zip(years, [100, 110, 121])]))
    save_index_inputs(store, {"benchmark_id": "sp500", **index(levels=[
        {"date": day, "level": value} for day, value in zip(years, [100, 100, 95])])})
    page = cash_browser_document(tmp_path, language)
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 850, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate("qa.response=" + json.dumps(benchmark_comparison(store)))
    evaluate("""
      qa.reads=0;
      api=async()=>{qa.reads++;return structuredClone(qa.response)};
      openModal('benchmarkModal');
    """)
    browser_wait(evaluate, "!!$('benchmarkInfo-twrr')")
    assert evaluate("""Array.from(document.querySelectorAll('.benchmark-kpi strong'),n=>n.innerText)""") == ["10%", "21%"]
    assert evaluate("""Array.from(document.querySelectorAll('.benchmark-change'),n=>n.dataset.return)""") == ["flat", "up"]
    assert evaluate("""Array.from(document.querySelectorAll('.benchmark-previous')).every(n=>
      n.innerText.includes('01/01/2022') && n.innerText.includes('10%'))""")
    assert evaluate("""Array.from(document.querySelectorAll('.benchmark-peer bdi')).every(n=>n.dataset.return==='down')""")
    assert evaluate("document.querySelectorAll('.benchmark-change')[1].innerText.includes('+11')")
    assert evaluate("""['xirr','twrr'].every(key=> {
      const el=$('benchmarkInfo-'+key);
      return el.getAttribute('aria-label').includes(key.toUpperCase()) && el.getAttribute('aria-expanded')==='false'
        && $(el.getAttribute('aria-controls')).hidden && el.getBoundingClientRect().width>=38;
    })""")
    evaluate("$('benchmarkInfo-xirr').focus()")
    enter(command)
    browser_wait(evaluate, "!$('benchmarkHelp-xirr').hidden")
    assert evaluate("$('benchmarkHelp-xirr').innerText.includes(" + json.dumps(
        "ההפקדות והמשיכות" if language == "he" else "deposited or withdrew") + ")")
    evaluate("renderBenchmarkComparison()")
    assert evaluate("document.activeElement.id==='benchmarkInfo-xirr' && !$('benchmarkHelp-xirr').hidden")
    for event in ["keyDown", "keyUp"]:
        command("Input.dispatchKeyEvent", {"type": event, "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    assert evaluate("$('benchmarkHelp-xirr').hidden && !$('benchmarkModal').hidden")
    evaluate("$('benchmarkInfo-twrr').click()")
    assert evaluate("$('benchmarkInfo-twrr').getAttribute('aria-expanded')==='true' && !$('benchmarkHelp-twrr').hidden")
    assert evaluate("$('benchmarkHelp-twrr').innerText.includes(" + json.dumps(
        "התשואה המצטברת" if language == "he" else "investments performed") + ")")
    assert evaluate("Array.from(document.querySelectorAll('.benchmark-kpi')).every(n=>n.scrollWidth<=n.clientWidth+1)")
    evaluate("""$('benchmarkInfo-twrr').scrollIntoView({block:'center'});
      Promise.all($('benchmarkModal').getAnimations({subtree:true})
        .filter(a=>a.effect.getTiming().iterations!==Infinity).map(a=>a.finished.catch(()=>{}))).then(()=>true)""")
    (tmp_path / "return-cards.png").write_bytes(base64.b64decode(command("Page.captureScreenshot", {"format": "png"})["data"]))
    evaluate("$('benchmarkInfo-twrr').click()")
    assert evaluate("$('benchmarkHelp-twrr').hidden && qa.reads===1 && qa.errors.length===0")
