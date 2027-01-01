"""Independent card-to-report arithmetic and bilingual Chromium interactions."""
from base64 import b64decode
from datetime import date
import json

import pytest
from fastapi.testclient import TestClient

from app import main
from app.var_fx import save_fx_history
from test_account_cash_update_qa import browser_wait, cash_browser_document, cash_env, chromium, enter
from test_account_performance import account, activity, store


AS_OF = date(2025, 3, 12)
RANGES = {"last_30_days": ("2025-02-11", "2025-03-12"),
          "month": ("2025-03-01", "2025-03-12"), "ytd": ("2025-01-01", "2025-03-12"),
          "last_year": ("2024-01-01", "2024-12-31")}


@pytest.fixture
def card_evidence(store):
    usd = account(store, "Dollar", 100)
    account(store, "Shekel", 1000, "ILS")
    account(store, "Stock plan", 40000, type="ESOP")
    for kind, value in (("deposit", 50), ("external_out", 15)):
        activity(store, usd, kind, value, date(2025, 3, 2))
    activity(store, usd, "interest", 11, AS_OF)
    for day in (12, 13, 14, 15):
        pay_date = date(2025, 3, day).isoformat()
        store.record_dividend_event({
            "account_db_id": usd["id"], "symbol": f"DIST{day}", "stock_market": "NYSE",
            "currency": "USD", "gross_amount": day, "net_amount": day - 1, "event_date": "2025-03-04",
            "details": {"payment_date": pay_date}, "source_key": f"qa-{day}",
        }, due=False)
    save_fx_history(store, {"currency": "USD", "source": "Synthetic rates", "expected_revision": 0, "rates": [
        {"date": "2023-12-31", "rate": 4}, {"date": "2024-12-31", "rate": 3},
        {"date": "2025-02-10", "rate": 3},
        {"date": "2025-02-28", "rate": 3}, {"date": "2025-03-02", "rate": 3.2},
        {"date": "2025-03-12", "rate": 3.4},
    ]})
    cards, reports = {}, {}
    for period, (start, end) in RANGES.items():
        cards[period] = store.portfolio_card(period, AS_OF, [], cached_dividends=None)
        report = store.reports({"performance_from": date.fromisoformat(start), "performance_to": date.fromisoformat(end),
                                "account_type": "Investment"}, valuation_items=[])
        reports[start] = {"report": report, "trend": {"from": start, "to": end, "accounts": []}, "snapshots": {"items": []}}
    return cards, reports


def test_mixed_equity_cashflows_translation_and_unknown_days(card_evidence):
    cards, reports = card_evidence
    for preset, (start, end) in RANGES.items():
        card = cards[preset]
        assert (card["date_from"], card["date_to"]) == (start, end)
        assert card["total"] == reports[start]["report"]["performance"]["total"]
        assert [r["date"] for r in card["upcoming"]] == ["2025-03-12", "2025-03-13", "2025-03-14"]
    month = cards["month"]
    total = month["total"]
    assert [total[k] for k in ("opening_value", "closing_value", "net_flows", "profit")] == pytest.approx([
        1300, 1496.4, 112, 84.4,
    ])
    assert total["return_percent"] == pytest.approx(84.4 / (1300 + 112 * 10 / 12) * 100)
    assert month["fx_impact"]["amount"] == pytest.approx(100 * (3.4 - 3) + 35 * (3.4 - 3.2))
    assert month["average_monthly_profit"] == pytest.approx(84.4 * 31 / 12)
    assert [(r["date"], r["amount"]) for r in month["flows"]] == [("2025-03-02", 160), ("2025-03-02", -48)]
    assert [r["date"] for r in month["trend"] if r["value"] is None] == ["2025-03-10", "2025-03-11"]
    assert len(cards["last_year"]["trend"]) == 367


def test_http_read_requires_login_and_returns_valid_presets(cash_env):
    _, client, _ = cash_env
    anonymous = TestClient(main.app, base_url="https://localhost:6443")
    assert anonymous.get("/api/local/portfolio-card").status_code == 401
    assert client.get("/api/local/portfolio-card?period=typo").status_code == 400
    result = client.get("/api/local/portfolio-card?period=month")
    assert result.status_code == 200, result.text
    assert result.json()["period"] == "month"


