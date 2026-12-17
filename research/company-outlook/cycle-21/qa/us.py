"""Independent historical checks using only the exposed US records."""
from collections import Counter, defaultdict
from statistics import median
from common import STUDY, HERE, numeric, event, decline, rows, verify, render, retain, metrics

C = {n:STUDY.parent/f'cycle-{n}' for n in range(16,21)}
def get(n,name):
    return rows(C[n]/(name+'.csv'))


def key(r):
    return r.get('cik',r.get('id')),int(r['year'])


def num(v):
    x=numeric(v)
    return int(x) if x is not None else None


def readkey(n,name,period=None,future=False):
    out={}
    for r in get(n,name):
        if period is not None and r['period']!=period: continue
        if future and r.get('horizon',r.get('h'))!='future':continue
        k=key(r)
        assert k not in out
        out[k]=r
    return out


def match(ref, values):
    for k,x in values.items():
        if x is not None and x not in (0,1):
            assert abs(numeric(ref[k])-x)<1e-8,(key(ref),k,x,ref[k])
        else:
            assert x==numeric(ref[k]),(key(ref),k,x,ref[k])


def form(r):
    vals = [numeric(r.get(k)) for k in ('op','sales','prev_op','prev_sales')]
    if not set(r.get('tags','').split()).intersection(r.get('prev_tags','').split()):
        vals[1]=vals[3]=None
    return vals


def check(r):
    a,b,p=event(*form(r))
    op,sales,prev_op,prev_sales=form(r)
    rate=100*(sales/prev_sales-1) if (sales or 0)>0 and (prev_sales or 0)>0 else None
    level=100*op/sales if op is not None and (sales or 0)>0 else None
    return a,p,rate,level


def fill_printed(r,fixed):
    info=fixed.get(r['acc'])
    if info:
        assert info['url']==r['url']
        for k in ('sales','prev_sales'):
            if numeric(r[k]) is not None:
                r[k]=int(info[k+'_thousands'])*1000
    return r


