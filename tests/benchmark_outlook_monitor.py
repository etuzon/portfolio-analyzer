"""Opt-in synthetic application load drill. Run only through pytest with tests/conftest.py."""
from concurrent.futures import ThreadPoolExecutor
import gc
import json
import resource
from time import perf_counter

from isolated_runtime import require_pytest_runtime

require_pytest_runtime()

from app import local_portfolio, main
from test_scheduling import schedule_environment
from test_native_account_history_qa import chromium
from test_signal_attention_frontend import ready
from test_outlook_validation import baseline, save_forecast

URL = "/api/company-outlook/monitor"


def seed(store, clock, start, stop):
    write_time = grade_time = 0.
    for i in range(start, stop):
        issuer, year = divmod(i, 5)
        year += 2021
        group = issuer // 8
        symbol = f"TEST{issuer}"
        base = baseline()
        issued = f"{year}-06-01"
        clock["now"] = issued + "T12:00:00Z"
        base["validation_evidence"]["as_of_date"] = issued
        for j, member in enumerate([base["target"], *base["peers"]]):
            member.update(symbol=f"PEER{group}X{j}" if j else symbol, fiscal_date=f"{year-1}-12-31",
                          filing_date=f"{year}-02-15", currency="USD", sector=f"Sector {group%11}",
                          revenue_growth_percent=10 if j else 7, net_margin_percent=10 if j else 8)
        begin = perf_counter()
        row = save_forecast(store, symbol, created_at=clock["now"], horizon_date=f"{year+1}-06-01",
                            baseline=base, industry=f"Industry {group%77}")
        write_time += perf_counter() - begin
        clock["now"] = f"{year+1}-03-01T00:00:00Z"
        begin = perf_counter()
        checked = main._evaluate_prediction(row)
        assert checked["accuracy_score"] == (100 if i%7 in (2,3,4,5) else 0)
        grade_time += perf_counter() - begin
    return write_time, grade_time


def timed(action):
    begin = perf_counter()
    data = action()
    return data, round(perf_counter() - begin, 4)


def test_capacity(schedule_environment, monkeypatch, tmp_path, chromium):
    client, _, _, root = schedule_environment
    store = main.local_store
    clock = {}
    monkeypatch.setattr(local_portfolio, "_now", lambda: clock["now"])
    def provider(symbol, limit, cutoff):
        year = int(cutoff[:4]) - 1
        value = 10
        if symbol.startswith("TEST"):
            ordinal = int(symbol[4:])*5 + year-2021
            value = (8, 10, 12, 12, 12, 12, 10)[ordinal%7]
        report = dict(fiscal_date=f"{year}-12-31", filing_date=f"{year+1}-02-15",
                      first_filing_date=f"{year+1}-02-15", currency="USD",
                      comparison_fiscal_date=f"{year-1}-12-31", revenue=100+value,
                      net_income=(100+value)*value/100, revenue_growth_percent=value, net_margin_percent=value)
        return {"provider_status":{"fixture":"ok"}, "reports":[report]}
    monkeypatch.setattr(main, "_finance_report_payload", provider)
    start = 0
    for count in (10000, 50000, 100000):
        saved, graded = seed(store, clock, start, count)
        metrics = {"n":count, "new":count-start, "registration_s":saved,"grade_s":graded}
        print("seeded", metrics, flush=True)
        start = count
        metrics["storage_bytes"] = sum(f.stat().st_size for f in root.glob("local.sqlite3*"))
        def fetch():
            response = client.get(URL,headers={"Accept-Encoding":"gzip"})
            assert response.status_code == 200 and response.headers["content-encoding"] == "gzip"
            return response
        gc.collect()
        response, metrics["cold_s"] = timed(fetch)
        metrics["wire_bytes"] = int(response.headers["content-length"])
        metrics["json_bytes"] = len(response.content)
        sample = response.json()
        assert sample["gate"]["eligible_count"] == count
        assert sample["gate"]["matched_count"] == sum(i%7 in (2,3,4,5) for i in range(count))
        assert sample["director"]["promotion"] is False
        assert sample["director"]["shadow_pairs"] == count
        del sample
        def warm():
            result, seconds = timed(fetch)
            assert result.content == response.content
            return seconds
        metrics["warm_s"] = warm()
        with ThreadPoolExecutor(3) as pool:
            metrics["concurrent_s"] = list(pool.map(lambda _:warm(), range(3)))
        metrics["browser_ms"], metrics["drill_ms"] = render(tmp_path, chromium, response)
        del response
        _, metrics["review_s"] = timed(lambda: main._review_outlook())
        _, metrics["retry_review_s"] = timed(lambda: main._review_outlook())
        def recover():
            monkeypatch.setattr(main, "local_store", local_portfolio.LocalPortfolioStore(store.path))
            return fetch()
        again, metrics["recovery_s"] = timed(recover)
        assert len(again.json()["reviews"]) == 1
        del again
        metrics["peak_rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print("RESULT", json.dumps(metrics), flush=True)
        monkeypatch.setattr(main, "local_store", store)


def render(tmp_path, chromium, response):
    command, evaluate = ready(tmp_path, chromium, "en", 1440)
    # Pass the exact authenticated response to the disposable browser, over loopback.
    from http.server import HTTPServer, BaseHTTPRequestHandler
    from threading import Thread
    import gzip
    compressed = gzip.compress(response.content, compresslevel=1)
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin","*")
            self.send_header("Content-Encoding","gzip")
            self.send_header("Content-Length",str(len(compressed)))
            self.end_headers()
            self.wfile.write(compressed)
    with HTTPServer(("127.0.0.1",0), Handler) as server:
        thread = Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            evaluate(f"""setResearchSection('outlook'); api=async()=> (await fetch('http://127.0.0.1:{server.server_port}/')).json();
              qa.start=performance.now(); $('openOutlookMonitor').click(); true""")
            elapsed = evaluate("""new Promise(resolve=>{const frame=()=>{
                if(document.querySelector('#outlookMonitor .om-nav')) requestAnimationFrame(()=>resolve(performance.now()-qa.start));
                else if(qa.errors.length || performance.now()-qa.start>9000) resolve(null);
                else requestAnimationFrame(frame);};frame()})""")
            assert elapsed and not evaluate("qa.errors")
            drill = evaluate("""(async()=>{
                const start=performance.now();
                document.querySelector('#outlookMonitor [data-om=live]').click();
                await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
                return document.querySelectorAll('#outlookMonitor .om-row').length === 16 ? performance.now()-start : null;
            })()""")
            assert drill and not evaluate("qa.errors")
            return elapsed, drill
        finally:
            server.shutdown()
            thread.join()
