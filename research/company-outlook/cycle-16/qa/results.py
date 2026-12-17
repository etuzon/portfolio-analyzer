"""Verify labels first. Recompute confusion matrices, paired changes, coverage and uncertainty."""
from collections import Counter, defaultdict
from itertools import product
from math import sqrt
from statistics import mean, NormalDist
import json
import numpy as np
from oracle import (BASE,DIRECTIONS,HORIZONS,check,finish,inspect,index,rows,group,signals,
                    band,origin,basis,amount,optional,late,ctl,prior)

def scores(subset,key):
    pair=[r for r in subset if r['actual']]
    obs=[(r['actual'],r[key]) for r in pair]
    y,p=zip(*obs)
    table=Counter(obs)
    n=len(pair)
    hits=sum(i==j for i,j in obs)
    missed=sum(i=='down' and j!='down' for i,j in obs)
    fp=sum(i!='down' and j=='down' for i,j in obs)
    opposite=sum({i,j}=={'down','up'} for i,j in obs)
    recall=mean(table[d,d]/y.count(d) for d in DIRECTIONS)
    f=mean(2*table[d,d]/(y.count(d)+p.count(d)) for d in DIRECTIONS)
    z=NormalDist().inv_cdf(.975)
    center, radius=hits+.5*z*z,z*sqrt(hits*(1-hits/n)+.25*z*z)
    lower,upper=[100*x/(n+z*z) for x in (center-radius,center+radius)]
    return dict(attempts=len(subset),n=n,hits=hits,declines=y.count('down'),misses=missed,
                false=fp,severe=opposite,balanced=100*recall,f1=100*f,lo=lower,hi=upper,
                **{a+"_"+b:table[a,b] for a,b in product(DIRECTIONS,repeat=2)})

def paired(pool,method,benchmark):
    both=[r for r in pool if r['actual']]
    disputes=[r for r in pool if r[method]!=r[benchmark]]
    ungraded=sum(not r['actual'] for r in disputes)
    wins=sum(r[method]==r['actual'] for r in disputes)
    losses=sum(r[benchmark]==r['actual'] for r in disputes)
    return dict(n=len(both),won=wins,lost=losses,delta=100*(wins-losses)/len(both),
                changed=len(disputes)-ungraded,unknownDisagreements=ungraded,
                lowerBound=100*(wins-losses-ungraded)/len(pool),
                upperBound=100*(wins-losses+ungraded)/len(pool))

def verify(expect,got,label,uid):
    for k,v in expect.items():
        if k in got:
            value=got[k] if not isinstance(v,int) else int(got[k])
            check(label+"."+k,v,value,uid)

def linked(sub):
    # Build all components before dropping unresolved outcomes.
    g=defaultdict(set)
    for r in sub:
        cs=group(int(r['year']),r['cik'])
        for c in cs:
            g[c].update(cs)
    mapping={}
    for c in g:
        if c in mapping: continue
        todo={c}
        while todo:
            i=todo.pop()
            if i not in mapping:
                mapping[i]=c
                todo.update(g[i]-mapping.keys())
    pairs={(mapping[r["cik"]],r["linked"]) for r in sub}
    assert len(pairs)==len(set(mapping.values()))==len({p for _,p in pairs})

def intervals(h,sub,benchmark,row):
    # Compare the published intervals to resampled group totals, independent code.
    both=[r for r in sub if r['actual']]
    methods=('v7','v6','q3','nine','persistence','neutral','mode')
    rng=np.random.default_rng(1102)
    credits=np.array([[(int(r['v7']==r['actual'])-(int(r[m]==r['actual']) if m!='v7' else 0))
                       for m in methods] for r in both])
    weights={}
    for k in ('cik','sic','year','linked','cross'):
        if k!='cross':
            levels=sorted({r[k] for r in both})
            n=len(levels)
            reps=rng.multinomial(n,[1/n]*n,size=5000)
            codes=[levels.index(r[k]) for r in both]
            weights[k]=reps[:,codes]
        else:
            weights[k]=weights['year']*weights['linked']
        w=weights[k]
        w=w[w.sum(axis=1)>0]
        estimates=(w@credits)/w.sum(axis=1)[:,None]
        for j,m in enumerate(methods):
            uid=h,(m if j else "v7_accuracy")
            lo,hi=np.quantile(100*estimates[:,j],[.025,.975])
            if k!='cross': check("cluster count",n,int(row[uid][k+"_n"]),uid)
            check("lower "+k,float(lo),row[uid][k+"_lo"],uid)
            check("upper "+k,float(hi),row[uid][k+"_hi"],uid)
    # Enumerate all equal-probability calendar resamples with replacement.
    years=sorted({r['year'] for r in both})
    by_year=[]
    for year in years:
        rs=[r for r in both if r["year"]==year]
        hits=lambda k:sum(r[k]==r["actual"] for r in rs)
        by_year.append((len(rs),hits("v7")-hits(benchmark)))
    counts=np.array(by_year)[list(product(range(len(years)),repeat=len(years)))].sum(axis=1)
    bounds=np.quantile(100*counts[:,1]/counts[:,0],[.025,.975])
    return len(counts),bounds

