"""Replay the one use of Australian observations. No network or new model selection."""
import sys,hashlib,itertools,math
from common import *

for lock in ['design.sha256','frozen.sha256','observations.sha256']:
    for line in Path(lock).read_text().splitlines():
        digest,name=line.split()
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest, name

def div(a,b):return a/b if b else None
def percent(a,b):return 100*a/b if b else None
def bound(w,n,z=1.959963984540054):
    if n:
        p=w/n
        return 100*(p+z*z/(2*n)-z*math.sqrt((p*(1-p)+z*z/(4*n))/n))/(1+z*z/n)
def bit(r,k):
    return int(r[k]) if r[k] not in ('',None) else None
def score(rows,method,target):
    known=[r for r in rows if bit(r,method)!=None and bit(r,target)!=None]
    n=len(known)
    tp,fn,fp,tn=(sum(bit(r,method)==p and bit(r,target)==a for r in known) for p,a in [(1,1),(0,1),(1,0),(0,0)])
    return dict(n=n,groups=len(set(r['group'] for r in known)),origins=len(set(r['input_end'][:4] for r in known)),
        issued=sum(bit(r,method)!=None for r in rows),tp=tp,fn=fn,fp=fp,tn=tn,correct=tp+tn,
        accuracy=percent(tp+tn,n),balanced=(percent(tp,tp+fn)+percent(tn,fp+tn))/2 if tp+fn and fp+tn else None,
        precision=percent(tp,tp+fp),recall=percent(tp,tp+fn),wilson_lower=bound(tp+tn,n),
        severe_misses=sum(bit(r,'severe')==1 and not bit(r,method) for r in known) if target=='event' else None)

methods=['write','trade_only','write_stable','asset','asset_stable','overdue','age_trade_only','warranty']
labels=['event','turn','lower_op','cfo5']
pub={r['key']:r for r in read('later.csv')}
annual={r['key']:r for r in read('observed.psv')}
frozen=read('predictions.csv')
assert len(pub)==len(annual)==31
assert set(pub)==set(annual)
assert len(frozen)==38
gaps={'GWT':'2010 annual without adequate dated original',
    'TSE':'Infrastructure issuer different from operating group','CAB':'Missing verified archived original',
    'ALS':'Search returned a different issuer','SPT':'Could not verify original and release'}
records=[]
for p in frozen:
    code=p['key'][:3]
    fy=int(p['target_end'][:4])
    key=f'{code}{str(fy)[-2:]}'
    obs=annual.get(key,{})
    eligible=bool(obs.get('sales'))
    published=pub.get(key,{})
    assert p['target_end']==str(period_end(code,fy))
    if published: assert p['target_end']<published['announced']<=str(cutoff(date.fromisoformat(p['target_end'])))
    r=p|dict(result_key=key,result_published=published.get('announced'),result_url=published.get('url'),
        outcome_unit=(1000000 if key=='LEI11' else source(code)[1]) if eligible else None,
        outcome_currency=source(code)[0] if eligible else None,days_from_decision=None,days_from_input=None,proxy=None,
        delta=None,event=None,severe=None,turn=None,lower_op=None,cfo5=None,
        comment=obs.get('basis_note') or gaps[code])
    if eligible:
        delta=change(obs)
        prior=money(obs['prior_operating'])
        now=money(obs['operating'])
        rec=money(obs['sales'])
        base=money(obs['prior_sales'])
        event=declines(delta)
        assert event==int((now*base-prior*rec)*200 < -base*rec)
        date_pub=date.fromisoformat(published['announced'])
        r.update(proxy=bridge(obs),delta=delta,event=event,severe=int(event and prior>0>now),
            turn=int(now<0) if prior>0 else None,lower_op=int(now<prior),
            cfo5=int(20*(money(obs['cfo'])-money(obs['prior_cfo']))<=-base) if obs['cfo'] else None,
            days_from_decision=(date_pub-date.fromisoformat(p['cutoff'])).days,
            days_from_input=(date_pub-date.fromisoformat(p['announced'])).days if p['announced'] else None)
    records.append(r)

