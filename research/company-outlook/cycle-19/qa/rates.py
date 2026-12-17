"""Regroup frozen US predictions independently. Neither score nor study code is imported."""
from us import *
from math import sqrt
from statistics import NormalDist,mean
import numpy as np

book=mapped('ledger',hk)
by=defaultdict(list)
for r in book.values():
    by[r['horizon']].append(r)
    r['manufacturing']=yes(2000<=int(r['sector'])<=3999)
    r['both']=max(r['q3own'],r['v6']) if r['q3own'] and r['v6'] else ''
    r['none']='all'
fy=by['future']
flags=mapped('notes',key)
controls='q3own nineown annual v6 v7 early stream frequency sectorcall always never'.split()
quiet=[x for x in fy if x['both']=='0']
status=Counter()
def ratio(x,y,m=1):return m*x/y if y else None
def test(field,v,r):
    assert close(v,r[field]),(field,v,r[field],r.get('horizon'),r.get('method'),r.get('reference'))
    status['values']+=1
def check(data,r,policy=None):
    a,b,o=[r[k] for k in ('method','reference','target')]
    choices=[(x,policy(x) if policy else x[a]) for x in data]
    paired=[(x,v) for x,v in choices if v and x[b]]
    judged=[(x,v) for x,v in paired if x[o]]
    n=len(judged)
    predicted=[v=='1' for x,v in judged]
    control=[x[b]=='1' for x,v in judged]
    actual=[x[o]=='1' for x,v in judged]
    severe=[x['severe']=='1' for x,v in judged]
    p=sum(actual)
    tp=sum(a and y for a,y in zip(predicted,actual))
    fp=sum(predicted)-tp
    tn=n-p-fp
    corr=tp+tn
    ref_tp=sum(a and y for a,y in zip(control,actual))
    ref_fp=sum(control)-ref_tp
    ref_corr=ref_tp+(n-p-ref_fp)
    gains=[i for i,v in enumerate(predicted) if v and not control[i]]
    losses=[i for i,v in enumerate(predicted) if not v and control[i]]
    g=sum(actual[i] for i in gains)
    l=sum(actual[i] for i in losses)
    added=len(gains)-g
    removed=len(losses)-l
    assert tp-ref_tp==g-l and fp-ref_fp==added-removed
    d=corr-ref_corr
    unconstrained=sum(not x[o] and v!=x[b] for x,v in paired)
    x=NormalDist().inv_cdf(.975)**2
    lower=100*(corr+x/2-sqrt(x*corr*(n-corr)/n+x*x/4))/(n+x) if n else None
    bal=50*(tp/p+tn/(n-p)) if 0<p<n else None
    result=dict(attempts=len(data),issued=sum(bool(v) for _,v in choices),paired=len(paired),
                n=n,unresolved=len(paired)-n,tp=tp,fp=fp,fn=p-tp,tn=tn,correct=corr,
                accuracy=ratio(corr,n,100),balanced=bal,precision=ratio(tp,sum(predicted),100),
                recall=ratio(tp,p,100),wilson_low=lower,gained=g,lost=l,added=added,removed=removed,
                net_correct=d,delta=ratio(d,n,100),ref_correct=ref_corr,ref_tp=ref_tp,ref_fp=ref_fp,
                unknown_switches=unconstrained,worst=ratio(d-unconstrained,len(paired),100),
                best=ratio(d+unconstrained,len(paired),100),alarm_cost_ratio=(fp-ref_fp)/(tp-ref_tp) if (fp-ref_fp)*(tp-ref_tp)>0 else None,
                added_reviews_per_gain=ratio(len(gains),g))
    for col,f in [('issuers','cik'),('groups','cluster'),('years','year')]:
        result[col]=len({x[f] for x,v in judged})
    if o=='actual':
        days=[int(x['lead']) for x,v in judged if v==x[o]=='1']
        result.update(severe=sum(severe),severe_misses=sum(s and not v for s,v in zip(severe,predicted)),
                      severe_gained=sum(severe[i] for i in gains),severe_lost=sum(severe[i] for i in losses),median_days=median(days) if days else None)
    for f,v in result.items():test(f,v,r)
    status['rows']+=1
    return [(x,int(v)) for x,v in judged]
