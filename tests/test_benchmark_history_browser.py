"""Benchmark history preview and draft-only copying in the actual dashboard dialog."""
import json

import pytest

from app.benchmark_data import benchmark_comparison
from test_account_cash_update_qa import browser_wait, cash_browser_document, chromium, enter
from test_benchmark_api import Store, ledger_flow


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
    cash_label = ("רק תנועות מזומן שסווגו. הזינו תנועות מתוארכות לפני האישור." if language == "he"
                  else "Classified cash flows only. Enter dated flows before confirming.")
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
