"""Conditional historical price exercise. Keep every unresolved outcome visible."""
from predict import *
def net(value,bp):
 return 100*(value*(1-bp/10000)/(1+bp/10000)-1)
def run():
 older={key(r):r for r in read('../cycle-20/returns.csv')}
 q=defaultdict(dict)
 for r in read('quotes.csv'):q[key(r)][r['feed']]=r
 docs={r['symbol']:r['url'] for r in read('market_sources.csv')}
 hp='https://huggingface.co/datasets/HexQuant/Stocks-Daily-Price/tree/cdc5ccc0a7b34bd0a5969a538ed49939051969e9/data'
 def calc(r,t):
  if r['missing']!='0'or r['invalid']!='0' or not r[t]:return
  v=[float(r[k]or 0)for k in [t+'_o',t+'_c',t+'_a',t+'_v','exit_a','exit_v','exit_c']]
  if min(v)>0:return v[4]*v[1]/(v[0]*v[2])
 out=[]
 for k,quotes in q.items():
  z=quotes['hf'];hist=older.get(k)
  row={n:z[n]for n in list(z)[:list(z).index('feed')]+['entry','wait','exit']}
  t=z['ticker'];same=z['current']=='1'
  values={j:calc(p,'entry')for j,p in quotes.items()}
  dif=abs(values['hf']-values['sa']) if all(values.values())else None
  use='sa' if values['sa'] else'hf'if values['hf']else''
  price_url=docs.get(t)if use=='sa'else hp
  mult=values.get(use)
  why='unknown_share' if not t else'no_window'if not use else 'conflict'if dif!=None and dif>.001 else ''
  if hist:
   if mult and abs(mult-(1+float(hist['gross'])/100))>.001:why='conflict'
   elif not mult:mult=1+float(hist['gross'])/100;price_url=hist['price_url'];why='';use='C20'
  if t=='ARIS' and k[1]==2024:why='merger'
  if (t,k[1])in [('MDU',2022),('MDU',2023),('BWA',2022)]:why='spin'
  if why:mult=None
  w=calc(quotes[use],'wait') if use in quotes and mult else None
  if w and all(values.values()):
   a,b=(calc(quote,'wait')for quote in quotes.values())
   if a and b and abs(a-b)>.001:w=None
  def val(f,cost):return net(f,cost)if f else None
  row.update(feed=use,source=price_url,reason=why,disagreement=dif,covered=int(bool(mult)),strict=int(bool(mult and (same or hist))),gross=val(mult,0),net=val(mult,10),stress=val(mult,50),later=val(w,10),wait_minus_buy=val(w,10)-val(mult,10)if w else None)
  out.append(row)
 save('returns.csv',out)
 sums=[]
 for group,fn in [('all',lambda r:True),('alerts',lambda r:r['color']!='G'),('green',lambda r:r['color']=='G'),('yellow',lambda r:r['color']=='Y'),('red',lambda r:r['color']=='R'),('up',lambda r:r['escalate']=='1'),('down',lambda r:r['recover']=='1'),('split_drop',lambda r:r['color']!='G'and r['split']=='0'),('pressure_add',lambda r:r['color']=='G'and r['pressure']=='1'),('loss',lambda r:r['severe']=='1'),('severe_yellow',lambda r:r['severe']=='1'and r['color']=='Y')]+[(g,lambda r,g=g:r['status']==g)for g in sorted(set(r['status']for r in out))]:
  for mode in ['all','strict','overlap']:
   for drop in ['']+sorted({r['year']for r in out}):
    a=[r for r in out if fn(r)and r['year']!=drop]
    u=[r for r in a if r['covered']and (mode=='all'or mode=='strict'and r['strict']or mode=='overlap'and r['disagreement']!=None)]
    vals=[r['net']for r in u];later=[r for r in u if r['later']!=None]
    def avg(x,k):return mean(r[k]for r in x)if x else None
    sums.append(dict(group=group,mode=mode,omit=drop,n=len(u),attempts=len(a),gross=avg(u,'gross'),net=avg(u,'net'),stress=avg(u,'stress'),median=median(vals)if u else None,wins=sum(v>0 for v in vals),losses=sum(v<0 for v in vals),saved=sum(-v for v in vals if v<0)/100 if vals else None,missed=sum(v for v in vals if v>0)/100 if vals else None,wait_n=len(later),paired_entry=avg(later,'net'),later=avg(later,'later'),change=avg(later,'wait_minus_buy')))
 save('payoffs.csv',sums)
 print(Counter(r['reason'] for r in out),[(r['ticker'],r['year'],round(r['disagreement']or 0,4))for r in out if r['reason']=='conflict'])
if __name__=='__main__':run()
