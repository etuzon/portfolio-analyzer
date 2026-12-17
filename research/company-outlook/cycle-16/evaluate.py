"""Reconcile blinded-by-code historical calls to public historical observations."""
from model import *
from common import put
from collections import Counter,defaultdict

def corroborated(a,prior):
    try:
        same((a,"prev_"),(prior,""))
        return sales(a,"prev_")==sales(prior)
    except Missing:return False

def grade():
    check("calls.sha256")
    b=book("later.csv")
    prior=book("inputs.csv")
    old={(t["year"],t["cik"],"current" if t["horizon"]=="year" else t["horizon"]):t
         for t in read("../cycle-14/peer.csv")}
    reasons=Counter()
    for t in read(OUT/"calls.csv"):
        if t["h"]=="q4":continue
        c,h,y=t["cik"],t["h"],int(t["year"])
        keys=members(t)
        a,g,m,errs,reports=outcome(b,h,y,keys)
        if h!="long":
            p=old[str(y),c,h]
            assert p["peers"]==t["peers"] and (a or "")==p["actual"]
            if a:
                assert abs(g-D(p["growth_gap"]))<D("1e-7") and abs(m-D(p["margin_gap"]))<D("1e-7")
        if h in ("q1","current"):
            cmp=[prior[k,"Q1",y] if h=="q1" else prior[k,"FY",y-1] for k in keys]
        else:cmp=[b[k,"FY",y+H[h][1]-1] for k in keys]
        strict=all(corroborated(i,j) for i,j in zip(reports,cmp,strict=True))
        who=("" if not errs else "peer" if c not in errs else "both" if len(errs)>1 else "target")
        own=maybe(lambda:side(100*change(reports[0],"op"),BANDS[1])==-1)
        gg,mm=axes(D(t["q3G"]),D(t["q3M"]))
        yield dict(t,actual=a or "",g=g,m=m,strict=int(strict) if a else "",reason=who,own=own,
               problem=" ".join(k+"="+v for k,v in errs.items()),outcome=reports[0]["url"],
               downLeg=int(gg<0 or mm<0))

def counts(rows,method):
    assert rows
    matrix=Counter((r["actual"],r[method]) for r in rows)
    labels=("down","flat","up")
    assert all(a in labels and p in labels for a,p in matrix)
    support=[sum(matrix[a,p] for p in labels) for a in labels]
    pred=[sum(matrix[a,p] for a in labels) for p in labels]
    tp=[matrix[a,a] for a in labels]
    avg=lambda vals:100*sum(vals)/3
    return dict(n=len(rows),hits=sum(tp),declines=support[0],misses=support[0]-tp[0],
        false=pred[0]-tp[0],severe=matrix["up","down"]+matrix["down","up"],
        balanced=avg([t/s for s,t in zip(support,tp) if s]) if all(support) else None,
        f1=avg([2*t/(s+p) for s,p,t in zip(support,pred,tp) if s+p]) if all(support) else None,
        **{a+"_"+p:matrix[a,p] for a in labels for p in labels})

def raw_tests(grades,signals):
    for h in H:
        pool=[r for r in grades if r["h"]==h]
        for f in FLAGS:
            def available(r):return signals[r["year"],r["cik"]][f]!=""
            def flag(r):return signals[r["year"],r["cik"]][f]=="1"
            def q3own(r):return signals[r["year"],r["cik"]]["q3own"]
            exists=[r for r in pool if available(r)]
            pair=[r for r in exists if r["actual"]]
            own=[r for r in exists if r["own"]!="" and q3own(r)!=""]
            yield dict(h=h,id=f,issued=len(exists),n=len(pair),
                flagged=sum(flag(r) for r in pair),trueFlags=sum(flag(r) and r["actual"]=="down" for r in pair),
                declines=sum(r["actual"]=="down" for r in pair),
                ownN=len(own),ownDeclines=sum(int(r["own"]) for r in own),
                ownMisses=sum(r["own"]==1 and not flag(r) for r in own),
                ownFalse=sum(r["own"]==0 and flag(r) for r in own),
                ownQ3Misses=sum(r["own"]==1 and q3own(r)=="0" for r in own),
                ownQ3False=sum(r["own"]==0 and q3own(r)=="1" for r in own))
def single():
    grades=list(grade())
    save("outcomes.csv",grades)
    sig={(r["year"],r["cik"]):r for r in read(OUT/"signals.csv")}
    save("standalone.csv",raw_tests(grades,sig))
    save("legs.csv",[dict(h=h,method=method,**counts([r for r in grades if r["h"]==h and r["actual"]],method))
        for h in H for method in ["q3","nine","gOnly","mOnly"]])
    print("Reconciled all earlier outcomes on the three overlapping horizons.")
if __name__=="__main__":single()
