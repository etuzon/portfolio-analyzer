"""Independent recomputation from the exposed historical financial evidence. No study imports."""
from collections import Counter, defaultdict
from csv import DictReader
from datetime import datetime, date
from decimal import Decimal as D, getcontext
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

getcontext().prec=42
here = Path(__file__).resolve().parents[1]
old = here.parent/'cycle-16'
NY=ZoneInfo('America/New_York')
threshold=D('-.5000000001')
class Missing(Exception):
    pass


def require(condition):
    if not condition:
        raise Missing


def read(name,base=here):
    with (base / (name+'.csv')).open(encoding='utf8') as f:
        return list(DictReader(f))


def amount(r,k):
    require(r and r.get(k) not in ('',None,'conflict'))
    x=D(r[k])
    require(x.is_finite())
    return x


def maybe(f):
    try:
        return f()
    except Missing:
        return None


def two(r,key='',prefix=''):
    s=prefix+'sales'
    t=prefix+'tags'
    a,b=amount(r,s),amount(r,'prev_'+s)
    require(a>0 and b>0 and set(r[t].split()) & set(r['prev_'+t].split()))
    if not key:
        return a,b
    p,o=amount(r,prefix+key),amount(r,'prev_'+prefix+key)
    return a,p,b,o


def change(r,key='op',prefix=''):
    s,p,b,o=two(r,key,prefix)
    return 100*(p/s-o/b)


def down(delta):
    return int(delta<threshold)


def document(r):
    y=int(r['year'])
    kind=r['period']
    end={'FY':'12-31','Q1':'03-31','Q3':'09-30'}[kind]
    assert r['end']==f'{y}-{end}'
    cut={'FY':f'{y+1}-06-30','Q1':f'{y}-06-30','Q3':f'{y}-12-12'}[kind]
    assert cut==r['cut']
    if r['problem']:
        assert not r['acc'] and not r['sales']
        return
    assert r['form']==('10-K' if kind=='FY' else '10-Q')
    assert r['end']<r['filed']<=cut
    stamp=datetime.fromisoformat(r['accepted']).astimezone(NY).date().isoformat()
    assert r['end']<stamp<=cut
    assert '/'+str(int(r['cik']))+'/'+r['acc'].replace('-','')+'/' in r['url']


def dataset(name):
    rows={}
    for r in read(name,old):
        document(r)
        key=(r['cik'],int(r['year']),r['period'])
        assert key not in rows
        rows[key]=r
    if name!='early':
        added=read(name+'_facts')
        for extra in added:
            key=(extra['cik'],int(extra['year']),extra['period'])
            item=rows[key]
            assert item['acc']==extra['acc'] and 'eps' not in item
            assert not (item.keys() & extra.keys())-{'year','cik','period','acc'}
            item.update(extra)
        print(name,len(rows),'extra rows',len(added))
    return rows


def events(name,shift):
    d={}
    for r in read(name+'_events'):
        y=int(r['year'])
        assert r['begin_exclusive']==f'{y+shift-1}-12-31'
        assert r['cut']==(f'{y+1}-12-31' if shift else f'{y}-12-12')
        if r['items']:
            stamp=datetime.fromisoformat(r['accepted']).astimezone(NY).date().isoformat()
            assert r['filed']<=r['cut'] and r['begin_exclusive']<stamp<=r['cut']
            assert r['acc'].replace('-','') in r['url']
        s=d.setdefault((r['cik'],y),set() if r['complete']=='1' else None)
        if s is not None:
            s.update(r['items'].split())
    return d


def locate(h,c,y):
    return c,y+dict(q1=1,current=0,future=1,long=2)[h],('Q1' if h=='q1' else 'FY')


def aligned(*series):
    require(set.intersection(*(set(r[p+'tags'].split()) for r,p in series)))


