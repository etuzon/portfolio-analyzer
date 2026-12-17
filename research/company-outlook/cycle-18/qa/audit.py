"""QA, Python 3.11+. Standalone audit of eligible files, calls, events and grades."""
import csv, sys
from datetime import datetime,date,timezone
from pathlib import Path
from collections import Counter, defaultdict
from decimal import Decimal as D
from hashlib import sha256
from math import isclose

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OLD=BASE.parent/'cycle-16'
PREV=BASE.parent/'cycle-17'
SEEN=Counter()
assert __debug__

def load(file,folder=BASE):
    with open(folder/(file+'.csv'),newline='',encoding='utf-8-sig') as fp:
        return list(csv.DictReader(fp))

def locked(dirs,folder=BASE):
    for f in dirs:
        for row in (folder/f).read_text().splitlines():
            digest,name=row.split(None,1)
            assert sha256((folder/name).read_bytes()).hexdigest()==digest,name

def index(records,keys):
    result={tuple(rec[k] for k in keys.split()):rec for rec in records}
    assert len(result)==len(records)
    return result

def check(row,**expected):
    for k,want in expected.items():
        got=row[k]
        if type(want)==bool:want=int(want)
        if want is None:want=''
        if got!=str(want):
            try:okay=isclose(float(got),float(want),abs_tol=1e-8,rel_tol=1e-10)
            except (ValueError,TypeError):okay=False
            assert okay,(k,got,want,{i:row[i] for i in row if i in ['id','horizon','cik','year','scope','method','reference','slice','panel','target','variable','rule','name','issuer']})
        SEEN['compared']+=1

def ok(n):
    if not n:raise ValueError("unavailable")

def num(r,k,signed=False):
    v=r.get(k,'')
    ok(v not in ('','conflict'))
    n=D(v)
    ok(n.is_finite() and (signed or n>=0))
    return n

def attempt(f):
    try:return f()
    except ValueError:return None

def total(b):
    raw={k:num(b,k) for k in ('total','current','noncurrent') if b.get(k)}
    parts=[v for k,v in raw.items() if k!='total']
    if 'total' not in raw:
        ok(len(parts)==2)
        return sum(parts)
    ok(sum(parts)==raw['total'] if len(parts)==2 else sum(parts)<=raw['total'])
    return raw['total']

def overlap(*parts):
    ok(set.intersection(*(set(r.get(prefix+'tags','').split()) for r,prefix in parts)))

def revenue(r,key=''):
    s=num(r,key+'sales')
    ok(s>0)
    return s

def pair(r,p=''):
    return (num(r,p+'op',True),revenue(r,p))

def margin(v):
    ok(v[1]>0)
    return 100*v[0]/v[1]

def delta(r,p=''):
    overlap((r,p),(r,'prev_'+p))
    return margin(pair(r,p))-margin(pair(r,'prev_'+p))

def alert(value):return value < D('-.5')

def trail(h,q,p,a,b):
    if h=='q1':return delta(q,'ytd_')
    cross=[(q,'ytd_'),(q,'prev_ytd_'),(p,'ytd_')]
    overlap(*cross)
    actual=pair(q,'ytd_')
    prior=pair(p,'ytd_')
    ok(pair(q,'prev_ytd_')==prior)
    if h=='long':
        overlap(*cross,(p,'prev_ytd_'))
        return (margin(actual)-margin(pair(p,'prev_ytd_')))/2
    overlap(*cross,(a,''))
    annual=pair(a)
    ok(annual[1]>prior[1])
    now=tuple(u+v-w for u,v,w in zip(actual,annual,prior))
    if h=='current':return margin(now)-margin(annual)
    overlap(*cross,(a,''),(a,'prev_'),(p,'prev_ytd_'),(b,''))
    old=pair(b)
    ok(pair(a,'prev_')==old)
    start=pair(p,'prev_ytd_')
    ok(old[1]>start[1])
    last=tuple(u+v-w for u,v,w in zip(prior,old,start))
    return margin(now)-margin(last)

def final_q(now,a,q,p):
    overlap((now,''),(now,'prev_'),(a,''),(q,'ytd_'),(q,'prev_ytd_'),(p,'ytd_'))
    ok(pair(now,'prev_')==pair(a) and pair(q,'prev_ytd_')==pair(p,'ytd_'))
    def residual(full,ytd):
        return margin(tuple(v-w for v,w in zip(pair(full),pair(ytd,'ytd_'))))
    return alert(residual(now,q)-residual(a,p))

