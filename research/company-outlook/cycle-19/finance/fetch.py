"""Recheck local source hashes or download originals to the working directory .reading."""
import hashlib, subprocess, pathlib, datetime, csv, sys
from concurrent.futures import ThreadPoolExecutor
root=pathlib.Path(__file__).resolve().parent
work=root/'.reading'
work.mkdir(exist_ok=True)
def fetch(row):
    k,u=row
    f=work/k
    if not f.exists():
        try:
            subprocess.run(['curl','--max-time','35','--retry','1','--fail','-sSL',u,'-o',str(f)],check=True)
        except subprocess.CalledProcessError:
            return k,u,'','','failed'
    if f.read_bytes().startswith(b'%PDF'):
        subprocess.run(['pdftotext','-layout',str(f),str(f)+'.txt'],check=True)
    return k,u,datetime.datetime.fromtimestamp(f.stat().st_mtime,datetime.timezone.utc).isoformat(),hashlib.sha256(f.read_bytes()).hexdigest(),f.stat().st_size
if __name__=='__main__':
    if sys.argv[1:]:
        with open(root/'fetches.csv') as f:
            requested=[(r['id'],r['url']) for r in csv.DictReader(f) if r['id'] in sys.argv[1:]]
    else:
        requested=[l.strip().split('|') for l in sys.stdin if '|' in l]
    with ThreadPoolExecutor(4) as pool:
        rows=list(pool.map(fetch,requested))
    if not sys.argv[1:]:
        target=root/'fetches.csv'
        header=not target.exists()
        with open(target,'a',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            if header:w.writerow(['id','url','retrieved_utc','sha256','bytes'])
            w.writerows(rows)
    for r in rows:print(*r)
