from shared import *
import subprocess,time
tickers='EFX ARTNA CTXS CHTR FSLR VRSK DIOD USLM MYRG AORT SAH CHTR IPGP CVGI EXLS III TA IRWD OTTR IQV ARQ OEC LTHM GTN AVID PAYC MTW MMSI CSGS OPCH MAR MSCI ADUS GTN USLM ACIW KRO PRIM G FOUR GRND'.split()
path=Path('.work/prices')
hf='https://huggingface.co/datasets/HexQuant/Stocks-Daily-Price/resolve/cdc5ccc0a7b34bd0a5969a538ed49939051969e9/data/train-0000{}-of-00004.parquet'
def fetch():
 path.mkdir(parents=True,exist_ok=True)
 receipts=[]
 def load(name,url):
  p=path/name
  if not p.exists():
   r=subprocess.run(['curl','-sSL','--retry','1','--max-time','110','-w','%{http_code}','-o',str(p),url],capture_output=True)
   status=r.stdout.decode()
  else:status='stored'
  if p.exists():
   receipts.append(dict(file=name,link=url,status=status,bytes=p.stat().st_size,utc=datetime.datetime.fromtimestamp(p.stat().st_mtime,datetime.UTC).isoformat(),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
   save('price_sources.csv',receipts)
 for t in sorted(set(tickers+['ADES','CRY'])):
  load(t+'.json',f'https://api.stockanalysis.com/api/symbol/s/{t}/history?range=5Y')
  time.sleep(.2)
 for j in range(4):load(f'{j}.parquet',hf.format(j))
if __name__=='__main__':fetch()
