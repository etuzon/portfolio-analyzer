"""Matched classification, sensitivities, distinct risk outcomes and forecast errors."""
from issue import *
from statistics import mean
import numpy as np
from math import sqrt
def div(x,y):return x/y if y else ''
def pc(x,y):return div(100*x,y)
def wilson(x,n):
    if n==0:return ''
    p=x/n;z=1.959963984540054
    return 100*(p+z*z/(2*n)-z*sqrt((p*(1-p)+z*z/(4*n))/n))/(1+z*z/n)
def match(rows,ks):
    return [r for r in rows if all(r[k]!='' for k in ks)]
def ranges(a,k,b,o,ci):
    cols='lo hi delta_lo delta_hi family_lo family_hi recall_delta_lo recall_delta_hi fpr_delta_lo fpr_delta_hi'.split()
    if not ci:return dict.fromkeys(cols,'')
    rng=np.random.default_rng(1912)
    w=1
    for field in ('cluster','year'):
        ids,ix=np.unique([r[field] for r in a],return_inverse=True)
        n=len(ids)
        if n<2:return dict.fromkeys(cols,'')
        w=w*rng.multinomial(n,np.full(n,1/n),size=5000).astype(np.int16)[:,ix]
    x,y,h=[np.array([int(r[f]) for r in a]) for f in (k,b,o)]
    win=(x==h).astype(int)
    d=win-(y==h)
    n,t,p,v,rec,fp=(w.astype(float)@np.stack([np.ones(len(a)),h,win,d,d*h,-d*(1-h)],axis=1)).T
    def limits(num,den,scale=1,c=None):
        if c!=None and any(len({r[u] for r in a if r[o]==c})<2 for u in ['cluster','year']):return ['','']
        cut=2.5/scale
        return list(np.percentile(100*num[den>0]/den[den>0],[cut,100-cut]))
    return dict(zip(cols,limits(p,n)+limits(v,n)+limits(v,n,3)+limits(rec,t,c='1')+limits(fp,n-t,c='0'),strict=True))
def measure(rows,k,b='q3own',o='actual',ci=False):
    pair=match(rows,[k,b])
    a=match(pair,[o]);n=len(a)
    tp,fp,fn,tn=[sum(r[k]==x and r[o]==y for r in a) for x,y in ('11','10','01','00')]
    assert n==tp+fp+fn+tn
    unknown=sum(r[k]!=r[b] and r[o]=='' for r in pair)
    def diff(x,y,severe=False):
        return sum(r[k]!=r[b] and r[k]==x and r[o]==y and (not severe or r['severe']=='1') for r in a)
    g,l,u,w=[diff(x,y) for x,y in ('11','01','10','00')]
    v=g-l+w-u
    days=[int(r['lead']) for r in a if r[k]==r[o]=='1' and o=='actual']
    rec=pc(tp,tp+fn);spec=pc(tn,tn+fp)
    severe=o=='actual'
    return dict(method=k,reference=b,target=o,attempts=len(rows),issued=len(match(rows,[k])),paired=len(pair),n=n,unresolved=len(pair)-n,
        issuers=len({r['cik'] for r in a}),groups=len({r['cluster'] for r in a}),years=len({r['year'] for r in a}),
        tp=tp,fp=fp,fn=fn,tn=tn,correct=tp+tn,accuracy=pc(tp+tn,n),balanced=(spec+rec)/2 if (tp+fn)*(tn+fp) else '',
        precision=pc(tp,tp+fp),recall=rec,wilson_low=wilson(tp+tn,n),
        severe=sum(r['severe']=='1' for r in a) if severe else '',severe_misses=sum(r['severe']=='1' and r[k]=='0' for r in a) if severe else '',
        gained=g,lost=l,added=u,removed=w,severe_gained=diff('1','1',True) if severe else '',severe_lost=diff('0','1',True) if severe else '',
        net_correct=v,delta=pc(v,n),ref_correct=tp+tn-v,ref_tp=tp-g+l,ref_fp=fp-u+w,
        unknown_switches=unknown,worst=pc(v-unknown,len(pair)),best=pc(v+unknown,len(pair)),
        alarm_cost_ratio=div(u-w,g-l) if (u-w)*(g-l)>0 else '',added_reviews_per_gain=div(g+u,g),
        median_days=median(days) if days else '',**ranges(a,k,b,o,ci))
