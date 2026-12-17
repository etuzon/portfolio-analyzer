"""Portable arithmetic, provenance and report-integrity checks. No application or network access."""
import csv, json, hashlib, math
from collections import Counter
from decimal import Decimal as D
from pathlib import Path
def read(f):
 with open(f,encoding='utf-8-sig',newline='')as stream:return list(csv.DictReader(stream))
def file_hash(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def check():
 if not __debug__:raise RuntimeError('Please enable assertions')
 p=read('predictions.csv');a=read('ledger.csv')
 key=lambda r:(r['sample'],r['id'],r['year'])
 assert len(p)==len(a)==len(set(map(key,p)))==963
 assert list(map(key,p))==list(map(key,a))
 for x,y in zip(p,a):
  assert all(y[k]==v for k,v in x.items()if v),key(x)
  if y['actual']:
   o,s,r,b=map(D,[y[k]for k in ('op','sales','prev_op','prev_sales')])
   assert min(s,b)>0
   bad=200*(o*b-r*s)<-s*b
   assert bad==bool(int(y['actual'])) and (bad and r>0>o)==bool(int(y['severe'])),key(y)
 for h in ['universe','protocol','first','freeze']:
  for line in Path(h+'.sha256').read_text().splitlines():
   sha,f=line.split('  ')
   if f.startswith(('../','.work/')):continue
   assert sha==file_hash(f),f
 assert len(read('targets_pdf.csv'))==546 and len(read('inputs_pdf.csv'))==726
 raw=read('raw_reported.csv');printed=read('reported.csv')
 diff=[(r['art'],k)for r,t in zip(raw,printed,strict=True)for k in r if r[k]!=t[k]]
 assert sorted(diff)==[('AN202104291488651450',k)for k in ['net','op']]
 flags=Counter((r['sample'],r['initial_flag'])for r in a)
 assert [flags['US',k]for k in ['fp','severe_miss','tp','tn']]==[332,2,215,71]
 assert [flags['CN',k]for k in ['fp','tp','fn','tn']]==[74,50,6,11]
 assert sum(r['severe']=='1'and not r['pressure']for r in a if r['sample']=='CN')==2
 evidence=read('investigations.csv')
 for y,e in zip(a,evidence,strict=True):
  assert key(y)==key(e)
  if y['initial_flag']in ('fp','severe_miss') or '1' in [y['disagree'],y['economic_switch']]:assert e['en'] and e['he'] and e['source_note']
 study=json.loads(Path('report/data.js').read_text().strip().removeprefix('window.STUDY=').removesuffix(';'))
 assert len(study['cases'])==963 and len(study['models'])==240 and len(study['methods'])==51
 assert len(study['sections'])==16
 for st in study['sections']:
  for ca in st['cards']:
   assert len(ca['en'])==len(ca['he'])==2
   assert all(t for t in ca['en']+ca['he'])
   for _,link in ca.get('links',[]):
    if not link.startswith(('https://','http://','#')):assert (Path('report')/link).is_file()
 pairs=read('pairs.csv')
 assert len(pairs)==2*51*51
 markets={s:[r for r in a if r['sample']==s]for s in ['US','CN']}
 for r in pairs:
  m,k=r['method'],r['ref']
  rows=[j for j in markets[r['sample']] if j[m] and j[k] and j['actual']]
  counts=Counter((x[m],x['actual'])for x in rows)
  assert [int(r[t])for t in ['n','tp','fp','fn','tn']]==[len(rows),counts['1','1'],counts['1','0'],counts['0','1'],counts['0','0']]
  assert int(r['severe_lost'])==sum(x[m]=='0'and x[k]=='1'and x['severe']=='1'for x in rows)
  assert r['method_en']==study['names'][m][0]and r['method_he']==study['names'][m][1]
 assert all(('*'in r['english'])==('*'in r['hebrew'])==bool(int(r['new_22']))for r in read('method_key.csv'))
 for m,t,n,c in [('US','op',506,392),('CN','op',138,110),('US','fcf',435,319)]:
  x,=[r for r in read('quality.csv')if r['sample']==m and r['method']==t+'_check' and r['ref']==t+'_last']
  assert (int(x['n']),int(x['correct']))==(n,c)
  z=1.959963984540054;q=c/n
  lo=(q+z*z/(2*n)-z*math.sqrt(q*(1-q)/n+z*z/(4*n*n)))/(1+z*z/n)
  assert abs(float(x['wilson'])/100-lo)<1e-10
 for line in Path('qa/reader.txt').read_text().splitlines():
  if ' report/'in line:
   sha,name=line.split(' ',1);assert sha==file_hash(name),name
 print('Verified all 963 historical attempts, frozen local inputs, source corrections, 5,202 matched comparisons, quality controls and the two reviewed editions.')
if __name__=='__main__':check()
