"""Audit Livent's common-share history using the merger conversion and quotations before the change."""
from shared import *
import subprocess,re
url='https://www.kaggle.com/api/v1/datasets/download/eren2222/nasdaq-nyse-nyse-a-otc-daily-stock-1962-2024/NYSE%201962-2024.csv'
chart='https://chartexchange.com/symbol/nyse-lthm/historical/'
sha='f72707a1925e637e347c0d1e5de8d3d6191b15efa61d7e71c7a070c9abdf8f9f'
ratio=D('2.406')
def main():
 p=Path('.work/lthm/eren2222');q=Path('.work/nyse-lthm.html')
 for file,u in [(p,url),(q,chart)]:
  if not file.exists():
   file.parent.mkdir(parents=True,exist_ok=True)
   subprocess.run(['curl','-fsSL','--max-time','180',u,'-o',file],check=True)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
 raw={}
 for d,html in re.findall('<tr id="(20[0-9-]+)">(.*?)</tr>',q.read_text()):
  parts=re.findall(r'<td[^>]*>(.*?)</td>',html)
  if parts and parts[0]==d:raw[d]=[D(x)for x in parts[1:5]]
 with zipfile.ZipFile(p)as z,z.open(z.namelist()[0])as f:
  cols=next(f).decode().strip().split(',')
  data=csv.DictReader((r.decode() for r in f if b',ALTM,NYSE,'in r),fieldnames=cols)
  overlaps=[];days=[]
  for r in data:
   d=r['Date']
   if not '2021-12-13'<=d<='2022-12-30':continue
   assert D(r['Close'])==D(r['Adj Close']) and int(r['Volume'])>0
   days.append(d)
   if d not in raw and d!='2021-12-13':continue
   k=['Open','High','Low','Close']
   normalized=[(D(r[x])*ratio).quantize(D('.01'))for x in k]
   match=[a==b for a,b in zip(normalized,raw.get(d,[]))]
   overlaps.append(dict(**r,ratio=ratio,**{'usd_'+x.lower():v for x,v in zip(k,normalized)},**{'chart_'+x.lower():v for x,v in zip(k,raw.get(d,[]))},agree=sum(match) if match else None))
 assert len(days)==len(set(days)) and days[0]=='2021-12-13' and days[-1]=='2022-12-30'
 print(len(days),len(overlaps),Counter(x['agree']for x in overlaps))
 assert overlaps[-1]['agree']==4 and overlaps[-1]['usd_close']==D('19.87')
 save('lthm.csv',overlaps)
if __name__=='__main__':main()
