from calls import *
from collections import Counter
a=read('inputs.csv')+read('later.csv')
f={(key(r),r['acc']):r for r in a}
idx={r['url']:r for r in f.values()}
names={r['cik']:r['name'] for r in read('ledger.csv')}
rows=[]
for r in read('annual_readings.csv'):
    b=idx[r['url']]
    for k in ['sales','prev_sales','op','prev_op']:assert D(b[k])==D(r[k])*D(r['scale'])
    rows.append(r|dict(cik=b['cik'],name=names[b['cik']],year=b['year'],filed=b['filed'],acc=b['acc']))
assert {r['url'] for r in rows}=={r['outcome'] for r in read('ledger.csv') if r['horizon']=='future' and r['actual'] and r['stream']}
save('annual_checks.csv',rows)
counts=Counter(r['acc'] for r in f.values())
checks=[]
for r in f.values():
    for p in ['','prev_']+(['ytd_','prev_ytd_'] if r['period']=='Q3' else []):
        def gap(a,b):return number(r,p+a,True)+number(r,p+b,True)-sales(r,p)
        v=optional(lambda:100*number(r,p+'op',True)/sales(r,p))
        checks.append(dict(cik=r['cik'],name=names[r['cik']],year=r['year'],period=r['period'],basis=p or 'current',filed=r['filed'],acc=r['acc'],owners=counts[r['acc']],
          sales=r[p+'sales'],op=r[p+'op'],op_pct=v,gross_gap=optional(lambda:gap('gross','cogs')),op_gap=optional(lambda:gap('op','expense')),url=r['url']))
save('statement_screen.csv',checks)
for k in ['gross_gap','op_gap']:
    vals=[x[k] for x in checks if x[k]!=''];print(k,len(vals),vals.count(0))
print(len(f),len(counts),len(checks),len(rows))
