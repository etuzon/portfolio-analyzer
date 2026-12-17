"""Inventory all prior study records, including rejected cases and secondary reviews."""
from pathlib import Path
import csv,hashlib,re,gzip,collections,json
D=Path(__file__).resolve().parent
R=D.parents[2]/'.runtime'
def prior():
 ids=set()
 docs=[]
 for p in sorted(D.parent.rglob('*')):
    if D in p.parents or not p.is_file() or '__pycache__' in str(p):continue
    b=p.read_bytes()
    if p.suffix=='.gz': b=gzip.decompress(b)
    ids.update(i.decode() for i in re.findall(rb'(?<!\d)(00[01]\d{7}|0002\d{6})(?!\d)',b))
    if p.suffix=='.md':
        s=b.decode()
        docs.append([str(p.relative_to(D.parent)),hashlib.sha256(b).hexdigest(),len(s.split()),' | '.join(h.strip('# ') for h in s.splitlines() if h.startswith('#'))])
 for glob in ('f011*','f012*','company-outlook*'):
    for t in R.glob(glob):
        if t.name.startswith('f011-cycle11'):continue
        for p in t.rglob('*'):
            ids.update(re.findall(r'(?<!\d)(00[01]\d{7}|0002\d{6})(?!\d)',p.name))
 with open('readings.csv','w') as f:
    w=csv.writer(f);w.writerow(('file','sha256','words','sections'));w.writerows(docs)
 used={k for k in ids if int(k)<3_000_000}
 print(len(docs),len(used))
 Path('excluded.txt').write_text(''.join(x+'\n' for x in sorted(used)))
def subs():
 paths={}
 for n in [7,6,5,4,3,2]:
    f=Path('../cycle-%s/sources.csv'%n)
    if not f.exists():continue
    for r in csv.DictReader(f.open()):
        k=r.get('cik_or_quarter','')
        if 'q' in k and 'archive' in r:paths[k]=r
 for k,r in sorted(paths.items()):
    raw=gzip.decompress((R/r['archive']/(k+'.gz')).read_bytes())
    assert hashlib.sha256(raw).hexdigest()==r['sha256_raw_json_or_sub_txt']
    yield from csv.DictReader(raw.decode().splitlines(),delimiter='\t',quoting=csv.QUOTE_NONE)
if __name__=='__main__':
 prior()
 ids=set(Path('excluded.txt').read_text().split())
 groups=collections.defaultdict(set)
 for r in subs():
    if r['form']!='10-Q' or r['fp'] not in ('Q1','Q2','Q3') or not r['sic'] or 6000<=int(r['sic'])<7000 or int(r['sic'])>=9000:continue
    k=r['cik'].zfill(10)
    if k not in ids:groups[r['fp'],r['period'],r['sic']].add(k)
 for f in ['Q1','Q2','Q3']:
    items=[g for (q,d,s),g in groups.items() if q==f and len(g)>=3]
    print(f,len(items),sum(map(len,items)),len(set.union(*items)) if items else 0)
