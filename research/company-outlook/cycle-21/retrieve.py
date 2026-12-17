from prices import *
import time,re,subprocess
def run():
 path=Path('.work/markets')
 path.mkdir(exist_ok=True,parents=True)
 rows=list(select())
 names=sorted({r['ticker']for r in rows if r['ticker'] and int(r['year'])>=2022}|{'AAPL'})
 docs=[]
 for t in names:
  assert re.fullmatch('[A-Z.-]{1,8}',t),t
  p=path/(t+'.json')
  link='https://api.stockanalysis.com/api/symbol/s/'+t+'/history?range=5Y'
  if not p.exists():
   subprocess.run(['curl','--max-time','30','-sSL',link,'-o',str(p)])
   time.sleep(.20)
  try:d=json.loads(p.read_bytes());status=d.get('status','error')
  except Exception:status='missing'
  docs.append(dict(symbol=t,url=link,utc=datetime.datetime.fromtimestamp(p.stat().st_mtime,datetime.UTC).isoformat() if p.is_file()else '',status=status,sha256=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists()else ''))
  save('market_sources.csv',docs)
 print(Counter(r['status']for r in docs))
if __name__=='__main__':run()
