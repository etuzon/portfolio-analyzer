"""Exercise the monitor with the authenticated isolated API and real static page.

The browser fixture disables live startup and uses the endpoint's exact JSON as
its monitor response. No market calls, production evidence, or credentials.
"""
import json

import pytest

from isolated_runtime import require_pytest_runtime

require_pytest_runtime()

from app.outlook_statistics import adjust_family, study

from test_native_account_history_qa import chromium
from test_scheduling import schedule_environment
from test_signal_attention_frontend import key, ready


def open_monitor(tmp_path, chromium, schedule_environment, monkeypatch, lang, width):
    monkeypatch.delenv("OUTLOOK_RELEASE_DIR", raising=False)
    monkeypatch.delenv("OUTLOOK_TRUST_SHA256", raising=False)
    client = schedule_environment[0]
    response = client.get("/api/company-outlook/monitor")
    assert response.status_code == 200
    command, evaluate = ready(tmp_path, chromium, lang, width)
    evaluate("qa.monitorData=" + response.text + ";true")
    evaluate("""
    window.choose=(key,value)=>{const f=document.querySelector('[data-om-select="'+key+'"]');
      f.focus(); f.value=value; f.dispatchEvent(new Event('change',{bubbles:true}));};
    window.gotoMonitor=(section)=>document.querySelector('[data-om="section"][data-value="'+section+'"]').click();
    window.om=()=>$('outlookMonitor').innerText;
    setResearchSection('outlook');
    api=async (path,opts)=>{qa.calls.push({path,method:opts?.method||'GET'});return qa.monitorData};
    $('openOutlookMonitor').click();
    """)
    assert evaluate("qa.errors") == []
    return command, evaluate


@pytest.mark.parametrize("lang,width", [(lang, width) for lang in ("en", "he") for width in (1440, 820, 390)])
def test_monitor_works_with_read_only_snapshot(tmp_path, chromium, schedule_environment, monkeypatch, lang, width):
    _, evaluate = open_monitor(tmp_path, chromium, schedule_environment, monkeypatch, lang, width)
    assert "2,111" in evaluate("om()")
    assert evaluate("document.activeElement.id") == "outlookMonitorTitle"
    assert ("Awaiting results" if lang == "en" else "בהמתנה לתוצאות") in evaluate("om()")
    evaluate("gotoMonitor('calendar')")
    assert "01/04/2027" in evaluate("om()")
    evaluate("gotoMonitor('compare');choose('study','warning');choose('model','pressure')")
    assert "51/53" in evaluate("om()")
    assert "286/665" in evaluate("om()")
    assert evaluate("document.activeElement.dataset.omSelect") == "model"
    evaluate("choose('study','quality');choose('model','both')")
    assert "392/506" in evaluate("om()")
    evaluate("choose('study','profit');choose('model','gross')")
    assert "23.97" in evaluate("om()")
    evaluate("choose('study','q1');choose('model','q3')")
    assert "458/744" in evaluate("om()")
    evaluate("document.querySelector('[data-om=year]').click();choose('result','miss');$('outlookMonitor').querySelector('.om-row').click()")
    assert evaluate("!!document.querySelector('#outlookMonitor details[open] .om-detail')")
    assert evaluate("$('outlookMonitor').scrollWidth <= $('outlookMonitor').clientWidth + 1")
    evaluate("choose('study','annual');choose('notes','yes');$('outlookMonitor').querySelectorAll('.om-row').forEach(r=>r.click())")
    assert "10.18%" in evaluate("om()")
    assert evaluate("$('outlookMonitor').querySelectorAll('.om-row').length") == 3
    evaluate("choose('study','quality');$('outlookMonitor').querySelector('.om-row').click()")
    assert ("Future operating income" if lang == "en" else "רווח תפעולי בשנים הבאות") in evaluate("om()")
    evaluate("choose('study','underway');$('outlookMonitor').querySelectorAll('.om-row').forEach(r=>r.click())")
    assert ("v7 used the fallback" if lang == "en" else "מודל v7 השתמש בחלופה") in evaluate("om()")
    evaluate("gotoMonitor('history');choose('qa','rejected')")
    assert evaluate("$('outlookMonitor').querySelectorAll('details').length") == 5
    assert evaluate("qa.errors") == []
    assert evaluate("qa.calls.filter(x=>x.path==='/api/company-outlook/monitor')") == [
        {"method":"GET","path":"/api/company-outlook/monitor"}]


