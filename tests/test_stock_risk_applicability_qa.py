"""Independent acceptance from synthetic positions; no runtime portfolio access."""
from copy import deepcopy
import base64
import json
from pathlib import Path
import subprocess

import pytest

from test_account_cash_update_qa import browser_wait, cash_browser_document
from test_native_account_history_qa import chromium


ROOT = Path(__file__).resolve().parents[1]
AS_OF = "2026-11-20"


def position(symbol="SHARE", asset="EQUITY", value=100, currency="ILS"):
    return {
        "holding": {"symbol": symbol, "stock_market": "QA", "asset_class": asset,
                    "account_id": "qa", "currency": currency, "quantity": 1,
                    "market_value": value},
        "financial_risk": {"security_key": f"{symbol}|QA|{currency}", "valuation_date": AS_OF},
        "stress_risk": {"security_key": f"{symbol}|QA|{currency}",
                        "issuer_id": f"legal:{symbol}", "issuer_identity_verified": True,
                        "currency_exposures": {currency: 1}, "parameters": {}},
    }


def calculate(items, **options):
    settings = {"baseCurrency": "ILS", "asOf": AS_OF, "cashAccounts": [], **options}
    script = "const model=require('./web/financial-risk.js');const items=" + json.dumps(items) + ";const options=" + json.dumps(settings) + ";console.log(JSON.stringify(model.calculate(items,options)));"
    result = subprocess.run(["node"], input=script, text=True, capture_output=True, cwd=ROOT)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


@pytest.mark.parametrize("asset", ["EQUITY", "STOCK", "RSU"])
@pytest.mark.parametrize("stale_kind", [None, "corporate_bond", "sovereign_bond"])
def test_share_duration_is_inapplicable_despite_stray_bond_parameters(asset, stale_kind):
    item = position(asset=asset)
    # A stock has neither fixed contractual cashflows nor bond duration, even
    # if old importer/research fields accidentally contain plausible bond terms.
    item["stress_risk"]["parameters"] = {
        "plain_nominal_noncallable": True, "pricing_model": "zero_coupon_continuous",
        "zero_coupon_confirmed": True, "maturity_date": "2030-11-20",
    }
    if stale_kind:
        item["stress_risk"]["parameters"]["instrument_kind"] = stale_kind
    before = deepcopy(item)
    assessment = calculate([item])
    row = assessment["securities"][0]
    assert row["kind"] == "equity"
    assert row["duration_years"] is None
    assert row["notional"] is None
    assert row["duration_status"] == "not_applicable"
    assert row["notional_status"] == "not_applicable"
    assert not any("duration" in gap["code"] or "notional" in gap["code"] for gap in assessment["gaps"])
    assert assessment["gross_exposure"] == 100
    assert item == before


def test_real_missing_stock_evidence_remains_unknown():
    item = position()
    item["financial_risk"].pop("valuation_date")
    item["stress_risk"].pop("issuer_id")
    item["stress_risk"].pop("issuer_identity_verified")
    item["stress_risk"].pop("currency_exposures")
    assessment = calculate([item])
    codes = {gap["code"] for gap in assessment["gaps"]}
    assert {"valuation_date", "issuer_identity", "economic_fx"} <= codes
    assert assessment["companies"][0]["status"] == "insufficient"
    assert assessment["historical"]["status"] == "unavailable"
    assert assessment["severe"]["status"] != "ok"


def test_stale_bond_currency_mapping_does_not_establish_a_current_valuation():
    item = position("STALE_DEBT", "BOND", value=80, currency="USD")
    item["financial_risk"]["valuation_date"] = "2026-07-31"
    result = calculate([item])
    assert result["securities"][0]["valuation_status"] == "unavailable"
    assert any(gap["code"] == "valuation_stale" for gap in result["gaps"])
    assert result["severe"]["status"] == "incomplete"
    assert result["exposures"]["currencies"][0]["value"] == 80


def test_direct_zero_coupon_preserves_independently_computed_duration():
    item = position("DEBT", "BOND")
    item["stress_risk"]["parameters"] = {
        "instrument_kind": "sovereign_bond", "plain_nominal_noncallable": True,
        "pricing_model": "zero_coupon_continuous", "zero_coupon_confirmed": True,
        "maturity_date": "2027-11-20",
    }
    result = calculate([item])
    assert result["securities"][0]["duration_years"] == pytest.approx(365 / 365.25)
    assert result["securities"][0]["duration_status"] == "available"


