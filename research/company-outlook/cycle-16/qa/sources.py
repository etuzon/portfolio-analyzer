"""Read only the public SEC archives named by the Cycle 16 source manifest."""
import csv
import gzip
import json
import re
from collections import defaultdict, Counter
from datetime import date, datetime, timezone
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ARCHIVE = BASE.parents[2] / ".runtime"

def records(name):
    with (BASE / (name + ".csv")).open() as fp:
        yield from csv.DictReader(fp)

SALES = ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
         "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax")
FLOW = dict(sales=SALES, net=("NetIncomeLoss",), op=("OperatingIncomeLoss",),
            gross=("GrossProfit",), sga=("SellingGeneralAndAdministrativeExpense",),
            cfo=("NetCashProvidedByUsedInOperatingActivities",),
            ppe=("PaymentsToAcquirePropertyPlantAndEquipment",))
STOCK = dict(inventory=("InventoryNet",), orders=("ContractWithCustomerLiabilityCurrent",),
             liquid=("AssetsCurrent",), due=("LiabilitiesCurrent",), assets=("Assets",),
             debt=("LongTermDebtCurrent",), funds=("CashAndCashEquivalentsAtCarryingValue",))
SCOPE = {"1.03", "2.04", "4.02", "2.01"}

def raw(origin):
    cik, path = origin["cik"], origin["path"]
    if origin["kind"] == 'filings':
        assert re.fullmatch(r"f011-cycle7/sec/CIK" + cik + r"(-submissions-\d+)?\.json\.gz", path)
    else:
        assert re.fullmatch(r"f011-cycle[2345]/" + cik + r"\.gz", path)
    with gzip.open(ARCHIVE / path) as f:
        data = f.read()
    assert sha256(data).hexdigest() == origin["sha256"]
    doc = json.loads(data, parse_float=Decimal)
    assert int(doc.get("cik", cik)) == int(cik)
    return doc

def available(entrance, end):
    return (entrance["filingDate"] <= end and
            datetime.fromisoformat(entrance["acceptanceDateTime"]).astimezone(timezone.utc).date()
            <= date.fromisoformat(end))

def check():
    files, expected, events = (defaultdict(list) for _ in range(3))
    for s in records("sources"):
        files[s["cik"]].append(s)
    for source in ("inputs", "early", "later"):
        for obs in records(source):
            expected[obs["cik"]].append(obs)
    for e in records("events"):
        assert e["complete"] == '1'
        events[e["cik"]].append(e)
    assert events.keys() <= expected.keys() == files.keys()
    fields, checks, defects, samples = Counter(), Counter(), Counter(), {}
    def match(a, b, label, obs):
        if a != b:
            defects[label] += 1
            samples.setdefault(label, (a, b, obs.get("cik"), obs.get("acc"), obs.get("year")))
    for cik, docs in files.items():
        fs, facts = {}, defaultdict(lambda: defaultdict(set))
        for origin in docs:
            source = raw(origin)
            checks["digests"] += 1
            if origin["kind"] == 'filings':
                table = source["filings"]["recent"] if "filings" in source else source
                for i, key in enumerate(table["accessionNumber"]):
                    if table["form"][i] in {"10-K", "10-Q", "8-K"}:
                        fs[key] = {k:v[i] for k,v in table.items()}
            else:
                for tags in [*STOCK.values(), *FLOW.values()]:
                    for tag in tags:
                        for point in source["facts"].get("us-gaap",{}).get(tag,{}).get("units",{}).get("USD",[]):
                            key = (point.get("fp"), point["accn"], point["form"], point["filed"], point.get("start"), point["end"])
                            facts[key][tag].add(point["val"])
        by_period = defaultdict(list)
        for f in fs.values():
            by_period[f["form"],f["reportDate"]].append(f)
        for row in expected[cik]:
            checks["observations"] += 1
            period, year = row["period"], int(row["year"])
            end = str(year)+dict(FY="-12-31",Q3="-09-30",Q1="-03-31")[period]
            cutoff = dict(FY=f"{year+1}-06-30",Q3=f"{year}-12-12",Q1=f"{year}-06-30")[period]
            form = "10-K" if period=="FY" else "10-Q"
            assert [form, end, cutoff] == [row[k] for k in ("form", "end", "cut")]
            candidates = by_period[form, end]
            if row["problem"]:
                assert not any(row[k] for k in list(row)[11:])
                if row["problem"] != "coverage":
                    match(any(available(z, cutoff) for z in candidates),False,"missing_first",row)
                continue
            first = min(candidates, key=lambda z:(z["filingDate"], z["acceptanceDateTime"]))
            assert available(first,cutoff)
            assert [first[k] for k in ("accessionNumber", "filingDate", "acceptanceDateTime")] == [row[k] for k in ("acc","filed","accepted")]
            checks["originals"] += 1
            for prefix, y in (("",year),("prev_",year-1)):
                for group in ("flow","stock","cumulative"):
                    start = None if group=="stock" else str(y)+("-07-01" if period=="Q3" and group=="flow" else "-01-01")
                    key = period, row["acc"], form, row["filed"], start, str(y)+end[4:]
                    cols = {"flow":FLOW,"stock":STOCK, "cumulative":{k:FLOW[k] for k in ("sales","net")}}[group]
                    pre = prefix+("ytd_" if group=="cumulative" else "")
                    for name, tags in cols.items():
                        amounts = {x for t in tags for x in facts[key][t]}
                        cell = row[pre+name]
                        amount = Decimal(cell) if cell not in ("", "conflict") else cell
                        match(amount,next(iter(amounts)) if len(amounts)==1 else ("conflict" if amounts else ""),name,row)
                        fields[name] += 1
        for year in {e["year"] for e in events[cik]}:
            hits = {}
            for a,f in fs.items():
                if f["form"]=="8-K" and f["filingDate"][:4]==year and available(f,year+"-12-12"):
                    items = set(re.findall(r"\d+\.\d+",f["items"])) & SCOPE
                    if items:
                        hits[a] = (items,f["filingDate"],f["acceptanceDateTime"])
            selected = {e["acc"]:(set(e["items"].split()),e["filed"],e["accepted"])
                        for e in events[cik] if e["year"]==year and e["items"]}
            checks["event_windows"] += 1
            checks["item_filings"] += len(hits)
            match(hits,selected,"8-K",{"year":year,"cik":cik})
    print(dict(checks), sum(fields.values()), "amount cells checked including blanks")
    if defects:
        print(dict(defects),samples)
        raise AssertionError("SEC mismatch")

if __name__ == "__main__":
    check()
