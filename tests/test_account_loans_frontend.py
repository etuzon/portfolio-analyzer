"""Loan UI behavior with real assets and synthetic REST responses only."""
import base64
from pathlib import Path

import pytest

from test_account_cash_update_qa import browser_wait, cash_browser_document
from test_native_account_history_qa import chromium


def document(tmp_path, language):
    page = cash_browser_document(tmp_path, language)
    script = tmp_path / "cash-app.js"
    script.write_text(script.read_text() + r'''
qa.loan={id:'loan-1',account_id:'qa-dollar',currency:'USD',name:'Synthetic family loan',lender:'Synthetic lender',principal:1000,accrued_interest:20,total_due:1020,current_rate:.05,annual_rate:.05,payment_frequency:'monthly',payment_amount:120.25,first_payment_date:'2026-12-21',next_payment_date:'2026-12-21',next_payment_amount:120.25,revision:1,status:'active',notes:'',history:[{kind:'opening',date:'2026-11-01',created_at:'2026-11-01T10:00:00Z',principal:1000,interest:20,cash_change:0,terms:{annual_rate:'.05',payment_frequency:'monthly',payment_amount:'120.25',first_payment_date:'2026-12-21'}}]};
qa.loanPosts=[];qa.loanMode='ok';
api=async(path,options={})=>{
 if(path==='/api/local/loans'&&!options.method){if(qa.loanMode==='hold')return await new Promise(resolve=>qa.resolveLoan=()=>resolve({items:[qa.loan],accounts:state.localAccounts,as_of:'2026-11-21'}));return {items:[qa.loan],accounts:state.localAccounts,as_of:'2026-11-21'};}
 if(path==='/api/local/loans/loan-1'&&!options.method)return structuredClone(qa.loan);
 const body=JSON.parse(options.body||'{}');qa.loanPosts.push({path,method:options.method,body});
 if(qa.loanMode==='network'){const error=new Error('Synthetic interruption');throw error;}
 if(qa.loanMode==='conflict'){const error=new Error('Synthetic conflict');error.status=409;throw error;}
 if(path==='/api/local/loans')Object.assign(qa.loan,{name:body.name,lender:body.lender});
 if(options.method==='PUT')Object.assign(qa.loan,{name:body.name,lender:body.lender,current_rate:body.annual_rate});
 qa.loan.revision++;return structuredClone(qa.loan);
};
accountLoansDidChange=async()=>{qa.refreshes++;};
qa.loansReady=true;
''')
    return page


def open_loans(command, evaluate, tmp_path, language="en", width=1440):
    command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 1000, "deviceScaleFactor": 1, "mobile": False})
    command("Page.navigate", {"url": document(tmp_path, language).as_uri()})
    browser_wait(evaluate, "window.qa?.loansReady===true")
    evaluate("openAccountLoans('qa-dollar')")
    browser_wait(evaluate, "accountLoansView.data!==null&&!accountLoansView.loading")
    assert evaluate("qa.errors") == []