def test_failure_retry_zero_and_signout(tmp_path, chromium, schedule_environment, monkeypatch):
    _, evaluate = open_monitor(tmp_path, chromium, schedule_environment, monkeypatch, "en", 390)
    evaluate("""
    window.reloadMonitor=()=>document.querySelector('[data-om=refresh]').click();
    api=async()=>{throw Error('sensitive')};reloadMonitor()
    """)
    assert "Retry" in evaluate("om()")
    assert "sensitive" not in evaluate("om()")
    assert "2,111" not in evaluate("om()")
    evaluate("""
    Object.assign(qa.monitorData.gate,{eligible_count:1, matched_count:0,
        validation_accuracy_percent:0,accuracy_lower_bound_percent:0});
    api=async()=>qa.monitorData;reloadMonitor();
    """)
    assert "0%" in evaluate("om()")
    evaluate("""
    api=()=>new Promise(resolve=>qa.resume=resolve);reloadMonitor();
    resetCompanyOutlookHistoryUi();qa.resume(qa.monitorData)
    """)
    assert evaluate("$('outlookMonitor').hidden && $('outlookMonitor').textContent===''")
    assert evaluate("qa.errors") == []


def synthetic_snapshot():
    def row(number, year, models, actual, reason=None):
        return dict(issuer=f"synthetic-{number}", company=f"Example company {number:03}", group=f"group-{number}",
                    sector="10", industry="1010", year=year, date=f"{year}-12-12", horizon="FY+1",
                    published=f"{year+1}-02-18" if actual is not None else None, models=models, actual=actual,
                    peers=["QA1", "QA2"], factors=[], sources=[], reason=reason)

    warning = [row(i, year, dict(combined=a, pressure=b), actual)
               for i, (year, a, b, actual) in enumerate([(2022, 0, 1, 0), (2022, 0, 1, 0),
                                                          (2024, 1, 0, 0), (2024, 1, 0, 0)])]
    warning[0].update(factors=[dict(code="operating_margin", before=9.0, after=8.8)],
                      sources=[dict(type="q3", date="2022-11-07", symbol="QAC",
                                    url="https://www.sec.gov/Archives/edgar/data/0/synthetic.htm")])
    live = [row(i, 2025, dict(v6=1, neutral=0), None, "pending") for i in range(515)]
    live[0].update(actual=-1, reason=None, published="2026-02-18", score=72,
                   date="2025-12-10T13:10:00Z", thesis="Synthetic saved input <example>.",
                   gaps=dict(growth=-2.6, margin=-1.25),
                   sources=[dict(type="outcome", symbol="QA0", date="2026-02-18", first="2026-02-18",
                                 fiscal_date="2025-12-31", provider="sec", form="10-K", accession="synthetic-01",
                                 currency="USD", growth=1.0, margin=2.0, seen="2026-02-19T12:00:00Z")])
    shadow = {**live[0], "models": {**live[0]["models"], "prior": -1}}
    studies = adjust_family([
        study("live", "D", "direction", ["v6", "neutral"], "neutral", live, "live"),
        study("shadow", "D", "direction", ["v6", "prior", "neutral"], "v6", [shadow], "shadow"),
        study("warning", "A", "direction", ["combined", "pressure"], "combined", warning),
    ])
    del studies[1]["rows"]
    studies[1]["links"] = [[0, -1]]
    gate = dict(eligible_count=1, matched_count=0, validation_accuracy_percent=0,
                accuracy_lower_bound_percent=0, passed=False)
    windows = [dict(key="qa-window", open="2027-04-01", close="2027-06-30", horizon="Q1", cycle=12,
                    count=12, status="upcoming", supplement=False),
               dict(key="qa-closed", open="2026-01-01", close="2026-06-30", horizon="FY", cycle=11,
                    count=4, status="closed", verification_error=True, supplement=False)]
    history = [dict(cycle=3, objective="A", qa="passed", decision="stop", en="Synthetic review.", he="סקירה מדומה.")]
    return dict(as_of="2026-12-17", gate=gate, windows=windows, studies=studies, releases=[], history=history,
                assessments=[], director=dict(status="await", n=0, shadow_pairs=0), reviews=[])


