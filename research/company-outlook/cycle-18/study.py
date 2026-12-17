"""Matched, untuned comparisons. Python 3 + numpy, no application imports."""
from calls import *
from collections import Counter
from statistics import mean,median
from datetime import date
import numpy as np
def identkey(r):return r['horizon'],r['cik'],r['year']
def op(a,k):
    return number(a,k,True)
def label(a,b):
    if not (a['tags'] and set(a['tags'].split())&set(a['prev_tags'].split())):raise Unknown('scope')
    return 100*(op(a,b)/sales(a)-op(a,'prev_'+b)/sales(a,'prev_'))
def pct(n,d):return n*100/d if d else ''
def prepare():
    check('freeze.sha256')
    from reconcile import Printed
    printed=Printed()
    past={identkey(r):r for r in read('../cycle-17/ledger.csv')}
    corrections={identkey(r):r for r in read('../cycle-17/printed_check.csv')}
    revenue={key(r):r for r in read('../cycle-17/printed.csv')}
    book={key(r):r for r in read('later.csv')}
    events=defaultdict(list)
    for e in read('../cycle-17/later_events.csv'):events[e['cik'],e['year']].append(e)
    out=[]
    for a in read('calls.csv'):
        idx=identkey(a);h,c,y=idx;y=int(y)
        t=past[idx]
        assert all(a[k]==t[k] for k in controls)
        a.update({k:t[k] for k in 'cluster strict url prev_url base_url outcome prior_url actual delta severe reason lower_op lower_net shortfall q4 op_failure fcf_failure'.split() if k!='reason'})
        a.update(missing=t['reason'],printed=int(idx in corrections))
        b=book.get((c,'Q1' if h=='q1' else 'FY',y+dict(q1=1,current=0,future=1,long=2)[h]),{}).copy()
        if b:
            assert b['url']==t['outcome']
            if t['actual']!='':assert abs(label(b,'op')-D(t['delta']))<D('1E-10')
        if idx in corrections:
            z=corrections[idx]
            for k in ('q3own','annual','nineown','actual','early'):
                if a[k]!='':
                    assert z[k+'_printed']!=''
                    a[k]=z[k+'_printed']
            if a['actual']!='':a['delta']=z['actual_printed_pp']
            if b and key(b) in revenue:
                for k in ['sales','prev_sales']:
                    if b[k] not in ('','conflict'):b[k]=str(D(revenue[key(b)][k+'_thousands'])*1000)
        a['published']=b.get('filed','')
        a['lead']=a['notice']=''
        if a['actual']!='':
            x=label(b,'op')
            assert int(x<-D('0.5000000001'))==int(a['actual']) and abs(x-D(a['delta']))<D('1E-9')
            a['severe']=int(a['actual']=='1' and op(b,'prev_op')>0>op(b,'op'))
            a['lead']=(date.fromisoformat(a['published'])-date(y,12,12)).days
            a['notice']=(date.fromisoformat(a['published'])-date.fromisoformat(a['available'])).days
            assert a['lead']>0
        for k in 'turn cashflip stress2 stress5 stress10 insolvent trigger'.split():a[k]=''
        if h=='future':
            for k,f in [('op','turn'),('cfo','cashflip')]:
                if optional(lambda:op(b,'prev_'+k)>0)==1:a[f]=optional(lambda:op(b,k)<0)
            for p in [2,5,10]:
                if b.get('tags') and set(b['tags'].split())&set(b['prev_tags'].split()):
                    a['stress'+str(p)]=optional(lambda:100*(op(b,'cfo')-op(b,'prev_cfo'))<=-p*sales(b,'prev_'))
            ev=events[c,str(y)]
            if ev and all(r['complete']=='1' for r in ev):
                for k,f in [('1.03','insolvent'),('2.04','trigger')]:a[f]=int(any(k in z['items'].split() for z in ev))
        for k in 'sales opmargin op netmargin net eps'.split():
            for end in ['out','q3','annual','trend']:a[k+'_'+end]=t[k+'_'+end]
        if idx in corrections:printed.apply(a)
        out.append(a)
    save('growth_audit.csv',printed.log)
    save('ledger.csv',out)
    return read('ledger.csv')
def sample(rows,ks):
    return [r for r in rows if all(r[k]!='' for k in ks)]
def intervals(rows,k,b,o):
    vals=dict.fromkeys('lo hi dlo dhi misslo misshi fplo fphi'.split(),'')
    rng=np.random.default_rng(1812)
    weights=1
    for d in ['cluster','year']:
        z,ix=np.unique([r[d] for r in rows],return_inverse=True)
        n=len(z)
        if n<2:return vals
        weights=weights*rng.multinomial(n,np.full(n,1/n),5000).astype(np.int16)[:,ix]
    q,x,y=map(lambda k:np.array([int(r[k]) for r in rows]),(o,k,b))
    hit=(x==q).astype(int);diff=hit-(y==q)
    n,h,d,t,m,f=(weights.astype(float)@np.array([np.ones(len(rows)),hit,diff,q,-diff*q,-diff*(1-q)]).T).T
    for name,num,den,cl in [('',h,n,None),('d',d,n,None),('miss',m,t,'1'),('fp',f,n-t,'0')]:
        if cl and any(len({r[w] for r in rows if r[o]==cl})<2 for w in ['cluster','year']):continue
        vals[name+'lo'],vals[name+'hi']=np.percentile(num[den>0]*100/den[den>0],[2.5,97.5])
    return vals
