"""Post-result pressure tests of the two interesting own-margin signals. No refits."""
from collections import defaultdict
from model import *
from study import paired

def sensitivity():
    signals={(x["cik"],x["year"]):x for x in read(OUT/"signals.csv")}
    facts=book("inputs.csv")
    later=book("later.csv")
    out=[]
    data=[]
    for f in ("inventory","orders"):
        rows=[]
        seen=set()
        for r in read(OUT/"ledger.csv"):
            if r["h"]!="future":continue
            c,y=r["cik"],int(r["year"])
            s=signals[c,str(y)]
            if not s[f] or not s["q3own"]:continue
            a,b=facts[c,"Q3",y],facts[c,"Q3",y-1]
            x,z=stock(a,f),stock(b,f)
            up=(f=="inventory")
            assert (s[f]=="1")==((x*sales(b)>z*sales(a)) if up else (x*sales(b)<z*sales(a)))
            # The current filing supplies comparative sales. Same value as last original required.
            assert sales(b)==sales(a,"prev_")
            t=later[c,"FY",y+1]
            prior=later[c,"FY",y]
            try:
                same((t,"prev_"),(prior,""))
                clean=sales(t,"prev_")==sales(prior) and number(t,"prev_op")==number(prior,"op")
            except Missing:clean=False
            status="rise" if x>z else "fall" if x<z else "same"
            sales_status="rise" if sales(a)>sales(b) else "fall" if sales(a)<sales(b) else "same"
            row=dict(issuer=c,year=str(y),factor=f,name=r["name"],group=r["linked"],linked=r["linked"],
                 manufacturing=int(2000<=int(r["sic"])<=3999),cik=c,sic=r["sic"],actual=r["own"],
                 level=int(x>z if up else x<z),sales=int(sales(a)<sales(b)),q3own=int(s["q3own"]),
                 ratio=int(s[f]),corroborated=int(clean),first=int(c not in seen),
                 numerator=status,denominator=sales_status,priorAmount=z,amount=x,
                 priorSales=sales(b),currentSales=sales(a),filing=a["url"],target=t["url"])
            seen.add(c)
            data.append(row)
            rows.append(row)
        splits=defaultdict(list)
        for r in rows:
            for axis,cell in (("all","all"),("year",r["year"]),("manufacturing",r["manufacturing"]),
                              ("first",r["first"]),("verified",r["corroborated"]),
                              ("numerator",r["numerator"]),("sales",r["denominator"])):
                splits[axis,cell].append(r)
        for (axis,key),block in splits.items():
            v=[r for r in block if r["actual"]]
            if not v:continue
            for k in ("ratio","q3own","level","sales"):
                missed=sum(r["actual"]=="1" and not r[k] for r in v)
                alarms=sum(r["actual"]=="0" and r[k] for r in v)
                out.append(dict(factor=f,axis=axis,cell=key,method=k,available=len(block),n=len(v),
                    declines=sum(r["actual"]=="1" for r in v),missed=missed,false=alarms,
                    hits=len(v)-missed-alarms,flags=sum(r[k] for r in v)))
    save("warning_inputs.csv",data)
    save("warning_checks.csv",out)
def discordance():
    data=read(OUT/"ledger.csv")
    calls=read(OUT/"calls.csv")
    by_h=[]
    for h in H:
        rows=[r for r in data if r["h"]==h]
        graded=[r for r in rows if r["actual"]]
        for k in ["v7","v6","q3","nine"]:
            errs=[r for r in graded if r[k]!=r["actual"]]
            by_h.append(dict(h=h,method=k,n=len(graded),misses=len(errs),
                 down=sum(r["actual"]=="down" for r in errs),
                 up=sum(r["actual"]=="up" for r in errs),
                 mixed=sum(r["actual"]=="flat" for r in errs),
                 growthOnly=sum(r["axis"]=="growth" for r in errs) if k=="v7" else "",
                 marginOnly=sum(r["axis"]=="margin" for r in errs) if k=="v7" else "",
                 both=sum(r["axis"]=="growth margin" for r in errs) if k=="v7" else "",
                 no_other_hit=sum(not r["caughtBy"] and r["v7"]!=r["actual"] for r in errs),
                 **{m:sum(r[m]==r["actual"] for r in errs) for m in ("v7","v6","q3","nine","mode","persistence","neutral")}))
    save("errors.csv",by_h)
if __name__=="__main__":
    sensitivity()
    discordance()
