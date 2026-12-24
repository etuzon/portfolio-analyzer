"""F-016, real chart controls and synthetic authenticated cash activity."""
import base64
import json
from uuid import uuid4

import pytest

from isolated_runtime import require_pytest_runtime

require_pytest_runtime()

from app import main
from test_account_cash_update_qa import browser_wait, cash_env, context, path, reconcile
from test_native_account_history_qa import account, browser_document, chromium, transaction

DAY = "2026-10-21"
START = "2026-10-20"
END = "2026-10-23"


def record(client, owner, action, amount, day=DAY, **fields):
    result = client.post(path(owner), json=dict(action=action, date=day, amount=amount,
        request_id=str(uuid4()), cash_revision=context(client, owner)["cash_revision"],
        note="private ledger note", **fields))
    assert result.status_code == 200, result.text


@pytest.fixture
def transfers(cash_env, monkeypatch):
    store, client, sender = cash_env
    monkeypatch.setattr(main, "portfolio_payload", lambda **kwargs: {"items": []})
    receiver = account(store, "Receiver", "ILS", initial_cash=100)
    transaction(store, sender, day=START)
    for day, price in [(START, 20), ("2026-10-22", 25)]:
        store.save_price(dict(symbol="QA", stock_market="NYSE", asset_class="EQUITY",
                              location="USA", currency="USD", price_input=price, price_date=day))
    record(client, sender, "deposit", 50.25)
    record(client, sender, "transfer", 125, to_account_id=receiver["id"], received_amount=437.5,
           to_cash_revision=context(client, receiver)["cash_revision"])
    record(client, sender, "withdrawal", 10, END)
    response = client.get("/api/local/account-trends", params={"date_from": START, "date_to": END})
    assert response.status_code == 200, response.text
    trend = response.json()
    entries = {entry["account"]["id"]: entry for entry in trend["accounts"]}
    return trend, entries[sender["id"]], entries[receiver["id"]]


def test_ledger_legs_in_history_and_in_report(cash_env, transfers):
    store, client, owner = cash_env
    _, sender, receiver = transfers
    assert [p["value"] for p in sender["points"]] == [1000, 925.25, 975.25, 965.25]
    assert [p["cash"] for p in sender["points"]] == [800, 725.25, 725.25, 715.25]
    assert [p["value"] for p in receiver["points"]] == [100, 537.5, 537.5, 537.5]
    assert sorted(sender["cash_movements"], key=lambda m: m["action"]) == [
        dict(action="deposit", amount=50.25, currency="USD", date=DAY),
        dict(action="transfer", amount=-125, currency="USD", date=DAY),
        dict(action="withdrawal", amount=-10, currency="USD", date=END)]
    assert receiver["cash_movements"] == [dict(action="transfer_in", amount=437.5, currency="ILS", date=DAY)]
    params = dict(account_id=owner["id"], date_from=DAY, date_to=DAY)
    focused = client.get("/api/local/account-trends", params=params).json()["accounts"]
    assert len(focused) == 1 and len(focused[0]["cash_movements"]) == 2
    assert "private ledger note" not in json.dumps(focused)
    result = client.get("/api/local/report-view", params=params)
    assert result.status_code == 200, result.text
    assert result.json()["trend"]["accounts"] == focused
    # An explicit statement overrides that day's chart value without inventing a movement.
    store.save_account_snapshot(dict(account_id=owner["id"], snapshot_date=DAY,
                                     source="manual", value=999, cash=15, profit=0))
    refreshed = client.get("/api/local/account-trends", params=params).json()["accounts"][0]
    assert refreshed["points"][0]["value"] == 999
    assert refreshed["cash_movements"] == focused[0]["cash_movements"]


def test_adjustment_classification_and_noncapital_actions(cash_env, monkeypatch):
    _, client, owner = cash_env
    monkeypatch.setattr(main, "portfolio_payload", lambda **kwargs: {"items": []})
    today = context(client, owner)["effective_date"]
    def read():
        return client.get("/api/local/account-trends", params={"account_id": owner["id"],
            "date_from": today, "date_to": today}).json()["accounts"][0]
    assert reconcile(client, owner, 980)[0].status_code == 200
    assert read()["cash_movements"] == []
    history = f"/api/local/accounts/{owner['id']}/cash-updates"
    for action, expected in (("withdrawal", [-20]), ("tax", []), (None, [])):
        item = client.get(history).json()["items"][0]
        assert client.put(f"{history}/{item['id']}/classification",
                          json=dict(action=action, note_revision=item["note_revision"])).status_code == 200
        assert [m["amount"] for m in read()["cash_movements"]] == expected
        assert read()["points"][0]["value"] == 980
    for kind in ("fee", "tax_refund", "dividend", "interest", "investment_expense", "other_income"):
        record(client, owner, kind, 10, today)
    assert not read()["cash_movements"]
    for kind in ("external_in", "external_in", "external_out"):
        record(client, owner, kind, 15, today)
    assert sorted(m["amount"] for m in read()["cash_movements"]) == [-15, 15, 15]