def measure(rows,k,b,o='actual',ci=True):
    pair=sample(rows,[k,b]);grades=sample(pair,[o])
    tp,fp,fn,tn=[sum(r[k]==i and r[o]==j for r in grades) for i,j in ['11','10','01','00']]
    n=len(grades)
    assert n==tp+fp+tn+fn
    saved,lost,add,remove=[sum(r[k]==x and r[b]!=x and r[o]==y for r in grades) for x,y in ['11','01','10','00']]
    severe=sum(r['severe']=='1' and r[k]=='0' for r in grades) if o=='actual' else ''
    unresolved=sum(r[k]!=r[b] and r[o]=='' for r in pair)
    net=saved-lost+remove-add
    leads=[int(r['lead']) for r in grades if r[k]==r[o]=='1'] if o=='actual' else []
    return dict(method=k,reference=b,target=o,attempts=len(rows),issued=len(sample(rows,[k])),paired=len(pair),n=n,
        issuers=len({r['cik'] for r in grades}),groups=len({r['cluster'] for r in grades}),years=len({r['year'] for r in grades}),
        tp=tp,fp=fp,fn=fn,tn=tn,severe=severe,correct=tp+tn,accuracy=pct(tp+tn,n),balanced=(pct(tp,tp+fn)+pct(tn,tn+fp))/2 if (tp+fn)*(tn+fp) else '',
        precision=pct(tp,tp+fp),recall=pct(tp,tp+fn),gained=saved,lost=lost,added=add,removed=remove,delta=pct(net,n),
        unknown_switches=unresolved,worst=pct(net-unresolved,len(pair)),best=pct(net+unresolved,len(pair)),
        median_days=median(leads) if leads else '',**(intervals(grades,k,b,o) if ci else {}))
def scores(rows):
    without_pipelines=[]
    tables=[];pairs=[];sub=[];alt=[];quality=[];growth=[];risk=[];support=[]
    excluded={r['cluster'] for r in rows if r['printed']=='1'}
    for h in ['future','q1','current','long']:
        a=[r for r in rows if r['horizon']==h]
        for k in methods+['base']:
            group=([k] if k!='base' else [])+controls
            com=sample(a,group)
            for t in group:tables.append(dict(horizon=h,panel=k,**measure(com,t,'q3own')))
            if k=='base':continue
            for b in controls:
                pairs.append(dict(horizon=h,**measure(a,k,b,ci=b in ['q3own','annual','early'])))
            if h=='future' or k=='stream':
                by=defaultdict(list)
                for r in a:
                    for name in ['industry'+r['sector'],'year'+r['year'],'macro'+r['macro'],'fresh'+r['fresh'],'disjoint'+r['disjoint'],
                         'stable'+r['strict'],'manufacturing'+str(int(2000<=int(r['sector'])<4000)),'exposed'+str(int(r['cluster'] in excluded))]:
                        by[name].append(r)
                for u,g in sorted(by.items()):
                    for b in ['q3own','annual']:sub.append(dict(horizon=h,slice=u,**measure(g,k,b,ci=False)))
            if h=='future':
                for o in 'turn cashflip stress2 stress5 stress10 lower_net lower_op shortfall insolvent trigger'.split():
                    for b in ['annual','q3own']:alt.append(measure(a,k,b,o,ci=k=='stream'))
                    if k=='stream':
                        q=sample(a,group)
                        for m in group:risk.append(measure(q,m,'q3own',o))
        if h=='current':
            for k in ['stream','q3own','early','nineown','annual']:alt.append(measure(a,k,'q3own','q4'))
        if h=='long':
            for o in ['op','fcf']:
                for f in ['stream','asset','assetcur']:
                    ks=[f,o+'_last',o+'_both','never','always']
                    for m in ks:quality.append(dict(panel=f,**measure(sample(a,ks),m,o+'_last',o+'_failure')))
        for source,dest in [(a,growth),([r for r in a if r['cluster'] not in excluded],without_pipelines)]:
            for f in ['stream','invoices','partial']:
                for k in (['sales','opmargin','op','netmargin','net','eps'] if f=='stream' else ['sales']):
                    ks=[k+'_'+suffix for suffix in ['out','q3','annual','trend']]
                    q=sample(source,ks+[f])
                    for m in [f,'flat',*ks[1:]]:
                        x=[]
                        for r in q:
                            actual=D(r[ks[0]])
                            v=(None if m=='stream' else D(0) if m=='flat' else D(r[m+'_pct' if m in ['invoices','partial'] else m]))
                            x.append(r|dict(real=str(int(actual<0)),pred=r[f] if v is None else str(int(v<0)),naive=str(int(D(r[ks[1]])<0)),error=None if v is None else abs(actual-v)))
                        err=[r['error'] for r in x if r['error'] is not None]
                        dest.append(dict(horizon=h,panel=f,variable=k,rule=m,mae=mean(err) if err else '',median=median(err) if err else '',**measure(x,'pred','naive','real',ci=False)))
        for k in ['stream','repeat']:
            eligible=sample(a,['actual'])
            for v in ['1','0','']:
                q=[r for r in eligible if r[k]==v]
                support.append(dict(horizon=h,method=k,call=v or 'abstain',attempts=len(a),emitted=sum(r[k]==v for r in a),known=len(eligible),n=len(q),
                   events=sum(r['actual']=='1' for r in q),severe=sum(r['severe']=='1' for r in q),issuers=len({r['cik'] for r in q})))
    for name,data in [('matched',tables),('pairs',pairs),('subsets',sub),('secondary',alt),('risks',risk),('quality',quality),('growth',growth),('growth_excluding',without_pipelines),('selective',support)]:
        save(name+'.csv',data)
if __name__=='__main__':scores(prepare())
