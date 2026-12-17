"""Recreate dated Shanghai returns for diagnostics. Inputs are original bars and dated action terms."""
from fetch import *
import re,statistics as st,collections,sys
from decimal import Decimal as D
from math import isclose
def parse():
 a=[]
 for r in read('sources.csv'):
  t,y=r['id'],r['year']
  if not r['sha256'] or r['feed']!='raw':continue
  path=Path(f'.work/{t}-{y}-raw.json')
  assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256']
  data=json.loads(path.read_bytes())['data']['sh'+t]['day']
  for x in data:
   assert len(x)in (6,7)
   v=x[6] if len(x)==7 else {}
   a.append(dict(id=t,year=y,date=x[0],open=x[1],close=x[2],high=x[3],low=x[4],volume=x[5],event=int(bool(v)),record=v.get('djr'),ex=v.get('cqr'),terms=v.get('FHcontent'),cash=v.get('fh_sh')))
 save('bars.csv',a)
def calc():
 rs=rows();prices=collections.defaultdict(list)
 for i in read('bars.csv'):
  if i['date']>i['year']+'-12-12':prices[i['id'],i['year']].append(i)
 sources={(r['id'],r['year']):r['url']for r in read('sources.csv')if r['feed']=='raw'}
 excluded={(r['id'],r['year'])for r in read('../../rejected_identity.csv')}
 actions=[];checks=[];bench={}
 def window(t,y):
  hist=prices[t,y];cal=[i['date']for i in prices['510300',y]]
  a,b=cal[0],cal[-1]
  dates=[x['date']for x in hist]
  assert sorted(set(dates))==dates and set(dates)<=set(cal)
  why=[];cash=D(0);shares=D(1);last=None;big=0
  if (t,y)in excluded:why.append('identity')
  if a not in dates:why.append('no_entry')
  if b not in dates:why.append('no_exit')
  for d in hist:
   day=d['date'];op,cl=D(d['open']),D(d['close']);v=D(d['volume'])
   if min(op,cl,v)<=0:why.append('missing_trade')
   if day in (a,b) and d['low']==d['high']:why.append('one_price')
   f=D(1);c=D(0)
   if t=='510300' and day=='2016-01-20':
    c=D('.051')
    actions.append(dict(id=t,year=y,date=day,terms='10×0.051',factor=f,per_share=c,source='https://static.cninfo.com.cn/finalpage/2016-01-14/1201911082.PDF'))
   elif d['event']=='1':
    s=d['terms'];m=re.fullmatch(r'10(?:派([0-9.]+)元)?(?:送([0-9.]+)股)?(?:转([0-9.]+)股)?',s)
    if not m or d['ex']!=day or d['record']<a or D(m[1]or 0)!=D(d['cash']or 0):why.append('uncertain_action')
    else:c=D(m[1]or 0)/10;f+=(D(m[2]or 0)+D(m[3]or 0))/10
    actions.append(dict(id=t,year=y,date=day,terms=s,factor=f if m else None,per_share=c if m else None,source=sources[t,y]))
   if last:
    diff=abs((cl*f+c)/last-1)
    if diff>D('.11'):
     why.append('jump')
     checks.append(dict(id=t,year=y,date=day,last=last,cl=cl,change=diff))
   cash+=shares*c;shares*=f;last=cl
  gap=len(cal)-len(dates)
  p=D(hist[0]['open'])if a in dates else None
  out=dict(id=t,year=y,entry=a,exit=b,open=p,close=last if b in dates else None,observed=len(hist),missing=gap,shares=shares if not why else None,cash=cash if not why else None,source=sources[t,y])
  for name,fee in [('gross',0),('net',10),('stress',50)]:
   k=D(fee)/10000
   out[name]=float(100*((last*shares*(1-k)+cash)/(p*(1+k))-1)) if not why and not gap else None
  if gap:why.append('gaps')
  out['why']=' '.join(sorted(set(why)))
  return out
 for y in ('2015','2019'):bench[y]=window('510300',y)
 save('benchmark.csv',bench.values())
 names='base pressure memory split exchange breadth joint red q3 peer annual nine never always safe isolated durable repeat demand rescue logit tree industry central market prior consensus op_check op_last'.split()
 new='earned collected priority product_rule product_signal gp_down receipts_down no_q2'.split()
 cases=[]
 for r in rs:
  row={k:r[k]for k in ['id','year','name','sector','actual','severe','economic_switch','q3_url','outcome']+names+new}
  cases.append(row|window(r['id'],r['year'])|dict(passive=bench[r['year']]['net'],passive50=bench[r['year']]['stress']))
 save('windows.csv',cases);save('actions.csv',actions);save('jumps.csv',checks) if checks else Path('jumps.csv').write_text('id,year,date,last,cl,change\n')
 def compare(m,panel,rs):
  valid=[r for r in rs if r[m] and r['pressure']]
  support=[r for r in valid if r['net']!=None]
  warn=[r for r in support if r[m]=='1']
  z=dict(panel=panel,method=m+('*'if m in new else''),available=len(valid),priced=len(support),alerts=len(warn),difference_count=sum(r[m]!=r['pressure']for r in support),gains_skipped=sum(max(0,r['net'])for r in warn)/100 if warn else None,losses_avoided=sum(max(0,-r['net'])for r in warn)/100 if warn else None)
  if support:
   for n,p,s in [('net','passive',''),('stress','passive50','50')]:
    z['buy'+s]=st.mean(r[n]for r in support)
    z['fund'+s]=st.mean(r[p]for r in support)
    z['avoid'+s]=st.mean(r[n]if r[m]=='0'else 0 for r in support)
    z['rotate'+s]=st.mean(r[n]if r[m]=='0'else r[p]for r in support)
    z['vs_pressure'+s]=st.mean((int(r['pressure'])-int(r[m]))*r[n]for r in support)
  return z
 scopes={'all':cases,**{y:[r for r in cases if r['year']==y]for y in bench},'false':[r for r in cases if r['actual']=='0' and r['pressure']=='1'],'true':[r for r in cases if r['actual']==r['pressure']=='1']}
 save('methods.csv',[compare(m,panel,v)for panel,v in scopes.items()for m in names+new])
 print(collections.Counter(r['why']for r in cases))
if __name__=='__main__':
 if '--raw'in sys.argv:parse()
 calc()
