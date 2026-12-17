from fetch import *
from math import isclose
from statistics import mean
assert hashlib.sha256(Path('protocol.md').read_bytes()).hexdigest()==Path('protocol.sha256').read_text().split()[0]
allrows=read('windows.csv')
assert len(allrows)==len(set((r['id'],r['year']) for r in allrows))==182
assert sum(bool(r['net'])for r in allrows)==124
a=[r for r in allrows if r['pressure'] and r['net']]
assert len(a)==100 and len({x['id']for x in a})==82
assert [r['id'] for r in allrows if r['economic_switch']=='1' and not r['net']]==['600258','600702']
for r in allrows+read('benchmark.csv'):
 if not r['why']:assert float(r['stress'])<float(r['net'])<float(r['gross'])
 else:assert not r['net']
for i,p,z,c,q in [('600559',55.39,23.35,.30,2.5),('600809',87.27,375.29,.9,1)]:
 r=next(v for v in a if v['economic_switch']=='1' and v['id']==i)
 assert isclose(float(r['net']),100*((q*z*.999+c)/(p*1.001)-1))
for r in read('methods.csv'):
 if r['panel']=='all' and int(r['priced']):
  k=r['method'].strip('*')
  q=[x for x in a if x[k]]
  assert len(q)==int(r['priced'])
  for fld,s in [('net',''),('stress','50')]:
   assert isclose(mean(float(x[fld])if x[k]=='0'else float(x['passive'+s])for x in q),float(r['rotate'+s]))
assert len(read('delayed.csv'))==len(a) and all(x['entry']>x['next1_date']for x in read('delayed.csv'))
for r in read('later.csv'):
 assert round(float(r['stock']),2)==32.71 and int(r['priced'])==100
z=[mean(-float(x['net'])*int(x['pressure'])for x in a if x['id']!=f)for f in {x['id']for x in a}]
assert round(max(z),2)==-19.04 and round(min(z),2)==-21.82
print('Shanghai checks passed')
