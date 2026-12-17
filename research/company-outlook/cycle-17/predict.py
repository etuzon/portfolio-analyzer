"""Cycle 17 historical predictors. No test outcomes are read by this module."""
from collections import Counter,defaultdict
from statistics import median
from extra import D, OLD, OUT, ROOT, read, save, verify
from model import Missing, need, number as num, sales, stock, same, change, side, label, H, FLAGS, BANDS

CORE='q3own nineown annual v6 v7 q3peer never always early frequency'.split()
NEW='stockup raw wip finished ar reserve working prepay rpo advances bad interest sbc cash fcf gross9 net9 op9 sales9 recurring cover accrual maturity auditor reliance exitcost impairment peerop'.split()
ALL=CORE+FLAGS+NEW
GROW=['sales','opmargin','netmargin','op','net','eps']
def optional(fn):
    try:
        v=fn()
        return int(v) if type(v)==bool else v
    except Missing:return ''
def drop(pp):return int(side(pp,BANDS[1])<0)
def detail(name):
    extras={r['acc']:r for r in read(OUT/(name+'_facts.csv'))}
    return {(r['cik'],r['period'],int(r['year'])):r|extras.get(r['acc'],{}) for r in read(OLD/(name+'.csv'))}
def event_map(name):
    ev=defaultdict(list)
    for r in read(OUT/(name+'_events.csv')):ev[r['cik'],int(r['year'])].append(r)
    return ev
def has(ev,*items):
    need(ev and all(q['complete']=='1' for q in ev),'incomplete_history')
    return any(set(items) & set(q['items'].split()) for q in ev)
def members(r):return {r['cik'],*r['peers'].split()}

def train(book):
    old={(r['cik'],r['period'],int(r['year'])):r for r in read(OLD/'early.csv')}
    cells=defaultdict(Counter)
    used=set()
    for r in read('../cycle-14/roster.csv'):
        c,y=r['cik'],int(r['year'])
        if y>2017:continue
        used.update(members(r))
        q=optional(lambda:drop(100*change(book[c,'Q3',y],'op')))
        for h,(p,d,_) in H.items():
            b=old[c,p,y+d]
            assert b['cut']<='2020-06-30'
            observed=optional(lambda:drop(100*change(b,'op')))
            if q!='' and observed!='':cells[h,q][observed]+=1
    out=[]
    result={}
    for h in H:
        for q in [0,1]:
            a,b=cells[h,q][0],cells[h,q][1]
            flag=int(a<b) if a!=b else ''
            result[h,q]=flag
            out.append(dict(horizon=h,q3own=q,n=a+b,declines=b,decision=flag))
    save('training.csv',out)
    return used,result

def warn(q,old,a,events,peers):
    def comparable():
        same((q,''),(q,'prev_'),(old,''))
        need(sales(q,'prev_')==sales(old),'prior sales')
    def pressure(k,lower=False):
        comparable()
        if k in ['raw','wip','finished']:
            if any(row[k]=='' for row in [q,old]):
                need(all(row[k]!='conflict' for row in [q,old]),'conflict')
                k+='_net'
        def amount(b):
            if k=='working':return stock(b,'ar')+stock(b,'inventory')-stock(b,'ap')
            return stock(b,k)
        d=amount(q)*sales(old)-amount(old)*sales(q)
        return d<0 if lower else d>0
    def reserve(b):
        return stock(b,'allowance')/num(b,'ar',positive=True)
    def cash(b,p):
        return num(b,p+'cfo')-stock(b,'ppe',p)
    def trend(k):
        same((q,'ytd_'),(q,'prev_ytd_'))
        def rate(p):
            x=cash(q,p) if k=='fcf' else num(q,p+k,unsigned=k in ['sbc','interest'])
            return x/sales(q,p)
        return rate('ytd_')-rate('prev_ytd_')
    def positive_both():
        v=[num(q,p+'ytd_restruct') for p in ['','prev_']]
        return min(v)>0
    checks=[lambda:stock(q,'inventory')>stock(old,'inventory'),lambda:pressure('raw'),lambda:pressure('wip'),
            lambda:pressure('finished'),lambda:pressure('ar'),lambda:reserve(q)>reserve(old),
            lambda:pressure('working'),lambda:stock(q,'orders')<stock(old,'orders'),lambda:pressure('rpo',True),
            lambda:pressure('adv',True),lambda:trend('bad')>0,lambda:trend('interest')>0,lambda:trend('sbc')>0,
            lambda:trend('cfo')<0,lambda:trend('fcf')<0,lambda:trend('gross')<0,lambda:trend('net')<0,
            lambda:basic(q,'ytd_','op')<0,lambda:basic(q,'ytd_','sales')<0,positive_both,
            lambda:num(q,'ytd_op')<num(q,'ytd_interest',positive=True),
            lambda:num(q,'ytd_cfo')<num(q,'ytd_net'),lambda:stock(a,'maturity')>stock(q,'funds'),
            lambda:has(events,'4.01'),lambda:has(events,'4.02'),lambda:has(events,'2.05'),lambda:has(events,'2.06'),
            lambda:median(change(p,'op') for p in peers)<0]
    return dict(zip(NEW,map(optional,checks),strict=True))

