from fetch import *
from collections import defaultdict
from statistics import mean
from decimal import Decimal as D
h=defaultdict(dict)
for r in read('bars.csv'):h[r['id'],r['year']][r['date']]=r
events={(r['id'],r['year'],r['date']):r for r in read('actions.csv')}
source={(r['id'],r['year']):r for r in rows()}
def ret(t,y,day,end):
 hist=h[t,y]
 start=hist[day]
 if start['low']==start['high']:return {}
 shares=D(1);cash=D(0)
 for d in hist:
  e=events.get((t,y,d))
  if e and day<d<=end:cash+=shares*D(e['per_share']);shares*=D(e['factor'])
 assert not events.get((t,y,day)) or hist[day]['record']<day
 return {suffix:float(100*((shares*D(hist[end]['close'])*(1-k)+cash)/(D(start['open'])*(1+k))-1))for suffix,k in [('',D('.001')),('50',D('.005'))]}
names=['staged','release','pressure_release','follow_alarm']
z=[]
for r in read('windows.csv'):
 if not r['net'] or not r['pressure']:continue
 t,y=r['id'],r['year'];c=source[t,y]
 p=c['next1_date'];assert p and p>r['entry'] and c['next1_url']
 dt=min(d for d in h['510300',y] if d>p)
 assert dt<r['exit']
 out={k:c[k]for k in ['id','year','next1_date','next1_url','pressure']+names}|dict(entry=dt,exit=r['exit'],dec=r['net'],dec50=r['stress'])
 for sym,k in [(t,'stock'),('510300','fund')]:
  x=ret(sym,y,dt,r['exit'])
  out.update({k+s:v for s,v in x.items()})
 z.append(out)
save('delayed.csv',z)
a=[]
for name in ['pressure']+names:
 rs=[r for r in z if 'stock' in r and 'fund'in r and r[name]]
 x=dict(method=name+('*' if name in names[2:]else ''),eligible=len(z),priced=len(rs),alerts=sum(int(r[name])for r in rs))
 for s in ['','50']:
  for f in ['dec','stock','fund']:x[f+s]=mean(float(r[f+s])for r in rs)
  for k,cash in [('avoid',True),('rotate',False)]:
   x[k+s]=mean(r['stock'+s]if r[name]=='0'else 0 if cash else r['fund'+s]for r in rs)
 a.append(x)
save('later.csv',a)