def open_synthetic(tmp_path, chromium, lang, width, *, delay=False):
    command, evaluate = ready(tmp_path, chromium, lang, width)
    evaluate("qa.monitorData=" + json.dumps(synthetic_snapshot()) + ";true")
    evaluate("""
    setResearchSection('outlook');
    api=async(path, opts)=>{qa.calls.push({path,method:opts?.method||'GET'});return qa.monitorData};
    window.control=(action,value)=>[...$('outlookMonitor').querySelectorAll('[data-om]')]
      .find(button=>button.dataset.om===action && (value===undefined || button.dataset.value===value));
    window.om=()=>$('outlookMonitor').innerText;
    window.choose=(name,value)=>{const select=document.querySelector('[data-om-select='+name+']');
      select.value=value;select.dispatchEvent(new Event('change',{bubbles:true}));};
    $('openOutlookMonitor').focus();
    """)
    if delay:
        evaluate("api=()=>new Promise(resolve=>qa.resume=resolve)")
    key(command, "Enter")
    assert evaluate("document.activeElement.id") == "outlookMonitorTitle"
    return command, evaluate


@pytest.mark.parametrize("lang,width", [(lang, width) for lang in ("en", "he") for width in (1440, 820, 390)])
def test_synthetic_monitor_keyboard_chart_search_and_provenance(tmp_path, chromium, lang, width):
    command, evaluate = open_synthetic(tmp_path, chromium, lang, width)
    assert evaluate("document.documentElement.dir") == ("rtl" if lang == "he" else "ltr")
    assert "17/12/2026" in evaluate("om()")
    assert "0%" in evaluate("om()")
    for _ in range(4):
        key(command, "Tab", windows_code=9)
    assert evaluate("document.activeElement.dataset.value") == "compare"
    key(command, "Enter")
    assert evaluate("document.querySelector('.om-scale').textContent") == "0%100%"
    assert evaluate("control('model','combined').querySelector('i').style.width") == "50%"
    assert evaluate("control('year','2024').querySelector('i').style.width") == "0%"
    evaluate("control('year','2022').focus()")
    key(command, "Enter")
    assert evaluate("document.activeElement.id") == "omResults"
    assert evaluate("document.querySelector('[data-om-select=year]').value") == "2022"
    assert evaluate("document.querySelector('[data-om-select=result]').value") == "graded"
    key(command, "Tab", windows_code=9)
    key(command, "Enter")
    assert evaluate("!!document.querySelector('#outlookMonitor details[open] .om-detail')")
    assert "12/12/2022" not in evaluate("om()")
    assert ("Historical origin year" if lang == "en" else "שנת מוצא היסטורית") in evaluate("om()")
    evaluate("choose('study','shadow');choose('model','prior')")
    assert "Example company 000" in evaluate("om()")
    evaluate("choose('study','live');document.querySelector('input[data-om-select=company]').focus()")
    command("Input.insertText", {"text": "company"})
    assert evaluate("$('omCompanySuggestions').children.length") == 12
    command("Input.insertText", {"text": " 000"})
    key(command, "Enter")
    assert evaluate("document.querySelectorAll('#outlookMonitor .om-row').length") == 1
    assert evaluate("document.activeElement.dataset.omSelect") == "company"
    evaluate("document.querySelector('summary:has(.om-row)').focus()")
    key(command, "Enter")
    assert "Synthetic saved input <example>." in evaluate("om()")
    assert "18/02/2026" in evaluate("om()")
    assert "synthetic-01" in evaluate("om()")
    assert evaluate("!document.querySelector('.om-thesis example')")
    assert evaluate("$('outlookMonitor').scrollWidth <= $('outlookMonitor').clientWidth + 1")
    evaluate("control('section','calendar').focus()")
    key(command, "Enter")
    assert "01/04/2027" in evaluate("om()")
    assert ("Verification failed" if lang == "en" else "האימות נכשל") in evaluate("om()")
    evaluate("control('section','history').focus()")
    key(command, "Enter")
    evaluate("choose('qa','rejected')")
    assert ("No matching cycles" if lang == "en" else "אין מחזורים מתאימים") in evaluate("om()")
    evaluate("control('back').focus()")
    key(command, "Enter")
    assert evaluate("document.activeElement.id") == "openOutlookMonitor"
    assert evaluate("qa.errors") == []


