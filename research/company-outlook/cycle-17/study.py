"""Evaluate historical decisions without feedback into the prediction step."""
from collections import defaultdict
import numpy as np
from predict import *

OTHER=['lower_op','lower_net','lower_cfo','lower_fcf','op_loss','shortfall','distress']
def strict(r,prior):
    same((r,'prev_'),(prior,''))
    return pair(r,'prev_','op')==pair(prior,'','op')

def connect(rows):
    parent={}
    def root(k):
        parent.setdefault(k,k)
        while parent[k]!=k:k=parent[k]
        return k
    for r in rows:
        for c in sorted([r['cik'],*r['members'].split()]):parent[root(c)]=root(r['cik'])
    for r in rows:r['cluster']=root(r['cik'])

def q4(now,a,q,old):
    same((now,''),(now,'prev_'),(a,''),(q,'ytd_'),(q,'prev_ytd_'),(old,'ytd_'))
    need(strict(now,a),'recast')
    need(pair(q,'prev_ytd_','op')==pair(old,'ytd_','op'),'9m')
    return diff('opmargin',minus(pair(now,'','op'),pair(q,'ytd_','op')),minus(pair(a,'','op'),pair(old,'ytd_','op')))

def level(b,k,p=''):
    if k=='op':return num(b,p+'op')
    return num(b,p+'cfo')-stock(b,'ppe',p)

def grade():
    verify('predictions.sha256')
    b,l=detail('inputs'),detail('later')
    ev=event_map('later')
    records=read(OUT/'predictions.csv')
    connect(records)
    previous={(t['h'],t['year'],t['cik']):t for t in read(OLD/'ledger.csv')}
    for row in records:
        c,y,h=row['cik'],int(row['year']),row['horizon']
        p,d,_=H[h]
        now=l[c,p,y+d]
        prior=(l if d and p=='FY' else b)[c,p,y+d-1]
        row.update(outcome=now['url'],prior_url=prior['url'],strict=optional(lambda:strict(now,prior)))
        for k in ALL+['op_last','op_both','fcf_last','fcf_both']:
            if row[k]!='':row[k]=int(row[k])
        try:
            delta=basic(now,'','opmargin')
            row.update(actual=drop(delta),delta=delta,severe=int(drop(delta) and num(now,'prev_op')>0>num(now,'op')),
                prior_margin=100*num(now,'prev_op')/sales(now,'prev_'),margin=100*num(now,'op')/sales(now),reason='')
        except Missing as ex:
            row.update(actual='',delta='',severe='',prior_margin='',margin='',reason=str(ex))
        t=previous[h,str(y),c]
        assert str(row['actual'])==t['own'] and row['v7']==(t['v7']=='down')
        for k in GROW:row[k+'_out']=optional(lambda:basic(now,'',k))
        for k in OTHER+['q4','op_failure','fcf_failure']:row[k]=''
        if h=='current':
            row['q4']=optional(lambda:drop(q4(now,prior,b[c,'Q3',y],b[c,'Q3',y-1])))
        if h=='future':
            for k in ['op','net','cfo']:
                row['lower_'+k]=optional(lambda:num(now,k)<num(now,'prev_'+k))
            row['lower_fcf']=optional(lambda:level(now,'fcf')<level(now,'fcf','prev_'))
            row['op_loss']=optional(lambda:num(now,'op')<0)
            row['shortfall']=optional(lambda:stock(now,'liquid')<stock(now,'due'))
            row['distress']=optional(lambda:has(ev[c,y],'1.03','2.04'))
        if h=='long':
            for k in ['op','fcf']:
                row[k+'_failure']=optional(lambda:min(level(prior,k),level(now,k))<=0)
    save('ledger.csv',records)
    return records

def rate(a,b):return 100*a/b if b else ''
def stats(tests,m,out='actual'):
    tp=fp=fn=tn=severe=0
    for r in tests:
        if r[out]==1:
            if r[m]:tp+=1
            else:fn+=1;severe+=int(out=='actual' and r['severe']==1)
        elif r[m]:fp+=1
        else:tn+=1
    n=tp+fp+fn+tn
    return dict(n=n,tp=tp,fp=fp,fn=fn,tn=tn,severe=severe if out=='actual' else '',accuracy=rate(tp+tn,n),
        balanced=(rate(tp,tp+fn)+rate(tn,tn+fp))/2 if (tp+fn)*(tn+fp) else '',
        precision=rate(tp,tp+fp),recall=rate(tp,tp+fn),
        f1=(rate(2*tp,2*tp+fp+fn)+rate(2*tn,2*tn+fp+fn))/2 if (tp+fn)*(tn+fp) else '')

