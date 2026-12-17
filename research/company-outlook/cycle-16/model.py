"""Experimental v7. No future-file parameter in any forecast or warning function."""
from decimal import Decimal as D
from collections import Counter,defaultdict
from statistics import median
from common import OUT,read,save,members,roster,check
DIR={"positive":"up","neutral":"flat","negative":"down"}
BANDS=(D(1),D("0.5"))
EPS=D("1e-10")
H={"q1":("Q1",1,2025),"current":("FY",0,2025),"future":("FY",1,2024),"long":("FY",2,2023)}
FLAGS="sustainable owner pricing execution efficiency acquisition demand inventory orders liquidity leverage capital peers macro event".split()

class Missing(Exception):pass
def need(condition,reason):
    if not condition: raise Missing(reason)
def number(b,k,*,positive=False,unsigned=False):
    need(not b["problem"],b["problem"])
    need(b[k] not in ("","conflict"),k+"_"+(b[k] or "missing"))
    v=D(b[k])
    need(v.is_finite() and (not positive or v>0) and (not unsigned or v>=0),k+"_domain")
    return v
def sales(b,p=""): return number(b,p+"sales",positive=True)
def ratio(b,k="net",p="",unsigned=False):
    return number(b,p+k,unsigned=unsigned)/sales(b,p)
def stock(b,k,p=""):return number(b,p+k,unsigned=True)
def same(*args):
    need(set.intersection(*(set(b[k+"tags"].split()) for b,k in args)),"sales_basis")
def overlap(a,b):
    same((a,"prev_ytd_"),(b,"ytd_"))
    for k in ("ytd_sales","ytd_net"):
        need(number(a,"prev_"+k)==number(b,k),"restated_"+k)
def side(x,t):return 1 if x>t+EPS else -1 if x< -t-EPS else 0
def axes(g,m):return side(g,BANDS[0]),side(m,BANDS[1])
def label(g,m):
    k=sum(axes(g,m))
    return "up" if k==2 else "down" if k==-2 else "flat"
def compare(z): return tuple(100*(x[0]-median(x[1:])) for x in zip(*z,strict=True))
def book(path):return {(b["cik"],b["period"],int(b["year"])):b for b in read(OUT/path)}
def basic(b,p=""):
    same((b,p),(b,"prev_"+p))
    return sales(b,p)/sales(b,"prev_"+p)-1,ratio(b,p=p)
def residual(a,b,p=""):
    same((a,p),(b,p+"ytd_"))
    s=sales(a,p)-sales(b,p+"ytd_")
    need(s>0,"residual_sales")
    return s,number(a,p+"net")-number(b,p+"ytd_net")
def project(h,q,older,q1,annual,prev):
    if h in ("q1","current","q4"):
        g,m=basic(q)
        d=m-ratio(q,p="prev_")
        if h=="q1":
            same((q1,""),(q,""),(q,"prev_"))
            return g,ratio(q1)+d
        overlap(q,older)
        same((annual,""),(older,"ytd_"),(q,"ytd_"),(q,""))
        old_s,old_n=residual(annual,older)
        fourth_s=old_s*(1+g)
        fourth_m=old_n/old_s+d
        if h=="q4":return g,fourth_m
        s=sales(q,"ytd_")+fourth_s
        n=number(q,"ytd_net")+fourth_s*fourth_m
        return s/sales(annual)-1,n/s
    overlap(q,older)
    same((q,"ytd_"),(older,"ytd_"),(older,"prev_ytd_"))
    if h=="long":
        return ((sales(q,"ytd_")/sales(older,"prev_ytd_")).sqrt()-1,
            median((ratio(q,p="ytd_"),ratio(older,p="ytd_"),ratio(older,p="prev_ytd_"))))
    assert h=="future"
    overlap(annual,prev)
    same((annual,""),(prev,""),(q,"ytd_"),(older,"ytd_"),(older,"prev_ytd_"))
    last_s,last_n=residual(annual,older)
    before_s,_=residual(annual,older,"prev_")
    s=last_s+sales(q,"ytd_")
    n=last_n+number(q,"ytd_net")
    return s/(before_s+sales(older,"ytd_"))-1,n/s

def capital(b,p=""):
    v=stock(b,"assets",p)-stock(b,"funds",p)-stock(b,"due",p)+stock(b,"debt",p)
    need(v>0,"capital_nonpositive")
    return v
def roic(b):
    return 2*number(b,"op")/(capital(b)+capital(b,"prev_"))
def change(b,k,unsigned=False):
    same((b,""),(b,"prev_"))
    return ratio(b,k,unsigned=unsigned)-ratio(b,k,"prev_",unsigned)
def maybe(fn):
    try:return int(fn())
    except Missing:return ""
def warnings(q,older,q1,a,b,events,peers,policy):
    def pressure(k,sign):
        same((q,""),(q,"prev_"),(older,""))
        need(sales(q,"prev_")==sales(older),"prior_sales")
        return sign*(ratio(q,k,unsigned=True)-ratio(older,k,unsigned=True))>0
    def returns():
        need(capital(a,"prev_")==capital(b),"recast_capital")
        need(number(a,"prev_op")==number(b,"op"),"recast_op")
        return roic(a)<roic(b)
    def leadership():
        same((q,""),(a,""),(b,""))
        return ratio(q)<min(ratio(a),ratio(b))
    def execution():
        d1=change(q,"op")
        d2=change(a,"op")
        return d1<0 and d2<0
    def event(items):
        need(events and all(r["complete"]=="1" for r in events),"history")
        return any(set(r["items"].split())&items for r in events)
    checks=[
        leadership, lambda:number(a,"cfo")-stock(a,"ppe")<number(a,"net"),
        lambda:change(q,"gross")<0,execution,lambda:change(q,"sga",True)>0,
        lambda:event({"2.01"}),lambda:basic(q)[0]<0,lambda:pressure("inventory",1),
        lambda:pressure("orders",-1),lambda:stock(q,"liquid")<stock(q,"due"),
        lambda:stock(q,"debt")>stock(q,"funds"),returns,
        lambda:median(basic(x)[0] for x in peers)<0,lambda:policy[0]>policy[1],
        lambda:event({"1.03","2.04","4.02"})]
    return dict(zip(FLAGS,map(maybe,checks),strict=True))
