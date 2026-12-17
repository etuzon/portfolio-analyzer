"""Recompute classification, paired uncertainty and error tables from the checked ledger."""
from collections import defaultdict,Counter
from math import isclose,fsum
from statistics import median
from itertools import product,combinations
from common import HERE, STUDY, rows, wilson, pct
import numpy as np

UNIVERSE = list(rows(STUDY/'ledger.csv'))
PANELS={s:[r for r in UNIVERSE if r['sample']==s] for s in ('US','BR')}
OWNERS='split breadth pressure exchange joint base red staged release consensus'.split()
OTHER='safe isolated durable repeat demand memory rescue logit tree industry q3 nine annual peer always never central market prior'.split()
US_ONLY='v6 v7 early stream wrate arload absorption overhead gross remaining debtgap creditgap'.split()
METHODS={'US':OWNERS+OTHER+US_ONLY,'BR':OWNERS+OTHER}
COUNTS=Counter()
TOTALS=Counter()


def mids(seq):
    x=[float(v) for v in seq if v not in ('',None)]
    return median(x) if x else None


def verify(record,expected,table):
    for k,v in expected.items():
        supplied=record[k]
        ok=(supplied=='') if v is None else supplied==v if isinstance(v,str) else (supplied and isclose(float(supplied),v,abs_tol=1e-8,rel_tol=1e-11))
        assert ok,(table,{c:record.get(c) for c in ('sample','method','ref','axis','level','target','metric')},k,supplied,v)
    COUNTS[table]+=len(expected)
    TOTALS[table]+=1


def cross():
    rng=np.random.default_rng(2112)
    samples=PANELS['US']
    groups=sorted({r['group'] for r in samples})
    years=sorted({r['year'] for r in samples})
    assert (len(groups),len(years))==(61,5)
    axes=[rng.multinomial(len(grid),np.full(len(grid),1/len(grid)),5000) for grid in (groups,years)]
    keys={(g,y):idx for idx,(g,y) in enumerate(product(groups,years))}
    mat=np.column_stack([axes[0][:,groups.index(g)]*axes[1][:,years.index(y)] for g,y in keys]).astype(float)
    def draw(data,vectors):
        buckets=np.zeros((len(keys),len(vectors)))
        intervals=[keys[r['group'],r['year']] for r in data]
        for j,values in enumerate(vectors):
            buckets[:,j]=np.bincount(intervals,weights=values,minlength=len(keys))
        return (mat@buckets).T
    return draw


BOOT=cross()


def bounds(k,num,den,alpha=.05):
    ok=den>0
    lo,hi=(np.percentile(num[ok]/den[ok],[alpha*50,100-alpha*50]) if np.any(ok) else (None,None))
    return {k+'lo':lo,k+'hi':hi}


