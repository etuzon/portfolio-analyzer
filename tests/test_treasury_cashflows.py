"""Public Treasury terms versus cash-flow inputs, frozen at 23/11/2026."""
from copy import deepcopy
from datetime import date
import json
from pathlib import Path

import httpx
import pytest

from app.risk_input_sources import PublicRiskAPIs
from app.treasury_cashflows import fed_business_day, fixed_coupon_cashflows
from test_risk_input_retrieval import environment, record

FIXTURES = Path(__file__).parent / "fixtures"
RAW = json.loads((FIXTURES / "treasury_91282CKD2.json").read_text())[0]
XML = (FIXTURES / "treasury_A_20240222_4.xml").read_text()
AS_OF = date(2026, 11, 23)
EXPECTED = [{"date": day,"amount": amount} for day,amount in (
    ("2027-03-01",2.125),("2027-08-31",2.125),("2028-02-29",2.125),
    ("2028-08-31",2.125),("2029-02-28",102.125))]


def test_official_coupon_anchor_and_fed_calendar_recover_complete_future_cashflows():
    assert fixed_coupon_cashflows(RAW,as_of=AS_OF,first_payment="2024-08-31") == EXPECTED
    # Payment has rolled beyond the contractual due date, without extra interest.
    assert fixed_coupon_cashflows(RAW,as_of=date(2027,2,28),first_payment="2024-08-31") == EXPECTED
    assert fixed_coupon_cashflows(RAW,as_of=date(2027,3,1),first_payment="2024-08-31") == EXPECTED[1:]
    assert fixed_coupon_cashflows(RAW,as_of=date(2029,2,28),first_payment="2024-08-31") is None


@pytest.mark.parametrize("day,expected",[("2027-02-15","2027-02-16"),("2027-07-05","2027-07-06"),
    ("2027-12-31","2027-12-31"),("2028-01-01","2028-01-03"),("2026-04-03","2026-04-03")])
def test_federal_reserve_calendar_is_not_nyse_or_federal_employee_calendar(day,expected):
    assert fed_business_day(date.fromisoformat(day)).isoformat() == expected


@pytest.mark.parametrize("changes",[
    {"callable":"Yes"},{"callable":""},{"floatingRate":"Yes"},{"inflationProtected":"Yes"},
    {"securityType":"Bill"},{"frequencyOfInterestPayments":"Quarterly"},{"firstInterestPaymentLength":"Long"},
    {"interestRate":"NaN"},{"interestRate":"0"},{"standardInterestPayment":"22"},
    {"datedDate":"2024-03-01"},{"issueDate":"2027-01-01"},
])
def test_ineligible_or_incomplete_terms_do_not_generate_a_schedule(changes):
    assert fixed_coupon_cashflows({**RAW,**changes},as_of=AS_OF,first_payment="2024-08-31") is None


def test_missing_or_conflicting_first_payment_and_reopening_do_not_reset_coupon_anchor():
    for first in (None,"bad","2024-08-28","2025-02-28","2025-08-31"):
        assert fixed_coupon_cashflows(RAW,as_of=AS_OF,first_payment=first) is None
    reopened = {**RAW,"issueDate":"2024-03-29","reopening":"Yes"}
    assert fixed_coupon_cashflows(reopened,as_of=AS_OF,first_payment="2024-08-31") == EXPECTED


def api_result(monkeypatch,*,xml=XML):
    class FrozenDate(date):
        @classmethod
        def today(cls):return AS_OF
    monkeypatch.setattr("app.risk_input_sources.date",FrozenDate)
    requests=[]
    def fetch(request):
        requests.append(str(request.url))
        if request.url.path.endswith('.xml'):
            return httpx.Response(200,text=xml)
        return httpx.Response(200,json=[deepcopy(RAW)])
    candidate={"symbol":"91282CKD2","asset_class":"BOND","currency":"USD","stock_market":"MANUAL"}
    return PublicRiskAPIs(transport=httpx.MockTransport(fetch)).fetch(candidate),requests


def test_api_recovers_supported_terms_with_two_bounded_primary_reads_and_preserves_market_gaps(monkeypatch):
    result,requests=api_result(monkeypatch)
    fields={row['field']:row for row in result['records']}
    assert result['status']=='updated' and result['requests']==2 and len(requests)==2
    assert fields['plain_nominal_noncallable']['value'] is True
    assert fields['zero_coupon_confirmed']['value'] is False
    assert fields['pricing_model']['value']=='cashflows_continuous'
    assert fields['cashflows']['value']==EXPECTED
    assert len(fields['cashflows']['derivation_sources'])==2
    assert 'continuous_yield' not in fields and 'current_spread_bps' not in fields
    assert len(result['sources'])==2


@pytest.mark.parametrize('xml',[XML.replace('91282CKD2','91282CKD3'),XML.replace('2024-08-31','2024-08-28'),
    '<error>Access denied</error>','<!DOCTYPE invalid><error/>'])
def test_unreadable_or_wrong_issue_announcement_keeps_static_terms_without_inventing_cashflows(monkeypatch,xml):
    result,_=api_result(monkeypatch,xml=xml)
    fields={row['field']:row['value'] for row in result['records']}
    assert result['status']=='updated' and fields['plain_nominal_noncallable'] is True
    assert 'cashflows' not in fields and 'pricing_model' not in fields


def test_captured_remaining_cashflows_cannot_rewrite_earlier_contexts_and_drop_paid_legs(environment):
    _,inventory,inputs=environment
    cashflow=record('cashflows',EXPECTED,as_of='2024-02-29',basis='derived_treasury_contract')
    cashflow['derivation_as_of']='2026-11-23'
    inputs.publish_evidence(inventory[0],[cashflow])
    assert 'cashflows' not in inputs.read(inventory[0],as_of='2026-11-22')['parameters']
    assert inputs.read(inventory[0],as_of='2026-11-23')['parameters']['cashflows']==EXPECTED
    assert inputs.read(inventory[0],as_of='2027-03-01')['parameters']['cashflows']==EXPECTED[1:]


def test_conflicting_same_cusip_terms_are_rejected_independently_of_row_order():
    conflict={**RAW,'interestRate':'5.000','standardInterestPayment':'25.000'}
    candidate={'symbol':'91282CKD2','asset_class':'BOND','currency':'USD','stock_market':'MANUAL'}
    for rows in ([RAW,conflict],[conflict,RAW]):
        result=PublicRiskAPIs(transport=httpx.MockTransport(lambda _:httpx.Response(200,json=rows))).fetch(candidate)
        assert result['records']==[] and result['code']=='source_terms_conflicting'
        assert result['requests']==1


def test_consistent_reopenings_and_numeric_formatting_are_not_conflicts(monkeypatch):
    class FrozenDate(date):
        @classmethod
        def today(cls):return AS_OF
    monkeypatch.setattr('app.risk_input_sources.date',FrozenDate)
    reopened={**RAW,'issueDate':'2024-03-29T00:00:00','interestRate':'4.25','standardInterestPayment':'21.25'}
    xml=XML.replace('<IssueDate>2024-02-29</IssueDate>','<IssueDate>2024-03-29</IssueDate>')
    def fetch(request):
        return httpx.Response(200,text=xml) if request.url.path.endswith('.xml') else httpx.Response(200,json=[RAW,reopened])
    result=PublicRiskAPIs(transport=httpx.MockTransport(fetch)).fetch({
        'symbol':'91282CKD2','asset_class':'BOND','currency':'USD','stock_market':'MANUAL'})
    assert next(row['value'] for row in result['records'] if row['field']=='cashflows')==EXPECTED
