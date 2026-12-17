"""Independent re-read of exposed US originals only. Save receipts, no production or evaluation data."""
import csv,re,subprocess,gzip,hashlib,time,datetime,sys
from pathlib import Path
from predict import read,save,root
from html import unescape
def text(body):
    s=body.decode('utf-8','replace')
    s=re.sub(r'(?is)<(ix:header|head|script|style)[ >].*?</\1>','',s)
    s=re.sub('(?is)<(p|div|tr|li|h[1-9])(?: |>)','\n',s)
    s=re.sub('(?is)</(td|th)>',' ',s)
    s=unescape(re.sub('(?is)<[^>]+>','',s))
    return '\n'.join(' '.join(l.split()) for l in s.splitlines() if l.strip())
def reqs():
    rows=[r for r in read('../ledger.csv') if r['horizon']=='future']
    z=[r for r in rows if r['v6']==r['q3own']=='0' and r['wrate']=='1']
    z.extend(r for r in rows if r['year']=='2023' and r['name'].startswith(('STONERIDGE','ALLISON TRANS')))
    for r in z:
        for k,kind in [('url','Q'),('outcome','T')]:
            yield (str(int(r['cik']))+r['year'][-2:]+kind, r[k])
    if (root/'more.csv').exists():
        for r in read('more.csv'):yield r['key'],r['url']
def run():
    work=root/'.reading'
    work.mkdir(exist_ok=True)
    rows=[]
    for key,url in reqs():
        path=work/key
        if not path.exists():
            x=subprocess.run(['curl','-fsSL','--max-time','25',url],stdout=subprocess.PIPE)
            time.sleep(.65)
            if x.returncode or len(x.stdout)<5000 or b'Undeclared Automated Tool' in x.stdout:
                print(key,url,'unavailable')
                rows.append(dict(key=key,url=url,checked=datetime.datetime.now(datetime.timezone.utc).isoformat(),sha256='',bytes=0))
                continue
            path.write_bytes(x.stdout)
        body=path.read_bytes()
        (work/(key+'.txt')).write_text(text(body))
        rows.append(dict(key=key,url=url,checked=datetime.datetime.fromtimestamp(path.stat().st_mtime,datetime.timezone.utc).isoformat(),sha256=hashlib.sha256(body).hexdigest(),bytes=len(body)))
    if '--collect' in sys.argv:save('us_fetches.csv',rows)
    else:
        old=read('us_fetches.csv')
        assert [r['sha256'] for r in old]==[r['sha256'] for r in rows]
    print('US originals',len(rows))
if __name__=='__main__':run()
