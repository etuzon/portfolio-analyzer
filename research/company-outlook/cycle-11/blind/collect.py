"""SEC archive custodian. Never print a response body or give raw files to forecasting."""
from pathlib import Path
import csv,hashlib,json,gzip,sys,os,time,collections,datetime,threading,concurrent.futures
import httpx
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from prior11 import subs,R
VAULT=R/'f011-cycle11/vault'
ROOT=Path(__file__).resolve().parent
def tab(file,data):
    with (ROOT/file).open('w') as f:
        w=csv.DictWriter(f,list(data[0])); w.writeheader();w.writerows(data)
def roster(years):
    out={}
    for r in subs():
        if r['form'] not in ['20-F','40-F'] or r['fp']!='FY' or not r['period'].endswith('1231'):continue
        y=int(r['period'][:4])
        if y not in years or not f'{y+1}0101'<=r['filed']<=f'{y+1}0630':continue
        k=r['cik'].zfill(10)
        v=dict(y=y,k=k,sic=r['sic'].zfill(4),name=r['name'],filed=r['filed'],accept=r['accepted'],acc=r['adsh'],form=r['form'],country=r['countryba'],joint=r['nciks'])
        if (y,k) not in out or (v['accept'],v['acc'])<(out[y,k]['accept'],out[y,k]['acc']):out[y,k]=v
    return out
def choose():
    exclude=set((ROOT.parent/'excluded.txt').read_text().split())
    fits=sorted(roster([2018,2021,2024]).values(),key=lambda r:(r['y'],r['k']))
    for r in fits:
        r['reason']='prior' if r['k'] in exclude else 'sector' if not ('0100'<=r['sic']<'6000' or '7000'<=r['sic']<'9000') else 'cofilers' if r['joint']!='1' else ''
    n=collections.Counter((r['y'],r['sic']) for r in fits if not r['reason'])
    for r in fits:
        if not r['reason'] and n[r['y'],r['sic']]<3:r['reason']='sparse'
    tab('population.csv',fits)
    print(collections.Counter(r['reason'] for r in fits))
def fetch():
    keys=sorted(set(r['k'] for r in csv.DictReader((ROOT/'population.csv').open()) if not r['reason']))
    lock=threading.Lock()
    print('archive jobs',len(keys),flush=True)
    def get(k):
        path=VAULT/(k+'.gz'); receipt=VAULT/(k+'.receipt')
        if receipt.exists() and path.exists():return json.loads(receipt.read_text())
        url='https://data.sec.gov/api/xbrl/companyfacts/CIK'+k+'.json'
        rec=dict(k=k,url=url,time='',digest='',status='')
        for i in range(3):
            with lock:time.sleep(.30)
            try:
                raw=client.get(url);raw.raise_for_status()
                if str(raw.json().get('cik')).zfill(10)!=k:raise ValueError()
                rec.update(digest=hashlib.sha256(raw.content).hexdigest(),status='ok')
                path.write_bytes(gzip.compress(raw.content,compresslevel=2,mtime=0))
                break
            except Exception as e:
                rec['status']=type(e).__name__
                time.sleep(2+i)
        rec['time']=datetime.datetime.now(datetime.UTC).isoformat()
        receipt.write_text(json.dumps(rec))
        return rec
    with httpx.Client(headers={'User-Agent':os.environ.get('SEC_USER_AGENT','Accounts Manager public financial research')},timeout=35) as client,concurrent.futures.ThreadPoolExecutor(5) as pool:
        records=list(pool.map(get,keys))
    tab('sources.csv',records)
    print(collections.Counter(r['status'] for r in records))
if __name__=='__main__':{'choose':choose,'fetch':fetch}[sys.argv[1]]()
