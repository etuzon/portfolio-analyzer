"""Recompute disclosed price and quantity resets at ZIM and ICL. Python 3 only."""
import csv,hashlib
from pathlib import Path
from datetime import date
from fractions import Fraction as F
from statistics import mean,median
from itertools import product
from collections import Counter
root=Path(__file__).resolve().parent
assert __debug__
for line in (root/'method.sha256').read_text().splitlines():
    h,path=line.split()
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h
def read(path):
    with (root/path).open() as f: return {r['id']:r for r in csv.DictReader(f)}
def out(path,records):
    with (root/path).open('w') as f:
        wr=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
        wr.writeheader()
        for row in records:
            wr.writerow({k:round(float(v),8) if isinstance(v,F) else v for k,v in row.items()})
def money(r,key):
    return F(r[key])*int(r['scale'])/1000000
def reported(r,k=''):
    s=money(r,'revenue'+k)
    assert s>0
    return s,money(r,'op'+k)
def change(x,y):
    assert min(x[0],y[0])>0
    return 100*(x[0]/y[0]-1),100*(x[1]/x[0]-y[1]/y[0])
def splice(fy,m9,old9):
    assert fy[0]>old9[0]
    return tuple(x+y-z for x,y,z in zip(fy,m9,old9))
def check(issuer,pair,earlier):
    # Later release switches from USD thousands to millions with one decimal at ZIM.
    assert all(x==y or (issuer=='ZIM' and y==F(round(10*x),10)) for x,y in zip(earlier,pair)),(earlier,pair)
def alert(d):
    return int(d<F(-1,2))
sources=read('sources.csv')
quarter,annual=read('quarters.csv'),read('annual.csv')
for s,r in (quarter|annual).items():
    assert r['filed']==sources[s]['published']>sources[s]['fiscal_end'] and len(s)==8
assert len(quarter)==10 and len(annual)==12 and len(sources)==35
checks=[]
def predict(issuer,year):
    decision=date(year,12,12)
    q,p= [quarter[f'{issuer}{t}Q'] for t in [year,year-1]]
    a=annual[f'{issuer}{year-1}F']
    for o in q,p,a:assert date.fromisoformat(o['filed'])<=decision
    prior=reported(a,'Prior')
    if year==2021:
        # First annual control available on FY2019 original, from ICL 2019 20-F, ZIM Jan 2021 424B4.
        old=(F('3299.761'),F('153.022')) if issuer=='ZIM' else (F(5271),F(756))
    else:
        prev=annual[f'{issuer}{year-2}F']
        assert date.fromisoformat(prev['filed'])<=decision
        old=reported(prev)
    check(issuer,prior,old)
    check(issuer,reported(q,'9prior'),reported(p,'9'))
    r,o=reported(q,'9')
    u,v,w,px,py,pz=[F(q[k]) for k in ('unitsQ','unitsQprior','units9','priceQ','priceQprior','price9')]
    exposure=w*pz/1000 if issuer=='ZIM' else F(q['potash_external9'])
    assert min(u,v,w,px,py,pz)>0 and 0<exposure<=r
    dp=exposure*(px/pz-1)
    dq=exposure*(3*u/w-1)
    # Sensitivity to rounding of unit price, counts and exposed ICL revenue. These are neither probabilities nor intervals on forecasts.
    def bounds(k):
        def candidates():
            for i,j,t in product([F(-1,2),F(1,2)],repeat=3):
                if issuer=='ZIM':
                    d=(px+i-pz-j)*(w+t)/1000 if k=='price' else (3*(u+i)-w-j)*(pz+t)/1000
                elif k=='price':d=(exposure+t)*((px+i)/(pz+j)-1)
                else:d=(exposure+t)*(3*(u+i)/(w+j)-1)
                yield change((r+d,o+d),(r,o))[1]
        return min(candidates()),max(candidates())
    pl,ph=bounds('price')
    ql,qh=bounds('volume')
    measures={
        'price':change((r+dp,o+dp),(r,o)),
        'volume':change((r+dq,o+dq),(r,o)),
        'volume_zero_profit':change((r+dq,o),(r,o)),
        'q3':change(reported(q,'Q'),reported(q,'Qprior')),
        'nine':change((r,o),reported(q,'9prior')),
        'annual':change(reported(a),prior),
        'trailing':change(splice(reported(a),(r,o),reported(p,'9')),splice(old,reported(p,'9'),reported(p,'9prior'))),
        'flat':(F(0),F(0))
    }
    warnings={k:alert(dm) for k,(_,dm) in measures.items()}|dict(price_yoy=int(px<py),volume_yoy=int(u<v),always=1)
    signal=date.fromisoformat(q['filed'])
    ids=dict(issuer=issuer,year=year,signal=signal,cut=decision,q=q['id'],priorq=p['id'],annualID=a['id'],days_to_FY=(date(year+1,1,1)-signal).days)
    checks.append(ids|dict(revenue9=r,op9=o,exposed9=exposure,dprice=dp,dvolume=dq,price_low_pp=pl,price_high_pp=ph,volume_low_pp=ql,volume_high_pp=qh)|warnings)
    return ids,measures,warnings