def overlays(h,pool,observations,table,factors):
    for k in [i for i in next(iter(observations.values())) if i!='q3own']:
        uid=h,k
        valid=[]
        for r in pool:
            tests=observations[int(r['year']),r['cik']]
            if tests[k] is None: continue
            soft_down=min(band(float(r["q3G"]),float(r["q3M"])))<0 and r["q3"]=='flat'
            valid.append({**r,'change':'down' if soft_down and tests[k] else r['q3'],
                          'sig':tests[k],'old':tests['q3own']})
        pair=[r for r in valid if r['actual']]
        own=[r for r in valid if r['own']!='' and r['old'] is not None]
        counts=dict(issued=len(valid),n=len(pair),flagged=sum(r['sig'] for r in pair),
                    trueFlags=sum(r['sig'] and r['actual']=='down' for r in pair),
                    declines=sum(r['actual']=='down' for r in pair),
                    ownN=len(own),ownDeclines=sum(r['own']=='1' for r in own))
        for tag,field in [('own','sig'),('ownQ3','old')]:
            counts[tag+'Misses']=sum(r['own']=='1' and not r[field] for r in own)
            counts[tag+'False']=sum(r['own']=='0' and r[field] for r in own)
        verify(counts,table[uid],"standalone",uid)
        counts.update(paired(valid,'change','q3'))
        base=scores(pair,'q3')
        alt=scores(pair,'change')
        for old,new in [('hits','baseline'),('misses','baseMisses'),('false','baseFalse'),('severe','baseSevere')]:
            counts[new]=base[old]
            counts[old]=alt[old]
        verify(counts,factors[uid],"overlay",uid)

def strict(y,c,h):
    lag,p,_=HORIZONS[h]
    for i in group(y,c):
        out=late[y+lag,i,p]
        prev=(origin(y,i,p,int(p=="FY")) if h in ('current','q1') else late[y+lag-1,i,p])
        basis((out,'prev_'),(prev,''))
        if amount(out,'prev_sales')!=amount(prev,'sales'): return False
    return True

def main():
    assert __debug__
    tests={(y,c):signals(y,c) for y,c in prior if y>=2020}
    ledger,implied=inspect()
    finish()
    for (h,y,c),r in ledger.items():
        if r['actual']:
            assert bool(optional(lambda:strict(y,c,h)))==(r['strict']=='1')
        else:
            assert r['strict']==''
    metrics=index('metrics','h','method')
    legs=index('legs','h','method')
    pair=index('paired','h','control')
    ablate=index('leg_contrasts','h','model')
    one=index('standalone','h','id')
    change=index('factors','h','id')
    report=json.loads((BASE/'results.json').read_text())
    for v in report['cases']:
        t=ledger[v["h"],v["year"],v["cik"]]
        for k,x in v.items():
            if k=="fallback": assert x==(t[k]=='1')
            elif isinstance(x,(int,float)): assert float(t[k])==x
            else: assert (t[k] or None)==x
    for h in [*HORIZONS,'q4']:
        sub=[r for (tag,_,_),r in (ledger if h!='q4' else implied).items() if tag==h]
        linked(sub)
        for source in (metrics,legs):
            for uid,r in source.items():
                if uid[0]==h: verify(scores(sub,uid[1]),r,"aggregate",uid)
        if h=='q4': continue
        base='nine' if h=='current' else 'q3'
        for (p,k),r in pair.items():
            if p==h and k!='v7_accuracy': verify(paired(sub,"v7",k),r,"contrast",(p,k))
        for k in ['gOnly','mOnly']:
            verify(paired(sub,k,base),ablate[h,k],"leg",(h,k))
        overlays(h,sub,tests,one,change)
        n,yr=intervals(h,sub,base,pair)
        hit=metrics[h,'v7']
        unknown=len(sub)-int(hit['n'])
        bounds=[100*(int(hit['hits'])+i)/len(sub) for i in (0,unknown)]
        print(h,"v7 vs",base,hit['hits'],metrics[h,base]['hits'],"of",hit['n'],
              "exact year resamples",n,"interval",yr.round(2),"missing limits",np.round(bounds,2))
    finish()
    print(len(metrics),"main scorecards,",len(legs),"single-leg rows,",len(change),
          "warning tests,",len(pair),"paired rows including v7 accuracy")
if __name__=="__main__":
    main()
