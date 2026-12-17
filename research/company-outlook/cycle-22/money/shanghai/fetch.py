"""Dated, raw Shanghai A share bars and distribution records. No forward-adjusted prices."""
import csv,json,hashlib,datetime,subprocess,concurrent.futures,time
from pathlib import Path
def read(p):
 with open(p,newline='')as f:return list(csv.DictReader(f))
def save(p,rs):
 rs=list(rs)
 with open(p,'w',newline='')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rs for k in r)),lineterminator='\n')
  w.writeheader();w.writerows(rs)
def rows():
 a=[x for x in read('../../ledger.csv')if x['sample']=='CN']
 assert len(a)==182
 return sorted(a,key=lambda x:x['economic_switch']!='1')
def get(job):
 t,y,feed=job
 beg,end=y+'-12-12',str(int(y)+1)+'-12-31'
 u=f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=sh{t},day,{beg},{end},640,'
 if feed=='east':
  u=f'https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=1.{t}&fields1=f1,f2,f3&fields2=f51,f52,f53,f54,f55,f56&klt=101&fqt=0&beg={beg.replace("-","")}&end={end.replace("-","")}'
 p=Path(f'.work/{t}-{y}-{feed}.json')
 d=dict(id=t,year=y,feed=feed,url=u)
 if not p.exists():
  for _ in range(2):
   res=subprocess.run(['curl','-fsSL','--max-time','13',u],capture_output=True)
   try:
    j=json.loads(res.stdout); assert j['data']
    p.write_bytes(res.stdout);break
   except Exception:time.sleep(.4)
 if not p.exists():return d|dict(problem='no response')
 data=p.read_bytes()
 return d|dict(sha256=hashlib.sha256(data).hexdigest(),utc=datetime.datetime.fromtimestamp(p.stat().st_mtime,datetime.UTC).isoformat())
if __name__=='__main__':
 Path('.work').mkdir(exist_ok=True)
 a=[('510300',y)for y in ('2015','2019')]+[(r['id'],r['year'])for r in rows()]
 jobs=[(*p,'raw')for p in a]+[(*p,'east')for p in a[:11]]
 with concurrent.futures.ThreadPoolExecutor(6)as ex:
  z=[]
  for j in ex.map(get,jobs):
   z.append(j)
   if len(z)%20==0:print(len(z),flush=True)
 save('sources.csv',z)
