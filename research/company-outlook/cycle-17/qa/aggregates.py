"""Independent metric, sample and uncertainty checks. Inputs are the audited ledger and summary tables."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
from math import isclose
import numpy as np
from audit import D, read

records=read('ledger')
methods=list(records[0])[13:66]
core=methods[:10]
assert core==['q3own','nineown','annual','v6','v7','q3peer','never','always','early','frequency']
assert len(methods)==53 and methods[-1]=='peerop'
sets=defaultdict(list)
horizons={'q1':850,'current':850,'future':781,'long':619}
graph=defaultdict(set)
for r in records:
    h=r['horizon']
    sets[h].append(r)
    for by in ['year','sector','macro','strict','fresh','disjoint','fallback','manufacturing']:
        val=str(int(2000<=int(r['sector'])<4000)) if by=='manufacturing' else r[by] or 'missing'
        sets[h,by,val].append(r)
    group={r['cik'],*r['members'].split()}
    for issuer in group:
        graph[issuer].update(group)
components={}
for c in graph:
    if c in components:
        continue
    stack=[c]
    while stack:
        issuer=stack.pop()
        if issuer not in components:
            components[issuer]=c
            stack.extend(graph[issuer])
label={}
for r in records:
    component=components[r['cik']]
    label.setdefault(component,r['cluster'])
    assert r['cluster']==label[component]
assert len(set(label.values()))==len(label)
assert all(len(sets[h])==n for h,n in horizons.items())


def divide(n,d):
    return 100*n/d if d else None


@lru_cache(maxsize=24)
def weights(counts):
    rng=np.random.default_rng(1712)
    a,b=counts
    return (rng.multinomial(a,[1/a]*a,size=5000),rng.multinomial(b,[1/b]*b,size=5000))


def intervals(good,k,b,y):
    # Aggregate into group-by-year cells first. Reproduce weighted ratios after crossing.
    fields='lo hi dlo dhi miss_lo miss_hi fp_lo fp_hi'.split()
    out=dict.fromkeys(fields)
    groups=sorted({v['cluster'] for v in good})
    yrs=sorted({v['year'] for v in good})
    out.update(groups=len(groups),years=len(yrs))
    if min(len(groups),len(yrs))<2:
        return out
    sizes=(len(groups),len(yrs))
    g,f=weights(sizes)
    cube=np.zeros((6,*sizes))
    for r in good:
        a,l,m=int(r[y]),int(r[k]),int(r[b])
        cube[:,groups.index(r['cluster']),yrs.index(r['year'])]+=[1,l==a,m!=a,a,a*(m-l),(1-a)*(l-m)]
    draws=np.einsum('igy,ng,ny->in',cube,g,f,optimize=True)
    n,hit,bad,pos,miss,fp=draws
    for j,(num,den,class_) in enumerate([(hit,n,None),(hit+bad-n,n,None),(miss,pos,'1'),(fp,n-pos,'0')]):
        if class_ and min(len({r[z] for r in good if r[y]==class_}) for z in ('cluster','year'))<2:
            continue
        selected=den>0
        lo,hi=np.quantile(100*num[selected]/den[selected],[.025,.975])
        out[fields[2*j]],out[fields[2*j+1]]=lo,hi
    return out


def compare(rows,method,ref,y,full):
    issued=[r for r in rows if r[method]!='']
    paired=[r for r in issued if r[ref]!='']
    good=[r for r in paired if r[y]!='']
    n=len(good)
    def table(k):
        matrix=Counter((t[y],t[k]) for t in good)
        return [matrix[pair] for pair in [('1','1'),('0','1'),('1','0'),('0','0')]]
    tp,fp,fn,tn=table(method)
    u,v,w,x=table(ref)
    wins=sum(r[method]!=r[ref] and r[method]==r[y] for r in good)
    lost=sum(r[method]!=r[ref] and r[method]!=r[y] for r in good)
    uncertain=sum(r[y]=='' and r[method]!=r[ref] for r in paired)
    assert tp+tn-u-x==wins-lost
    miss=w-fn
    extra=fp-v
    def severe(k):
        return sum(t['severe']=='1' and t[k]=='0' for t in good) if y=='actual' else None
    both=(tp+fn)*(tn+fp)>0
    out=dict(attempts=len(rows),issued=len(issued),paired=len(paired),n=n,tp=tp,tn=tn,fp=fp,fn=fn,
             severe=severe(method),accuracy=divide(tp+tn,n),
             balanced=50*(tp/(tp+fn)+tn/(tn+fp)) if both else None,
             precision=divide(tp,tp+fp),recall=divide(tp,fn+tp),
             f1=100*(tp/(2*tp+fp+fn)+tn/(2*tn+fp+fn)) if both else None,
             base_hits=u+x,base_fn=w,base_fp=v,base_severe=severe(ref),delta=divide(wins-lost,n),won=wins,
             lost=lost,unknown_disagree=uncertain,bound_lo=divide(wins-lost-uncertain,len(paired)),
             bound_hi=divide(wins-lost+uncertain,len(paired)),saved=miss,added=extra,
             extra_per_saved=extra/miss if miss>0 else None,miss_change=divide(fn-w,tp+fn),
             fp_change=divide(extra,tn+fp))
    if full:
        out.update(intervals(good,method,ref,y))
    return out


def whole_year_check():
    for h in horizons:
        pair=[r for r in sets[h] if all(r[k] for k in ['actual','early','q3own'])]
        by=defaultdict(list)
        for r in pair:
            by[r['year']].append(int(r['early']==r['actual'])-int(r['q3own']==r['actual']))
        diff=[100*sum(sum(by[y]) for y in years)/sum(len(by[y]) for y in years)
              for years in product(by,repeat=len(by))]
        low,high=np.quantile(diff,[.025,.975])
        print(h,len(pair),len(diff),'ordered year draws',round(low,3),round(high,3))


def verify():
    summaries={'metrics':4*53,'common':4*10,'subsets':sum(isinstance(k,tuple) for k in sets)*53,
               'quality':2*(53+2),'secondary':7*53,'residual':4,'growth':6*4*4}
    for file,n in summaries.items():
        items=read(file)
        assert len(items)==n
        unique=set()
        for row in items:
            h,k=row['horizon'],row['method']
            key=(h,k,row.get('axis'),row.get('group'),row.get('target'))
            assert key not in unique
            unique.add(key)
            batch=sets[h]
            base,y='q3own','actual'
            extra={}
            if file=='common':
                batch=[r for r in batch if all(r[i] for i in core)]
            if file=='subsets':
                batch=sets[h,row['axis'],row['group']]
            if file=='quality':
                base,y=row['target']+'_last',row['target']+'_failure'
            if file=='secondary':
                y=row['target']
            if file=='residual':
                y='q4'
            if file=='growth':
                name=row['target']
                base,y=name+'_q3',name+'_out'
                fields=[name+'_'+field for field in ('annual','q3','trend','out')]+['never']
                extra['total']=len(batch)
                raw=[r for r in batch if all(r[j] for j in fields)]
                errors=[D(r[k])-D(r[y]) for r in raw]
                batch=[dict(cluster=r['cluster'],year=r['year'],**{j:str(int(D(r[j])<0)) for j in fields}) for r in raw]
                is_rate=name in ('sales','opmargin','netmargin')
                extra['mae']=sum(map(abs,errors))/len(errors) if is_rate else None
                extra['bias']=sum(errors)/len(errors) if is_rate else None
            expected=compare(batch,k,base,y,file!='subsets')|extra
            for field,val in expected.items():
                assert (val is None and row[field]=='') or (val is not None and row[field]!='' and
                    isclose(float(row[field]),float(val),rel_tol=1e-12,abs_tol=1e-9)), (file,key,field,val,row[field])
        print(file,len(items),'rows pass')
    whole_year_check()


if __name__=='__main__':
    verify()
