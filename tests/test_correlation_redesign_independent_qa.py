"""Independent correlation journeys using raw synthetic returns and real Chromium.

The fixtures render production markup, styles, translations and delegated handlers.
They use no runtime configuration, database, external provider or user browser.
"""
import json
import re
from datetime import date, timedelta
from pathlib import Path
from statistics import correlation
import time

import pytest

from test_native_account_history_qa import chromium
from test_shared_cash_risk_qa import app_functions


ROOT = Path(__file__).resolve().parents[1]


def evidence(count):
    """A mathematically consistent fixture, independent of app/correlation.py."""
    today = date(2026, 11, 20)
    changes = [.01, -.01, .01, -.01] * 10
    listings = [(name, "NASDAQ") for name in ["A_POS", "B_TWIN", "C_OPPOSITE", "D_ZERO",
                 "E_CONSTANT", "F_MISSING", "G_29", "H_30", "I_CONFLICT"]]
    listings += [("SAME", "NASDAQ"), ("SAME", "TASE")]
    listings += [(f"Z{i:02}", "NASDAQ") for i in range(count - len(listings))]
    assets, series = [], []
    for symbol, market in listings:
        raw = {"C_OPPOSITE": [-x for x in changes], "D_ZERO": [.01, .01, -.01, -.01] * 10,
               "E_CONSTANT": [0] * 40, "F_MISSING": [], "G_29": changes[-29:],
               "H_30": changes[-30:]}.get(symbol, changes)
        conflict = symbol == "I_CONFLICT"
        series.append({i: value for i, value in enumerate(raw, 40 - len(raw))} if not conflict else {})
        assets.append({"symbol": symbol, "stock_market": market, "name": f"Synthetic {symbol} fund",
                       "currency": "" if conflict else "ILS" if market == "TASE" else "USD",
                       "currency_conflict": conflict, "price_count": len(raw) + 1 if raw else 0,
                       "basis": "close" if symbol == "H_30" else "adjusted_close",
                       "source": "missing" if not raw else "local" if symbol == "H_30" else "cached",
                       "from": (today - timedelta(days=len(raw))).isoformat() if raw else None,
                       "to": today.isoformat() if raw else None})
    matrix = []
    for i, left in enumerate(series):
        row = []
        for j, right in enumerate(series):
            overlap = sorted(left.keys() & right.keys())
            x, y = [left[key] for key in overlap], [right[key] for key in overlap]
            status = "currency_conflict" if assets[i]["currency_conflict"] or assets[j]["currency_conflict"] else (
                "insufficient_history" if len(overlap) < 30 else
                "constant_returns" if len(set(x)) < 2 or len(set(y)) < 2 else "ok")
            row.append({"value": round(correlation(x, y), 6) if status == "ok" else None,
                        "observations": len(overlap), "status": status,
                        "from": (today - timedelta(days=40 - overlap[0])).isoformat() if overlap else None,
                        "to": (today - timedelta(days=39 - overlap[-1])).isoformat() if overlap else None})
        matrix.append(row)
    return {"status": "partial", "period": "1y", "from": "2025-11-20", "to": "2026-11-20",
            "asset_count": count, "pair_count": count * (count - 1) // 2,
            "usable_pairs": sum(matrix[i][j]["value"] is not None for i in range(count) for j in range(i + 1, count)),
            "assets": assets, "matrix": matrix,
            "accounts": [{"id": "a", "type": "Investment", "account_id": "Synthetic account"}]}


def document(tmp_path, language, count):
    source = (ROOT / "web/index.html").read_text()
    modal = source[source.index('    <div id="correlationModal"'):source.index('    <div id="riskHistoryModal"')]
    modal = modal.replace('id="correlationModal" class="modal" hidden', 'id="correlationModal" class="modal"')
    helpers = app_functions("esc", "fmt", "locale", "parseDateInput", "validIsoDate", "formatDate",
                            "bidiIsolate", "currencySymbol", "currencyName", "currencyDisplayLabel")
    currency_names = re.search(r"^const HEBREW_CURRENCY_NAMES = .*;$", (ROOT / "web/app.js").read_text(), re.M)[0]
    setup = ("const state={language:" + json.dumps(language) + "};const $=id=>document.getElementById(id);"
             "const t=text=>window.PortfolioI18n.translate(text,state.language);const accountLabel=row=>row.account_id;"
             "window.qa={errors:[]};addEventListener('error',e=>qa.errors.push(e.message));"
             "addEventListener('unhandledrejection',e=>qa.errors.push(String(e.reason)));"
             + currency_names + helpers + "const fixture=" + json.dumps(evidence(count))
             + ";const api=async()=>structuredClone(fixture);")
    css = tmp_path / "correlation.css"
    css.write_text(re.sub(r"@import\s+url\([^;]+;", "", (ROOT / "web/styles.css").read_text()))
    page = tmp_path / "correlation.html"
    page.write_text('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                    + f'<link rel="stylesheet" href="{css.as_uri()}"></head><body>' + modal
                    + f'<script src="{(ROOT / "web/i18n.js").as_uri()}"></script><script>' + setup + "</script>"
                    + f'<script src="{(ROOT / "web/correlation-ui.js").as_uri()}"></script>'
                    + "<script>window.PortfolioI18n.applyToDocument(state.language);loadCorrelation().then(()=>qa.ready=true);</script></body></html>")
    return page


def ready(tmp_path, chromium, language, count=25, width=1440):
    command, evaluate = chromium
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": document(tmp_path, language, count).as_uri()})
    deadline = time.monotonic() + 10
    while not evaluate("window.qa?.ready || window.qa?.errors?.length") and time.monotonic() < deadline:
        time.sleep(.03)
    assert evaluate("qa.errors") == []
    assert evaluate("qa.ready") is True
    return command, evaluate