def trend(h,q,prior,annual,k):
    if h=='q1':
        return two(q,k,'ytd_')
    sales,a,old,b=two(q,k,'ytd_')
    windows=[(q,'ytd_'),(q,'prev_ytd_'),(prior,'ytd_')]
    if h=='current':
        aligned(*windows,(annual,''))
        s,p=amount(annual,'sales'),amount(annual,k)
        require(s>old)
        require((old,b)==(amount(prior,'ytd_sales'),amount(prior,'ytd_'+k)))
        return s-old+sales,p-b+a,s,p
    s,p,t,u=two(prior,k,'ytd_')
    require((old,b)==(s,p))
    windows.append((prior,'prev_ytd_'))
    aligned(*windows)
    if h=='long':
        return sales,a,t,u
    fs,fp,bs,bp=two(annual,k)
    older=origins[q['cik'],int(q['year'])-2,'FY']
    aligned(*windows,(annual,''),(annual,'prev_'),(older,''))
    require((bs,bp)==(amount(older,'sales'),amount(older,k)))
    require(fs>s and bs>t)
    return fs-s+sales,fp-p+a,bs-t+s,bp-u+p


def forecast(h,q,prior,annual,k):
    s,p,t,u=trend(h,q,prior,annual,k)
    return 100*(p/s-u/t)/(2 if h=='long' else 1)


def residual(q,prior,f,actual):
    s,p,t,u=two(q,'op','ytd_')
    x,y,w,z=two(actual,'op')
    aligned((actual,''),(actual,'prev_'),(f,''),(q,'ytd_'),(q,'prev_ytd_'),(prior,'ytd_'))
    require((w,z)==(amount(f,'sales'),amount(f,'op')))
    require((t,u)==(amount(prior,'ytd_sales'),amount(prior,'ytd_op')))
    require(x>s and w>t)
    return down(100*((y-p)/(x-s)-(z-u)/(w-t)))


def ratio(x,y):
    require(y>0)
    return x/y


def sign(value):
    return int(value)


def cashflow(r,prefix=''):
    cap=amount(r,prefix+'ppe')
    require(cap>=0)
    return amount(r,prefix+'cfo')-cap


def stock(q,t,n,den='sales',reverse=False):
    current=amount(q,n)
    before=amount(t,n)
    require(current>=0 and before>=0)
    if den:
        ds=amount(q,den)
        dt=amount(t,den)
        if den=='sales':
            aligned((q,''),(q,'prev_'),(t,''))
            require(two(q)[1]==dt)
        current=ratio(current,ds)
        before=ratio(before,dt)
    return sign(current<before if reverse else current>before)


