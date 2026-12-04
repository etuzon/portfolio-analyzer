"""Local account loan ledger: dated simple interest and idempotent cash postings.

No provider/bank calls. Read operations never post projected payments.
"""
from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import json
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

SOURCE = "account_loan"
# ISO 4217 reporting minor units, SIX list-one.xml published 17/09/2026.
# https://www.six-group.com/dam/download/financial-information/data-center/iso-currrency/lists/list-one.xml
# SHA256 33139b438657d1cee116ba737807ea71d19d6de4b90f799a09c56f0cc6a1b0ff
# N.A./unknown units deliberately have no default. No runtime provider reads.
CURRENCY_DIGITS = {code: digits for digits, codes in {
    0: "BIF CLP DJF GNF ISK JPY KMF KRW PYG RWF UGX UYI VND VUV XAF XOF XPF",
    2: "AED AFN ALL AMD AOA ARS AUD AWG AZN BAM BBD BDT BMD BND BOB BOV BRL BSD BTN BWP BYN BZD CAD CDF CHE CHF CHW CNY COP COU CRC CUP CVE CZK DKK DOP DZD EGP ERN ETB EUR FJD FKP GBP GEL GHS GIP GMD GTQ GYD HKD HNL HTG HUF IDR ILS INR IRR JMD KES KGS KHR KPW KYD KZT LAK LBP LKR LRD LSL MAD MDL MGA MKD MMK MNT MOP MRU MUR MVR MWK MXN MXV MYR MZN NAD NGN NIO NOK NPR NZD PAB PEN PGK PHP PKR PLN QAR RON RSD RUB SAR SBD SCR SDG SEK SGD SHP SLE SOS SRD SSP STN SVC SYP SZL THB TJS TMT TOP TRY TTD TWD TZS UAH USD USN UYU UZS VED VES WST XAD XCD XCG YER ZAR ZMW ZWG",
    3: "BHD IQD JOD KWD LYD OMR TND",
    4: "CLF UYW",
}.items() for code in codes.split()}
ZERO = Decimal(0)
FREQUENCIES = {"none", "weekly", "monthly", "quarterly", "yearly"}


class LoanError(ValueError):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status_code = code, status


def today():
    return datetime.now(ZoneInfo("Asia/Jerusalem")).date()


def day(value):
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        raise LoanError("loan_invalid_date")
    try:
        return datetime.strptime(value, "%d/%m/%Y").date() if "/" in value else date.fromisoformat(value)
    except (ValueError, TypeError):
        raise LoanError("loan_invalid_date") from None


def number(value, *, positive=False):
    if isinstance(value, bool) or value is None:
        raise LoanError("loan_invalid_amount")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise LoanError("loan_invalid_amount") from None
    if not result.is_finite() or result < 0 or result > Decimal("1000000000000000") or positive and result <= 0:
        raise LoanError("loan_invalid_amount")
    return result


def money(value, *, currency):
    if currency not in CURRENCY_DIGITS:
        raise LoanError("loan_unsupported_currency_precision")
    rounded=Decimal(value).quantize(Decimal(1).scaleb(-CURRENCY_DIGITS[currency]), rounding=ROUND_HALF_UP)
    # The existing cash ledger and JSON numbers use floats. Reject amounts that
    # would silently lose a whole currency minor unit at that storage boundary.
    if Decimal(str(float(rounded))) != rounded:
        raise LoanError("loan_amount_exceeds_precision")
    return rounded


def amount(value, *, currency):
    return float(money(value, currency=currency))