def opening(q,p,a,b,mode='stream'):
    u,v=num(q,'convert'),num(q,'prev_convert')
    if mode=='rawflow':return u<v
    x,y=total(a),total(b)
    ok(u<=x and v<=y)
    if mode=='fraction':
        ok(x and y)
        return u/x<v/y
    if mode=='repeat':
        ok(v==num(p,'convert'))
        for r in (q,p):
            if all(r.get(k) for k in ('total','current','noncurrent')):total(r)
    return u<v

def bill(q,p,a,b,omit):
    overlap((q,'ytd_'),(q,'prev_ytd_'),(p,'ytd_'))
    ok(revenue(q,'prev_ytd_')==revenue(p,'ytd_'))
    def amount(l,r):
        net=lambda b:total(b)-(0 if omit else num(b,'asset'))
        return revenue(l,'ytd_')+net(l)-net(r)
    den=amount(p,b)
    ok(den>0)
    return (amount(q,a)-den)*100/den

def masks(led):
    graph=defaultdict(set)
    for x in led:
        for v in x['members'].split():
            graph[v].add(x['cik'])
            graph[x['cik']].add(v)
    seen={}
    for v in graph:
        if v not in seen:
            todo={v}
            while todo:
                n=todo.pop()
                seen[n]=v
                todo.update(k for k in graph[n] if k not in seen)
    tab={(seen[x['cik']],x['cluster']) for x in led}
    assert len(tab)==len({a for a,b in tab})==len({b for a,b in tab})
    return len(tab)