def interval(r,rows,m,base,out):
    # Cross the connected components and years on this exact paired sample.
    rng=np.random.default_rng(1712)
    for axis,key in [('groups','cluster'),('years','year')]:
        names,ix=np.unique([v[key] for v in rows],return_inverse=True)
        n=r[axis]=len(names)
        if n<2:continue
        draw=rng.multinomial(n,np.full(n,1/n),5000).astype(np.int16)[:,ix]
        if axis=='groups':w=draw
        elif r['groups']>=2:w*=draw
    names='lo hi dlo dhi miss_lo miss_hi fp_lo fp_hi'.split()
    r.update(dict.fromkeys(names,''))
    if min(r['groups'],r['years'])<2:return
    actual=np.array([v[out] for v in rows])
    pred=np.array([v[m] for v in rows])
    ref=np.array([v[base] for v in rows])
    hits=(pred==actual).astype(int)
    delta=hits-(ref==actual)
    a=np.stack([np.ones(len(rows)),hits,delta,actual,actual*(-delta),(1-actual)*(-delta)],axis=1)
    den,h,d,yes,miss,fp=(w.astype(float)@a).T
    for i,(x,z,cl) in enumerate([(h,den,None),(d,den,None),(miss,yes,1),(fp,den-yes,0)]):
        if cl is not None and any(len({v[k] for v in rows if v[out]==cl})<2 for k in ['cluster','year']):continue
        ok=z>0
        if ok.any():r[names[i*2]],r[names[i*2+1]]=np.percentile(100*x[ok]/z[ok],[2.5,97.5])

def compare(rows,m,base='q3own',out='actual',ci=False):
    issued=[r for r in rows if r[m]!='']
    attempts=[r for r in issued if r[base]!='']
    pair=[r for r in attempts if r[out]!='']
    r=dict(horizon=rows[0]['horizon'],method=m,attempts=len(rows),issued=len(issued),paired=len(attempts),**stats(pair,m,out))
    b=stats(pair,base,out)
    won=sum(t[m]==t[out]!=t[base] for t in pair)
    lost=sum(t[base]==t[out]!=t[m] for t in pair)
    u=sum(t[m]!=t[base] and t[out]=='' for t in attempts)
    saved,added=b['fn']-r['fn'],r['fp']-b['fp']
    r.update(base_hits=b['tp']+b['tn'],base_fn=b['fn'],base_fp=b['fp'],base_severe=b['severe'],
             delta=rate(won-lost,len(pair)),won=won,lost=lost,unknown_disagree=u,
             bound_lo=rate(won-lost-u,len(attempts)),bound_hi=rate(won-lost+u,len(attempts)),
             saved=saved,added=added,extra_per_saved=added/saved if saved>0 else '',
             miss_change=rate(-saved,r['tp']+r['fn']),fp_change=rate(added,r['fp']+r['tn']))
    if ci:interval(r,pair,m,base,out)
    return r

def slices(rows):
    cuts=defaultdict(list)
    for r in rows:
        for key in ['year','sector','macro','strict','fresh','disjoint','fallback']:
            cuts[key,r[key] if r[key]!='' else 'missing'].append(r)
        cuts['manufacturing',int(2000<=int(r['sector'])<=3999)].append(r)
    for (axis,group),sub in cuts.items():
        for m in ALL:yield dict(axis=axis,group=group,**compare(sub,m))

def growth(rows):
    def dirn(x):return int(D(x)<0)
    for k in GROW:
        methods=[k+'_trend',k+'_q3',k+'_annual','never']
        col=k+'_out'
        mapped=[]
        for r in rows:
            if any(r[m]=='' for m in methods+[col]):continue
            mapped.append({m:dirn(r[m]) for m in methods+[col]}|dict(cluster=r['cluster'],year=r['year'],horizon=r['horizon'],
                        values={m:D(r[m]) for m in methods+[col]}))
        if not mapped:continue
        for m in methods:
            dif=[t['values'][m]-t['values'][col] for t in mapped]
            continuous=k in ('sales','opmargin','netmargin')
            yield dict(target=k,total=len(rows),mae=sum(map(abs,dif))/len(dif) if continuous else '',
                       bias=sum(dif)/len(dif) if continuous else '',**compare(mapped,m,k+'_q3',col,True))

def run():
    rows=grade()
    sections={h:[r for r in rows if r['horizon']==h] for h in H}
    save('metrics.csv',(compare(s,m,ci=True) for s in sections.values() for m in ALL))
    common=[[r for r in s if all(r[k]!='' for k in CORE)] for s in sections.values()]
    save('common.csv',(compare(s,m,ci=True) for s in common for m in CORE))
    save('subsets.csv',(r for s in sections.values() for r in slices(s)))
    save('secondary.csv',(dict(target=k,**compare(sections['future'],m,out=k,ci=True)) for k in OTHER for m in ALL))
    save('residual.csv',(compare(sections['current'],m,out='q4',ci=True) for m in ['never','q3own','nineown','annual']))
    save('growth.csv',(r for s in sections.values() for r in growth(s)))
    quality=[]
    for k in ['op','fcf']:
        for m in ALL+[k+'_last',k+'_both']:
            quality.append(dict(target=k,**compare(sections['long'],m,k+'_last',k+'_failure',True)))
    save('quality.csv',quality)
    print('Graded',len(rows),'historical rows')
if __name__=='__main__':run()
