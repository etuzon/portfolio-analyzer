"""Public archives only. Do not read target tables during acquisition."""
from pathlib import Path
import json,hashlib,subprocess,sys,concurrent.futures,datetime,zipfile
base=Path('.work')
rev='bd367e8dce70e984f6f53911d1970cc4800101a3'
def get(pair):
 t,y=pair
 name=f'{t}_cia_aberta_{y}.zip'
 link=f'https://raw.githubusercontent.com/renatosts/CVM_Dados_Financeiros/{rev}/Base_CVM/{t.upper()}/{name}'
 if t=='itr':name,link='stock.zip','https://www.kaggle.com/api/v1/datasets/download/markfinn1/brazilian-stock-fundamentals'
 path=base/name
 if not path.exists():
  tmp=path.with_suffix('.part')
  subprocess.run(['curl','-fsSL','--retry','3','--max-time','180',link,'-o',str(tmp)],check=True)
  tmp.rename(path)
 assert zipfile.is_zipfile(path)
 h=hashlib.sha256(path.read_bytes()).hexdigest()
 if t!='itr':
  ix=json.loads((base/'renatosts.json').read_text())
  assert ix['sha']==rev
  assert hashlib.sha1(b'blob '+str(path.stat().st_size).encode()+b'\0'+path.read_bytes()).hexdigest()==next(i['sha'] for i in ix['tree'] if i['path'].endswith(name))
 print(name,h,datetime.datetime.fromtimestamp(path.stat().st_mtime,datetime.UTC).isoformat(),link,flush=True)
if __name__=='__main__':
 base.mkdir(exist_ok=True)
 if not (base/'renatosts.json').exists():subprocess.run(['curl','-fsSL',f'https://api.github.com/repos/renatosts/CVM_Dados_Financeiros/git/trees/{rev}?recursive=1','-o',str(base/'renatosts.json')],check=True)
 with concurrent.futures.ThreadPoolExecutor(4)as pool:
  list(pool.map(get,[('itr',0)]+[('fca',y)for y in range(2012,2021)]+[('dfp',y)for y in range(2011,2023)]))
