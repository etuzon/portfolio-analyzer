"""Audit the later sensitivity tables independently of the study helpers."""
from collections import defaultdict, Counter
from oracle import (rows,index,signals,raw,late,prior,basis,optional,band,amount,own,encode)
from finance import equal

def issues(ledger):
    errors=list(rows("errors"))
    all_methods="v7 v6 q3 nine mode neutral persistence".split()
    for x in errors:
        graded=[r for (h,_,_),r in ledger.items() if h==x["h"] and r['actual']]
        wrong=[r for r in graded if r["actual"]!=r[x["method"]]]
        equal(len(graded),x["n"])
        equal(len(wrong),x["misses"])
        equal(sum(all(r[k]!=r["actual"] for k in all_methods) for r in wrong),x["no_other_hit"])
        for k in all_methods: equal(sum(r[k]==r['actual'] for r in wrong),x[k])
        for label in ['up','down','flat']:
            equal(sum(r['actual']==label for r in wrong),x["mixed" if label=="flat" else label])
        if x["method"]=='v7':
            mismatch=Counter()
            for r in wrong:
                hypothetical=band(float(r['predG']),float(r['predM']))
                realized=band(float(r['g']),float(r['m']))
                which=tuple(u!=v for u,v in zip(hypothetical,realized))
                mismatch[which]+=1
            for key,u,v in (("both",True,True),("growthOnly",True,False),("marginOnly",False,True)):
                equal(mismatch[u,v],x[key])
    print(len(errors),"failure breakdowns")

def slices(ledger):
    group=defaultdict(list)
    for (h,y,c),r in ledger.items():
        d=r['disjoint']=='1'
        s=r['strict']=='1'
        f=2000<=int(r["sic"])<4000
        keys=["all","core" if r["fallback"]=="0" else "fallback","manufacturing" if f else "other"]
        if d:keys.append("disjoint")
        if s:keys.append("strict")
        if s and d:keys.append("strict_disjoint")
        for k in keys: group[h,k,k].append(r)
        for k in ('year','batch','sic'): group[h,k,r[k]].append(r)
    count=0
    for t in rows("subsets"):
        block=group[t["h"],t["axis"],t["value"]]
        p=[r for r in block if r["actual"]]
        assert len(block)==int(t["attempts"]) and len(p)==int(t["n"])
        count+=1
        if not p:
            assert not t["hits"]
            continue
        tab=Counter((r['actual'],r[t['method']]) for r in p)
        assert sum(v for (i,j),v in tab.items() if i==j)==int(t['hits'])
        for (i,j),v in tab.items():equal(v,t[i+'_'+j])
    assert count==len(group)*9
    print(count,"subgroup denominators and matches")

def warnings(ledger):
    table=index("warning_inputs","year","cik","factor")
    seen=set()
    parts=defaultdict(list)
    for y,c in sorted(prior):
        if not 2020<=y<=2024:continue
        x=signals(y,c)
        if x["q3own"] is None:continue
        for f in ["orders","inventory"]:
            if x[f] is None:continue
            uid=y,c,f
            r=table[uid]
            current,past=raw[y,c,"Q3"],raw[y-1,c,"Q3"]
            t,prior_year=late[y+1,c,"FY"],late[y,c,"FY"]
            get=lambda q,k:int(q[k])
            a,b=get(current,f),get(past,f)
            s,z=get(current,"sales"),get(past,"sales")
            true=optional(lambda:own(t))
            assert r["actual"]==encode(true)
            def verified():
                basis((t,'prev_'),(prior_year,''))
                return all(amount(t,"prev_"+k)==amount(prior_year,k) for k in ("sales","op"))
            first=(c,f) not in seen
            seen.add((c,f))
            is_mfg=2000<=int(ledger["future",y,c]["sic"])<4000
            def trend(d):return "rise" if d>0 else "fall" if d<0 else "same"
            signs=dict(level=(a>b if f=="inventory" else a<b),sales=s<z,q3own=x["q3own"],ratio=x[f])
            assert signs['ratio']==(a*z>b*s if f=="inventory" else a*z<b*s)
            for k,v in signs.items():assert encode(v)==r[k]
            for ax,cell in dict(all="all",year=str(y),manufacturing=encode(is_mfg),first=encode(first),
                                verified=encode(bool(optional(verified))),numerator=trend(a-b),sales=trend(s-z)).items():
                parts[f,ax,cell].append((signs,true))
    n=0
    for t in rows("warning_checks"):
        block=parts[t['factor'],t['axis'],t['cell']]
        pairs=[(s[t['method']],truth) for s,truth in block if truth is not None]
        assert pairs
        for k,v in dict(available=len(block),n=len(pairs),declines=sum(b for a,b in pairs),
                        missed=pairs.count((False,True)),false=pairs.count((True,False)),
                        hits=sum(a==b for a,b in pairs),flags=sum(a for a,b in pairs)).items():
            equal(v,t[k])
        n+=1
    print(len(table),"warning inputs,",n,"change and coverage summaries")

