"""Independent exact-rational replay of the written hypothesis, never the generated code."""
import csv
from itertools import islice
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
for name in ('inputs.sha256','annotation-inputs.sha256'):
    for line in (HERE/name).read_text().splitlines():
        digest,path=line.split('  ')
        assert sha256((HERE/path).read_bytes()).hexdigest()==digest


def read(path):
    with (HERE/path).open(encoding='utf-8-sig',newline='') as src:
        yield from csv.DictReader(src)


def write(path,rows):
    with (HERE/path).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def key(r):
    return r['id'],r['year']


def metrics(t,ft,miss,tn):
    def ratio(x,y):
        return round(100*x/y,6) if y else ''
    return dict(tp=t,fp=ft,fn=miss,tn=tn,accuracy=ratio(t+tn,t+ft+miss+tn),
                precision=ratio(t,t+ft),recall=ratio(t,t+miss),specificity=ratio(tn,tn+ft))


def gap(fy_r,fy_o,old_r,old_o,new_r,new_o,q3):
    # Compute margins directly in exact fractions, separately from the proposed inequality.
    a,b=fy_r-old_r,fy_o-old_o
    assert min(old_r,a,new_r,q3)>0 and new_r>q3
    trail=F(new_o+b,new_r+a)
    simulated=F(new_o+q3*F(b,a),new_r+q3)
    return trail,simulated,200*(trail-simulated)>1


assert gap(600,6,300,0,300,0,100)[2] is False
assert gap(600,6,300,0,300,0,99)[2] is True
assert gap(23557,4252,17914,3278,12066,345,2869)[2] is True
assert gap(78631,7608,59038,6651,25282,-7114,8063)[2] is True

inputs={(r['cik'],r['year'],r['period']):r for r in read('../../../../cycle-16/inputs.csv')}
printed={r['acc']:r for r in read('../../../../cycle-17/printed_sources.csv')}
history={key(r):r for r in read('../../../finance/comparison_year.csv')}
first={}
for k in sorted(history,key=lambda k:k[::-1]):
    first.setdefault(k[0],k)
us=list(islice(read('../../../ledger.csv'),781))
assert all(r['sample']=='US' for r in us)
assert len(us)==len({key(r) for r in us})==781
results=[]
for r in us:
    if r['pressure']!='1':
        continue
    y=r['year']
    cik=r['id']
    row={k:r[k] for k in ('id','name','year','decision','q3_url','base','pressure','actual','severe')}
    row['first_issuer']=int(first.get(cik)==key(r))
    results.append(row)
    if key(r) not in history:
        assert r['actual']==''
        row['unavailable']='No annual grade'
        continue
    original=history[key(r)]
    assert all(original[k]==r[k] for k in ('actual','severe','pressure','q3_url'))
    if original['unavailable']:
        row['unavailable']=original['unavailable']
        continue
    yr=str(int(y)-1)
    q,old,fy=inputs[cik,y,'Q3'],inputs[cik,yr,'Q3'],inputs[cik,yr,'FY']
    assert q['url']==r['q3_url'] and old['url']==original['old_q3_url'] and fy['url']==r['annual_url']
    if any(v['end']!=d for v,d in ((q,y+'-09-30'),(old,yr+'-09-30'),(fy,yr+'-12-31'))):
        row['unavailable']='Off-calendar'
        continue
    if len({q['tags'],q['ytd_tags'],q['prev_ytd_tags'],old['ytd_tags'],fy['tags']})!=1:
        row['unavailable']='Concept'
        continue
    corrected=printed.get(q['acc'],{}).get('sales_thousands','')
    sales=F(corrected)*1000 if corrected else F(q['sales'])
    fy_r,fy_o,old_r,old_o,new_r,new_o=[F(original[k]) for k in
           ('fy_sales','fy_op','nine_prior_sales','nine_prior_op','nine_sales','nine_op')]
    if sales!=F(r['raw_sales']) or not new_r>sales>0:
        row['unavailable']='Unverified Q3'
        continue
    trailing,stress,flag=gap(fy_r,fy_o,old_r,old_o,new_r,new_o,sales)
    nine=F(new_o,new_r)
    base=F(original['base_op'])/F(original['base_sales'])
    label=200*(trailing-base)>1
    assert int(label)==int(original['base_fall'])
    row.update(unavailable='',q3_sales_usd=str(sales),prior_q4_revenue_usd=str(fy_r-old_r),
               prior_q4_op_usd=str(fy_o-old_o),nine_revenue_usd=str(new_r),nine_op_usd=str(new_o),
               trailing_pct=round(100*float(trailing),7),simulated_pct=round(100*float(stress),7),
               label_base_drop=int(label),boundary=int(flag),nine=int(200*(trailing-nine)>1),
               repeat_q4=0,always=1)
assert len(results)==618
write('annotation.csv',results)
print('Coverage',Counter(r['unavailable'] for r in results))
usable=[r for r in results if not r['unavailable']]
panels={'all':usable,'first_issuer':[r for r in usable if r['first_issuer']]}
panels.update({year:[r for r in usable if r['year']==year] for year in sorted({r['year'] for r in usable})})
table=[]
for panel,rows in panels.items():
    for method,name in [('boundary','Q4 Replacement Boundary* v1'),('nine','Nine-month margin'),
                        ('repeat_q4','Repeat prior Q4 (never tag)'),('always','Always tag')]:
        tag=[r for r in rows if r[method]]
        tp=sum(r['label_base_drop'] for r in tag)
        fn=sum(r['label_base_drop'] for r in rows)-tp
        metric=metrics(tp,len(tag)-tp,fn,len(rows)-len(tag)-fn)
        table.append(dict(panel=panel,method=name,n=len(rows),tagged=len(tag),**metric,
                    better_than_boundary=sum(r[method]==r['label_base_drop']!=r['boundary'] for r in rows),
                    worse_than_boundary=sum(r[method]!=r['label_base_drop']==r['boundary'] for r in rows),
                    original_detections_in_tags=sum(int(r['actual']) for r in tag),
                    original_serious_in_tags=sum(int(r['severe']) for r in tag)))
write('annotation-summary.csv',table)
write('annotation-serious.csv',[r for r in results if r['severe']=='1'])