@pytest.mark.parametrize("width,language", [(390, "he"), (1440, "en")])
def test_dashboard_card_report_and_recovery_in_chromium(tmp_path, chromium, card_evidence, width, language):
    command, evaluate = chromium
    page = cash_browser_document(tmp_path, language)
    app_file = tmp_path / "cash-app.js"
    app_file.write_text(app_file.read_text().replace("loadReports=async()=>{};", ""))
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 850, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    cards, reports = card_evidence
    evaluate("qa.cards=" + json.dumps(cards) + ";qa.reports=" + json.dumps(reports))
    evaluate("""
      api=async(path)=>{
        const {pathname,searchParams}=new URL(path,'https://localhost');
        if(pathname==='/api/local/portfolio-card') {
          if(qa.fail){qa.fail=false;throw new Error('Synthetic retry');}
          if(qa.invalid){qa.invalid=false;return {items:[]};}
          return structuredClone(qa.cards[searchParams.get('period')]);
        }
        if(pathname==='/api/local/report-view'){
          qa.reportQuery=Object.fromEntries(searchParams);return qa.reports[qa.reportQuery.date_from];
        }
        return {items:[]};
      };
      state.dashboard=defaultDashboard();refreshReportFilterOptions();renderAnalytics([]);
    """)
    browser_wait(evaluate, "!!$('portfolioCardReport')")
    assert evaluate("$('portfolioCardPeriod').value") == "last_30_days"
    assert evaluate("$('portfolioCardPeriod').selectedOptions[0].text") == (
        "30 הימים האחרונים" if language == "he" else "Last 30 days"
    )
    assert evaluate("[...document.querySelectorAll('.pc-time bdi')].map(node=>node.textContent)") == [
        "10/02/2025", "12/03/2025",
    ]
    evaluate("$('portfolioCardPeriod').value='month';$('portfolioCardPeriod').dispatchEvent(new Event('change',{bubbles:true}))")
    browser_wait(evaluate, "$('portfolioCardReport')?.dataset.from==='2025-03-01'")
    text = evaluate("$('portfolioCardInsights').innerText")
    assert all(value in text for value in ("84.40", "218.03", "6.06%", "47.00", "12/03/2025")), text
    assert all(value in text for value in (("Period profit", "External inflow", "Dividend") if language == "en"
                                           else ("רווח לתקופה", "השפעת המטבע", "דיבידנד"))), text
    assert ("שקל חדש" if language == "he" else "ILS") in evaluate("document.querySelector('.pc-history h4').innerText")
    assert evaluate("document.querySelectorAll('.pc-equity-line').length") == 2
    assert evaluate("document.querySelectorAll('.pc-flow').length") == 2
    assert evaluate("document.querySelectorAll('.pc-upcoming li').length") == 3
    evaluate("$('portfolioCardChartSummary').focus()")
    enter(command)
    browser_wait(evaluate, "document.querySelectorAll('#portfolioCardChartRows tbody tr').length===13")
    cash_day = evaluate("[...document.querySelectorAll('#portfolioCardChartRows tr')].find(r=>r.innerText.includes('02/03/2025')).innerText")
    assert "160.00" in cash_day and "48.00" in cash_day
    assert evaluate("""[...document.querySelectorAll('#portfolioCardChartRows td bdi,#portfolioCardChartRows th bdi')].every(node=>{
      const range=document.createRange();range.selectNodeContents(node);
      return new Set([...range.getClientRects()].map(r=>Math.round(r.top))).size===1;
    })""")
    assert evaluate("""[...document.querySelectorAll('.pc-header select,.pc-report,.pc-metrics dd,.pc-upcoming li,.pc-plot svg')].every(n=>{
      const r=n.getBoundingClientRect();return r.width>0&&r.left>=-1&&r.right<=innerWidth+1;})""")
    screenshot = command("Page.captureScreenshot", {"format": "png"})
    (tmp_path / f"portfolio-card-{language}.png").write_bytes(b64decode(screenshot["data"]))
    for preset, (start, end) in RANGES.items():
        evaluate(f"$('portfolioCardPeriod').value='{preset}';$('portfolioCardPeriod').dispatchEvent(new Event('change',{{bubbles:true}}))")
        browser_wait(evaluate, "!!$('portfolioCardReport')")
        if preset == "month":
            # The normal background refresh increments this before it replaces visible controls.
            evaluate("state.portfolioLoadVersion=(state.portfolioLoadVersion||0)+1")
        evaluate("$('reportLocation').value='Israel';$('portfolioCardReport').focus()")
        enter(command)
        browser_wait(evaluate, f"qa.reportQuery?.date_from==='{start}'&&!$('loadReports').disabled")
        assert evaluate("qa.reportQuery") == {"account_type": "Investment", "date_from": start, "date_to": end}
        assert evaluate("document.querySelectorAll('#reportPerformance tbody tr').length") == (5 if preset == "last_year" else 3)
        assert evaluate("$('reportPerformance').innerText.includes('Stock plan')") is False
        evaluate("closeModal($('reportsModal'))")
    evaluate("""
      qa.fail=true;
      $('portfolioCardPeriod').value='month';
      $('portfolioCardPeriod').dispatchEvent(new Event('change',{bubbles:true}));
    """)
    browser_wait(evaluate, "!!$('portfolioCardRetry')")
    evaluate("qa.cards.month.upcoming=[];qa.cards.month.trend.forEach(p=>p.value=null);$('portfolioCardRetry').focus()")
    enter(command)
    browser_wait(evaluate, "!!$('portfolioCardReport')")
    text = evaluate("$('portfolioCardInsights').innerText")
    assert ("No upcoming cash movements" if language == "en" else "לא נרשמו תנועות מזומן") in text
    assert ("No equity values" if language == "en" else "אין נתוני הון לתאריכים אלה.") in text
    evaluate("""
      qa.invalid=true;
      $('portfolioCardPeriod').value='ytd';
      $('portfolioCardPeriod').dispatchEvent(new Event('change',{bubbles:true}));
    """)
    browser_wait(evaluate, "!!$('portfolioCardRetry')")
    evaluate("renderAnalytics([]);$('portfolioCardRetry').focus();")
    enter(command)
    browser_wait(evaluate, "!!$('portfolioCardReport')")
    assert evaluate("document.querySelectorAll('.pc-metrics dd').length") == 4
    assert not evaluate("qa.errors")