@pytest.mark.parametrize("width,language", [(390, "he"), (390, "en"), (1440, "he"), (1440, "en")])
def test_marker_interaction_and_native_amounts(tmp_path, chromium, transfers, width, language):
    trend, sender, receiver = transfers
    command, evaluate = chromium
    command("Emulation.setDeviceMetricsOverride", dict(width=width, height=960, deviceScaleFactor=1, mobile=False))
    command("Page.navigate", {"url": browser_document(tmp_path, language).as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate("state.accountTrend=" + json.dumps(trend) + ";state.auth.user.role='Viewer';"
             "state.dashboard.accountTrendAccountId=" + json.dumps(sender["account"]["id"]) + """;
      state.dashboard.accountTrendCurrencyMode='';
      qa.plot=()=>$('accountValuePlot').closest('portfolio-plot');
      qa.rows=()=>Array.from(qa.plot().querySelectorAll('.plot-flow-row'),r=>r.textContent);
      qa.pick=(id,value)=>{const el=$(id);el.value=value;el.dispatchEvent(new Event('change',{bubbles:true}));};
      qa.frame=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
      rerenderAccountValueTrend();qa.plot().scrollIntoView({block:'center'});qa.frame()""")
    assert evaluate("qa.plot().model.series[0].values") == [1000, 925.25, 975.25, 965.25]
    assert evaluate("qa.plot().model.currency") == "USD"
    assert evaluate("[...qa.plot().querySelectorAll('[data-flow-index]')].map(b=>b.dataset.flowIndex)") == ["1", "3"]
    x, y = evaluate("""(()=>{const r=qa.plot().querySelector('[data-flow-index="1"]').getBoundingClientRect();
       return [r.left+r.width/2,r.top+r.height/2]})()""")
    assert abs(x-evaluate("qa.plot().surface.getBoundingClientRect().left + qa.plot().frame.xs[1]")) < 1
    if width < 500:
        command("Emulation.setTouchEmulationEnabled", {"enabled": True})
        command("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [dict(x=x, y=y)]})
        command("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    else:
        for event in ("mousePressed", "mouseReleased"):
            command("Input.dispatchMouseEvent", dict(type=event, x=x, y=y, button="left", clickCount=1))
        command("Input.dispatchMouseEvent", dict(type="mouseMoved", x=10, y=10))
    browser_wait(evaluate, "qa.rows().length===2")
    details = " ".join(evaluate("qa.rows()"))
    assert details.count("21/10/2026") == 2 and "+50.25 USD" in details and "-125.00 USD" in details
    for label in (["הפקדה", "העברה", "כניסה", "יציאה"] if language == "he" else ["Deposit", "Transfer", "Inflow", "Outflow"]):
        assert label in details
    assert evaluate("qa.plot().scrollWidth<=qa.plot().clientWidth+1 && qa.plot().index===1")
    assert not evaluate("qa.errors")
    shot = command("Page.captureScreenshot", {"format": "png"})
    (tmp_path / "flows.png").write_bytes(base64.b64decode(shot["data"]))
    evaluate("rerenderAccountValueTrend();qa.frame()")
    assert evaluate("qa.rows().length") == 2
    assert evaluate("qa.plot().pinned") == 1
    evaluate("qa.pick('dashboardAccountTrendCurrency','base');qa.pick('accountValuePlotCashDate','1')")
    assert "-125.00 USD" in " ".join(evaluate("qa.rows()"))
    evaluate("qa.pick('dashboardAccountTrendAccount'," + json.dumps(receiver["account"]["id"]) + ");qa.frame()")
    assert evaluate("qa.plot().model.currency") == "ILS"
    evaluate("qa.plot().surface.focus()")
    for key, code in [("Home", 36), ("ArrowRight", 39)]:
        for event in ("keyDown", "keyUp"):
            command("Input.dispatchKeyEvent", dict(type=event, key=key, code=key, windowsVirtualKeyCode=code))
    assert "+437.50 ILS" in evaluate("qa.rows()[0]")
    evaluate("""state.dashboard.accountTrendFrom=state.dashboard.accountTrendTo='21/10/2026';
      rerenderAccountValueTrend();qa.frame()""")
    assert evaluate("qa.plot().model.dates") == [DAY]
    evaluate("qa.pick('accountValuePlotCashDate','0')")
    assert len(evaluate("qa.rows()")) == 1
    evaluate("qa.pick('accountValuePlotCashDate','')")
    assert not evaluate("qa.rows()")
    evaluate("qa.pick('dashboardAccountTrendAccount','total')")
    assert not evaluate("qa.plot().querySelector('.plot-flow-marker')!==null")
    evaluate("openModal('reportsModal');renderAccountTrend({accounts:[" + json.dumps(sender) + "]});qa.frame()")
    assert evaluate("$('accountTrendChart').querySelectorAll('.plot-flow-marker').length") == 2
    evaluate("state.reportTrendMetric='profit';renderAccountTrend(state.activeReportTrend)")
    assert evaluate("$('accountTrendChart').querySelectorAll('.plot-flow-marker').length") == 0
    assert evaluate("qa.errors") == []


def test_prior_cash_does_not_backdate_a_valuation(cash_env, monkeypatch):
    store, client, owner = cash_env
    monkeypatch.setattr(main, "portfolio_payload", lambda **kwargs: {"items": []})
    bank = store.save_account(dict(type="Bank", currency="USD", initial_cash=0, location="USA",
                                   username="Bank", persons=[dict(name="Example", birth_date="01/01/1990")]))
    record(client, owner, "transfer", 17.25, "2026-03-04", to_account_id=bank["id"],
           to_cash_revision=context(client, bank)["cash_revision"])
    params = dict(date_from="2026-04-14", date_to="2026-04-20", account_id=bank["id"])
    assert client.get("/api/local/account-trends", params=params).json()["accounts"][0]["cash_movements"] == []
    entry, = client.get("/api/local/account-trends", params={**params, "include_prior_cash": True}).json()["accounts"]
    assert entry["cash_movements"] == [dict(date="2026-03-04", amount=17.25, action="transfer_in", currency="USD")]
    assert entry["points"][0]["date"] == "2026-04-14"
    report = client.get("/api/local/report-view", params=dict(account_id=owner["id"], date_from="2026-03-01",
                                                              date_to="2026-03-31")).json()
    sender, = report["trend"]["accounts"]
    assert sender["points"] == []
    assert sender["cash_movements"] == [dict(date="2026-03-04", amount=-17.25, action="transfer", currency="USD")]


@pytest.mark.parametrize("language", ["en", "he"])
def test_report_period_includes_earlier_movements_and_rounds_subtraction_noise(tmp_path, chromium, language):
    command, evaluate = chromium
    command("Emulation.setDeviceMetricsOverride", dict(width=390, height=880, deviceScaleFactor=1, mobile=False))
    command("Page.navigate", {"url": browser_document(tmp_path, language).as_uri()})
    browser_wait(evaluate, "window.qa?.ready===true")
    evaluate("""openModal('reportsModal');
        qa.earlier={account:{id:'older',currency:'USD',username:'Older'},points:[],
          cash_movements:[{action:'deposit',amount:1000.01-1000,currency:'USD',date:'2026-03-04'},
            {action:'withdrawal',amount:-0.00125,currency:'USD',date:'2026-03-04'}]};
        qa.view=()=>renderAccountTrend({accounts:[qa.earlier]});qa.view();
        qa.root=$('accountTrendChart');qa.root.querySelector('.plot-flow-marker').click()""")
    assert "04/03/2026" in evaluate("qa.root.querySelector('.chart-subtitle').textContent")
    assert evaluate("qa.root.querySelector('.plot-flow-details').textContent.includes('+0.01 USD')")
    assert evaluate("qa.root.querySelector('.plot-flow-details').textContent.includes('-0.00125 USD')")
    assert not evaluate("qa.root.querySelector('.plot-grid')!==null")
    evaluate("""qa.earlier.points=[{date:'2026-04-20',value:90,cash:90,native_available:true,native_currency:'USD'}];qa.view()""")
    assert "04/03/2026 – 20/04/2026" in evaluate("qa.root.querySelector('.chart-subtitle').textContent")
    assert evaluate("qa.root.querySelector('portfolio-plot').model.series[0].values") == [None, 90]
    assert evaluate("qa.errors") == []
