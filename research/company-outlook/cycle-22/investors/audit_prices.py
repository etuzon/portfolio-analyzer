from pathlib import Path
import csv,json
import sys,hashlib
D=Path(sys.argv[1])
for r in csv.DictReader(open('sources.csv')):
 if r['key'] in list('mpkst'):
  assert hashlib.sha256((D/r['key']).read_bytes()).hexdigest()==r['sha256']
data={k:sorted(json.loads((D/k).read_text())['data'],key=lambda r:r['t']) for k in 'mpkst'}
with open('prices.csv','w') as f,open('actions.csv','w') as g:
 w=csv.writer(f);v=csv.writer(g)
 w.writerow('share bar date open high low close adjusted volume'.split());v.writerow('share start observations ex_like_jumps max_other_jump'.split())
 for asset,(date1,date2,peer) in dict(m=('2024-11-27','2025-03-25','t'),p=('2024-10-24','2025-02-20','s'),k=('2024-11-13','2025-03-05','s')).items():
  for code in (asset,peer):
   field=asset+code
   seq=[r for r in data[code] if date1<=r['t']<='2025-12-31']
   assert seq[0]['t']==date1 and seq[-1]['t']=='2025-12-31'
   steps=[(abs((b['a']/b['c'])/(a['a']/a['c'])-1),b['t']) for a,b in zip(seq,seq[1:])]
   v.writerow([field,date1,len(seq),' '.join(d for val,d in steps if val>0.0001),max([val for val,d in steps if val<=0.0001],default=None)])
   for lab,d in [('early',date1),('late',date2),('exit','2025-12-31')]:
    r=next(r for r in seq if r['t']>d) if lab!='exit' else seq[-1]
    assert r['l']<=r['o']<=r['h'] and r['l']<=r['c']<=r['h'] and r['v']>0
    w.writerow([field,lab,*[r[k] for k in 'tohlcav']])
