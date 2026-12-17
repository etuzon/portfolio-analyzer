"""Optional raw-market reconstruction. PyArrow is only used to read public price files."""
from prices_fetch import *
from datetime import timedelta
import pyarrow.parquet as pq
import pyarrow.compute as pc
def sessions(y):
 a=date(int(y),12,12)+timedelta(days=1);b=date(int(y)+1,12,31)
 while a.weekday()>=5:a+=timedelta(days=1)
 while b.weekday()>=5:b-=timedelta(days=1)
 return a.isoformat(),b.isoformat()
def collect():
 prices=defaultdict(dict);allowed=sorted(set(tickers+['ADES','CRY']))
 for j in range(4):
  f=path/f'{j}.parquet'
  assert hashlib.sha256(f.read_bytes()).hexdigest()==Path('../cycle-19/quotes.sha256').read_text().splitlines()[j].split()[0]
  for chunk in pq.ParquetFile(f).iter_batches(150000):
   t=chunk.filter(pc.is_in(chunk.column(0),value_set=__import__('pyarrow').array(allowed)))
   for p in t.to_pylist():
    if not '2020-12-10'<=p['date']<='2025-12-31':continue
    rec={k:p[n]for k,n in zip('ocav',['open','close','adj_close','volume'])}
    sym=p['symbol'];d=p['date']
    assert d not in prices[sym] or rec==prices[sym][d]
    prices[sym][d]=rec
 data=[];checks=[]
 for r,t in zip([x for x in read('withdrawals.csv') if x['sample']=='US'],tickers,strict=True):
  a,b=sessions(r['year'])
  try:sa={q['t']:q for q in json.load((path/(t+'.json')).open())['data']}
  except (ValueError,KeyError):sa={}
  for sym,quotes,src in [(t,sa,'sa'),(t,prices[t],'hf')]+([(s,prices[s],'hf')for s in (['CRY']if t=='AORT'else ['ADES']if t=='ARQ'else [])]):
   d=dict(id=r['id'],year=r['year'],name=r['name'],ticker=sym,entry=a,exit=b,source=src)
   for p,k in [(a,'entry'),(b,'exit')]:
    for f in 'ocav':d[k+'_'+f]=quotes.get(p,{}).get(f)
   dates=sorted(v for v in quotes if a<=v<=b)
   d['n']=len(dates)
   def factor(dt):
    q=quotes[dt]
    return q['a']/q['c'] if q.get('c')and q.get('a')else None
   for cur,old in zip(dates[1:],dates):
    c,o=factor(cur),factor(old)
    if not c or not o or abs(c/o-1)>.0002:
     checks.append(dict(id=r['id'],year=r['year'],symbol=sym,source=src,date=cur,prev_date=old,prev_factor=o,factor=c,prev_close=quotes[old]['c']))
   d['first']=min(dates,default='');d['last']=max(dates,default='')
   data.append(d)
 save('quotes.csv',data);save('adjustments.csv',checks)
if __name__=='__main__':collect()