def check_sources(phase):
    keys='cik period year'
    raw=index(load(phase,OLD),keys)
    prev=index(load(phase+'_facts',PREV),keys)
    public=index(load(phase),keys)
    assert set(prev)==set(public)
    for key,b in public.items():
        c,p,y=key
        close=f'{y}-'+dict(Q1='03-31',Q3='09-30',FY='12-31')[p]
        due=f'{int(y)+int(p=="FY")}-'+('12-12' if p=='Q3' else '06-30')
        accepted=datetime.fromisoformat(b['accepted'])
        assert accepted.tzinfo and close<accepted.astimezone(timezone.utc).date().isoformat()<=due
        assert close<b['filed']<=due and b['url'].startswith(f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{b['acc'].replace('-','')}/")
        check(b,form='10-K' if p=='FY' else '10-Q',cut=due,end=close)
        for source in (raw[key],prev[key]):
            check(b,**{k:v for k,v in source.items() if k in b})
    return public,raw

def main():
    locked(['protocol.sha256','freeze.sha256'])
    led=load('ledger')
    groups=masks(led)
    data,raw=check_sources('inputs')
    outcomes,rawout=check_sources('later')
    printed=index(load('printed',PREV),'cik period year')
    def document(c,p,t,is_later=False):
        key=c,p,str(t)
        row=(outcomes if is_later else data).get(key,{}).copy()
        if key in printed:
            for k,v in printed[key].items():
                field=k.removesuffix('_thousands')
                if k.endswith('_thousands') and v and row.get(field) not in ('',None,'conflict'):
                    row[field]=str(D(v)*1000)
        return row
    hist=index(load('ledger',PREV),'horizon year cik')
    peers=index(load('ledger',OLD),'h year cik')
    prior_calls=index(load('calls'),'horizon year cik')
    assignment=index(led,'horizon year cik')
    assert set(assignment)==set(prior_calls)==set(hist)
    incidents=defaultdict(list)
    for r in load('later_events',PREV):
        incidents[r['cik'],r['year']].append(r)
        if r['filed']:assert r['begin_exclusive']<r['filed']<=r['cut']
    training=index(load('training',PREV),'horizon q3own')
    for idx,x in assignment.items():
        h,yr,c=idx
        y=int(yr)
        q,p,a,b=(document(c,period,year) for period,year in [('Q3',y),('Q3',y-1),('FY',y-1),('FY',y-2)])
        j=y+dict(current=0,future=1,long=2,q1=1)[h]
        stage='Q1' if h=='q1' else 'FY'
        now=document(c,stage,j,True)
        before=document(c,stage,j-1,h in ('future','long'))
        t=hist[idx]
        call=prior_calls[idx]
        check(call,**{k:v for k,v in t.items() if k in call and k!='reason'})
        check(x,**{k:v for k,v in call.items() if k not in ('annual','q3own','nineown','early')})
        check(x,**{k:v for k,v in t.items() if k in x and k not in ('actual','severe','delta','annual','q3own','nineown','early','reason','q4') and not k.startswith(('sales_','opmargin_','netmargin_','op_q3','op_annual','op_trend','op_out','net_','eps_'))})
        for name,d in zip(('q','p','fy','old'),(q,p,a,b)):
            assert not d or d['cut']<=f'{yr}-12-12'
            check(x,**{name+'_acc':d.get('acc'),name+'_total':attempt(lambda:total(d))})
        check(x,convert=q['convert'],prior=q['prev_convert'],filed=q['filed'],available=max(d.get('filed','') for d in (q,a,b)),
              printed=c in {u[0] for u in printed},missing=t['reason'],outcome=now.get('url',''),published=now.get('filed'))
        for k in ('stream','rawflow','repeat','fraction'):check(x,**{k:attempt(lambda:opening(q,p,a,b,k))})
        check(x,balance=attempt(lambda:total(q)<total(p)),opening=attempt(lambda:total(a)<total(b)),remaining=attempt(lambda:num(q,'rpo')<num(p,'rpo')))
        for k in ('asset','assetcur','unbilled','obligation','cost'):
            check(x,**{k:attempt(lambda:num(q,k)>num(p,k))})
        for k in ('passed','warranty','baddebt','stockloss'):
            def exceeds():
                z=num(q,k)-num(q,'prev_'+k)
                return z>0 if k!='passed' else z<0
            check(x,**{k:attempt(exceeds)})
        check(x,loss=attempt(lambda:num(q,'loss',True)>0),catchup=attempt(lambda:num(q,'catchup',True)<0))
        for meth in ('invoices','partial'):
            val=attempt(lambda:bill(q,p,a,b,meth=='partial'))
            check(x,**{meth+'_pct':val,meth:None if val is None else val<0})
        check(x,v6=peers[idx]['v6']=='down',v7=peers[idx]['v7']=='down',always=1,never=0,
              frequency=training.get((h,t['q3own']),{}).get('decision'))
        for k,r in [('q3own',q),('nineown',q),('annual',a),('actual',now),('early',None)]:
            d=attempt(lambda:trail(h,q,p,a,b) if k=='early' else delta(r,'ytd_' if k=='nineown' else ''))
            value=alert(d) if d is not None else None
            if x['printed']=='1' and not t[k]:
                value=None
            check(x,**{k:value})
            if k=='actual' and value is not None:
                check(x,delta=d,severe=value and D(now['prev_op'])>0>D(now['op']),
                    lead=(date.fromisoformat(now['filed'])-date(y,12,12)).days,
                    notice=(date.fromisoformat(now['filed'])-date.fromisoformat(x['available'])).days)
            elif k=='actual':
                check(x,severe=None,delta=None,lead=None,notice=None)
        if h=='current':check(x,q4=attempt(lambda:final_q(now,a,q,p)))
        def level(b,k):
            return num(b,'op',True) if k=='op' else num(b,'cfo',True)-num(b,'ppe')
        for k in ('op','fcf'):
            check(x,**{k+'_last':attempt(lambda:level(a,k)<=0),k+'_both':attempt(lambda:min(level(a,k),level(b,k))<=0)})
            if h=='long':check(x,**{k+'_failure':attempt(lambda:min(level(now,k),level(before,k))<=0)})
        if h=='future':
            for fld,col in [('op','turn'),('cfo','cashflip')]:
                def crossed():
                    ok(num(now,'prev_'+fld,True)>0)
                    return num(now,fld,True)<0
                check(x,**{col:attempt(crossed)})
            for shock in (2,5,10):
                def stress():
                    overlap((now,''),(now,'prev_'))
                    return (num(now,'prev_cfo',True)-num(now,'cfo',True))*100 / revenue(now,'prev_')>=shock
                check(x,**{'stress'+str(shock):attempt(stress)})
            f=rawout[c,'FY',str(j)]
            check(x,lower_net=attempt(lambda:num(now,'net',True)<num(now,'prev_net',True)),
                lower_op=attempt(lambda:num(now,'op',True)<num(now,'prev_op',True)),
                shortfall=attempt(lambda:num(f,'liquid')<num(f,'due')))
            events=incidents[c,yr]
            for item,col in [('1.03','insolvent'),('2.04','trigger')]:
                flag=None
                if events and {r['complete'] for r in events}=={'1'}:
                    flag=item in {code for r in events for code in r['items'].split()}
                check(x,**{col:flag})
    for r in load('annual_checks'):
        b=outcomes[r['cik'],'FY',r['year']]
        check(b,acc=r['acc'],filed=r['filed'],url=r['url'])
        for f in ('op','prev_op','sales','prev_sales'):
            check(b,**{f:D(r[f])*D(r['scale'])})
    print('QA historical calls, outcomes, dates, sources:',len(data),len(outcomes),len(led),groups,SEEN)

if __name__=='__main__':main()
