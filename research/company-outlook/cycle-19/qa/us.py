"""Independent US forecast and observation audit from public, exposed CSVs only."""
from datetime import date
import csv, hashlib
from fractions import Fraction as F
from pathlib import Path
from collections import Counter, defaultdict
from statistics import median

P=Path(__file__).resolve().parents[1]
def rows(s):
    with (P/f'{s}.csv').open() as f: return list(csv.DictReader(f))
def key(r):return (r['cik'],r['year'])
def hk(r):return (r['horizon'],*key(r))
def mapped(source,k):
    data=rows(source)
    d={k(r):r for r in data}
    assert len(data)==len(d)
    return d
def close(a,b):
    return (a is None and b=='') or (a!=None and b!='' and abs(float(a)-float(b))<1e-8)
def num(r,k,unsigned=False):
    if r.get(k) in ('','conflict',None):raise ValueError
    n=F(r[k])
    if unsigned and n<0:raise ValueError
    return n
def opt(fn):
    try:return fn()
    except (ValueError,ZeroDivisionError,KeyError):return None
def yes(x):return '' if x is None else str(int(x))
def sales(q,stem=''):
    a,b=[num(q,z+stem+'sales',True) for z in ('','prev_')]
    if min(a,b)==0 or set(q[stem+'tags'].split()).isdisjoint(q['prev_'+stem+'tags'].split()):raise ValueError
    return a,b
def margin(q):
    a,b=sales(q)
    return 100*(num(q,'op')/a-num(q,'prev_op')/b)
def ratio(q,n,sign=False):
    s,t=sales(q,'ytd_')
    def amount(pre):
        return num(q,pre+n,not sign) if n!='net' else num(q,pre+'baddebt',True)-num(q,pre+'recover',True)
    return amount('')/s > amount('prev_')/t
def leverage(q):
    a,b=sales(q)
    fixed=num(q,'gross')-num(q,'op')
    projected=a*a/b
    return 100*(num(q,'gross')/a-fixed/projected-num(q,'op')/a)
def stock(q,p,n):
    a,b=sales(q,'ytd_')
    if num(p,'ytd_sales')!=b or not set(p['ytd_tags'].split()).intersection(q['prev_ytd_tags'].split(),q['ytd_tags'].split()):
        raise ValueError
    return num(q,n,True)/a>num(p,n,True)/b
def allowance(r):
    x=num(r,'allowance',True)
    return x/(x+num(r,'ar',True))
def compare(q,p,peers):
    raw={}
    for k,f in zip('wrate wrtyrate netwrite payments provision standardrate intrate absorption assetloss'.split(),
                   'baddebt warranty net pay ytd_bad standard interest drain badasset'.split(),strict=True):
        raw[k]=opt(lambda:ratio(q,f,f in ['ytd_bad','drain']))
    for k,f in [('crate','assetcur'),('arload','ar')]:
        raw[k]=opt(lambda:stock(q,p,f))
    raw['reserve']=opt(lambda: allowance(q)>allowance(p))
    raw['reestimate']=opt(lambda: num(q,'adjust')>0)
    raw['debtgap']=opt(lambda:num(q,'funds',True)-num(q,'debt',True)<0)
    raw['rentgap']=opt(lambda:num(q,'funds',True)-num(q,'debt',True)<num(q,'lease',True))
    raw['creditgap']=opt(lambda:num(q,'funds',True)-num(q,'debt',True)+num(q,'line',True)<0)
    raw['overhead']=opt(lambda:num(q,'sga',True)/sales(q)[0]>num(q,'prev_sga',True)/sales(q)[1])
    raw['gross']=opt(lambda:num(q,'gross')/sales(q)[0]<num(q,'prev_gross')/sales(q)[1])
    raw['salesdown']=opt(lambda:sales(q)[0]/sales(q)[1]<1)
    raw['fixed']=opt(lambda:leverage(q)<F(-1,2))
    raw['sectorcall']=None
    if len(peers)>1 and len(set([q['acc']]+[s['acc'] for s in peers]))==len(peers)+1 and q['cik'] not in {s['peer'] for s in peers}:
        raw['sectorcall']=opt(lambda:median(margin(t) for t in peers)<F(-1,2))
    for k in ['baddebt','warranty']:
        raw[k]=opt(lambda:num(q,k,True)>num(q,'prev_'+k,True))
    for k in ['unbilled','assetcur']:
        raw[k]=opt(lambda:num(q,k,True)>num(p,k,True))
    raw['remaining']=opt(lambda:num(q,'rpo',True)<num(p,'rpo',True))
    return {k:yes(v) for k,v in raw.items()}