def rows_for(b,c,y):
    return b[c,"Q3",y],b[c,"Q3",y-1],b[c,"Q1",y],b[c,"FY",y-1],b[c,"FY",y-2]
def cell(r):return axes(D(r["third_growth"]),D(r["third_margin"]))
def observe(b):
    g,m=basic(b)
    return g,m
def outcome(b,h,y,keys):
    period,offset,_=H[h]
    pairs=[]
    errs={}
    targets=[]
    for c in keys:
        f=b[c,period,y+offset]
        try:pairs.append(observe(f))
        except Missing as e:errs[c]=str(e)
        targets.append(f)
    if errs:return None,None,None,errs,targets
    g,m=compare(pairs)
    return label(g,m),g,m,{},targets
def learn():
    train=book("early.csv")
    counts=defaultdict(Counter)
    for r in roster():
        y=int(r["year"])
        if y>2017:continue
        for h in H:
            actual,*_,reports=outcome(train,h,y,members(r))
            assert all(x["cut"]<="2020-06-30" for x in reports)
            if actual: counts[h,cell(r)][actual]+=1
    table=[]
    modes={}
    for h in H:
        for g in (-1,0,1):
            for m in (-1,0,1):
                vals=counts[h,(g,m)]
                most=vals.most_common()
                v=most[0][0] if sum(vals.values())>=30 and (len(most)==1 or most[0][1]>most[1][1]) else ""
                table.append(dict(h=h,g=g,m=m,down=vals["down"],flat=vals["flat"],up=vals["up"],mode=v))
                modes[h,(g,m)]=v
    save("modes.csv",table)
    return modes

def calls():
    check("protocol.sha256")
    b=book("inputs.csv")
    modes=learn()
    events=defaultdict(list)
    for e in read(OUT/"events.csv"):events[e["cik"],int(e["year"])].append(e)
    policy={int(r["year"]):D(r["fed_target_upper_pct"]) for r in read("../cycle-7/conditions.csv")}
    predictions=[]
    signs=[]
    structural=[]
    used=set()
    for r in sorted(roster(),key=lambda r:(r["year"],r["cik"])):
        y,c=int(r["year"]),r["cik"]
        if y<2020:continue
        keys=members(r)
        assert 3<=len(set(keys))==len(keys)<=4
        disjoint=not used.intersection(keys)
        if disjoint: used.update(keys)
        reports=[rows_for(b,k,y) for k in keys]
        assert all(x["cut"]<=f"{y}-12-12" for block in reports for x in block)
        q=reports[0][0]
        for k,block,acc in zip(keys,reports,r["interim_accessions"].split(),strict=True):
            assert block[0]["acc"] in (acc,"")
        s=warnings(*reports[0],events[c,y],[p[0] for p in reports[1:]],(policy[y],policy[y-1]))
        signs.append(dict(year=y,cik=c,q3own=maybe(lambda:side(100*change(q,"op"),BANDS[1])==-1),**s))
        def gaps(prefix):return tuple(D(r[prefix+"_"+k]) for k in ("growth","margin"))
        x,z=gaps("third")
        assert label(x,z)==DIR[r["third"]] and label(*gaps("nine"))==DIR[r["nine"]]
        for h in (*H,"q4"):
            if h in H and y>H[h][2]:continue
            base="nine" if h=="current" else "third"
            a,d=gaps(base)
            prof=[]
            err={}
            for k,block in zip(keys,reports,strict=True):
                try:prof.append(project(h,*block))
                except Missing as e:err[k]=str(e)
            g,m=compare(prof) if not err else (a,d)
            if h=="q4" and err:continue
            row=dict(h=h,year=y,cik=c,name=r["name"],sic=r["sic"],batch=r["batch"],peers=r["peers"],
                disjoint=int(disjoint),source=q["url"],q3G=x,q3M=z,nineG=gaps("nine")[0],nineM=gaps("nine")[1],
                v6=DIR[r["v6"]],q3=DIR[r["third"]],nine=DIR[r["nine"]],persistence=DIR[r["persistence"]],
                neutral="flat",mode=modes.get((h,cell(r))) or DIR[r["third"]],fallback=int(bool(err)),
                exception=" ".join(k+"="+v for k,v in err.items()),predG=g,predM=m,gOnly=label(g,d),mOnly=label(a,m))
            # Single-leg alternatives are stored before the joint scorecard.
            predictions.append(row)
            if not err:
                structural.append(dict(h=h,year=y,cik=c,growth=100*prof[0][0],margin=100*prof[0][1],
                    peerGrowth=100*median(j[0] for j in prof[1:]),peerMargin=100*median(j[1] for j in prof[1:])))
    save("signals.csv",signs)
    save("projections.csv",structural)
    save("calls.csv",predictions)
    print("Calls",Counter((r["h"],r["fallback"]) for r in predictions))
if __name__=="__main__":calls()