plans=[predict(issuer,year) for issuer in ('ZIM','ICL') for year in range(2021,2025)]
out('warnings.csv',checks)
ledger=[]
for ids,measures,warnings in plans:
    issuer=ids['issuer'];year=ids['year']
    b=annual[f'{issuer}{year+1}F']
    publication=date.fromisoformat(b['filed'])
    assert publication>date(year+1,12,31)
    check(issuer,reported(b,'Prior'),reported(annual[f'{issuer}{year}F']))
    sg,dm=change(reported(b),reported(b,'Prior'))
    label=alert(dm)
    severe=int(F(b['op'])<0<F(b['opPrior']))
    for method,pred in warnings.items():
        x,y=measures.get(method,('',''))
        ledger.append(ids|dict(outcome=b['id'],published=publication,days_from_signal=(publication-ids['signal']).days,days_from_cut=(publication-ids['cut']).days,method=method,pred_growth=x,pred_margin=y,warning=pred,actual_growth=sg,actual_margin=dm,decline=label,profit_to_loss=severe,correct=int(label==pred),class_id=('TN','FN','FP','TP')[2*pred+label],q3=warnings['q3'],annual=warnings['annual']))
out('resets.csv',ledger)
stats=[]
for method in warnings:
    a=[r for r in ledger if r['method']==method]
    ct=Counter(r['class_id'] for r in a)
    t,n,p,f=[ct[k] for k in ('TP','TN','FP','FN')]
    hit=lambda group:100*F(sum(r['correct'] for r in group),len(group))
    s=dict(method=method,N=len(a),TP=t,TN=n,FP=p,FN=f,correct=t+n,accuracy=hit(a),balanced=50*(F(t,t+f)+F(n,n+p)),precision=100*F(t,t+p) if t+p else '',recall=100*F(t,t+f),missed_switches=sum(r['profit_to_loss'] and not r['warning'] for r in a))
    for k in ('q3','annual'):
        for name,c,l in [('gained',1,1),('lost',0,1),('added',1,0),('removed',0,0)]:
            s[k+'_'+name]=sum(r['warning']==c and r[k]!=c and r['decline']==l for r in a)
    for k in ['issuer','year']:
        rates=[hit([r for r in a if r[k]!=v]) for v in {r[k] for r in a}]
        s[k+'_low'],s[k+'_high']=min(rates),max(rates)
    for k in ('growth','margin'):
        errors=[abs(r['pred_'+k]-r['actual_'+k]) for r in a if r['pred_'+k]!='']
        s[k+'_mae']=mean(errors) if errors else ''
        s[k+'_medae']=median(errors) if errors else ''
    stats.append(s)
out('reset_metrics.csv',stats)