def classification(data,m,f,t,boot=False):
    matched=[r for r in data if r[m] and r[f]]
    grade=[r for r in matched if r[t]]
    unknown=[r for r in matched if not r[t] and r[m]!=r[f]]
    n=len(grade)
    x=np.array([int(r[m]) for r in grade],dtype=int)
    y=np.array([int(r[f]) for r in grade],dtype=int)
    z=np.array([int(r[t]) for r in grade],dtype=int)
    severe=np.array([int(r['severe']) for r in grade],dtype=int) if t=='actual' else np.zeros(n)
    true=(x==z).astype(int)
    base=(y==z).astype(int)
    diff=true-base
    d=x-y
    tp,fp,fn,tn=(sum((x==a)&(z==b)) for a,b in ((1,1),(1,0),(0,1),(0,0)))
    ref_tp,ref_fp=sum((y==1)&(z==1)),sum((y==1)&(z==0))
    gains=int(sum((d>0)&(z==1)))
    misses=int(sum((d<0)&(z==1)))
    less=int(sum((d<0)&(z==0)))
    extra=int(sum((d>0)&(z==0)))
    score=int(np.sum(diff))
    assert gains+less-misses-extra==score
    groups=len({r['group'] for r in grade})
    years=len({r['year'] for r in grade})
    expected=dict(attempts=len(data),issued=sum(bool(r[m]) for r in data),paired=len(matched),unresolved=len(matched)-n,n=n,
                  issuers=len({r['id'] for r in grade}),years=years,groups=groups,correct=sum(true),tp=tp,tn=tn,fp=fp,fn=fn,
                  ref_tp=ref_tp,ref_fp=ref_fp,ref_correct=sum(base),recall=pct(tp,tp+fn),precision=pct(tp,tp+fp),
                  fpr=pct(fp,fp+tn),accuracy=pct(tp+tn,n),balanced=(pct(tp,tp+fn)+pct(tn,tn+fp))/2 if (tp+fn)*(tn+fp) else None,
                  wilson=100*wilson(tp+tn,n) if n else None,gained=gains,lost=misses,added=extra,removed=less,
                  delta=pct(score,n),unknown_switches=len(unknown),worst=pct(score-len(unknown),len(matched)),best=pct(score+len(unknown),len(matched)),
                  break_even=(extra-less)/(gains-misses) if (extra-less)*(gains-misses)>0 else None,
                  reviews=tp+fp,all_reviews=sum(r[m]=='1' for r in data),n_events=tp+fn,n_neg=fp+tn)
    if t=='actual':
        timed=[r for r in grade if r[m]==r[t]=='1']
        def lag(r,field):
            if r[field]:
                return int(r[field])-(int(r['wait_days']) if m=='staged' and r['escalate']=='1' else 0)
        expected.update(severe=sum(severe),hit_severe=x@severe,miss_severe=sum(severe)-x@severe,
                        ref_hit_severe=y@severe,severe_recall=pct(x@severe,sum(severe)),
                        severe_gained=sum((d>0)&(severe==1)),severe_lost=sum((d<0)&(severe==1)),
                        unknown_severe_at_risk=sum(r[m]=='0' for r in unknown),
                        lead=mids(lag(r,'lead') for r in timed),first_days=mids(lag(r,'first_days') for r in timed),
                        first_n=sum(bool(r['first_days']) for r in timed),timed_complete=sum(r['full_grid']=='1' for r in timed))
    if boot and groups>1 and years>1:
        denominator,good,change,events,dtp,dfp,sev,hits,dsev=BOOT(grade,[np.ones(n),true,diff,z,d*z,d*(1-z),severe,x*severe,d*severe])
        for name,num,den in [('',good,denominator),('delta_',change,denominator),('recall_delta_',dtp,events),
                             ('fpr_delta_',dfp,denominator-events),('severe_',hits,sev),('severe_delta_',dsev,sev)]:
            if name.startswith('severe') and t!='actual':
                continue
            expected.update(bounds(name,100*num,den))
        if t=='actual' and m in OWNERS[:5] and f=='base':
            expected.update(bounds('adj_',100*change,denominator,.01))
    return expected


def eligible(data,kset):
    return [r for r in data if all(r[k] for k in kset)]


def compare_table(name):
    known=set()
    for rec in rows(STUDY/(name+'.csv')):
        country=rec['sample']
        data=PANELS[country]
        m=rec['method']
        f=rec.get('ref','base')
        t=rec.get('target','actual')
        tag=(country,m,f,t,rec.get('panel'),rec.get('axis'),rec.get('level'))
        assert tag not in known,(name,tag)
        known.add(tag)
        if name=='quality':
            data=[r for r in data if int(r['year'])<=2023]
        elif name=='slices':
            data=[r for r in data if r[rec['axis']]==rec['level']]
        elif name=='omit':
            data=[r for r in data if r[rec['axis']]!=rec['level']]
        elif name=='common':
            cond={'main':'base q3 nine annual peer memory safe logit tree'.split()+(['v6','v7','early'] if country=='US' else []),
                  'long':('v6 v7 early stream wrate q3 peer annual base' if country=='US' else 'base q3 peer annual logit tree industry').split(),
                  'all':METHODS[country]}
            data=eligible(data,cond[rec['panel']])
            if not data:
                verify(rec,dict(n=0,attempts=0),name)
                continue
        values=classification(data,m,f,t,boot=name in ('summary','pairs','quality') and country=='US')
        if name=='omit':
            values={k:v for k,v in values.items() if k in rec}
        verify(rec,values,name)
    if name=='pairs':
        assert {(s,a,b) for s,codes in METHODS.items() for a,b in product(codes,repeat=2)}=={t[:3] for t in known}
    print(name,TOTALS[name],COUNTS[name],flush=True)


