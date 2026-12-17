"""Recover a delisted price from the dated public SP500 snapshot. Use pyarrow."""
from shared import *
import subprocess
import pyarrow.parquet as pq
url='https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/prices.parquet'
hashvalue='d078a56d7b1c36ebe5119023adc65dbce778eabf29304529607d8be417e6b395'
if __name__=='__main__':
 p=Path('.work/sp.parquet')
 if not p.is_file():
  p.parent.mkdir(exist_ok=True)
  subprocess.run(['curl','-fsSL','--max-time','180',url,'-o',str(p)],check=True)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==hashvalue
 t=pq.read_table(p,filters=[('ticker','=','CTXS')]).to_pylist()
 z=[r for r in t if '2020-12-14'<=str(r['date'])[:10]<='2021-12-31']
 assert len(z)==len({r['date']for r in z})==265
 assert all(r['volume']>0 and r['source']=='tiingo'and r['stock_splits']==1 for r in z)
 chosen=[dict(date=str(r['date'])[:10],**{k:r[k]for k in ('ticker','source','open','close','volume','adj_close','dividends','stock_splits')},url=url,sha256=hashvalue)for r in z if r in [z[0],z[-1]]or r['dividends']]
 assert len(chosen)==6
 save('ctxs.csv',chosen)
