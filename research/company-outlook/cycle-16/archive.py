"""Re-extract a narrow set of observations only for the exposed member-years."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC,datetime
from decimal import Decimal as D
import json,gzip,sys
from common import ARCH, read,save,check,roster,members,digest

REV=("Revenues","SalesRevenueNet","RevenueFromContractWithCustomerExcludingAssessedTax")
TAX="RevenueFromContractWithCustomerIncludingAssessedTax"
STOCK=dict(inventory="InventoryNet",orders="ContractWithCustomerLiabilityCurrent",
    liquid="AssetsCurrent",due="LiabilitiesCurrent",assets="Assets",debt="LongTermDebtCurrent",
    funds="CashAndCashEquivalentsAtCarryingValue")
FLOW=dict(net="NetIncomeLoss",op="OperatingIncomeLoss",gross="GrossProfit",
    sga="SellingGeneralAndAdministrativeExpense",cfo="NetCashProvidedByUsedInOperatingActivities",
    ppe="PaymentsToAcquirePropertyPlantAndEquipment")
WINDOWS={"Q1":("01-01","03-31","06-30"),"Q3":("07-01","09-30","12-12"),
         "FY":("01-01","12-31","06-30")}
WANTED=set(REV)|{TAX}|set(STOCK.values())|set(FLOW.values())

def sources():
    firms=defaultdict(set)
    for r in roster():
        for c in members(r): firms[c].add(int(r["year"]))
    items=defaultdict(list)
    for r in read("../cycle-7/sources.csv"):
        c=r["cik_or_quarter"]
        if c in firms:
            assert r["url"].endswith(f"/companyfacts/CIK{c}.json")
            items[c].append(dict(cik=c,kind="facts",path=r["archive"]+"/"+c+".gz",
                 sha256=r["sha256_raw_json_or_sub_txt"],url=r["url"],retrieved=r["retrieved_utc"]))
    for r in read("../cycle-7/submissions.csv"):
        c=r["cik"]
        if c in firms:
            assert r["archive"].startswith("CIK"+c)
            items[c].append(dict(cik=c,kind="filings",path="f011-cycle7/sec/"+r["archive"]+".gz",
                sha256=r["sha256"],url=r["url"],retrieved=r["retrieved_utc"]))
    for c in sorted(firms):
        assert len(items[c])>=2 and [a["kind"] for a in items[c]].count("facts")==1
        yield c,sorted(firms[c]),items[c]

def raw(r):
    blob=gzip.decompress((ARCH/r["path"]).read_bytes())
    assert digest(blob)==r["sha256"]
    obj=json.loads(blob,parse_float=D)
    if "cik" in obj: assert str(obj["cik"]).zfill(10)==r["cik"]
    return obj

def history(c,refs):
    h=defaultdict(set)
    missed=[]
    keys="form filingDate reportDate acceptanceDateTime accessionNumber primaryDocument items".split()
    for r in refs:
        v=raw(r)
        if "filings" in v:
            for part in v["filings"]["files"]:
                if not any(k["path"].endswith("/"+part["name"]+".gz") for k in refs):
                    missed.append((part["filingFrom"],part["filingTo"]))
            v=v["filings"]["recent"]
        for form,date,end,t,a,doc,items in zip(*(v[k] for k in keys),strict=True):
            if form in ("10-Q","10-K","8-K"):
                h[form,end if form!="8-K" else "event"].add((date,t,a,doc,items))
    return h,missed

def valid(t,begin,cut):
    try:
        dt=datetime.fromisoformat(t)
        return dt.tzinfo is not None and begin<dt.astimezone(UTC).date().isoformat()<=cut
    except (TypeError,ValueError):return False

def url(c,a,doc):return f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{a.replace('-','')}/{doc}"
def first(c,period,y,h,missed):
    _,end,last=WINDOWS[period]
    form="10-K" if period=="FY" else "10-Q"
    dt,cut=f"{y}-{end}",f"{y+int(period=='FY')}-{last}"
    base=dict(cik=c,period=period,year=y,end=dt,cut=cut,form=form,filed="",accepted="",acc="",url="",problem="")
    if any(a<=cut and b>dt for a,b in missed):return dict(base,problem="coverage")
    found=[v for v in h[form,dt] if dt<v[0]<=cut]
    if not found:return dict(base,problem="no_original")
    filed,t,a,doc,_=min(found)
    if not valid(t,dt,cut):return dict(base,problem="time")
    return dict(base,filed=filed,accepted=t,acc=a,url=url(c,a,doc))

def index(facts,wanted):
    tab=defaultdict(lambda:defaultdict(set))
    for tag in WANTED:
        for x in facts.get(tag,{}).get("units",{}).get("USD",[]):
            if x["accn"] not in wanted:continue
            n=x["val"]
            if type(n) not in (int,D) or not D(n).is_finite(): n=None
            key=(x["accn"],x["form"],x["filed"],x.get("fp"),x.get("start",""),x["end"])
            tab[key][tag].add(n)
    return tab
def one(s):
    if not s:return ""
    return str(next(iter(s))) if len(s)==1 and None not in s else "conflict"
def enrich(b,tab):
    p=b["period"]
    y=b["year"]
    start,end,_=WINDOWS[p]
    for prefix,year in [("",y),("prev_",y-1)]:
        def get(day):
            return tab.get((b["acc"],b["form"],b["filed"],p,f"{year}-{day}" if day else "",f"{year}-{end}"),{})
        for k,day in (("",start),("ytd_","01-01")):
            vals=get(day)
            b[prefix+k+"tags"]=" ".join(sorted(t for t in REV if t in vals))
            b[prefix+k+"sales"]=one(set().union(*(vals.get(t,set()) for t in (*REV,TAX))))
            for name,tag in FLOW.items():
                if not k or name=="net":b[prefix+k+name]=one(vals.get(tag))
        instant=get("")
        for name,tag in STOCK.items(): b[prefix+name]=one(instant.get(tag))
    return b

def process(task):
    (c,years,refs),phase=task
    h,missed=history(c,refs[1:])
    needed=set()
    events=[]
    for y in years:
        if phase=="inputs":
            needed.update({("Q3",y),("Q3",y-1),("Q1",y),("FY",y-1),("FY",y-2)})
            if y<2020:continue
            start,cut=f"{y-1}-12-31",f"{y}-12-12"
            ok=not any(a<=cut and b>start for a,b in missed)
            matches=[]
            for date,t,a,doc,items in sorted(h["8-K","event"]):
                if start<date<=cut:
                    if not valid(t,start,cut):ok=False
                    fl=set(items.replace(" ","").split(",")) & {"2.01","1.03","2.04","4.02"}
                    if fl:matches.append((date,t,a,doc,fl))
            for date,t,a,doc,fl in matches or [("","","","",[])]:
                events.append(dict(year=y,cik=c,complete=int(ok),items=" ".join(sorted(fl)),filed=date,
                    accepted=t,acc=a,url=url(c,a,doc) if a else ""))
        else:
            needed.update({("Q1",y+1),("FY",y)})
            if y<=2024:needed.add(("FY",y+1))
            if y<=2023:needed.add(("FY",y+2))
    bases=[first(c,p,y,h,missed) for p,y in sorted(needed)]
    tab=index(raw(refs[0])["facts"].get("us-gaap",{}),{b["acc"] for b in bases if not b["problem"]})
    return [enrich(b,tab) for b in bases],events

if __name__=="__main__":
    phase=sys.argv[1]
    assert phase in ("inputs","early","later")
    check("protocol.sha256")
    jobs=list(sources())
    if phase=="inputs": save("sources.csv",[r for _,_,refs in jobs for r in refs])
    else:
        jobs=[(c,[y for y in years if (y<2020)==(phase=="early")],refs) for c,years,refs in jobs]
        jobs=[j for j in jobs if j[1]]
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(process,[(job,phase) for job in jobs],chunksize=3))
    rows=[r for block,_ in data for r in block]
    save(phase+".csv",rows)
    if phase=="inputs":save("events.csv",[r for _,block in data for r in block])
    print(phase,len(jobs),len(rows),sum(not r["problem"] for r in rows))