def value(r,k,p=''):
    return sales(r,p) if k=='sales' else num(r,p+k)
def diff(k,now,then):
    a,b=now[0],then[0]
    need(a>0 and b>0,'nonpositive sales')
    if k=='sales':return 100*(a/b-1)
    if k.endswith('margin'):return 100*(now[1]/a-then[1]/b)
    return now[1]-then[1]
def pair(r,p,k):
    return (sales(r,p),value(r,k.removesuffix('margin'),p))
def basic(r,p,k):
    same((r,p),(r,'prev_'+p))
    return diff(k,pair(r,p,k),pair(r,'prev_'+p,k))
def minus(a,b):
    v=(a[0]-b[0],a[1]-b[1])
    need(v[0]>0,'invalid residual')
    return v
def plus(a,b):return (a[0]+b[0],a[1]+b[1])

def estimate(h,k,q,old,a,b):
    if h=='q1':return basic(q,'ytd_',k)
    need(k!='eps','non-additive EPS')
    same((q,'prev_ytd_'),(old,'ytd_'),(q,'ytd_'))
    current,prior=pair(q,'ytd_',k),pair(old,'ytd_',k)
    need(pair(q,'prev_ytd_',k)==prior,'9M recast')
    if h=='long':
        same((old,'prev_ytd_'),(old,'ytd_'),(q,'ytd_'),(q,'prev_ytd_'))
        first=pair(old,'prev_ytd_',k)
        return 100*((current[0]/first[0]).sqrt()-1) if k=='sales' else diff(k,current,first)/2
    same((a,''),(q,'ytd_'),(q,'prev_ytd_'),(old,'ytd_'))
    annual=pair(a,'',k)
    trailing=plus(minus(annual,prior),current)
    if h=='current':return diff(k,trailing,annual)
    assert h=='future'
    same((a,''),(a,'prev_'),(b,''),(old,'prev_ytd_'),(old,'ytd_'),(q,'ytd_'),(q,'prev_ytd_'))
    previous=pair(b,'',k)
    need(pair(a,'prev_',k)==previous,'FY recast')
    previous_trailing=plus(minus(previous,pair(old,'prev_ytd_',k)),prior)
    return diff(k,trailing,previous_trailing)

def build():
    verify('protocol.sha256')
    b=detail('inputs')
    events=event_map('inputs')
    trained,freq=train(b)
    old_flags={(x['cik'],int(x['year'])):x for x in read(OLD/'signals.csv')}
    out=[]
    for t in read(OLD/'calls.csv'):
        c,y,h=t['cik'],int(t['year']),t['h']
        if h not in H:continue
        q,old,a,prev=b[c,'Q3',y],b[c,'Q3',y-1],b[c,'FY',y-1],b[c,'FY',y-2]
        peers=[b[j,'Q3',y] for j in t['peers'].split()]
        for row in [q,old,a,prev,*peers]:
            assert row['cut']<=f'{y}-12-12'
            assert row['problem'] or row['filed']<=row['cut']
        s=old_flags[c,y]
        q3=optional(lambda:drop(basic(q,'','opmargin')))
        assert str(q3)==s['q3own']
        pp=optional(lambda:estimate(h,'opmargin',q,old,a,prev))
        v7=label(D(t['predG']),D(t['predM']))
        info=dict(horizon=h,year=y,cik=c,name=t['name'],sector=t['sic'],members=t['peers'],disjoint=t['disjoint'],
                  fresh=int(not (members(t)&trained)),url=q['url'],base_url=a['url'],prev_url=old['url'],
                  fallback=t['fallback'],forecast_delta=pp)
        controls=dict(q3own=q3,nineown=optional(lambda:drop(basic(q,'ytd_','opmargin'))),
                      annual=optional(lambda:drop(basic(a,'','opmargin'))),
                      v6=int(t['v6']=='down'),v7=int(v7=='down'),q3peer=int(t['q3']=='down'),
                      never=0,always=1,early=drop(pp) if pp!='' else '',frequency=freq.get((h,q3),''))
        flags={k:int(s[k]) if s[k] else '' for k in FLAGS}
        flags.update(warn(q,old,a,events[c,y],peers))
        risk={}
        for k in ['op','fcf']:
            def level(r):
                return num(r,'op') if k=='op' else num(r,'cfo')-stock(r,'ppe')
            risk[k+'_last']=optional(lambda:level(a)<=0)
            risk[k+'_both']=optional(lambda:min(level(a),level(prev))<=0)
        g={}
        for k in GROW:
            g[k+'_q3']=optional(lambda:basic(q,'',k))
            g[k+'_annual']=optional(lambda:basic(a,'',k))
            g[k+'_trend']=optional(lambda:basic(q,'ytd_',k) if k=='eps' else estimate(h,k,q,old,a,prev))
        out.append(info|controls|flags|risk|g)
    assert len(out)==3100
    save('predictions.csv',out)
    print(len(out),'historical rows,',len(ALL),'independent methods')
if __name__=='__main__':build()