def main():
    for lock in ['freeze','protocol','roster']:
        for line in (P/(lock+'.sha256')).read_text().splitlines():
            digest,name=line.split(maxsplit=1)
            assert hashlib.sha256((P/name).read_bytes()).hexdigest()==digest,name
    data=mapped('ledger',hk)
    calls=mapped('predictions',hk)
    cohort=mapped('roster',hk)
    old=mapped('../cycle-18/ledger',hk)
    inputs=mapped('inputs',key)
    assert data.keys()==calls.keys()==cohort.keys()==old.keys()
    peers=defaultdict(dict)
    for s in rows('sector_inputs'):
        a=peers[s['target'],s['origin']]
        assert s['peer'] not in a
        a[s['peer']]=s
        if s['accepted']:assert max(s['accepted'][:10],s['filed'])<=s['origin']+'-12-12'
    expected=Counter(q1=850,current=850,future=781,long=619)
    assert Counter(k[0] for k in data)==expected
    status=Counter()
    for k,r in data.items():
        h,c,y=k
        assert calls[k].items()<=r.items() and cohort[k].items()<=r.items()
        assert r['decision']==y+'-12-12' and max(r['filed'],r['accepted'][:10])<=r['decision']
        q,p=inputs[c,y],inputs.get((c,str(int(y)-1)),{})
        assert q['url']==r['url'] and q['accepted']==r['accepted'] and q['filed']==r['filed'] and r['q_acc']==q['acc']
        assert q['acc'].replace('-','') in q['url']
        assert p.get('url','')==r['prev_url'] and p.get('filed','')<r['filed']
        assert set(r['members'].split())==peers[c,y].keys()
        for f,b in compare(q,p,list(peers[c,y].values())).items():
            assert r[f]==b,(k,f,b,r[f])
            status['signals']+=1
        assert close(opt(lambda:leverage(q)),r['fixed_pp']) and close(opt(lambda:margin(q)),r['quarter_pp'])
        if r['q3own']:assert (margin(q)<F(-1,2))==bool(int(r['q3own']))
        for f in 'v6 v7 early stream q3own nineown annual frequency always never actual delta severe lower_op lower_net published turn stress2 stress5 stress10 cashflip shortfall op_failure fcf_failure q4 trigger insolvent'.split():
            assert r[f]==old[k][f],(k,f)
        now={a[9:]:v for a,v in r.items() if a.startswith('reported_')}
        if r['actual']:
            assert r['outcome_accepted'][:10]>r['decision'] and r['published']>r['decision']
            assert (date.fromisoformat(r['published'])-date.fromisoformat(r['decision'])).days==int(r['lead'])
            o,s,l,t=[num(now,k) for k in ('op','sales','prev_op','prev_sales')]
            assert min(s,t)>0 and r['actual']==yes(o/s+F(1,200)<l/t)
            assert r['severe']==yes(o<0<l and r['actual']=='1')
            assert close(100*(o/s-l/t),r['delta'])
            status['graded']+=1
        if h=='future':
            for f in ('op','net'):
                if r['lower_'+f]:assert r['lower_'+f]==yes(num(now,f)<num(now,'prev_'+f))
            for f,metric in [('op','turn'),('cfo','cashflip')]:
                if r[metric]:
                    assert num(now,'prev_'+f)>0 and r[metric]==yes(num(now,f)<0)
            for n in (2,5,10):
                if r['stress'+str(n)]:
                    assert r['stress'+str(n)]==yes(num(now,'prev_cfo')-num(now,'cfo') >= F(n,100)*num(now,'prev_sales'))
                    status['cash']+=1
    native=rows('../cycle-16/ledger')
    for r in rows('native'):
        h,f=r['horizon'],r['model']
        panel=[t for t in native if t['h']==h and t['actual'] and t[f]]
        assert list(map(int,[r[x] for x in ('attempts','graded','correct','negative')]))==[expected[h],len(panel),sum(t[f]==t['actual'] for t in panel),sum(t[f]=='down' for t in panel)]
        status['native']+=1
    for r in rows('collections'):
        q=inputs[key(r)]
        d=data[('future',*key(r))]
        for pre,b in [('','current'),('prev_','prior')]:
            amount=F(r[b])*F(r['usd_scale'])
            assert amount==num(q,pre+'baddebt') and num(r,pre+'sales')==num(q,pre+'ytd_sales')
            assert close(amount*10000/num(q,pre+'ytd_sales'),r['prior_bps' if pre else 'bps'])
        for f in ('q3','v6','wrate','severe','actual','netwrite','dollars','url','accepted'):
            assert r[f]==d[{'dollars':'baddebt','q3':'q3own'}.get(f,f)]
        status['notes']+=1
    print('PASS',dict(status))
if __name__=='__main__':main()