def measure(q,prior,annual,items):
    def v(k):
        return amount(q,'ytd_'+k)
    def v0(k):
        return amount(q,'prev_ytd_'+k)
    def wc(x):
        return amount(x,'inventory')+amount(x,'ar')-amount(x,'ap')
    def wc_flag():
        aligned((q,''),(q,'prev_'),(prior,''))
        require(two(q)[1]==amount(prior,'sales'))
        return sign(ratio(wc(q),amount(q,'sales'))>ratio(wc(prior),amount(prior,'sales')))
    def cover():
        require(v('interest')>0)
        return sign(v('op')<v('interest'))
    def flow(k):
        if k in ('sbc','interest'):
            require(min(v(k),v0(k))>=0)
        return sign(change(q,k,'ytd_')>0)
    def recurring():
        a,b=v('restruct'),v0('restruct')
        return sign(a>0 and b>0)
    def profit_warning():
        s,p,t,u=two(q,'op','ytd_')
        return sign(p<u)
    def fcf():
        s,t=two(q,prefix='ytd_')
        return sign(cashflow(q,'ytd_')/s<cashflow(q,'prev_ytd_')/t)
    def raw(k):
        for tag in (k,k+'_net'):
            answer=maybe(lambda: stock(q,prior,tag))
            if answer is not None:
                return answer
        return None
    out={'q3own':lambda: down(change(q)), 'annual':lambda:down(change(annual)),
         'nineown':lambda:down(change(q,prefix='ytd_')), 'stockup':lambda:stock(q,prior,'inventory',''),
         'raw':lambda:raw('raw'),'wip':lambda:raw('wip'),'finished':lambda:raw('finished'),
         'ar':lambda:stock(q,prior,'ar'), 'reserve':lambda:stock(q,prior,'allowance','ar'),
         'working':wc_flag, 'prepay':lambda:stock(q,prior,'orders','',True),
         'rpo':lambda:stock(q,prior,'rpo','sales',True),
         'advances':lambda:stock(q,prior,'adv','sales',True),
         'bad':lambda:flow('bad'),'interest':lambda:flow('interest'),'sbc':lambda:flow('sbc'),
         'cash':lambda:sign(change(q,'cfo','ytd_')<0), 'fcf':fcf,
         'gross9':lambda:sign(change(q,'gross','ytd_')<0), 'net9':lambda:sign(change(q,'net','ytd_')<0),
         'op9':profit_warning, 'sales9':lambda:sign(v('sales')<v0('sales')),
         'recurring':recurring,'cover':cover,
         'accrual':lambda:sign(v('cfo')<v('net')),
         'maturity':lambda:sign(amount(annual,'maturity')>amount(q,'funds'))}
    values={k:maybe(f) for k,f in out.items()}
    for k,code in [('auditor','4.01'),('reliance','4.02'),('exitcost','2.05'),('impairment','2.06')]:
        values[k]=None if items is None else int(code in items)
    return values


def prepare():
    global origins,final,early,trigger,late
    origins,final,early=[dataset(x) for x in ['inputs','later','early']]
    trigger,late=events('inputs',0),events('later',1)


def calibrate():
    seen=set()
    groups=defaultdict(list)
    for r in read('roster',here.parent/'cycle-14'):
        c,y=r['cik'],int(r['year'])
        if not 2012<=y<=2017:
            continue
        seen.update([c,*r['peers'].split()])
        bit=maybe(lambda:down(change(origins[c,y,'Q3'])))
        for h in ['q1','current','future','long']:
            real=maybe(lambda:down(change(early.get(locate(h,c,y)))))
            if bit is not None and real is not None:
                groups[h,bit].append(real)
    for r in read('training'):
        g=groups[r['horizon'],int(r['q3own'])]
        assert (len(g),sum(g))==(int(r['n']),int(r['declines'])),(r,len(g),sum(g))
    return seen,{k:int(2*sum(g)>len(g)) if 2*sum(g)!=len(g) else None for k,g in groups.items()}


