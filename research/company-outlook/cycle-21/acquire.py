"""Download input archives only. No target tables opened. Report non-working paths in reproduction notes."""
import subprocess,zipfile,hashlib,json,concurrent.futures,datetime
from pathlib import Path
work=Path('.work')
work.mkdir(exist_ok=True)
repos={'fca':('renatosts/CVM_Dados_Financeiros','bd367e8dce70e984f6f53911d1970cc4800101a3','Base_CVM/FCA/'),'dfp':('leovnoliveira/get_data_cvm','cfd90d2cb86a824eaf0fd822dc6e36da0754db6c','dfp_zips/')}
def get(url,path):
 if not path.exists():
  tmp=path.with_suffix('.part')
  subprocess.run(['curl','-fLsS','--retry','2','--max-time','180',url,'-o',str(tmp)],check=True)
  tmp.rename(path)
 return path.read_bytes()
def fetch(k):
 t,y=k
 name=f'{t}_cia_aberta_{y}.zip'
 if t=='itr':name='stock.zip';url='https://www.kaggle.com/api/v1/datasets/download/markfinn1/brazilian-stock-fundamentals'
 else:
  repo,rev,folder=repos[t];url=f'https://raw.githubusercontent.com/{repo}/{rev}/{folder}{name}'
 p=work/name
 data=get(url,p)
 assert zipfile.is_zipfile(p)
 if t!='itr':
  blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
  assert blob==next(i['sha']for i in trees[t] if i['path']==folder+name)
 return ' '.join([name,hashlib.sha256(data).hexdigest(),datetime.datetime.fromtimestamp(p.stat().st_mtime,datetime.UTC).isoformat(),url])
if __name__=='__main__':
 trees={t:json.loads(get(f'https://api.github.com/repos/{r}/git/trees/{v}?recursive=1',work/(t+'.tree')))['tree']for t,(r,v,d) in repos.items()}
 with concurrent.futures.ThreadPoolExecutor(4) as pool:
  for s in pool.map(fetch,[('fca',2021),('fca',2022),('dfp',2021),('itr',2022)]):print(s,flush=True)
