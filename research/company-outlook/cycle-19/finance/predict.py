"""Only the exposed Israeli 31/03/2024 decision. No later files opened."""
from pathlib import Path
from decimal import Decimal as D
import csv, hashlib

root=Path(__file__).resolve().parent

def verify(lock):
    for line in (root/lock).read_text().splitlines():
        h,file=line.split('  ')
        assert hashlib.sha256((root/file).read_bytes()).hexdigest()==h,file

def read(file):
    with open(root/file,encoding='utf-8',newline='') as f:
        return [dict(r) for r in csv.DictReader(f)]

def save(name,rows):
    with open(root/name,'w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:format(v,'.8f') if isinstance(v,D) else v for k,v in row.items()})

def event(s,o,s0,o0):
    assert s>0 and s0>0
    return int((o*s0-o0*s)*200 < -s*s0)

def numeric(row):
    return {k:D(v) for k,v in row.items() if k not in ('key','issuer','units','source_ids','pdf_pages','source','page','description') and v}

def forecast(row):
    x=numeric(row)
    k=row['key']
    s,o=x['sales'],x['op']
    assert all(v.is_finite() for v in x.values())
    assert abs(x['parent']/x['shares']-x['dil_eps'])<D('.005')
    assert 0<=x['ecl']<=x['ar'] and 0<=x['prev_ecl']<=x['prev_ar']
    def rate(n):
        if n in x and 'prev_'+n in x:
            return int(x[n]*x['prev_ar']>x['prev_'+n]*x['ar'])
    def rise(n):
        if n in x and 'prev_'+n in x:
            return int(x[n]>x['prev_'+n])
    q1=None
    guides=None
    share_tax=x['net']/x['pretax']
    if k=='M':
        # m23 p 183 outbound shipping, pp 64, 92 guidance. m23 pp 153-154, m22 p165.
        assert x['gross90']==D('6.641')+x['ecl'] and x['prev_gross90']==D('9.870')+x['prev_ecl']
        assert x['ecl']==x['prev_ecl']+D('.677')-D('.083')+D('.020')
        assert x['q_op']==o-D('258.106') and x['pq_op']==x['prior_op']-D('316.630')
        drivers=[numeric(d) for d in read('drivers.csv')]
        assert sum(d['revenue_2023'] for d in drivers)==s
        assert sum(d['gross_profit_2023'] for d in drivers)==x['gp']
        gaps=[d['backlog_2023']-d['backlog_2022'] for d in drivers]
        sales=s+sum(gaps)
        operating=o+sum(g*d['gross_profit_2023']/d['revenue_2023'] for g,d in zip(gaps,drivers))-D('63.112')*sum(gaps)/s
        guides=s*D('1.06')
        q1=D('524.425')+sum(d['q1_backlog_2023']-d['q1_backlog_2022'] for d in drivers if 'q1_backlog_2023' in d)
    elif k=='D':
        # d23 pp 92, 177, 183. d23he p 185 fixes erroneous 2020 description.
        assert x['ar']==D('241.216')+x['ecl'] and x['prev_ar']==D('236.772')+x['prev_ecl']
        assert x['ecl']==x['prev_ecl']+D('1.006')-x['write']+D('0.082')
        guides=sales=(D('1951')+D('2031'))/2
        charge=D('3.8')
        operating=(D('163')+D('183'))/2-charge
        net=(D('99.1')+D('114.7'))/2-charge*share_tax
        eps=(D('3.52')+D('4.11'))/2-charge*share_tax/x['shares']
    elif k=='S':
        # s23 pp 226, 255, 262, 296, 319–320, 362–363, 386.
        assert x['ecl']==x['prev_ecl']-1-x['write']+2 and x['gross90']==26+3 and x['prev_gross90']==35+2
        serbia=D('169')*10/12
        price=(D('5303')-805)*D('.017')
        sales=s+price-serbia
        operating=(o-70)*(1-serbia/s)+D(45+55)/4-25
    else:
        raise ValueError(k)
    if k!='D':
        pretax=operating-o+x['pretax']
        assert pretax>0
        net=pretax*share_tax
        eps=(net-(x['net']-x['parent']))/x['shares']
    return dict(key=k,origin='2024-03-31',target='2024-12-31',units=row['units'],write=rise('write'),
                ecl_rate=rate('ecl'),over90_rate=rate('gross90'),warranty=rise('warranty'),current_unbilled=None,
                last_q=event(x['q_sales'],x['q_op'],x['pq_sales'],x['pq_op']),
                annual=event(s,o,x['prior_sales'],x['prior_op']),
                bridge=event(sales,operating,s,o),sales=sales,op=operating,margin_pp=100*operating/sales,
                net=net,dil_eps=eps,guide_sales=guides,q1_sales=q1)
if __name__=='__main__':
    verify('design.sha256')
    assert event(D(100),D('9.5'),D(100),D(10))==0 and event(D(100),D('9.49'),D(100),D(10))==1
    inputs=read('input.csv')
    assert [r['issuer'] for r in read('roster.csv')]==[r['issuer'] for r in inputs]
    rows=[forecast(r) for r in inputs]
    out='predictions.csv'
    if (root/out).exists():
        verify('freeze.sha256')
        assert [{k:format(v,'.8f') if isinstance(v,D) else str(v) if v is not None else '' for k,v in r.items()} for r in rows]==read(out)
        print('Locked predictions match on all fields')
    else:
        save(out,rows)