def explain(ledger):
    from statistics import median
    from oracle import ctl, classify, projection, target, group, HORIZONS
    old=index("../cycle-8/final-grades","year","cik")
    explanations=index("explanations","h","year","cik")
    tallies={h:Counter() for h in HORIZONS}
    rules=[("sales",12,20),("earnings",10,30),("margin",10,20),("cash",5,15),
           ("leverage",2,30),("liquidity",1,.8),("change",5,5)]
    for uid,frozen in old.items():
        r=ctl[uid]
        # Spreads already carry the favorable sign, including lower debt.
        p=[round(w*max(0,min(1,(float(r[k+"_spread"])/spread+1)/2)),1) for k,w,spread in rules]
        assert p==list(map(float,frozen["annual_parts"].split()))
        score=round(sum(p)/45*100,1)
        equal(score,frozen["v6_score"])
        expected="negative" if score<35 else "positive" if score>=65 else "neutral"
        assert expected==r["v6"]==frozen["v6"]
        assert frozen["peers"]==r["peers"]
    assert set(explanations)=={k for k,t in ledger.items() if t["actual"]}
    for (h,y,c),row in explanations.items():
        r=ledger[h,y,c]
        frozen=old[y,c]
        for k,field in dict(annual_parts="annual_parts",v6score="v6_score").items():assert row[k]==frozen[field]
        for k,field in dict(available_warnings="warnings",unsupported="unknown",other_correct="caughtBy",
                            actual="actual",v6="v6",v7="v7",prior_year="persistence").items():
            assert row[k]==r[field]
        lag,p,_=HORIZONS[h]
        members=group(y,c)
        documents=[late[y+lag,j,p] for j in members]
        assert row["peer_results"].split()==[x["url"] for x in documents[1:]]
        actual=[target(x) for x in documents]
        def estimate(j):
            if r["fallback"]=="0": return projection(h,y,j)
            q=raw[y,j,"Q3"]
            pre="ytd_" if h=="current" else ""
            return float(q[pre+"sales"])/float(q["prev_"+pre+"sales"])-1,float(q[pre+"net"])/float(q[pre+"sales"])
        pred=[estimate(j) for j in members]
        def summarize(series,i):
            return 100*series[0][i],100*median(s[i] for s in series[1:])
        actual_only,peers_only=[],[]
        for i,k in enumerate(["growth","margin"]):
            a,b=summarize(actual,i)
            x,z=summarize(pred,i)
            for key,value in dict(forecast=x,actual=a,peer_forecast=z,peer_actual=b,
                                  target_error=x-a,peer_error=z-b).items():equal(value,row[k+"_"+key])
            actual_only.append(a-z)
            peers_only.append(x-b)
        assert classify(*actual_only)==row['only_target_known']
        assert classify(*peers_only)==row['only_peers_known']
        assert classify(float(r["g"]),float(r["predM"]))==row["only_growth_known"]
        assert classify(float(r["predG"]),float(r["m"]))==row["only_margin_known"]
        a,b=band(float(r["predG"]),float(r["predM"])),band(float(r["g"]),float(r["m"]))
        assert row["outcome_axes_changed"]==(" ".join(k for i,k in enumerate(("growth","margin")) if a[i]!=b[i]) or "neither")
        out=tallies[h]
        out["graded"]+=1
        if row["actual"]!=row["v6"]:
            out["v6_wrong"]+=1
            out["v6_wrong_prior_right"]+=row["actual"]==row["prior_year"]
            out["v6_wrong_q3_right"]+=row["actual"]==row["q3"]
        if row["actual"]!=row["v7"]:
            out["v7_wrong"]+=1
            out[["neither","target_only","peers_only","either"][
                int(classify(*actual_only)==row['actual'])+2*int(classify(*peers_only)==row['actual'])]]+=1
        elif row["actual"]=='flat':
            out["mixed_hit"]+=1
            out["mixed_wrong_band"]+=a!=b
            out["mixed_both_wrong"]+=(a[0]!=b[0] and a[1]!=b[1])
    for line in rows("attribution"):
        assert {k:int(v) for k,v in line.items() if k!="h"}==dict(tallies[line["h"]])
    print(len(old),"seven-part annual scores and",len(explanations),"ex post attributions")

if __name__=="__main__":
    ledger=index("ledger","h","year","cik")
    issues(ledger)
    slices(ledger)
    warnings(ledger)
    explain(ledger)
