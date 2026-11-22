"""Annual discovery and exact-issuer spelling regressions.

Fixtures represent issuer-registry/cover shapes; no private app records or
network/model calls are used. Financial allocation expectations remain empty.
"""
from copy import deepcopy
from datetime import date, timedelta

import httpx
import pytest

from app.risk_input_sources import PublicRiskAPIs, SEC_TICKERS, extract_risk_records


def item(name="Example Holdings Inc", symbol="EXM", cik=1234567):
    return {"security_key": f"{symbol}|NYSE|USD", "symbol": symbol, "stock_market": "NYSE", "currency": "USD",
        "asset_class": "EQUITY", "name": name, "researched_issuer_name": name, "researched_issuer_id": f"sec:{cik}"}


def filing(form, days, *, period_days=90, sequence=1, document=None):
    return {"form": form, "filingDate": (date.today()-timedelta(days=days)).isoformat(),
        "reportDate": (date.today()-timedelta(days=period_days)).isoformat(),
        "accessionNumber": f"0001234567-26-{sequence:06d}", "primaryDocument": document or f"report{sequence}.htm"}


def fetch_manifest(filings, candidate=None):
    candidate = candidate or item()
    payload = {"cik": 1234567, "name": candidate["name"], "tickers": [candidate["symbol"]], "exchanges": ["NYSE"],
        "filings": {"recent": {key: [row.get(key) for row in filings] for key in
            ("form", "filingDate", "reportDate", "accessionNumber", "primaryDocument")}}}
    calls = []
    def response(request):
        calls.append(request)
        if str(request.url) == SEC_TICKERS:
            return httpx.Response(200, json={"fields": ["cik", "name", "ticker", "exchange"],
                "data": [[1234567, candidate["name"], candidate["symbol"], "NYSE"]]})
        return httpx.Response(200, json=payload)
    result = PublicRiskAPIs(transport=httpx.MockTransport(response)).fetch(candidate)
    assert result["status"] == "updated" and result["requests"] == len(calls) == 2
    return next((record["value"] for record in result["records"] if record["field"] == "filing_sources"), [])


def test_new_quarters_retain_latest_annual_business_and_fx_foundation():
    filings = [filing("10-Q", 5, period_days=30, sequence=1), filing("10-Q", 95, period_days=120, sequence=2),
        filing("10-Q", 185, period_days=210, sequence=3), filing("10-K", 250, period_days=300, sequence=4),
        filing("10-K", 600, period_days=665, sequence=5)]
    manifest = fetch_manifest(filings)
    assert [row["form"] for row in manifest] == ["10-K", "10-Q", "10-Q"]
    assert manifest[0]["primary_document"] == "report4.htm"
    assert all(row["issuer_id"] == "sec:1234567" and row["period_binding"] == "report_period" for row in manifest)
    assert [row["as_of"] for row in manifest] == [filings[index]["reportDate"] for index in (3, 0, 1)]


@pytest.mark.parametrize("annual", ["20-F", "40-F"])
def test_foreign_reporting_regime_keeps_annual_and_6k_without_relabeling_cover_date(annual):
    filings = [filing("6-K", 2, sequence=1), filing("6-K", 3, sequence=2),
        filing(annual, 200, period_days=300, sequence=3)]
    filings[1]["reportDate"] = ""
    manifest = fetch_manifest(filings)
    assert [row["form"] for row in manifest] == [annual, "6-K", "6-K"]
    assert all(row["as_of"] is None and row["period_binding"] == "document_required" for row in manifest[1:])
    assert manifest[1]["report_date"] == filings[0]["reportDate"]
    assert manifest[2]["report_date"] is None


def test_late_old_year_amendment_does_not_evict_newer_annual_and_current_amendment_is_retained():
    filings = [filing("10-K/A", 2, period_days=665, sequence=1),
        filing("10-K/A", 4, period_days=300, sequence=2), filing("10-Q", 5, period_days=30, sequence=3),
        filing("10-K", 200, period_days=300, sequence=4)]
    manifest = fetch_manifest(filings)
    assert [row["primary_document"] for row in manifest] == ["report4.htm", "report2.htm", "report3.htm"]
    assert len(manifest) <= 4


@pytest.mark.parametrize("corruption", [
    {"primaryDocument": "../foreign.htm"}, {"primaryDocument": "https://evil.example/report.htm"},
    {"accessionNumber": "../../../1"}, {"accessionNumber": "0001234567-26-000001/other"},
    {"filingDate": "2099-01-01"}, {"reportDate": "2099-01-01"},
])
def test_untrusted_or_future_annual_metadata_is_not_registered(corruption):
    assert fetch_manifest([{**filing("20-F", 100, sequence=1), **corruption}]) == []


def source_and_candidate(name, cover, *, cik=1234567):
    candidate = item(name=name, cik=cik)
    url = f"https://www.sec.gov/Archives/edgar/data/{cik}/000123456726000001/annual.htm"
    candidate["source_evidence"] = [{"field": "filing_sources", "value": [{"url": url}]}]
    return {"url": url, "text": cover + "\n(Exact name of registrant as specified in its charter)\n\n"
        "All of our operations are conducted in Canada.", "observation_date": date.today().isoformat(),
        "retrieved_at": "2026-11-21T10:00:00Z"}, candidate


@pytest.mark.parametrize("name,cover", [("CARTERS INC", "CARTER’S, INC."),
    ("FARMERS NATIONAL BANC CORP /OH/", "**Farmers National Banc Corp.**")])
def test_bound_registry_punctuation_and_jurisdiction_variants_use_exact_cover_name(name, cover):
    source, candidate = source_and_candidate(name, cover)
    records = extract_risk_records(source, candidate)
    assert next(row["value"] for row in records if row["field"] == "issuer_id") == "sec:1234567"
    assert any(row["field"] == "country_code" and row["value"] == "CA" for row in records)
    assert not any(row["field"] == "currency_exposures" for row in records)


@pytest.mark.parametrize("mutation", ["wrong_cik", "unregistered_document", "wrong_legal_subject"])
def test_name_variants_never_bypass_exact_issuer_document_and_complete_name_binding(mutation):
    source, candidate = source_and_candidate("FARMERS NATIONAL BANC CORP /OH/", "Farmers National Banc Corp.")
    if mutation == "wrong_cik": source["url"] = source["url"].replace("/1234567/", "/9999999/")
    if mutation == "unregistered_document": source["url"] = source["url"].replace("annual.htm", "other.htm")
    if mutation == "wrong_legal_subject": source["text"] = source["text"].replace("Farmers National Banc Corp.", "Farmers National Bank Holdings Corp.")
    assert extract_risk_records(source, candidate) == []


def test_short_local_name_requires_verified_issuer_domain_and_exact_heading():
    candidate = {"symbol": "1101534", "name": "סלקום", "verified_issuer_domains": ["issuer.example"]}
    source = {"url": "https://issuer.example/report", "text": "סלקום\nAll of our operations are conducted in Israel.",
        "observation_date": date.today().isoformat(), "retrieved_at": "2026-11-21T10:00:00Z"}
    assert any(row["field"] == "issuer_id" for row in extract_risk_records(source, candidate))
    assert extract_risk_records({**source, "text": "Research about סלקום\nAll of our operations are conducted in Israel."}, candidate) == []
    assert extract_risk_records(source, {**candidate, "verified_issuer_domains": []}) == []
    assert extract_risk_records({**source, "url": "https://treasurydirect.gov/report"}, candidate) == []
