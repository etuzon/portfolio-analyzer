"""Compact the complete local results for tool-limited filing review."""
import json
from pathlib import Path
from hashlib import sha256

HERE = Path(__file__).resolve().parent
raw = (HERE/"30-results.json").read_bytes()
report = json.loads(raw)
r = report["primary"]
extra = report["extra"]
print("Coordinator's exposed ledger calculation. SHA256 of full numeric report",sha256(raw).hexdigest())
print("""Audit the record and primary illustrations. Local aggregate replication is a separate task.
Do not imply that web access verifies the ledger. Source checks limited to each illustration's supplied quarterly and annual originals. Verify the raw prior Q3 gross/sales, both nine-month sales, both annual operating incomes and prior annual sales, dates, scope and any relevant cost, absorption or utilization disclosures. Use only supplied historical outcomes, no new outcomes. Reconcile illustrations or explicitly flag discrepancies without substitution. Give contrary evidence and concise locators. Treat aggregate and illustrative evidence separately. Use a single primary no_change comparison on 332 rows. Other controls including product on own subset are auxiliary (control=other). No automatic continuation. 
All changes/errors in percentage points of prior sales. Sign counts exact. Columns method MAE medianAE bias sign_hits candidate_error_wins losses ties MAE_delta. fixed19 = forecast implication only, prior_q3 = Q3 growth at prior gross rate, current_nine = nine-month growth at current rate. history_mean = three-quarter mean.""")
def show(k,v):
    print(k,*(round(v[x],6) for x in ("mae","median","bias","correct_sign","candidate_wins","losses","ties","candidate_minus_control")))
for k,v in r["core"].items():
    show(k,v)
show("history_mean",extra["history_mean"])
print("Product common subset",r["product_n"])
for k,v in (r["product"] or {}).items():
    show(k,v)
def fmt(v):
    return "[%.5f,%.5f]"%tuple(v)
print("Paired candidate minus comparator 95% percentile intervals in order MAE, medianAE, signed bias, direction pp. Omission MAE delta ranges in order issuer, sector, group, year.")
for k,d in extra["intervals"].items():
    print(k,*(fmt(v) for v in d.values()),*(fmt(v[k]) for v in extra["omit"].values()))
print("Within origin year candidate, flat, shared, annual")
for year,by_method in extra["per_year"].items():
    print(year)
    for k in ["candidate","flat","shared","annual"]:
        show(k,by_method[k])
print("First and last paired rows by origin, CIK. USD actual units. c_sales_nine in percent.")
print(json.dumps(r["examples"], indent=1))
