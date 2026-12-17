"""Optional regulator originals to cross-check the statistical extracts and examine missing outcomes."""
from shared import *
from concurrent.futures import ThreadPoolExecutor
import subprocess,time
def get(doc):
 path=Path('.work/cvm')/(doc+'.zip')
 if not path.exists():
  tmp=path.with_suffix('.part')
  rc=subprocess.run(['curl','-fsSL','--connect-timeout','10','--max-time','180',docurl(doc),'-o',str(tmp)],capture_output=True)
  if not rc.returncode and zipfile.is_zipfile(tmp):tmp.rename(path)
 time.sleep(.6)
 return dict(doc=doc,url=docurl(doc),retrieved=datetime.datetime.fromtimestamp(path.stat().st_mtime,datetime.UTC).isoformat()if path.exists()else datetime.datetime.now(datetime.UTC).isoformat(),size=path.stat().st_size if path.exists()else 0,sha256=hashlib.sha256(path.read_bytes()).hexdigest() if path.exists()else '')
if __name__=='__main__':
 Path('.work/cvm').mkdir(exist_ok=True)
 w=[r for r in read('withdrawals.csv')if r['sample']=='BR']
 a=[r for r in read('ledger.csv')if r['sample']=='BR' and r['base'] and r['missing']=='revised']
 docs=['102294','89586','93831','96618']+[r['outcome'].split('=')[-1]for r in w]+[r['outcome'].split('=')[-1]for r in a]
 with ThreadPoolExecutor(3) as pool:
  done=[]
  for r in pool.map(get,dict.fromkeys(docs)):
   done.append(r);save('cvm_originals.csv',done)
