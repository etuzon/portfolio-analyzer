"""Extract only SPY and specific security/merger windows from the checked historical price files."""
from pathlib import Path
import csv, hashlib, json, datetime
M=Path(__file__).resolve().parent
C=M.parent.parent
def read(f):
 with (M/f).open(newline='',encoding='utf-8-sig')as h:return list(csv.DictReader(h))
def save(f,a):
 a=list(a)
 with (M/f).open('w',newline='')as h:
  w=csv.DictWriter(h,list(dict.fromkeys(k for r in a for k in r)),lineterminator='\n')
  w.writeheader();w.writerows(a)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def key(r):return r['id'],r['year']
def extract():
 import pyarrow.parquet as pq
 p=C/'cycle-20/.work/sp.parquet'
 assert sha(p)=='d078a56d7b1c36ebe5119023adc65dbce778eabf29304529607d8be417e6b395'
 names={'SPY','SNPS','ATVI','ALXN','X','CTXS','SWN','ANSS'}
 a=pq.read_table(p,filters=[('ticker','in',names)]).to_pylist()
 sessions=[r['date'] for r in read('../../cycle-21/sessions.csv')]
 terms={r['ticker']:r for r in read('merger_terms.csv')}
 old=read('../../cycle-21/returns.csv')
 active={t:set() for t in names|{'AZN'}}
 active['SPY']=set(sessions)
 for r in old:
  t=r['ticker']
  if t not in names or not r['reason']:continue
  m=terms.get(t)
  for d in sessions:
   if r['entry']<=d<=r['exit']:
    if m and m['date']<=d:
     if m['listing']:active[m['listing']].add(d)
    else:active[t].add(d)
 use=['ticker','date','source','open','close','adj_close','volume','dividends','stock_splits']
 rows=[dict((k,str(x[k])[:10] if k=='date'else x[k])for k in use)for x in a if str(x['date'])[:10]in active[x['ticker']]]
 f=C/'cycle-20/.work/prices/0.parquet'
 assert sha(f)==(C/'cycle-19/quotes.sha256').read_text().splitlines()[0].split()[0]
 rows.extend(dict(ticker='AZN',source='HexQuant',**{k:r[k]for k in ['date','open','close','adj_close','volume']})for r in pq.read_table(f,filters=[('symbol','=','AZN')]).to_pylist()if r['date'] in active['AZN'])
 for t in active:
  dates=[r['date']for r in rows if r['ticker']==t]
  assert set(dates)==active[t] and len(set(dates))==len(dates),(t,active[t]-set(dates))
 assert all(min(r[k]for k in ('open','close','adj_close','volume'))>0 and r.get('stock_splits',1) in (1,0)for r in rows)
 save('prices.csv',rows)
 # Fixed overlap versus rolling SPY bars, comparing ratios, not absolute scale.
 sa=M/'.work/test2'
 check={r['t']:r for r in json.load(sa.open())['data']if r['t']in active['SPY']}
 overlap=[dict(date=r['date'],open=check[r['date']]['o'],close=check[r['date']]['c'],adj_close=check[r['date']]['a'])for r in rows if r['ticker']=='SPY'and r['date']in check]
 save('passive_second.csv',overlap)
 save('sources.csv',[dict(name='SPY and US companies',sha256=sha(p),url='https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/prices.parquet'),dict(name='AZN',sha256=sha(f),url='https://huggingface.co/datasets/HexQuant/Stocks-Daily-Price/tree/cdc5ccc0a7b34bd0a5969a538ed49939051969e9/data'),dict(name='SPY overlap',sha256=sha(sa),url='https://api.stockanalysis.com/api/symbol/e/SPY/history?range=5Y',utc=datetime.datetime.fromtimestamp(sa.stat().st_mtime,datetime.UTC).isoformat())])
 print(len(rows),len(overlap),{k:len(v)for k,v in active.items()})
if __name__=='__main__':extract()