def intervals(judged,r):
    # independently accumulate a grid keyed by sorted group and year
    groups,years=[sorted({x[k] for x,_ in judged}) for k in ['cluster','year']]
    if min(len(groups),len(years))<2:
        assert not r['lo']
        return
    n,m=len(groups),len(years)
    grid=np.zeros([n,m,6])
    for x,p in judged:
        o,b=int(x[r['target']]),int(x[r['reference']])
        grid[groups.index(x['cluster']),years.index(x['year'])]+=(1,p==o,(p==o)-(b==o),o,(p-b)*o,(p-b)*(1-o))
    rng=np.random.default_rng(1912)
    g,t=[rng.multinomial(k,[1/k]*k,size=5000) for k in [n,m]]
    counts,correct,change,pos,rec,alarm=np.einsum('ag,ay,gyf->fa',g,t,grid,optimize=True)
    for prefix,num,dem,alpha,c in [('',correct,counts,.025,None),('delta_',change,counts,.025,None),('family_',change,counts,.025/3,None),('recall_delta_',rec,pos,.025,'1'),('fpr_delta_',alarm,counts-pos,.025,'0')]:
        if c and min(len({x[k] for x,_ in judged if x[r['target']]==c}) for k in ('cluster','year'))<2:
            assert not r[prefix+'lo']
        else:
            v=100*num[dem>0]/dem[dem>0]
            test(prefix+'lo',np.quantile(v,alpha),r)
            test(prefix+'hi',np.quantile(v,1-alpha),r)
    status['intervals']+=1

def main():
    head=('wrate','crate','wrtyrate')
    for r in rows('pairs'):
        judged=check(by[r['horizon']],r)
        if r['horizon']=='future' and r['method'] in head and r['reference'] in ('q3own','v6'):intervals(judged,r)
    for r in rows('common'):
        cols=[f for f in controls if f!='stream' or r['support']=='all']
        if r['panel']!='controls':cols.append(r['panel'])
        check([x for x in by[r['horizon']] if all(x[c] for c in cols)],r)
    for file,panel in [('secondary',fy),('residual',by['current'])]:
        for r in rows(file):check(panel,r)
    for r in rows('quality'):
        check([x for x in by['long'] if x[r['panel']] and x[r['reference']] and x[r['reference'].replace('last','both')]],r)
    for r in rows('slices'):check([x for x in fy if x[r['axis']]==r['value']],r)
    for r in rows('omit'):
        a=[x for x in fy if x[r['exclude']]!=r['value']]
        if r['reference']=='both':
            check([x for x in a if x['both'] and x[r['method']]],r,lambda x:max(x['both'],x[r['method']]))
        else:check(a,r)
    for r in rows('overlay'):
        if r['operation']=='silent_only':
            q=check(quiet,r)
            if r['factor'] in head:intervals(q,r)
            continue
        op=max if r['operation']=='add' else min
        k,b=r['factor'],r['reference']
        fallback=r['fallback']=='1'
        fn=lambda x:op(x[k],x[b]) if x[k] and x[b] else x[b] if fallback else ''
        q=check(fy,r,fn)
        if k in head and b=='both' and not fallback:intervals(q,r)
        test('retained',sum(bool(x[b]) and not x[k] and fallback for x in fy),r)
    for r in rows('robustness'):
        check([x for x in quiet if (x[r['axis']]==r['value'])==(r['sample']=='only')],r)
    for r in rows('scope'):
        scopes={'gross':['gross'],'separate':['gross','separate'],'net':['net'],'uncertain':['mixed','ambiguous','rounded']}
        check([x for x in fy if key(x) in flags and (r['scope']=='all' or flags[key(x)]['scope'] in scopes[r['scope']])],r)
    for r in rows('coverage'):
        support=by[r['horizon']]
        selected=[x for x in support if (x[r['method']] or 'abstain')==r['state']]
        for k,v in zip(['attempts','count','known','events','turns'],[len(support),len(selected),sum(bool(x['actual']) for x in selected),
                sum(x['actual']=='1' for x in selected),sum(x['severe']=='1' for x in selected)]):test(k,v,r)
    for r in rows('duplicates'):
        a,b=r['first'],r['second']
        overlap=[x for x in fy if x[a] and x[b]]
        test('paired',len(overlap),r)
        test('different',sum(x[a]!=x[b] for x in overlap),r)
        test('same_support',int(all(bool(x[a])==bool(x[b]) for x in fy)),r)
        test('both_positive',sum(x[a]==x[b]=='1' for x in overlap),r)
    for r in rows('selective'):
        k=r['factor'];v=dict(wrate='baddebt',crate='assetcur',wrtyrate='warranty')[k]
        def keep(x):
            return x[k]==x[v] if r['rule']=='agree' else (x[k]=='1' and (x[v]=='1' or r['rule']=='rise_rate'))
        sel=[x for x in fy if x[k] and x[v] and keep(x)]
        known=[x for x in sel if x['actual']]
        test('issued',len(sel),r)
        test('known',len(known),r)
        test('lost',len(fy)-len(sel),r)
        test('correct',sum(x[k]==x['actual'] for x in known),r)
        test('detections',sum(x[k]==x['actual']=='1' for x in known),r)
        test('events_outside',sum(x['actual']=='1' for x in fy)-sum(x['actual']=='1' for x in known),r)
        test('severe_outside',sum(x['severe']=='1' for x in fy)-sum(x['severe']=='1' for x in known),r)
    print('PASS',dict(status))
if __name__=='__main__':main()