def growth():
    for r in rows(STUDY/'growth.csv'):
        base=PANELS[r['sample']]
        measure=r['metric']
        methods='flat annual nine q3 median shared'.split()+(['sector'] if r['panel']=='peer' else [])
        required=['out_'+measure]+[f'c_{measure}_{k}' for k in methods]
        take=eligible(base,required)
        n=len(take)
        col=f'c_{measure}_'+r['method']
        p=np.array([float(t[col]) for t in take])
        x=np.array([float(t['out_'+measure]) for t in take])
        error=p-x
        diff=abs(error)-abs(x)
        expected=dict(n=n,attempts=len(base),issued=sum(bool(t[col]) for t in base),mae=fsum(abs(error))/n,
                      medae=median(abs(error)),bias=fsum(error)/n,vs_flat=fsum(diff)/n,direction=pct(sum(np.sign(p)==np.sign(x)),n))
        if r['sample']=='US':
            count,loss,change=BOOT(take,[np.ones(n),abs(error),diff])
            expected.update(bounds('',loss,count))
            expected.update(bounds('diff_',change,count))
        for kind in ('year','id','group'):
            groups={t[kind] for t in take}
            options=[]
            for level in groups:
                if len(groups)>1:
                    other=[x for t,x in zip(take,diff) if t[kind]!=level]
                    options.append(fsum(other)/len(other))
            expected.update({kind+'_min':min(options,default=None),kind+'_max':max(options,default=None)})
        verify(r,expected,'growth')


def diagnostics():
    for r in rows(STUDY/'transition.csv'):
        n=r['field']
        start,end=r['start'],r['end']
        data=[x for x in PANELS[r['sample']] if x['color']==start and (x[n] or '?')==end]
        known=[x for x in data if x['actual']]
        bad=[x for x in known if x['actual']=='1']
        expected=dict(observed=len(data),n=len(known),decline=len(bad),no_decline=len(known)-len(bad),
                      severe=sum(x['severe']=='1' for x in bad),wait=None,remaining=None)
        if n=='after_q1':
            expected.update(wait=mids(t['wait_days'] for t in known),
                            remaining=mids(int(t['lead'])-int(t['wait_days']) for t in bad if t['wait_days']))
        verify(r,expected,'transition')
    for r in rows(STUDY/'attrition.csv'):
        k=r['method']
        def take(t):
            known=bool(t['actual'])
            issued=bool(t[k])
            return dict(unknown=not known,unclassified=not issued,no_base=not t['base'],all=True,issued=issued,
                        graded=known and issued,no_grade=issued and not known)[r['field']]
        sub=[t for t in PANELS[r['sample']] if take(t)]
        verify(r,dict(total=len(sub),issuers=len({x['id'] for x in sub}),warnings=sum(x[k]=='1' for x in sub),
                      known=sum(bool(x['actual']) for x in sub),declines=sum(x['actual']=='1' for x in sub),
                      severe=sum(x['severe']=='1' for x in sub)),'attrition')
    repeated={(r['sample'],r['left'],r['right']):r for r in rows(STUDY/'duplicates.csv')}
    for s,methods in METHODS.items():
        allrows=PANELS[s]
        for a,b in combinations(sorted(methods),2):
            both=eligible(allrows,[a,b])
            if both and all(r[a]==r[b] for r in both):
                verify(repeated.pop((s,a,b)),dict(paired=len(both),different_support=sum(bool(r[a])!=bool(r[b]) for r in allrows)),'duplicates')
    assert not repeated


if __name__=='__main__':
    for name in ('summary','pairs','quality','common','secondary','slices','omit'):
        compare_table(name)
    growth()
    diagnostics()
    print('Rows',dict(TOTALS),'Total',sum(TOTALS.values()),'Values',sum(COUNTS.values()))