def test_synthetic_refresh_preserves_context_and_clears_on_denial(tmp_path, chromium):
    command, evaluate = open_synthetic(tmp_path, chromium, "he", 390)
    evaluate("control('section','rows').click();choose('study','shadow');document.querySelector('summary:has(.om-row)').click()")
    evaluate("""
    window.summary=()=>document.querySelector('summary:has(.om-row)');
    window.researchScroll=()=>$('outlookMonitor').closest('.research-card');
    summary().focus();summary().scrollIntoView({block:'center'});
    qa.scroll=summary().getBoundingClientRect().top;
    api=()=>new Promise(resolve=>qa.resume=resolve);control('refresh').click();
    """)
    assert "רענון המידע השמור" in evaluate("$('omStatus').textContent")
    assert evaluate("summary().closest('details').open && document.activeElement === summary()")
    assert abs(evaluate("summary().getBoundingClientRect().top - qa.scroll")) <= 1
    evaluate("qa.resume(structuredClone(qa.monitorData))")
    assert evaluate("summary().closest('details').open && document.activeElement === summary()")
    assert abs(evaluate("summary().getBoundingClientRect().top - qa.scroll")) <= 1
    evaluate("api=async()=>{throw Error('secret')};control('refresh').focus();control('refresh').click()")
    assert "טעינת תוצאות האימות נכשלה" in evaluate("om()")
    assert "Example company" not in evaluate("om()")
    assert "secret" not in evaluate("om()")
    assert evaluate("document.activeElement === control('refresh')")
    evaluate("api=async()=>{throw Object.assign(Error('secret'),{status:403})}")
    key(command, "Enter")
    assert "אין הרשאת צפייה" in evaluate("om()")
    assert "Example company" not in evaluate("om()")
    assert evaluate("document.activeElement === control('refresh')")
    assert evaluate("qa.errors") == []


def test_synthetic_initial_loading_and_empty_snapshot(tmp_path, chromium):
    _, evaluate = open_synthetic(tmp_path, chromium, "en", 820, delay=True)
    assert "Loading saved evidence" in evaluate("om()")
    assert evaluate("$('omStatus').getAttribute('role')") == "status"
    assert evaluate("control('refresh').getAttribute('aria-disabled')") == "true"
    evaluate("qa.resume({...qa.monitorData, studies:[], windows:[]});")
    evaluate("control('section','compare').click()")
    assert "No studies available" in evaluate("om()")
    evaluate("control('section','calendar').click()")
    assert "No reporting windows available" in evaluate("om()")
    assert evaluate("qa.errors") == []