def enter(command):
    for kind in ("keyDown", "keyUp"):
        command("Input.dispatchKeyEvent", {"type": kind, "key": "Enter", "code": "Enter",
                                           "windowsVirtualKeyCode": 13, "text": "\r", "unmodifiedText": "\r"})


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_keyboard_paging_boundary_filters_and_detail_recovery(tmp_path, chromium, language, width):
    command, evaluate = ready(tmp_path, chromium, language, width=width)
    assert evaluate("document.querySelectorAll('.correlation-pairs tbody tr').length") == 20
    evaluate("document.querySelector('[data-correlation-page-action=next]').focus()")
    for expected in (1, 2):
        enter(command)
        assert evaluate("correlationView.page") == expected
        assert evaluate("document.activeElement.dataset.correlationPageAction") == "next"
    # The last-page action must not silently become Previous on another Enter.
    for _ in range(12):
        enter(command)
    assert evaluate("correlationView.page") == 14
    assert evaluate("document.activeElement.id") == "correlationPageStatus"
    enter(command)
    assert evaluate("correlationView.page") == 14
    evaluate("document.querySelector('[data-correlation-page-action=previous]').focus()")
    for _ in range(14):
        enter(command)
    assert evaluate("correlationView.page") == 0
    assert evaluate("document.activeElement.id") == "correlationPageStatus"
    enter(command)
    assert evaluate("correlationView.page") == 0
    evaluate("$('correlationSecurity').value='0';$('correlationSecurity').dispatchEvent(new Event('change',{bubbles:true}));"
             "$('correlationSort').value='zero';$('correlationSort').dispatchEvent(new Event('change',{bubbles:true}));")
    assert evaluate("document.querySelector('[data-correlation-pair]').dataset.correlationPair") == "0,3"
    assert evaluate("document.querySelector('.correlation-number').textContent") == "0"
    evaluate("document.querySelector('[data-correlation-pair=\"0,3\"]').click()")
    assert evaluate("document.activeElement.id") == "correlationPairDetails"
    assert evaluate("$('correlationPairDetails').textContent.includes('40')")
    evaluate("document.querySelector('[data-correlation-mode=matrix]').click();document.querySelector('[data-correlation-dismiss]').click()")
    assert evaluate("document.activeElement.dataset.correlationPair") == "0,3"
    assert evaluate("document.querySelectorAll('.correlation-cell[tabindex=\"0\"]').length") == 1
    evaluate("document.querySelector('[data-correlation-pair=\"0,3\"]').click();document.querySelector('[data-correlation-mode=history]').click();document.querySelector('[data-correlation-dismiss]').click()")
    assert evaluate("document.activeElement.dataset.correlationMode") == "history"
    evaluate("document.querySelector('[data-correlation-mode=pairs]').click();$('correlationSecurity').value='5';$('correlationSecurity').dispatchEvent(new Event('change',{bubbles:true}));")
    missing = "לא זמין" if language == "he" else "Unavailable"
    assert evaluate(f"document.querySelector('.correlation-pairs').textContent.includes({json.dumps(missing)})")
    geometry = evaluate("(()=>{const c=document.querySelector('.correlation-card');return {scroll:c.scrollWidth,client:c.clientWidth,body:document.body.scrollWidth,width:innerWidth}})()")
    assert geometry["scroll"] <= geometry["client"] + 1
    assert geometry["body"] <= width
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language", ["en", "he"])
@pytest.mark.parametrize("count", [25, 60])
def test_full_print_scope_keeps_all_unique_pairs_and_identity_lookup(tmp_path, chromium, language, count):
    _, evaluate = ready(tmp_path, chromium, language, count=count)
    evaluate("$('correlationSecurity').value='5';$('correlationSecurity').dispatchEvent(new Event('change',{bubbles:true}));"
             "document.querySelector('[data-correlation-mode=history]').click();"
             "qa.report=new DOMParser().parseFromString(buildCorrelationPrintReport(),'text/html')")
    report = evaluate("""(()=>{const d=qa.report,rows=[...d.querySelectorAll('.correlation-pairs tbody tr')];return {
      labels:rows.map(row=>[...row.querySelectorAll('th bdi')].map(x=>x.textContent)),
      values:rows.map(row=>row.cells[1].textContent),observations:rows.map(row=>row.cells[2].textContent),
      histories:d.querySelectorAll('.correlation-history tbody tr').length,
      fullNameCount:d.body.textContent.split('Synthetic A_POS fund').length-1,
      date:d.body.textContent.includes('20/11/2025'),direction:d.documentElement.dir,
      method:d.querySelector('.method').textContent,scope:d.querySelector('header+p').textContent};})()""")
    assert len(report["labels"]) == count * (count - 1) // 2
    identities = [tuple(row) for row in report["labels"]]
    assert all(len(row) == 2 and row[0] != row[1] for row in identities)
    assert len(set(identities)) == len(identities)
    assert any("SAME · NASDAQ" in row for row in identities)
    assert any("SAME · TASE" in row for row in identities)
    assert any(value == "0" for value in report["values"])
    assert any(("לא זמין" if language == "he" else "Unavailable") in value for value in report["values"])
    assert "29" in report["observations"] and "30" in report["observations"]
    assert report["histories"] == count and report["fullNameCount"] == 1
    assert report["date"] is True and report["direction"] == ("rtl" if language == "he" else "ltr")
    assert ("Pearson" if language == "en" else "פירסון") in report["method"]
    assert ("full names" if language == "en" else "השמות המלאים") in report["scope"]
    assert evaluate("qa.errors") == []
