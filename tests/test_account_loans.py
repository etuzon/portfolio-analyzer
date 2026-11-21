"""Synthetic account loan ledger: calendar, cents, atomicity and provenance."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from uuid import uuid4

import pytest

from app import account_loans as loans
from app.local_portfolio import LocalPortfolioStore


@pytest.fixture
def env(tmp_path, monkeypatch):
    clock = [date(2026, 1, 1)]
    monkeypatch.setattr(loans, "today", lambda: clock[0])
    store = LocalPortfolioStore(tmp_path / "local.sqlite")
    account = store.save_account({"type":"Investment","location":"Israel","currency":"ILS","initial_cash":20000,
        "persons":[{"name":"Synthetic","birth_date":"01/01/1980"}]})
    return store, loans.AccountLoans(store), account, clock


def create(service, account, **overrides):
    return service.create({"request_id":str(uuid4()),"account_id":account["id"],"name":"Loan",
        "opening_mode":"existing","opening_principal":10000,"start_date":"2026-01-01","annual_rate":.12,
        **overrides})


def pay(service, loan, **overrides):
    return service.pay(loan["id"], {"request_id":str(uuid4()),"expected_revision":loan["revision"],
        "payment_date":"2026-02-01","amount":1000,**overrides})


def test_no_loans_is_authoritative_zero_with_no_annual_cost(env):
    store,service,account,clock=env
    summary=store.list_accounts()[0]["loan_summary"]
    assert summary["principal"]==summary["total_due"]==0
    assert summary["annual_interest_estimate"] is None
    assert summary["annual_interest_status"]=="not_applicable"
    assert summary["complete"] is True


def test_multiple_new_and_existing_loans_do_not_double_credit(env):
    store,service,account,clock=env
    old=create(service,account)
    new=create(service,account,opening_mode="new",opening_principal=3000)
    assert store.account_cash_balance(account["id"])["cash"]==23000
    summary=store.list_accounts()[0]["loan_summary"]
    assert summary["loan_count"]==2 and summary["principal"]==13000
    assert len(summary["loan_ids"])==2
    assert service.get(old["id"])["history"][0]["cash_change"]==0
    assert service.get(new["id"])["history"][0]["cash_change"]==3000


def test_interest_first_raw_financial_example_and_idempotency(env):
    store,service,account,clock=env
    loan=create(service,account)
    clock[0]=date(2026,2,1)
    payload={"request_id":str(uuid4()),"expected_revision":loan["revision"],"payment_date":"01/02/2026","amount":1000}
    result=service.pay(loan["id"],payload)
    event=result["history"][-1]
    assert event["interest"]==101.92 and event["principal"]==898.08
    assert result["principal"]==9101.92 and result["accrued_interest"]==0
    assert store.account_cash_balance(account["id"])["cash"]==19000
    assert service.pay(loan["id"],payload)["revision"]==result["revision"]
    assert len(store.list_transactions())==2
    assert store.trade_history()["items"]==[]
    assert not store.holdings(include_closed=True)


def test_rate_change_segments_interest_and_keeps_audit(env):
    store,service,account,clock=env
    loan=create(service,account)
    clock[0]=date(2026,1,16)
    loan=service.update(loan["id"],{"expected_revision":loan["revision"],"effective_date":"2026-01-16",
        "name":"Renamed","annual_rate":.06,"payment_frequency":"none"})
    clock[0]=date(2026,2,1)
    result=pay(service,loan)
    assert result["history"][-1]["interest"]==75.62
    assert result["principal"]==9075.62
    assert [event["kind"] for event in result["history"]]==["opening","terms_changed","payment"]


def test_underpayment_never_capitalizes_interest(env):
    store,service,account,clock=env
    loan=create(service,account)
    clock[0]=date(2026,2,1)
    result=pay(service,loan,amount=5)
    assert result["principal"]==10000 and result["accrued_interest"]==96.92
    clock[0]=date(2026,2,2)
    after=service.get(loan["id"])
    assert after["principal"]==10000
    assert after["accrued_interest"]==100.21


def test_overpayment_caps_cash_and_closes_balance(env):
    store,service,account,clock=env
    loan=create(service,account)
    clock[0]=date(2026,2,1)
    result=pay(service,loan,amount=12000)
    assert result["status"]=="paid" and result["total_due"]==0
    assert result["history"][-1]["amount"]==10101.92
    assert store.account_cash_balance(account["id"])["cash"]==pytest.approx(9898.08)
    archived=service.archive(loan["id"],{"expected_revision":result["revision"]})
    assert archived["status"]=="archived" and len(archived["history"])==3


def test_month_end_anchor_does_not_drift_and_catchup_is_idempotent(env):
    store,service,account,clock=env
    loan=create(service,account,annual_rate=0,payment_amount=100,payment_frequency="monthly",first_payment_date="2026-01-31")
    clock[0]=date(2026,3,31)
    assert service.process_due()["payments_posted"]==3
    result=service.get(loan["id"])
    assert [e["date"] for e in result["history"] if e["kind"]=="payment"]==["2026-01-31","2026-02-28","2026-03-31"]
    assert result["principal"]==9700
    assert service.process_due()["payments_posted"]==0
    assert result["next_payment_date"]=="2026-04-30"
    assert len(store.list_transactions())==3


def test_concurrent_due_catchup_never_double_posts(env):
    store,service,account,clock=env
    loan=create(service,account,annual_rate=0,payment_amount=100,payment_frequency="weekly",first_payment_date="2026-01-08")
    clock[0]=date(2026,1,22)
    with ThreadPoolExecutor(max_workers=4) as pool:
        counts=list(pool.map(lambda _:service.process_due()["payments_posted"],range(4)))
    assert sum(counts)==3
    assert len(store.list_transactions())==3
    assert service.get(loan["id"])["principal"]==9700


def test_schedule_edit_same_due_date_does_not_duplicate_debit(env):
    store,service,account,clock=env
    loan=create(service,account,annual_rate=0,payment_amount=100,payment_frequency="monthly",first_payment_date="2026-01-01")
    assert loan["principal"]==9900
    edited=service.update(loan["id"],{"expected_revision":loan["revision"],"effective_date":"2026-01-01","annual_rate":0,
        "payment_amount":200,"payment_frequency":"monthly","first_payment_date":"2026-01-01"})
    assert edited["principal"]==9900
    clock[0]=date(2026,2,1)
    service.process_due()
    assert service.get(loan["id"])["principal"]==9700
    assert len(store.list_transactions())==2


def test_cas_and_invalid_requests_leave_cash_untouched(env):
    store,service,account,clock=env
    loan=create(service,account)
    with pytest.raises(loans.LoanError,match="loan_revision_conflict"):
        service.update(loan["id"],{"expected_revision":0,"effective_date":"2026-01-01","annual_rate":0})
    with pytest.raises(loans.LoanError,match="loan_future_payment"):
        pay(service,loan)
    assert not store.list_transactions()
    assert service.get(loan["id"])["revision"]==1


def test_create_request_replay_and_conflict(env):
    store,service,account,clock=env
    payload={"request_id":str(uuid4()),"account_id":account["id"],"name":"New","opening_mode":"new","opening_principal":1000,"start_date":"2026-01-01","annual_rate":0}
    first=service.create(payload)
    assert service.create(payload)["id"]==first["id"]
    with pytest.raises(loans.LoanError,match="loan_request_conflict"):
        service.create({**payload,"opening_principal":2000})
    assert len(store.list_transactions())==1


def test_loan_cash_postings_cannot_be_edited_or_deleted_as_trades(env):
    store,service,account,clock=env
    loan=create(service,account,opening_mode="new")
    tx=store.list_transactions()[0]
    with pytest.raises(ValueError):store.delete_transaction(tx["id"])
    with pytest.raises(ValueError):store.update_transaction(tx["id"],{})
    assert not store.list_accounts()[0]["can_delete"]


def test_backup_roundtrip_keeps_loans_events_and_cash(env,tmp_path):
    store,service,account,clock=env
    loan=create(service,account,opening_mode="new")
    clock[0]=date(2026,2,1)
    loan=pay(service,loan)
    target=LocalPortfolioStore(tmp_path/"restore.sqlite")
    target.import_data(store.export_data())
    restored=loans.AccountLoans(target).get(loan["id"])
    assert restored["total_due"]==loan["total_due"]
    assert restored["history"]==loan["history"]
    assert target.account_cash_balance(account["id"])["cash"]==29000


def test_nav_neutral_principal_and_interest_cost_in_reports_and_trends(env):
    store,service,account,clock=env
    # Marking a new loan increases cash and liability equally.
    loan=create(service,account,opening_mode="new")
    report=store.reports()
    assert report["value"]==20000 and report["profit"]==0
    clock[0]=date(2026,2,1)
    before=service.get(loan["id"])
    report_before=store.reports()
    assert report_before["value"]==19898.08
    loan=pay(service,loan)
    report_after=store.reports()
    assert report_after["value"]==report_before["value"]
    assert report_after["profit"]==-101.92
    points=store.account_trends({"account_id":account["id"],"from":"2026-01-01","to":"2026-02-01"})["accounts"][0]["points"]
    assert points[-1]["value"]==19898.08
    assert points[-1]["cash"]==29000
    assert points[-1]["profit"]==-101.92


def test_balance_correction_retains_posted_history_and_future_interest(env):
    store,service,account,clock=env
    loan=create(service,account)
    clock[0]=date(2026,2,1)
    paid=pay(service,loan)
    original_events=paid["history"]
    payload={"request_id":str(uuid4()),"expected_revision":paid["revision"],"correction_date":"2026-02-01",
        "principal":8000,"accrued_interest":10,"notes":"Correct statement balance"}
    fixed=service.correct_balance(loan["id"],payload)
    assert fixed["principal"]==8000 and fixed["accrued_interest"]==10
    assert fixed["history"][:-1]==original_events
    assert fixed["history"][-1]["cash_change"]==0
    assert store.account_cash_balance(account["id"])["cash"]==19000
    assert fixed["interest_accrued_since_opening"]==101.92
    clock[0]=date(2026,2,2)
    later=service.get(loan["id"])
    assert later["accrued_interest"]==12.63
    assert service.correct_balance(loan["id"],payload)["revision"]==fixed["revision"]
    with pytest.raises(loans.LoanError,match="loan_payment_before_posted_history"):
        pay(service,later,payment_date="2026-01-31")


def test_explicit_cash_correction_and_actor_are_auditable(env):
    store,_,account,clock=env
    service=loans.AccountLoans(store,actor={"id":"synthetic-operator","username":"qa"})
    loan=create(service,account,opening_mode="new")
    fixed=service.correct_balance(loan["id"],{"request_id":str(uuid4()),"expected_revision":loan["revision"],
        "correction_date":"2026-01-01","principal":9000,"accrued_interest":0,
        "cash_change":-1000,"notes":"Correct opening statement"})
    assert fixed["history"][-1]["actor"]=={"kind":"user","id":"synthetic-operator","username":"qa"}
    assert fixed["history"][-1]["cash_change"]==-1000
    assert store.reports()["value"]==20000
    assert store.reports()["profit"]==0


def test_scheduler_daily_interest_invalidation_without_installments(env,monkeypatch):
    from app import main
    store,service,account,clock=env
    create(service,account)
    notifications=[]
    monkeypatch.setattr(main,"local_store",store)
    monkeypatch.setattr(main,"_loan_accrual_day",None)
    monkeypatch.setattr(main,"clear_portfolio_cache",lambda:notifications.append(True))
    assert main.run_account_loan_payments()["accrual_date_changed"] is True
    assert main.run_account_loan_payments()["accrual_date_changed"] is False
    clock[0]=date(2026,1,2)
    assert main.run_account_loan_payments()["accrual_date_changed"] is True
    assert len(notifications)==2 and not store.list_transactions()
    assert store.list_accounts()[0]["loan_summary"]["accrued_interest"]==3.29


@pytest.mark.parametrize("bad",[None,True,"nan",float("inf")])
def test_rate_must_be_explicit_finite_and_not_boolean(env,bad):
    store,service,account,clock=env
    with pytest.raises(loans.LoanError):
        create(service,account,annual_rate=bad)
    assert not service.list()["items"]


def test_loan_posting_failure_rolls_back_every_side_effect(env,monkeypatch):
    store,service,account,clock=env
    def fail(*args,**kwargs):raise RuntimeError("synthetic event failure")
    monkeypatch.setattr(service,"_event",fail)
    with pytest.raises(RuntimeError):create(service,account,opening_mode="new")
    assert not service.list()["items"] and not store.list_transactions()


def test_loan_postings_survive_external_cash_import(env):
    store,service,account,clock=env
    account=store.save_account({**account,"account_id":"synthetic-cash-import"})
    create(service,account,opening_mode="new")
    result=store.import_external([], [{"account":"synthetic-cash-import","currency":"ILS","cash":99999}])
    assert result["account_cash_preserved"]==1
    assert store.account_cash_balance(account["id"])["cash"]==30000


def test_performance_snapshot_subtracts_debt_and_excludes_financing_flows(env):
    from app import risk_performance
    store,service,account,clock=env
    loan=create(service,account,opening_mode="new")
    snapshot=risk_performance.capture({"accounts":store.list_accounts(),"items":[],"transactions":store.list_transactions(),
        "fx":{"quotes":[]},"base_currency":"ILS"},"2026-01-01T10:00:00Z")
    row=snapshot["accounts"][0]
    assert row["equity"]==20000 and row["cash"]==30000
    assert row["ledger_rows"][0]["signed_external_flow"]==0
    assert row["loan_liability"]["total_due"]==10000
    observation={"reset_epoch":"initial","observed_at":"2026-01-01T10:00:00Z"}
    assert risk_performance._valid_snapshot(snapshot,observation)


from test_account_cash_update_qa import cash_env


def test_authenticated_api_create_history_and_explicit_balance_correction(cash_env):
    store,client,account=cash_env
    payload={"request_id":str(uuid4()),"account_id":account["id"],"name":"REST loan","opening_mode":"new",
        "opening_principal":1000,"start_date":loans.today().isoformat(),"annual_rate":0}
    response=client.post("/api/local/loans",json=payload)
    assert response.status_code==200,response.text
    loan=response.json()
    assert loan["history"][0]["actor"]["kind"]=="user"
    assert loan["history"][0]["actor"]["username"]=="admin"
    listed=client.get("/api/local/loans",params={"account_id":account["id"]})
    assert listed.status_code==200 and len(listed.json()["items"])==1
    assert listed.json()["accounts"][0]["loan_summary"]["principal"]==1000
    response=client.post(f"/api/local/loans/{loan['id']}/balance-corrections",json={
        "request_id":str(uuid4()),"expected_revision":loan["revision"],"correction_date":loans.today().isoformat(),
        "principal":900,"accrued_interest":0,"cash_change":-100,"notes":"Correct original statement"})
    assert response.status_code==200,response.text
    assert response.json()["principal"]==900
    history=client.get(f"/api/local/loans/{loan['id']}").json()["history"]
    assert history[-1]["kind"]=="balance_corrected"
    assert store.account_cash_balance(account["id"])["cash"]==1900


def test_loan_api_preserves_auth_and_csrf(cash_env):
    from fastapi.testclient import TestClient
    from app import main
    store,client,account=cash_env
    anonymous=TestClient(main.app,base_url="https://localhost:6443")
    assert anonymous.get("/api/local/loans").status_code==401
    assert anonymous.post("/api/local/loans",json={}).status_code==401
    assert client.post("/api/local/loans",json={},headers={"X-CSRF-Token":""}).status_code==403
    assert not loans.AccountLoans(store).list()["items"]


@pytest.mark.parametrize("currency,principal,payment,interest,remaining,digits",[
    ("JPY",10000,1000,102,9102,0),("KWD",1000,100,10.192,910.192,3),
    ("CHF",1000,100,10.19,910.19,2),
])
def test_currency_minor_units_follow_denomination(env,currency,principal,payment,interest,remaining,digits):
    store,service,account,clock=env
    account=store.save_account({**account,"currency":currency})
    loan=create(service,account,opening_principal=principal)
    clock[0]=date(2026,2,1)
    result=pay(service,loan,amount=payment)
    assert result["currency_digits"]==digits
    assert result["history"][-1]["interest"]==interest
    assert result["principal"]==remaining
    assert result["total_due"]==remaining
    assert store.list_accounts()[0]["loan_summary"]["currency_digits"]==digits


@pytest.mark.parametrize("currency,principal,rate,expected",[("JPY",100,1.46,200),("KWD",1,.146,2)])
def test_summary_sums_individually_rounded_obligations(env,currency,principal,rate,expected):
    store,service,account,clock=env
    account=store.save_account({**account,"currency":currency})
    create(service,account,opening_principal=principal,annual_rate=rate)
    create(service,account,opening_principal=principal,annual_rate=rate)
    clock[0]=date(2026,1,2)
    items=service.list()["items"]
    summary=store.list_accounts()[0]["loan_summary"]
    assert summary["total_due"]==sum(item["total_due"] for item in items)==expected
    assert summary["principal"]+summary["accrued_interest"]==summary["total_due"]


@pytest.mark.parametrize("currency",["ZZZ","XAU","XXX"])
def test_unsupported_minor_units_reject_loans_but_not_empty_account_summary(env,currency):
    store,service,account,clock=env
    account=store.save_account({**account,"currency":currency})
    summary=store.list_accounts()[0]["loan_summary"]
    assert summary["total_due"]==0 and summary["currency_digits"] is None
    with pytest.raises(loans.LoanError,match="loan_unsupported_currency_precision"):
        create(service,account)


def test_kwd_payoff_and_correction_retain_three_decimal_units(env):
    store,service,account,clock=env
    account=store.save_account({**account,"currency":"KWD"})
    loan=create(service,account,opening_principal=1000)
    clock[0]=date(2026,2,1)
    result=pay(service,loan,amount=2000)
    assert result["history"][-1]["amount"]==1010.192
    fixed=service.correct_balance(loan["id"],{"request_id":str(uuid4()),"expected_revision":result["revision"],
        "correction_date":"2026-02-01","principal":1.234,"accrued_interest":.007,"cash_change":.003,
        "notes":"Synthetic precise statement"})
    assert fixed["principal"]==1.234 and fixed["accrued_interest"]==.007
    assert fixed["total_due"]==1.241
    assert fixed["history"][-1]["cash_change"]==.003



def test_values_that_cannot_roundtrip_currency_precision_are_rejected(env):
    store,service,account,clock=env
    account=store.save_account({**account,"currency":"KWD"})
    with pytest.raises(loans.LoanError,match="loan_amount_exceeds_precision"):
        create(service,account,opening_principal="999999999999999.999")
    assert not service.list()["items"] and not store.list_transactions()
    loan=create(service,account,opening_principal=1000)
    with pytest.raises(loans.LoanError,match="loan_amount_exceeds_precision"):
        service.update(loan["id"],{"expected_revision":loan["revision"],"effective_date":"2026-01-01", "annual_rate":0,
            "payment_frequency":"monthly","first_payment_date":"2026-02-01","payment_amount":"999999999999999.999"})
    with pytest.raises(loans.LoanError,match="loan_amount_exceeds_precision"):
        service.correct_balance(loan["id"],{"request_id":str(uuid4()),"expected_revision":loan["revision"],
            "correction_date":"2026-01-01","principal":"999999999999999.999","accrued_interest":0,"notes":"Invalid precise size"})
    assert not store.list_transactions()