def test_unknown_kind_and_required_derivative_inputs_are_not_assumed_complete():
    unknown = position("UNKNOWN", "UNCLASSIFIED")
    derivative = position("OPTION", "OPTION")
    derivative["financial_risk"]["contract"] = {"kind": "option"}
    result = calculate([unknown, derivative])
    by_symbol = {row["symbol"]: row for row in result["securities"]}
    assert by_symbol["UNKNOWN"]["kind"] == "unknown"
    assert by_symbol["UNKNOWN"]["duration_status"] == "unknown"
    assert by_symbol["UNKNOWN"]["notional_status"] == "unknown"
    assert by_symbol["OPTION"]["notional"] is None
    assert by_symbol["OPTION"]["notional_status"] == "unknown"
    assert by_symbol["OPTION"]["duration_status"] == "not_applicable"
    assert by_symbol["OPTION"]["contract_status"] == "unavailable"
    assert result["gross_exposure"] is None
    assert "contract_terms" in by_symbol["OPTION"]["gaps"]


def test_fund_wrapper_and_missing_bond_inputs_preserve_relevant_unknowns():
    result = calculate([position("FUND", "ETF"), position("DEBT", "BOND")])
    by_symbol = {row["symbol"]: row for row in result["securities"]}
    for symbol in ["FUND", "DEBT"]:
        assert by_symbol[symbol]["duration_years"] is None
        assert by_symbol[symbol]["duration_status"] == "unknown"
        assert by_symbol[symbol]["notional_status"] == "not_applicable"


@pytest.mark.parametrize("kind,multiplier,spot,future_price,expected", [
    ("option", 100, 100, 125, 10000), ("future", 10, 100, 125, 1250),
])
def test_derivative_notional_keeps_underlying_and_settlement_conventions(kind, multiplier, spot, future_price, expected):
    item = position(kind.upper(), kind.upper())
    item["financial_risk"]["contract"] = {
        "kind": kind, "as_of": AS_OF, "notes": "Synthetic contract",
        "multiplier": multiplier, "underlying_price": spot, "futures_price": future_price,
        "maturity_date": "2027-11-20", "underlying_currency": "ILS",
    }
    row = calculate([item])["securities"][0]
    assert row["notional"] == expected
    assert row["notional_status"] == "available"
    assert row["duration_status"] == "not_applicable"