def groupby(rows,k):
    d=defaultdict(list)
    for r in rows:d[r[k]].append(r)
    return d
def compare(ledger):
    panels=[];pairs=[];cross=[];q4=[];coverage=[];slices=[];omissions=[];secondary=[];duplicate=[];select=[];qual=[];scopes=[]
    for h,rows in groupby(ledger,'horizon').items():
        for k in factors+bench:
            for v in ['1','0','']:
                a=[r for r in rows if r[k]==v];t=match(a,['actual'])
                coverage.append(dict(horizon=h,method=k,state=v or 'abstain',attempts=len(rows),count=len(a),known=len(t),events=sum(r['actual']=='1' for r in t),turns=sum(r['severe']=='1' for r in t)))
            for b in bench:
                if b==k and k!='q3own':continue
                pairs.append(dict(horizon=h,**measure(rows,k,b,ci=h=='future' and (b=='q3own' or k in focus) or k in focus and b=='q3own')))
            if h=='current':q4.append(measure(rows,k,'q3own','q4'))
            if h=='long':
                for f in ('op','fcf'):
                    ref=f+'_last'
                    a=match(rows,[k,ref,f+'_both'])
                    for s in [k,ref,f+'_both','never','always']:
                        qual.append(dict(panel=k,**measure(a,s,ref,f+'_failure')))
            if h!='future':continue
            for risk in 'turn cashflip stress2 stress5 stress10 lower_net lower_op shortfall insolvent trigger'.split():
                for b in ('q3own','v6'):
                    secondary.append(measure(rows,k,b,risk,ci=(b=='q3own' and k in focus)))
            for r in rows:r.update(manufacturing=str(int(2000<=int(r['sector'])<4000)))
            for z in 'year sector cluster manufacturing macro strict disjoint fresh printed'.split():
                for name,member in sorted(groupby(rows,z).items()):
                    if z in ('year','cluster') and any(r[k] for r in member):
                        omissions.append(dict(exclude=z,value=name,**measure([r for r in rows if r[z]!=name],k)))
                    if any(r[k] for r in member) or k in focus:
                        slices.append(dict(axis=z,value=name,**measure(member,k)))
        for full in [True,False]:
            base=[m for m in bench if full or m!='stream']
            for k in ['controls']+factors:
                ks=([k] if k!='controls' else [])+base
                a=match(rows,ks)
                for s in ks:
                    panels.append(dict(horizon=h,panel=k,support='all' if full else 'without18',roster=len(rows),**measure(a,s,ci=h=='future' and (k in focus or k=='controls'))))
        if h!='future':continue
        for i,k in enumerate(factors+bench):
            for b in (factors+bench)[i+1:]:
                a=match(rows,[k,b])
                duplicate.append(dict(first=k,second=b,paired=len(a),different=sum(r[k]!=r[b] for r in a),same_support=int(all(bool(r[k])==bool(r[b]) for r in rows)),both_positive=sum(r[k]==r[b]=='1' for r in a)))
        for k in factors:
            for r in rows:
                r['both']=str(int('1' in (r['v6'],r['q3own']))) if r['q3own'] and r['v6'] else ''
            for b in ('q3own','v6','both'):
                for op,fn in [('add',max),('confirm',min)]:
                    for fallback in [0,1]:
                        x=[r|{'policy':fn(r[b],r[k]) if r[k] and r[b] else r[b] if fallback else ''} for r in rows]
                        cross.append(dict(factor=k,operation=op,fallback=fallback,retained=sum(bool(r[b]) and not r[k] for r in rows) if fallback else 0,
                            **measure(x,'policy',b,ci=(b=='both' or k in focus) and not fallback)))
            for axis in ('year','cluster'):
                for name,member in sorted(groupby(rows,axis).items()):
                    if not any(r[k] for r in member):continue
                    x=[r|{'policy':max(r['both'],r[k])} for r in rows if r[axis]!=name and r['both'] and r[k]]
                    omissions.append(dict(exclude=axis,value=name,**(measure(x,'policy','both')|dict(method=k))))
            a=[r for r in rows if r['both']=='0']
            z=measure(a,k,'never',ci=True)
            cross.append(dict(factor=k,operation='silent_only',fallback=0,retained=0,**z))
        for k,b in zip(focus,raw):
            a=match(rows,['actual'])
            for s in ('rise_both','rise_rate','agree'):
                x=[r for r in rows if r[k] and r[b] and (r[k]==r[b] if s=='agree' else r[k]=='1' and (s=='rise_rate' or r[b]=='1'))]
                good=match(x,['actual'])
                select.append(dict(factor=k,rule=s,roster=len(rows),issued=len(x),lost=len(rows)-len(x),known=len(good),alerts=sum(r[k]=='1' for r in good),
                    detections=sum(r[k]==r['actual']=='1' for r in good),events_outside=sum(r['actual']=='1' for r in a)-sum(r['actual']=='1' for r in good),
                    severe_outside=sum(r['severe']=='1' for r in a)-sum(r['severe']=='1' for r in good),correct=sum(r[k]==r['actual'] for r in good)))
        notes=take('notes.csv',key)
        for name,valid in {'all':None,'separate':('gross','separate'),'gross':('gross',),'net':('net',),'uncertain':('mixed','ambiguous','rounded')}.items():
            group=[r for r in rows if key(r) in notes and (valid==None or notes[key(r)]['scope'] in valid)]
            for k in ['wrate','baddebt','netwrite']:
                for b in ['q3own','v6','both']:
                    scopes.append(dict(scope=name,**measure(group,k,b,ci=b=='q3own')))
    for name,data in [('common',panels),('pairs',pairs),('secondary',secondary),('overlay',cross),('residual',q4),('slices',slices),('omit',omissions),('coverage',coverage),('duplicates',duplicate),('selective',select),('quality',qual),('scope',scopes)]:
        save(name+'.csv',data)