@pytest.mark.parametrize("language,width", [("en", 1440), ("he", 1440), ("en", 390), ("he", 390)])
def test_loan_list_detail_and_forms_fit_both_directions(tmp_path, chromium, language, width):
    command, evaluate = chromium
    open_loans(command, evaluate, tmp_path, language, width)
    evaluate("document.querySelector('[data-loan-select]').click()")
    browser_wait(evaluate, "accountLoansView.detail!==null&&!accountLoansView.detailLoading")
    assert evaluate("$('accountLoansContent').textContent.includes('1,020.00')")
    assert evaluate("$('accountLoansContent').textContent.includes('21/12/2026')")
    assert evaluate("document.querySelector('.loan-history tbody tr').cells[7].textContent").startswith("01/11/2026")
    if language == "he":
        for text in ["Remaining principal", "Unpaid interest", "Details and history", "Loan history", "Interest paid", "Cash movement", "Total loan balance", "Record payment", "Recorded by", "User"]:
            assert not evaluate(f"$('accountLoansContent').textContent.includes({text!r})")
    evaluate("document.querySelector('[data-loan-edit]').click()")
    assert evaluate("document.querySelector('[name=effective_date]').value") == "21/11/2026"
    assert evaluate("(()=>{const card=$('accountLoansModal').querySelector('.modal-card').getBoundingClientRect(),title=$('accountLoanFormTitle').getBoundingClientRect();return title.top>=card.top&&title.bottom<=card.bottom;})()")
    geometry = evaluate("(()=>{const card=$('accountLoansModal').querySelector('.modal-card'),r=card.getBoundingClientRect();return {client:card.clientWidth,scroll:card.scrollWidth,left:r.left,right:r.right,width:innerWidth,inputs:[...$('accountLoanForm').querySelectorAll('input[type=number]')].map(e=>({width:e.clientWidth,scroll:e.scrollWidth})),regions:[...$('accountLoansContent').querySelectorAll('.loan-table-scroll')].map(e=>({tab:e.tabIndex,role:e.getAttribute('role')}))};})()")
    assert geometry["scroll"] <= geometry["client"] + 1
    assert 0 <= geometry["left"] < geometry["right"] <= width
    assert all(row["width"] >= 145 for row in geometry["inputs"])
    assert all(row["tab"] == 0 and row["role"] == "region" for row in geometry["regions"])
    (tmp_path / "loans-form.png").write_bytes(base64.b64decode(command("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True})["data"]))
    assert evaluate("qa.errors") == []


def test_loan_create_rate_payment_and_correction_payloads_preserve_units(tmp_path, chromium):
    command, evaluate = chromium
    open_loans(command, evaluate, tmp_path)
    evaluate("accountLoanStart('new');for(const [key,value] of Object.entries({name:'Second loan',lender:'Family',opening_principal:'1000',opening_interest:'20',annual_rate:'5'})){const field=document.querySelector('[name='+key+']');field.value=value;field.dispatchEvent(new Event('input',{bubbles:true}));}$('accountLoanForm').requestSubmit();")
    browser_wait(evaluate, "qa.loanPosts.length===1&&!accountLoansView.busy&&accountLoansView.detail!==null")
    create = evaluate("qa.loanPosts[0]")
    assert create["body"]["opening_mode"] == "existing"
    assert create["body"]["annual_rate"] == .05
    assert create["body"]["opening_principal"] == 1000
    assert create["body"]["opening_interest"] == 20
    assert create["body"]["start_date"] == "2026-11-21"
    assert create["body"]["payment_amount"] is None
    assert len(create["body"]["request_id"]) == 36
    evaluate("accountLoanStart('edit');document.querySelector('[name=annual_rate]').value='7';$('accountLoanForm').requestSubmit();")
    browser_wait(evaluate, "qa.loanPosts.length===2&&!accountLoansView.busy")
    assert evaluate("qa.loanPosts[1].body.annual_rate") == .07
    assert evaluate("qa.loanPosts[1].body.expected_revision") == 2
    evaluate("accountLoanStart('payment');document.querySelector('[name=amount]').value='120.25';$('accountLoanPaymentForm').requestSubmit();")
    browser_wait(evaluate, "qa.loanPosts.length===3&&!accountLoansView.busy")
    assert evaluate("qa.loanPosts[2].path") == "/api/local/loans/loan-1/payments"
    assert evaluate("qa.loanPosts[2].body.amount") == 120.25
    evaluate("accountLoanStart('correction');document.querySelector('[name=principal]').value='900';document.querySelector('[name=notes]').value='Correct original entry';$('accountLoanCorrectionForm').requestSubmit();")
    browser_wait(evaluate, "qa.loanPosts.length===4&&!accountLoansView.busy")
    correction = evaluate("qa.loanPosts[3]")
    assert correction["path"].endswith("/balance-corrections")
    assert correction["body"]["principal"] == 900
    assert correction["body"]["cash_change"] == 0
    assert correction["body"]["correction_date"] == "2026-11-21"
    assert evaluate("qa.refreshes") == 4
    assert evaluate("qa.errors") == []


def test_failed_loan_save_keeps_draft_and_request_id(tmp_path, chromium):
    command, evaluate = chromium
    open_loans(command, evaluate, tmp_path)
    evaluate("accountLoanStart('new');for(const [key,value] of Object.entries({name:'Retained loan',opening_principal:'1000',annual_rate:'5'}))document.querySelector('[name='+key+']').value=value;qa.loanMode='network';$('accountLoanForm').requestSubmit();")
    browser_wait(evaluate, "qa.loanPosts.length===1&&!accountLoansView.busy")
    assert evaluate("document.querySelector('[name=name]').value") == "Retained loan"
    first_id = evaluate("qa.loanPosts[0].body.request_id")
    evaluate("qa.loanMode='ok';$('accountLoanForm').requestSubmit();")
    browser_wait(evaluate, "qa.loanPosts.length===2&&!accountLoansView.busy")
    assert evaluate("qa.loanPosts[1].body.request_id") == first_id


def test_read_only_and_user_reset_do_not_expose_or_write_stale_loan_data(tmp_path, chromium):
    command, evaluate = chromium
    open_loans(command, evaluate, tmp_path, "he")
    evaluate("state.auth.user.role='Viewer';renderAccountLoans();accountLoanStart('new');")
    assert evaluate("$('accountLoanAdd')===null&&$('accountLoanForm')===null")
    assert evaluate("qa.loanPosts.length") == 0
    evaluate("qa.loanMode='hold';loadAccountLoans();resetAccountLoans();state.auth.user={id:'new-user',role:'Viewer'};qa.resolveLoan();")
    browser_wait(evaluate, "accountLoansView.data===null&&$('accountLoansContent').children.length===0")
    assert evaluate("qa.errors") == []
