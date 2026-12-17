"""Retrieve public documents from explicit rows only. Scratch copies are disposable."""
import time,sys,gzip,subprocess,datetime as dt,re
from baseline import *
folder=Path('.scratch/sec')
def fetch(url):
    assert re.fullmatch(r'https://www.sec.gov/Archives/edgar/data/[\w./-]+',url),url
    f=folder/(url.split('/')[-2]+'_'+url.split('/')[-1]+'.gz')
    if not f.exists():
        f.parent.mkdir(exist_ok=True,parents=True)
        x=subprocess.run(['curl','-fsSL','--max-time','26',url],stdout=subprocess.PIPE)
        time.sleep(.48)
        if x.returncode or len(x.stdout)<5000 or b'Undeclared Automated Tool' in x.stdout:return None
        f.write_bytes(gzip.compress(x.stdout))
    return gzip.decompress(f.read_bytes())
def collect(urls,path):
    records=[]
    for url in dict.fromkeys(urls):
        t=dt.datetime.now(dt.UTC).isoformat()
        blob=fetch(url)
        records.append(dict(url=url,checked=t,sha256=hashlib.sha256(blob).hexdigest() if blob else '',size=len(blob) if blob else 0))
        save(path,records)
    print(path,len(records),sum(bool(r['size']) for r in records))
if __name__=='__main__':
    if sys.argv[1]=='write':
        x={r['q_acc'] for r in read('../cycle-18/calls.csv') if r['horizon']=='future' and r['baddebt']}
        collect([r['url'] for r in read('../cycle-18/inputs.csv') if r['acc'] in x],'receipts.csv')
    else:collect([r['url'] for r in read(sys.argv[1])],sys.argv[2])