def main():
    assert down(D('-.50'))==down(threshold)==0 and down(D('-.500000001'))==1
    assert maybe(lambda:amount({'v':'conflict'},'v')) is None
    assert maybe(lambda:amount({'v':'NaN'},'v')) is None
    assert maybe(lambda:ratio(1,0)) is None
    prepare()
    seen,baseline=calibrate()
    sources={(r['h'],r['cik'],int(r['year'])):r for r in read('calls',old) if r['h']!='q4'}
    signals={(r['cik'],int(r['year'])):r for r in read('signals',old)}
    errors=defaultdict(list)
    counts=Counter()
    for r,p in zip(read('ledger'),read('predictions'),strict=True):
        assert all(r[k]==v for k,v in p.items())
        h,c,y=r['horizon'],r['cik'],int(r['year'])
        ref=sources.pop((h,c,y))
        q=origins[c,y,'Q3']
        prior=origins[c,y-1,'Q3']
        annual=origins[c,y-1,'FY']
        outcome=final[locate(h,c,y)]
        assert q['cut']==f'{y}-12-12' and prior['cut']<q['cut'] and annual['cut']<q['cut']
        assert outcome['cut']>q['cut'] and outcome['end']>q['cut']
        assert ref['peers']==r['members'] and ref['source']==r['url']
        def check(k,val):
            counts[k]+=1
            expected=None if val=='' or val is None else D(val)
            actual=None if r[k]=='' else D(r[k])
            if actual!=expected and (None in [expected,actual] or abs(actual-expected)>D('1e-9')):
                errors[k].append((h,c,y,str(expected),str(actual)))
        check('fresh',int(not ({c,*r['members'].split()} & seen)))
        measured=measure(q,prior,annual,trigger[c,y])
        for k,v in measured.items():
            check(k,v)
        for k,v in signals[c,y].items():
            if k not in ['year','cik','q3own']:
                check(k,v)
        check('peerop',maybe(lambda:sign(median(change(origins[peer,y,'Q3']) for peer in r['members'].split())<0)))
        check('frequency',baseline.get((h,measured['q3own'])))
        check('v6',int(ref['v6']=='down'))
        check('q3peer',int(ref['q3']=='down'))
        estimate=maybe(lambda:forecast(h,q,prior,annual,'op'))
        check('forecast_delta',estimate)
        check('early',None if estimate is None else down(estimate))
        real=maybe(lambda:change(outcome))
        check('delta',real)
        check('actual',None if real is None else down(real))
        check('severe',None if real is None else int(down(real) and amount(outcome,'op')<0<amount(outcome,'prev_op')))
        if h=='current':
            check('q4',maybe(lambda:residual(q,prior,annual,outcome)))
        if h=='future':
            for field in ('op','net','cfo'):
                check('lower_'+field,maybe(lambda:sign(amount(outcome,field)<amount(outcome,'prev_'+field))))
            check('lower_fcf',maybe(lambda:sign(cashflow(outcome)<cashflow(outcome,'prev_'))))
            check('op_loss',maybe(lambda:sign(amount(outcome,'op')<0)))
            check('shortfall',maybe(lambda:sign(amount(outcome,'liquid')<amount(outcome,'due'))))
            check('distress',None if late[c,y] is None else sign(bool({'1.03','2.04'} & late[c,y])))
        if h=='long':
            first=final[c,y+1,'FY']
            for k,func in [('op',lambda z:amount(z,'op')),('fcf',cashflow)]:
                check(k+'_failure',maybe(lambda:sign(min(func(first),func(outcome))<=0)))
        for key,doc in [('q3',q),('annual',annual),('out',outcome)]:
            check('opmargin_'+key,maybe(lambda:change(doc)))
            check('netmargin_'+key,maybe(lambda:change(doc,'net')))
            check('sales_'+key,maybe(lambda:100*(two(doc)[0]/two(doc)[1]-1)))
            for code in ('eps','op','net'):
                check(code+'_'+key,maybe(lambda:two(doc,code)[1]-two(doc,code)[3]))
        check('eps_trend',maybe(lambda:two(q,'eps','ytd_')[1]-two(q,'eps','ytd_')[3]))
        check('v7',int(D(ref['predG'])<D('-1.0000000001') and D(ref['predM'])<threshold))
        check('never',0)
        check('always',1)
        for key,func in [('op',lambda z:amount(z,'op')),('fcf',cashflow)]:
            check(key+'_last',maybe(lambda:sign(func(annual)<=0)))
            check(key+'_both',maybe(lambda:sign(min(func(annual),func(origins[c,y-2,'FY']))<=0)))
        for code in ('net','op','sales'):
            def calc():
                s,p,t,u=trend(h,q,prior,annual,code)
                if code=='sales':
                    return 100*((s/t).sqrt()-1) if h=='long' else 100*(s/t-1)
                return (p-u)/(2 if h=='long' else 1)
            check(code+'_trend',maybe(calc))
        check('opmargin_trend',estimate)
        check('netmargin_trend',maybe(lambda:forecast(h,q,prior,annual,'net')))
    assert not sources
    print(sum(counts.values()),'field checks',len(counts),'fields')
    for k,v in errors.items():
        print(k,len(v),v[:1])
    assert not errors

if __name__=='__main__':
    main()