@pytest.mark.parametrize("width", [390, 1440])
def test_background_card_refresh_keeps_the_visible_holding_in_place(tmp_path, chromium, card_evidence, width):
    command, evaluate = chromium
    page = cash_browser_document(tmp_path, "en")
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 700, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": page.as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate("qa.card=" + json.dumps(card_evidence[0]["last_30_days"]))
    evaluate("""
      state.dashboard=defaultDashboard();
      state.dashboard.widgets.forEach(w=>w.view=w.id==='portfolio_value'?'basic':'hidden');
      state.items=state.allPortfolioItems=Array.from({length:20},(_,i)=>({
        holding:{symbol:'H'+i,name:'Synthetic holding '+i,account_id:'qa-dollar',account:'QA',
          account_type:'Investment',stock_market:'NYSE',asset_class:'EQUITY',currency:'USD',
          quantity:10,cost_basis:100,market_value:110,unrealized_profit:10},
        price_ranges:{},moving_averages:{},support_resistance:{},missing:[],status:{}
      }));
      qa.dailyRows=qa.card.upcoming;qa.card.upcoming=[];
      qa.scopeDay=qa.card.as_of;reportCalendarToday=()=>qa.scopeDay;
      api=async path=>path.includes('/portfolio-card')
        ? await new Promise(resolve=>{qa.receive=()=>{qa.receive=null;resolve(structuredClone(qa.card));};})
        : {items:[]};
      qa.refresh=()=>{state.portfolioLoadVersion=(state.portfolioLoadVersion||0)+1;renderPortfolio(state.items);};
      qa.refresh();qa.receive();
    """)
    browser_wait(evaluate, "!!$('portfolioCardReport')")
    evaluate("""
      const row=$('rows').children[10];
      row.querySelector('button.symbol').focus({preventScroll:true});
      row.scrollIntoView({block:'center'});
      qa.position=()=>({top:document.activeElement.closest('tr')?.getBoundingClientRect().top,
                        symbol:document.activeElement.dataset.securityDetailSymbol});
      qa.settle=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(r))));
    """)
    evaluate("qa.settle()")
    before = evaluate("qa.position()")
    assert before["symbol"]
    for number, rollover in ((0, False), (3, False), (2, True)):
        if rollover:
            evaluate("""
              qa.scopeDay='2025-03-13';qa.card.as_of=qa.card.date_to=qa.scopeDay;
              qa.card.trend.shift();
              qa.card.opening_date='2025-02-11';qa.card.date_from='2025-02-12';
              qa.card.trend.push({date:qa.scopeDay,value:qa.card.total.closing_value});
              qa.dailyRows=qa.dailyRows.filter(m=>m.date>=qa.scopeDay);
            """)
        evaluate(f"qa.card.upcoming=qa.dailyRows.slice(0,{number});qa.refresh()")
        evaluate("qa.settle()")
        pending = evaluate("qa.position()")
        assert pending["symbol"] == before["symbol"]
        assert pending["top"] == pytest.approx(before["top"], abs=1)
        evaluate("qa.receive()")
        browser_wait(evaluate, f"document.querySelectorAll('.pc-upcoming li').length==={number}&&!!$('portfolioCardReport')")
        evaluate("qa.settle()")
        after = evaluate("qa.position()")
        assert after["symbol"] == before["symbol"]
        assert after["top"] == pytest.approx(before["top"], abs=1)
    assert not evaluate("qa.errors")
