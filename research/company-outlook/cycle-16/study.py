"""Paired diagnostics. Run only after single-indicator results have been written."""
from collections import defaultdict
from math import sqrt
import json
import numpy as np
from evaluate import counts
from model import H,FLAGS,DIR,D,label,axes,read,save,OUT,check,members
from common import put

METHODS=["v7","v6","q3","nine","persistence","neutral","mode"]
def wilson(k,n):
    p=k/n
    z=1.959963984540054
    center=p+z*z/(2*n)
    half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [max(0.,min(100.,100*(center+d)/(1+z*z/n))) for d in (-half,half)]
def linked(rows):
    parent={}
    def root(x):
        parent.setdefault(x,x)
        while parent[x]!=x:
            x=parent[x]
        return x
    for r in rows:
        for k in members(r):parent[root(k)]=root(r["cik"])
    for r in rows:r["linked"]=root(r["cik"])
def paired(rows,groups,labels):
    # Each matrix column is one signed paired credit or one method's absolute hit.
    a=np.array([[float(r[m]==r["actual"]) for m in labels] for r in rows])
    if labels[0]=="v7":a=np.column_stack((a[:,0],a[:,0,None]-a[:,1:]))
    else:a=(a[:,0]-a[:,1])[:,None]
    n=len(rows)
    rng=np.random.default_rng(1102)
    draws={}
    summary=[{} for i in range(a.shape[1])]
    for group in groups:
        if group=="cross":
            ok=min(summary[0]["linked_n"],summary[0]["year_n"])>=2
            w=draws["linked"]*draws["year"] if ok else None
        else:
            codes,ix=np.unique([r[group] for r in rows],return_inverse=True)
            size=len(codes)
            ok=size>=2
            for s in summary:s[group+"_n"]=size
            if ok:
                w=rng.multinomial(size,np.full(size,1./size),5000).astype(np.int16)[:,ix]
                if group in ("linked","year"):draws[group]=w
        if ok:
            den=w.sum(axis=1)
            valid=den>0
            dist=100*(w.astype(float)@a)[valid]/den[valid,None]
            intervals=np.percentile(dist,[2.5,97.5],axis=0).T.tolist()
        else:intervals=[[None,None] for s in summary]
        for s,(lo,hi) in zip(summary,intervals,strict=True):
            s[group+"_lo"]=lo
            s[group+"_hi"]=hi
    return summary
def graded(rows):return [r for r in rows if r["actual"]]
def contrast(rows,m,base):
    pair=graded(rows)
    win=sum(t[m]==t["actual"]!=t[base] for t in pair)
    loss=sum(t[base]==t["actual"]!=t[m] for t in pair)
    changed=sum(t[base]!=t[m] for t in pair)
    un=sum(t[base]!=t[m] and not t["actual"] for t in rows)
    return dict(delta=100*(win-loss)/len(pair),won=win,lost=loss,changed=changed,
          unknownDisagreements=un,lowerBound=100*(win-loss-un)/len(rows),
          upperBound=100*(win-loss+un)/len(rows))
def two_way(r,m):
    a,b=r["actual"],r[m]
    if not a:return ""
    if a==b:return "hit"
    if {a,b}=={"up","down"}:return "opposite"
    return "missed_decline" if a=="down" else "false_decline" if b=="down" else "other"
def prep():
    s={(r["year"],r["cik"]):r for r in read(OUT/"signals.csv")}
    for t in read(OUT/"outcomes.csv"):
        for k in ("q3G","q3M","predG","predM","g","m","nineG","nineM"):
            t[k]=D(t[k]) if t[k] else None
        t["v7"]=label(t["predG"],t["predM"])
        t["v7error"]=two_way(t,"v7")
        t["v6error"]=two_way(t,"v6")
        tests=s[t["year"],t["cik"]]
        t["warnings"]=" ".join(f for f in FLAGS if tests[f]=="1")
        t["unknown"]=" ".join(f for f in FLAGS if tests[f]=="")
        t["caughtBy"]=" ".join(m for m in METHODS[1:] if t["actual"]==t[m])
        t["axis"]=""
        if t["actual"]:
            x=axes(t["predG"],t["predM"])
            z=axes(t["g"],t["m"])
            t["axis"]=" ".join(k for k,a,b in zip(("growth","margin"),x,z) if a!=b)
        yield t
def groups(rows,h):
    for axis in ("all","disjoint","strict","strict_disjoint","fallback","core","manufacturing",
                 "other","year","sic","batch"):
        splits=defaultdict(list)
        for r in rows:
            if axis=="disjoint" and r["disjoint"]!="1":continue
            if axis=="strict_disjoint" and (r["disjoint"]!="1" or r["strict"]!="1"):continue
            if axis=="strict" and r["strict"]!="1":continue
            if axis=="core" and r["fallback"]!="0" or axis=="fallback" and r["fallback"]!="1":continue
            factory=2000<=int(r["sic"])<=3999
            if axis=="manufacturing" and not factory or axis=="other" and factory:continue
            splits[r.get(axis,axis) if axis in ("year","sic","batch") else axis].append(r)
        for v,b in sorted(splits.items()):
            p=graded(b)
            if axis=="batch":assert len(b)<=10
            for method in METHODS+["gOnly","mOnly"]:
                yield dict(h=h,axis=axis,value=v,method=method,attempts=len(b),
                    **(counts(p,method) if p else {k:0 if k=="n" else "" for k in counts(graded(rows),"q3")}))
