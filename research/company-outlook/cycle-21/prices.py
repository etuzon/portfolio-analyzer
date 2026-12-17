"""Extract only dated endpoints, coverage and adjustment metadata. No return forecasting."""
from predict import *
from bisect import bisect_right
def select():
 f={key(r):r for r in read('finance/covers.csv')}
 o={key(r):r for r in read('other_covers.csv')}
 old={key(r):r for r in read('../cycle-20/returns.csv')}
 tick={key(r):r for r in read('symbols.csv')}
 for r in read('ledger.csv'):
  if r['sample']!='US'or not r['color']:continue
  k=key(r);x=tick[k];v=f.get(k,{});a=o.get(k,{})
  names=v.get('symbols',a.get('symbol','')).split()
  t='GTN'if 'GTN'in names else names[0]if names else ''
  tag=v.get('status',a.get('source'))
  if 'LIBERTY MEDIA COR' in r['name']:t='';tag='tracker'
  hist=old.get(k,{})
  if hist:t=hist['ticker'];tag='C20'
  symbol=t in x['symbols'].split()
  yield dict(id=r['id'],year=r['year'],name=r['name'],ticker=t,cover=v.get('source',r['q3_url']),line=v.get('lines',a.get('line')),origin=tag,current=int(symbol),lookup=x['url'],decision=r['decision'],after=r['next1_date']if r['next1_event']else'',color=r['color'],status=r['status'],event=r['actual'],severe=r['severe'],recover=r['recover'],escalate=r['escalate'],split=r['split'],pressure=r['pressure'],staged=r['staged'])
def get(rows):
 import pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc
 ids=pa.array(list(set(r['ticker']for r in rows)|{'AAPL'}))
 q=defaultdict(dict)
 for j in range(4):
  p=Path('../cycle-20/.work/prices')/(str(j)+'.parquet')
  assert hashlib.sha256(p.read_bytes()).hexdigest()==Path('../cycle-19/quotes.sha256').read_text().splitlines()[j].split()[0]
  for batch in pq.ParquetFile(p).iter_batches(200000,columns=['symbol','date','open','close','volume','adj_close']):
   keep=pc.and_(pc.is_in(batch.column(0),value_set=ids),pc.and_(pc.greater_equal(batch.column(1),'2020-12-12'),pc.less_equal(batch.column(1),'2025-12-31')))
   for v in batch.filter(keep).to_pylist():
    k,d=v['symbol'],v['date']
    assert d not in q[k]
    q[k][d]=[v['open'],v['close'],v['volume'],v['adj_close']]
 sa=defaultdict(dict)
 for item in read('market_sources.csv'):
  if item['status']!='200':continue
  p=Path('.work/markets/'+item['symbol']+'.json')
  assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256']
  for v in json.load(p.open())['data']:
   if '2020-12-12'<=v['t']<='2025-12-31':sa[item['symbol']][v['t']]=[v.get(f) for f in 'ocva']
 cal=sorted(set(q['AAPL'])|set(sa['AAPL']))
 assert len(cal)>1250 and cal[-1]=='2025-12-31'
 save('sessions.csv',[dict(date=k,hf=int(k in q['AAPL']),sa=int(k in sa['AAPL']))for k in cal])
 old={key(r):r for r in read('../cycle-20/returns.csv')}
 audit=[];out=[]
 for r0 in rows:
  for source in ('hf','sa'):
   r=dict(r0,feed=source)
   k=key(r);p=(q if source=='hf'else sa)[r['ticker']];y=k[1]
   ds=cal[bisect_right(cal,r['decision']):bisect_right(cal,str(y+1)+'-12-31')]
   start=ds[0];end=ds[-1]
   wait=cal[bisect_right(cal,r['after'])]if r['after']and r['after']<end else ''
   hist=old.get(k)
   if hist:assert hist['entry']==start and end==hist['exit']
   r.update(entry=start,wait=wait,exit=end,sessions=len(ds),missing=sum(d not in p for d in ds),first=min((d for d in ds if d in p),default=''),last=max((d for d in ds if d in p),default=''))
   for di,tag in [(start,'entry'),(wait,'wait'),(end,'exit')]:
    for key0,val in zip(['o','c','v','a'],p.get(di,[None]*4)):r[tag+'_'+key0]=val
   jumps=0;prior=None;bad=False
   for d in ds:
    if d not in p:continue
    o,c,v,z=p[d]
    if not c or not z or min(c,z)<=0:bad=True;continue
    factor=z/c
    if prior and abs(factor/prior-1)>.0002:
     jumps+=1
     audit.append(dict(feed=source,id=r['id'],year=y,ticker=r['ticker'],day=d,prior=prior,factor=factor,change=factor/prior-1))
    prior=factor
   r.update(actions=jumps,invalid=int(bad))
   out.append(r)
 save('quotes.csv',out);save('factors.csv',audit)
if __name__=='__main__':get(list(select()))
