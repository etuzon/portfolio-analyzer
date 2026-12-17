"""Independent reconstruction from exposed filing extracts, no model imports."""
from collections import Counter
from datetime import date
from fractions import Fraction as F
import csv
from pathlib import Path
from statistics import median

here=Path(__file__).resolve().parent
assert __debug__
def read(name):
    with (here/'..'/name).open() as f:
        return list(csv.DictReader(f))
def inp(r): return r['cik'],int(r['year']),r['period']
def idy(r): return r['cik'],int(r['year'])
def record(rows,key):
    d={key(r):r for r in rows}
    assert len(d)==len(rows)
    return d
inputs=record(read('inputs.csv'),inp)
later=record(read('later.csv'),inp)
v16=record([r for r in read('../cycle-16/calls.csv') if r['h']=='future'],idy)
ledger=record([r for r in read('ledger.csv') if r['horizon']=='future'],idy)
assert v16.keys()==ledger.keys()
def num(r,k):
    return F(r[k])
def pos(r,k):
    v=num(r,k)
    if v<0:raise ValueError
    return v
def total(r):
    c,n='current','noncurrent'
    if not r.get('total'):
        return pos(r,c)+pos(r,n)
    t=pos(r,'total')
    parts=[pos(r,k) for k in (c,n) if r.get(k)]
    if sum(parts)>t or len(parts)==2 and sum(parts)<t:raise ValueError
    return t
def dollars(r,p=''):
    x=num(r,p+'op'),num(r,p+'sales')
    if x[1]<=0:raise ValueError
    return x
def event(now,prior):
    return 200*(now[0]*prior[1]-prior[0]*now[1])< -now[1]*prior[1]
def roll(fy,first,prior):
    if fy[1]<=prior[1]:raise ValueError
    return tuple(a+b-c for a,b,c in zip(fy,first,prior))
def same(*specs):
    if not set.intersection(*(set(r[k+'tags'].split()) for r,k in specs)):
        raise ValueError
def direct(r,p=''):
    same((r,p),(r,'prev_'+p))
    return event(dollars(r,p),dollars(r,'prev_'+p))
def safe(func):
    try:return str(int(func()))
    except (ValueError,KeyError):return ''
rows=[];matched=[];stats=Counter()
methods='stream early q3own nineown annual v6 v7 frequency always never'.split()
for (c,y),base in v16.items():
    r=ledger[c,y]
    q,p,a,b=[inputs.get((c,i,k),{}) for i,k in ((y,'Q3'),(y-1,'Q3'),(y-1,'FY'),(y-2,'FY'))]
    out=later.get((c,y+1,'FY'),{})
    for d in q,p,a,b:
        if d:
            assert d['filed']<=d['cut']<=f'{y}-12-12' and d['accepted'][:10]<=d['cut']
            assert d['url'].split('/')[6]==str(int(c)) and d['acc'].replace('-','') in d['url']
    def stream():
        x,z=pos(q,'convert'),pos(q,'prev_convert')
        if x>total(a) or z>total(b):raise ValueError
        return x<z
    def early():
        same((q,'ytd_'),(q,'prev_ytd_'),(p,'ytd_'),(p,'prev_ytd_'),(a,''),(a,'prev_'),(b,''))
        if dollars(a,'prev_')!=dollars(b) or dollars(q,'prev_ytd_')!=dollars(p,'ytd_'):raise ValueError
        return event(roll(dollars(a),dollars(q,'ytd_'),dollars(p,'ytd_')),roll(dollars(b),dollars(p,'ytd_'),dollars(p,'prev_ytd_')))
    pred=safe(stream)
    assert r['stream']==pred,(c,y,pred,r['stream'])
    if not pred:continue
    assert r['printed']=='0'
    stats['issued']+=1
    checks=dict(stream=pred,early=safe(early),q3own=safe(lambda:direct(q)),nineown=safe(lambda:direct(q,'ytd_')),annual=safe(lambda:direct(a)),v6=str(int(base['v6']=='down')),v7=str(int(F(base['predG'])<-1 and F(base['predM'])<F('-0.5'))),frequency='0' if r['q3own'] else '',always='1',never='0')
    for k,v in checks.items():assert r[k]==v,(c,y,k,v,r[k])
    if not all(checks.values()):continue
    stats['paired']+=1
    if out:
        assert out['filed']<=out['cut'] and out['filed']>f'{y+1}-12-31' and out['accepted'][:10]<=out['cut']
    actual=safe(lambda:direct(out))
    assert actual==r['actual'],(c,y,out.get('url'),actual,r['actual'])
    if not actual:continue
    severe=actual=='1' and num(out,'prev_op')>0>num(out,'op')
    lead=(date.fromisoformat(out['filed'])-date(y,12,12)).days
    assert r['severe']==str(int(severe)) and str(lead)==r['lead']
    assert r['turn']==safe(lambda:num(out,'op')<0) if num(out,'prev_op')>0 else not r['turn']
    for limit in (2,5,10):
        assert r['stress'+str(limit)]==safe(lambda:100*(num(out,'prev_cfo')-num(out,'cfo'))>=limit*num(out,'prev_sales'))
    matched.append(dict(cik=c,year=y,name=base['name'],cluster=r['cluster'],actual=actual,severe=int(severe),days=lead,**checks))