def growth(ledger):
    raw18=take('../cycle-18/ledger.csv',k3)
    data=[];errors=[]
    for r in ledger:
        t=raw18[k3(r)]
        for k in ['sales','opmargin','netmargin','op','net','eps']:
            keys=['out','q3','annual','trend']
            x={m:t[k+'_'+m] for m in keys}
            data.append({m:r[m] for m in ('horizon','cik','year')}|dict(metric=k,flat='0',fixed=r['fixed_pp'] if k=='opmargin' else '')|x)
    for h,q in groupby(data,'horizon').items():
        for k,a in groupby(q,'metric').items():
            for modes in [['q3','annual','trend','flat'],['q3','annual','flat']]+([['fixed','q3','flat']] if k=='opmargin' else []):
                u=match(a,['out']+modes)
                for m in modes:
                    diff=[D(r[m])-D(r['out']) for r in u]
                    errors.append(dict(horizon=h,metric=k,panel='+'.join(modes),method=m,n=len(u),mae=mean(map(abs,diff)) if u else '',
                        median=median(map(abs,diff)) if u else '',bias=mean(diff) if u else '',directions=sum((D(r[m])<0)==(D(r['out'])<0) for r in u)))
    save('growth.csv',data);save('errors.csv',errors)
if __name__=='__main__':
    rows=read('ledger.csv')
    compare(rows);growth(rows)