def build():
    verify(HERE/'us.sha256')
    old = readkey(16,'ledger',future=True)
    q1 = readkey(16,'inputs','Q1')
    q2 = readkey(20,'us_june_input')
    q3 = readkey(19,'inputs')
    printed = {r['acc']:r for r in get(17,'printed_sources')}
    peers = defaultdict(list)
    for r in get(19,'sector_inputs'):
        peers[r['target'],int(r['origin'])].append(r)
    c18 = readkey(18,'ledger',future=True)
    c19 = readkey(19,'ledger',future=True)
    c20 = readkey(20,'calls_us')
    later = readkey(18,'later','FY')
    assert old.keys()==c18.keys()==c19.keys()==c20.keys()==q2.keys() and len(old)==781
    native = {r['model']:r for r in get(19,'native') if r['horizon']=='future'}
    for m,t in native.items():
        cases = [r for r in old.values() if r[m] and r['actual']]
        assert len(cases)==int(t['graded'])==500
        assert sum(r[m]==r['actual'] for r in cases)==int(t['correct'])
        assert sum(r[m]=='down' for r in cases)==int(t['negative'])
    results=[]
    for idx, row in old.items():
        c,y=idx
        origin = str(y)+'-12-12'
        t=c19[idx]
        z=c20[idx]
        source=[fill_printed(q1[idx],printed),q2[idx],q3[idx]]
        if c in {'0000099250','0000110019'}:
            source[1]['sales']=''
        q = [check(r) for r in source]
        for j,(warning,pp,sales,level) in enumerate(q,1):
            if pp is not None:
                v=source[j-1]
                assert v['filed']<=origin and v['accepted'][:10]<=origin
            name = 'q'+str(j)
            match(z,{name+'_pp':pp,name+'_sales':sales,name+'_margin':level})
        members=peers[idx]
        assert len(members)>=2 and row['peers'].split()==[r['peer'] for r in members]
        assert len({c,*row['peers'].split()})==len(members)+1
        pm=ps=None
        if all(check(r)[0] is not None for r in members) and len({r['acc'] for r in members+[q3[idx]]})==len(members)+1:
            assert all(r['filed']<=origin and r['accepted'][:10]<=origin for r in members)
            pm=median(check(r)[1] for r in members)
            ps=median(check(r)[2] for r in members)
        sector=decline(pm)
        latest=q[2][0] if c18[idx]['q3own'] else None
        v6=int(row['v6']=='down')
        v7=int(row['v7']=='down')
        assert row['v6'] and row['v7']
        incumbent = (int(v6 or latest or sector==1) if latest is not None else None)
        recovery = [pp is not None and pp>=0 and gr>=0 and level>0 for _,pp,gr,level in q]
        earlier = any(x[0] for x in q[:2])
        votes = [x[0] for x in q]
        repeat = None if None in votes else int(sum(votes)>=2)
        probe = {k:None for k in ('isolated','safe','durable','memory','rescue','demand')}
        if incumbent is not None:
            isolated=v6 or latest
            probe.update(isolated=isolated,safe=int(incumbent and not all(recovery)),
                         durable=int(incumbent and not all(recovery[1:])),
                         memory=int(incumbent or earlier),
                         rescue=int((incumbent and not all(recovery)) or (earlier and 2*q[2][3]<=1)),
                         demand=int(isolated or (sector==1 and ps<0)))
        out=dict(id=c,year=y,name=row['name'],sector=row['sic'],group=z['group'],decision=origin,
                 v6=v6,v7=v7,q3=latest,peer=sector,base=incumbent,repeat=repeat,**probe)
        match(t,dict(v6=v6,v7=v7,q3own=latest,sectorcall=sector))
        for k in ('early','stream','annual','nine','wrate','logit','industry','tree','never','always'):
            out[k]=num(z[k])
            if k not in ('logit','industry','tree'):
                assert out[k]==num(t['nineown' if k=='nine' else k])
        match(z,{k:v for k,v in out.items() if k not in ('id','year','name','sector','group','decision')})
        assert repeat==num(z['central'])
        assert ''.join('?' if x is None else str(x) for x in votes)==z['path']
        annual=later.get((c,y+1))
        if annual:
            fill_printed(annual,printed)
            assert annual['accepted'][:10]<=annual['cut'] and annual['filed']<=annual['cut']
            assert annual['end']==f'{y+1}-12-31' and annual['url']==t['outcome']
        actual,severe,delta=event(*form(annual or {}))
        match(t,dict(actual=actual,severe=severe,delta=delta))
        out.update(actual=actual,severe=severe,delta=delta,published=(annual or {}).get('filed'))
        results.append(out)
    return results


if __name__=='__main__':
    scores = build()
    graded = [r for r in scores if r['base'] is not None and r['actual'] is not None]
    errors = [r for r in graded if (r['base'] and not r['actual']) or (not r['base'] and r['severe'])]
    assert len(graded)==665 and len(errors)==317
    assert len({r['id'] for r in graded})==317 and len({r['group'] for r in graded})==61
    methods = 'base memory safe durable isolated demand rescue repeat v6 v7 early stream wrate q3 nine annual peer logit industry tree never always'.split()
    table = [metrics(scores,k,'base') for k in methods]
    assert tuple(table[0][k] for k in ['issued','n','tp','tn','fp','fn','severe','severe_hits'])==(749,665,204,91,312,58,53,48)
    assert tuple(table[1][k] for k in ['n','tp','tn','fp','fn','severe_hits','severe_lost'])==(665,230,40,363,32,51,0)
    print('US base',table[0])
    print('US reminder',table[1])
    print('Severe misses',[(r['id'],r['name'],r['year'],r['memory']) for r in errors if r['severe']])
    print('Errors',len(errors),'unique issuers',len({r['id'] for r in errors}),'industry codes',len({r['sector'] for r in errors}))
    print('Native FY+1 benchmark rechecked separately on 500 historical comparisons.')
    retain('us_baselines.csv',render(table))
    retain('us_errors.csv',render(errors))
