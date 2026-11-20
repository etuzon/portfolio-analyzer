"""Independent financial arithmetic from the actual authenticated browser context."""
from __future__ import annotations
from datetime import date
import json
import math
from pathlib import Path

folder=Path(__file__).parent
observations=json.loads((folder/"live-browser-results.json").read_text())
checks=[]
for observation in observations:
    context=observation["context"]
    actual=observation["assessment"]
    cutoff=context["observed_at"][:10]
    expected_cash=0
    # This live fixture deliberately has one account and one native currency;
    # provider/FX normalization is separately covered in the frozen catalog.
    assert all(a["currency"]==context["base_currency"] for a in context["accounts"])
    assert all(i["holding"]["currency"]==context["base_currency"] for i in context["items"])
    for account in context["accounts"]:
        cash=account["initial_cash"]
        for tx in context["transactions"]:
            if tx["account_db_id"]!=account["id"] or tx["trade_date"]>cutoff:continue
            sign={"BUY":-1,"SELL":1,"SHORT":1,"CASH_IN":1,"CASH_OUT":-1,"DIVIDEND":1,"INTEREST":1,"FEE":-1}.get(tx["action"],0)
            cash+=sign*tx["quantity"]*tx["price"]
        expected_cash+=cash
    expected_security=sum(i["holding"]["market_value"] for i in context["items"])
    expected_equity=expected_cash+expected_security
    assert math.isclose(actual["net_equity"],expected_equity,abs_tol=1e-8)
    company_checks=[]
    for item in context["items"]:
        company=item["financial_risk"]["company"]
        if company is None:continue
        end=date.fromisoformat(company["fiscal_date"])
        start=date.fromisoformat(company["period_start"])
        assert 335 <= (end-start).days+1 <=395
        assert company["filing_date"]<=cutoff and company["fiscal_date"]<=company["filing_date"]
        assert (date.fromisoformat(cutoff)-end).days<=550
        m=company["metrics"]
        ratios={"interest_coverage":m["operating_income"]/m["interest_expense"],
                "current_ratio":m["current_assets"]/m["current_liabilities"],
                "free_cash_flow":m["operating_cash_flow"]-abs(m["capital_expenditures"]),
                "net_debt":m["total_debt"]-m["cash"],
                "net_margin_pct":100*m["net_income"]/m["revenue"],
                "refinancing_gap":max(0,m["debt_due_12m"]-m["cash"]-m["committed_facilities"])}
        security=next(s for s in actual["securities"] if s["security_key"]==item["financial_risk"]["security_key"])
        for name,value in ratios.items():assert math.isclose(security["company"]["ratios"][name],value,abs_tol=1e-8)
        assert security["company"]["verification_status"]=="user_entered"
        company_checks.append({"symbol":item["holding"]["symbol"],"expected_ratios":ratios,"actual_ratios":security["company"]["ratios"]})
    assert actual["historical"]["probability"] is None
    checks.append({"language":observation["language"],"width":observation["width"],"cutoff":cutoff,
        "currency":context["base_currency"],"independent_ledger_cash":expected_cash,"independent_securities":expected_security,
        "independent_net_equity":expected_equity,"actual_net_equity":actual["net_equity"],
        "company_checks":company_checks,"historical_probability":actual["historical"]["probability"],"verdict":"pass"})
(folder/"live-api-number-parity.json").write_text(json.dumps(checks,indent=2,ensure_ascii=False))
print(json.dumps({"journeys":len(checks),"verdict":"pass","cash":checks[0]["independent_ledger_cash"],"securities":checks[0]["independent_securities"],"net_equity":checks[0]["independent_net_equity"]}))