assert len([r for r in records if r['event']!=None])==30
write('graded.csv',records)
summ=[]
paired=[]
dropped=[]
dupes=[]
for basis in ('direct','wider'):
    rows=[r.copy() for r in records]
    for r in rows:
        if basis=='direct':
            if r['proxy']==1:
                for k in labels+['severe']:r[k]=None
            if r['annual_bridge']=='1':r['annual']=None
            if r['sector']!='':r['sector']=None  # input included EBIT reconstructions
    for target in labels:
        for m in methods+['annual','sector','never','always']:
            summ.append(dict(basis=basis,target=target,method=m,**score(rows,m,target)))
        if target=='event':
            for m,n in itertools.combinations(methods+['annual','sector','never','always'],2):
                overlap=[r for r in rows if bit(r,m)!=None and bit(r,n)!=None]
                dupes.append(dict(basis=basis,a=m,b=n,overlap=len(overlap),differences=sum(bit(r,m)!=bit(r,n) for r in overlap)))
        for m in methods:
            for ctrl in ('annual','sector','always','never'):
                common=[r.copy() for r in rows if bit(r,m)!=None and bit(r,ctrl)!=None]
                if not common:continue
                for r in common:
                    r['union']=max(bit(r,m),bit(r,ctrl))
                    r['agree']=min(bit(r,m),bit(r,ctrl))
                for rule in [m,ctrl]+(['union','agree'] if ctrl=='annual' else []):
                    known=[r for r in common if bit(r,target)!=None]
                    data=score(common,rule,target)
                    gain,loss,add,remove=(sum(bit(r,target)==a and bit(r,rule)==p and bit(r,ctrl)!=p for r in known) for a,p in [(1,1),(1,0),(0,1),(0,0)])
                    unk=sum(bit(r,target)==None and bit(r,rule)!=bit(r,ctrl) for r in common)
                    paired.append(dict(basis=basis,target=target,signal=m,reference=ctrl,rule=rule,**data,
                        gained=gain,lost=loss,added=add,removed=remove,
                        severe_gained=sum(r['severe']==1 and bit(r,rule)>bit(r,ctrl) for r in known) if target=='event' else None,
                        severe_lost=sum(r['severe']==1 and bit(r,rule)<bit(r,ctrl) for r in known) if target=='event' else None,
                        extra_reviews_per_net_catch=(gain-loss+add-remove)/(gain-loss) if gain>loss else None,
                        breakeven_error_ratio=(add-remove)/(gain-loss) if (gain-loss)*(add-remove)>0 else None,
                        unknown_differences=unk,keys=' '.join(r['key'] for r in known)))
                if target!='event' or ctrl!='annual':continue
                for field in ('group','input_end','industry'):
                    label=lambda r: r[field][:4] if field=='input_end' else r[field]
                    for value in sorted(set(map(label,common))):
                        for keep in (False,True):
                            sub=[r for r in common if (label(r)==value)==keep]
                            for rule in (m,ctrl,'union','agree'):
                                dropped.append(dict(basis=basis,split=field,value=value,action='only' if keep else 'omit',
                                                    signal=m,rule=rule,**score(sub,rule,target)))
write('metrics.csv',summ)
write('paired.csv',paired)
write('omissions.csv',dropped)
write('duplicates.csv',dupes)
for b in ('direct','wider'):
    print(b,'signal rule n correct tp fn fp tn severe_misses gained lost added removed')
    for r in paired:
        if r['target']=='event' and r['reference']=='annual' and r['basis']==b and r['signal'] in ('write','trade_only','asset','overdue','warranty'):
            print(*(r[k] for k in 'signal rule n correct tp fn fp tn severe_misses gained lost added removed'.split()))
print('key annual write overdue asset warranty event delta_pp severe')
for r in records:
    if not r['gap']:print(r['key'],r['annual'],r['write'] or '-',r['overdue'] or '-',r['asset'] or '-',r['warranty'] or '-',r['event'],round(r['delta'],3),r['severe'])