@pytest.mark.parametrize("subtype", ["OPTION", "FUTURE", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION", "DERIVATIVE"])
def test_explicit_derivative_subtype_does_not_become_an_ordinary_share(subtype):
    item = position("DERIVATIVE", "EQUITY")
    item["holding"]["asset_sub_class"] = subtype
    item["financial_risk"]["contract"] = {"kind": "future" if subtype == "FUTURE" else "option"}
    assessment = calculate([item])
    row = assessment["securities"][0]
    assert row["kind"] != "equity"
    assert row["notional_status"] != "not_applicable"
    assert assessment["historical"]["reason"] == "derivative_history_model"


@pytest.mark.parametrize("asset", ["EQUITY", "STOCK", "RSU"])
def test_ai_research_requirements_do_not_request_bond_inputs_for_a_stock(asset):
    from app.risk_input_retrieval import missing_fields
    candidate = {"asset_class": asset}
    risk = {"parameters": {"instrument_kind": "corporate_bond"}, "unsupported_bond": True}
    fields = set(missing_fields(risk, candidate))
    assert "asset_class" in fields
    assert {"issuer_identity", "country", "fx"} <= fields
    assert not {"bond_kind", "bond_maturity", "bond_terms", "bond_cashflows", "bond_yield", "current_spread", "credit_rating", "country_sensitivity", "unsupported_instrument"} & fields


def test_currency_rows_retain_signed_values_and_common_gross_plus_cash_denominator():
    # Values already normalized to reporting ILS by the supplied normalization
    # boundary: known USD 200, ILS -50, unclassified 750, USD cash -20,
    # ILS cash +100. Gross1000 + positive cash100 => denominator1100.
    usd = position("USD_SHARE", value=200, currency="USD")
    short = position("SHORT", value=-50)
    short["holding"]["quantity"] = -1
    unclassified = position("UNCOVERED", value=750)
    unclassified["stress_risk"].pop("currency_exposures")
    result = calculate([usd, short, unclassified], cashAccounts=[
        {"account_id": "usd", "currency": "USD", "value": -20},
        {"account_id": "ils", "currency": "ILS", "value": 100},
    ])
    rows = {row["key"]: row for row in result["exposures"]["currencies"]}
    assert result["exposures"]["denominator"] == 1100
    assert rows["USD"]["value"] == 180
    assert rows["ILS"]["value"] == 50
    assert rows["USD"]["weight_pct"] == pytest.approx(180 / 1100 * 100)
    assert rows["ILS"]["weight_pct"] == pytest.approx(50 / 1100 * 100)
    assert sum(row["weight_pct"] for row in rows.values()) < 100
    assert any(gap["code"] == "economic_fx" and gap["symbol"] == "UNCOVERED" for gap in result["gaps"])


def test_fully_mapped_net_currency_offsets_do_not_invent_missing_exposure():
    long = position("LONG", value=100)
    short = position("SHORT", value=-40)
    short["holding"]["quantity"] = -1
    result = calculate([long, short])
    exposure = result["exposures"]
    assert exposure["denominator"] == 140
    assert exposure["currencies"] == [{"key": "ILS", "value": 60, "weight_pct": pytest.approx(60 / 140 * 100)}]
    assert exposure["currency_unmapped"] == []
    assert sum(row["value"] for row in exposure["currency_sources"]) == 60


def test_primary_currency_values_include_every_position_without_economic_fx():
    usd = position("USD_SHARE", value=200, currency="USD")
    short = position("SHORT", value=-50)
    short["holding"]["quantity"] = -1
    uncovered = position("UNCOVERED", value=750)
    uncovered["stress_risk"].pop("currency_exposures")
    exposure = calculate([usd, short, uncovered], cashAccounts=[
        {"account_id": "usd", "currency": "USD", "value": -20},
        {"account_id": "qa", "currency": "ILS", "value": 100},
    ])["exposures"]
    rows = {row["currency"]: row for row in exposure["currency_values"]}
    assert (rows["USD"]["cash_value"], rows["USD"]["investment_value"], rows["USD"]["total_value"]) == (-20, 200, 180)
    assert (rows["ILS"]["cash_value"], rows["ILS"]["investment_value"], rows["ILS"]["total_value"]) == (100, 700, 800)
    assert exposure["currency_values_status"] == "complete"
    assert sum(row["value"] for row in exposure["currency_value_sources"]) == 980


@pytest.mark.parametrize("missing", ["cash", "investment", "source"])
def test_primary_currency_values_keep_missing_components_unknown(missing):
    item = position()
    cash = 10
    options = {}
    if missing == "cash":
        cash = None
    elif missing == "investment":
        item["holding"]["market_value"] = None
    else:
        options["sourceIssues"] = ["future_transactions"]
    exposure = calculate([item], cashAccounts=[{"account_id": "qa", "currency": "ILS", "value": cash}], **options)["exposures"]
    row = exposure["currency_values"][0]
    assert row["status"] == "unknown" and row["total_value"] is None
    assert row["cash_value"] == (None if missing == "cash" else 10)
    assert row["investment_value"] == (100 if missing == "cash" else None)
    assert exposure["currency_values_status"] == "incomplete"


def test_primary_values_use_option_mark_and_count_futures_collateral_once():
    option = position("OPTION", "OPTION", value=200)
    option["financial_risk"]["contract"] = {"kind": "option", "as_of": AS_OF, "notes": "Synthetic contract", "underlying_price": 100, "multiplier": 100, "maturity_date": "2027-11-20"}
    future = position("FUTURE", "FUTURE", value=50)
    future["financial_risk"]["contract"] = {
        "kind": "future", "as_of": AS_OF, "notes": "Synthetic contract", "underlying_price": 100,
        "futures_price": 100, "multiplier": 10, "maturity_date": "2027-11-20",
        "market_value_basis": "unsettled_pnl", "margin_account_id": "qa", "margin_posted": 100,
        "margin_in_cash": False,
    }
    result = calculate([option, future], cashAccounts=[{"account_id": "qa", "currency": "ILS", "value": 1000}])
    row = result["exposures"]["currency_values"][0]
    assert result["securities"][0]["notional"] == 10000
    assert result["securities"][1]["market_value"] == 150
    assert (row["cash_value"], row["investment_value"], row["total_value"]) == (1000, 350, 1350)


def test_primary_currency_values_retain_unidentified_currency_instead_of_dropping_it():
    item = position(currency="")
    rows = calculate([item])["exposures"]["currency_values"]
    assert len(rows) == 1 and rows[0]["currency"] == ""


def test_unknown_source_positions_keep_cash_only_currency_investments_unknown():
    exposure = calculate([], sourceIssues=["future_transactions"], cashAccounts=[
        {"account_id": "usd", "currency": "USD", "value": 100},
    ])["exposures"]
    row = exposure["currency_values"][0]
    assert row["cash_value"] == 100
    assert row["investment_value"] is None
    assert row["total_value"] is None


def browser_page(tmp_path, language, currency_case=False):
    page = cash_browser_document(tmp_path, language)
    items = [position(), position("DEBT", "BOND"), position("OPTION", "OPTION"), position("UNKNOWN", "UNCLASSIFIED")]
    items[2]["financial_risk"]["contract"] = {"kind": "option"}
    context = {"base_currency": "ILS", "observed_at": AS_OF, "financial_model": "financial-risk-assessment-v1",
               "accounts": [{"id": "qa", "account_id": "QA account", "type": "Investment", "currency": "ILS", "initial_cash": 100}],
               "items": items, "transactions": [], "registered_securities": [], "source_issues": [], "fx": {"quotes": []}}
    if currency_case:
        usd = position("USD_SHARE", value=50, currency="USD")
        usd["holding"]["account_id"] = "usd"
        short = position("SHORT", value=-50)
        short["holding"]["quantity"] = -1
        uncovered = position("UNCOVERED", value=750)
        uncovered["stress_risk"].pop("currency_exposures")
        context["items"] = [usd, short, uncovered]
        context["accounts"].append({"id": "usd", "account_id": "QA dollar", "type": "Investment", "currency": "USD", "initial_cash": -5})
        context["fx"] = {"quotes": [{"pair": "USD/ILS", "quote": {"rate": 4, "date": AS_OF}}]}
    source = tmp_path / "cash-app.js"
    setup = "\nqa.riskReady=false;const qaContext=" + json.dumps(context) + ";\n" + r'''
state.baseCurrency='ILS';state.financialSelection={threshold_pct:20,horizon_days:365,loss_definition:'drawdown'};
state.localAccounts=qaContext.accounts;state.items=qaContext.items;
api=async(path,options={})=>{qa.calls.push(path);if(options.method&&options.method!=='GET'){qa.posts.push(path);throw Error('QA rejects writes');}
 if(path.startsWith('/api/portfolio/financial-risk/context'))return structuredClone(qaContext);
 if(path.startsWith('/api/financial-risk/inputs'))return {security_key:'SHARE|QA|ILS',local_data:{},company:{},position_values:{},revision:0,identity_token:'synthetic'};
 if(path.startsWith('/api/financial-risk/funding'))return {account_id:'qa',currency:'ILS',data:{},revision:0};
 return {items:[]};};
openFinancialRisk().then(()=>{qa.riskReady=true;});
'''
    source.write_text(source.read_text() + setup)
    return page


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_actual_financial_table_distinguishes_inapplicable_from_unknown(tmp_path, chromium, language, width):
    command, evaluate = chromium
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": browser_page(tmp_path, language).as_uri()})
    browser_wait(evaluate, "window.qa?.riskReady===true||!!window.qa?.errors?.length")
    assert evaluate("qa.errors") == []
    assert evaluate("qa.riskReady")
    table = evaluate("(()=>{const row=[...$('financialRiskResults').querySelectorAll('tr')].find(row=>row.cells[0]?.textContent==='SHARE');const table=row.closest('table');return {headers:[...table.tHead.rows[0].cells].map(e=>e.textContent),rows:[...table.tBodies[0].rows].map(row=>[...row.cells].map(cell=>cell.textContent.trim()))};})()")
    rows = {row[0]: row for row in table["rows"]}
    na, unknown = ("Not applicable", "Unknown") if language == "en" else ("לא רלוונטי", "לא ידוע")
    assert rows["SHARE"][2] == na
    assert rows["SHARE"][5] == na
    assert rows["DEBT"][5] == unknown
    assert rows["OPTION"][2] == unknown
    assert rows["UNKNOWN"][2] == unknown
    assert rows["UNKNOWN"][5] == unknown
    assert "20/11/2026" in rows["SHARE"][3]
    if language == "he":
        assert "Derivative notional exposure" not in table["headers"]
        assert "Bond duration (years)" not in table["headers"]
        assert "Bond duration and derivative notional" not in evaluate("$('financialRiskResults').textContent")
    # Native scroll region makes the wide risk table available to keyboard users
    # while keeping the modal itself within the effective mobile viewport.
    dimensions = evaluate("(()=>{const card=$('financialRiskModal').querySelector('.modal-card'),r=card.getBoundingClientRect();return {width:innerWidth,left:r.left,right:r.right,client:card.clientWidth,scroll:card.scrollWidth,regions:[...$('financialRiskResults').querySelectorAll('.financial-risk-table-scroll')].map(e=>({tab:e.tabIndex,label:e.getAttribute('aria-label'),role:e.getAttribute('role')}))};})()")
    assert dimensions["width"] == width
    assert 0 <= dimensions["left"] < dimensions["right"] <= width
    assert dimensions["scroll"] <= dimensions["client"] + 1
    assert dimensions["regions"] and all(row["tab"] == 0 and row["label"] and row["role"] == "region" for row in dimensions["regions"])
    assert evaluate("qa.posts") == []
    evaluate("qa.tableRegion=[...$('financialRiskResults').querySelectorAll('tr')].find(row=>row.cells[0]?.textContent==='SHARE').closest('table').parentElement;qa.tableRegion.scrollIntoView({block:'center'});qa.tableRegion.focus();")
    assert evaluate("document.activeElement===qa.tableRegion")
    if width == 390:
        key, code = ("ArrowRight", 39) if language == "en" else ("ArrowLeft", 37)
        command("Input.dispatchKeyEvent", {"type": "keyDown", "key": key, "code": key, "windowsVirtualKeyCode": code})
        command("Input.dispatchKeyEvent", {"type": "keyUp", "key": key, "code": key, "windowsVirtualKeyCode": code})
        browser_wait(evaluate, "Math.abs(qa.tableRegion.scrollLeft)>0")
    (tmp_path / "financial-risk-table.png").write_bytes(base64.b64decode(command("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True})["data"]))


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_currency_table_explains_reporting_units_and_reconciles_inputs(tmp_path, chromium, language, width):
    command, evaluate = chromium
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": browser_page(tmp_path, language, currency_case=True).as_uri()})
    browser_wait(evaluate, "window.qa?.riskReady===true||!!window.qa?.errors?.length")
    assert evaluate("qa.errors") == []
    assert evaluate("qa.riskReady")
    data = evaluate("(()=>{const root=$('financialRiskResults');const e=[...root.querySelectorAll('table')].find(table=>[...table.querySelectorAll('thead th')].some(th=>th.textContent===t('Absolute net exposure / gross base'))).closest('details');e.open=true;qa.currencySection=e;const primary=[...root.querySelectorAll('details')].find(e=>e.firstElementChild?.textContent===t('Cash and investment values by currency'));primary.open=true;return{text:e.innerText,primary:{text:primary.innerText,rows:[...primary.querySelectorAll('tbody tr')].map(row=>[...row.cells].map(cell=>cell.textContent.trim()))},tables:[...e.querySelectorAll('table')].map(table=>{const headers=[...table.querySelectorAll('thead th')].map(th=>th.textContent);return{headers,kind:headers.includes(t('Contribution in reporting currency'))?'sources':headers.includes(t('Exposure valued in reporting currency'))?'unmapped':'other',rows:[...table.querySelectorAll('tbody tr')].map(row=>[...row.cells].map(cell=>cell.textContent.trim()))};}),model:financialRiskView.assessment.exposures};})()")
    rows = data["tables"][0]["rows"]
    assert any("180.00" in row[1] and "16.4%" in row[2] for row in rows)
    assert any("50.00" in row[1] and "4.5%" in row[2] for row in rows)
    assert "1,100.00" in data["text"]
    assert ("ILS" if language == "en" else "שקל חדש") in data["tables"][0]["headers"][1]
    primary = data["primary"]
    usd = next(row for row in primary["rows"] if "180.00" in row[3])
    assert "20.00" in usd[1] and ("-" in usd[1] or "−" in usd[1])
    assert "200.00" in usd[2]
    assert any("100.00" in row[1] and "700.00" in row[2] and "800.00" in row[3] for row in primary["rows"])
    assert "%" not in primary["text"]
    model = data["model"]
    assert model["denominator"] == 1100
    assert len(model["currency_sources"]) == 4
    sources = model["currency_sources"]
    assert sum(row["value"] for row in sources if row["currency"] == "USD") == 180
    assert sum(row["value"] for row in sources if row["currency"] == "ILS") == 50
    assert [(row["symbol"], row["value"]) for row in model["currency_unmapped"]] == [("UNCOVERED", 750)]
    sources_table = next(table for table in data["tables"] if table["kind"] == "sources")
    unmapped_table = next(table for table in data["tables"] if table["kind"] == "unmapped")
    assert len(sources_table["rows"]) == 4
    assert any(row[0] == "UNCOVERED" and "750.00" in row[2] for row in unmapped_table["rows"])
    if language == "he":
        for phrase in ["Currency amounts are net", "Percentage base:", "Offsetting positions", "Absolute net exposure", "Contribution in reporting", "Net exposure"]:
            assert phrase not in data["text"]
        for phrase in ["Cash and investment", "Cash and every", "This groups position values", "Unknown prices", "Investments"]:
            assert phrase not in primary["text"]
    inputs = evaluate("(()=>{const root=[...$('financialRiskResults').querySelectorAll('details')].find(e=>e.firstElementChild?.textContent===t('Show cash and investment inputs'));root.open=true;const tables=[...root.querySelectorAll('table')];const source=tables.find(table=>[...table.querySelectorAll('th')].some(th=>th.textContent===t('Value in reporting currency'))),fx=tables.find(table=>[...table.querySelectorAll('th')].some(th=>th.textContent===t('Currency pair')));const rows=table=>[...table.querySelectorAll('tbody tr')].map(row=>[...row.cells].map(cell=>cell.textContent.trim()));return{text:root.innerText,sources:rows(source),fx:rows(fx)};})()")
    assert len(inputs["sources"]) == 5
    assert sum("20/11/2026" in row[3] for row in inputs["sources"]) == 3
    assert inputs["fx"][0][0] == "USD/ILS"
    assert inputs["fx"][0][2] == "20/11/2026"
    if language == "he":
        for phrase in ["Local account ledger", "Saved exchange-rate inputs", "Value in reporting currency", "Observation date", "Unknown", "balance", "Currency pair", "Rate"]:
            assert phrase not in inputs["text"]
    assert evaluate("qa.posts") == []
    evaluate("[...$('financialRiskResults').querySelectorAll('details')].find(e=>e.firstElementChild?.textContent===t('Cash and investment values by currency')).scrollIntoView({block:'start'});")
    (tmp_path / "currency-values.png").write_bytes(base64.b64decode(command("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True})["data"]))
    evaluate("qa.currencySection.scrollIntoView({block:'start'});")
    (tmp_path / "currency-exposure.png").write_bytes(base64.b64decode(command("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True})["data"]))
    stale = evaluate("(()=>{financialRiskView.context.items[0].financial_risk.valuation_date='2026-07-31';renderFinancialRiskResults();const primary=[...$('financialRiskResults').querySelectorAll('details')].find(e=>e.firstElementChild?.textContent===t('Cash and investment values by currency'));return{text:primary.textContent,note:t('Uses saved position values. Some prices are missing or stale; see the security table for valuation dates.'),marker:t('Missing or stale valuation')};})()")
    assert stale["note"] in stale["text"]
    assert "31/07/2026" in stale["text"] and stale["marker"] in stale["text"]
    dates = evaluate("(()=>{const stamp=Date.parse('2026-11-20T00:00:00Z');return [{time:'invalid',date:'2026-11-20'},{time:stamp/1000},{time:stamp},{time:'invalid',date:'invalid'},{}].map(quote=>{financialRiskView.context.fx.quotes[0].quote={rate:4,...quote};renderFinancialRiskResults();const primary=[...$('financialRiskResults').querySelectorAll('details')].find(e=>e.firstElementChild?.textContent===t('Cash and investment values by currency'));const fx=[...primary.querySelectorAll('table')].find(table=>[...table.querySelectorAll('th')].some(th=>th.textContent===t('Currency pair')));return fx.tBodies[0].rows[0].cells[2].textContent;});})()")
    unknown = "Unknown" if language == "en" else "לא ידוע"
    assert dates == ["20/11/2026"] * 3 + [unknown] * 2
    assert evaluate("qa.posts") == []