print(len(v16),stats,len(matched))
main={r['method']:r for r in read('matched.csv') if r['horizon']=='future' and r['panel']=='stream'}
for k in methods:
    count=Counter(r[k]+r['actual'] for r in matched)
    lost=sum(r['severe'] for r in matched if r[k]=='0')
    t,p,f,n=(count[a] for a in ('11','10','01','00'))
    lead=[r['days'] for r in matched if r[k]==r['actual']=='1']
    row=dict(method=k,tp=t,fp=p,fn=f,tn=n,severe=lost,correct=t+n,median_days=median(lead) if lead else '')
    for key,value in row.items():
        assert str(value)==main[k][key],(key,value,main[k][key])
    rows.append(row)
def save(path,rows):
    with (here/path).open('w') as file:
        wr=csv.DictWriter(file,list(rows[0]),lineterminator='\n');wr.writeheader();wr.writerows(rows)
save('rebuild.csv',matched);save('recount.csv',rows)
for key in ['year','cluster']:
    for method in ['q3own','annual','never']:
        values=[]
        for group in sorted({r[key] for r in matched}):
            g=[r for r in matched if r[key]!=group]
            values.append(100*sum((r['stream']==r['actual'])-(r[method]==r['actual']) for r in g)/len(g))
        print(key,method,round(min(values),2),round(max(values),2))

# Independently check conditional comparisons after the scope objections.
notes=record(read('notes.csv'),idy)
scopes=record(read('locators.csv'),lambda r:r['url'])
assert len(scopes)==len(notes)==stats['issued']
def eligible(case,r):
    source=notes[idy(r)]
    klass=scopes[source['url']]['scope']
    if case=='mechanical':return True
    if case=='no_allison':return r['cik']!='0001411207'
    if case=='plus_runoff':return klass!='movement'
    if case=='explicit':return klass in ('opening','limited')
    if klass!='opening':return False
    if case=='whole':return True
    if num(source,'convert')==num(source,'prior'):return False
    if case=='distinct':return True
    assert case=='rechecked'
    return r['repeat']!='' and r['strict']=='1'
results=[]
for row in read('note_metrics.csv'):
    m=row['method']
    if m!='stream':continue
    g=[ledger[idy(r)] for r in matched if eligible(row['scope'],ledger[idy(r)])]
    t,p,f,n=(sum(r[m]+r['actual']==x for r in g) for x in ('11','10','01','00'))
    check=dict(n=len(g),tp=t,fp=p,fn=f,tn=n,correct=t+n,severe=sum(int(r['severe']) for r in g if r[m]=='0'))
    for k,v in check.items():assert int(row[k])==v,(k,v,row[k])
    results.append(dict(scope=row['scope'],**check))
save('scopes.csv',results)

# Independent check following QA's finding of residual storage-only growth.
# Direct readings of Transco's consolidated statements in USD thousands.
fy={2018:2059881,2019:2452742,2020:2504313,2021:2654800,2022:2909135}
q3={2019:645716,2020:625955,2021:665885}
nine={2018:1472321,2019:1832620,2020:1869014,2021:1940901}
trailing={y:fy[y-1]+nine[y]-nine[y-1] for y in q3}
def compare(actual,expected):
    assert abs(F(actual)-expected)<F(1,10**18)
for y in (2020,2021):
    r=ledger['0000099250',y]
    for k,a,b in [('out',fy[y+1],fy[y]),('q3',q3[y],q3[y-1]),
            ('annual',fy[y-1],fy[y-2]),('trend',trailing[y],trailing[y-1])]:
        compare(r['sales_'+k],F(100*(a-b),b))
linked={r['cluster'] for r in ledger.values() if r['printed']=='1'}
for file,skip in [('growth.csv',set()),('growth_excluding.csv',linked)]:
    paired=[r for r in ledger.values() if r['cluster'] not in skip and
            all(r[k] for k in 'partial_pct sales_out sales_q3 sales_trend sales_annual'.split())]
    for row in read(file):
        if row['horizon']!='future' or row['panel']!='partial':continue
        k=row['rule']
        def err(r):
            prediction=0 if k=='flat' else F(r['partial_pct' if k=='partial' else k])
            return abs(prediction-F(r['sales_out']))
        errors=[err(r) for r in paired]
        assert int(row['n'])==len(errors)
        compare(row['mae'],sum(errors)/len(errors))
        compare(row['median'],median(errors))
