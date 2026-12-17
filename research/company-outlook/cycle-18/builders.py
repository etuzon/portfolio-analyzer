from extract import *
from statistics import mean, median
check('builders.sha256')
pairs=[]
def g(a,k):return D(a[k])/D(a['prev_'+k])
def margin(r,p):return 100*(1-D(r[p+'cost'])/D(r[p+'sales']))
for r,b in zip(read('builders_inputs.csv'),read('builders_outcomes.csv'),strict=True):
    y=int(r['year'])
    assert y+1==int(b['fy']) and r['issuer']==b['issuer'] and r['date']<str(y)+'-12-12'<b['date']
    forecasts=dict(book=g(r,'dollars'),units=g(r,'backlog'),price=g(r,'dollars')/g(r,'backlog'),orders=g(r,'orders'),q3=g(r,'sales'),flat=D(1))
    out=dict(issuer=r['issuer'],year=y,origin=r['date'],reported=b['date'],**{k:100*(v-1) for k,v in forecasts.items()})
    pairs.append(out|dict(cancel=int(D(r['cancel'])>D(r['prev_cancel'])) if r['prev_cancel'] else '',actual=100*(g(b,'sales')-1),
        deliveries=100*(g(b,'units')-1),realized=100*(g(b,'sales')/g(b,'units')-1),gross_pp=margin(b,'')-margin(b,'prev_'),
        source=r['url'],result=b['url']))
save('builders.csv',pairs)
data=[]
for m in [*forecasts,'cancel']:
    for k in ['actual','deliveries','realized','gross_pp']:
        for mode in ['all','paired_cancellations','omit_recast']:
            grade=[r for r in pairs if r[m]!='' and (mode!='paired_cancellations' or r['cancel']!='') and
              not (mode=='omit_recast' and r['issuer']=='PulteGroup' and r['year']==2022)]
            z=[(bool(r[m]) if m=='cancel' else r[m]<0,r[k]<0) for r in grade]
            w=[abs(v[m]-v[k]) for v in grade] if m!='cancel' and k!='gross_pp' else []
            data.append(dict(method=m,target=k,scope=mode,n=len(z),correct=sum(a==b for a,b in z),tp=z.count((True,True)),
                fp=z.count((True,False)),fn=z.count((False,True)),tn=z.count((False,False)),mae=mean(w) if w else '',medae=median(w) if w else ''))
save('builders_metrics.csv',data)