def request_id(value):
    try:
        return str(UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        raise LoanError("loan_invalid_request_id") from None


def stamp():
    return datetime.now(ZoneInfo("Asia/Jerusalem")).isoformat()


def initialize_schema(conn):
    conn.execute("""create table if not exists account_loans (
        id text primary key, account_id text not null references accounts(id), currency text not null,
        data text not null, revision integer not null default 1, archived integer not null default 0,
        created_at text not null, updated_at text not null)""")
    conn.execute("""create table if not exists account_loan_events (
        id text primary key, loan_id text not null references account_loans(id),
        event_date text not null, kind text not null, data text not null, created_at text not null)""")
    conn.execute("create index if not exists account_loan_events_loan_date on account_loan_events(loan_id,event_date)")


def _text(value, maximum=500):
    if not isinstance(value, str) or len(value) > maximum:
        raise LoanError("loan_invalid_text")
    return value.strip()


def _fields(payload, allowed):
    if not isinstance(payload,dict) or set(payload)-set(allowed.split()):
        raise LoanError("loan_invalid_fields")


def _terms(payload, effective, *, currency):
    rate = number(payload.get("annual_rate"))
    if rate > 100:
        raise LoanError("loan_invalid_rate")
    frequency = payload.get("payment_frequency", "none")
    if frequency not in FREQUENCIES:
        raise LoanError("loan_invalid_frequency")
    payment, first = None, None
    if frequency != "none":
        payment = money(number(payload.get("payment_amount"), positive=True), currency=currency)
        if payment <= 0:
            raise LoanError("loan_invalid_amount")
        first = day(payload.get("first_payment_date"))
        if first < effective:
            raise LoanError("loan_payment_before_effective_date")
    return {"effective_date": effective.isoformat(), "annual_rate": str(rate),
            "payment_frequency": frequency, "payment_amount": str(payment) if payment is not None else None,
            "first_payment_date": first.isoformat() if first else None}


def _unpack(row):
    return {**dict(row), "document": json.loads(row["data"])}


def _rows(conn, account_id=None):
    sql = "select * from account_loans" + (" where account_id=?" if account_id else "") + " order by created_at,id"
    return [_unpack(row) for row in conn.execute(sql, (account_id,) if account_id else ()).fetchall()]


def _events(conn, loan_id):
    return [{**dict(row), "details": json.loads(row["data"])} for row in conn.execute(
        "select rowid,* from account_loan_events where loan_id=? order by event_date,rowid", (loan_id,)).fetchall()]


def _current_terms(document, as_of):
    rows = [row for row in document["terms"] if day(row["effective_date"]) <= as_of]
    return rows[-1] if rows else document["terms"][0]


def state(row, events, as_of):
    currency=row["currency"]
    doc = row["document"]
    start = day(doc["start_date"])
    if as_of < start:
        return {"principal": ZERO, "accrued": ZERO, "interest_paid": ZERO, "principal_paid": ZERO,
                "interest_cost": ZERO, "current_rate": ZERO}
    principal, accrued = Decimal(doc["opening_principal"]), Decimal(doc["opening_interest"])
    interest_paid = principal_paid = correction_interest = ZERO
    cursor = start
    terms = doc["terms"]
    def accrue(until):
        nonlocal cursor, accrued
        boundaries = sorted({cursor, until, *(day(t["effective_date"]) for t in terms if cursor < day(t["effective_date"]) < until)})
        for left, right in zip(boundaries, boundaries[1:]):
            accrued += principal * Decimal(_current_terms(doc, left)["annual_rate"]) * Decimal((right-left).days) / Decimal(365)
        cursor = until
    for event in events:
        when = day(event["event_date"])
        if event["kind"] not in {"payment","balance_corrected"} or when > as_of:
            continue
        accrue(when)
        details = event["details"]
        if event["kind"] == "balance_corrected":
            new_interest = Decimal(str(details["accrued_interest_after"]))
            correction_interest += new_interest-accrued
            principal = Decimal(str(details["principal_after"]))
            accrued = new_interest
            continue
        paid_interest, paid_principal = Decimal(str(details["interest"])), Decimal(str(details["principal"]))
        accrued = ZERO if paid_interest >= money(accrued, currency=currency) else accrued-paid_interest
        principal = max(ZERO, principal-paid_principal)
        interest_paid += paid_interest
        principal_paid += paid_principal
    accrue(as_of)
    return {"principal": principal, "accrued": accrued, "interest_paid": interest_paid,
            "principal_paid": principal_paid, "interest_cost": max(ZERO, interest_paid+accrued-Decimal(doc["opening_interest"])-correction_interest),
            "current_rate": Decimal(_current_terms(doc, as_of)["annual_rate"])}


def _due_date(first, frequency, index):
    if frequency == "weekly":
        return first+timedelta(days=7*index)
    months = index*{"monthly": 1, "quarterly": 3, "yearly": 12}[frequency]
    serial = first.year*12+first.month-1+months
    year, month = divmod(serial,12)
    month += 1
    return date(year,month,min(first.day,calendar.monthrange(year,month)[1]))


def due_dates(document, until):
    terms = document["terms"]
    result = {}
    for index, term in enumerate(terms):
        if term["payment_frequency"] == "none":
            continue
        first = day(term["first_payment_date"])
        stop = day(terms[index+1]["effective_date"]) if index+1 < len(terms) else None
        for i in range(10000):
            try:
                when = _due_date(first,term["payment_frequency"],i)
            except (ValueError,OverflowError):
                break
            if when > until or stop is not None and when >= stop:
                break
            if when >= day(term["effective_date"]):
                result[when] = term
        else:
            raise LoanError("loan_schedule_too_long")
    return sorted(result.items())


def _next_payment(row, events, as_of):
    currency=row["currency"]
    if row["archived"]:
        return None, None
    if money(state(row,events,as_of)["principal"]+state(row,events,as_of)["accrued"], currency=currency) <= 0:
        return None, None
    paid_dates = {event["event_date"] for event in events if event["kind"] == "payment" and event["details"].get("scheduled")}
    horizon=max([as_of+timedelta(days=366*2), *(day(term["first_payment_date"]) for term in row["document"]["terms"] if term["first_payment_date"])])
    for when, term in due_dates(row["document"], horizon):
        if when.isoformat() not in paid_dates:
            balance=state(row,events,when)
            if money(balance["principal"]+balance["accrued"],currency=currency)<=0:
                continue
            return when.isoformat(), float(term["payment_amount"])
    return None,None


def output(conn, row, as_of, *, history=False):
    currency=row["currency"]
    events = _events(conn,row["id"])
    current = state(row,events,as_of)
    doc = row["document"]
    term = _current_terms(doc,as_of)
    next_date,next_amount = _next_payment(row,events,as_of)
    result = {"id":row["id"],"account_id":row["account_id"],"currency":row["currency"],"currency_digits":CURRENCY_DIGITS[currency],
        "revision":row["revision"],"name":doc["name"],"lender":doc["lender"],"notes":doc["notes"],
        "opening_mode":doc["opening_mode"],"opening_principal":float(doc["opening_principal"]),
        "opening_interest":float(doc["opening_interest"]),"start_date":doc["start_date"],
        "annual_rate":float(term["annual_rate"]),"current_rate":float(current["current_rate"]),
        "payment_frequency":term["payment_frequency"],"payment_amount":float(term["payment_amount"]) if term["payment_amount"] else None,
        "first_payment_date":term["first_payment_date"],"principal":amount(current["principal"], currency=currency),
        "accrued_interest":amount(current["accrued"], currency=currency),"total_due":amount(current["principal"]+current["accrued"], currency=currency),
        "interest_paid":amount(current["interest_paid"], currency=currency),"principal_paid":amount(current["principal_paid"], currency=currency),
        "interest_accrued_since_opening":amount(current["interest_cost"], currency=currency),
        "annual_interest_estimate":amount(current["principal"]*current["current_rate"], currency=currency),
        "next_payment_date":next_date,"next_payment_amount":next_amount,"as_of":as_of.isoformat(),
        "status":"archived" if row["archived"] else "paid" if money(current["principal"]+current["accrued"], currency=currency) <= 0 else "active",
        "created_at":row["created_at"],"updated_at":row["updated_at"],
        "terms":doc["terms"]}
    warnings=[]
    if next_date and day(next_date)<=as_of:
        warnings.append("loan_payments_pending")
    if next_date and next_amount is not None:
        next_interest=state(row,events,max(as_of,day(next_date)))["accrued"]
        if Decimal(str(next_amount))<money(next_interest, currency=currency):
            warnings.append("loan_payment_below_interest")
    if money(current["accrued"], currency=currency)>0:
        warnings.append("loan_unpaid_interest")
    from .local_portfolio import _cash_delta, _finite_cash_number, CASH_LEDGER_ACTIONS
    account=conn.execute("select initial_cash,currency from accounts where id=?",(row["account_id"],)).fetchone()
    cash=_finite_cash_number(account["initial_cash"])
    txs=[dict(tx) for tx in conn.execute("select * from transactions where account_db_id=? and trade_date<=?",(row["account_id"],as_of.isoformat()))]
    txs=[tx for tx in txs if tx["action"] in CASH_LEDGER_ACTIONS]
    if cash is not None and all(str(tx["currency"]).upper()==row["currency"] for tx in txs):
        cash+=sum(_cash_delta(tx) for tx in txs)
        if cash<0:
            warnings.append("loan_negative_account_cash")
    else:
        warnings.append("loan_account_cash_unknown")
    result["warnings"]=warnings
    if history:
        result["history"]=[{"id":e["id"],"date":e["event_date"],"event_date":e["event_date"],"kind":e["kind"],
                            "created_at":e["created_at"],**e["details"]} for e in events]
    return result


def loan_histories(conn, account_id):
    return [(row, _events(conn, row["id"])) for row in _rows(conn, account_id)]


def summary(conn, account_id, currency, as_of=None):
    return summary_from_histories(loan_histories(conn, account_id), currency,
                                  day(as_of) if as_of is not None else today())


def summary_from_histories(histories, currency, as_of):
    rows = [row for row, _ in histories]
    if not rows:
        return {"as_of":as_of.isoformat(),"currency":currency,"currency_digits":CURRENCY_DIGITS.get(currency),
                "loan_count":0,"total_loan_count":0,"loan_ids":[],"principal":0.0,"accrued_interest":0.0,"total_due":0.0,
                "interest_cost":0.0,"annual_interest_estimate":None,"annual_interest_status":"not_applicable",
                "correction_ids":[],"complete":True}
    states = [(row, state(row, events, as_of)) for row, events in histories]
    active = [(r,s) for r,s in states if money(s["principal"]+s["accrued"], currency=currency) > 0]
    return {"as_of":as_of.isoformat(),"currency":currency,"currency_digits":CURRENCY_DIGITS[currency],"loan_count":len(active),"total_loan_count":len(rows),"loan_ids":[r["id"] for r in rows],
        "principal":amount(sum((money(s["principal"],currency=currency) for _,s in states),ZERO), currency=currency),
        "accrued_interest":amount(sum((money(s["accrued"],currency=currency) for _,s in states),ZERO), currency=currency),
        "total_due":amount(sum((s["principal"]+money(s["accrued"],currency=currency) for _,s in states),ZERO), currency=currency),
        "interest_cost":amount(sum((money(s["interest_cost"],currency=currency) for _,s in states),ZERO), currency=currency),
        "annual_interest_estimate":amount(sum((money(s["principal"]*s["current_rate"],currency=currency) for _,s in active),ZERO), currency=currency) if active else None,
        "annual_interest_status":"available" if active else "not_applicable",
        "correction_ids":[e["id"] for _, events in histories for e in events if e["kind"]=="balance_corrected" and day(e["event_date"])<=as_of],
        "complete":True}


class AccountLoans:
    def __init__(self,store,actor=None):
        self.store=store
        self.actor=({"kind":"user","id":str(actor.get("id") or ""),"username":str(actor.get("username") or "")}
                    if actor else {"kind":"system","id":"scheduled-loan-payments"})

    def _row(self,conn,loan_id):
        row=conn.execute("select * from account_loans where id=?",(loan_id,)).fetchone()
        if not row:
            raise LoanError("loan_not_found",404)
        return _unpack(row)

    def _account(self,conn,account_id):
        row=conn.execute("select * from accounts where id=?",(account_id,)).fetchone()
        if not row:
            raise LoanError("account_not_found",404)
        if row["type"] == "ESOP":
            raise LoanError("loan_account_not_supported")
        if len(row["currency"])!=3 or not row["currency"].isalpha():
            raise LoanError("loan_invalid_currency")
        if row["currency"] not in CURRENCY_DIGITS:
            raise LoanError("loan_unsupported_currency_precision")
        return dict(row)

    def _event(self,conn,loan_id,event_id,when,kind,details):
        details={**details,"actor":({"kind":"system","id":"scheduled-loan-payments"}
                 if kind=="payment" and details.get("scheduled") else self.actor)}
        conn.execute("insert into account_loan_events(id,loan_id,event_date,kind,data,created_at) values(?,?,?,?,?,?)",
                     (event_id,loan_id,when.isoformat(),kind,json.dumps(details,separators=(",",":")),stamp()))

    def _cash(self,conn,account,loan_id,event_id,when,action,value,component):
        if value <= 0:
            return None
        transaction_id="loan-"+event_id+"-"+component
        record={"id":transaction_id,"account_db_id":account["id"],"action":action,"symbol":"","stock_market":"",
            "asset_class":"CASH","quantity":float(value),"price_input":1.0,"price":1.0,"vest_date":"",
            "purchase_price":0.0,"strike_price":0.0,"security_id":"","transition_id":"","vesting_schedule":"{}",
            "currency":account["currency"],"location":account["location"],"trade_date":when.isoformat(),"source":SOURCE,
            "comments":json.dumps({"loan_id":loan_id,"event_id":event_id,"component":component}),"created_at":stamp()}
        self.store._insert_transaction(conn,record)
        return transaction_id

    def list(self,account_id=None,as_of=None):
        as_of=day(as_of) if as_of else today()
        with self.store._connect() as conn:
            conn.execute("begin")
            if account_id:
                self._account(conn,account_id)
            return {"items":[output(conn,row,as_of) for row in _rows(conn,account_id)],"as_of":as_of.isoformat()}

    def get(self,loan_id):
        with self.store._connect() as conn:
            conn.execute("begin")
            return output(conn,self._row(conn,loan_id),today(),history=True)

    def create(self,payload):
        _fields(payload,"request_id account_id name lender opening_mode opening_principal opening_interest start_date annual_rate payment_amount payment_frequency first_payment_date notes")
        identifier=request_id(payload.get("request_id"))
        opening_mode=payload.get("opening_mode","existing")
        if opening_mode not in {"new","existing"}:
            raise LoanError("loan_invalid_opening_mode")
        start=day(payload.get("start_date"))
        if start>today():
            raise LoanError("loan_future_opening")
        with self.store._connect() as read_conn:
            currency=self._account(read_conn,str(payload.get("account_id") or ""))["currency"]
        principal=money(number(payload.get("opening_principal"),positive=True), currency=currency)
        interest=money(number(payload.get("opening_interest",0)), currency=currency)
        if principal <= 0 or opening_mode=="new" and interest!=0:
            raise LoanError("loan_invalid_amount")
        name=_text(payload.get("name",""),160)
        if not name:
            raise LoanError("loan_name_required")
        doc={"name":name,"lender":_text(payload.get("lender",""),160),"notes":_text(payload.get("notes",""),2000),
             "opening_mode":opening_mode,"opening_principal":str(principal),"opening_interest":str(interest),
             "start_date":start.isoformat(),"terms":[_terms(payload,start, currency=currency)]}
        intent=hashlib.sha256(json.dumps({"account_id":payload.get("account_id"),**doc},sort_keys=True).encode()).hexdigest()
        doc["intent"]=intent
        with self.store._connect() as conn:
            conn.execute("begin immediate")
            existing=conn.execute("select * from account_loans where id=?",(identifier,)).fetchone()
            if existing:
                row=_unpack(existing)
                if row["document"].get("intent")!=intent:
                    raise LoanError("loan_request_conflict",409)
                return output(conn,row,today(),history=True)
            account=self._account(conn,str(payload.get("account_id") or ""))
            if account["currency"]!=currency:
                raise LoanError("loan_revision_conflict",409)
            conn.execute("insert into account_loans values(?,?,?,?,1,0,?,?)",(identifier,account["id"],account["currency"],json.dumps(doc),stamp(),stamp()))
            tx=self._cash(conn,account,identifier,identifier,start,"CASH_IN",principal,"disbursement") if opening_mode=="new" else None
            self._event(conn,identifier,identifier+"-opening",start,"opening",{"principal":float(principal),"interest":float(interest),"opening_mode":opening_mode,"cash_change":float(principal) if tx else 0,"transaction_ids":[tx] if tx else [],"terms":doc["terms"][0],"name":name,"lender":doc["lender"],"notes":doc["notes"]})
            self._process_one(conn,self._row(conn,identifier),today())
            return output(conn,self._row(conn,identifier),today(),history=True)

    def update(self,loan_id,payload):
        _fields(payload,"expected_revision effective_date name lender annual_rate payment_amount payment_frequency first_payment_date notes")
        effective=day(payload.get("effective_date"))
        if effective<today():
            raise LoanError("loan_past_terms_change")
        with self.store._connect() as conn:
            conn.execute("begin immediate")
            row=self._row(conn,loan_id)
            if type(payload.get("expected_revision")) is not int or payload["expected_revision"]!=row["revision"]:
                raise LoanError("loan_revision_conflict",409)
            self._process_one(conn,row,today())
            row=self._row(conn,loan_id)
            if row["archived"]:
                raise LoanError("loan_archived")
            doc=row["document"]
            if effective<day(doc["terms"][-1]["effective_date"]):
                raise LoanError("loan_terms_out_of_order")
            currency=row["currency"]
            term=_terms(payload,effective, currency=currency)
            doc["terms"].append(term)
            doc["name"]=_text(payload.get("name",doc["name"]),160)
            if not doc["name"]:
                raise LoanError("loan_name_required")
            doc["lender"]=_text(payload.get("lender",doc["lender"]),160)
            doc["notes"]=_text(payload.get("notes",doc["notes"]),2000)
            conn.execute("update account_loans set data=?,revision=revision+1,updated_at=? where id=?",(json.dumps(doc),stamp(),loan_id))
            self._event(conn,loan_id,str(uuid4()),effective,"terms_changed",{"terms":term,"name":doc["name"],"lender":doc["lender"],"notes":doc["notes"]})
            self._process_one(conn,self._row(conn,loan_id),today())
            return output(conn,self._row(conn,loan_id),today(),history=True)

    def _payment(self,conn,row,event_id,when,requested,scheduled,notes=""):
        currency=row["currency"]
        current=state(row,_events(conn,row["id"]),when)
        total=money(current["principal"]+current["accrued"], currency=currency)
        paid=min(money(requested, currency=currency),total)
        if paid<=0:
            return False
        interest=min(paid,money(current["accrued"], currency=currency))
        principal=min(money(current["principal"], currency=currency),paid-interest)
        account=self._account(conn,row["account_id"])
        ids=[self._cash(conn,account,row["id"],event_id,when,"CASH_OUT",principal,"principal"),
             self._cash(conn,account,row["id"],event_id,when,"FEE",interest,"interest")]
        self._event(conn,row["id"],event_id,when,"payment",{"amount":float(paid),"requested_amount":float(requested),
            "principal":float(principal),"interest":float(interest),"cash_change":-float(paid),"scheduled":scheduled,
            "notes":notes,"transaction_ids":[identifier for identifier in ids if identifier],
            "principal_after":amount(current["principal"]-principal, currency=currency),"accrued_interest_after":amount(max(ZERO,current["accrued"]-interest), currency=currency)})
        conn.execute("update account_loans set revision=revision+1,updated_at=? where id=?",(stamp(),row["id"]))
        return True

    def pay(self,loan_id,payload):
        _fields(payload,"request_id expected_revision payment_date amount notes")
        identifier=request_id(payload.get("request_id"))
        when=day(payload.get("payment_date"))
        requested=number(payload.get("amount"),positive=True)
        notes=_text(payload.get("notes",""),2000)
        if requested<=0:
            raise LoanError("loan_invalid_amount")
        if when>today():
            raise LoanError("loan_future_payment")
        with self.store._connect() as conn:
            conn.execute("begin immediate")
            row=self._row(conn,loan_id)
            currency=row["currency"]
            requested=money(requested, currency=currency)
            if requested<=0:
                raise LoanError("loan_invalid_amount")
            replay=conn.execute("select * from account_loan_events where id=?",(identifier,)).fetchone()
            if replay:
                details=json.loads(replay["data"])
                if replay["loan_id"]!=loan_id or replay["kind"]!="payment" or replay["event_date"]!=when.isoformat() or details.get("scheduled") or details["requested_amount"]!=float(requested) or details.get("notes","")!=notes:
                    raise LoanError("loan_request_conflict",409)
                return output(conn,row,today(),history=True)
            if type(payload.get("expected_revision")) is not int or payload["expected_revision"]!=row["revision"]:
                raise LoanError("loan_revision_conflict",409)
            if row["archived"]:
                raise LoanError("loan_archived")
            latest=max([day(row["document"]["start_date"]),*(day(e["event_date"]) for e in _events(conn,loan_id) if e["kind"] in {"payment","balance_corrected"})])
            if when<latest:
                raise LoanError("loan_payment_before_posted_history")
            # Book scheduled installments only through the manual payment date.
            self._process_one(conn,row,when)
            row=self._row(conn,loan_id)
            self._payment(conn,row,identifier,when,requested,False,notes)
            return output(conn,self._row(conn,loan_id),today(),history=True)

    def correct_balance(self,loan_id,payload):
        _fields(payload,"request_id expected_revision correction_date principal accrued_interest cash_change notes")
        identifier=request_id(payload.get("request_id"))
        when=day(payload.get("correction_date"))
        principal=number(payload.get("principal"))
        accrued=number(payload.get("accrued_interest"))
        notes=_text(payload.get("notes",""),2000)
        if not notes:
            raise LoanError("loan_correction_reason_required")
        raw_cash=payload.get("cash_change",0)
        if isinstance(raw_cash,bool):
            raise LoanError("loan_invalid_amount")
        try:
            cash=Decimal(str(raw_cash))
        except (InvalidOperation,ValueError):
            raise LoanError("loan_invalid_amount") from None
        if not cash.is_finite() or abs(cash)>Decimal("1000000000000000"):
            raise LoanError("loan_invalid_amount")
        with self.store._connect() as conn:
            conn.execute("begin immediate")
            row=self._row(conn,loan_id)
            currency=row["currency"]
            principal,accrued,cash=money(principal, currency=currency),money(accrued, currency=currency),money(cash, currency=currency)
            replay=conn.execute("select * from account_loan_events where id=?",(identifier,)).fetchone()
            if replay:
                details=json.loads(replay["data"])
                if (replay["loan_id"]!=loan_id or replay["kind"]!="balance_corrected" or replay["event_date"]!=when.isoformat()
                        or details.get("principal_after")!=float(principal) or details.get("accrued_interest_after")!=float(accrued)
                        or details.get("cash_change")!=float(cash) or details.get("notes")!=notes):
                    raise LoanError("loan_request_conflict",409)
                return output(conn,row,today(),history=True)
            if when!=today():
                raise LoanError("loan_correction_must_be_today")
            if type(payload.get("expected_revision")) is not int or payload["expected_revision"]!=row["revision"]:
                raise LoanError("loan_revision_conflict",409)
            if row["archived"]:
                raise LoanError("loan_archived")
            self._process_one(conn,row,when)
            row=self._row(conn,loan_id)
            current=state(row,_events(conn,loan_id),when)
            account=self._account(conn,row["account_id"])
            tx=self._cash(conn,account,loan_id,identifier,when,"CASH_IN" if cash>0 else "CASH_OUT",abs(cash),"correction")
            self._event(conn,loan_id,identifier,when,"balance_corrected",{
                "principal_before":amount(current["principal"], currency=currency),"accrued_interest_before":amount(current["accrued"], currency=currency),
                "principal_after":float(principal),"accrued_interest_after":float(accrued),
                "cash_change":float(cash),"notes":notes,"transaction_ids":[tx] if tx else []})
            conn.execute("update account_loans set revision=revision+1,updated_at=? where id=?",(stamp(),loan_id))
            return output(conn,self._row(conn,loan_id),when,history=True)

    def archive(self,loan_id,payload):
        _fields(payload,"expected_revision")
        with self.store._connect() as conn:
            conn.execute("begin immediate")
            row=self._row(conn,loan_id)
            currency=row["currency"]
            if type(payload.get("expected_revision")) is not int or payload["expected_revision"]!=row["revision"]:
                raise LoanError("loan_revision_conflict",409)
            current=state(row,_events(conn,loan_id),today())
            if money(current["principal"]+current["accrued"], currency=currency)>0:
                raise LoanError("loan_unpaid_cannot_archive")
            if not row["archived"]:
                conn.execute("update account_loans set archived=1,revision=revision+1,updated_at=? where id=?",(stamp(),loan_id))
                self._event(conn,loan_id,str(uuid4()),today(),"archived",{})
            return output(conn,self._row(conn,loan_id),today(),history=True)

    def _process_one(self,conn,row,until):
        if row["archived"]:
            return 0
        count=0
        for when,term in due_dates(row["document"],until):
            identifier="scheduled-"+row["id"]+"-"+when.isoformat()
            if conn.execute("select 1 from account_loan_events where id=?",(identifier,)).fetchone():
                continue
            if self._payment(conn,row,identifier,when,Decimal(term["payment_amount"]),True):
                count+=1
        return count

    def process_due(self,as_of=None):
        until=day(as_of) if as_of else today()
        count=0
        with self.store._connect() as conn:
            conn.execute("begin immediate")
            for row in _rows(conn):
                count+=self._process_one(conn,row,until)
        return {"payments_posted":count,"as_of":until.isoformat()}