def pack(r):
    out={k:r[k] or None for k in ["h","name","cik","peers","actual","source","outcome","reason",*METHODS]}
    out.update(year=int(r["year"]),fallback=bool(int(r["fallback"])))
    for k in ["g","m","predG","predM","q3G","q3M"]:out[k]=float(r[k]) if r[k]!=None else None
    return out
def residuals():
    old={(r["year"],r["cik"]):r for r in read("../cycle-7/final-grades.csv")}
    for t in read(OUT/"calls.csv"):
        if t["h"]!="q4":continue
        o=old[t["year"],t["cik"]]
        assert o["peers"]==t["peers"]
        t.update(v7=label(D(t["predG"]),D(t["predM"])),actual=DIR.get(o["fourth"],""),
            reason=o["fourth_status"],g=o["fourth_growth"],m=o["fourth_margin"])
        yield t

def run():
    check("single.sha256")
    check("calls.sha256")
    result=dict(horizons=[],cases=[],factors=[])
    allrows=list(prep())
    full=[]
    comps=[]
    sensitivity=[]
    probes=[]
    ablations=[]
    raw={(r["h"],r["id"]):{k:int(v) for k,v in r.items() if k not in ("h","id")}
              for r in read(OUT/"standalone.csv")}
    for h in H:
        rows=[r for r in allrows if r["h"]==h]
        linked(rows)
        p=graded(rows)
        core=[r for r in p if r["fallback"]=="0"]
        def hits(rs,m):return sum(r[m]==r["actual"] for r in rs)
        base="nine" if h=="current" else "q3"
        box=dict(id=h,attempted=len(rows),graded=len(p),issuers=len({r["cik"] for r in p}),
            fallback=len(p)-len(core),coreN=len(core),coreHits=hits(core,"v7"),
            coreBaseHits=hits(core,base),methods=[],vs=[])
        result["horizons"].append(box)
        result["cases"].extend(map(pack,rows))
        sensitivity.extend(groups(rows,h))
        axes=("cik","sic","year","linked","cross")
        bands=paired(p,axes,METHODS)
        for j,m in enumerate(METHODS):
            stats=counts(p,m)
            lo,hi=wilson(stats["hits"],len(p))
            box["methods"].append(dict(id=m,lo=lo,hi=hi,**stats))
            full.append(dict(h=h,method=m,attempts=len(rows),lo=lo,hi=hi,**stats))
            meta=contrast(rows,"v7",m)
            if j:
                box["vs"].append(dict(id=m,lo=bands[j]["cross_lo"],hi=bands[j]["cross_hi"],**meta))
            comps.append(dict(h=h,control=m if j else "v7_accuracy",n=len(p),
                **(meta if j else {k:None for k in meta}),**bands[j]))
        for f in FLAGS:
            can=[r for r in rows if f not in r["unknown"].split()]
            b=graded(can)
            for t in can:
                t["overlay"]="down" if t["q3"]=="flat" and t["downLeg"]=="1" and f in t["warnings"].split() else t["q3"]
            inputs=raw[h,f]
            a=counts(b,"overlay")
            z=counts(b,"q3")
            assert inputs["n"]==a["n"] and inputs["declines"]==a["declines"]
            interval=paired(b,("year","linked","cross"),["overlay","q3"])[0]
            info=dict(h=h,id=f,**inputs,baseline=z["hits"],hits=a["hits"],severe=a["severe"],
                baseSevere=z["severe"],misses=a["misses"],baseMisses=z["misses"],false=a["false"],
                baseFalse=z["false"],**contrast(can,"overlay","q3"),
                lo=interval["cross_lo"],hi=interval["cross_hi"])
            probes.append(dict(info,**interval))
            result["factors"].append(info)
        for r in rows:r.pop("overlay",None)
        for m in ("gOnly","mOnly"):
            ci=paired(p,axes,[m,base])[0]
            ablations.append(dict(h=h,model=m,control=base,n=len(p),**contrast(rows,m,base),**ci))
        print(h,len(rows),len(p),"core",len(core),[x["hits"] for x in box["methods"]],flush=True)
    q4=list(residuals())
    linked(q4)
    b=graded(q4)
    for m in METHODS[:-1]:
        z=counts(b,m)
        lo,hi=wilson(z["hits"],len(b))
        full.append(dict(h="q4",method=m,attempts=len(q4),lo=lo,hi=hi,**z))
    save("implied.csv",q4)
    save("ledger.csv",allrows)
    save("metrics.csv",full)
    save("paired.csv",comps)
    save("leg_contrasts.csv",ablations)
    save("factors.csv",probes)
    save("subsets.csv",sensitivity)
    put("results.json",json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n")
if __name__=="__main__":run()
